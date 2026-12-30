import type { DashboardData } from '../types';

interface HeaderProps {
  data: DashboardData;
  replay?: boolean;
}

export function Header({ data, replay }: HeaderProps) {
  return (
    <header className="site-header">
      <div className="header-inner">
        <div className="brand-lockup">
          <svg className="brand-mark" viewBox="0 0 44 44" aria-hidden="true">
            <path d="M8 31C15 31 14 13 22 13s7 18 14 18" />
            <circle cx="8" cy="31" r="4" />
            <circle cx="22" cy="13" r="4" />
            <circle cx="36" cy="31" r="4" />
          </svg>
          <div>
            <p className="wordmark">ExpoRide</p>
            <p className="brand-subtitle">Urban sensing × constrained routing</p>
          </div>
        </div>
        <div className="header-status" aria-label="Demonstration status">
          <span className="status-item">
            <span className="status-dot" aria-hidden="true" />
            Repository demo
          </span>
          <span className="status-item status-muted">Static artifact</span>
          <span className="synthetic-badge">{replay ? 'Modeled replay' : 'Synthetic data'}</span>
        </div>
      </div>
      <div className="disclaimer-strip" role="note" aria-label="Data disclaimer">
        <div className="disclaimer-inner">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 3 2.8 19h18.4L12 3Z" />
            <path d="M12 9v4.5M12 16.5v.2" />
          </svg>
          <p>{replay
            ? 'Archived air readings inform the model. Routes, payments and rider participation are simulated. No rider journeys or payments were observed.'
            : data.disclaimer}</p>
        </div>
      </div>
    </header>
  );
}
