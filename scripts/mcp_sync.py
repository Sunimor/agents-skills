#!/usr/bin/env python3
"""Project Git-owned MCP entries without replacing providers or application state."""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import tomllib
from urllib.parse import urlsplit

import tomlkit

ROOT = Path(__file__).resolve().parents[1]
STATE_VERSION = 1


def read_json(path):
    return json.loads(path.read_text())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def expand(value, variables):
    if isinstance(value, dict):
        return {key: expand(item, variables) for key, item in value.items()}
    if isinstance(value, list):
        return [expand(item, variables) for item in value]
    if not isinstance(value, str):
        return value

    def substitute(match):
        key = match.group(1)
        if key.startswith("ENV:"):
            return os.environ[key[4:]]
        return variables[key]

    result = re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_:]*)\}", substitute, value)
    if "${" in result:
        raise ValueError("Unresolved configuration variable")
    return result


def binding_key(binding):
    return binding["agent"], binding["target"], binding.get("project"), binding["id"]


def validate_binding(binding, home):
    targets = {"codex": home / ".codex/config.toml", "claude": home / ".claude.json"}
    if binding["agent"] not in targets or Path(binding["target"]) != targets[binding["agent"]]:
        raise ValueError("Only the declared Codex/Claude MCP configuration targets are supported")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", binding["id"]):
        raise ValueError("Invalid MCP identifier")
    if Path(binding["target"]).is_symlink():
        raise ValueError("MCP target is a symlink; configure ownership explicitly")


def desired_bindings(root, device_id, home):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", device_id):
        raise ValueError("Invalid device identifier")
    device = read_json(root / "devices" / f"{device_id}.json")
    if device["schema_version"] != 1 or device["platform"] != sys.platform:
        raise ValueError("Device schema/platform does not match this host")
    registry = read_json(root / "registry/mcp.json")
    if registry["schema_version"] != 1:
        raise ValueError("Unsupported MCP registry schema")
    variables = {**device["variables"], "HOME": str(home)}
    result = []
    for binding in device["mcp"]:
        tool = registry["mcp"][binding["id"]]
        if tool["owner"] != "toolkit" or sys.platform not in tool["platforms"]:
            raise ValueError(f"Cannot manage MCP {binding['id']} on this device")
        item = expand(binding, variables)
        item["config"] = expand(tool["config"], variables)
        validate_binding(item, home)
        if tool["transport"] == "stdio":
            if not isinstance(item["config"]["command"], str) or "url" in item["config"]:
                raise ValueError("Invalid stdio MCP configuration")
        elif tool["transport"] == "streamable-http":
            url = urlsplit(item["config"]["url"])
            if url.scheme not in {"http", "https"} or not url.netloc or "command" in item["config"]:
                raise ValueError("Invalid remote MCP configuration")
        else:
            raise ValueError("Unsupported MCP transport")
        if item["agent"] == "codex" and "type" in item["config"]:
            raise ValueError("Codex definitions must not contain a native JSON type field")
        result.append(item)
    keys = [binding_key(item) for item in result]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate MCP binding")
    return result


def config_map(document, binding):
    if binding["agent"] == "codex":
        if binding.get("project"):
            raise ValueError("Project-scoped Codex entries are not implemented")
        if "mcp_servers" not in document:
            document["mcp_servers"] = {}
        return document["mcp_servers"]
    if binding["agent"] == "claude":
        scope = document["projects"][binding["project"]] if binding.get("project") else document
        if "mcpServers" not in scope:
            scope["mcpServers"] = {}
        return scope["mcpServers"]
    raise ValueError(f"Unsupported Agent: {binding['agent']}")


def parse(text, agent):
    if agent == "codex":
        return tomllib.loads(text)
    if agent == "claude":
        return json.loads(text)
    raise ValueError(f"Unsupported Agent: {agent}")


def without_managed(document, bindings):
    other = deepcopy(document)
    for binding in bindings:
        config_map(other, binding).pop(binding["id"], None)
    return other


def plan(desired, previous):
    desired_by_key = {binding_key(item): item for item in desired}
    previous_by_key = {binding_key(item): item for item in previous}
    grouped = {}
    for key in sorted(desired_by_key.keys() | previous_by_key.keys(), key=str):
        binding = desired_by_key.get(key, previous_by_key.get(key))
        grouped.setdefault(binding["target"], []).append(binding)
    changes = []
    for target, bindings in grouped.items():
        path = Path(target)
        if path.is_symlink():
            raise ValueError(f"Refusing to replace symlink: {path}")
        original = path.read_bytes()
        agents = {binding["agent"] for binding in bindings}
        if len(agents) != 1:
            raise ValueError("Multiple formats target the same file")
        agent = bindings[0]["agent"]
        before = parse(original.decode(), agent)
        document = tomlkit.parse(original.decode()) if agent == "codex" else deepcopy(before)
        changed = False
        for binding in bindings:
            key = binding_key(binding)
            mapping = config_map(document, binding)
            current = mapping.get(binding["id"])
            wanted = desired_by_key[key]["config"] if key in desired_by_key else None
            if current == wanted:
                continue
            last = previous_by_key.get(key)
            if (last is not None and (current is None or digest(current) != last["digest"])) or (last is None and current is not None):
                raise ValueError(f"Local MCP edit conflicts with Git: {binding['id']} in {target}")
            if wanted is None:
                mapping.pop(binding["id"], None)
            else:
                mapping[binding["id"]] = wanted
            changed = True
        if not changed:
            continue
        output = tomlkit.dumps(document) if agent == "codex" else json.dumps(document, ensure_ascii=False, indent=2) + "\n"
        after = parse(output, agent)
        if without_managed(before, bindings) != without_managed(after, bindings):
            raise AssertionError("Non-MCP settings would change; refusing to write")
        changes.append((path, original, output.encode()))
    return changes


def atomic_write(path, data, expected=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o600
    fd, temporary = tempfile.mkstemp(prefix=".agent-toolkit-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if expected is not None and path.read_bytes() != expected:
            raise RuntimeError(f"Configuration changed concurrently: {path}")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def synchronize(root, device_id, home, apply):
    state_dir = home / ".local/state/agent-toolkit"
    state_path = state_dir / "mcp-state.json"
    previous = []
    if state_path.exists():
        state = read_json(state_path)
        if state["schema_version"] != STATE_VERSION or state["device"] != device_id:
            raise ValueError("MCP ownership state does not match this device")
        previous = state["bindings"]
        for binding in previous:
            validate_binding(binding, home)
            if not re.fullmatch(r"[0-9a-f]{64}", binding["digest"]):
                raise ValueError("Invalid MCP ownership digest")
        if len({binding_key(binding) for binding in previous}) != len(previous):
            raise ValueError("Duplicate binding in MCP ownership state")
    desired = desired_bindings(root, device_id, home)
    changes = plan(desired, previous)
    for path, _, _ in changes:
        print(f"MCP entries would change: {path}")
    if not apply:
        print(f"Managed bindings: {len(desired)}; files requiring changes: {len(changes)}")
        return len(changes)
    state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    state_dir.chmod(0o700)
    if changes:
        backup = state_dir / "backups" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
        backup.mkdir(parents=True, mode=0o700)
        for number, (path, original, _) in enumerate(changes):
            atomic_write(backup / f"{number}-{path.name}", original)
        for path, original, output in changes:
            atomic_write(path, output, expected=original)
    records = [{**{key: value for key, value in item.items() if key != "config"}, "digest": digest(item["config"])} for item in desired]
    output = json.dumps({"schema_version": STATE_VERSION, "device": device_id, "bindings": records}, indent=2).encode() + b"\n"
    if not state_path.exists() or state_path.read_bytes() != output:
        atomic_write(state_path, output)
    print(f"MCP sync complete: {len(desired)} bindings; {len(changes)} files changed")
    return len(changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["diff", "apply", "check"])
    parser.add_argument("--device", required=True)
    args = parser.parse_args()
    changes = synchronize(ROOT, args.device, Path.home(), args.action == "apply")
    if args.action == "check" and changes:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
