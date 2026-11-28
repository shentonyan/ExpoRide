from __future__ import annotations

import pytest

from exporide.governance import DispatchInterface, GovernanceViolationError


def test_block_level_weight_adjustment_is_allowed() -> None:
    dispatch = DispatchInterface()
    assert dispatch.adjust_weight("g03_04") == pytest.approx(1.05)
    assert dispatch.block_weights == {"g03_04": pytest.approx(1.05)}


def test_individual_level_adjustment_is_blocked() -> None:
    dispatch = DispatchInterface()
    with pytest.raises(GovernanceViolationError, match="block-level"):
        dispatch.adjust_weight("g03_04", block_level=False)


def test_rider_identifier_is_not_a_valid_grid() -> None:
    dispatch = DispatchInterface()
    for invalid in ("rider_001", "g_rider_001", "g3_04", "g03_04_extra"):
        with pytest.raises(GovernanceViolationError):
            dispatch.adjust_weight(invalid)


def test_dispatch_rejects_grids_outside_authorized_area() -> None:
    dispatch = DispatchInterface(allowed_grids={"g03_04"})
    assert dispatch.adjust_weight("g03_04") == pytest.approx(1.05)
    with pytest.raises(GovernanceViolationError, match="authorized"):
        dispatch.adjust_weight("g03_05")
