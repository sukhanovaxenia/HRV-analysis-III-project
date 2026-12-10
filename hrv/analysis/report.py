"""Текстовый отчёт и сводная таблица HRV."""

import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .intervals import REFERENCE_MODE_MS, IntervalSeries, TimeMetrics
from .signals import Spectrum, ratio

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


@dataclass(frozen=True)
class SubjectMetrics:
    """Временные, спектральные и фрактальные показатели одной записи."""

    time: TimeMetrics
    bands: Spectrum
    acf_lag_one: float
    hurst: float
    dfa: float

    def summary_row(self, subject: str) -> dict[str, str | float]:
        """Преобразует показатели в строку CSV с округлением до двух знаков."""
        values = {
            "mean": self.time.mean,
            "sdnn": self.time.sdnn,
            "rmssd": self.time.rmssd,
            "stress_index": self.time.stress,
            "lf_hf": ratio(self.bands.lf, self.bands.hf),
            "hurst": self.hurst,
        }
        row: dict[str, str | float] = {"subject": subject}
        row.update({name: float(np.round(value, 2)) for name, value in values.items()})
        row["state"] = self.time.state
        return row


def log_subject(path: Path, series: IntervalSeries, metrics: SubjectMetrics) -> None:
    """Выводит статистику фильтрации и значения показателей для одной записи."""
    time = metrics.time
    bands = metrics.bands
    total = bands.total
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
        "Автокорреляция, сдвиг 1": np.round(metrics.acf_lag_one, 2),
        "Общая мощность спектра": np.round(total, 2),
        "Высокочастотный диапазон": np.round(ratio(bands.hf, total), 2),
        "Низкочастотный диапазон": np.round(ratio(bands.lf, total), 2),
        "Очень низкочастотный диапазон": np.round(ratio(bands.vlf, total), 2),
        "Ультранизкочастотный компонент": np.round(ratio(bands.ulf, total), 2),
        "Индекс централизации": np.round(ratio(bands.vlf + bands.lf, bands.hf), 2),
        "Индекс вагосимпатического взаимодействия": np.round(ratio(bands.lf, bands.hf), 2),
        "Индекс активации подкорковых нервных центров": np.round(ratio(bands.lf, bands.vlf), 2),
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
