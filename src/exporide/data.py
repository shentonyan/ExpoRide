from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

from .config import Config

REQUIRED_COLUMNS = (
    "timestamp",
    "rider_id",
    "grid_id",
    "pm25_calibrated",
    "temperature",
    "humidity",
)
GRID_PATTERN = re.compile(r"^g\d{2}_\d{2}$")


def validate_sensor_frame(frame: pd.DataFrame) -> pd.DataFrame:
    missing = sorted(set(REQUIRED_COLUMNS) - set(frame.columns))
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    selected_columns = list(REQUIRED_COLUMNS)
    if "speed_kmh" in frame.columns:
        selected_columns.append("speed_kmh")
    clean = frame.loc[:, selected_columns].copy()
    clean["timestamp"] = pd.to_datetime(clean["timestamp"], utc=True, errors="raise")
    clean["rider_id"] = clean["rider_id"].astype(object)
    clean["grid_id"] = clean["grid_id"].astype(object)

    if clean.isna().any().any():
        raise ValueError("Sensor data contains missing values.")
    if clean.duplicated(["timestamp", "rider_id"]).any():
        raise ValueError("Duplicate timestamp/rider observations are not allowed.")
    if not clean["rider_id"].str.match(r"^rider_[0-9]{3,}$").all():
        raise ValueError("rider_id must be a pseudonymous rider_NNN identifier.")
    if not clean["grid_id"].map(lambda value: bool(GRID_PATTERN.fullmatch(value))).all():
        raise ValueError("grid_id must use the gXX_YY format.")

    numeric = cast(
        pd.DataFrame,
        clean[["pm25_calibrated", "temperature", "humidity"]].apply(pd.to_numeric, errors="raise"),
    )
    if not np.isfinite(numeric.to_numpy()).all():
        raise ValueError("Sensor values must be finite.")
    if (numeric["pm25_calibrated"] < 0).any():
        raise ValueError("PM2.5 cannot be negative.")
    if not numeric["humidity"].between(0, 100).all():
        raise ValueError("Humidity must be between 0 and 100 percent.")
    if not numeric["temperature"].between(-20, 60).all():
        raise ValueError("Temperature is outside the supported range.")

    if "speed_kmh" in clean.columns:
        clean["speed_kmh"] = pd.to_numeric(clean["speed_kmh"], errors="raise")
        if not clean["speed_kmh"].between(0, 80).all():
            raise ValueError("speed_kmh must be between 0 and 80.")
    clean[["pm25_calibrated", "temperature", "humidity"]] = numeric
    return clean.sort_values(["timestamp", "rider_id"]).reset_index(drop=True)


def load_sensor_csv(path: str | Path) -> tuple[pd.DataFrame, dict[str, object]]:
    source = Path(path)
    frame = validate_sensor_frame(pd.read_csv(source))
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    metadata: dict[str, object] = {
        "source_type": "csv",
        "source_path": source.name,
        "sha256": digest,
        "rows": len(frame),
        "riders": int(frame["rider_id"].nunique()),
        "timestamp_min": frame["timestamp"].min().isoformat(),
        "timestamp_max": frame["timestamp"].max().isoformat(),
        "contains_raw_gps": False,
    }
    return frame, metadata


def _pseudonymize_icarus_riders(values: pd.Series[Any]) -> pd.Series[Any]:
    identifiers = values.astype(str)
    mapping: dict[str, str] = {}
    used: set[str] = set()
    for source_id in sorted(identifiers.unique().tolist()):
        attempt = 0
        while True:
            digest = hashlib.sha256(f"exporide:icarus:{source_id}:{attempt}".encode()).digest()
            candidate = f"rider_{int.from_bytes(digest[:8], 'big') % 1_000_000_000:09d}"
            if candidate not in used:
                mapping[source_id] = candidate
                used.add(candidate)
                break
            attempt += 1
    return identifiers.map(mapping).astype("string")


def normalize_icarus(
    frame: pd.DataFrame,
    *,
    timestamp_column: str = "timestamp",
    rider_column: str = "ParticipantID",
    pm25_column: str = "pm25_calibrated",
    temperature_column: str = "temperature",
    humidity_column: str = "humidity",
    grid_column: str = "grid_id",
) -> tuple[pd.DataFrame, dict[str, object]]:
    mapping = {
        "timestamp": timestamp_column,
        "rider_id": rider_column,
        "grid_id": grid_column,
        "pm25_calibrated": pm25_column,
        "temperature": temperature_column,
        "humidity": humidity_column,
    }
    missing = sorted(set(mapping.values()) - set(frame.columns))
    if missing:
        raise ValueError(f"ICARUS mapping references missing columns: {', '.join(missing)}")
    renamed = frame.loc[:, list(mapping.values())].rename(
        columns={v: k for k, v in mapping.items()}
    )
    renamed["rider_id"] = _pseudonymize_icarus_riders(renamed["rider_id"])
    clean = validate_sensor_frame(renamed)
    metadata: dict[str, object] = {
        "source_type": "icarus_adapter",
        "doi": "10.5281/zenodo.4601542",
        "rows": len(clean),
        "riders": int(clean["rider_id"].nunique()),
        "column_mapping": mapping,
        "pseudonymization": "SHA-256 of full source identifier with collision check",
        "contains_raw_gps": False,
        "limitation": (
            "ICARUS is personal-exposure time series, not Hong Kong cycling trajectories."
        ),
    }
    return clean, metadata


def generate_synthetic_sensor_data(config: Config) -> tuple[pd.DataFrame, dict[str, object]]:
    rng = np.random.default_rng(config.seed)
    timestamps = pd.date_range(
        start=pd.Timestamp("2026-01-05", tz="UTC") + pd.Timedelta(hours=config.start_hour),
        periods=config.minutes_per_day,
        freq=f"{config.time_step_minutes}min",
    )
    rider_count = config.riders
    rows_per_day = len(timestamps) * rider_count
    row_count = rows_per_day * config.days

    rider_index = np.asarray(
        np.tile(np.arange(rider_count), config.days * len(timestamps)), dtype=int
    )
    minute_index = np.asarray(
        np.tile(np.arange(len(timestamps)), config.days * rider_count), dtype=int
    )
    day_index = np.asarray(np.repeat(np.arange(config.days), rows_per_day), dtype=int)
    rider_ids = np.array([f"rider_{index:03d}" for index in rider_index], dtype=object)

    grid_x = np.asarray((rider_index * 3 + minute_index // 45) % 16, dtype=int)
    grid_y = np.asarray((rider_index * 5 + minute_index // 60) % 12, dtype=int)
    grid_pairs: list[tuple[int, int]] = list(zip(grid_x, grid_y, strict=True))
    grid_ids = np.array([f"g{x:02d}_{y:02d}" for x, y in grid_pairs], dtype=object)

    hour = config.start_hour + minute_index / 60
    commute_peak = 7 * np.exp(-(((hour - 9.0) / 1.3) ** 2)) + 10 * np.exp(
        -(((hour - 18.3) / 1.5) ** 2)
    )
    corridor = 3.0 + 1.8 * np.sin(grid_x / 2.4) + 1.2 * np.cos(grid_y / 1.7)
    rider_bias = np.asarray(rng.normal(0, 1.4, rider_count))[rider_index]
    noise = rng.normal(0, 1.0, row_count)
    background = 13.0 + commute_peak + corridor + rider_bias + noise
    background = np.clip(background, 4.0, 65.0)

    fake_count = 0 if config.fake_fraction == 0 else max(1, int(rider_count * config.fake_fraction))
    fake_riders = {
        int(index)
        for index in np.asarray(rng.choice(rider_count, size=fake_count, replace=False), dtype=int)
    }
    fake_mask = np.array([int(rider) in fake_riders for rider in rider_index])
    pm25 = background * np.where(fake_mask, config.fake_pm25_multiplier, 1.0)

    day_timestamps = np.concatenate(
        [
            timestamps.tz_convert(None).to_numpy(dtype="datetime64[ns]") + np.timedelta64(day, "D")
            for day in range(config.days)
        ]
    )
    frame = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(np.repeat(day_timestamps, rider_count)),
            "rider_id": rider_ids,
            "grid_id": grid_ids,
            "pm25_calibrated": np.round(pm25, 3),
            "temperature": np.round(
                21.0 + 3.0 * np.sin(hour * np.pi / 12) + rng.normal(0, 0.4, row_count), 2
            ),
            "humidity": np.round(
                np.clip(66.0 - 0.8 * hour + rng.normal(0, 2, row_count), 25, 95), 2
            ),
            "speed_kmh": np.round(15 + ((rider_index + minute_index) % 11), 1),
            "_day_index": day_index,
            "_minute_index": minute_index,
        }
    )
    clean = validate_sensor_frame(frame)
    clean["_day_index"] = day_index
    clean["_minute_index"] = minute_index
    clean["_fake_mask"] = fake_mask
    metadata: dict[str, object] = {
        "source_type": "synthetic",
        "seed": config.seed,
        "rows": len(frame),
        "riders": rider_count,
        "days": config.days,
        "fake_riders": len(fake_riders),
        "contains_raw_gps": False,
        "limitation": (
            "Synthetic values validate software logic only; they are not field measurements."
        ),
        "required_columns_sha256": hashlib.sha256(
            json.dumps(list(REQUIRED_COLUMNS), separators=(",", ":")).encode()
        ).hexdigest(),
    }
    return clean, metadata


def export_public_sensor_summary(frame: pd.DataFrame, *, min_riders: int = 3) -> pd.DataFrame:
    if isinstance(min_riders, bool) or not isinstance(min_riders, int) or min_riders < 1:
        raise ValueError("min_riders must be a positive integer.")
    clean = validate_sensor_frame(frame)
    public = (
        clean.assign(window=clean["timestamp"].dt.floor("30min"))
        .groupby(["window", "grid_id"], as_index=False)
        .agg(
            pm25_median=("pm25_calibrated", "median"),
            distinct_riders=("rider_id", "nunique"),
        )
        .sort_values(["window", "grid_id"])
        .reset_index(drop=True)
    )
    return public.loc[public["distinct_riders"] >= min_riders].reset_index(drop=True)
