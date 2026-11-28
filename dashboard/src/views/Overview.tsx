import { getRecommendedRoute } from '../lib/data';
import { formatDateRange, formatNumber, formatPercent } from '../lib/format';
import type { DashboardData } from '../types';
import { DecisionDelta, RouteComparison } from '../components/RouteComparison';
import { RouteMap } from '../components/RouteMap';
import { TimelineChart } from '../components/TimelineChart';
import { PageHeading, Panel, SectionHeading, StatusPill } from '../components/UI';

function KpiCard({
  label,
  value,
  detail,
  accent,
}: {
  label: string;
  value: string;
  detail: string;
  accent: 'burgundy' | 'teal' | 'gold';
}) {
  return (
    <article className={`kpi-card kpi-${accent}`}>
      <p>{label}</p>
      <strong>{value}</strong>
      <span>{detail}</span>
    </article>
  );
}

function CheckRow({ label, passed }: { label: string; passed: boolean }) {
  return (
    <li className="check-row">
      <span>{label}</span>
      <StatusPill passed={passed} />
    </li>
  );
}

export function Overview({ data }: { data: DashboardData }) {
  const recommended = getRecommendedRoute(data);
  const passedConstraints = data.constraints.filter((constraint) => constraint.passed).length;

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="Demonstration overview"
        title="A lower-exposure route, within delivery constraints."
        description="Explore a deterministic routing prototype for a synthetic Hong Kong food-delivery cycling scenario. Every result below is generated from the public dashboard artifact."
      />

      <section className="kpi-grid" aria-label="Recommended route key performance indicators">
        <KpiCard
          label="Dose reduction"
          value={formatPercent(data.kpis.dose_reduction_pct)}
          detail="Relative proxy versus fastest route"
          accent="burgundy"
        />
        <KpiCard
          label="Added delay"
          value={`${formatNumber(data.kpis.delay_minutes)} min`}
          detail="Versus the fastest synthetic path"
          accent="gold"
        />
        <KpiCard
          label="Constraint gate"
          value={data.kpis.constraint_pass ? 'Passed' : 'Failed'}
          detail={`${passedConstraints} of ${data.constraints.length} declared checks passed`}
          accent="teal"
        />
        <KpiCard
          label="Recommended route"
          value={recommended.label}
          detail={`${formatNumber(recommended.distance_km)} km · ${formatNumber(recommended.duration_minutes)} min`}
          accent="burgundy"
        />
      </section>

      <div className="overview-primary-grid">
        <Panel className="map-panel">
          <SectionHeading
            eyebrow="Route map"
            title="Exposure-aware path selection"
            description="PM2.5 is encoded on each road edge; the selected route carries a gold halo."
          />
          <RouteMap data={data} route={recommended} />
        </Panel>
        <Panel className="decision-panel">
          <SectionHeading eyebrow="Recommended decision" title={recommended.label} />
          <div className="route-fact-grid">
            <div>
              <span>Dose proxy</span>
              <strong>{formatNumber(recommended.dose_proxy, true)}</strong>
            </div>
            <div>
              <span>Travel time</span>
              <strong>{formatNumber(recommended.duration_minutes)} min</strong>
            </div>
          </div>
          <h3 className="minor-heading">Decision change vs fastest</h3>
          <DecisionDelta selected={recommended} data={data} />
          <div className="constraint-summary">
            <div className="constraint-summary-head">
              <h3>Constraint gate</h3>
              <StatusPill passed={data.kpis.constraint_pass} label={data.kpis.constraint_pass ? 'Passed' : 'Failed'} />
            </div>
            <p>
              {passedConstraints} of {data.constraints.length} declared checks passed in the recommended artifact.
            </p>
            <ul className="check-list">
              {data.constraints.map((constraint) => (
                <CheckRow key={constraint.name} label={constraint.name} passed={constraint.passed} />
              ))}
            </ul>
          </div>
        </Panel>
      </div>

      <Panel>
        <SectionHeading
          eyebrow="Route comparison"
          title="Time, proxy dose, and feasibility"
          description="All alternatives are rendered from the same synthetic road network. Delay is measured against the fastest route."
        />
        <RouteComparison data={data} selectedRouteId={recommended.route_id} />
      </Panel>

      <div className="overview-secondary-grid">
        <Panel className="timeline-panel">
          <SectionHeading
            eyebrow="Exposure timeline"
            title="Aggregate conditions across the run"
            description={`${formatDateRange(data.simulation_start, data.simulation_end)} (UTC). These are synthetic aggregate series, not field measurements.`}
          />
          <TimelineChart data={data} />
        </Panel>
        <Panel className="integrity-summary-panel">
          <SectionHeading
            eyebrow="Integrity summary"
            title="Checks carried into the artifact"
            description="Software validation results only; not a security audit or field evaluation."
          />
          <ul className="integrity-check-list">
            <CheckRow label="Signed credential signature" passed={data.integrity.signature_valid} />
            <CheckRow label="Credential replay" passed={data.integrity.replay_blocked} />
            <CheckRow label="Credential tampering" passed={data.integrity.tamper_blocked} />
            <CheckRow label="Public raw GPS exclusion" passed={!data.privacy_contract.raw_gps} />
            <CheckRow label="Direct identifier exclusion" passed={!data.privacy_contract.direct_identifiers} />
          </ul>
          <div className="summary-callout">
            <span>Public granularity</span>
            <strong>{data.privacy_contract.public_granularity}</strong>
            <p>{data.privacy_contract.credential_disclosure.length} credential fields disclosed; raw trajectories are not part of this artifact.</p>
          </div>
        </Panel>
      </div>

      <Panel className="limitations-panel">
        <SectionHeading
          eyebrow="Limitations"
          title="What this demonstration does not establish"
          description="The dashboard validates prototype logic. It does not estimate real-world health, income, or platform labor effects."
        />
        <ol className="limitation-list">
          {data.limitations.map((limitation, index) => (
            <li key={limitation}>
              <span aria-hidden="true">0{index + 1}</span>
              <p>{limitation}</p>
            </li>
          ))}
        </ol>
      </Panel>
    </div>
  );
}
