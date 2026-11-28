from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from exporide.config import Config
from exporide.data import generate_synthetic_sensor_data
from exporide.exposure import score_exposure, ventilation_rate


def test_ventilation_rate_interpolates_and_clips() -> None:
    assert ventilation_rate(0) == pytest.approx(0.5)
    assert ventilation_rate(15) == pytest.approx(2.0)
    assert ventilation_rate(25) == pytest.approx(3.0)
    assert ventilation_rate(40) == pytest.approx(3.0)
    assert ventilation_rate(15, metabolic_multiplier=1.5) == pytest.approx(3.0)


def test_exposure_scores_are_bounded(config: Config) -> None:
    frame, _ = generate_synthetic_sensor_data(config)
    scored, daily = score_exposure(frame, config)
    assert scored["exposure_score"].between(0, 1).all()
    assert np.isfinite(scored["exposure_z"]).all()
    assert scored["inhauled_dose_proxy"].ge(0).all()
    assert len(daily) == config.riders * config.days


def test_zero_kappa_removes_population_shrinkage(config: Config) -> None:
    frame, _ = generate_synthetic_sensor_data(config)
    values = Config(**{**config.__dict__, "kappa": 0})
    scored, _ = score_exposure(frame, values)
    pd.testing.assert_series_equal(
        scored["shrunk_median"], scored["baseline_median"], check_names=False
    )


def test_population_relative_score_distinguishes_stable_high_exposure(
    small_config: Config,
) -> None:
    records: list[dict[str, object]] = []
    for day in range(2):
        for hour in (8, 9):
            for rider_number in range(1, 5):
                records.append(
                    {
                        "timestamp": pd.Timestamp(2026, 1, 5 + day, hour, tz="UTC"),
                        "rider_id": f"rider_{rider_number:03d}",
                        "grid_id": "g00_00",
                        "pm25_calibrated": 10.0 if rider_number <= 2 else 30.0,
                        "temperature": 21.0,
                        "humidity": 60.0,
                        "speed_kmh": 20.0,
                        "_day_index": day,
                        "_minute_index": hour * 60,
                    }
                )
    values = Config(**{**small_config.__dict__, "days": 2, "baseline_days": 1})
    scored, daily = score_exposure(pd.DataFrame(records), values)
    low = daily.loc[daily["rider_id"].isin(["rider_001", "rider_002"]), "median_population_score"]
    high = daily.loc[daily["rider_id"].isin(["rider_003", "rider_004"]), "median_population_score"]
    assert high.min() > low.max()
    assert scored["population_exposure_score"].between(0, 1).all()


def test_shrinkage_counts_use_reference_period_only(small_config: Config) -> None:
    frame, _ = generate_synthetic_sensor_data(small_config)
    scored, _ = score_exposure(frame, small_config)
    assert scored["baseline_count"].eq(small_config.baseline_days * 60).all()
