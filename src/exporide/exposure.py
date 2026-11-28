from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Config

EPSILON = 1e-6


def ventilation_rate(
    speed_kmh: float | np.ndarray[tuple[int, ...], np.dtype[np.float64]],
    metabolic_multiplier: float = 1.0,
) -> float | np.ndarray[tuple[int, ...], np.dtype[np.float64]]:
    if metabolic_multiplier <= 0:
        raise ValueError("metabolic_multiplier must be positive.")
    speed = np.clip(np.asarray(speed_kmh, dtype=float), 0, 25)
    rate = 0.5 + 0.1 * speed
    result = rate * metabolic_multiplier
    return float(result) if result.ndim == 0 else result


def _add_time_fields(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    if "_day_index" not in result:
        dates = pd.factorize(result["timestamp"].dt.date, sort=True)[0]
        result["_day_index"] = dates
    if "_minute_index" not in result:
        origin = result["timestamp"].min().floor("D") + pd.Timedelta(hours=8)
        result["_minute_index"] = (result["timestamp"] - origin).dt.total_seconds().div(60).astype(
            int
        ) % (24 * 60)
    result["_day_index"] = result["_day_index"].astype("int64")
    result["_minute_index"] = result["_minute_index"].astype("int64")
    result["_hour"] = (result["_minute_index"] // 60).astype("int64")
    return result


def score_exposure(frame: pd.DataFrame, config: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    scored = _add_time_fields(frame)
    if "speed_kmh" not in scored:
        scored["speed_kmh"] = 20.0
    dt_hours = config.time_step_minutes / 60
    scored["inhauled_dose_proxy"] = (
        scored["pm25_calibrated"].astype(float)
        * ventilation_rate(scored["speed_kmh"].to_numpy(), config.metabolic_multiplier)
        * dt_hours
    )

    reference = scored.loc[scored["_day_index"] < config.baseline_days].copy()
    if reference.empty:
        raise ValueError("No reference-period observations are available.")
    baseline = (
        reference.groupby(["rider_id", "_hour"])["inhauled_dose_proxy"]
        .agg(
            baseline_count="size",
            baseline_median="median",
            baseline_mad=lambda values: float(np.median(np.abs(values - np.median(values)))),
        )
        .reset_index()
    )
    global_baseline = float(reference["inhauled_dose_proxy"].median())
    global_mad = float(np.median(np.abs(reference["inhauled_dose_proxy"] - global_baseline)))
    global_mad = max(global_mad, EPSILON)
    global_p90 = float(reference["inhauled_dose_proxy"].quantile(0.9))

    baseline["baseline_median"] = baseline["baseline_median"].fillna(global_baseline)
    baseline["baseline_mad"] = baseline["baseline_mad"].clip(lower=EPSILON).fillna(global_mad)
    population = (
        baseline.groupby("_hour")
        .agg(
            population_median=("baseline_median", "median"),
            population_mad=("baseline_mad", "median"),
        )
        .reset_index()
    )
    population["population_mad"] = population["population_mad"].clip(lower=EPSILON)

    scored = scored.merge(baseline, on=["rider_id", "_hour"], how="left", validate="many_to_one")
    scored = scored.merge(population, on="_hour", how="left", validate="many_to_one")
    scored[["baseline_median", "population_median"]] = scored[
        ["baseline_median", "population_median"]
    ].fillna(global_baseline)
    scored[["baseline_mad", "population_mad"]] = scored[["baseline_mad", "population_mad"]].fillna(
        global_mad
    )

    if config.kappa > 0:
        shrinkage: pd.Series[float] = scored["baseline_count"] / (
            scored["baseline_count"] + config.kappa
        )
    else:
        shrinkage = pd.Series(1.0, index=scored.index)
    scored["shrunk_median"] = (
        shrinkage * scored["baseline_median"] + (1 - shrinkage) * scored["population_median"]
    )
    scored["shrunk_mad"] = (
        shrinkage * scored["baseline_mad"] + (1 - shrinkage) * scored["population_mad"]
    )
    scored["exposure_z"] = np.abs(scored["inhauled_dose_proxy"] - scored["shrunk_median"]) / (
        scored["shrunk_mad"] + EPSILON
    )
    scored["exposure_score"] = 1 - np.exp(-scored["exposure_z"])
    scored["population_dose_ratio"] = scored["inhauled_dose_proxy"] / (
        scored["population_median"] + EPSILON
    )
    scored["population_exposure_score"] = scored["population_dose_ratio"] / (
        1 + scored["population_dose_ratio"]
    )

    daily = scored.groupby(["rider_id", "_day_index"], as_index=False).agg(
        median_score=("exposure_score", "median"),
        median_population_score=("population_exposure_score", "median"),
        mean_score=("exposure_score", "mean"),
        total_dose_proxy=("inhauled_dose_proxy", "sum"),
        p90_score=("exposure_score", lambda values: float(np.quantile(values, 0.9))),
        observations=("timestamp", "size"),
        covered_hours=("_hour", "nunique"),
    )
    daily["trend_increasing"] = False
    for (rider_id, day_index), group in scored.groupby(["rider_id", "_day_index"]):
        half_hour = group.groupby(group["_minute_index"] // 30)["inhauled_dose_proxy"].mean()
        recent = np.asarray(half_hour.tail(config.trend_windows).to_numpy(dtype=float), dtype=float)
        if len(recent) < 2:
            continue
        x = np.arange(len(recent), dtype=float)
        centered_x = x - float(np.mean(x))
        slope = float(
            np.dot(centered_x, recent - float(np.mean(recent))) / np.dot(centered_x, centered_x)
        )
        reference_scores = scored.loc[
            (scored["rider_id"] == rider_id) & (scored["_day_index"] < config.baseline_days),
            "inhauled_dose_proxy",
        ]
        threshold = float(reference_scores.quantile(0.9)) if len(reference_scores) else global_p90
        current = float(recent[-1])
        mask = (daily["rider_id"] == rider_id) & (daily["_day_index"] == day_index)
        daily.loc[mask, "trend_increasing"] = slope > 0 and current > threshold

    return scored, daily
