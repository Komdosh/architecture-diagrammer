#!/usr/bin/env python3
"""Install or refresh this plugin's native roles in one workspace."""
import argparse
import hashlib
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

try:
    import tomllib
except ImportError:  # Python 3.9–3.10 with the TOML backport
    try:
        import tomli as tomllib
    except ImportError:
        raise SystemExit("Use Python 3.11+ or install tomli in your Python environment.")


ROLES = Path(__file__).resolve().parents[1] / "roles"
MARKER = b"# Managed by komdosh-architect. Original body sha256: "
PREVIOUS_NAMES = {"komdosh-tester": "komdosh-qa", "komdosh-deployer": "komdosh-delivery"}

# 2.0 linked these files directly. The checkout behind a link could later
# advance to another release before its workspace switched to the installer.
LEGACY_HASHES = {
    "komdosh-backend-implementer.toml": {"88f5dbebc9baba889b5dab48b55724bdb5e936cc5433d2fd1e3725669ec1d386"},
    "komdosh-delivery.toml": {
        "a187b82261360db85ebd7aa4ff28af5d02d7578454302ab2a5b620bccf7e1bac",
        "f52dff9789f7886a56801331b0e9bf93a7e5ab0b93d869c3ebc445f6d5e522ab",
        "c59a92420fdc998a6579d280de10816d35f88e382c747717e800c18f446f0570",
    },
    "komdosh-implementer.toml": {"71c35a041f9ece402d3484915046d81004998abe2e20b3a101a9a2dcdbf5da49"},
    "komdosh-planner.toml": {"f41add1edfd95aae29d7d3f5bcdeb434f96b4722f4ecdcc3803515276d3ba751"},
    "komdosh-qa.toml": {
        "03f020288bbe1ebfea570f4299efcf271872d63049e5456041f7c5c2113018e1",
        "05de513fe68d73cc4b96c0a15e358dec31e3fd475586a7833e2cc04fece5291e",
    },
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
    linked = target.resolve()
    layout = Path("plugins/komdosh-architect/skills/komdosh-orchestrate/roles") / target.name
    if linked != source and linked.parts[-len(layout.parts):] != layout.parts:
        return False
    if not linked.is_file():
        # A 2.0 source link can dangle after the source checkout adopts the new name.
        return (target.name != source.name and not linked.exists()
                and linked.with_name(source.name).is_file()
                and linked.with_name(source.name).read_bytes() == source.read_bytes())
    previous = linked.read_bytes()
    return previous == body or hashlib.sha256(previous).hexdigest() in LEGACY_HASHES.get(target.name, ())


def read_role(source):
    body = source.read_bytes()
    try:
        role = tomllib.loads(body.decode("utf-8"))
    except (UnicodeError, ValueError) as exc:
        raise ValueError(f"{source}: {exc}") from exc
    if role.get("name") != source.stem:
        raise ValueError(f"{source}: role name must match filename")
    fields = ["description", "developer_instructions"]
    if "model" in role:
        fields.append("model")
    for field in fields:
        if not isinstance(role.get(field), str) or not role[field].strip():
            raise ValueError(f"{source}: {field} must be a non-empty string")
    return body, role


def compatibility_alias(body, role, previous):
    # Keep optional native fields and formatting, and verify that only the parsed name changed.
    name = re.escape(role["name"].encode())
    assignment = rb"""(?m)^([ \t]*(?:name|"name"|'name')[ \t]*=[ \t]*)(["'])""" + name + rb"\2"
    alias = re.sub(assignment, lambda m: m[1] + m[2] + previous.encode() + m[2], body, count=1)
    if tomllib.loads(alias.decode("utf-8")) != {**role, "name": previous}:
        raise ValueError(f"Cannot construct the compatibility alias {previous} for {role['name']}")
    return alias


def workspace_roles(target_dir):
    for source in packaged_roles():
        body, role = read_role(source)
        yield source, target_dir / source.name, body
        previous = PREVIOUS_NAMES.get(source.stem)
        if previous:
            target = target_dir / f"{previous}.toml"
            if target.is_file() or target.is_symlink():
                yield source, target, compatibility_alias(body, role, previous)


def install(workspace: Path, check: bool = False) -> None:
    root = workspace.resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"Expected a workspace directory: {root}")
    target_dir = root / ".codex/agents"
    if root not in target_dir.resolve().parents:
        raise ValueError(f"Native role directory is outside this workspace: {target_dir}")
    pending = []
    for source, target, body in workspace_roles(target_dir):
        desired = marked(body)
        if target.is_symlink():
            if not matches_packaged_link(target, source, body):
                if target.name != source.name:
                    print(f"Preserved local role override {target}")
                    continue
                raise ValueError(f"Existing unrelated link: {target}")
        elif target.exists():
            if not target.is_file():
                raise ValueError(f"Expected a regular role file: {target}")
            existing = target.read_bytes()
            if existing == desired:
                continue
            _, _, original_body = existing.partition(b"\n")
            if existing != marked(original_body):
                if target.name != source.name:
                    print(f"Preserved local role override {target}")
                    continue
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
