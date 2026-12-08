from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import tomllib
import unittest

import tomlkit

from scripts import mcp_sync as sync


class McpSyncTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.home = self.base / "home"
        self.root = self.base / "source"
        (self.home / ".codex").mkdir(parents=True)
        (self.root / "registry").mkdir(parents=True)
        (self.root / "devices").mkdir()
        self.codex = self.home / ".codex/config.toml"
        self.claude = self.home / ".claude.json"
        self.codex.write_text('# retain this comment\nmodel = "existing-model"\n[model_providers.existing]\nbase_url = "https://provider.invalid"\n[mcp_servers.app_owned]\ncommand = "application-runtime"\n[mcp_servers.scope]\ncommand = "existing-runtime"\nargs = ["first"]\n')
        self.claude.write_text(json.dumps({"userID": "existing-user", "projects": {str(self.home / "project"): {"hasTrustDialogAccepted": True, "mcpServers": {"search": {"type": "http", "url": "https://search.invalid/mcp"}}}, "unrelated-project": {"session": "keep-me"}}}))
        self.registry = {"schema_version": 1, "mcp": {
            "scope": {"owner": "toolkit", "platforms": [sys.platform], "transport": "stdio", "config": {"command": "existing-runtime", "args": ["first"]}},
            "search": {"owner": "toolkit", "platforms": [sys.platform], "transport": "streamable-http", "config": {"type": "http", "url": "https://search.invalid/mcp"}},
        }}
        self.device = {"schema_version": 1, "platform": sys.platform, "variables": {}, "mcp": [
            {"id": "scope", "agent": "codex", "target": "${HOME}/.codex/config.toml"},
            {"id": "search", "agent": "claude", "target": "${HOME}/.claude.json", "project": "${HOME}/project"},
        ]}
        self.save()

    def save(self):
        (self.root / "registry/mcp.json").write_text(json.dumps(self.registry))
        (self.root / "devices/test.json").write_text(json.dumps(self.device))

    def apply(self):
        return sync.synchronize(self.root, "test", self.home, True)

    def test_initial_adoption_does_not_rewrite_agent_files(self):
        before = self.codex.read_bytes(), self.claude.read_bytes()
        self.assertEqual(self.apply(), 0)
        self.assertEqual(self.apply(), 0)
        self.assertEqual(before, (self.codex.read_bytes(), self.claude.read_bytes()))

    def test_updates_preserve_provider_comments_and_application_mcp(self):
        self.apply()
        before = tomllib.loads(self.codex.read_text())
        self.registry["mcp"]["scope"]["config"]["args"] = ["second", "--flag"]
        self.save()
        self.assertEqual(self.apply(), 1)
        after = tomllib.loads(self.codex.read_text())
        self.assertEqual(after["model_providers"], before["model_providers"])
        self.assertEqual(after["mcp_servers"]["app_owned"], before["mcp_servers"]["app_owned"])
        self.assertEqual(after["mcp_servers"]["scope"]["args"], ["second", "--flag"])
        self.assertTrue(self.codex.read_text().startswith("# retain this comment\n"))

    def test_local_conflict_prevents_all_planned_writes(self):
        self.apply()
        self.registry["mcp"]["search"]["config"]["url"] = "https://updated.invalid/mcp"
        self.registry["mcp"]["scope"]["config"]["args"] = ["git-change"]
        self.save()
        self.codex.write_text(self.codex.read_text().replace('args = ["first"]', 'args = ["local-change"]'))
        before = self.claude.read_bytes()
        with self.assertRaisesRegex(ValueError, "Local MCP edit conflicts"):
            self.apply()
        self.assertEqual(self.claude.read_bytes(), before)

    def test_removed_binding_removes_only_owned_mcp(self):
        self.apply()
        self.device["mcp"] = [item for item in self.device["mcp"] if item["id"] != "scope"]
        self.save()
        self.apply()
        document = tomllib.loads(self.codex.read_text())
        self.assertNotIn("scope", document["mcp_servers"])
        self.assertIn("app_owned", document["mcp_servers"])
        self.assertEqual(document["model"], "existing-model")

    def test_local_deletion_is_a_conflict_not_silently_reinstalled(self):
        self.apply()
        document = tomlkit.parse(self.codex.read_text())
        del document["mcp_servers"]["scope"]
        self.codex.write_text(tomlkit.dumps(document))
        before = self.codex.read_bytes()
        with self.assertRaisesRegex(ValueError, "Local MCP edit conflicts"):
            self.apply()
        self.assertEqual(self.codex.read_bytes(), before)

    def test_new_binding_can_be_installed_without_previous_state(self):
        document = tomlkit.parse(self.codex.read_text())
        del document["mcp_servers"]["scope"]
        self.codex.write_text(tomlkit.dumps(document))
        self.assertEqual(self.apply(), 1)
        self.assertEqual(tomllib.loads(self.codex.read_text())["mcp_servers"]["scope"]["args"], ["first"])

    def test_project_update_preserves_login_and_other_project_data(self):
        self.apply()
        before = json.loads(self.claude.read_text())
        self.registry["mcp"]["search"]["config"]["url"] = "https://updated.invalid/mcp"
        self.save()
        self.apply()
        after = json.loads(self.claude.read_text())
        expected = deepcopy(before)
        expected["projects"][str(self.home / "project")]["mcpServers"]["search"]["url"] = "https://updated.invalid/mcp"
        self.assertEqual(after, expected)

    def test_missing_variable_fails_without_writes(self):
        self.registry["mcp"]["scope"]["config"]["command"] = "${MISSING_RUNTIME}"
        self.save()
        before = self.codex.read_bytes()
        with self.assertRaises(KeyError):
            self.apply()
        self.assertEqual(before, self.codex.read_bytes())

    def test_invalid_target_and_malformed_toml_fail(self):
        self.device["mcp"][0]["target"] = "${HOME}/.codex/auth.json"
        self.save()
        with self.assertRaisesRegex(ValueError, "configuration targets"):
            self.apply()
        self.device["mcp"][0]["target"] = "${HOME}/.codex/config.toml"
        self.save()
        self.codex.write_text("broken = [")
        with self.assertRaises(tomllib.TOMLDecodeError):
            self.apply()


if __name__ == "__main__":
    unittest.main()
