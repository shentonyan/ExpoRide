import { doseReductionPct, getConstraintThreshold, getFastestRoute } from '../lib/data';
import { formatNumber, formatSignedMinutes } from '../lib/format';
import type { DashboardData } from '../types';
import { DecisionDelta, RouteComparison } from '../components/RouteComparison';
import { RouteMap } from '../components/RouteMap';
import { PageHeading, Panel, SectionHeading, StatusPill } from '../components/UI';

interface RouteLabProps {
  data: DashboardData;
  selectedRouteId: string;
  onSelectRoute: (routeId: string) => void;
}

export function RouteLab({ data, selectedRouteId, onSelectRoute }: RouteLabProps) {
  const selected = data.routes.find((route) => route.route_id === selectedRouteId) ?? data.routes[0];
  const fastest = getFastestRoute(data);
  const reduction = doseReductionPct(selected, fastest);
  const legalConstraint = data.constraints.find((constraint) => constraint.name === 'Cycling-legal edges only');
  const delayConstraint = data.constraints.find((constraint) => constraint.name.startsWith('Delay'));
  const artifactConstraints = data.constraints.filter(
    (constraint) => constraint !== legalConstraint && constraint !== delayConstraint,
  );
  const delayLimit = delayConstraint ? getConstraintThreshold(delayConstraint.name) : null;
  const selectedEdges = data.edges.filter((edge) => selected.edge_ids.includes(edge.edge_id));
  const legalEdgeCount = selectedEdges.filter((edge) => edge.bike_allowed).length;
  const routeChecks = [
    {
      label: legalConstraint?.name ?? 'Cycling-legal edges only',
      passed: legalEdgeCount === selectedEdges.length,
      detail: `${legalEdgeCount} of ${selectedEdges.length} selected edges allow cycling`,
    },
    {
      label: delayConstraint?.name ?? 'Delay threshold',
      passed: delayLimit === null ? selected.constraints_met : selected.delay_vs_fastest <= delayLimit,
      detail:
        delayLimit === null
          ? 'Threshold not published in this artifact'
          : `${formatSignedMinutes(selected.delay_vs_fastest)} versus ${formatNumber(delayLimit)} min limit`,
    },
  ];

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="Route Lab"
        title="Inspect the constrained route choice."
        description="Switch between generated alternatives to compare proxy dose, travel time, and feasibility. The map and all route metrics update from the same JSON contract."
      />

      <div className="route-lab-grid">
        <Panel className="map-panel">
          <RouteMap data={data} route={selected} />
        </Panel>
        <Panel className="route-controls-panel">
          <SectionHeading
            eyebrow="Route selector"
            title="Choose an alternative"
            description="Selection updates the map, metrics, decision delta, and route constraints."
          />
          <div className="route-selector" role="group" aria-label="Select a route">
            {data.routes.map((route) => (
              <button
                key={route.route_id}
                type="button"
                className={`route-option ${selected.route_id === route.route_id ? 'active' : ''}`}
                aria-pressed={selected.route_id === route.route_id}
                onClick={() => onSelectRoute(route.route_id)}
              >
                <span className="route-option-top">
                  <strong>{route.label}</strong>
                  {data.kpis.recommended_route === route.route_id && <span className="mini-badge">Recommended</span>}
                </span>
                <span className="route-option-meta">
                  {formatNumber(route.duration_minutes)} min · {formatNumber(route.dose_proxy, true)} dose proxy
                </span>
              </button>
            ))}
          </div>

          <div className="selected-route-metrics" aria-live="polite">
            <div className="selected-route-title">
              <h3>{selected.label}</h3>
              <StatusPill passed={selected.constraints_met} label={selected.constraints_met ? 'Constraints pass' : 'Constraints fail'} />
            </div>
            <dl className="metric-list">
              <div>
                <dt>Dose proxy</dt>
                <dd>{formatNumber(selected.dose_proxy, true)}</dd>
              </div>
              <div>
                <dt>Duration</dt>
                <dd>{formatNumber(selected.duration_minutes)} min</dd>
              </div>
              <div>
                <dt>Distance</dt>
                <dd>{formatNumber(selected.distance_km)} km</dd>
              </div>
              <div>
                <dt>Delay vs fastest</dt>
                <dd>{formatSignedMinutes(selected.delay_vs_fastest)}</dd>
              </div>
              <div>
                <dt>Dose reduction</dt>
                <dd>{reduction === null ? 'Not measured' : formatNumber(reduction) + '%'}</dd>
              </div>
              <div>
                <dt>Pareto efficient</dt>
                <dd>{selected.pareto_efficient ? 'Yes' : 'No'}</dd>
              </div>
            </dl>
          </div>

          <div className="route-constraint-checks">
            <h3>Constraints</h3>
            <ul>
              {routeChecks.map((check) => (
                <li key={check.label}>
                  <div>
                    <span>{check.label}</span>
                    <StatusPill passed={check.passed} />
                  </div>
                  <small>{check.detail}</small>
                </li>
              ))}
            </ul>
            <p className="constraint-footnote">Overall route status: {selected.constraints_met ? 'passed' : 'not met'}.</p>
          </div>
        </Panel>
      </div>

      <Panel className="decision-change-panel">
        <SectionHeading
          eyebrow="Decision audit"
          title="Decision change vs fastest"
          description="A transparent trade-off between the fastest path and the selected exposure-aware alternative."
        />
        <DecisionDelta selected={selected} data={data} />
        <div className="decision-explainer">
          <h3>How to read the change</h3>
          <p>
            Dose reduction compares relative proxy totals, not measured lung dose. Detour is the added travel time
            over the fastest route. The constraint result reflects the selected route object in the public artifact.
          </p>
        </div>
      </Panel>

      <Panel>
        <SectionHeading
          eyebrow="Constraint contract"
          title="Route gates and public artifact checks"
          description="Route-level gates are recomputed from the selected path. Artifact and dispatch checks retain the recommended run’s published status."
        />
        <div className="constraint-contract-grid">
          <div>
            <h3>Selected route</h3>
            <ul className="contract-check-list">
              {routeChecks.map((check) => (
                <li key={check.label}>
                  <StatusPill passed={check.passed} />
                  <span>{check.label}</span>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h3>Public artifact &amp; dispatch</h3>
            <ul className="contract-check-list">
              {artifactConstraints.map((constraint) => (
                <li key={constraint.name}>
                  <StatusPill passed={constraint.passed} />
                  <span>{constraint.name}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </Panel>

      <Panel>
        <SectionHeading eyebrow="All alternatives" title="Generated route comparison" />
        <RouteComparison data={data} selectedRouteId={selected.route_id} />
      </Panel>
    </div>
  );
}
