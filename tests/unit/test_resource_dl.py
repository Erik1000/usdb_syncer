"""Resource download tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from usdb_syncer import resource_dl
from usdb_syncer.logger import logger


class _FakeYoutubeDL:
    def __init__(self, options: dict[str, Any], captured: list[dict[str, Any]]) -> None:
        captured.append(options)

    def __enter__(self) -> _FakeYoutubeDL:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def extract_info(self, url: str) -> dict[str, str]:
        return {"url": url}

    def prepare_filename(self, _info: dict[str, str]) -> str:
        return str(Path("resource.mp4"))


@pytest.mark.parametrize("always_use_cookies", [False, True])
def test_download_resource_cookie_option(
    monkeypatch: pytest.MonkeyPatch, always_use_cookies: bool
) -> None:
    captured: list[dict[str, Any]] = []

    def youtube_dl(options: dict[str, Any]) -> _FakeYoutubeDL:
        return _FakeYoutubeDL(options, captured)

    monkeypatch.setattr(resource_dl.yt_dlp, "YoutubeDL", youtube_dl)
    options: resource_dl.YtdlOptions = {
        "cookiesfrombrowser": ("firefox", None, None, None)
    }

    result = resource_dl._download_resource(
        "https://www.youtube.com/watch?v=test", options, logger, always_use_cookies
    )

    assert result.content == "mp4"
    assert ("cookiesfrombrowser" in captured[0]) is always_use_cookies
    assert "cookiesfrombrowser" in options
