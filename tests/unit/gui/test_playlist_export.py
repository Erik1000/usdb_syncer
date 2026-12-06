"""Selected-song playlist export and Save dialog behavior."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest

from usdb_syncer.gui import mw

if TYPE_CHECKING:
    from pathlib import Path

    from usdb_syncer.usdb_song import UsdbSong


@pytest.fixture
def export_ui(monkeypatch: pytest.MonkeyPatch) -> tuple[Mock, Mock, Mock, Mock]:
    window = Mock(spec=mw.MainWindow)
    window.table = Mock()
    dialog = Mock()
    dialog.exec.return_value = True
    dialog_type = Mock(return_value=dialog)
    success, error = Mock(), Mock()
    monkeypatch.setattr(mw, "QFileDialog", dialog_type)
    monkeypatch.setattr(mw.notification, "success", success)
    monkeypatch.setattr(mw.notification, "error", error)
    return window, dialog_type, success, error


def test_export_selected_songs(
    tmp_path: Path, song: UsdbSong, export_ui: tuple[Mock, Mock, Mock, Mock]
) -> None:
    window, dialog_type, success, error = export_ui
    window.table.selected_songs.return_value = iter([song])
    path = tmp_path / "Party.upl"
    dialog = dialog_type.return_value
    dialog.selectedFiles.return_value = [str(path)]

    mw.MainWindow._export_ultrastar_playlist_to_file(window)

    dialog_type.assert_called_once()
    dialog.setDefaultSuffix.assert_called_once_with("upl")
    dialog.setAcceptMode.assert_called_once_with(dialog_type.AcceptMode.AcceptSave)
    assert path.read_text(encoding="utf-8").endswith(
        "#Name: Party\n#Songs:\nFoo : Bar\n"
    )
    success.assert_called_once()
    error.assert_not_called()


def test_export_cancelled(
    tmp_path: Path, song: UsdbSong, export_ui: tuple[Mock, Mock, Mock, Mock]
) -> None:
    window, dialog_type, success, error = export_ui
    window.table.selected_songs.return_value = iter([song])
    dialog = dialog_type.return_value
    dialog.exec.return_value = False
    path = tmp_path / "cancelled.upl"
    dialog.selectedFiles.return_value = [str(path)]

    mw.MainWindow._export_ultrastar_playlist_to_file(window)

    assert not path.exists()
    dialog.selectedFiles.assert_not_called()
    success.assert_not_called()
    error.assert_not_called()


def test_export_without_selection(export_ui: tuple[Mock, Mock, Mock, Mock]) -> None:
    window, dialog_type, success, error = export_ui
    window.table.selected_songs.return_value = iter([])

    mw.MainWindow._export_ultrastar_playlist_to_file(window)

    dialog_type.assert_not_called()
    success.assert_not_called()
    error.assert_called_once()


def test_export_write_error(
    tmp_path: Path, song: UsdbSong, export_ui: tuple[Mock, Mock, Mock, Mock]
) -> None:
    window, dialog_type, success, error = export_ui
    window.table.selected_songs.return_value = iter([song])
    # A directory is not a writable playlist file.
    dialog_type.return_value.selectedFiles.return_value = [str(tmp_path)]

    mw.MainWindow._export_ultrastar_playlist_to_file(window)

    success.assert_not_called()
    error.assert_called_once()
