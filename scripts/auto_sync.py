"""Unattended Mac sync: detect drift, validate a candidate, then fast-forward."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib

from scripts.mcp_sync import atomic_write

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    repo: Path
    home: Path
    device: str
    uv: str
    chezmoi: str


def execute(settings, arguments):
    environment = {**os.environ, "HOME": str(settings.home), "GIT_TERMINAL_PROMPT": "0"}
    result = subprocess.run(arguments, cwd=settings.repo, env=environment, capture_output=True, text=True, timeout=60)
    if result.returncode:
        sys.stderr.write(result.stdout + result.stderr)
        result.check_returncode()
    return result.stdout.strip()


def python_command(settings, root, module, *arguments):
    return [settings.uv, "run", "--locked", "--project", str(root), "python", str(root / "scripts" / f"{module}.py"), *arguments]


def require_checkout(settings, run, revision):
    if run(settings, ["git", "branch", "--show-current"]) != "main" or run(settings, ["git", "rev-parse", "HEAD"]) != revision:
        raise RuntimeError("Working branch/commit changed during automatic synchronization")


@contextmanager
def candidate_tree(settings, run, revision):
    with tempfile.TemporaryDirectory(prefix="agent-toolkit-candidate-") as directory:
        candidate = Path(directory) / "source"
        run(settings, ["git", "worktree", "add", "--quiet", "--detach", str(candidate), revision])
        try:
            yield candidate
        finally:
            # This is only the temporary worktree created above, including its uv environment.
            run(settings, ["git", "worktree", "remove", "--force", str(candidate)])


def synchronize(settings, run):
    if run(settings, ["git", "status", "--porcelain"]):
        raise RuntimeError("Working copy has uncommitted changes; automatic sync stopped")
    if run(settings, ["git", "branch", "--show-current"]) != "main":
        raise RuntimeError("Automatic sync requires the main branch")
    data = json.loads(run(settings, [settings.chezmoi, "data", "--format", "json"]))
    if Path(data["chezmoi"]["workingTree"]).resolve() != settings.repo.resolve() or data["toolkitDevice"] != settings.device:
        raise RuntimeError("chezmoi source/device differs from the configured automatic sync")
    # Check deployed files against the current source before fetching a new version.
    run(settings, [settings.chezmoi, "verify"])
    run(settings, python_command(settings, settings.repo, "mcp_sync", "check", "--device", settings.device))
    run(settings, ["git", "fetch", "--quiet", "--no-tags", "origin", "main"])
    current = run(settings, ["git", "rev-parse", "HEAD"])
    upstream = run(settings, ["git", "rev-parse", "origin/main"])
    run(settings, ["git", "merge-base", "--is-ancestor", current, upstream])
    if current == upstream:
        require_checkout(settings, run, current)
        return {"result": "up-to-date", "commit": current}
    with candidate_tree(settings, run, upstream) as candidate:
        run(settings, python_command(settings, candidate, "validate"))
        run(settings, python_command(settings, candidate, "mcp_sync", "diff", "--device", settings.device))
        run(settings, [settings.chezmoi, "--source", str(candidate), "apply", "--dry-run", "--no-tty"])
    # Recheck after validation: never autostash, rebase, force, or overwrite local edits.
    if run(settings, ["git", "status", "--porcelain"]):
        raise RuntimeError("Working copy changed during candidate validation")
    run(settings, [settings.chezmoi, "verify"])
    run(settings, python_command(settings, settings.repo, "mcp_sync", "check", "--device", settings.device))
    require_checkout(settings, run, current)
    run(settings, ["git", "merge", "--ff-only", "--quiet", upstream])
    require_checkout(settings, run, upstream)
    run(settings, [settings.chezmoi, "apply", "--no-tty"])
    run(settings, [settings.chezmoi, "verify"])
    run(settings, python_command(settings, settings.repo, "mcp_sync", "check", "--device", settings.device))
    require_checkout(settings, run, upstream)
    return {"result": "updated", "commit": upstream}


def main():
    if sys.platform != "darwin":
        raise RuntimeError("This automatic sync entry point is for the current Mac")
    home = Path.home()
    local = tomllib.loads((home / ".config/chezmoi/chezmoi.toml").read_text())
    settings = Settings(ROOT, home, local["data"]["toolkitDevice"], local["data"]["toolkitUv"], "/opt/homebrew/bin/chezmoi")
    state = home / ".local/state/agent-toolkit"
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (state / "auto-sync.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("Another automatic sync is running") from error
        timestamp = datetime.now(timezone.utc).isoformat()
        try:
            report = {**synchronize(settings, execute), "started_at": timestamp}
        except Exception as error:
            report = {"result": "failed", "started_at": timestamp, "error": f"{type(error).__name__}: {error}"}
            atomic_write(state / "auto-sync-last.json", json.dumps(report, indent=2).encode() + b"\n")
            raise
        atomic_write(state / "auto-sync-last.json", json.dumps(report, indent=2).encode() + b"\n")
        print(json.dumps(report))


if __name__ == "__main__":
    main()
