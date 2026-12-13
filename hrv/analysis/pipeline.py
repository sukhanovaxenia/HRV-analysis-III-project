"""Пакетный запуск анализа и сохранение результатов."""

import logging

from .config import PipelineConfig
from .input_data import load_interval_series
from .metrics import calculate_metrics
from .plots import save_plots
from .report import log_subject, summary_row, write_summary

logger = logging.getLogger(__name__)


def run_analysis(config: PipelineConfig) -> None:
    """Обрабатывает доступные записи и записывает общую таблицу."""
    summary_path = config.output_dir / config.summary_name
    input_paths = [config.data_dir / f"{subject}.csv" for subject in config.subjects]
    if summary_path.resolve() in {path.resolve() for path in input_paths}:
        raise ValueError(f"Путь сводки совпадает с путём входной записи: {summary_path}")

    config.output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for subject, path in zip(config.subjects, input_paths, strict=True):
        series = load_interval_series(path)
        if series is None:
            continue

        metrics = calculate_metrics(series.values)
        log_subject(path, series, metrics)
        save_plots(config.output_dir, subject, series.values, metrics.acf, metrics.bands)
        rows.append(summary_row(subject, metrics))

    write_summary(rows, summary_path)
    logger.info("Сводная таблица сохранена в %s (записей: %d)", summary_path, len(rows))
