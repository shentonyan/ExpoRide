import dashboardJson from '../../public/data/dashboard.json';
import type { DashboardData, RouteOption } from '../types';

export const dashboardData = dashboardJson as DashboardData;

export function getRoute(data: DashboardData, routeId: string): RouteOption {
  const route = data.routes.find((candidate) => candidate.route_id === routeId);
  if (!route) {
    throw new Error(`Route not found in dashboard contract: ${routeId}`);
  }
  return route;
}

export function getFastestRoute(data: DashboardData): RouteOption {
  return getRoute(data, 'fastest');
}

export function getRecommendedRoute(data: DashboardData): RouteOption {
  return getRoute(data, data.kpis.recommended_route);
}

export function doseReductionPct(selected: RouteOption, fastest: RouteOption): number | null {
  if (fastest.dose_proxy === 0) {
    return null;
  }
  return (1 - selected.dose_proxy / fastest.dose_proxy) * 100;
}

export function getConstraintThreshold(constraintName: string): number | null {
  const match = constraintName.match(/[\d.]+/);
  if (!match) {
    return null;
  }
  const value = Number(match[0]);
  return Number.isFinite(value) ? value : null;
}
