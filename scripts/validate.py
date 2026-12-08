#!/usr/bin/env python3
"""Validate imported skill snapshots before publishing configuration changes."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    registry = json.loads((ROOT / "registry/skills.json").read_text())
    lock = json.loads((ROOT / "registry/skills.lock.json").read_text())
    if registry["schema_version"] != 1 or lock["schema_version"] != 1:
        raise ValueError("Unsupported Skill schema")
    if registry["skills"].keys() != lock["skills"].keys():
        raise ValueError("Skill registry and lock inventory differ")
    count = 0
    for name, metadata in registry["skills"].items():
        directory = (ROOT / metadata["path"]).resolve()
        if not directory.is_relative_to(ROOT) or not (directory / "SKILL.md").is_file():
            raise ValueError(f"Invalid Skill source: {name}")
        files = {}
        for path in sorted(directory.rglob("*")):
            if path.is_symlink():
                raise ValueError(f"Unexpected symlink inside Skill: {name}")
            if path.is_file():
                files[str(path.relative_to(directory))] = hashlib.sha256(path.read_bytes()).hexdigest()
        expected = lock["skills"][name]
        if files != expected["files"]:
            raise ValueError(f"Skill files differ from the recorded snapshot: {name}")
        digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        if digest != expected["content_sha256"]:
            raise ValueError(f"Invalid aggregate Skill hash: {name}")
        count += len(files)
    print(f"Skill snapshots verified: {len(registry['skills'])} Skills, {count} files")


if __name__ == "__main__":
    main()
