from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class Config:
    seed: int
    riders: int
    days: int
    minutes_per_day: int
    start_hour: int
    time_step_minutes: int
    grid_size_m: int
    fake_fraction: float
    fake_pm25_multiplier: float
    baseline_days: int
    kappa: float
    trend_windows: int
    credential_percentile: float
    credential_streak_days: int
    credential_units_per_day: int
    credential_streak_bonus: int
    credential_ttl_days: int
    metabolic_multiplier: float
    min_neighbor_riders: int
    mad_multiplier: float
    max_delay_minutes: float

    @classmethod
    def from_yaml(cls, path: str | Path) -> Config:
        raw: dict[str, Any] = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("Configuration root must be a mapping.")
        values = {field: raw[field] for field in cls.__dataclass_fields__}
        config = cls(**values)
        config.validate()
        return config

    def validate(self) -> None:
        if self.riders < 4 or self.days < 2:
            raise ValueError("At least four riders and two days are required.")
        if not 0 <= self.fake_fraction <= 1:
            raise ValueError("fake_fraction must be between 0 and 1.")
        if not 0 < self.fake_pm25_multiplier <= 1:
            raise ValueError("fake_pm25_multiplier must be in (0, 1].")
        if self.baseline_days >= self.days:
            raise ValueError("baseline_days must be smaller than days.")
        if not 0 < self.credential_percentile < 1:
            raise ValueError("credential_percentile must be in (0, 1).")
        if self.kappa < 0 or self.metabolic_multiplier <= 0:
            raise ValueError("kappa must be non-negative and metabolic_multiplier positive.")
        if self.max_delay_minutes < 0:
            raise ValueError("max_delay_minutes must be non-negative.")
