"""--reuse-worktree in chapter9/hermes-self-evolution/run_experiment_9_8.py.

`git checkout --detach PINNED` keeps uncommitted edits and untracked files,
so a reused worktree used to carry the previous run's patch and report into
the next run's evidence.
"""

import json
import subprocess
import sys
from pathlib import Path

EXPERIMENT = Path(__file__).resolve().parent.parent / "chapter9" / "hermes-self-evolution"
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))

import run_experiment_9_8 as exp


def git(*args, cwd):
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=cwd, check=True, capture_output=True, text=True,
    ).stdout.strip()


def test_reused_worktree_starts_clean(monkeypatch, tmp_path):
    upstream = tmp_path / "upstream"
    upstream.mkdir()
    git("init", "-q", cwd=upstream)
    (upstream / "agent.py").write_text("print('pinned')\n", encoding="utf-8")
    (upstream / ".gitignore").write_text(".venv/\n", encoding="utf-8")
    git("add", "agent.py", ".gitignore", cwd=upstream)
    git("commit", "-q", "-m", "pinned", cwd=upstream)
    pinned = git("rev-parse", "HEAD", cwd=upstream)

    root = tmp_path / "root"
    root.mkdir()
    (root / "task.md").write_text("audit yourself\n", encoding="utf-8")
    monkeypatch.setattr(exp, "ROOT", root)
    monkeypatch.setattr(exp, "REPO_URL", str(upstream))
    monkeypatch.setattr(exp, "PINNED_COMMIT", pinned)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")

    agent_actions = []
    real_run = exp.run

    def fake_run(command, **kwargs):
        if command[0] == "uv":  # Hermes itself: apply this run's canned edits
            if "chat" in command:
                agent_actions.pop(0)(kwargs["cwd"])
            return subprocess.CompletedProcess(command, 0, stdout="")
        return real_run(command, **kwargs)

    monkeypatch.setattr(exp, "run", fake_run)

    def edit_and_report(source):
        (source / "agent.py").write_text("print('edited by run 1')\n", encoding="utf-8")
        (source / "BOOK_SELF_EVOLUTION_REPORT.md").write_text("run 1 report\n", encoding="utf-8")
        (source / ".venv").mkdir()  # stands in for the `uv sync` environment
        (source / ".venv" / "marker").write_text("", encoding="utf-8")

    agent_actions.append(edit_and_report)
    monkeypatch.setattr(sys, "argv", ["run_experiment_9_8.py", "--run-id", "r1", "--skip-install"])
    assert exp.main() == 0

    agent_actions.append(lambda source: None)  # run 2 changes nothing
    monkeypatch.setattr(
        sys, "argv",
        ["run_experiment_9_8.py", "--run-id", "r2", "--reuse-worktree", "--skip-install"],
    )
    assert exp.main() == 0

    run2 = root / "validation" / "r2"
    manifest = json.loads((run2 / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["git_status"] == []
    assert manifest["report_present"] is False
    assert not (run2 / "BOOK_SELF_EVOLUTION_REPORT.md").exists()
    assert (run2 / "hermes-self-evolution.patch").read_text(encoding="utf-8") == ""
    # Ignored files survive, so --skip-install still finds the environment.
    assert (root / "worktree" / "hermes-agent" / ".venv" / "marker").exists()
