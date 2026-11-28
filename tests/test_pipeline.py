from __future__ import annotations

import json

import pytest

from exporide.config import Config
from exporide.pipeline import run_pipeline


@pytest.mark.integration
def test_pipeline_produces_public_safe_demo(small_config: Config) -> None:
    result = run_pipeline(small_config)
    assert result.metrics["synthetic_data"] is True
    assert result.metrics["raw_gps_exported"] is False
    assert result.metrics["constraint_pass"] is True
    assert result.metrics["signature_valid"] is True
    assert result.metrics["replay_blocked"] is True
    assert result.metrics["tamper_blocked"] is True
    assert float(result.metrics["dose_reduction_pct"]) > 0
    encoded = json.dumps(result.dashboard, allow_nan=False)
    assert "rider_001" not in encoded
    assert "latitude" not in encoded
    assert len(result.routes) == 3
    assert len(result.credentials) > 0
    summary = result.dashboard["sensor_summary"]
    assert isinstance(summary, list)
    assert all(row["distinct_riders"] >= 3 for row in summary)
    assert all(
        set(row) == {"window", "grid_id", "pm25_median", "distinct_riders"} for row in summary
    )
    assert result.dashboard["privacy_contract"]["min_distinct_riders"] == 3


@pytest.mark.parametrize("fake_fraction", [0.0, 1.0])
def test_pipeline_handles_empty_fake_or_honest_groups(
    small_config: Config, fake_fraction: float
) -> None:
    values = Config(**{**small_config.__dict__, "fake_fraction": fake_fraction})
    result = run_pipeline(values)
    encoded = json.dumps(result.dashboard, allow_nan=False)
    assert "NaN" not in encoded
    if fake_fraction == 0.0:
        assert float(result.metrics["credential_inflation_fake"]) == 0.0
        assert float(result.metrics["fake_qualification_rate"]) == 0.0
    else:
        assert result.metrics["credential_inflation_fake"] is None
        assert float(result.metrics["honest_qualification_rate"]) == 0.0
