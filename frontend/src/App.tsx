import React from 'react';
import { Routes, Route } from 'react-router-dom';
import { AppLayout } from '@components/shared/Layout/AppLayout';
import Dashboard from './pages/Dashboard';
import AnalyticalPage from './pages/AnalyticalPage';
import NotFound from './pages/NotFound';

function App() {
  return (
    <AppLayout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/analytical/*" element={<AnalyticalPage />} />
        <Route path="/plasma-stability" element={<PlaceholderPage name="Plasma Stability" />} />
        <Route path="/dn-assignment" element={<PlaceholderPage name="DN Assignment" />} />
        <Route path="/pd-samples" element={<PlaceholderPage name="PD Samples" />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </AppLayout>
  );
}

// Placeholder component for tools not yet built
const PlaceholderPage: React.FC<{ name: string }> = ({ name }) => (
  <div className="space-y-6">
    <div>
      <h1 className="text-3xl font-bold text-gray-900">{name}</h1>
      <p className="mt-2 text-gray-600">This tool will be implemented next</p>
    </div>
    <div className="bg-white rounded-lg shadow p-6">
      <p className="text-gray-700">
        The {name} tool is coming soon. The analytical platform is being built incrementally,
        starting with the SEC Analysis tool.
      </p>
    </div>
  </div>
);

export default App;
