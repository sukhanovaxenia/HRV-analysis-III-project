"""Текстовый отчёт и сводная таблица HRV."""

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from .intervals import REFERENCE_MODE_MS, IntervalSeries
from .metrics import SubjectMetrics

logger = logging.getLogger(__name__)

SUMMARY_COLUMNS = [
    "subject",
    "mean",
    "sdnn",
    "rmssd",
    "stress_index",
    "lf_hf",
    "hurst",
    "state",
]


def summary_row(subject: str, metrics: SubjectMetrics) -> dict[str, str | float]:
    """Преобразует показатели в строку CSV с округлением до двух знаков."""
    values = {
        "mean": metrics.time.mean,
        "sdnn": metrics.time.sdnn,
        "rmssd": metrics.time.rmssd,
        "stress_index": metrics.time.stress,
        "lf_hf": metrics.spectral.lf_hf,
        "hurst": metrics.hurst,
    }
    row: dict[str, str | float] = {"subject": subject}
    row.update({name: float(np.round(value, 2)) for name, value in values.items()})
    row["state"] = metrics.time.state
    return row


def log_subject(path: Path, series: IntervalSeries, metrics: SubjectMetrics) -> None:
    """Выводит статистику фильтрации и значения показателей для одной записи."""
    time = metrics.time
    spectral = metrics.spectral
    logger.info("===== Анализируем данные из таблицы %s =====", path)
    entries = {
        "Прочитано интервалов": series.raw_count,
        "Удалено выбросов": series.outliers,
        "Удалено интервалов из-за резкого изменения": series.abrupt_changes,
        "Среднее значение": np.round(time.mean, 2),
        "Среднеквадратическое отклонение SDNN": np.round(time.sdnn, 2),
        "Коэффициент вариации": f"{np.round(time.variation_percent, 2)} %",
        "Среднеквадратическая разностная характеристика RMSSD": np.round(time.rmssd, 2),
        "Амплитуда моды": np.round(time.mode_amplitude, 4),
        "Мода": REFERENCE_MODE_MS,
        "Вариационный размах": time.occupied_range,
        "Индекс напряжения регуляторных систем": np.round(time.stress, 2),
        "Автокорреляция, сдвиг 1": np.round(metrics.acf[1], 2),
        "Общая мощность спектра": np.round(spectral.total, 2),
        "Высокочастотный диапазон": np.round(spectral.hf_fraction, 2),
        "Низкочастотный диапазон": np.round(spectral.lf_fraction, 2),
        "Очень низкочастотный диапазон": np.round(spectral.vlf_fraction, 2),
        "Ультранизкочастотный компонент": np.round(spectral.ulf_fraction, 2),
        "Индекс централизации": np.round(spectral.centralization, 2),
        "Индекс вагосимпатического взаимодействия": np.round(spectral.lf_hf, 2),
        "Индекс активации подкорковых нервных центров": np.round(spectral.lf_vlf, 2),
        "Индекс Херста": np.round(metrics.hurst, 2),
        "Показатель флуктуации a": np.round(metrics.dfa, 2),
        "Состояние": time.state,
    }
    for label, value in entries.items():
        logger.info("%s: %s", label, value)


def write_summary(rows: list[dict[str, str | float]], path: Path) -> None:
    """Записывает UTF-8 CSV и передаёт сводную таблицу логгеру отчёта."""
    summary = pd.DataFrame.from_records(rows, columns=SUMMARY_COLUMNS)
    summary.to_csv(path, index=False, encoding="utf-8")
    logger.info("%s", summary.to_string())
