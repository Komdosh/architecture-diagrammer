#!/usr/bin/env python3
"""Expose the checkout's packaged roles as native agents in a trusted workspace."""

import argparse
import os
from pathlib import Path


ROLES = (Path(__file__).resolve().parents[1] / "plugins/komdosh-architect"
         / "skills/komdosh-orchestrate/roles")


def link_roles(workspace: Path) -> None:
    root = workspace.resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"Expected a workspace directory: {root}")
    target_dir = root / ".codex/agents"
    pending = []
    for source in sorted(ROLES.glob("*.toml")):
        target = target_dir / source.name
        if target.is_symlink() and target.resolve() == source:
            continue
        if target.is_symlink() or target.exists():
            raise FileExistsError(f"Existing role at {target}. Resolve the conflict first.")
        pending.append((source, target))
    target_dir.mkdir(parents=True, exist_ok=True)
    for source, target in pending:
        target.symlink_to(os.path.relpath(source, target_dir))
        print(f"Linked {target}")
    print(f"Native roles ready in {target_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, help="existing workspace root")
    args = parser.parse_args()
    try:
        link_roles(args.workspace)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
