"""Расчёт показателей HRV одной записи для сводки и графиков."""

from dataclasses import dataclass

from .intervals import FloatArray, TimeMetrics, time_metrics
from .signals import SpectralMetrics, Spectrum, autocorrelation, fractal_indices, spectrum


@dataclass(frozen=True)
class SubjectMetrics:
    """Временные, спектральные и фрактальные показатели одной записи."""

    time: TimeMetrics
    bands: Spectrum
    spectral: SpectralMetrics
    acf: FloatArray
    hurst: float
    dfa: float


def calculate_metrics(values: FloatArray) -> SubjectMetrics:
    """Рассчитывает показатели и данные графиков по очищенным интервалам."""
    bands = spectrum(values)
    hurst, dfa = fractal_indices(values)
    return SubjectMetrics(
        time=time_metrics(values),
        bands=bands,
        spectral=bands.metrics(),
        acf=autocorrelation(values),
        hurst=hurst,
        dfa=dfa,
    )
