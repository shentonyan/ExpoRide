import { formatNumber, formatPercent } from '../lib/format';
import type { DashboardData } from '../types';
import { PageHeading, Panel, SectionHeading, StatusPill } from '../components/UI';

export function Integrity({ data }: { data: DashboardData }) {
  const checks = [
    {
      label: 'Signature valid',
      passed: data.integrity.signature_valid,
      passedLabel: 'Valid',
      failedLabel: 'Invalid',
    },
    {
      label: 'Replay blocked',
      passed: data.integrity.replay_blocked,
      passedLabel: 'Blocked',
      failedLabel: 'Not blocked',
    },
    {
      label: 'Tamper blocked',
      passed: data.integrity.tamper_blocked,
      passedLabel: 'Blocked',
      failedLabel: 'Not blocked',
    },
  ];
  const qualificationRates = [
    { label: 'Fake credentials', value: data.integrity.fake_qualification_rate },
    { label: 'Honest credentials', value: data.integrity.honest_qualification_rate },
  ];

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="Integrity"
        title="Credential checks, anomaly signals, and governance."
        description="Inspect the pipeline’s synthetic integrity results and the privacy boundary exposed to the dashboard. These flags are rendered from the artifact; the frontend does not perform cryptographic verification."
      />

      <div className="integrity-top-grid">
        <Panel>
          <SectionHeading
            eyebrow="Signed credential checks"
            title="Recorded verification outcomes"
            description="Synthetic software checks, not evidence of real-world identity or an independent security audit."
          />
          <ul className="integrity-check-list large-checks">
            {checks.map((check) => (
              <li key={check.label} className="check-row">
                <span>{check.label}</span>
                <StatusPill passed={check.passed} label={check.passed ? check.passedLabel : check.failedLabel} />
              </li>
            ))}
          </ul>
          <div className="credential-counts">
            <div>
              <span>Credentials issued</span>
              <strong>{formatNumber(data.credentials.issued)}</strong>
            </div>
            <div>
              <span>Qualified rider-days</span>
              <strong>{formatNumber(data.credentials.qualified_rider_days)}</strong>
            </div>
          </div>
        </Panel>

        <Panel className="qualification-panel">
          <SectionHeading
            eyebrow="Credential discrimination"
            title="Fake versus honest qualification"
            description="Synthetic qualification rates. They are not rider performance, health, or labor-outcome measures."
          />
          <figure className="rate-comparison" aria-label="Fake and honest credential qualification rates">
            {qualificationRates.map((rate) => (
              <div key={rate.label} className="rate-row">
                <div className="rate-label">
                  <span>{rate.label}</span>
                  <strong>{formatPercent(rate.value)}</strong>
                </div>
                <div className="rate-track" aria-hidden="true">
                  <span style={{ width: `${rate.value}%` }} />
                </div>
              </div>
            ))}
            <figcaption>Common percentage scale from 0 to 100.</figcaption>
          </figure>
          <dl className="compact-metrics">
            <div>
              <dt>Mean units · fake</dt>
              <dd>{formatNumber(data.credentials.fake_mean_units)}</dd>
            </div>
            <div>
              <dt>Mean units · honest</dt>
              <dd>{formatNumber(data.credentials.honest_mean_units)}</dd>
            </div>
          </dl>
        </Panel>
      </div>

      <Panel>
        <SectionHeading
          eyebrow="Anomaly detection"
          title="Aggregate detection and credential inflation"
          description="Only aggregate rates enter the public contract. Rider-level anomaly flags are excluded from the dispatch API."
        />
        <div className="integrity-metric-grid">
          <article className="integrity-metric">
            <span>Anomaly detection rate</span>
            <strong>{formatPercent(data.integrity.anomaly_detection_rate)}</strong>
            <div className="metric-bar" aria-hidden="true">
              <span style={{ width: `${data.integrity.anomaly_detection_rate}%` }} />
            </div>
            <small>Published aggregate rate</small>
          </article>
          <article className="integrity-metric">
            <span>Credential inflation · fake</span>
            <strong>
              {data.integrity.credential_inflation_fake === null
                ? 'n/a'
                : formatNumber(data.integrity.credential_inflation_fake, true)}
            </strong>
            <small>
              {data.integrity.credential_inflation_fake === null
                ? 'Undefined because the honest comparator has zero units'
                : 'Fake/honest mean-unit ratio'}
            </small>
          </article>
          <article className="integrity-metric">
            <span>Credential discrimination</span>
            <strong>
              {data.integrity.credential_discrimination === null
                ? 'n/a'
                : formatNumber(data.integrity.credential_discrimination, true)}
            </strong>
            <small>
              {data.integrity.credential_discrimination === null
                ? 'Undefined because the high-exposure comparator has zero units'
                : 'Low/high exposure mean-unit ratio'}
            </small>
          </article>
        </div>
      </Panel>

      <Panel className="governance-panel">
        <SectionHeading
          eyebrow="Governance & privacy contract"
          title="What leaves the private processing boundary"
          description="The dashboard is a public, static demonstration artifact. It exposes aggregate and synthetic route data only."
        />
        <div className="governance-grid">
          <div>
            <h3>Credential disclosure</h3>
            <ul className="token-list">
              {data.privacy_contract.credential_disclosure.map((field) => (
                <li key={field}>
                  <code>{field}</code>
                </li>
              ))}
            </ul>
            <p>Signed holder binding discourages transfer but does not prove real-world identity.</p>
          </div>
          <div>
            <h3>Public boundary</h3>
            <ul className="integrity-check-list">
              <li className="check-row">
                <span>Public granularity</span>
                <strong>{data.privacy_contract.public_granularity}</strong>
              </li>
              <li className="check-row">
                <span>Raw GPS included</span>
                <StatusPill passed={!data.privacy_contract.raw_gps} label={data.privacy_contract.raw_gps ? 'Included' : 'Excluded'} />
              </li>
              <li className="check-row">
                <span>Direct identifiers included</span>
                <StatusPill passed={!data.privacy_contract.direct_identifiers} label={data.privacy_contract.direct_identifiers ? 'Included' : 'Excluded'} />
              </li>
              <li className="check-row">
                <span>Rider-level anomaly flag in dispatch API</span>
                <StatusPill
                  passed={data.constraints.find((constraint) => constraint.name.includes('rider-level anomaly'))?.passed ?? false}
                  label="Excluded"
                />
              </li>
            </ul>
          </div>
        </div>
        <div className="privacy-callout">
          <strong>Interpretation boundary</strong>
          <p>
            Credential and anomaly rates describe this deterministic simulation only. Income, on-time delivery, and
            health effects require a live pilot.
          </p>
        </div>
      </Panel>
    </div>
  );
}
