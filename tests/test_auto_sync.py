import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts.auto_sync import Settings, synchronize


class AutoSyncTests(unittest.TestCase):
    def git(self, directory, *arguments):
        result = subprocess.run(["git", "-C", str(directory), *arguments], check=True, capture_output=True, text=True, timeout=10)
        return result.stdout.strip()

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.remote = self.base / "remote.git"
        self.publisher = self.base / "publisher"
        self.repo = self.base / "mac"
        subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(self.remote)], check=True, capture_output=True, timeout=10)
        subprocess.run(["git", "clone", str(self.remote), str(self.publisher)], check=True, capture_output=True, timeout=10)
        self.git(self.publisher, "config", "user.name", "Fixture")
        self.git(self.publisher, "config", "user.email", "fixture@localhost")
        (self.publisher / "state.txt").write_text("old\n")
        self.git(self.publisher, "add", ".")
        self.git(self.publisher, "commit", "-m", "Initial fixture")
        self.git(self.publisher, "push", "origin", "main")
        subprocess.run(["git", "clone", str(self.remote), str(self.repo)], check=True, capture_output=True, timeout=10)
        self.initial = self.git(self.repo, "rev-parse", "HEAD")
        self.settings = Settings(self.repo, self.base / "home", "test", "fixture-uv", "fixture-chezmoi")
        self.calls = []
        self.fail_candidate = False
        self.fail_verify = False

    def publish(self):
        (self.publisher / "state.txt").write_text("new\n")
        self.git(self.publisher, "commit", "-am", "Update fixture")
        self.git(self.publisher, "push", "origin", "main")
        return self.git(self.publisher, "rev-parse", "HEAD")

    def execute_fixture(self, settings, arguments):
        self.calls.append(arguments)
        if arguments[0] == "git":
            return self.git(settings.repo, *arguments[1:])
        if arguments[0] == settings.chezmoi:
            if "data" in arguments:
                return json.dumps({"chezmoi": {"workingTree": str(settings.repo)}, "toolkitDevice": "test"})
            if "verify" in arguments and self.fail_verify:
                raise RuntimeError("Local Skill drift")
            return ""
        if arguments[0] == settings.uv:
            if any(argument.endswith("/validate.py") for argument in arguments):
                candidate = Path(arguments[arguments.index("--project") + 1])
                self.assertEqual((candidate / "state.txt").read_text(), "new\n")
                self.assertEqual((settings.repo / "state.txt").read_text(), "old\n")
                if self.fail_candidate:
                    raise RuntimeError("Candidate validation failed")
            return ""
        raise AssertionError(arguments)

    def test_valid_update_is_fast_forwarded_after_candidate_validation(self):
        upstream = self.publish()
        result = synchronize(self.settings, self.execute_fixture)
        self.assertEqual(result, {"result": "updated", "commit": upstream})
        self.assertEqual((self.repo / "state.txt").read_text(), "new\n")
        self.assertEqual(len(self.git(self.repo, "worktree", "list", "--porcelain").split("worktree ")) - 1, 1)

    def test_dirty_working_copy_is_not_fetched_or_overwritten(self):
        self.publish()
        (self.repo / "state.txt").write_text("local edit\n")
        with self.assertRaisesRegex(RuntimeError, "uncommitted"):
            synchronize(self.settings, self.execute_fixture)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), self.initial)
        self.assertEqual((self.repo / "state.txt").read_text(), "local edit\n")
        self.assertFalse(any("fetch" in args for args in self.calls))

    def test_local_skill_drift_stops_before_network_fetch(self):
        self.fail_verify = True
        with self.assertRaisesRegex(RuntimeError, "Skill drift"):
            synchronize(self.settings, self.execute_fixture)
        self.assertFalse(any("fetch" in args for args in self.calls))

    def test_invalid_candidate_leaves_current_source_and_worktrees_intact(self):
        self.publish()
        self.fail_candidate = True
        with self.assertRaisesRegex(RuntimeError, "Candidate validation failed"):
            synchronize(self.settings, self.execute_fixture)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), self.initial)
        self.assertEqual((self.repo / "state.txt").read_text(), "old\n")
        self.assertEqual(len(self.git(self.repo, "worktree", "list", "--porcelain").split("worktree ")) - 1, 1)

    def test_local_commit_is_not_rebased_or_pushed(self):
        self.publish()
        self.git(self.repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost", "commit", "--allow-empty", "-m", "Local change")
        local = self.git(self.repo, "rev-parse", "HEAD")
        with self.assertRaises(subprocess.CalledProcessError):
            synchronize(self.settings, self.execute_fixture)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), local)
        self.assertFalse(any("merge" in args or "push" in args for args in self.calls))

    def test_branch_change_during_final_validation_is_not_merged(self):
        self.publish()
        checks = 0

        def switch_during_check(settings, arguments):
            nonlocal checks
            if arguments[0] == settings.uv and "check" in arguments:
                checks += 1
                if checks == 2:
                    self.git(self.repo, "switch", "-c", "concurrent-work")
            return self.execute_fixture(settings, arguments)

        with self.assertRaisesRegex(RuntimeError, "Working branch/commit changed"):
            synchronize(self.settings, switch_during_check)
        self.assertEqual(self.git(self.repo, "branch", "--show-current"), "concurrent-work")
        self.assertEqual(self.git(self.repo, "rev-parse", "main"), self.initial)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), self.initial)
        self.assertFalse(any("merge" in args for args in self.calls))


if __name__ == "__main__":
    unittest.main()
