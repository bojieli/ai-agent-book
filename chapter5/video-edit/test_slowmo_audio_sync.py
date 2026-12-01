"""Regression: slowmo beyond 2x must stretch audio as much as video (atempo stages)."""
import json
import shutil
import subprocess

import pytest
from video_editor import _apply_edit_ffmpeg, _atempo_chain

pytestmark = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None,
    reason="needs ffmpeg/ffprobe",
)


def _durations(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    return {s["codec_type"]: float(s["duration"]) for s in json.loads(out)["streams"]}


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("clip") / "src.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", "testsrc=duration=4:size=160x120:rate=25",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path)],
        check=True,
    )
    return path


@pytest.mark.parametrize("factor, expected", [(4.0, 16.0), (0.25, 1.0)])
def test_audio_length_follows_video(clip, tmp_path, factor, expected):
    out = tmp_path / "out.mp4"
    plan = {"start": 0, "end": 4, "effects": [{"type": "slowmo", "factor": factor}]}
    _apply_edit_ffmpeg(str(clip), plan, str(out))
    d = _durations(out)
    assert d["video"] == pytest.approx(expected, abs=0.5)
    assert d["audio"] == pytest.approx(d["video"], abs=0.3), d


@pytest.mark.parametrize("factor", [float("inf"), 1e-320, float("nan")])
def test_non_finite_tempo_raises_instead_of_looping(factor):
    with pytest.raises(ValueError):
        _atempo_chain(1.0 / factor)
