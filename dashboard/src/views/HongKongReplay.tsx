import { useState } from 'react';
import { PageHeading, Panel } from '../components/UI';
import { compareOffers, replay } from '../lib/replay';
import './replay.css';

const count = (n: number) => n.toLocaleString('en-US');

export function HongKongReplay() {
  const [district, setDistrict] = useState(-1);
  const [hour, setHour] = useState(-1);
  const result = compareOffers(district, hour);

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="Hong Kong · 24–25 November 2025"
        title="When is a cleaner detour worth taking?"
        description="Compare four payment policies on the same pickup and delivery pairs. A direction counts once if the rider and platform could agree in at least one selected hour."
      />
      <Panel>
        <div className="replay-controls">
          <label>
            Pickup district
            <select value={district} onChange={(event) => setDistrict(Number(event.target.value))}>
              <option value={-1}>All districts</option>
              {replay.districts.map((d, i) => <option key={d} value={i}>{d}</option>)}
            </select>
          </label>
          <label>
            Hour starting (HKT)
            <select value={hour} onChange={(event) => setHour(Number(event.target.value))}>
              <option value={-1}>All hours</option>
              {replay.hours.map((t, i) => (
                <option key={t} value={i}>{t.slice(8, 10)} Nov · {t.slice(11, 16)}</option>
              ))}
            </select>
          </label>
          <button type="button" onClick={() => { setHour(-1); setDistrict(-1); }}>Reset filters</button>
        </div>
        <div role="status" className="replay-summary">
          {result.count > 0
            ? <>{count(result.count)} eligible route-hours across {count(result.directions)} directions</>
            : 'No route-hours pass the dose and time screens for this selection.'}
        </div>
        {result.count > 0 && (
          <div className="replay-results">
            <div>
              <h2 className="minor-heading">Participating directions</h2>
              <p className="section-description">Each bar shows the share of eligible directions.</p>
              {result.totals.map((row) => (
                <div key={row.name} className="replay-bar">
                  <span>{row.name}</span>
                  <strong>{row.directions} / {result.directions}</strong>
                  <div aria-hidden="true"><i style={{ width: (100 * row.directions / result.directions) + '%' }} /></div>
                </div>
              ))}
            </div>
            <div>
              <h2 className="minor-heading">Modeled offers</h2>
              <p className="section-description">Each direction counts separately in every participating hour.</p>
              <table>
                <caption className="sr-only">Participating route-hours, expedited reviews and promised payments</caption>
                <thead><tr><th>Policy</th><th>Hours</th><th>Reviews</th><th>HK$</th></tr></thead>
                <tbody>
                  {result.totals.map((row) => (
                    <tr key={row.name}>
                      <th scope="row">{row.name}</th>
                      <td>{count(row.hours)}</td>
                      <td>{row.reviews}</td>
                      <td>{(row.cents / 100).toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Panel>
      <div className="replay-notes">
        <p><strong>How to read the offers.</strong> A top-up raises a fixed offer to the smallest acceptable cent when the platform can afford it. Selective review tries routine terms first. Reviews count expedited cases and HK$ shows the total promised.</p>
        <p><strong>Data window.</strong> The replay pairs one day of archived PM₂.₅ readings with a December 2026 road network. One route-hour represents one direction in one hour, regardless of order volume. <a href="https://github.com/shentonyan/ExpoRide/tree/main/docs/supplement/hong-kong-replay">Inspect the records and assumptions</a>.</p>
      </div>
    </div>
  );
}
