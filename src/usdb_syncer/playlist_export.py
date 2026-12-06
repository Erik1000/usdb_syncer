"""Export UltraStar Deluxe playlists (.upl).

Format reference: USDX's src/base/UPlaylist.pas (LoadPlayList/SavePlayList):
https://github.com/UltraStar-Deluxe/USDX/blob/master/src/base/UPlaylist.pas
Entries are matched by artist/title, not by filename or USDB ID.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable
    from pathlib import Path

    from usdb_syncer.usdb_song import UsdbSong


def write_ultrastar_playlist(path: Path, songs: Iterable[UsdbSong]) -> int:
    """Write a UTF-8 playlist named after the file, returning the song count."""
    name = path.stem.strip()
    if not name or "\r" in name or "\n" in name:
        msg = "The playlist filename must contain a nonempty, single-line name."
        raise ValueError(msg)

    entries = [_song_entry(song) for song in songs]
    content = "\n".join(
        [
            "#Ultrastar Deluxe Playlist Format v1.0",
            f"#Name: {name}",
            "#Songs:",
            *entries,
            "",
        ]
    )
    # Validate all entries before opening an existing destination for writing.
    path.write_text(content, encoding="utf-8", newline="\n")
    return len(entries)


def _song_entry(song: UsdbSong) -> str:
    artist, title = song.artist, song.title
    # Local fixes and edits can change the headers used by UltraStar Deluxe.
    if (txt_path := song.txt_path()) and txt_path.is_file():
        raw = txt_path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252")
        # Do not use SongTxt.parse: it strips a trailing [DUET] from the title.
        for line in text.splitlines():
            if not line.strip():
                continue
            if not line.startswith("#"):
                break
            key, separator, value = line.partition(":")
            if separator and key.strip().upper() == "#ARTIST":
                artist = value
            elif separator and key.strip().upper() == "#TITLE":
                title = value
    artist, title = artist.strip(), title.strip()

    # USDX splits on the first colon and treats lines starting with # as headers.
    # The format has no escaping mechanism for these cases.
    if (
        not artist
        or not title
        or ":" in artist
        or artist.startswith("#")
        or any(char in artist or char in title for char in ("\r", "\n"))
    ):
        msg = (
            f"Song '{song.artist_title_str()}' cannot be represented in an UltraStar "
            "playlist. Artist and title must be nonempty and single-line; "
            "the artist cannot contain ':' or start with '#'."
        )
        raise ValueError(msg)
    return f"{artist} : {title}"
