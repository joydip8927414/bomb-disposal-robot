import React, { useState } from 'react';
import { RobotProvider, useRobot } from './context/RobotContext';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';
import SettingsModal from './components/SettingsModal';
import EmergencyStopModal from './components/EmergencyStopModal';

import DashboardPage from './pages/DashboardPage';
import CameraPage from './pages/CameraPage';
import SimulationPage from './pages/SimulationPage';
import AnalyticsPage from './pages/AnalyticsPage';
import LogsPage from './pages/LogsPage';
import SettingsPage from './pages/SettingsPage';

const AppContent = () => {
  const { activeTab } = useRobot();
  const [settingsOpen, setSettingsOpen] = useState(false);

  const renderActivePage = () => {
    switch (activeTab) {
      case 'dashboard':
        return <DashboardPage />;
      case 'camera':
        return <CameraPage />;
      case 'simulation':
        return <SimulationPage />;
      case 'analytics':
        return <AnalyticsPage />;
      case 'logs':
        return <LogsPage />;
      case 'settings':
        return <SettingsPage />;
      default:
        return <DashboardPage />;
    }
  };

  return (
    <div className="flex flex-col min-h-screen bg-[var(--bg-primary)] text-[var(--text-primary)]">
      <Navbar onOpenSettings={() => setSettingsOpen(true)} />

      <div className="flex flex-1 overflow-hidden">
        <Sidebar />

        <main className="flex-1 overflow-y-auto p-4 md:p-6">
          <div className="max-w-7xl mx-auto">
            {renderActivePage()}
          </div>
        </main>
      </div>

      <SettingsModal isOpen={settingsOpen} onClose={() => setSettingsOpen(false)} />
      <EmergencyStopModal />
    </div>
  );
};

const App = () => {
  return (
    <RobotProvider>
      <AppContent />
    </RobotProvider>
  );
};

export default App;
