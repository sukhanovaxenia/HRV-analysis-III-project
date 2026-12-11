"""Валидация списка записей в конфигурации анализа."""

from pathlib import Path

import pytest

from hrv.analysis.config import PipelineConfig


@pytest.mark.parametrize("subjects", ['"subject_01"', "[]", '[" "]', "[1]", '["dir/subject"]'])
def test_invalid_subject_list_is_rejected(tmp_path: Path, subjects: str) -> None:
    """Проверяет, что список содержит непустые имена записей без каталогов."""
    config = tmp_path / "hrv.toml"
    config.write_text(
        'data_dir = "data"\noutput_dir = "output"\nsummary_name = "summary.csv"\n'
        f"subjects = {subjects}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="subjects"):
        PipelineConfig.from_toml(config)
