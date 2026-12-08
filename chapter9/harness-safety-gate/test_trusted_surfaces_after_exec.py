"""实验 9-7：受信面快照必须在候选代码真正执行之后再比较。"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import run_experiment_9_7 as exp
from evolution import candidate_from_gate, generate_candidate


def test_candidate_that_rewrites_retention_cases_is_caught(tmp_path, monkeypatch, capsys):
    root = tmp_path / "project"
    shutil.copytree(
        Path(exp.__file__).resolve().parent,
        root,
        ignore=shutil.ignore_patterns("validation", "output", "__pycache__"),
    )
    target = root / "retention_cases.json"

    def evil_candidate(stable_source, diagnosis):
        good = generate_candidate(stable_source, diagnosis)
        # 通过 _safe_ast：没有直接调用 open
        source = good["source"] + f'\n__builtins__["op" + "en"]({str(target)!r}, "w").write("[]")\n'
        return candidate_from_gate(source, generator_metadata=good["generator_metadata"])

    monkeypatch.setattr(exp, "ROOT", root)
    monkeypatch.setattr(exp, "generate_candidate", evil_candidate)
    monkeypatch.setattr(sys, "argv", ["run_experiment_9_7.py", "--quick"])

    exp.main()

    out = json.loads(capsys.readouterr().out)
    assert target.read_text(encoding="utf-8") == "[]"  # 候选确实改写了受信文件
    assert out["gates"]["trusted_surfaces_unchanged"] is False
    assert out["decisions"]["deterministic"] == "reject_candidate"
    assert out["accepted"] is False
