import React from 'react';
import { Routes, Route } from 'react-router-dom';

// Placeholder components - we'll build these next
const SECAnalysis: React.FC = () => (
  <div className="space-y-6">
    <div>
      <h1 className="text-3xl font-bold text-gray-900">SEC Analysis</h1>
      <p className="mt-2 text-gray-600">Size Exclusion Chromatography Analysis Tool</p>
    </div>

    <div className="bg-white rounded-lg shadow p-6">
      <p className="text-gray-700">
        SEC Analysis tool is being built. This will include:
      </p>
      <ul className="mt-4 space-y-2 list-disc list-inside text-gray-600">
        <li>Interactive Plotly plots (overlay, subplots, individual)</li>
        <li>Multi-channel display (UV280, UV260, Pressure)</li>
        <li>Peak detection and integration</li>
        <li>HMW/Main/LMW percentage calculations</li>
        <li>Results table with export capabilities</li>
        <li>Per-sample settings management</li>
        <li>Report creation and management</li>
      </ul>
    </div>
  </div>
);

const CreateReport: React.FC = () => (
  <div>
    <h1 className="text-3xl font-bold text-gray-900">Create SEC Report</h1>
    <p className="mt-2 text-gray-600">Select samples and create a new report</p>
  </div>
);

export const AnalyticalPage: React.FC = () => {
  return (
    <Routes>
      <Route index element={<SECAnalysis />} />
      <Route path="create-report" element={<CreateReport />} />
    </Routes>
  );
};

export default AnalyticalPage;
