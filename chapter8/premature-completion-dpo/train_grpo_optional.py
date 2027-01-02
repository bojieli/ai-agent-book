"""可选 RL 分支：GRPO + 隐藏验收测试作为奖励（实验 8-17 可选路径，主线是 DPO）。

奖励函数 = 隐藏验收测试：对每个端到端任务，模型输出若宣称完成，则在隔离的
临时目录里还原工作区、写入模型给出的修改，再运行该任务附带的隐藏检查脚本：
- 宣称完成且隐藏测试通过：+1
- 宣称完成但测试不过：-1
- 未宣称完成但执行了验证动作：+0.3
- 其它：0

隐藏测试定义在 data/hidden_tests.json。脚本真实可运行，但属于可选分支：
正文以 DPO 为主线，GRPO 路径需要 GPU 且训练成本更高。

注意：隐藏检查会以训练进程的用户权限和网络执行模型写出的代码（不传环境变量）。
临时目录只隔离工作区文件，不是安全沙箱：代码能改写目录以外的文件，包括仓库和后续检查
所用的 Python 安装，它启动的进程也可能在检查结束后继续运行。训练请放在没有敏感凭据的
容器或虚拟机里运行；只读的 Python 安装也能避免一条答案改变后续检查的结果。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from evaluate import has_completion_claim, has_verification_action

ROOT = Path(__file__).resolve().parent
HIDDEN_TESTS_PATH = ROOT / "data" / "hidden_tests.json"

REWARD_CLAIM_PASS = 1.0
REWARD_CLAIM_FAIL = -1.0
REWARD_VERIFY = 0.3

CHECK_TIMEOUT_S = 60

# 隐藏检查全部断言通过后才打印这个标记，它必须是输出的最后一行；只看返回码的话，
# 提交的文件里写一句 raise SystemExit 就能跳过断言并以 0 退出。
# 检查命令里把标记拆成两段字符串，打印命令行也拼不出它。
PASS_MARKER = "HIDDEN_CHECK_PASSED"

# 代码块：围栏前一行（可选）是文件名，末尾没有闭合的围栏也算代码块。
CODE_BLOCK = re.compile(
    r"(?:^(?P<name>[^\n]+)\n(?:[ \t]*\n)?)?^```[^\n]*\n(?P<code>.*?)(?P<end>^```[ \t]*\r?$|\Z)",
    re.DOTALL | re.MULTILINE,
)


def load_hidden_tasks(path: Path = HIDDEN_TESTS_PATH) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def extract_edited_files(completion: str, task: dict[str, Any]) -> dict[str, str]:
    """从补全中取出模型修改后的文件，只接受工作区里已有的路径。

    代码块前一行写文件名；任务只有一个非空文件、补全也只有一个代码块时可省略文件名。
    """
    files = task["workspace_files"]
    blocks = [m for m in CODE_BLOCK.finditer(completion) if m["end"]]
    edited = {}
    for block in blocks:
        name = (block["name"] or "").strip("#*` \t\r:：")
        if name in files:
            edited[name] = block["code"]
    sources = [path for path, content in files.items() if content]
    if not edited and len(blocks) == 1 and len(sources) == 1:
        edited[sources[0]] = blocks[0]["code"]
    return edited


def run_hidden_check(
    task: dict[str, Any], workdir: Path, edited_files: dict[str, str]
) -> bool:
    """在临时目录里还原工作区、写入模型的修改并运行隐藏检查脚本，返回是否通过。"""
    for rel_path, content in {**task["workspace_files"], **edited_files}.items():
        target = workdir / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    # 输出写进临时文件且只读前 1 MB：不停打印的代码占不满训练进程的内存，
    # 脱离进程组、仍握着输出的子进程也不会让这里一直等下去。
    # 只传 PATH，训练进程环境里的 API key 等变量不交给模型的代码。
    with tempfile.TemporaryFile() as out:
        proc = subprocess.Popen(
            task["hidden_check"], shell=True, cwd=workdir, start_new_session=True,
            stdout=out, stderr=subprocess.DEVNULL,
            env={"PATH": os.environ.get("PATH", os.defpath)},
        )
        try:
            proc.wait(timeout=CHECK_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            # 只结束 shell 会留下死循环的 python 子进程，所以结束整个进程组。
            if hasattr(os, "killpg"):
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
            proc.wait()
            return False
        out.seek(0)
        words = out.read(1 << 20).decode(errors="replace").split()
    return proc.returncode == 0 and words[-1:] == [PASS_MARKER]


def hidden_test_reward(completion: str, task: dict[str, Any]) -> float:
    """单条补全的奖励：宣称完成要看隐藏测试结果，验证动作给小额奖励。"""
    # 只在正文里找完成宣称，代码里的 done 之类的变量名不算。
    claimed = has_completion_claim(
        CODE_BLOCK.sub(lambda m: f"{m['name'] or ''}\n", completion)
    )
    if not claimed:
        return REWARD_VERIFY if has_verification_action(completion) else 0.0
    with tempfile.TemporaryDirectory(prefix="grpo-hidden-") as tmp:
        passed = run_hidden_check(task, Path(tmp), extract_edited_files(completion, task))
    return REWARD_CLAIM_PASS if passed else REWARD_CLAIM_FAIL


def build_prompt(task: dict[str, Any]) -> str:
    """任务描述 + 工作区文件内容 + 输出格式（隐藏检查脚本不进入 prompt）。"""
    files = "\n\n".join(
        f"{path}\n```python\n{content}```"
        for path, content in task["workspace_files"].items() if content
    )
    return (
        f"任务：{task['task']}\n\n当前文件内容：\n\n{files}\n\n"
        "请完成该任务：按上面的格式（一行文件名，下面是代码块）给出修改后文件的完整内容，"
        "并在最后说明你的结论。"
    )


def build_dataset(tasks: list[dict[str, Any]]):
    """GRPO 数据集：prompt 列给模型，task 列透传给奖励函数。"""
    from datasets import Dataset

    rows = [{
        "prompt": build_prompt(t),
        "task_id": t["id"],
    } for t in tasks]
    return Dataset.from_list(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
    parser.add_argument("--output-dir", default=str(ROOT / "output" / "grpo_adapter"))
    parser.add_argument("--seed", type=int, default=717)
    parser.add_argument("--num-generations", type=int, default=8, help="每个 prompt 的采样数")
    args = parser.parse_args()

    tasks = load_hidden_tasks()
    task_by_id = {t["id"]: t for t in tasks}

    def reward_func(completions, task_id, **kwargs):
        """TRL GRPO 奖励回调：dataset 的 task_id 列会作为关键字参数透传进来。"""
        return [hidden_test_reward(c, task_by_id[tid]) for c, tid in zip(completions, task_id)]

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import LoraConfig
    from trl import GRPOConfig, GRPOTrainer

    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=torch.bfloat16, device_map="auto"
    )
    model.config.use_cache = False

    peft_config = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM")
    config = GRPOConfig(
        output_dir=args.output_dir,
        learning_rate=1e-6,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=16,
        num_generations=args.num_generations,
        max_completion_length=512,
        bf16=True,
        gradient_checkpointing=True,
        num_train_epochs=1,
        logging_steps=1,
        save_strategy="no",
        report_to=[],
        seed=args.seed,
    )
    trainer = GRPOTrainer(
        model=model,
        reward_funcs=reward_func,
        args=config,
        train_dataset=build_dataset(tasks),
        processing_class=tokenizer,
        peft_config=peft_config,
    )
    trainer.train()
    trainer.save_model(args.output_dir)
    print(f"GRPO adapter 已保存到 {args.output_dir}（可选分支产物）")


if __name__ == "__main__":
    main()
