"""Offline tests for the optional TranscriptFetch fallback in extract_youtube_transcript.

YouTube and TranscriptFetch are both faked: no network call is made.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import multimodal_tools
import transcriptfetch_tools
import youtube_transcript_api

SEGMENTS = [
    {"start": 0.0, "duration": 2.0, "text": "All right, so here we are"},
    {"start": 65.5, "duration": 3.0, "text": "in front of the elephants"},
]


def _ok(language="en"):
    return 200, {"ok": True, "data": {"text": "x", "language": language, "segments": SEGMENTS}}


def _err(status, code, **extra):
    return status, {"ok": False, "error": {"code": code, "message": code, **extra}}


@pytest.fixture
def blocked(monkeypatch):
    """The direct path fails the way a blocked cloud IP does."""

    def fail(self, video_id, languages=("en",)):
        raise RuntimeError("YouTube is blocking requests from your IP")

    monkeypatch.setattr(youtube_transcript_api.YouTubeTranscriptApi, "fetch", fail)


def _fake_api(monkeypatch, answers, raise_exc=None):
    sent = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        if raise_exc:
            raise raise_exc
        status, body = answers.pop(0)
        return httpx.Response(status, json=body)

    monkeypatch.setattr(
        transcriptfetch_tools,
        "_client",
        lambda: httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )
    return sent


def _run(video="dQw4w9WgXcQ", language="en", translate=None):
    result = asyncio.run(multimodal_tools.extract_youtube_transcript(video, language, translate))
    return json.loads(result.text)


def test_without_key_nothing_is_sent(monkeypatch, blocked):
    monkeypatch.delenv("TRANSCRIPTFETCH_API_KEY", raising=False)
    sent = _fake_api(monkeypatch, [_ok()])

    data = _run()
    assert data["success"] is False
    assert "blocking requests from your IP" in data["message"]
    assert "fallback" not in data["metadata"]
    assert sent == []


def test_blocked_fetch_falls_back_with_captions_only(monkeypatch, blocked):
    monkeypatch.setenv("TRANSCRIPTFETCH_API_KEY", "tf_test_key")
    sent = _fake_api(monkeypatch, [_ok()])

    data = _run()
    assert data["success"] is True
    assert data["metadata"]["provider"] == "TranscriptFetch"
    message = data["message"]
    assert message["video_id"] == "dQw4w9WgXcQ"
    assert message["total_entries"] == 2
    assert message["transcript"][1] == {"timestamp": "01:05", "text": "in front of the elephants"}
    assert message["full_text"] == "All right, so here we are in front of the elephants"

    request = sent[0]
    assert str(request.url) == transcriptfetch_tools.TRANSCRIPTFETCH_URL
    assert request.headers["Authorization"] == "Bearer tf_test_key"
    assert json.loads(request.content) == {
        "video": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "mode": "captions",
        "language": "en",
    }


def test_missing_language_retries_english_like_the_direct_path(monkeypatch, blocked):
    monkeypatch.setenv("TRANSCRIPTFETCH_API_KEY", "tf_test_key")
    tracks = [{"code": "en", "name": "English", "auto": False}, {"code": "de", "name": "German", "auto": False}]
    sent = _fake_api(monkeypatch, [_err(422, "language_unavailable", details={"available": tracks}), _ok()])

    data = _run(language="ja")
    assert data["success"] is True
    assert [json.loads(r.content)["language"] for r in sent] == ["ja", "en"]


def test_missing_language_without_english_stops_after_one_request(monkeypatch, blocked):
    monkeypatch.setenv("TRANSCRIPTFETCH_API_KEY", "tf_test_key")
    tracks = [{"code": "de", "name": "German", "auto": False}]
    sent = _fake_api(monkeypatch, [_err(422, "language_unavailable", details={"available": tracks})])

    data = _run(language="ja")
    assert data["success"] is False
    assert data["metadata"]["fallback"] == "TranscriptFetch returned language_unavailable"
    assert len(sent) == 1


@pytest.mark.parametrize(
    "answer",
    [_err(401, "invalid_api_key"), _err(422, "no_captions"), (500, {"ok": False}), (200, {"ok": True, "data": {"segments": []}})],
)
def test_fallback_failure_keeps_the_original_error(monkeypatch, blocked, answer):
    monkeypatch.setenv("TRANSCRIPTFETCH_API_KEY", "tf_test_key")
    _fake_api(monkeypatch, [answer])

    data = _run()
    assert data["success"] is False
    assert "blocking requests from your IP" in data["message"]
    assert data["metadata"]["fallback"].startswith("TranscriptFetch returned")


def test_network_error_is_reported_not_raised(monkeypatch, blocked):
    monkeypatch.setenv("TRANSCRIPTFETCH_API_KEY", "tf_test_key")
    _fake_api(monkeypatch, [], raise_exc=httpx.ConnectError("down"))

    data = _run()
    assert data["success"] is False
    assert data["metadata"]["fallback"] == "TranscriptFetch request failed: ConnectError"


def test_translation_requests_stay_direct_only(monkeypatch):
    monkeypatch.setenv("TRANSCRIPTFETCH_API_KEY", "tf_test_key")
    sent = _fake_api(monkeypatch, [_ok()])

    def fail(self, video_id):
        raise RuntimeError("YouTube is blocking requests from your IP")

    monkeypatch.setattr(youtube_transcript_api.YouTubeTranscriptApi, "list", fail)
    data = _run(translate="fr")
    assert data["success"] is False
    assert sent == []


def test_direct_success_never_calls_transcriptfetch(monkeypatch):
    monkeypatch.setenv("TRANSCRIPTFETCH_API_KEY", "tf_test_key")
    sent = _fake_api(monkeypatch, [_ok()])

    class Snippet:
        def __init__(self, start, text):
            self.start, self.text = start, text

    class Fetched:
        snippets = [Snippet(0.0, "direct text")]

    monkeypatch.setattr(youtube_transcript_api.YouTubeTranscriptApi, "fetch", lambda self, video_id, languages=("en",): Fetched())
    data = _run()
    assert data["success"] is True
    assert "provider" not in data["metadata"]
    assert sent == []
