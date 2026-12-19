"""Optional TranscriptFetch fallback for extract_youtube_transcript.

youtube-transcript-api reads captions straight from YouTube, which often blocks
cloud and datacenter IPs. When TRANSCRIPTFETCH_API_KEY is set, a failed direct
fetch is retried once through the TranscriptFetch API. Without the key nothing
changes and no request is sent.

Captions only: this never asks TranscriptFetch to transcribe audio, so a video
without captions fails as before instead of costing per minute. A successful
response costs 1 credit; failed requests are free.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

TRANSCRIPTFETCH_URL = "https://transcriptfetch.com/api/v2/transcripts/video"
TIMEOUT_SECONDS = 30.0
USER_AGENT = "ai-agent-book-perception-tools"


def api_key() -> str:
    return os.environ.get("TRANSCRIPTFETCH_API_KEY", "").strip()


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=TIMEOUT_SECONDS, follow_redirects=False)


def _error(payload: Any) -> dict[str, Any]:
    error = payload.get("error") if isinstance(payload, dict) else None
    return error if isinstance(error, dict) else {}


def _track_codes(error: dict[str, Any]) -> list[str]:
    details = error.get("details") if isinstance(error.get("details"), dict) else {}
    codes = []
    for track in details.get("available") or []:
        code = track.get("code") if isinstance(track, dict) else track
        if isinstance(code, str):
            codes.append(code.lower())
    return codes


async def _post(client: httpx.AsyncClient, key: str, video_id: str, language: str) -> tuple[int, Any]:
    response = await client.post(
        TRANSCRIPTFETCH_URL,
        json={
            "video": video_id if "youtu" in video_id else f"https://www.youtube.com/watch?v={video_id}",
            "mode": "captions",
            "language": language,
        },
        headers={"Authorization": f"Bearer {key}", "User-Agent": USER_AGENT},
    )
    try:
        payload = response.json()
    except ValueError:
        payload = None
    return response.status_code, payload


async def fetch_captions(video_id: str, language_code: str) -> tuple[dict[str, Any] | None, str]:
    """Return (data, note). data is None when there is no transcript; note says why.

    Mirrors the direct path: the requested language first, then English. A missing
    language is a free 422 that lists the video's tracks, so at most two requests
    are sent.
    """
    key = api_key()
    if not key:
        return None, "TRANSCRIPTFETCH_API_KEY is not set"
    languages = [language_code] + (["en"] if language_code.lower() != "en" else [])
    try:
        async with _client() as client:
            status, payload = await _post(client, key, video_id, languages[0])
            error = _error(payload)
            if (
                status == 422
                and error.get("code") == "language_unavailable"
                and len(languages) > 1
                and any(c == "en" or c.startswith("en-") for c in _track_codes(error))
            ):
                status, payload = await _post(client, key, video_id, languages[1])
                error = _error(payload)
    except httpx.HTTPError as exc:
        return None, f"TranscriptFetch request failed: {type(exc).__name__}"
    data = payload.get("data") if isinstance(payload, dict) else None
    if status == 200 and isinstance(data, dict) and data.get("segments"):
        return data, "ok"
    code = error.get("code") or f"http_{status}"
    return None, f"TranscriptFetch returned {code}"
