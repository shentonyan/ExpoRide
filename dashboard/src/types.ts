export interface Constraint {
  name: string;
  passed: boolean;
}

export interface CredentialSummary {
  fake_mean_units: number;
  honest_mean_units: number;
  issued: number;
  qualified_rider_days: number;
}

export interface RoadEdge {
  bike_allowed: boolean;
  distance_km: number;
  edge_id: string;
  pm25: number;
  source: string;
  speed_kmh: number;
  target: string;
}

export interface RoadNode {
  id: string;
  x: number;
  y: number;
}

export interface RouteOption {
  constraints_met: boolean;
  delay_vs_fastest: number;
  distance_km: number;
  dose_proxy: number;
  duration_minutes: number;
  edge_ids: string[];
  label: string;
  node_ids: string[];
  pareto_efficient: boolean;
  route_id: string;
  within_delay_budget: boolean;
}

export interface PublicSensorSummary {
  distinct_riders: number;
  grid_id: string;
  pm25_median: number;
  window: string;
}

export interface TimelinePoint {
  dose: number;
  p90: number;
  pm25: number;
  time: string;
}

export interface IntegrityMetrics {
  anomaly_detection_rate: number;
  credential_discrimination: number | null;
  credential_inflation_fake: number | null;
  fake_qualification_rate: number;
  honest_qualification_rate: number;
  replay_blocked: boolean;
  signature_valid: boolean;
  tamper_blocked: boolean;
}

export interface PrivacyContract {
  credential_disclosure: string[];
  direct_identifiers: boolean;
  min_distinct_riders: number;
  public_granularity: string;
  raw_gps: boolean;
  timeline_granularity: string;
}

export interface DashboardData {
  constraints: Constraint[];
  credentials: CredentialSummary;
  disclaimer: string;
  edges: RoadEdge[];
  generated_for: string;
  integrity: IntegrityMetrics;
  kpis: {
    constraint_pass: boolean;
    delay_minutes: number;
    dose_reduction_pct: number;
    recommended_route: string;
  };
  limitations: string[];
  nodes: RoadNode[];
  privacy_contract: PrivacyContract;
  routes: RouteOption[];
  schema_version: string;
  sensor_summary: PublicSensorSummary[];
  simulation_end: string;
  simulation_start: string;
  timeline: TimelinePoint[];
}
