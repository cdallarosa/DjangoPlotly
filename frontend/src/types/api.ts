/**
 * API request/response type definitions
 */

import type { EmpowerReport, Sample, TimeSeriesData, Peak, AnalysisResults, PlotSettings } from './models';

// Generic API response wrapper
export interface APIResponse<T> {
  success: boolean;
  data: T;
  error?: string;
  message?: string;
}

// Paginated response
export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

// SEC API Responses
export interface SECReportListResponse {
  reports: EmpowerReport[];
  total: number;
}

export interface SECReportDetailResponse {
  report: EmpowerReport;
  samples: Sample[];
}

export interface SECTimeSeriesResponse {
  timeSeries: Record<string, TimeSeriesData>;
  samples: Sample[];
  metadata: {
    reportId: number;
    channelCount: number;
    sampleCount: number;
  };
}

export interface SECPeakDataResponse {
  peaks: Record<string, Peak[]>;
  detectionMethod: string;
}

export interface SECAnalysisResponse {
  results: Record<string, AnalysisResults>;
}

// Request payloads
export interface CreateReportPayload {
  report_name: string;
  project_id: string;
  user_initials: string;
  sample_data: Array<{
    result_id: number;
    unified_key_metadata: string;
    unified_key_timeseries: string;
    sample_name: string;
    group: string;
    order: number;
  }>;
}

export interface UpdateReportPayload {
  report_name?: string;
  sample_data?: Array<{
    result_id: number;
    unified_key_metadata: string;
    unified_key_timeseries: string;
    sample_name: string;
    group: string;
    order: number;
  }>;
  plot_settings?: PlotSettings;
}

export interface IntegratePeaksPayload {
  unified_key_metadata: string;
  time_range: [number, number];
  integration_method: 'trapezoid' | 'simpson' | 'custom';
  baseline_method: 'linear' | 'polynomial' | 'none';
}

// Sample list filters
export interface SampleListFilters {
  prefix?: string;
  project_id?: string;
  date_from?: string;
  date_to?: string;
  system_name?: string;
  limit?: number;
  offset?: number;
}
