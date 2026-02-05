import React from 'react';
import { Link } from 'react-router-dom';
import { usePlatformStore } from '@stores/platformStore';

export const Dashboard: React.FC = () => {
  const recentReports = usePlatformStore(state => state.recentReports);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Analytical Platform Dashboard</h1>
        <p className="mt-2 text-gray-600">Welcome to the integrated analytical tools platform</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Link
          to="/analytical"
          className="block p-6 bg-white rounded-lg shadow hover:shadow-lg transition-shadow border-l-4 border-blue-500"
        >
          <div className="text-4xl mb-2">📊</div>
          <h3 className="text-lg font-semibold text-gray-900">SEC Analysis</h3>
          <p className="mt-1 text-sm text-gray-600">
            Size exclusion chromatography visualization and analysis
          </p>
        </Link>

        <Link
          to="/plasma-stability"
          className="block p-6 bg-white rounded-lg shadow hover:shadow-lg transition-shadow border-l-4 border-green-500"
        >
          <div className="text-4xl mb-2">🧪</div>
          <h3 className="text-lg font-semibold text-gray-900">Plasma Stability</h3>
          <p className="mt-1 text-sm text-gray-600">
            Plasma stability analysis and reporting
          </p>
        </Link>

        <Link
          to="/dn-assignment"
          className="block p-6 bg-white rounded-lg shadow hover:shadow-lg transition-shadow border-l-4 border-purple-500"
        >
          <div className="text-4xl mb-2">📋</div>
          <h3 className="text-lg font-semibold text-gray-900">DN Assignment</h3>
          <p className="mt-1 text-sm text-gray-600">
            Development number assignment and tracking
          </p>
        </Link>

        <Link
          to="/pd-samples"
          className="block p-6 bg-white rounded-lg shadow hover:shadow-lg transition-shadow border-l-4 border-orange-500"
        >
          <div className="text-4xl mb-2">🔬</div>
          <h3 className="text-lg font-semibold text-gray-900">PD Samples</h3>
          <p className="mt-1 text-sm text-gray-600">
            Process development sample management
          </p>
        </Link>
      </div>

      {recentReports.length > 0 && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Recent Activity</h2>
          <div className="space-y-2">
            {recentReports.map(report => (
              <div
                key={`${report.tool}-${report.id}`}
                className="flex items-center justify-between p-3 rounded hover:bg-gray-50"
              >
                <div>
                  <p className="font-medium text-gray-900">{report.name}</p>
                  <p className="text-sm text-gray-600">{report.tool}</p>
                </div>
                <p className="text-sm text-gray-500">
                  {new Date(report.timestamp).toLocaleDateString()}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default Dashboard;
