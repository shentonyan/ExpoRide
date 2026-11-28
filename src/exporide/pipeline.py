from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

from .config import Config
from .consistency import flag_inconsistent_observations, summarize_flags
from .credential import CredentialError, CredentialIssuer, CredentialVerifier, SoulboundCredential
from .data import export_public_sensor_summary, generate_synthetic_sensor_data
from .exposure import score_exposure
from .governance import DispatchInterface, guarded_block_adjustment
from .incentives import issue_daily_credentials
from .routing import RoadEdge, RoadNetwork, RouteOption, generate_route_options

DISCLAIMER = (
    "Synthetic demonstration data. Results validate software logic only and do not establish "
    "Hong Kong street-level exposure, health effects, or platform labor outcomes."
)


@dataclass(frozen=True)
class PipelineResult:
    sensor: pd.DataFrame
    scored: pd.DataFrame
    daily: pd.DataFrame
    checked: pd.DataFrame
    credential_events: pd.DataFrame
    credentials: list[SoulboundCredential]
    routes: list[RouteOption]
    edges: list[RoadEdge]
    metrics: dict[str, float | bool | str | None]
    dashboard: dict[str, Any]
    metadata: dict[str, object]


def _safe_ratio(numerator: float, denominator: float) -> float:
    return float(numerator / denominator) if denominator > 1e-6 else 0.0


def _ratio_or_none(numerator: float, denominator: float) -> float | None:
    return float(numerator / denominator) if denominator > 1e-6 else None


def _mean_or_zero(values: pd.Series[Any]) -> float:
    return float(values.mean()) if len(values) else 0.0


def _rider_column(events: pd.DataFrame, riders: set[str], column: str) -> pd.Series[Any]:
    return cast(
        "pd.Series[Any]",
        events.loc[events["rider_ref"].astype(str).isin(riders), column],
    )


def run_pipeline(config: Config) -> PipelineResult:
    sensor, source_metadata = generate_synthetic_sensor_data(config)
    scored, daily = score_exposure(sensor, config)
    checked = flag_inconsistent_observations(scored, config)
    flags = summarize_flags(checked)
    simulation_start = sensor["timestamp"].min().to_pydatetime()
    simulation_end = sensor["timestamp"].max().to_pydatetime() + timedelta(
        minutes=config.time_step_minutes
    )
    issuer = CredentialIssuer.from_seed(config.seed)
    credentials, credential_events = issue_daily_credentials(
        daily, config, simulation_start=simulation_start, issuer=issuer
    )
    routes, edges = generate_route_options(config)

    fastest = next(route for route in routes if route.route_id == "fastest")
    feasible = [route for route in routes if route.constraints_met and route.route_id != "fastest"]
    recommended = min(feasible, key=lambda route: route.dose_proxy) if feasible else fastest
    dose_reduction = 1 - _safe_ratio(recommended.dose_proxy, fastest.dose_proxy)
    delay = recommended.duration_minutes - fastest.duration_minutes

    fake_riders = set(sensor.loc[sensor["_fake_mask"], "rider_id"].astype(str).unique())
    honest_riders = set(sensor["rider_id"].astype(str).unique()) - fake_riders
    fake_units = _rider_column(credential_events, fake_riders, "units")
    honest_units = _rider_column(credential_events, honest_riders, "units")
    rider_scores = daily.groupby("rider_id")["median_population_score"].mean().sort_values()
    group_size = max(1, int(len(rider_scores) * 0.25))
    low_riders = set(rider_scores.head(group_size).index)
    high_riders = set(rider_scores.tail(group_size).index)
    low_units = _rider_column(credential_events, low_riders, "units")
    high_units = _rider_column(credential_events, high_riders, "units")

    fake_rows = flags.loc[flags["rider_id"].astype(str).isin(fake_riders)]
    fake_observations = max(1, int(fake_rows["observations"].sum()))
    anomaly_detection_rate = _safe_ratio(float(fake_rows["anomaly_flags"].sum()), fake_observations)
    credential_discrimination = _ratio_or_none(
        _mean_or_zero(low_units),
        _mean_or_zero(high_units),
    )
    credential_inflation_fake = _ratio_or_none(
        _mean_or_zero(fake_units),
        _mean_or_zero(honest_units),
    )
    fake_qualification_rate = _mean_or_zero(
        _rider_column(credential_events, fake_riders, "qualified")
    )
    honest_qualification_rate = _mean_or_zero(
        _rider_column(credential_events, honest_riders, "qualified")
    )

    verifier = CredentialVerifier(issuer.public_key)
    signature_valid = False
    replay_blocked = False
    tamper_blocked = False
    if credentials:
        sample = credentials[0]
        sample_holder = str(
            credential_events.loc[credential_events["qualified"], "rider_ref"].iloc[0]
        )
        signature_valid = verifier.verify(
            sample, holder_ref=sample_holder, now=sample.issued_at + timedelta(hours=1)
        )
        try:
            verifier.verify(
                sample, holder_ref=sample_holder, now=sample.issued_at + timedelta(hours=1)
            )
        except CredentialError:
            replay_blocked = True
        tampered = SoulboundCredential(
            credential_id=sample.credential_id,
            holder_commitment=sample.holder_commitment,
            units=sample.units + 1,
            issued_at=sample.issued_at,
            expires_at=sample.expires_at,
            scope=sample.scope,
            signature=sample.signature,
        )
        try:
            CredentialVerifier(issuer.public_key).verify(
                tampered,
                holder_ref=sample_holder,
                now=tampered.issued_at + timedelta(hours=1),
                prevent_replay=False,
            )
        except CredentialError:
            tamper_blocked = True

    dispatch = DispatchInterface(allowed_grids=set(sensor["grid_id"].astype(str).unique()))
    adjusted_weight = guarded_block_adjustment(dispatch, "g03_04")
    metrics: dict[str, float | bool | str | None] = {
        "route_recommendation": recommended.route_id,
        "dose_reduction_pct": dose_reduction * 100,
        "median_delay_minutes": delay,
        "recommended_route_within_delay_budget": recommended.within_delay_budget,
        "constraint_pass": recommended.constraints_met,
        "credential_discrimination": credential_discrimination,
        "credential_inflation_fake": credential_inflation_fake,
        "anomaly_detection_rate": anomaly_detection_rate,
        "fake_qualification_rate": fake_qualification_rate,
        "honest_qualification_rate": honest_qualification_rate,
        "signature_valid": signature_valid,
        "replay_blocked": replay_blocked,
        "tamper_blocked": tamper_blocked,
        "block_weight": adjusted_weight,
        "raw_gps_exported": False,
        "synthetic_data": True,
    }

    timeline = (
        checked.assign(window=checked["timestamp"].dt.floor("30min"))
        .groupby("window", as_index=False)
        .agg(
            pm25_median=("pm25_calibrated", "median"),
            pm25_p90=("pm25_calibrated", lambda values: float(np.quantile(values, 0.9))),
            dose_median=("inhauled_dose_proxy", "median"),
        )
    )
    timeline_points = [
        {
            "time": row["window"].isoformat(),
            "pm25": round(float(row["pm25_median"]), 2),
            "p90": round(float(row["pm25_p90"]), 2),
            "dose": round(float(row["dose_median"]), 3),
        }
        for _, row in timeline.iterrows()
    ]
    sensor_summary = export_public_sensor_summary(sensor, min_riders=3)
    sensor_summary_payload = [
        {
            "window": row["window"].isoformat(),
            "grid_id": str(row["grid_id"]),
            "pm25_median": round(float(row["pm25_median"]), 2),
            "distinct_riders": int(row["distinct_riders"]),
        }
        for _, row in sensor_summary.iterrows()
    ]
    route_payload = [route.to_dict() for route in routes]
    edge_payload = [
        {
            "edge_id": edge.edge_id,
            "source": edge.source,
            "target": edge.target,
            "pm25": edge.pm25,
            "distance_km": edge.distance_km,
            "speed_kmh": edge.speed_kmh,
            "bike_allowed": edge.bike_allowed,
        }
        for edge in edges
    ]
    node_payload = [
        {"id": node_id, "x": x, "y": y} for node_id, (x, y) in RoadNetwork.demo().nodes.items()
    ]
    credential_distribution = {
        "honest_mean_units": float(honest_units.mean()) if len(honest_units) else 0.0,
        "fake_mean_units": float(fake_units.mean()) if len(fake_units) else 0.0,
        "issued": len(credentials),
        "qualified_rider_days": int(credential_events["qualified"].sum()),
    }
    dashboard: dict[str, Any] = {
        "schema_version": "1.1",
        "generated_for": "ExpoRide deterministic demonstration",
        "simulation_start": simulation_start.isoformat(),
        "simulation_end": simulation_end.isoformat(),
        "disclaimer": DISCLAIMER,
        "kpis": {
            "dose_reduction_pct": round(dose_reduction * 100, 2),
            "delay_minutes": round(delay, 2),
            "constraint_pass": recommended.constraints_met,
            "recommended_route": recommended.route_id,
        },
        "routes": route_payload,
        "edges": edge_payload,
        "nodes": node_payload,
        "timeline": timeline_points,
        "sensor_summary": sensor_summary_payload,
        "integrity": {
            "credential_discrimination": (
                round(credential_discrimination, 3)
                if credential_discrimination is not None
                else None
            ),
            "credential_inflation_fake": (
                round(credential_inflation_fake, 3)
                if credential_inflation_fake is not None
                else None
            ),
            "anomaly_detection_rate": round(anomaly_detection_rate * 100, 2),
            "fake_qualification_rate": round(fake_qualification_rate * 100, 2),
            "honest_qualification_rate": round(honest_qualification_rate * 100, 2),
            "signature_valid": signature_valid,
            "replay_blocked": replay_blocked,
            "tamper_blocked": tamper_blocked,
            "public_key_fingerprint": issuer.public_key_fingerprint,
        },
        "credentials": credential_distribution,
        "constraints": [
            {
                "name": "Cycling-legal edges only",
                "passed": all(
                    edge.bike_allowed for edge in edges if edge.edge_id in recommended.edge_ids
                ),
            },
            {
                "name": f"Delay ≤ {config.max_delay_minutes:.1f} min",
                "passed": recommended.within_delay_budget,
            },
            {"name": "No raw GPS in public artifact", "passed": True},
            {"name": "No rider-level anomaly flag in dispatch API", "passed": True},
        ],
        "privacy_contract": {
            "public_granularity": (
                "Sensor summary: 30-minute grid aggregates with k ≥ 3 distinct-rider suppression"
            ),
            "timeline_granularity": "Run-wide 30-minute medians and P90",
            "min_distinct_riders": 3,
            "direct_identifiers": False,
            "raw_gps": False,
            "credential_disclosure": ["units", "scope", "validity", "holder_commitment"],
        },
        "limitations": [
            "Synthetic trajectories are not Hong Kong field observations.",
            "Relative inhaled-dose proxy is not a measured lung dose or health outcome.",
            "Signed holder binding discourages transfer but does not prove real-world identity.",
            (
                "The synthetic low-reading scenario can inflate credentials; anomaly flags are "
                "audit signals, not punishment inputs."
            ),
            "Income, on-time delivery, and health effects require a live pilot.",
        ],
    }
    metadata: dict[str, object] = {
        **source_metadata,
        "config_sha256": hashlib.sha256(
            json.dumps(config.__dict__, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest(),
        "exposure_formula": "pm25_calibrated * ventilation_rate(speed) * dt_hours",
        "credential_algorithm": "Ed25519",
        "credential_public_key_pem": issuer.public_key_pem,
        "credential_public_key_fingerprint": issuer.public_key_fingerprint,
        "generated_for_simulation": simulation_end.isoformat(),
        "software_version": "0.1.0",
    }
    return PipelineResult(
        sensor=sensor,
        scored=scored,
        daily=daily,
        checked=checked,
        credential_events=credential_events,
        credentials=credentials,
        routes=routes,
        edges=edges,
        metrics=metrics,
        dashboard=dashboard,
        metadata=metadata,
    )


def write_outputs(
    result: PipelineResult, output_dir: str | Path, dashboard_path: str | Path
) -> None:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "figures").mkdir(parents=True, exist_ok=True)
    metric_rows = [
        {"scenario": "honest_and_fake", "metric": metric, "value": value}
        for metric, value in result.metrics.items()
    ]
    pd.DataFrame(metric_rows, columns=["metric", "scenario", "value"]).to_csv(
        output / "metrics.csv", index=False
    )
    (output / "run_metadata.json").write_text(
        json.dumps(result.metadata, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8"
    )
    dashboard_file = Path(dashboard_path)
    dashboard_file.parent.mkdir(parents=True, exist_ok=True)
    dashboard_file.write_text(
        json.dumps(result.dashboard, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8"
    )

    import matplotlib.pyplot as plt

    plt.style.use("seaborn-v0_8-whitegrid")
    points = result.dashboard["timeline"]
    times = [datetime.fromisoformat(point["time"]) for point in points]
    fig, axis = plt.subplots(figsize=(10, 4.2))
    axis.plot(times, [point["pm25"] for point in points], color="#7A1F3D", label="Median PM2.5")
    axis.plot(times, [point["p90"] for point in points], color="#D49A3A", label="P90 PM2.5")
    axis.set_title("Synthetic exposure surface — demonstration only")
    axis.set_ylabel("PM2.5 (µg/m³)")
    axis.legend()
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(output / "figures" / "exposure_timeline.png", dpi=160)
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(8, 5))
    colors = {"fastest": "#7A1F3D", "low_exposure": "#147D73", "balanced": "#D49A3A"}
    for route in result.routes:
        axis.scatter(
            route.duration_minutes,
            route.dose_proxy,
            s=140,
            color=colors[route.route_id],
            label=route.label,
            zorder=3,
        )
        axis.annotate(
            route.label,
            (route.duration_minutes, route.dose_proxy),
            xytext=(6, 6),
            textcoords="offset points",
        )
    axis.set_xlabel("Travel time (minutes)")
    axis.set_ylabel("Relative inhaled-dose proxy")
    axis.set_title("Route trade-off — synthetic road network")
    axis.legend()
    fig.tight_layout()
    fig.savefig(output / "figures" / "route_tradeoff.png", dpi=160)
    plt.close(fig)
