import { useState } from 'react';
import { Header } from './components/Header';
import { TabNavigation, type TabId } from './components/TabNavigation';
import { dashboardData } from './lib/data';
import { DataContract } from './views/DataContract';
import { Integrity } from './views/Integrity';
import { Overview } from './views/Overview';
import { RouteLab } from './views/RouteLab';
import { HongKongReplay } from './views/HongKongReplay';

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>('overview');
  const [selectedRouteId, setSelectedRouteId] = useState(dashboardData.kpis.recommended_route);

  return (
    <>
      <a className="skip-link" href="#main-content">
        Skip to dashboard content
      </a>
      <Header data={dashboardData} replay={activeTab === 'replay'} />
      <TabNavigation activeTab={activeTab} onChange={setActiveTab} />
      <main id="main-content" className="dashboard-main" tabIndex={-1}>
        <div id="panel-overview" role="tabpanel" aria-labelledby="tab-overview" hidden={activeTab !== 'overview'}>
          <Overview data={dashboardData} />
        </div>
        <div id="panel-route-lab" role="tabpanel" aria-labelledby="tab-route-lab" hidden={activeTab !== 'route-lab'}>
          <RouteLab
            data={dashboardData}
            selectedRouteId={selectedRouteId}
            onSelectRoute={setSelectedRouteId}
          />
        </div>
        <div id="panel-replay" role="tabpanel" aria-labelledby="tab-replay" hidden={activeTab !== 'replay'}>
          <HongKongReplay />
        </div>
        <div id="panel-integrity" role="tabpanel" aria-labelledby="tab-integrity" hidden={activeTab !== 'integrity'}>
          <Integrity data={dashboardData} />
        </div>
        <div id="panel-data-contract" role="tabpanel" aria-labelledby="tab-data-contract" hidden={activeTab !== 'data-contract'}>
          <DataContract data={dashboardData} />
        </div>
      </main>
      <footer className="site-footer">
        <div>
          <strong>ExpoRide</strong>
          <span>Privacy-preserving routing prototype · {activeTab === 'replay' ? 'Modeled replay' : 'Synthetic demonstration'}</span>
        </div>
        <span>{activeTab === 'replay' ? 'Hong Kong supplement' : 'Schema ' + dashboardData.schema_version} · Static frontend</span>
      </footer>
    </>
  );
}
