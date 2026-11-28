from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Config


def _leave_one_rider_out_statistics(frame: pd.DataFrame, city_median: float) -> pd.DataFrame:
    rider_windows = frame.groupby(["grid_id", "_window", "rider_id"], as_index=False).agg(
        rider_pm25=("pm25_calibrated", "mean")
    )
    records: list[dict[str, object]] = []
    for (grid_id, window), group in rider_windows.groupby(["grid_id", "_window"], sort=False):
        riders = group["rider_id"].to_numpy()
        values = group["rider_pm25"].to_numpy(dtype=float)
        for index, rider_id in enumerate(riders):
            others = np.delete(values, index)
            neighbor_count = len(others)
            neighbor_median = float(np.median(others)) if neighbor_count else city_median
            neighbor_mad = (
                float(np.median(np.abs(others - neighbor_median))) if neighbor_count else 0.0
            )
            records.append(
                {
                    "grid_id": grid_id,
                    "_window": window,
                    "rider_id": rider_id,
                    "neighbor_count": neighbor_count,
                    "neighbor_median": neighbor_median,
                    "neighbor_mad": neighbor_mad,
                }
            )
    return pd.DataFrame(
        records,
        columns=[
            "grid_id",
            "_window",
            "rider_id",
            "neighbor_count",
            "neighbor_median",
            "neighbor_mad",
        ],
    )


def flag_inconsistent_observations(frame: pd.DataFrame, config: Config) -> pd.DataFrame:
    checked = frame.copy()
    checked["_window"] = checked["timestamp"].dt.floor("30min")
    city_median = float(checked["pm25_calibrated"].median())
    neighbors = _leave_one_rider_out_statistics(checked, city_median)
    checked = checked.merge(
        neighbors,
        on=["grid_id", "_window", "rider_id"],
        how="left",
        validate="many_to_one",
    )
    deviation = np.abs(checked["pm25_calibrated"] - checked["neighbor_median"])
    checked["anomaly_flag"] = (checked["neighbor_count"] >= config.min_neighbor_riders) & (
        deviation > config.mad_multiplier * (checked["neighbor_mad"] + 0.25)
    )
    return checked


def summarize_flags(checked: pd.DataFrame) -> pd.DataFrame:
    summary = checked.groupby("rider_id", as_index=False).agg(
        observations=("timestamp", "size"),
        anomaly_flags=("anomaly_flag", "sum"),
        median_neighbor_count=("neighbor_count", "median"),
    )
    summary["flag_rate"] = summary["anomaly_flags"] / summary["observations"]
    return summary
