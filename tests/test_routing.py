from __future__ import annotations

import pytest

from exporide.config import Config
from exporide.routing import RoadNetwork, generate_route_options


def test_three_distinct_route_options(config: Config) -> None:
    routes, _ = generate_route_options(config)
    assert {route.route_id for route in routes} == {"fastest", "low_exposure", "balanced"}
    assert len({route.edge_ids for route in routes}) == 3
    assert all(route.constraints_met for route in routes)
    assert all(route.within_delay_budget for route in routes)
    assert all(route.pareto_efficient for route in routes)


def test_routes_never_use_closed_edges(config: Config) -> None:
    routes, edges = generate_route_options(config)
    closed = {edge.edge_id for edge in edges if not edge.bike_allowed}
    assert closed
    for route in routes:
        assert not closed.intersection(route.edge_ids)


def test_low_exposure_route_trades_small_delay_for_lower_dose(config: Config) -> None:
    routes, _ = generate_route_options(config)
    fastest = next(route for route in routes if route.route_id == "fastest")
    clean = next(route for route in routes if route.route_id == "low_exposure")
    assert clean.dose_proxy < fastest.dose_proxy
    assert 0 < clean.duration_minutes - fastest.duration_minutes <= config.max_delay_minutes


def test_network_rejects_unknown_weight() -> None:
    network = RoadNetwork.demo()
    with pytest.raises(ValueError, match="weight"):
        network.shortest_path("start", "end", weight="unknown")  # type: ignore[arg-type]
