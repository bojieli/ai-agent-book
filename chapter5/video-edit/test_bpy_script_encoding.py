"""Regression: the bpy script (Chinese template + subtitle) must be written as UTF-8 on any locale."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent

_SNIPPET = """
import locale, sys
from blender_editor import write_bpy_script
print(locale.getencoding(), flush=True)
write_bpy_script("in.mp4", {"start": 0, "end": 2, "effects": [{"type": "subtitle", "text": "进球了"}]},
                 "out.mp4", sys.argv[1])
"""


def test_script_written_as_utf8_on_non_utf8_locale(tmp_path):
    script = tmp_path / "edit.py"
    env = {**os.environ, "LC_ALL": "en_US.ISO8859-1", "LANG": "en_US.ISO8859-1",
           "PYTHONUTF8": "0", "PYTHONPATH": str(HERE)}
    proc = subprocess.run([sys.executable, "-c", _SNIPPET, str(script)], cwd=tmp_path, env=env, check=False,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    encoding = proc.stdout.strip().splitlines()[0] if proc.stdout.strip() else ""
    if encoding.lower().replace("-", "") in ("utf8", ""):
        pytest.skip(f"no non-UTF-8 locale available here ({encoding!r})")

    assert proc.returncode == 0, proc.stderr
    text = script.read_text(encoding="utf-8")
    assert "进球了" in text
    compile(text, str(script), "exec")
