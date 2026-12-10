"""Запуск пакетного анализа через python -m hrv.hrv_analysis."""

import argparse
import logging
import sys
from pathlib import Path

import matplotlib

from hrv.analysis import report
from hrv.analysis.config import PipelineConfig
from hrv.analysis.pipeline import run_analysis

logger = logging.getLogger(__name__)


def configure_logging() -> None:
    """Направляет отчёт в stdout, а сообщения о ходе анализа в stderr."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    report.logger.handlers = [handler]
    report.logger.setLevel(logging.INFO)
    report.logger.propagate = False


def main(args: list[str] | None = None) -> int:
    """Читает параметры, настраивает окружение запуска и возвращает код завершения."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("hrv.toml"), help="Путь к файлу TOML")
    parsed = parser.parse_args(args)
    configure_logging()
    try:
        config = PipelineConfig.from_toml(parsed.config)
        matplotlib.use("Agg")
        run_analysis(config)
    except Exception as error:
        logger.critical("Анализ прерван: %s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
