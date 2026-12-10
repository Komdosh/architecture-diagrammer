#!/usr/bin/env python3
"""Coordinate cooperating local Codex sessions using one workspace registry."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys
import time
from contextlib import closing


class Conflict(Exception):
    """One or more requested keys are held by a different session."""


def coordinate(registry, action, keys, owner, previous=None):
    if not registry.is_absolute():
        raise ValueError("The registry path must be absolute and shared by all sessions.")
    keys = sorted({key.strip().casefold() for key in keys})
    if any(not key or ":" not in key or not all(key.split(":", 1)) for key in keys):
        raise ValueError("Use scoped keys such as task:issue-123 or resource:name.")
    if action != "status" and (not keys or not owner):
        raise ValueError("Mutations require keys and the root session identity.")
    if action == "transfer" and (not previous or previous == owner):
        raise ValueError("Transfer requires a distinct previous owner.")
    if action == "status" and not registry.exists():
        return []
    if action == "status":
        connection = sqlite3.connect(registry.as_uri() + "?mode=ro", uri=True, timeout=15)
    else:
        registry.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(registry, timeout=15)
    with closing(connection) as db, db:
        if action == "status":
            db.execute("BEGIN")
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='claims'").fetchone():
                return []
        else:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS claims "
                       "(key TEXT PRIMARY KEY, owner TEXT NOT NULL, since INTEGER NOT NULL)")
        if keys:
            params = ",".join("?" for _ in keys)
            rows = db.execute(f"SELECT key, owner, since FROM claims WHERE key IN ({params}) "
                              "ORDER BY key", keys).fetchall()
        else:
            rows = db.execute("SELECT key, owner, since FROM claims ORDER BY key").fetchall()
        if action == "status":
            return [dict(key=k, owner=o, since=t) for k, o, t in rows]

        holders = {key: held_by for key, held_by, _ in rows}
        required = previous if action == "transfer" else owner
        conflicts = {k: held_by for k, held_by in holders.items() if held_by != required}
        if action == "transfer":
            conflicts.update({k: None for k in keys if k not in holders})
        if conflicts:
            raise Conflict(json.dumps(conflicts))
        if action == "release":
            db.executemany("DELETE FROM claims WHERE key=? AND owner=?", [(k, owner) for k in keys])
        elif action == "transfer":
            db.executemany("UPDATE claims SET owner=?, since=? WHERE key=? AND owner=?",
                           [(owner, int(time.time()), k, previous) for k in keys])
        else:
            db.executemany("INSERT OR IGNORE INTO claims VALUES (?, ?, ?)",
                           [(k, owner, int(time.time())) for k in keys])
    return dict(action=action, owner=owner, keys=keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--owner", default=os.environ.get("CODEX_THREAD_ID"),
                        help="root chat ID (defaults to CODEX_THREAD_ID)")
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("claim", "release", "status", "transfer"):
        sub = actions.add_parser(name)
        sub.add_argument("keys", nargs="*" if name == "status" else "+")
        if name == "transfer":
            sub.add_argument("--from-owner", required=True)
    args = parser.parse_args()
    try:
        result = coordinate(args.registry, args.action, args.keys, args.owner,
                            getattr(args, "from_owner", None))
    except Conflict as exc:
        print(f"Claim conflict: {exc}", file=sys.stderr)
        return 3
    except (OSError, sqlite3.Error, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
