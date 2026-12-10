"""Пакетный запуск анализа и сохранение результатов."""

import logging

from .config import PipelineConfig
from .intervals import IntervalSeries, time_metrics
from .plots import save_plots
from .report import SubjectMetrics, log_subject, write_summary
from .signals import autocorrelation, fractal_indices, spectrum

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
        series = IntervalSeries.from_csv(path)
        if series is None:
            continue

        values = series.values
        acf = autocorrelation(values)
        hurst, dfa = fractal_indices(values)
        metrics = SubjectMetrics(
            time=time_metrics(values),
            bands=spectrum(values),
            acf_lag_one=float(acf[1]),
            hurst=hurst,
            dfa=dfa,
        )
        log_subject(path, series, metrics)
        save_plots(config.output_dir, subject, values, acf, metrics.bands)
        rows.append(metrics.summary_row(subject))

    write_summary(rows, summary_path)
    logger.info("Сводная таблица сохранена в %s (записей: %d)", summary_path, len(rows))
