import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import App from '../src/App';
import { compareOffers, replay } from '../src/lib/replay';
import summary from '../../docs/supplement/hong-kong-replay/data/summary.json';

describe('Hong Kong replay', () => {
  it('reconciles all four published policies without counting repeated directions twice', () => {
    const results = compareOffers();
    expect([results.count, results.directions]).toEqual(summary.strict_eligible.slice(0, 2));
    expect(replay.hours).toHaveLength(24);
    expect(replay.districts).toHaveLength(18);
    expect(results.totals.map(({ directions, hours, reviews, cents }) => [directions, hours, reviews, cents]))
      .toEqual(summary.policy.map(({ ods, hours, reviews, promised }) => [ods, hours, reviews, promised]));
    const slices = replay.hours.map((_, index) => compareOffers(-1, index));
    expect(slices.reduce((sum, slice) => sum + slice.count, 0)).toBe(results.count);
    for (const slice of slices) expect(slice.count).toBe(slice.directions);
  });

  it('filters by pickup district and HKT hour, including districts with no eligible routes', async () => {
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole('tab', { name: 'Hong Kong replay' }));
    const panel = within(screen.getByRole('tabpanel', { name: 'Hong Kong replay' }));
    expect(panel.getByRole('status')).toHaveTextContent('1,808 eligible route-hours across 104 directions');
    const district = panel.getByLabelText('Pickup district');
    await user.selectOptions(district, 'Tai Po District');
    expect(panel.getByRole('status')).toHaveTextContent('725 eligible route-hours across 35 directions');
    expect(panel.getByText('24 / 35')).toBeInTheDocument();
    await user.selectOptions(panel.getByLabelText('Hour starting (HKT)'), '24 Nov · 23:00');
    expect(panel.getByRole('status')).toHaveTextContent('27 eligible route-hours across 27 directions');
    expect(panel.getByRole('table')).toBeInTheDocument();
    await user.selectOptions(district, 'Eastern District');
    expect(panel.getByRole('status')).toHaveTextContent('No route-hours');
    expect(panel.queryByRole('table')).not.toBeInTheDocument();
    await user.click(panel.getByRole('button', { name: 'Reset filters' }));
    expect(panel.getByText('51 / 104')).toBeInTheDocument();
    expect(panel.getByText('92.19')).toBeInTheDocument();
    await user.click(screen.getByRole('tab', { name: 'Route Lab' }));
    expect(screen.getByText('Synthetic data')).toBeInTheDocument();
  });
});
