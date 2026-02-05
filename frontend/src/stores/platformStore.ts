/**
 * Platform-wide state store
 * Manages global state shared across all analytical tools
 */

import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';
import type { ToastMessage } from '../types/common';

interface PlatformStore {
  // User state
  user: {
    initials: string | null;
    name: string | null;
  };

  // Current context
  currentProject: string | null;
  currentTool: string | null;

  // UI state
  sidebarCollapsed: boolean;
  theme: 'light' | 'dark';

  // Toast notifications
  toasts: ToastMessage[];

  // Recent activity
  recentReports: Array<{
    id: number;
    name: string;
    tool: string;
    timestamp: string;
  }>;

  // Actions
  setUser: (initials: string, name: string) => void;
  setCurrentProject: (project: string | null) => void;
  setCurrentTool: (tool: string | null) => void;
  toggleSidebar: () => void;
  setSidebarCollapsed: (collapsed: boolean) => void;
  setTheme: (theme: 'light' | 'dark') => void;
  addToast: (toast: Omit<ToastMessage, 'id'>) => void;
  removeToast: (id: string) => void;
  addRecentReport: (report: { id: number; name: string; tool: string }) => void;
}

export const usePlatformStore = create<PlatformStore>()(
  devtools(
    persist(
      (set, get) => ({
        // Initial state
        user: {
          initials: null,
          name: null,
        },
        currentProject: null,
        currentTool: null,
        sidebarCollapsed: false,
        theme: 'light',
        toasts: [],
        recentReports: [],

        // Actions
        setUser: (initials, name) => {
          set({ user: { initials, name } });
        },

        setCurrentProject: (project) => {
          set({ currentProject: project });
        },

        setCurrentTool: (tool) => {
          set({ currentTool: tool });
        },

        toggleSidebar: () => {
          set({ sidebarCollapsed: !get().sidebarCollapsed });
        },

        setSidebarCollapsed: (collapsed) => {
          set({ sidebarCollapsed: collapsed });
        },

        setTheme: (theme) => {
          set({ theme });
          document.documentElement.classList.toggle('dark', theme === 'dark');
        },

        addToast: (toast) => {
          const id = `toast-${Date.now()}-${Math.random()}`;
          const newToast: ToastMessage = {
            ...toast,
            id,
            duration: toast.duration ?? 5000,
          };

          set({ toasts: [...get().toasts, newToast] });

          // Auto-remove after duration
          if (newToast.duration && newToast.duration > 0) {
            setTimeout(() => {
              get().removeToast(id);
            }, newToast.duration);
          }
        },

        removeToast: (id) => {
          set({ toasts: get().toasts.filter(t => t.id !== id) });
        },

        addRecentReport: (report) => {
          const recent = get().recentReports;
          const newRecent = [
            { ...report, timestamp: new Date().toISOString() },
            ...recent.filter(r => r.id !== report.id),
          ].slice(0, 10); // Keep only 10 most recent

          set({ recentReports: newRecent });
        },
      }),
      {
        name: 'platform-storage',
        partialize: (state) => ({
          user: state.user,
          currentProject: state.currentProject,
          sidebarCollapsed: state.sidebarCollapsed,
          theme: state.theme,
          recentReports: state.recentReports,
        }),
      }
    )
  )
);
