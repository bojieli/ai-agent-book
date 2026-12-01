"""训练回执：--data / --output-dir 指向项目外时，train() 不能在训练结束后才崩溃。

不需要 GPU：torch / transformers / peft / trl / datasets 全部用桩模块替换。
"""
from __future__ import annotations

import argparse
import json
import sys
import types

import pytest
import train_dpo


class _Trainer:
    def __init__(self, **kwargs):
        self.state = types.SimpleNamespace(log_history=[{"loss": 0.5}])

    def train(self):
        pass

    def save_model(self, path):
        pass


def _module(name, **attrs):
    module = types.ModuleType(name)
    module.__dict__.update(attrs)
    return module


@pytest.fixture
def fake_training_stack(monkeypatch):
    loader = types.SimpleNamespace(from_pretrained=lambda *a, **k: types.SimpleNamespace(config=types.SimpleNamespace()))
    for name, module in {
        "torch": _module("torch", bfloat16="bf16"),
        "transformers": _module("transformers", AutoModelForCausalLM=loader, AutoTokenizer=loader),
        "peft": _module("peft", LoraConfig=lambda **k: k),
        "trl": _module("trl", DPOConfig=lambda **k: k, DPOTrainer=_Trainer),
        "datasets": _module("datasets", Dataset=types.SimpleNamespace(from_list=list)),
    }.items():
        monkeypatch.setitem(sys.modules, name, module)


@pytest.mark.parametrize("where", ["outside", "relative"])
def test_receipt_written_for_paths_outside_or_relative(tmp_path, monkeypatch, fake_training_stack, where):
    project = (tmp_path / "project").resolve()
    project.mkdir()
    monkeypatch.setattr(train_dpo, "ROOT", project)
    row = {"prompt": "p", "chosen": "c", "rejected": "r"}
    if where == "outside":
        data = tmp_path / "elsewhere" / "pairs.jsonl"
        output_dir = tmp_path / "elsewhere" / "adapter"
    else:
        monkeypatch.chdir(project)
        data = project / "output" / "pairs.jsonl"
        output_dir = project / "output" / "adapter"
    data.parent.mkdir(parents=True)
    data.write_text(json.dumps(row) + "\n", encoding="utf-8")
    if where == "relative":
        data, output_dir = data.relative_to(project), output_dir.relative_to(project)

    train_dpo.train(argparse.Namespace(
        model="m", data=str(data), output_dir=str(output_dir), seed=1,
        epochs=1, gradient_accumulation=1, learning_rate=1e-5,
    ))

    latest = json.loads((project / "validation" / "latest.json").read_text(encoding="utf-8"))
    receipt = json.loads((project / latest["training_receipt"]).read_text(encoding="utf-8"))
    assert receipt["pair_count"] == 1
    if where == "relative":
        assert receipt["data"] == "output/pairs.jsonl"
        assert receipt["adapter_dir"] == "output/adapter"
