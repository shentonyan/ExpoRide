from __future__ import annotations

import heapq
import math
from dataclasses import asdict, dataclass

from .config import Config
from .exposure import ventilation_rate


@dataclass(frozen=True)
class RoadEdge:
    edge_id: str
    source: str
    target: str
    distance_km: float
    speed_kmh: float
    pm25: float
    bike_allowed: bool = True
    safety_score: float = 1.0


@dataclass(frozen=True)
class RouteOption:
    route_id: str
    label: str
    node_ids: tuple[str, ...]
    edge_ids: tuple[str, ...]
    distance_km: float
    duration_minutes: float
    dose_proxy: float
    delay_vs_fastest: float = 0.0
    within_delay_budget: bool = True
    constraints_met: bool = True
    pareto_efficient: bool = False

    def to_dict(self) -> dict[str, object]:
        payload = asdict(self)
        payload["node_ids"] = list(self.node_ids)
        payload["edge_ids"] = list(self.edge_ids)
        return payload


class RoadNetwork:
    def __init__(self, nodes: dict[str, tuple[float, float]], edges: list[RoadEdge]) -> None:
        self.nodes = nodes
        self.edges = edges
        self._adjacency: dict[str, list[tuple[str, RoadEdge]]] = {node: [] for node in nodes}
        for edge in edges:
            if edge.source not in nodes or edge.target not in nodes:
                raise ValueError("Every edge endpoint must exist in the road network.")
            self._adjacency[edge.source].append((edge.target, edge))
            self._adjacency[edge.target].append((edge.source, edge))

    @classmethod
    def demo(cls) -> RoadNetwork:
        nodes = {
            "start": (0.0, 3.0),
            "end": (6.0, 3.0),
            "fast_1": (1.5, 3.0),
            "fast_2": (3.0, 3.0),
            "fast_3": (4.5, 3.0),
            "clean_1": (1.0, 1.5),
            "clean_2": (2.75, 1.5),
            "clean_3": (4.25, 1.5),
            "clean_4": (5.0, 1.5),
            "balanced_1": (1.2, 2.0),
            "balanced_2": (3.0, 1.8),
            "balanced_3": (4.8, 2.0),
        }
        specifications = (
            ("start", "fast_1", 1.5, 15.0, 40.0),
            ("fast_1", "fast_2", 1.5, 15.0, 48.0),
            ("fast_2", "fast_3", 1.5, 15.0, 40.0),
            ("fast_3", "end", 1.5, 15.0, 38.0),
            ("start", "clean_1", 1.803, 18.0, 14.0),
            ("clean_1", "clean_2", 1.75, 18.0, 12.0),
            ("clean_2", "clean_3", 1.5, 18.0, 15.0),
            ("clean_3", "clean_4", 0.75, 18.0, 12.0),
            ("clean_4", "end", 1.803, 18.0, 14.0),
            ("start", "balanced_1", 1.562, 16.5, 22.0),
            ("balanced_1", "balanced_2", 1.807, 16.5, 28.0),
            ("balanced_2", "balanced_3", 1.812, 16.5, 20.0),
            ("balanced_3", "end", 1.562, 16.5, 22.0),
        )
        edges = [
            RoadEdge(
                edge_id=f"edge_{index:02d}",
                source=source,
                target=target,
                distance_km=distance,
                speed_kmh=speed,
                pm25=pm25,
                safety_score=0.95 if pm25 < 20 else 0.8,
            )
            for index, (source, target, distance, speed, pm25) in enumerate(specifications)
        ]
        edges.append(
            RoadEdge(
                edge_id="closed_service_road",
                source="fast_1",
                target="clean_1",
                distance_km=0.5,
                speed_kmh=30.0,
                pm25=10.0,
                bike_allowed=False,
            )
        )
        return cls(nodes, edges)

    def shortest_path(
        self,
        start: str,
        end: str,
        *,
        weight: str,
    ) -> tuple[tuple[str, ...], tuple[str, ...]]:
        if weight not in {"time", "dose", "balanced"}:
            raise ValueError("weight must be time, dose, or balanced.")
        queue: list[tuple[float, str, tuple[str, ...], tuple[str, ...]]] = [
            (0.0, start, (start,), ())
        ]
        best: dict[str, float] = {start: 0.0}
        while queue:
            cost, node, node_path, edge_path = heapq.heappop(queue)
            if node == end:
                return node_path, edge_path
            if cost > best[node]:
                continue
            for neighbor, edge in self._adjacency[node]:
                if not edge.bike_allowed:
                    continue
                duration = edge.distance_km / edge.speed_kmh
                dose = edge.pm25 * float(ventilation_rate(edge.speed_kmh)) * duration
                if weight == "time":
                    increment = duration
                elif weight == "dose":
                    increment = dose
                else:
                    increment = duration * 60 + 0.07 * dose
                next_cost = cost + increment
                if next_cost < best.get(neighbor, math.inf):
                    best[neighbor] = next_cost
                    heapq.heappush(
                        queue,
                        (
                            next_cost,
                            neighbor,
                            (*node_path, neighbor),
                            (*edge_path, edge.edge_id),
                        ),
                    )
        raise ValueError(f"No legal cycling route exists from {start} to {end}.")

    def summarize_route(
        self, route_id: str, label: str, path: tuple[str, ...], edge_ids: tuple[str, ...]
    ) -> RouteOption:
        by_id = {edge.edge_id: edge for edge in self.edges}
        selected = [by_id[edge_id] for edge_id in edge_ids]
        distance = sum(edge.distance_km for edge in selected)
        duration = sum(edge.distance_km / edge.speed_kmh * 60 for edge in selected)
        dose = sum(
            edge.pm25
            * float(ventilation_rate(edge.speed_kmh))
            * (edge.distance_km / edge.speed_kmh)
            for edge in selected
        )
        return RouteOption(route_id, label, path, edge_ids, distance, duration, dose)


def generate_route_options(config: Config) -> tuple[list[RouteOption], list[RoadEdge]]:
    network = RoadNetwork.demo()
    start, end = "start", "end"
    raw: list[RouteOption] = []
    for route_id, label, weight in (
        ("fastest", "Fastest", "time"),
        ("low_exposure", "Lowest exposure", "dose"),
        ("balanced", "Balanced", "balanced"),
    ):
        path, edge_ids = network.shortest_path(start, end, weight=weight)
        raw.append(network.summarize_route(route_id, label, path, edge_ids))

    fastest_duration = min(route.duration_minutes for route in raw)
    window_minutes = fastest_duration + config.max_delay_minutes
    adjusted: list[RouteOption] = []
    for route in raw:
        delay = route.duration_minutes - fastest_duration
        within_delay_budget = route.duration_minutes <= window_minutes + 1e-9
        adjusted.append(
            RouteOption(
                route_id=route.route_id,
                label=route.label,
                node_ids=route.node_ids,
                edge_ids=route.edge_ids,
                distance_km=route.distance_km,
                duration_minutes=route.duration_minutes,
                dose_proxy=route.dose_proxy,
                delay_vs_fastest=delay,
                within_delay_budget=within_delay_budget,
                constraints_met=within_delay_budget,
            )
        )

    for candidate in adjusted:
        efficient = not any(
            other.route_id != candidate.route_id
            and other.duration_minutes <= candidate.duration_minutes
            and other.dose_proxy <= candidate.dose_proxy
            and (
                other.duration_minutes < candidate.duration_minutes
                or other.dose_proxy < candidate.dose_proxy
            )
            for other in adjusted
        )
        object.__setattr__(candidate, "pareto_efficient", efficient)
    return adjusted, network.edges
