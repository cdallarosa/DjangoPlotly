/**
 * TypeScript type definitions for Django models
 * These types mirror the backend Django models in analytical/models.py
 */

export interface Sample {
  unified_key_metadata: string;  // BigInt as string for JSON compatibility
  unified_key_timeseries: string;
  result_id: number;
  sample_name: string;
  system_name: string;
  date_acquired: string;  // ISO date string
  sample_set_name: string;
  vial_number?: number;
  injection_volume?: number;
  dilution_factor?: number;
  project_id?: string;
  processing_method?: string;
}

export interface EmpowerReport {
  report_id: number;
  report_name: string;
  project_id: string;
  user_initials: string;
  sample_data: SampleData[];
  plot_settings: PlotSettings;
  created_at: string;
  updated_at: string;
}

export interface SampleData {
  result_id: number;
  unified_key_metadata: string;
  unified_key_timeseries: string;
  sample_name: string;
  group: string;
  order: number;
}

export interface PlotSettings {
  peakMode: 'height' | 'rt';
  mainPeakRt: number;
  lowMwCutoff: number;
  useStdCurve: boolean;
  showShading: boolean;
  lineWidth: number;
  subplotColor: string;
  // Per-sample overrides
  perSampleOverrides?: Record<string, Partial<PlotSettings>>;
}

export interface TimeSeriesData {
  time: number[];
  uv280: number[];
  uv260?: number[];
  pressure?: number[];
}

export interface Peak {
  retention_time: number;
  peak_start: number;
  peak_end: number;
  area: number;
  height: number;
  percent_area: number;
  peak_number?: number;
  baseline_start?: number;
  baseline_end?: number;
}

export interface AnalysisResults {
  unified_key_metadata: string;
  sample_name: string;
  hmw_percent: number;
  main_percent: number;
  lmw_percent: number;
  main_peak_rt: number;
  total_area: number;
  detected_peaks: Peak[];
}

export interface ManualPeakResults {
  unified_key_metadata: string;
  integration_method: 'trapezoid' | 'simpson' | 'custom';
  baseline_method: 'linear' | 'polynomial' | 'none';
  peaks: Peak[];
  quality_score?: number;
}
