from __future__ import annotations

import pytest

from exporide.config import Config


@pytest.fixture
def config() -> Config:
    return Config.from_yaml("configs/default.yaml")


@pytest.fixture
def small_config() -> Config:
    return Config(
        seed=20261128,
        riders=12,
        days=4,
        minutes_per_day=840,
        start_hour=8,
        time_step_minutes=1,
        grid_size_m=250,
        fake_fraction=0.3,
        fake_pm25_multiplier=0.6,
        baseline_days=3,
        kappa=10,
        trend_windows=6,
        credential_percentile=0.4,
        credential_streak_days=3,
        credential_units_per_day=1,
        credential_streak_bonus=1,
        credential_ttl_days=7,
        metabolic_multiplier=1.0,
        min_neighbor_riders=3,
        mad_multiplier=3.0,
        max_delay_minutes=2.0,
    )
