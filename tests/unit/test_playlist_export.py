"""UltraStar Deluxe playlist interoperability regressions."""

from __future__ import annotations

from typing import TYPE_CHECKING

import attrs
import pytest

from usdb_syncer.playlist_export import write_ultrastar_playlist

if TYPE_CHECKING:
    from pathlib import Path

    from usdb_syncer.usdb_song import UsdbSong


def test_playlist_format_and_unicode(tmp_path: Path, song: UsdbSong) -> None:
    path = tmp_path / "Karaoké 夜.upl"
    songs = [
        attrs.evolve(song, artist="Björk", title="Jóga", sync_meta=None),
        attrs.evolve(song, artist="椎名林檎", title="Song: Live", sync_meta=None),
    ]

    assert write_ultrastar_playlist(path, iter(songs)) == 2

    raw = path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert raw.endswith(b"\n")
    lines = raw.decode("utf-8").splitlines()
    assert "#Name: Karaoké 夜" in lines
    assert "#Songs:" in lines
    # Match USDX's LoadPlayList: skip comments, split at the first colon, trim.
    entries = [
        tuple(part.strip() for part in line.split(":", maxsplit=1))
        for line in lines
        if line and not line.startswith("#")
    ]
    assert entries == [(song.artist, song.title) for song in songs]


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1252"])
def test_playlist_uses_local_headers(
    tmp_path: Path, downloaded_song: UsdbSong, encoding: str
) -> None:
    txt_path = downloaded_song.txt_path()
    assert txt_path
    txt_path.write_text(
        "#TITLE:Déjà vu [DUET]\n#ARTIST:Beyoncé\n#BPM:120\n: 0 4 0 Hello\nE\n",
        encoding=encoding,
    )
    path = tmp_path / "local.upl"

    write_ultrastar_playlist(path, [downloaded_song])

    assert "Beyoncé : Déjà vu [DUET]\n" in path.read_text(encoding="utf-8")
    assert downloaded_song.artist_title_str() not in path.read_text(encoding="utf-8")


def test_playlist_falls_back_when_local_file_is_missing(
    tmp_path: Path, downloaded_song: UsdbSong
) -> None:
    txt_path = downloaded_song.txt_path()
    assert txt_path
    txt_path.unlink()
    path = tmp_path / "missing.upl"

    write_ultrastar_playlist(path, [downloaded_song])

    assert "Foo : Bar\n" in path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("artist", "title"),
    [
        ("Artist: name", "Title"),
        ("#Artist", "Title"),
        ("Artist\nOther", "Title"),
        ("Artist", "Title\rOther"),
        ("", "Title"),
        ("Artist", " "),
    ],
)
def test_invalid_entry_does_not_overwrite_playlist(
    tmp_path: Path, song: UsdbSong, artist: str, title: str
) -> None:
    path = tmp_path / "existing.upl"
    path.write_text("existing playlist", encoding="utf-8")
    invalid = attrs.evolve(song, artist=artist, title=title, sync_meta=None)

    with pytest.raises(ValueError, match="cannot be represented"):
        write_ultrastar_playlist(path, [song, invalid])

    assert path.read_text(encoding="utf-8") == "existing playlist"
