import { formatDateRange } from '../lib/format';
import type { DashboardData } from '../types';
import { PageHeading, Panel, SectionHeading } from '../components/UI';

export function DataContract({ data }: { data: DashboardData }) {
  const boundaryRows = [
    {
      fields: 'schema_version, generated_for, simulation_start, simulation_end',
      boundary: 'Public',
      representation: 'Artifact metadata and synthetic simulation window',
    },
    {
      fields: 'nodes, edges',
      boundary: 'Public',
      representation: 'Synthetic road graph, PM2.5, distance, speed, and cycling access',
    },
    {
      fields: 'routes, kpis',
      boundary: 'Public',
      representation: 'Route alternatives, aggregate decision metrics, and feasibility flags',
    },
    {
      fields: 'sensor_summary',
      boundary: 'Public',
      representation: '30-minute grid median PM2.5 with fewer than three distinct riders suppressed',
    },
    {
      fields: 'timeline',
      boundary: 'Public',
      representation: 'Run-wide 30-minute PM2.5 medians, P90, and relative dose-proxy medians',
    },
    {
      fields: 'integrity, credentials',
      boundary: 'Public',
      representation: 'Aggregate verification flags, qualification rates, and counts',
    },
    {
      fields: 'constraints, privacy_contract, limitations',
      boundary: 'Public',
      representation: 'Governance rules, disclosure scope, and interpretation boundaries',
    },
    {
      fields: 'raw rider GPS trajectories',
      boundary: 'Private · excluded',
      representation: `Not included; raw_gps is ${String(data.privacy_contract.raw_gps)}`,
    },
    {
      fields: 'direct rider identifiers',
      boundary: 'Private · excluded',
      representation: `Not included; direct_identifiers is ${String(data.privacy_contract.direct_identifiers)}`,
    },
    {
      fields: 'rider-level anomaly flags',
      boundary: 'Dispatch API · excluded',
      representation: 'Only aggregate anomaly detection is published',
    },
    {
      fields: 'income, measured health, and platform labor outcomes',
      boundary: 'Not measured',
      representation: 'Require a live pilot; not present in the dashboard contract',
    },
  ];

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="Data Contract"
        title="A public artifact with an explicit privacy boundary."
        description="Understand which synthetic and aggregate fields are published, how they were generated, and how the route metrics are defined."
      />

      <Panel>
        <SectionHeading
          eyebrow="Field boundary"
          title="Public versus private data"
          description="The frontend imports the generated JSON at build time. It makes no runtime API, analytics, map-tile, or font requests."
        />
        <div className="table-scroll">
          <table className="data-table contract-table">
            <caption className="sr-only">Public and private dashboard field boundary</caption>
            <thead>
              <tr>
                <th scope="col">Field or data group</th>
                <th scope="col">Boundary</th>
                <th scope="col">Public representation</th>
              </tr>
            </thead>
            <tbody>
              {boundaryRows.map((row) => (
                <tr key={row.fields}>
                  <th scope="row">
                    <code>{row.fields}</code>
                  </th>
                  <td>
                    <span className={`boundary-label ${row.boundary.startsWith('Public') ? 'boundary-public' : 'boundary-private'}`}>
                      {row.boundary}
                    </span>
                  </td>
                  <td>{row.representation}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      <div className="contract-two-column">
        <Panel>
          <SectionHeading eyebrow="Data provenance" title="Source and scope" />
          <dl className="provenance-list">
            <div>
              <dt>Artifact</dt>
              <dd><code>dashboard/public/data/dashboard.json</code></dd>
            </div>
            <div>
              <dt>Generated for</dt>
              <dd>{data.generated_for}</dd>
            </div>
            <div>
              <dt>Schema version</dt>
              <dd><code>{data.schema_version}</code></dd>
            </div>
            <div>
              <dt>Simulation window</dt>
              <dd>{formatDateRange(data.simulation_start, data.simulation_end)} (UTC)</dd>
            </div>
            <div>
              <dt>Public granularity</dt>
              <dd>{data.privacy_contract.public_granularity}</dd>
            </div>
            <div>
              <dt>Published grid summary</dt>
              <dd>
                {data.sensor_summary.length.toLocaleString()} cells · k ≥ {data.privacy_contract.min_distinct_riders}
              </dd>
            </div>
            <div>
              <dt>Timeline granularity</dt>
              <dd>{data.privacy_contract.timeline_granularity}</dd>
            </div>
          </dl>
          <div className="provenance-callout">
            <strong>Synthetic provenance</strong>
            <p>{data.disclaimer}</p>
          </div>
        </Panel>

        <Panel>
          <SectionHeading eyebrow="Privacy rules" title="Minimum disclosure by design" />
          <ul className="privacy-rule-list">
            <li>
              <span aria-hidden="true">01</span>
              <div>
                <strong>No raw GPS</strong>
                <p>Road nodes are synthetic graph coordinates, not rider locations.</p>
              </div>
            </li>
            <li>
              <span aria-hidden="true">02</span>
              <div>
                <strong>No direct identifiers</strong>
                <p>The public artifact does not include rider names, account IDs, or contact data.</p>
              </div>
            </li>
            <li>
              <span aria-hidden="true">03</span>
              <div>
                <strong>Aggregate exposure signals</strong>
                <p>
                  {data.privacy_contract.public_granularity}. The timeline uses{' '}
                  {data.privacy_contract.timeline_granularity.toLowerCase()}.
                </p>
              </div>
            </li>
            <li>
              <span aria-hidden="true">04</span>
              <div>
                <strong>Bounded credential disclosure</strong>
                <p>Only {data.privacy_contract.credential_disclosure.map((field) => `“${field}”`).join(', ')} are disclosed.</p>
              </div>
            </li>
            <li>
              <span aria-hidden="true">05</span>
              <div>
                <strong>No rider-level dispatch flag</strong>
                <p>The dispatch boundary excludes individual anomaly flags.</p>
              </div>
            </li>
          </ul>
        </Panel>
      </div>

      <Panel className="formula-panel">
        <SectionHeading
          eyebrow="Formula"
          title="How route metrics are defined"
          description="The dashboard displays generated route values and derives only transparent comparisons between them."
        />
        <div className="formula-grid">
          <div>
            <h3>Relative inhaled-dose proxy</h3>
            <code>D(route) = Σ PM2.5(e) × ventilation_rate(speed(e)) × travel_time_hours(e)</code>
            <p>Summed across the route’s edges. This is a relative exposure proxy, not a measured lung dose or health outcome.</p>
          </div>
          <div>
            <h3>Dose reduction versus fastest</h3>
            <code>(D(fastest) − D(selected)) / D(fastest) × 100</code>
            <p>The overview KPI is supplied by the pipeline; Route Lab recomputes this comparison for each selected route.</p>
          </div>
          <div>
            <h3>Delay versus fastest</h3>
            <code>duration(selected) − duration(fastest)</code>
            <p>Reported in minutes. Distance and duration are sums of the selected edge values.</p>
          </div>
          <div>
            <h3>Constraint gate</h3>
            <code>kpis.constraint_pass</code>
            <p>
              A Boolean result from deterministic route and artifact checks. It is not a
              measured on-time delivery or service-quality rate.
            </p>
          </div>
        </div>
      </Panel>

      <Panel className="limitations-panel">
        <SectionHeading eyebrow="Limitations" title="Interpretation constraints" />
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
