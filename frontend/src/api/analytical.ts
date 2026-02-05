/**
 * API client for Analytical (SEC) endpoints
 */

import { apiClient } from './client';
import type {
  SECReportListResponse,
  SECReportDetailResponse,
  SECTimeSeriesResponse,
  SECPeakDataResponse,
  CreateReportPayload,
  UpdateReportPayload,
  IntegratePeaksPayload,
  SampleListFilters,
} from '../types/api';
import type { EmpowerReport, Sample, PlotSettings } from '../types/models';

export const analyticalAPI = {
  /**
   * List all reports
   */
  listReports: async (): Promise<SECReportListResponse> => {
    const response = await apiClient.post('/analytical/sec/api/list-reports/');
    return response.data;
  },

  /**
   * Get report details by ID
   */
  getReport: async (reportId: number): Promise<SECReportDetailResponse> => {
    const response = await apiClient.get(`/analytical/sec/api/get-report/${reportId}/`);
    return response.data;
  },

  /**
   * Create new report
   */
  createReport: async (payload: CreateReportPayload): Promise<EmpowerReport> => {
    const response = await apiClient.post('/analytical/sec/api/create-report/', payload);
    return response.data;
  },

  /**
   * Update existing report
   */
  updateReport: async (reportId: number, payload: UpdateReportPayload): Promise<EmpowerReport> => {
    const response = await apiClient.post(`/analytical/sec/api/update-report/${reportId}/`, payload);
    return response.data;
  },

  /**
   * Get UV280 time series data
   */
  getTimeSeries: async (reportId: number): Promise<SECTimeSeriesResponse> => {
    const response = await apiClient.get(`/analytical/sec/api/reports/${reportId}/uv280/`);
    return response.data;
  },

  /**
   * Get UV260 time series data
   */
  getUV260Data: async (reportId: number): Promise<any> => {
    const response = await apiClient.get(`/analytical/sec/api/reports/${reportId}/uv260/`);
    return response.data;
  },

  /**
   * Get pressure data
   */
  getPressureData: async (reportId: number): Promise<any> => {
    const response = await apiClient.get(`/analytical/sec/api/reports/${reportId}/pressure/`);
    return response.data;
  },

  /**
   * Get peak detection data
   */
  getPeakData: async (reportId: number): Promise<SECPeakDataResponse> => {
    const response = await apiClient.get(`/analytical/sec/api/reports/${reportId}/peaks/`);
    return response.data;
  },

  /**
   * List available samples for selection
   */
  listSamples: async (filters?: SampleListFilters): Promise<{ samples: Sample[] }> => {
    const response = await apiClient.get('/analytical/sec/api/list-samples/', {
      params: filters,
    });
    return response.data;
  },

  /**
   * Save plot settings
   */
  saveSettings: async (reportId: number, settings: PlotSettings): Promise<void> => {
    await apiClient.post(`/analytical/sec/save-sample-settings/${reportId}/`, settings);
  },

  /**
   * Delete per-sample settings
   */
  deleteSettings: async (reportId: number, unifiedKey: string): Promise<void> => {
    await apiClient.delete(`/analytical/sec/delete-sample-settings/${reportId}/${unifiedKey}/`);
  },

  /**
   * Integrate peaks manually
   */
  integratePeaks: async (payload: IntegratePeaksPayload): Promise<any> => {
    const response = await apiClient.post('/analytical/sec/api/integrate-peaks/', payload);
    return response.data;
  },

  /**
   * Bulk integrate peaks
   */
  integratePeaksBulk: async (payloads: IntegratePeaksPayload[]): Promise<any> => {
    const response = await apiClient.post('/analytical/sec/api/integrate-peaks-bulk/', {
      integrations: payloads,
    });
    return response.data;
  },

  /**
   * Get manual peak results
   */
  getManualPeaks: async (unifiedKey: string): Promise<any> => {
    const response = await apiClient.get(`/analytical/sec/api/manual-peaks/${unifiedKey}/`);
    return response.data;
  },

  /**
   * Detect shoulders in chromatogram
   */
  detectShoulders: async (payload: { unified_key_metadata: string }): Promise<any> => {
    const response = await apiClient.post('/analytical/sec/api/detect-shoulders/', payload);
    return response.data;
  },

  /**
   * Get chromatogram preview for sample selection
   */
  getChromatograms: async (unifiedKeys: string[]): Promise<any> => {
    const response = await apiClient.post('/analytical/sec/api/get-chromatograms/', {
      unified_keys: unifiedKeys,
    });
    return response.data;
  },
};
