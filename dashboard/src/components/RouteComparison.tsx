import type { DashboardData, RouteOption } from '../types';
import { formatNumber, formatSignedMinutes } from '../lib/format';
import { doseReductionPct, getFastestRoute } from '../lib/data';
import { StatusPill } from './UI';

export function RouteComparison({
  data,
  selectedRouteId,
}: {
  data: DashboardData;
  selectedRouteId?: string;
}) {
  return (
    <div className="table-scroll">
      <table className="data-table route-table">
        <caption className="sr-only">Route comparison using synthetic dashboard data</caption>
        <thead>
          <tr>
            <th scope="col">Route</th>
            <th scope="col">Dose proxy</th>
            <th scope="col">Duration</th>
            <th scope="col">Delay</th>
            <th scope="col">Distance</th>
            <th scope="col">Delay budget</th>
            <th scope="col">Constraints</th>
          </tr>
        </thead>
        <tbody>
          {data.routes.map((route) => (
            <tr
              key={route.route_id}
              className={`${selectedRouteId === route.route_id ? 'selected-row' : ''} ${
                data.kpis.recommended_route === route.route_id ? 'recommended-row' : ''
              }`}
            >
              <th scope="row">
                <span className="route-name">{route.label}</span>
                <span className="row-meta">
                  {data.kpis.recommended_route === route.route_id ? 'Recommended' : route.route_id}
                  {route.pareto_efficient ? ' · Pareto efficient' : ''}
                </span>
              </th>
              <td>{formatNumber(route.dose_proxy, true)}</td>
              <td>{formatNumber(route.duration_minutes)} min</td>
              <td>{formatSignedMinutes(route.delay_vs_fastest)}</td>
              <td>{formatNumber(route.distance_km)} km</td>
              <td>
                <StatusPill
                  passed={route.within_delay_budget}
                  label={route.within_delay_budget ? 'Within budget' : 'Over budget'}
                />
              </td>
              <td>
                <StatusPill passed={route.constraints_met} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function DecisionDelta({ selected, data }: { selected: RouteOption; data: DashboardData }) {
  const fastest = getFastestRoute(data);
  const reduction = doseReductionPct(selected, fastest);
  return (
    <div className="decision-delta" aria-label="Decision change versus fastest">
      <div className="delta-item">
        <span>Dose reduction vs fastest</span>
        <strong>{reduction === null ? 'Not measured' : formatNumber(reduction) + '%'}</strong>
        <small>Relative proxy, not measured lung dose</small>
      </div>
      <div className="delta-item">
        <span>Detour / time</span>
        <strong>{formatSignedMinutes(selected.delay_vs_fastest)}</strong>
        <small>{formatNumber(selected.duration_minutes)} min total travel</small>
      </div>
      <div className="delta-item">
        <span>Constraint pass</span>
        <strong className={selected.constraints_met ? 'text-teal' : 'text-burgundy'}>
          {selected.constraints_met ? 'Passed' : 'Not met'}
        </strong>
        <small>{selected.constraints_met ? 'Declared route checks pass' : 'Review route checks'}</small>
      </div>
    </div>
  );
}
