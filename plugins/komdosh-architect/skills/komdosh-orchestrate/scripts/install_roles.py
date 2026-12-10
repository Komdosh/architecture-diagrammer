#!/usr/bin/env python3
"""Install or refresh this plugin's native roles in one workspace."""
import argparse
import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

ROLES = Path(__file__).resolve().parents[1] / "roles"
MARKER = b"# Managed by komdosh-architect. Original body sha256: "


def marked(body: bytes) -> bytes:
    return MARKER + hashlib.sha256(body).hexdigest().encode() + b"\n" + body


def install(workspace: Path) -> None:
    root = workspace.resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"Expected a workspace directory: {root}")
    target_dir = root / ".codex/agents"
    pending = []
    for source in sorted(ROLES.glob("*.toml")):
        target = target_dir / source.name
        desired = marked(source.read_bytes())
        if target.is_symlink():
            if target.resolve() != source:
                raise ValueError(f"Existing unrelated link: {target}")
        elif target.exists():
            existing = target.read_bytes()
            if existing == desired:
                continue
            _, _, body = existing.partition(b"\n")
            if existing != marked(body):
                raise ValueError(f"Existing or locally edited role: {target}")
        pending.append((target, desired))
    target_dir.mkdir(parents=True, exist_ok=True)
    for target, content in pending:
        with NamedTemporaryFile(dir=target_dir, delete=False) as out:
            temp = Path(out.name)
            try:
                out.write(content)
                out.flush()
                os.replace(temp, target)
            finally:
                temp.unlink(missing_ok=True)
        print(f"Installed {target}")
    print(f"Native roles ready in {target_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, help="existing workspace root")
    try:
        install(parser.parse_args().workspace)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
