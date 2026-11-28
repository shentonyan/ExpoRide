from __future__ import annotations

import pandas as pd

from exporide.config import Config
from exporide.consistency import flag_inconsistent_observations


def test_repeated_readings_do_not_inflate_distinct_neighbor_count(
    small_config: Config,
) -> None:
    timestamps = pd.date_range("2026-01-05T08:00:00Z", periods=20, freq="1min")
    frame = pd.DataFrame(
        {
            "timestamp": list(timestamps) * 2,
            "rider_id": ["rider_001"] * 20 + ["rider_002"] * 20,
            "grid_id": ["g00_00"] * 40,
            "pm25_calibrated": [100.0] * 20 + [20.0] * 20,
        }
    )
    checked = flag_inconsistent_observations(frame, small_config)
    assert checked["neighbor_count"].eq(1).all()
    assert not checked["anomaly_flag"].any()


def test_leave_one_rider_out_flags_outlier_against_distinct_other_riders(
    small_config: Config,
) -> None:
    frame = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(["2026-01-05T08:00:00Z"] * 5, utc=True),
            "rider_id": [f"rider_{index:03d}" for index in range(1, 6)],
            "grid_id": ["g00_00"] * 5,
            "pm25_calibrated": [20.0, 20.5, 19.5, 20.2, 100.0],
        }
    )
    checked = flag_inconsistent_observations(frame, small_config)
    assert checked.loc[checked["rider_id"] == "rider_005", "anomaly_flag"].all()
    assert not checked.loc[checked["rider_id"] != "rider_005", "anomaly_flag"].any()
