"""Автокорреляция, временная шкала и спектральные показатели HRV."""

import math

import numpy as np
import pytest

from hrv.analysis.signals import (
    Spectrum,
    autocorrelation,
    fractal_indices,
    ratio,
    resample,
    spectrum,
    time_axis,
)


def test_autocorrelation_by_hand() -> None:
    """Сверяет нормированную автокорреляцию трёх точек на всех доступных сдвигах."""
    assert autocorrelation(np.array([800.0, 900.0, 800.0])) == pytest.approx([1, -2 / 3, 1 / 6])


def test_time_axis_and_linear_interpolation() -> None:
    """Проверяет перевод миллисекунд в секунды и сплайн на линейном сигнале."""
    values = np.array([1000.0, 1100.0, 1200.0, 1300.0])
    assert time_axis(values) == pytest.approx([0, 1, 2.1, 3.3])
    grid, interpolated = resample(np.arange(4, dtype=float) * 2, values)
    assert grid.tolist() == [0, 3]
    assert interpolated == pytest.approx([1000, 1150])


def test_single_frequency_has_expected_band_power() -> None:
    """Проверяет, что сигнал с периодом в четыре интервала даёт мощность в HF."""
    bands = spectrum(np.array([800.0, 900.0, 800.0, 700.0]))
    assert bands.hf == pytest.approx((200 / 900) ** 2)
    assert bands.total == pytest.approx(bands.hf)
    assert bands.plot_power == pytest.approx([0, 2 * bands.hf])


def test_undefined_metrics() -> None:
    """Проверяет NaN для постоянного ряда, короткой записи и нулевого знаменателя."""
    values = np.array([800.0, 800.0])
    assert np.isnan(autocorrelation(values)).all()
    assert math.isnan(ratio(0, 0))
    assert all(math.isnan(index) for index in fractal_indices(values))


def test_spectral_metrics_from_band_powers() -> None:
    """Сверяет доли и индексы с известными мощностями, включая нулевую сумму."""
    empty = np.array([], dtype=float)
    bands = Spectrum(frequencies=empty, plot_power=empty, hf=2, lf=3, vlf=4, ulf=1)
    metrics = bands.metrics()

    assert metrics.total == 10
    assert (
        metrics.hf_fraction,
        metrics.lf_fraction,
        metrics.vlf_fraction,
        metrics.ulf_fraction,
    ) == (
        0.2,
        0.3,
        0.4,
        0.1,
    )
    assert metrics.centralization == 3.5
    assert metrics.lf_hf == 1.5
    assert metrics.lf_vlf == 0.75
    assert math.isnan(spectrum(np.array([800.0, 800.0])).metrics().hf_fraction)
