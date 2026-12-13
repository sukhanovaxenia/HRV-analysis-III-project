"""Чтение входных CSV и предупреждения о пропуске записей."""

import logging
from pathlib import Path

import pytest

from hrv.analysis.input_data import load_interval_series


def test_load_interval_series_warns_for_unreadable_input(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """При отсутствии файла запись пропускается, а предупреждение содержит его путь."""
    path = tmp_path / "missing.csv"

    assert load_interval_series(path) is None
    assert caplog.record_tuples[0][:2] == ("hrv.analysis.input_data", logging.WARNING)
    assert str(path) in caplog.messages[0]


def test_load_interval_series_warns_for_short_series(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Запись пропускается, если после фильтрации остался только один интервал."""
    path = tmp_path / "short.csv"
    path.write_text("250\n900\n", encoding="utf-8")

    assert load_interval_series(path) is None
    assert caplog.record_tuples[0][:2] == ("hrv.analysis.input_data", logging.WARNING)
    assert str(path) in caplog.messages[0]
