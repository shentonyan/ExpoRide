import { useId, useMemo, useState } from 'react';
import { formatNumber, formatShortDate, formatTime } from '../lib/format';
import type { DashboardData } from '../types';

type SeriesKey = 'pm25' | 'p90' | 'dose';

const series: Record<SeriesKey, { label: string; unit: string; color: string; decimals: number }> = {
  pm25: { label: 'PM2.5 median', unit: 'µg/m³', color: '#7A1F3D', decimals: 2 },
  p90: { label: 'PM2.5 p90', unit: 'µg/m³', color: '#D49A3A', decimals: 2 },
  dose: { label: 'Dose proxy median', unit: 'relative units', color: '#147D73', decimals: 3 },
};

const WIDTH = 760;
const HEIGHT = 260;
const MARGIN = { top: 20, right: 18, bottom: 38, left: 58 };

export function TimelineChart({ data }: { data: DashboardData }) {
  const [seriesKey, setSeriesKey] = useState<SeriesKey>('pm25');
  const titleId = useId();
  const descriptionId = useId();
  const activeSeries = series[seriesKey];
  const points = useMemo(
    () => data.timeline.map((point) => ({ time: point.time, value: point[seriesKey] })),
    [data.timeline, seriesKey],
  );
  const values = points.map((point) => point.value);
  const minValue = Math.min(...values);
  const maxValue = Math.max(...values);
  const padding = Math.max((maxValue - minValue) * 0.12, maxValue * 0.002);
  const yMin = minValue - padding;
  const yMax = maxValue + padding;
  const plotWidth = WIDTH - MARGIN.left - MARGIN.right;
  const plotHeight = HEIGHT - MARGIN.top - MARGIN.bottom;
  const xScale = (index: number) =>
    MARGIN.left + (index / Math.max(points.length - 1, 1)) * plotWidth;
  const yScale = (value: number) =>
    MARGIN.top + ((yMax - value) / (yMax - yMin || 1)) * plotHeight;
  const path = points
    .map((point, index) => `${index === 0 ? 'M' : 'L'} ${xScale(index).toFixed(2)} ${yScale(point.value).toFixed(2)}`)
    .join(' ');
  const areaPath = `${path} L ${xScale(points.length - 1)} ${MARGIN.top + plotHeight} L ${MARGIN.left} ${
    MARGIN.top + plotHeight
  } Z`;
  const yTicks = Array.from({ length: 4 }, (_, index) => yMin + ((yMax - yMin) * index) / 3);
  const dayStarts = points
    .map((point, index) => ({ point, index }))
    .filter(({ point, index }) => index === 0 || formatShortDate(point.time) !== formatShortDate(points[index - 1].time));
  const latest = points[points.length - 1];

  return (
    <div className="timeline-chart">
      <div className="chart-controls" role="group" aria-label="Timeline series">
        {(Object.keys(series) as SeriesKey[]).map((key) => (
          <button
            key={key}
            type="button"
            className="series-button"
            aria-pressed={seriesKey === key}
            onClick={() => setSeriesKey(key)}
          >
            <span style={{ backgroundColor: series[key].color }} aria-hidden="true" />
            {series[key].label}
          </button>
        ))}
      </div>
      <div className="chart-summary" aria-live="polite">
        <div>
          <span>Latest · {formatShortDate(latest.time)}, {formatTime(latest.time)} UTC</span>
          <strong>{formatNumber(latest.value, true)} {activeSeries.unit}</strong>
        </div>
        <div>
          <span>Observed range</span>
          <strong>
            {formatNumber(minValue, true)}–{formatNumber(maxValue, true)} {activeSeries.unit}
          </strong>
        </div>
      </div>
      <svg
        className="timeline-svg"
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-labelledby={`${titleId} ${descriptionId}`}
      >
        <title id={titleId}>{activeSeries.label} over the synthetic simulation window</title>
        <desc id={descriptionId}>
          {activeSeries.label} ranges from {formatNumber(minValue, true)} to {formatNumber(maxValue, true)}{' '}
          {activeSeries.unit}. The vertical scale expands to the selected series range. Exact values are available
          in the timeline data table.
        </desc>
        {yTicks.map((tick) => (
          <g key={tick} className="chart-gridline">
            <line x1={MARGIN.left} x2={WIDTH - MARGIN.right} y1={yScale(tick)} y2={yScale(tick)} />
            <text x={MARGIN.left - 10} y={yScale(tick) + 4} textAnchor="end">
              {formatNumber(tick, true)}
            </text>
          </g>
        ))}
        {dayStarts.map(({ point, index }) => (
          <text key={point.time} className="chart-axis-label" x={xScale(index)} y={HEIGHT - 12} textAnchor="middle">
            {formatShortDate(point.time)}
          </text>
        ))}
        <path d={areaPath} fill={activeSeries.color} opacity="0.08" />
        <path d={path} fill="none" stroke={activeSeries.color} strokeWidth="2.4" strokeLinejoin="round" />
        <circle
          cx={xScale(points.length - 1)}
          cy={yScale(latest.value)}
          r="4.5"
          fill={activeSeries.color}
          stroke="#fffdf9"
          strokeWidth="2"
        />
      </svg>
      <p className="chart-note">
        {points.length} synthetic observations · Independent vertical scale per series · Exact values below
      </p>
      <details className="data-details">
        <summary>View timeline data table</summary>
        <div className="table-scroll timeline-table-scroll">
          <table className="data-table compact-table">
            <caption className="sr-only">Synthetic exposure timeline data</caption>
            <thead>
              <tr>
                <th scope="col">Time (UTC)</th>
                <th scope="col">PM2.5 median</th>
                <th scope="col">PM2.5 p90</th>
                <th scope="col">Dose proxy</th>
              </tr>
            </thead>
            <tbody>
              {data.timeline.map((point) => (
                <tr key={point.time}>
                  <th scope="row">{formatShortDate(point.time)}, {formatTime(point.time)}</th>
                  <td>{formatNumber(point.pm25, true)}</td>
                  <td>{formatNumber(point.p90, true)}</td>
                  <td>{formatNumber(point.dose, true)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}
