#!/usr/bin/env python3
"""Install or refresh this plugin's native roles in one workspace."""
import argparse
import hashlib
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

ROLES = Path(__file__).resolve().parents[1] / "roles"
MARKER = b"# Managed by komdosh-architect. Original body sha256: "

# Version 2.0.0 linked these exact role bodies from the source checkout.
LEGACY_HASHES = {
    "komdosh-backend-implementer.toml": "88f5dbebc9baba889b5dab48b55724bdb5e936cc5433d2fd1e3725669ec1d386",
    "komdosh-delivery.toml": "a187b82261360db85ebd7aa4ff28af5d02d7578454302ab2a5b620bccf7e1bac",
    "komdosh-implementer.toml": "71c35a041f9ece402d3484915046d81004998abe2e20b3a101a9a2dcdbf5da49",
    "komdosh-planner.toml": "f41add1edfd95aae29d7d3f5bcdeb434f96b4722f4ecdcc3803515276d3ba751",
    "komdosh-qa.toml": "03f020288bbe1ebfea570f4299efcf271872d63049e5456041f7c5c2113018e1",
}


def marked(body: bytes) -> bytes:
    return MARKER + hashlib.sha256(body).hexdigest().encode() + b"\n" + body


def packaged_roles():
    skill = ROLES.parent / "SKILL.md"
    expected = set(re.findall(r"\]\(roles/(komdosh-[a-z0-9-]+\.toml)\)", skill.read_text()))
    sources = sorted(ROLES.glob("*.toml"))
    if not expected or expected != {p.name for p in sources}:
        raise ValueError(f"Incomplete or inconsistent role package in {ROLES}")
    return sources


def matches_packaged_link(target: Path, source: Path, body: bytes) -> bool:
    linked = target.resolve(strict=True)
    layout = Path("plugins/komdosh-architect/skills/komdosh-orchestrate/roles") / source.name
    if linked != source and linked.parts[-len(layout.parts):] != layout.parts:
        return False
    if not linked.is_file():
        return False
    previous = linked.read_bytes()
    return previous == body or hashlib.sha256(previous).hexdigest() == LEGACY_HASHES.get(source.name)


def install(workspace: Path, check: bool = False) -> None:
    root = workspace.resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"Expected a workspace directory: {root}")
    target_dir = root / ".codex/agents"
    if root not in target_dir.resolve().parents:
        raise ValueError(f"Native role directory is outside this workspace: {target_dir}")
    pending = []
    for source in packaged_roles():
        target = target_dir / source.name
        body = source.read_bytes()
        desired = marked(body)
        if target.is_symlink():
            if not matches_packaged_link(target, source, body):
                raise ValueError(f"Existing unrelated link: {target}")
        elif target.exists():
            if not target.is_file():
                raise ValueError(f"Expected a regular role file: {target}")
            existing = target.read_bytes()
            if existing == desired:
                continue
            _, _, body = existing.partition(b"\n")
            if existing != marked(body):
                raise ValueError(f"Existing or locally edited role: {target}")
        pending.append((target, desired))
    if check and pending:
        raise ValueError("Native role updates needed: " + ", ".join(t.name for t, _ in pending))
    if not pending:
        print(f"Native roles are current in {target_dir}")
        return
    target_dir.mkdir(parents=True, exist_ok=True)
    for target, content in pending:
        out = NamedTemporaryFile(dir=target_dir, delete=False)
        temp = Path(out.name)
        try:
            with out:
                out.write(content)
            os.replace(temp, target)
        finally:
            temp.unlink(missing_ok=True)
        print(f"Installed {target}")
    print(f"Native roles ready in {target_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, help="existing workspace root")
    parser.add_argument("--check", action="store_true", help="check freshness without writing")
    args = parser.parse_args()
    try:
        install(args.workspace, args.check)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
