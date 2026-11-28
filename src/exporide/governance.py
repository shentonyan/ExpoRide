from __future__ import annotations

import re

GRID_PATTERN = re.compile(r"^g\d{2}_\d{2}$")


class GovernanceViolationError(RuntimeError):
    pass


class DispatchInterface:
    def __init__(self, allowed_grids: set[str] | None = None) -> None:
        self._allowed_grids = frozenset(allowed_grids) if allowed_grids is not None else None
        self._block_weights: dict[str, float] = {}

    def adjust_weight(self, grid_id: str, block_level: bool = True) -> float:
        if not block_level:
            raise GovernanceViolationError("Only block-level dispatch weights are permitted.")
        if not isinstance(grid_id, str) or not GRID_PATTERN.fullmatch(grid_id):
            raise GovernanceViolationError("grid_id must identify a block, not an individual.")
        if self._allowed_grids is not None and grid_id not in self._allowed_grids:
            raise GovernanceViolationError("grid_id is outside the authorized dispatch area.")
        current = self._block_weights.get(grid_id, 1.0)
        adjusted = min(1.5, max(0.5, current * 1.05))
        self._block_weights[grid_id] = adjusted
        return adjusted

    @property
    def block_weights(self) -> dict[str, float]:
        return dict(self._block_weights)


def guarded_block_adjustment(dispatch: DispatchInterface, grid_id: str) -> float:
    return dispatch.adjust_weight(grid_id=grid_id, block_level=True)
