from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest

from exporide.config import Config
from exporide.pipeline import PipelineResult, run_pipeline
from scripts.check_public_artifact import validate_metadata, validate_payload


@pytest.fixture(scope="module")
def demo_result() -> PipelineResult:
    return run_pipeline(Config.from_yaml("configs/default.yaml"))


@pytest.fixture
def public_payload(demo_result: PipelineResult) -> dict[str, Any]:
    payload = deepcopy(demo_result.dashboard)
    assert payload["sensor_summary"]
    return payload


def test_public_artifact_validator_accepts_generated_demo(public_payload: dict[str, Any]) -> None:
    assert validate_payload(public_payload) == []


def test_public_artifact_validator_accepts_metadata(demo_result: PipelineResult) -> None:
    assert validate_metadata(demo_result.metadata) == []


@pytest.mark.parametrize(
    ("field", "value", "suffix"),
    [
        ("distinct_riders", 2, "$.sensor_summary[0].distinct_riders"),
        ("grid_id", "g0_00", "$.sensor_summary[0].grid_id"),
        ("window", "2026-01-05T08:01:00+00:00", "$.sensor_summary[0].window"),
    ],
)
def test_public_artifact_validator_rejects_unsafe_summary_cells(
    public_payload: dict[str, Any], field: str, value: object, suffix: str
) -> None:
    public_payload["sensor_summary"][0][field] = value
    assert any(item.endswith(suffix) for item in validate_payload(public_payload))


def test_public_artifact_validator_rejects_duplicate_summary_cells(
    public_payload: dict[str, Any],
) -> None:
    duplicate_index = len(public_payload["sensor_summary"])
    public_payload["sensor_summary"].append(deepcopy(public_payload["sensor_summary"][0]))
    assert any(
        item.endswith(f"$.sensor_summary[{duplicate_index}].duplicate")
        for item in validate_payload(public_payload)
    )


def test_public_artifact_validator_rejects_nested_direct_identifiers(
    public_payload: dict[str, Any],
) -> None:
    public_payload["integrity"]["debug_holder"] = "rider_001"
    assert "$.integrity.debug_holder" in validate_payload(public_payload)


def test_public_artifact_validator_rejects_malformed_route_identifier(
    public_payload: dict[str, Any],
) -> None:
    public_payload["routes"][0]["route_id"] = ["fastest"]
    violations = validate_payload(public_payload)
    assert "$.routes.route_id" in violations
