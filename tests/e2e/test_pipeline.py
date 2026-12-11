"""Проверки CLI, выходных файлов и обработки ошибок анализа."""

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

PLOT_TYPES = ("hist", "acf", "scatter", "rhythmogram", "pulsogram", "spectrum")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _write_config(
    folder: Path,
    data: Path,
    subjects: list[str],
    *,
    summary_name: str = "hrv_summary.csv",
) -> Path:
    """Записывает конфигурацию запуска для временного набора данных."""
    config = folder / "hrv.toml"
    config.write_text(
        f"data_dir = {json.dumps(data.as_posix(), ensure_ascii=False)}\n"
        'output_dir = "output"\n'
        f"summary_name = {json.dumps(summary_name)}\n"
        f"subjects = {json.dumps(subjects)}\n",
        encoding="utf-8",
    )
    return config


def _run_cli(root: Path, config: Path) -> subprocess.CompletedProcess[str]:
    """Запускает CLI в отдельном процессе и декодирует вывод как UTF-8."""
    return subprocess.run(
        [sys.executable, "-m", "hrv.hrv_analysis", "--config", str(config)],
        cwd=root,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=120,
    )


def _read_csv(path: Path) -> list[list[str]]:
    """Читает все поля CSV с сохранением пустых ячеек."""
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.reader(stream))


@pytest.fixture(scope="module")
def course_output(pytestconfig: pytest.Config, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Один раз запускает анализ учебного набора для проверок артефактов."""
    root = pytestconfig.rootpath
    folder = tmp_path_factory.mktemp("course")
    config = _write_config(
        folder,
        root / "hrv" / "data",
        ["subject_01", "subject_02", "subject_03", "subject_04"],
    )
    result = _run_cli(root, config)
    assert result.returncode == 0, result.stderr
    return folder / "output"


def test_course_summary_matches_reference(course_output: Path, pytestconfig: pytest.Config) -> None:
    """Сверяет заголовок, порядок записей и все поля сводки с эталоном."""
    reference = pytestconfig.rootpath / "tests" / "fixtures" / "expected_summary.csv"
    assert _read_csv(course_output / "hrv_summary.csv") == _read_csv(reference)


def test_course_plots_are_png(course_output: Path) -> None:
    """Проверяет полный набор имён графиков и сигнатуру каждого PNG."""
    subjects = ("subject_01", "subject_02", "subject_03")
    names = {f"hrv_{plot}_{subject}.png" for subject in subjects for plot in PLOT_TYPES}
    assert {path.name for path in course_output.glob("*.png")} == names
    for name in names:
        with (course_output / name).open("rb") as stream:
            assert stream.read(len(PNG_SIGNATURE)) == PNG_SIGNATURE


def test_invalid_subjects_do_not_stop_the_batch(
    tmp_path: Path, pytestconfig: pytest.Config
) -> None:
    """Проверяет, что после двух невалидных записей в сводку попадает валидная."""
    data = tmp_path / "records"
    data.mkdir()
    (data / "short.csv").write_text("200\n250\n", encoding="utf-8")
    (data / "bad.csv").write_text("invalid\n", encoding="utf-8")
    (data / "valid.csv").write_text("800\n850\n900\n", encoding="utf-8")
    config = _write_config(
        tmp_path, Path("records"), ["short", "bad", "valid"], summary_name="custom.csv"
    )

    result = _run_cli(pytestconfig.rootpath, config)

    assert result.returncode == 0, result.stderr
    assert _read_csv(tmp_path / "output" / "custom.csv") == [
        ["subject", "mean", "sdnn", "rmssd", "stress_index", "lf_hf", "hurst", "state"],
        [
            "valid",
            "850.0",
            "50.0",
            "50.0",
            "113.96",
            "0.0",
            "",
            "сниженная вариабельность, напряжение",
        ],
    ]


@pytest.fixture
def short_run(tmp_path: Path) -> Path:
    """Создаёт минимальный набор для проверки сбоев записи."""
    data = tmp_path / "data"
    data.mkdir()
    (data / "subject_01.csv").write_text("800\n850\n900\n", encoding="utf-8")
    return _write_config(tmp_path, Path("data"), ["subject_01"])


def test_output_directory_creation_failure(short_run: Path, pytestconfig: pytest.Config) -> None:
    """Проверяет код ошибки, когда выходной путь уже занят файлом."""
    output = short_run.parent / "output"
    output.touch()

    result = _run_cli(pytestconfig.rootpath, short_run)

    assert result.returncode == 1
    assert output.is_file()


def test_plot_write_failure(short_run: Path, pytestconfig: pytest.Config) -> None:
    """Проверяет, что сбой сохранения графика прерывает запуск до записи сводки."""
    output = short_run.parent / "output"
    (output / "hrv_hist_subject_01.png").mkdir(parents=True)

    result = _run_cli(pytestconfig.rootpath, short_run)

    assert result.returncode == 1
    assert not (output / "hrv_summary.csv").exists()


def test_summary_write_failure(short_run: Path, pytestconfig: pytest.Config) -> None:
    """Проверяет код ошибки при сбое записи сводки после построения графиков."""
    output = short_run.parent / "output"
    summary = output / "hrv_summary.csv"
    summary.mkdir(parents=True)

    result = _run_cli(pytestconfig.rootpath, short_run)

    assert result.returncode == 1
    assert summary.is_dir()
    assert len(list(output.glob("*.png"))) == len(PLOT_TYPES)


def test_invalid_config_fails_before_analysis(tmp_path: Path, pytestconfig: pytest.Config) -> None:
    """Проверяет, что неполная конфигурация отклоняется до создания каталога."""
    config = tmp_path / "bad.toml"
    config.write_text('data_dir = "."\noutput_dir = "output"\n', encoding="utf-8")

    result = _run_cli(pytestconfig.rootpath, config)

    assert result.returncode == 1
    assert not (tmp_path / "output").exists()
