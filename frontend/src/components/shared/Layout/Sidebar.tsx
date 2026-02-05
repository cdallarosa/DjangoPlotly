import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { usePlatformStore } from '@stores/platformStore';

export const Sidebar: React.FC = () => {
  const location = useLocation();
  const sidebarCollapsed = usePlatformStore(state => state.sidebarCollapsed);
  const toggleSidebar = usePlatformStore(state => state.toggleSidebar);

  const navigation = [
    { name: 'Dashboard', href: '/', icon: '🏠' },
    { name: 'SEC Analysis', href: '/analytical', icon: '📊' },
    { name: 'Plasma Stability', href: '/plasma-stability', icon: '🧪' },
    { name: 'DN Assignment', href: '/dn-assignment', icon: '📋' },
    { name: 'PD Samples', href: '/pd-samples', icon: '🔬' },
  ];

  return (
    <div className={`bg-gray-800 text-white transition-all duration-300 ${sidebarCollapsed ? 'w-16' : 'w-64'}`}>
      <div className="flex items-center justify-between p-4 border-b border-gray-700">
        {!sidebarCollapsed && (
          <h1 className="text-xl font-bold">Analytical Platform</h1>
        )}
        <button
          onClick={toggleSidebar}
          className="p-2 rounded hover:bg-gray-700 transition-colors"
        >
          {sidebarCollapsed ? '→' : '←'}
        </button>
      </div>

      <nav className="mt-4">
        {navigation.map((item) => {
          const isActive = location.pathname === item.href ||
                          (item.href !== '/' && location.pathname.startsWith(item.href));

          return (
            <Link
              key={item.name}
              to={item.href}
              className={`flex items-center px-4 py-3 transition-colors ${
                isActive
                  ? 'bg-primary-600 text-white'
                  : 'text-gray-300 hover:bg-gray-700 hover:text-white'
              }`}
              title={sidebarCollapsed ? item.name : undefined}
            >
              <span className="text-xl">{item.icon}</span>
              {!sidebarCollapsed && (
                <span className="ml-3">{item.name}</span>
              )}
            </Link>
          );
        })}
      </nav>
    </div>
  );
};
