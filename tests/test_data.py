from __future__ import annotations

import pandas as pd
import pytest

from exporide.config import Config
from exporide.data import (
    export_public_sensor_summary,
    generate_synthetic_sensor_data,
    normalize_icarus,
    validate_sensor_frame,
)


def test_synthetic_data_is_deterministic_and_privacy_safe(config: Config) -> None:
    first, metadata = generate_synthetic_sensor_data(config)
    second, _ = generate_synthetic_sensor_data(config)
    pd.testing.assert_frame_equal(first, second)
    assert metadata["source_type"] == "synthetic"
    assert metadata["contains_raw_gps"] is False
    assert not {"latitude", "longitude", "lat", "lon"}.intersection(first.columns)
    assert len(first) == config.riders * config.days * config.minutes_per_day


def test_validator_rejects_duplicate_observations(config: Config) -> None:
    frame, _ = generate_synthetic_sensor_data(config)
    duplicate = pd.concat([frame.iloc[[0]], frame.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="Duplicate"):
        validate_sensor_frame(duplicate)


def test_validator_rejects_negative_pm25(config: Config) -> None:
    frame, _ = generate_synthetic_sensor_data(config)
    frame.loc[0, "pm25_calibrated"] = -1
    with pytest.raises(ValueError, match="negative"):
        validate_sensor_frame(frame)


def test_icarus_adapter_maps_full_participant_identifiers_without_collisions() -> None:
    source = pd.DataFrame(
        {
            "timestamp": ["2026-01-05T08:00:00Z", "2026-01-05T08:01:00Z"],
            "ParticipantID": ["THE_W_P001", "THE_W_P01"],
            "grid_id": ["g03_04", "g03_04"],
            "pm25_calibrated": [18.2, 18.3],
            "temperature": [21.0, 21.0],
            "humidity": [62.0, 62.0],
        }
    )
    clean, metadata = normalize_icarus(source)
    assert clean["rider_id"].nunique() == 2
    assert clean["rider_id"].str.fullmatch(r"rider_[0-9]{3,}").all()
    assert not {"THE_W_P001", "THE_W_P01"}.intersection(clean["rider_id"])
    assert metadata["source_type"] == "icarus_adapter"
    assert metadata["contains_raw_gps"] is False


def test_public_summary_removes_direct_identifiers(config: Config) -> None:
    frame, _ = generate_synthetic_sensor_data(config)
    summary = export_public_sensor_summary(frame)
    assert "rider_id" not in summary.columns
    assert summary["distinct_riders"].min() >= 3
    assert summary["distinct_riders"].max() <= config.riders


def test_public_summary_suppresses_groups_below_k_threshold() -> None:
    frame = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(
                [
                    "2026-01-05T08:00:00Z",
                    "2026-01-05T08:01:00Z",
                    "2026-01-05T08:02:00Z",
                    "2026-01-05T08:03:00Z",
                    "2026-01-05T08:04:00Z",
                ],
                utc=True,
            ),
            "rider_id": ["rider_001", "rider_002", "rider_001", "rider_002", "rider_003"],
            "grid_id": ["g00_00", "g00_00", "g01_00", "g01_00", "g01_00"],
            "pm25_calibrated": [18.0, 19.0, 20.0, 21.0, 22.0],
            "temperature": [21.0] * 5,
            "humidity": [60.0] * 5,
        }
    )
    summary = export_public_sensor_summary(frame, min_riders=3)
    assert summary["grid_id"].tolist() == ["g01_00"]
    assert summary["distinct_riders"].tolist() == [3]


@pytest.mark.parametrize(("fake_fraction", "expected_fake"), [(0.0, 0), (1.0, 12)])
def test_fake_rider_fraction_honors_boundaries(
    small_config: Config, fake_fraction: float, expected_fake: int
) -> None:
    values = Config(**{**small_config.__dict__, "fake_fraction": fake_fraction})
    frame, metadata = generate_synthetic_sensor_data(values)
    assert metadata["fake_riders"] == expected_fake
    assert int(frame["_fake_mask"].sum()) == (
        expected_fake * small_config.days * small_config.minutes_per_day
    )
