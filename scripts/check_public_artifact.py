from __future__ import annotations

import argparse
import csv
import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any

FORBIDDEN_KEYS = {
    "accountid",
    "anomalyflagcount",
    "anomalyflags",
    "credentialid",
    "email",
    "latitude",
    "longitude",
    "lat",
    "lon",
    "participantid",
    "phone",
    "privatekey",
    "riderid",
    "riderref",
    "signature",
}
FORBIDDEN_VALUE = re.compile(r"\brider_[0-9]{3,}\b", re.IGNORECASE)
GRID_PATTERN = re.compile(r"^g[0-9]{2}_[0-9]{2}$")
TOP_LEVEL_KEYS = {
    "constraints",
    "credentials",
    "disclaimer",
    "edges",
    "generated_for",
    "integrity",
    "kpis",
    "limitations",
    "nodes",
    "privacy_contract",
    "routes",
    "schema_version",
    "sensor_summary",
    "simulation_end",
    "simulation_start",
    "timeline",
}
ROUTE_KEYS = {
    "constraints_met",
    "delay_vs_fastest",
    "distance_km",
    "dose_proxy",
    "duration_minutes",
    "edge_ids",
    "label",
    "node_ids",
    "pareto_efficient",
    "route_id",
    "within_delay_budget",
}
SUMMARY_KEYS = {"distinct_riders", "grid_id", "pm25_median", "window"}
EDGE_KEYS = {"bike_allowed", "distance_km", "edge_id", "pm25", "source", "speed_kmh", "target"}
NODE_KEYS = {"id", "x", "y"}
KPI_KEYS = {"constraint_pass", "delay_minutes", "dose_reduction_pct", "recommended_route"}
PRIVACY_KEYS = {
    "credential_disclosure",
    "direct_identifiers",
    "min_distinct_riders",
    "public_granularity",
    "raw_gps",
    "timeline_granularity",
}
INTEGRITY_KEYS = {
    "anomaly_detection_rate",
    "credential_discrimination",
    "credential_inflation_fake",
    "fake_qualification_rate",
    "honest_qualification_rate",
    "public_key_fingerprint",
    "replay_blocked",
    "signature_valid",
    "tamper_blocked",
}
CREDENTIAL_KEYS = {"fake_mean_units", "honest_mean_units", "issued", "qualified_rider_days"}
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def inspect(value: Any, path: str = "$") -> list[str]:
    violations: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            normalized = re.sub(r"[^a-z0-9]", "", str(key).lower())
            if normalized in FORBIDDEN_KEYS:
                violations.append(child_path)
            violations.extend(inspect(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            violations.extend(inspect(child, f"{path}[{index}]"))
    elif isinstance(value, str) and FORBIDDEN_VALUE.search(value):
        violations.append(path)
    return violations


def _finite_number(value: Any, *, minimum: float = 0.0) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
        and float(value) >= minimum
    )


def _half_hour_timestamp(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return False
    return (
        parsed.tzinfo is not None
        and parsed.minute in {0, 30}
        and parsed.second == 0
        and parsed.microsecond == 0
    )


def validate_payload(payload: Any) -> list[str]:
    violations = inspect(payload)
    if not isinstance(payload, dict):
        return [*violations, "$"]

    keys = set(payload)
    if keys != TOP_LEVEL_KEYS:
        violations.append("$.top_level_keys")
    if payload.get("schema_version") != "1.1":
        violations.append("$.schema_version")
    disclaimer = payload.get("disclaimer")
    if not isinstance(disclaimer, str) or "synthetic" not in disclaimer.lower():
        violations.append("$.disclaimer")

    privacy = payload.get("privacy_contract")
    if not isinstance(privacy, dict):
        violations.append("$.privacy_contract")
        minimum_riders = 3
    else:
        if set(privacy) != PRIVACY_KEYS:
            violations.append("$.privacy_contract")
        minimum_riders = privacy.get("min_distinct_riders")
        if type(minimum_riders) is not int or minimum_riders != 3:
            violations.append("$.privacy_contract.min_distinct_riders")
            minimum_riders = 3
        if privacy.get("direct_identifiers") is not False:
            violations.append("$.privacy_contract.direct_identifiers")
        if privacy.get("raw_gps") is not False:
            violations.append("$.privacy_contract.raw_gps")
        granularity = privacy.get("public_granularity")
        if not isinstance(granularity, str) or "30-minute grid" not in granularity:
            violations.append("$.privacy_contract.public_granularity")
        timeline_granularity = privacy.get("timeline_granularity")
        if not isinstance(timeline_granularity, str) or "30-minute" not in timeline_granularity:
            violations.append("$.privacy_contract.timeline_granularity")

    routes = payload.get("routes")
    if not isinstance(routes, list) or len(routes) != 3:
        violations.append("$.routes")
    else:
        route_ids = [route.get("route_id") if isinstance(route, dict) else None for route in routes]
        if len(route_ids) != 3 or {str(route_id) for route_id in route_ids} != {
            "fastest",
            "low_exposure",
            "balanced",
        }:
            violations.append("$.routes.route_id")
        for index, route in enumerate(routes):
            route_path = f"$.routes[{index}]"
            if not isinstance(route, dict) or set(route) != ROUTE_KEYS:
                violations.append(route_path)
                continue
            for field in ("distance_km", "dose_proxy", "duration_minutes"):
                if not _finite_number(route[field]):
                    violations.append(f"{route_path}.{field}")
            if not _finite_number(route["delay_vs_fastest"], minimum=-math.inf):
                violations.append(f"{route_path}.delay_vs_fastest")
            for field in ("constraints_met", "pareto_efficient", "within_delay_budget"):
                if not isinstance(route[field], bool):
                    violations.append(f"{route_path}.{field}")
            if route["constraints_met"] != route["within_delay_budget"]:
                violations.append(f"{route_path}.constraints_met")

    edges = payload.get("edges")
    edge_ids: set[str] = set()
    if not isinstance(edges, list) or not edges:
        violations.append("$.edges")
    else:
        for index, edge in enumerate(edges):
            edge_path = f"$.edges[{index}]"
            if not isinstance(edge, dict):
                violations.append(edge_path)
                continue
            if set(edge) != EDGE_KEYS:
                violations.append(edge_path)
            edge_id = edge.get("edge_id")
            if not isinstance(edge_id, str) or edge_id in edge_ids:
                violations.append(f"{edge_path}.edge_id")
            else:
                edge_ids.add(edge_id)
            for field in ("distance_km", "pm25", "speed_kmh"):
                if not _finite_number(edge.get(field)):
                    violations.append(f"{edge_path}.{field}")
            if not isinstance(edge.get("bike_allowed"), bool):
                violations.append(f"{edge_path}.bike_allowed")

    nodes = payload.get("nodes")
    node_ids: set[str] = set()
    if not isinstance(nodes, list) or not nodes:
        violations.append("$.nodes")
    else:
        for index, node in enumerate(nodes):
            node_path = f"$.nodes[{index}]"
            if not isinstance(node, dict):
                violations.append(node_path)
                continue
            if set(node) != NODE_KEYS:
                violations.append(node_path)
            node_id = node.get("id")
            if not isinstance(node_id, str) or node_id in node_ids:
                violations.append(f"{node_path}.id")
            else:
                node_ids.add(node_id)
            if not all(
                isinstance(node.get(field), (int, float))
                and not isinstance(node.get(field), bool)
                and math.isfinite(float(node[field]))
                for field in ("x", "y")
            ):
                violations.append(f"{node_path}.coordinates")

    if isinstance(edges, list) and node_ids:
        for index, edge in enumerate(edges):
            if isinstance(edge, dict) and (
                edge.get("source") not in node_ids or edge.get("target") not in node_ids
            ):
                violations.append(f"$.edges[{index}].endpoints")

    if isinstance(routes, list) and edge_ids:
        cycling_allowed = {
            edge["edge_id"]
            for edge in edges
            if isinstance(edge, dict) and edge.get("bike_allowed") is True
        }
        for index, route in enumerate(routes):
            if not isinstance(route, dict):
                continue
            route_edges = route.get("edge_ids")
            if (
                not isinstance(route_edges, list)
                or not route_edges
                or not all(isinstance(edge_id, str) for edge_id in route_edges)
                or not set(route_edges).issubset(edge_ids)
                or not set(route_edges).issubset(cycling_allowed)
            ):
                violations.append(f"$.routes[{index}].edge_ids")

    summary = payload.get("sensor_summary")
    if not isinstance(summary, list):
        violations.append("$.sensor_summary")
    else:
        seen: set[tuple[str, str]] = set()
        for index, row in enumerate(summary):
            row_path = f"$.sensor_summary[{index}]"
            if not isinstance(row, dict) or set(row) != SUMMARY_KEYS:
                violations.append(row_path)
                continue
            window = row["window"]
            grid_id = row["grid_id"]
            if not _half_hour_timestamp(window):
                violations.append(f"{row_path}.window")
            if not isinstance(grid_id, str) or not GRID_PATTERN.fullmatch(grid_id):
                violations.append(f"{row_path}.grid_id")
            if not _finite_number(row["pm25_median"]):
                violations.append(f"{row_path}.pm25_median")
            distinct_riders = row["distinct_riders"]
            if (
                isinstance(distinct_riders, bool)
                or not isinstance(distinct_riders, int)
                or distinct_riders < minimum_riders
            ):
                violations.append(f"{row_path}.distinct_riders")
            if isinstance(window, str) and isinstance(grid_id, str):
                key = (window, grid_id)
                if key in seen:
                    violations.append(f"{row_path}.duplicate")
                seen.add(key)

    timeline = payload.get("timeline")
    if not isinstance(timeline, list) or not timeline:
        violations.append("$.timeline")
    else:
        for index, point in enumerate(timeline):
            point_path = f"$.timeline[{index}]"
            if not isinstance(point, dict) or set(point) != {"dose", "p90", "pm25", "time"}:
                violations.append(point_path)
                continue
            if not _half_hour_timestamp(point["time"]):
                violations.append(f"{point_path}.time")
            for field in ("dose", "p90", "pm25"):
                if not _finite_number(point[field]):
                    violations.append(f"{point_path}.{field}")
            if (
                _finite_number(point["p90"])
                and _finite_number(point["pm25"])
                and point["p90"] < point["pm25"]
            ):
                violations.append(f"{point_path}.p90")

    kpis = payload.get("kpis")
    if not isinstance(kpis, dict) or set(kpis) != KPI_KEYS:
        violations.append("$.kpis")
    else:
        if not isinstance(kpis["constraint_pass"], bool):
            violations.append("$.kpis.constraint_pass")
        if kpis["recommended_route"] not in {"fastest", "low_exposure", "balanced"}:
            violations.append("$.kpis.recommended_route")
        for field in ("delay_minutes", "dose_reduction_pct"):
            if not _finite_number(
                kpis[field], minimum=-math.inf if field == "delay_minutes" else 0
            ):
                violations.append(f"$.kpis.{field}")

    constraints = payload.get("constraints")
    if not isinstance(constraints, list) or not constraints:
        violations.append("$.constraints")
    else:
        for index, constraint in enumerate(constraints):
            if (
                not isinstance(constraint, dict)
                or set(constraint) != {"name", "passed"}
                or not isinstance(constraint["name"], str)
                or not isinstance(constraint["passed"], bool)
            ):
                violations.append(f"$.constraints[{index}]")
    integrity = payload.get("integrity")
    if not isinstance(integrity, dict) or set(integrity) != INTEGRITY_KEYS:
        violations.append("$.integrity")
    else:
        for field in ("replay_blocked", "signature_valid", "tamper_blocked"):
            if not isinstance(integrity[field], bool):
                violations.append(f"$.integrity.{field}")
        for field in (
            "anomaly_detection_rate",
            "credential_discrimination",
            "credential_inflation_fake",
            "fake_qualification_rate",
            "honest_qualification_rate",
        ):
            value = integrity[field]
            if value is not None and not _finite_number(value):
                violations.append(f"$.integrity.{field}")

    credentials = payload.get("credentials")
    if not isinstance(credentials, dict) or set(credentials) != CREDENTIAL_KEYS:
        violations.append("$.credentials")
    else:
        for field in ("fake_mean_units", "honest_mean_units"):
            if not _finite_number(credentials[field]):
                violations.append(f"$.credentials.{field}")
        for field in ("issued", "qualified_rider_days"):
            if type(credentials[field]) is not int or credentials[field] < 0:
                violations.append(f"$.credentials.{field}")

    limitations = payload.get("limitations")
    if not isinstance(limitations, list) or not all(
        isinstance(item, str) and item for item in limitations
    ):
        violations.append("$.limitations")
    return violations


def validate_metadata(metadata: Any) -> list[str]:
    violations = inspect(metadata)
    if not isinstance(metadata, dict):
        return [*violations, "$"]
    if metadata.get("source_type") != "synthetic":
        violations.append("$.source_type")
    if metadata.get("contains_raw_gps") is not False:
        violations.append("$.contains_raw_gps")
    digest = metadata.get("required_columns_sha256")
    if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
        violations.append("$.required_columns_sha256")
    return violations


def validate_metrics(path: Path) -> list[str]:
    violations: list[str] = []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != ["metric", "scenario", "value"]:
            return ["$.header"]
        seen: set[str] = set()
        for index, row in enumerate(reader):
            metric = row["metric"]
            if metric in seen:
                violations.append(f"$.rows[{index}].metric")
            seen.add(metric)
            violations.extend(inspect(row, f"$.rows[{index}]"))
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate public dashboard structure, privacy boundaries, and k-suppression."
    )
    parser.add_argument(
        "path", type=Path, nargs="?", default=Path("dashboard/public/data/dashboard.json")
    )
    args = parser.parse_args()
    violations = validate_payload(json.loads(args.path.read_text(encoding="utf-8")))
    metadata_path = REPOSITORY_ROOT / "outputs" / "run_metadata.json"
    metrics_path = REPOSITORY_ROOT / "outputs" / "metrics.csv"
    if metadata_path.is_file():
        violations.extend(
            f"{metadata_path.relative_to(REPOSITORY_ROOT)}:{item}"
            for item in validate_metadata(json.loads(metadata_path.read_text(encoding="utf-8")))
        )
    else:
        violations.append(str(metadata_path))
    if metrics_path.is_file():
        violations.extend(
            f"{metrics_path.relative_to(REPOSITORY_ROOT)}:{item}"
            for item in validate_metrics(metrics_path)
        )
    else:
        violations.append(str(metrics_path))
    for figure in ("exposure_timeline.png", "route_tradeoff.png"):
        figure_path = REPOSITORY_ROOT / "outputs" / "figures" / figure
        if not figure_path.is_file() or figure_path.stat().st_size == 0:
            violations.append(str(figure_path.relative_to(REPOSITORY_ROOT)))
    if violations:
        print("Public artifact check failed:")
        for violation in violations:
            print(f"- {violation}")
        return 1
    print(
        "Public artifact check passed: structure, direct-identifier, raw-GPS, "
        "and k-suppression rules hold."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
