/**
 * Common shared types used across the application
 */

export type PlotType = 'overlay' | 'subplots' | 'individual';

export type IntegrationMode = 'automatic' | 'manual';

export type Channel = 'uv280' | 'uv260' | 'pressure';

export interface LoadingStates {
  uv280: boolean;
  uv260: boolean;
  pressure: boolean;
  peaks: boolean;
}

export interface ToastMessage {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  title: string;
  message: string;
  duration?: number;
}

export interface GroupConfig {
  groupName: string;
  color: string;
  samples: string[];  // Array of unified_key_metadata
}

export interface ExportOptions {
  format: 'excel' | 'ppt' | 'png';
  includeSettings?: boolean;
  includeResults?: boolean;
}

// Utility types
export type RequiredNotNull<T> = {
  [P in keyof T]: NonNullable<T[P]>;
};

export type PartialBy<T, K extends keyof T> = Omit<T, K> & Partial<Pick<T, K>>;
