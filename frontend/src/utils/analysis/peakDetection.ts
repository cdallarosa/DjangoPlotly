/**
 * Peak detection and analysis utilities
 * Ported from analytical/utils/sec_plotting.py
 */

import type { Peak, AnalysisResults, PlotSettings } from '../../types/models';

/**
 * Identify the main peak from a list of peaks
 */
export function identifyMainPeak(
  peaks: Peak[],
  mode: 'height' | 'rt',
  targetRt?: number
): Peak | null {
  if (!peaks || peaks.length === 0) return null;

  if (mode === 'height') {
    // Find peak with maximum height
    return peaks.reduce((max, peak) =>
      peak.height > max.height ? peak : max
    );
  } else {
    // Find peak closest to target RT
    if (!targetRt) return null;

    return peaks.reduce((closest, peak) => {
      const currentDiff = Math.abs(peak.retention_time - targetRt);
      const closestDiff = Math.abs(closest.retention_time - targetRt);
      return currentDiff < closestDiff ? peak : closest;
    });
  }
}

/**
 * Calculate HMW, Main, and LMW percentages
 */
export function calculateRegionPercentages(
  peaks: Peak[],
  mainPeak: Peak,
  lowMwCutoff: number
): { hmw: number; main: number; lmw: number } {
  let hmwArea = 0;
  let mainArea = 0;
  let lmwArea = 0;

  peaks.forEach(peak => {
    if (peak.retention_time < mainPeak.retention_time) {
      // HMW region (elutes before main peak)
      hmwArea += peak.area;
    } else if (peak.retention_time > lowMwCutoff) {
      // LMW region (after cutoff)
      lmwArea += peak.area;
    } else {
      // Main peak region
      mainArea += peak.area;
    }
  });

  const totalArea = hmwArea + mainArea + lmwArea;

  if (totalArea === 0) {
    return { hmw: 0, main: 0, lmw: 0 };
  }

  return {
    hmw: (hmwArea / totalArea) * 100,
    main: (mainArea / totalArea) * 100,
    lmw: (lmwArea / totalArea) * 100,
  };
}

/**
 * Analyze all samples and calculate results
 */
export function analyzeAllSamples(
  peakData: Record<string, Peak[]>,
  settings: PlotSettings
): Record<string, AnalysisResults> {
  const results: Record<string, AnalysisResults> = {};

  Object.entries(peakData).forEach(([unifiedKey, peaks]) => {
    // Identify main peak
    const mainPeak = identifyMainPeak(peaks, settings.peakMode, settings.mainPeakRt);

    if (!mainPeak) {
      console.warn(`No main peak found for sample ${unifiedKey}`);
      return;
    }

    // Calculate region percentages
    const percentages = calculateRegionPercentages(peaks, mainPeak, settings.lowMwCutoff);

    // Calculate total area
    const totalArea = peaks.reduce((sum, peak) => sum + peak.area, 0);

    results[unifiedKey] = {
      unified_key_metadata: unifiedKey,
      sample_name: '', // Will be filled from sample data
      hmw_percent: percentages.hmw,
      main_percent: percentages.main,
      lmw_percent: percentages.lmw,
      main_peak_rt: mainPeak.retention_time,
      total_area: totalArea,
      detected_peaks: peaks,
    };
  });

  return results;
}

/**
 * Format results for table display
 */
export function formatResultsForTable(
  results: Record<string, AnalysisResults>,
  samples: Array<{ unified_key_metadata: string; sample_name: string }>
): any[] {
  return Object.values(results).map(result => {
    const sample = samples.find(s => s.unified_key_metadata === result.unified_key_metadata);

    return {
      sample_name: sample?.sample_name || 'Unknown',
      hmw_percent: result.hmw_percent.toFixed(2),
      main_percent: result.main_percent.toFixed(2),
      lmw_percent: result.lmw_percent.toFixed(2),
      main_peak_rt: result.main_peak_rt.toFixed(2),
      total_area: result.total_area.toFixed(0),
      peak_count: result.detected_peaks.length,
    };
  });
}
