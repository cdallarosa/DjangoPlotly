/**
 * Analytical (SEC) tool state store
 * Manages state for the SEC chromatography analysis tool
 */

import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';
import type {
  EmpowerReport,
  Sample,
  TimeSeriesData,
  Peak,
  PlotSettings,
  AnalysisResults,
} from '../types/models';
import type { PlotType, IntegrationMode, LoadingStates } from '../types/common';
import { analyticalAPI } from '../api/analytical';

interface AnalyticalStore {
  // Data
  reportId: number | null;
  report: EmpowerReport | null;
  samples: Sample[];
  timeSeries: Record<string, TimeSeriesData>;
  peakData: Record<string, Peak[]>;
  analysisResults: Record<string, AnalysisResults>;

  // UI State
  currentPlotType: PlotType;
  currentSampleIndex: number;
  currentChannel: 'uv280' | 'uv260' | 'pressure';
  integrationMode: IntegrationMode;
  loadingStates: LoadingStates;

  // Settings
  settings: PlotSettings;
  perSampleSettings: Record<string, Partial<PlotSettings>>;

  // Groups
  groups: Record<string, string[]>; // { groupName: [unified_key_metadata...] }
  groupColors: Record<string, string>;

  // Actions - Data Loading
  loadReport: (reportId: number) => Promise<void>;
  loadTimeSeries: (reportId: number) => Promise<void>;
  loadPeakData: (reportId: number) => Promise<void>;
  clearReport: () => void;

  // Actions - Settings
  updateSettings: (settings: Partial<PlotSettings>) => void;
  updatePerSampleSettings: (unifiedKey: string, settings: Partial<PlotSettings>) => void;
  saveSettings: () => Promise<void>;

  // Actions - UI
  setPlotType: (type: PlotType) => void;
  setChannel: (channel: 'uv280' | 'uv260' | 'pressure') => void;
  setIntegrationMode: (mode: IntegrationMode) => void;
  setSampleIndex: (index: number) => void;

  // Actions - Analysis
  reanalyze: () => void;
  integratePeaks: (unifiedKey: string, timeRange: [number, number]) => Promise<void>;
}

const defaultSettings: PlotSettings = {
  peakMode: 'height',
  mainPeakRt: 10.5,
  lowMwCutoff: 12,
  useStdCurve: false,
  showShading: true,
  lineWidth: 1.5,
  subplotColor: '#000000',
};

export const useAnalyticalStore = create<AnalyticalStore>()(
  devtools(
    persist(
      (set, get) => ({
        // Initial state
        reportId: null,
        report: null,
        samples: [],
        timeSeries: {},
        peakData: {},
        analysisResults: {},

        currentPlotType: 'subplots',
        currentSampleIndex: 0,
        currentChannel: 'uv280',
        integrationMode: 'automatic',
        loadingStates: {
          uv280: false,
          uv260: false,
          pressure: false,
          peaks: false,
        },

        settings: defaultSettings,
        perSampleSettings: {},

        groups: {},
        groupColors: {},

        // Data Loading Actions
        loadReport: async (reportId) => {
          try {
            set({ reportId });

            // Load report details
            const reportData = await analyticalAPI.getReport(reportId);
            set({ report: reportData.report, samples: reportData.samples });

            // Parse groups from sample_data
            const groups: Record<string, string[]> = {};
            const groupColors: Record<string, string> = {};
            const colorPalette = [
              '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
              '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf'
            ];

            reportData.report.sample_data.forEach((sample) => {
              const groupName = sample.group || 'Default';
              if (!groups[groupName]) {
                groups[groupName] = [];
                const colorIndex = Object.keys(groups).length - 1;
                groupColors[groupName] = colorPalette[colorIndex % colorPalette.length];
              }
              groups[groupName].push(sample.unified_key_metadata);
            });

            set({ groups, groupColors });

            // Load time series data
            await get().loadTimeSeries(reportId);

            // Load peak data in background
            get().loadPeakData(reportId);

          } catch (error) {
            console.error('Error loading report:', error);
            throw error;
          }
        },

        loadTimeSeries: async (reportId) => {
          set({ loadingStates: { ...get().loadingStates, uv280: true } });

          try {
            const data = await analyticalAPI.getTimeSeries(reportId);
            set({
              timeSeries: data.timeSeries,
              loadingStates: { ...get().loadingStates, uv280: false },
            });

            // Trigger analysis
            get().reanalyze();
          } catch (error) {
            set({ loadingStates: { ...get().loadingStates, uv280: false } });
            throw error;
          }
        },

        loadPeakData: async (reportId) => {
          set({ loadingStates: { ...get().loadingStates, peaks: true } });

          try {
            const data = await analyticalAPI.getPeakData(reportId);
            set({
              peakData: data.peaks,
              loadingStates: { ...get().loadingStates, peaks: false },
            });

            // Re-trigger analysis with peak data
            get().reanalyze();
          } catch (error) {
            set({ loadingStates: { ...get().loadingStates, peaks: false } });
            console.error('Error loading peak data:', error);
          }
        },

        clearReport: () => {
          set({
            reportId: null,
            report: null,
            samples: [],
            timeSeries: {},
            peakData: {},
            analysisResults: {},
            groups: {},
            groupColors: {},
          });
        },

        // Settings Actions
        updateSettings: (newSettings) => {
          set({ settings: { ...get().settings, ...newSettings } });
          get().reanalyze();
        },

        updatePerSampleSettings: (unifiedKey, settings) => {
          set({
            perSampleSettings: {
              ...get().perSampleSettings,
              [unifiedKey]: {
                ...get().perSampleSettings[unifiedKey],
                ...settings,
              },
            },
          });
          get().reanalyze();
        },

        saveSettings: async () => {
          const { reportId, settings } = get();
          if (!reportId) return;

          try {
            await analyticalAPI.saveSettings(reportId, settings);
          } catch (error) {
            console.error('Error saving settings:', error);
            throw error;
          }
        },

        // UI Actions
        setPlotType: (type) => {
          set({ currentPlotType: type });
        },

        setChannel: (channel) => {
          set({ currentChannel: channel });
        },

        setIntegrationMode: (mode) => {
          set({ integrationMode: mode });
        },

        setSampleIndex: (index) => {
          set({ currentSampleIndex: index });
        },

        // Analysis Actions
        reanalyze: () => {
          // Client-side analysis logic will go here
          // For now, just a placeholder
          console.log('Re-analyzing with current settings:', get().settings);
        },

        integratePeaks: async (unifiedKey, timeRange) => {
          const { reportId } = get();
          if (!reportId) return;

          try {
            await analyticalAPI.integratePeaks({
              unified_key_metadata: unifiedKey,
              time_range: timeRange,
              integration_method: 'trapezoid',
              baseline_method: 'linear',
            });

            // Reload peak data
            await get().loadPeakData(reportId);
          } catch (error) {
            console.error('Error integrating peaks:', error);
            throw error;
          }
        },
      }),
      {
        name: 'analytical-storage',
        partialize: (state) => ({
          settings: state.settings,
          currentPlotType: state.currentPlotType,
          currentChannel: state.currentChannel,
        }),
      }
    )
  )
);
