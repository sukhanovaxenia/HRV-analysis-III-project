"""Чтение кардиоинтервалов из CSV и обработка ошибок отдельной записи."""

import logging
from pathlib import Path

import pandas as pd

from .intervals import IntervalSeries

logger = logging.getLogger(__name__)


def load_interval_series(path: Path) -> IntervalSeries | None:
    """Читает первый столбец CSV, фильтрует ряд и сообщает о пропущенной записи."""
    logger.info("Чтение файла %s", path)
    try:
        table = pd.read_csv(path, header=None, usecols=[0], encoding="utf-8")
        raw = table[0].to_numpy(dtype=float)
    except (OSError, ValueError) as error:
        logger.warning("Не удалось прочитать файл %s: %s", path, error)
        return None

    try:
        return IntervalSeries.from_raw(raw)
    except ValueError as error:
        logger.warning("Файл невалиден %s: %s", path, error)
        return None
