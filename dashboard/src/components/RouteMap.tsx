import { useEffect, useId, useState, type KeyboardEvent } from 'react';
import { formatNumber } from '../lib/format';
import type { DashboardData, RoadEdge, RouteOption } from '../types';

interface RouteMapProps {
  data: DashboardData;
  route: RouteOption;
}

const WIDTH = 760;
const HEIGHT = 390;
const MARGIN = 42;

function exposureColor(value: number, min: number, max: number): string {
  const ratio = max === min ? 0.5 : (value - min) / (max - min);
  const low = [20, 125, 115];
  const high = [122, 31, 61];
  const channels = low.map((channel, index) => Math.round(channel + (high[index] - channel) * ratio));
  return `rgb(${channels.join(', ')})`;
}

export function RouteMap({ data, route }: RouteMapProps) {
  const [activeEdgeId, setActiveEdgeId] = useState<string | null>(null);
  const titleId = useId();
  const descriptionId = useId();
  const nodeMap = new Map(data.nodes.map((node) => [node.id, node]));
  const edgeMap = new Map(data.edges.map((edge) => [edge.edge_id, edge]));
  const routeEdgeIds = new Set(route.edge_ids);
  const routeNodeIds = new Set(route.node_ids);
  const activeEdge = activeEdgeId ? edgeMap.get(activeEdgeId) : undefined;
  const minPm = Math.min(...data.edges.map((edge) => edge.pm25));
  const maxPm = Math.max(...data.edges.map((edge) => edge.pm25));
  const minX = Math.min(...data.nodes.map((node) => node.x));
  const maxX = Math.max(...data.nodes.map((node) => node.x));
  const minY = Math.min(...data.nodes.map((node) => node.y));
  const maxY = Math.max(...data.nodes.map((node) => node.y));

  useEffect(() => {
    setActiveEdgeId(null);
  }, [route.route_id]);

  function xScale(value: number) {
    return MARGIN + ((value - minX) / (maxX - minX || 1)) * (WIDTH - MARGIN * 2);
  }

  function yScale(value: number) {
    return MARGIN + ((maxY - value) / (maxY - minY || 1)) * (HEIGHT - MARGIN * 2);
  }

  function activateWithKeyboard(event: KeyboardEvent<SVGGElement>, edgeId: string) {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      setActiveEdgeId(edgeId);
    }
  }

  function edgeLabel(edge: RoadEdge) {
    return `${edge.edge_id}: PM2.5 ${formatNumber(edge.pm25)} µg/m³, ${formatNumber(edge.distance_km)} km, ${
      edge.bike_allowed ? 'cycling allowed' : 'closed to cycling'
    }`;
  }

  return (
    <div className="route-map-wrap">
      <div className="map-toolbar">
        <div>
          <span className="map-kicker">Synthetic road network</span>
          <strong>{route.label} highlighted</strong>
        </div>
        <span className="map-instruction">Tab to inspect edges</span>
      </div>
      <svg
        className="route-map"
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="group"
        aria-labelledby={`${titleId} ${descriptionId}`}
      >
        <title id={titleId}>Road network with {route.label} highlighted</title>
        <desc id={descriptionId}>
          Edge color encodes PM2.5 from teal at lower values to burgundy at higher values. Closed cycling edges
          are grey and dashed. Select or focus an edge to inspect its data.
        </desc>
        <g className="map-grid" aria-hidden="true">
          {[0.2, 0.4, 0.6, 0.8].map((fraction) => (
            <line
              key={`vertical-${fraction}`}
              x1={MARGIN + fraction * (WIDTH - MARGIN * 2)}
              x2={MARGIN + fraction * (WIDTH - MARGIN * 2)}
              y1={MARGIN - 12}
              y2={HEIGHT - MARGIN + 12}
            />
          ))}
          {[0.2, 0.4, 0.6, 0.8].map((fraction) => (
            <line
              key={`horizontal-${fraction}`}
              x1={MARGIN - 12}
              x2={WIDTH - MARGIN + 12}
              y1={MARGIN + fraction * (HEIGHT - MARGIN * 2)}
              y2={MARGIN + fraction * (HEIGHT - MARGIN * 2)}
            />
          ))}
        </g>
        <g aria-label="Road edges">
          {data.edges.map((edge) => {
            const source = nodeMap.get(edge.source);
            const target = nodeMap.get(edge.target);
            if (!source || !target) {
              return null;
            }
            const x1 = xScale(source.x);
            const y1 = yScale(source.y);
            const x2 = xScale(target.x);
            const y2 = yScale(target.y);
            const selected = routeEdgeIds.has(edge.edge_id);
            const active = activeEdgeId === edge.edge_id;
            const midpointX = (x1 + x2) / 2;
            const midpointY = (y1 + y2) / 2;
            return (
              <g
                key={edge.edge_id}
                className={`network-edge ${edge.bike_allowed ? '' : 'closed-edge'} ${
                  selected ? 'selected-edge' : ''
                } ${active ? 'active-edge' : ''}`}
                role="button"
                tabIndex={0}
                aria-label={edgeLabel(edge)}
                aria-pressed={active}
                onClick={() => setActiveEdgeId(edge.edge_id)}
                onFocus={() => setActiveEdgeId(edge.edge_id)}
                onKeyDown={(event) => activateWithKeyboard(event, edge.edge_id)}
              >
                {selected && <line className="edge-route-halo" x1={x1} y1={y1} x2={x2} y2={y2} />}
                <line
                  className="edge-core"
                  x1={x1}
                  y1={y1}
                  x2={x2}
                  y2={y2}
                  stroke={edge.bike_allowed ? exposureColor(edge.pm25, minPm, maxPm) : undefined}
                />
                {!edge.bike_allowed && (
                  <g className="closed-marker" aria-hidden="true">
                    <line x1={midpointX - 6} y1={midpointY - 6} x2={midpointX + 6} y2={midpointY + 6} />
                    <line x1={midpointX - 6} y1={midpointY + 6} x2={midpointX + 6} y2={midpointY - 6} />
                    <text x={midpointX + 12} y={midpointY + 4}>
                      Closed
                    </text>
                  </g>
                )}
              </g>
            );
          })}
        </g>
        <g aria-label="Road network nodes">
          {data.nodes.map((node) => {
            const selected = routeNodeIds.has(node.id);
            const endpoint = node.id === 'start' || node.id === 'end';
            const x = xScale(node.x);
            const y = yScale(node.y);
            const label = node.id.replaceAll('_', ' ');
            return (
              <g key={node.id} className={`map-node ${selected ? 'selected-node' : ''}`} aria-hidden="true">
                <circle cx={x} cy={y} r={endpoint ? 8 : selected ? 6 : 4.5} />
                <text x={x} y={y + (endpoint ? 24 : node.y === minY ? -13 : 20)} textAnchor="middle">
                  {endpoint ? label.toUpperCase() : label}
                </text>
              </g>
            );
          })}
        </g>
        {activeEdge && (
          <EdgeTooltip edge={activeEdge} nodeMap={nodeMap} xScale={xScale} yScale={yScale} />
        )}
      </svg>
      <div className="map-legend" aria-label="Map legend">
        <div className="exposure-legend">
          <span>PM2.5</span>
          <span className="legend-swatch legend-low" aria-hidden="true" />
          <span>{formatNumber(minPm)}</span>
          <span className="legend-swatch legend-mid" aria-hidden="true" />
          <span>{formatNumber((minPm + maxPm) / 2)}</span>
          <span className="legend-swatch legend-high" aria-hidden="true" />
          <span>{formatNumber(maxPm)} µg/m³</span>
        </div>
        <div className="route-legend">
          <span className="legend-line" aria-hidden="true" /> Selected route
          <span className="legend-line legend-closed" aria-hidden="true" /> Closed
        </div>
      </div>
      <div className="edge-inspector" aria-live="polite">
        {activeEdge ? (
          <>
            <div>
              <span className="inspector-label">Selected edge</span>
              <strong>{activeEdge.edge_id}</strong>
            </div>
            <dl>
              <div>
                <dt>PM2.5</dt>
                <dd>{formatNumber(activeEdge.pm25)} µg/m³</dd>
              </div>
              <div>
                <dt>Distance</dt>
                <dd>{formatNumber(activeEdge.distance_km)} km</dd>
              </div>
              <div>
                <dt>Speed</dt>
                <dd>{formatNumber(activeEdge.speed_kmh)} km/h</dd>
              </div>
              <div>
                <dt>Cycling</dt>
                <dd>{activeEdge.bike_allowed ? 'Allowed' : 'Closed'}</dd>
              </div>
            </dl>
          </>
        ) : (
          <p>Select an edge with a pointer, Enter, or Space to inspect its exposure and access data.</p>
        )}
      </div>
    </div>
  );
}

function EdgeTooltip({
  edge,
  nodeMap,
  xScale,
  yScale,
}: {
  edge: RoadEdge;
  nodeMap: Map<string, DashboardData['nodes'][number]>;
  xScale: (value: number) => number;
  yScale: (value: number) => number;
}) {
  const source = nodeMap.get(edge.source);
  const target = nodeMap.get(edge.target);
  if (!source || !target) {
    return null;
  }
  const x = Math.min(Math.max((xScale(source.x) + xScale(target.x)) / 2 - 82, 8), WIDTH - 172);
  const y = Math.max((yScale(source.y) + yScale(target.y)) / 2 - 68, 8);
  return (
    <g className="map-tooltip" aria-hidden="true">
      <rect x={x} y={y} width="164" height="52" rx="4" />
      <text x={x + 10} y={y + 20}>
        {edge.edge_id}
      </text>
      <text x={x + 10} y={y + 39}>
        PM2.5 {formatNumber(edge.pm25)} µg/m³
      </text>
    </g>
  );
}
