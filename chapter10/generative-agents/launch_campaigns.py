#!/usr/bin/env python3
"""Launch or resume all Experiment 10-5 arms as detached local processes."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

from supervise_campaigns import process_alive


ARMS = ("baseline", "custom_goal", "no_reflection")


def recorded_pids(output: Path) -> dict[str, list[int]]:
    """Arm pids recorded by an earlier launch or by the supervisor."""
    pids: dict[str, list[int]] = {arm: [] for arm in ARMS}
    launch_path = output / "launch.json"
    if launch_path.exists():
        for row in json.loads(launch_path.read_text(encoding="utf-8")).get("launches", []):
            if row.get("arm") in pids and row.get("pid"):
                pids[row["arm"]].append(row["pid"])
    status_path = output / "supervisor_status.json"
    if status_path.exists():
        for arm, pid in json.loads(status_path.read_text(encoding="utf-8")).get("pids", {}).items():
            if arm in pids and pid:
                pids[arm].append(pid)
    return pids


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--python", type=Path, default=Path(sys.executable))
    parser.add_argument("--target-steps", type=int, default=17_280)
    parser.add_argument("--chunk-steps", type=int, default=360)
    args = parser.parse_args()
    output = args.output.resolve()
    if not (output / "seed_status.json").exists():
        raise SystemExit("prepare the shared history seed before launching arms")
    logs = output / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    launches = []
    previous = recorded_pids(output)
    for arm in ARMS:
        status_path = output / "status" / f"{arm}.json"
        if status_path.exists() and json.loads(status_path.read_text(encoding="utf-8")).get("complete"):
            launches.append({"arm": arm, "skipped": "already complete"})
            continue
        # A second arm process would share (and reset) the same simulation directory.
        running = next((pid for pid in previous[arm] if process_alive(pid)), None)
        if running:
            launches.append({"arm": arm, "pid": running, "skipped": "already running"})
            continue
        command = [
            str(args.python.expanduser().absolute()),
            str(Path(__file__).resolve().with_name("run_campaign.py")),
            "--upstream",
            str(args.upstream.resolve()),
            "--output",
            str(output),
            "--mode",
            "arm",
            "--arm",
            arm,
            "--target-steps",
            str(args.target_steps),
            "--chunk-steps",
            str(args.chunk_steps),
        ]
        log_path = logs / f"{arm}.log"
        handle = log_path.open("ab", buffering=0)
        process = subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=handle,
            stderr=subprocess.STDOUT,
            cwd=Path(__file__).resolve().parents[2],
            env=os.environ.copy(),
            start_new_session=True,
        )
        handle.close()
        launches.append(
            {
                "arm": arm,
                "pid": process.pid,
                "log": str(log_path.relative_to(output)),
                "command": command,
            }
        )
    record = {
        "schema_version": 1,
        "experiment": "10-5",
        "launched_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "launches": launches,
    }
    launch_path = output / "launch.json"
    launch_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
