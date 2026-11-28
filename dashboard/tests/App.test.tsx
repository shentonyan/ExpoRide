import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import App from '../src/App';

describe('Route Lab', () => {
  it('updates the map, metrics, decision delta, and constraints when a route is selected', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('tab', { name: 'Route Lab' }));
    const panel = within(screen.getByRole('tabpanel', { name: 'Route Lab' }));

    const lowExposure = panel.getByRole('button', { name: /Lowest exposure/ });
    const fastest = panel.getByRole('button', { name: /^Fastest/ });
    const balanced = panel.getByRole('button', { name: /^Balanced/ });

    expect(lowExposure).toHaveAttribute('aria-pressed', 'true');
    expect(panel.getByRole('group', { name: /Road network with Lowest exposure highlighted/ })).toBeInTheDocument();

    let decision = panel.getByLabelText('Decision change versus fastest');
    expect(within(decision).getByText('60.36%')).toBeInTheDocument();
    expect(within(decision).getByText('+1.35 min')).toBeInTheDocument();
    expect(within(decision).getByText('Passed')).toBeInTheDocument();

    await user.click(fastest);

    expect(fastest).toHaveAttribute('aria-pressed', 'true');
    expect(lowExposure).toHaveAttribute('aria-pressed', 'false');
    expect(panel.getByRole('group', { name: /Road network with Fastest highlighted/ })).toBeInTheDocument();
    decision = panel.getByLabelText('Decision change versus fastest');
    expect(within(decision).getByText('0%')).toBeInTheDocument();
    expect(within(decision).getByText('0 min')).toBeInTheDocument();
    expect(within(decision).getByText('Passed')).toBeInTheDocument();

    await user.click(balanced);

    expect(balanced).toHaveAttribute('aria-pressed', 'true');
    expect(panel.getByRole('group', { name: /Road network with Balanced highlighted/ })).toBeInTheDocument();
    decision = panel.getByLabelText('Decision change versus fastest');
    expect(within(decision).getByText('38.94%')).toBeInTheDocument();
    expect(within(decision).getByText('+0.52 min')).toBeInTheDocument();
  });

  it('supports keyboard operation of route controls and dashboard tabs', async () => {
    const user = userEvent.setup();
    render(<App />);

    const overviewTab = screen.getByRole('tab', { name: 'Overview' });
    overviewTab.focus();
    await user.keyboard('{ArrowRight}');

    const routeLabTab = screen.getByRole('tab', { name: 'Route Lab' });
    expect(routeLabTab).toHaveAttribute('aria-selected', 'true');
    expect(routeLabTab).toHaveFocus();

    const panel = within(screen.getByRole('tabpanel', { name: 'Route Lab' }));
    const fastest = panel.getByRole('button', { name: /^Fastest/ });
    fastest.focus();
    await user.keyboard('{Enter}');
    expect(fastest).toHaveAttribute('aria-pressed', 'true');
  });
});

describe('Privacy and integrity rendering', () => {
  it('renders integrity checks, qualification rates, anomaly detection, and disclosure boundaries', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('tab', { name: 'Integrity' }));
    const integrity = within(screen.getByRole('tabpanel', { name: 'Integrity' }));

    expect(integrity.getByRole('heading', { name: 'Recorded verification outcomes' })).toBeInTheDocument();
    expect(integrity.getByText('Signature valid')).toBeInTheDocument();
    expect(integrity.getByText('Replay blocked')).toBeInTheDocument();
    expect(integrity.getByText('Tamper blocked')).toBeInTheDocument();
    expect(integrity.getByText('Valid')).toBeInTheDocument();
    expect(integrity.getAllByText('Blocked')).toHaveLength(2);
    expect(integrity.getByText('100%')).toBeInTheDocument();
    expect(integrity.getByText('17.5%')).toBeInTheDocument();
    expect(integrity.getByText('29.54%')).toBeInTheDocument();
    expect(integrity.getByText('5.714')).toBeInTheDocument();
    expect(integrity.getByText('n/a')).toBeInTheDocument();
    expect(
      integrity.getByText(
        'Sensor summary: 30-minute grid aggregates with k ≥ 3 distinct-rider suppression',
      ),
    ).toBeInTheDocument();
    expect(integrity.getByText('Raw GPS included')).toBeInTheDocument();
    expect(integrity.getByText('Direct identifiers included')).toBeInTheDocument();
    expect(integrity.getByText('units')).toBeInTheDocument();
    expect(integrity.getByText('holder_commitment')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: 'Data Contract' }));
    const contract = within(screen.getByRole('tabpanel', { name: 'Data Contract' }));

    expect(contract.getByRole('heading', { name: 'Public versus private data' })).toBeInTheDocument();
    expect(contract.getByText('raw rider GPS trajectories')).toBeInTheDocument();
    expect(contract.getByText('direct rider identifiers')).toBeInTheDocument();
    expect(contract.getByText('rider-level anomaly flags')).toBeInTheDocument();
    expect(contract.getByText(/D\(route\) = Σ/)).toBeInTheDocument();
    expect(contract.getByText('sensor_summary')).toBeInTheDocument();
    expect(contract.getByText(/cells · k ≥ 3/)).toBeInTheDocument();
    expect(contract.getByText('kpis.constraint_pass')).toBeInTheDocument();
    expect(
      contract.getByText(/Boolean result from deterministic route and artifact checks/)
    ).toBeInTheDocument();
    expect(contract.getByText('Synthetic trajectories are not Hong Kong field observations.')).toBeInTheDocument();
  });
});
