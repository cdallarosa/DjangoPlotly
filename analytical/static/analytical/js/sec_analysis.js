/**
 * SEC Client-Side Analysis Module
 *
 * This module contains all analysis logic that runs in the browser.
 * Ported from Python (analytical/utils/sec_plotting.py) to JavaScript.
 *
 * Key Functions:
 * - identifyMainPeak(): Find the main peak using height or RT mode
 * - calculateRegionPercentages(): Calculate HMW%, Main%, LMW%
 * - analyzeAllSamples(): Run analysis on all samples with given settings
 * - formatResultsForTable(): Format analysis results for Tabulator table
 */


/**
 * Identify the main peak from detected peaks
 *
 * @param {Array} peaks - Array of peak objects with fields:
 *                        {peak_retention_time, peak_start_time, peak_end_time, area, height, percent_area}
 * @param {string} mode - 'height' or 'rt'
 * @param {number} targetRt - Target retention time for RT mode (default: 10.5)
 * @returns {Object|null} - Main peak object or null if no peaks
 */
function identifyMainPeak(peaks, mode = 'rt', targetRt = 10.5, sampleName = null) {
    const logPrefix = sampleName ? `[${sampleName}]` : '';

    if (!peaks || peaks.length === 0) {
        console.log(`        🔍 ${logPrefix} No peaks found`);
        return null;
    }

    console.log(`        🔍 ${logPrefix} identify_main_peak: mode=${mode}, ${peaks.length} peaks available`);

    if (mode === 'height') {
        // Find peak with maximum height
        const mainPeak = peaks.reduce((maxPeak, currentPeak) => {
            return currentPeak.height > maxPeak.height ? currentPeak : maxPeak;
        });
        console.log(`        ✅ ${logPrefix} Main peak selected by HEIGHT: RT=${mainPeak.peak_retention_time.toFixed(2)}min, height=${mainPeak.height.toFixed(1)}`);
        return mainPeak;
    } else {
        // Find peak closest to target RT
        const mainPeak = peaks.reduce((closestPeak, currentPeak) => {
            const currentDiff = Math.abs(currentPeak.peak_retention_time - targetRt);
            const closestDiff = Math.abs(closestPeak.peak_retention_time - targetRt);
            return currentDiff < closestDiff ? currentPeak : closestPeak;
        });
        const rtDiff = Math.abs(mainPeak.peak_retention_time - targetRt);
        console.log(`        ✅ ${logPrefix} Main peak selected by RT: RT=${mainPeak.peak_retention_time.toFixed(2)}min (target=${targetRt}min, diff=${rtDiff.toFixed(2)}min), height=${mainPeak.height.toFixed(1)}`);
        return mainPeak;
    }
}


/**
 * Calculate HMW, Main Peak, and LMW percentages
 *
 * @param {Array} peaks - Array of all detected peaks
 * @param {Object} mainPeak - The identified main peak object
 * @param {number} lowMwCutoff - Low MW cutoff retention time (minutes) - peaks after this RT are ignored (default: 12)
 * @returns {Object} - {hmw_percent, main_percent, lmw_percent, main_peak_rt, main_peak_start, main_peak_end}
 */
function calculateRegionPercentages(peaks, mainPeak, lowMwCutoff = 12, sampleName = null) {
    const logPrefix = sampleName ? `[${sampleName}]` : '';

    // Default return value if no valid data
    const emptyResult = {
        hmw_percent: 0.0,
        main_percent: 0.0,
        lmw_percent: 0.0,
        main_peak_rt: null,
        main_peak_start: null,
        main_peak_end: null
    };

    if (!peaks || peaks.length === 0 || !mainPeak) {
        console.log(`        ⚠️  ${logPrefix} No peaks or main peak - returning zeros`);
        return emptyResult;
    }

    // Filter out peaks after low MW cutoff (ignore peaks with RT > lowMwCutoff)
    const peaksBeforeCutoff = peaks.length;
    const filteredPeaks = peaks.filter(peak => peak.peak_retention_time <= lowMwCutoff);
    const peaksAfterCutoff = filteredPeaks.length;
    const peaksFilteredOut = peaksBeforeCutoff - peaksAfterCutoff;

    if (peaksFilteredOut > 0) {
        console.log(`        🔍 ${logPrefix} Filtered out ${peaksFilteredOut} peaks with RT > ${lowMwCutoff}min (kept ${peaksAfterCutoff} peaks)`);
    }

    if (filteredPeaks.length === 0) {
        console.log(`        ⚠️  ${logPrefix} All peaks filtered out - returning zeros`);
        return {
            ...emptyResult,
            main_peak_rt: mainPeak.peak_retention_time
        };
    }

    const mainStart = mainPeak.peak_start_time;
    const mainEnd = mainPeak.peak_end_time;

    // Calculate total area from filtered peaks only
    const totalArea = filteredPeaks.reduce((sum, peak) => sum + peak.area, 0);

    if (totalArea === 0) {
        console.log(`        ⚠️  ${logPrefix} Total area is zero - returning zeros`);
        return {
            ...emptyResult,
            main_peak_rt: mainPeak.peak_retention_time,
            main_peak_start: mainStart,
            main_peak_end: mainEnd
        };
    }

    // HMW: peaks with retention time BEFORE main peak (excluding main peak itself)
    const mainPeakRt = mainPeak.peak_retention_time;
    const hmwPeaks = filteredPeaks.filter(peak =>
        peak.peak_retention_time < mainPeakRt && peak !== mainPeak
    );
    const hmwArea = hmwPeaks.reduce((sum, peak) => sum + peak.area, 0);
    const hmwCount = hmwPeaks.length;

    // Main peak area
    const mainArea = mainPeak.area;

    // LMW: peaks with retention time AFTER main peak (excluding main peak itself)
    const lmwPeaks = filteredPeaks.filter(peak =>
        peak.peak_retention_time > mainPeakRt && peak !== mainPeak
    );
    const lmwArea = lmwPeaks.reduce((sum, peak) => sum + peak.area, 0);
    const lmwCount = lmwPeaks.length;

    // Calculate percentages
    const hmwPercent = parseFloat(((hmwArea / totalArea) * 100).toFixed(2));
    const mainPercent = parseFloat(((mainArea / totalArea) * 100).toFixed(2));
    const lmwPercent = parseFloat(((lmwArea / totalArea) * 100).toFixed(2));

    // Detailed logging
    console.log(`        📊 ${logPrefix} Region breakdown:`);
    console.log(`           HMW: ${hmwPercent.toFixed(2)}% (${hmwCount} peaks before main peak)`);
    console.log(`           Main: ${mainPercent.toFixed(2)}% (RT=${mainPeak.peak_retention_time.toFixed(2)}min, ${mainStart.toFixed(2)}-${mainEnd.toFixed(2)}min)`);
    console.log(`           LMW: ${lmwPercent.toFixed(2)}% (${lmwCount} peaks after main peak)`);
    console.log(`           Total: ${(hmwPercent + mainPercent + lmwPercent).toFixed(2)}% (should be ~100%)`);

    return {
        hmw_percent: hmwPercent,
        main_percent: mainPercent,
        lmw_percent: lmwPercent,
        main_peak_rt: mainPeak.peak_retention_time,
        main_peak_start: mainStart,
        main_peak_end: mainEnd
    };
}


/**
 * Analyze all samples with given settings
 *
 * @param {Object} peakData - Object mapping unified_key_metadata to array of peaks: {unified_key_metadata: [peaks...]}
 * @param {Object} settings - Analysis settings: {peakMode, mainPeakRt, lowMwCutoff, useStdCurve}
 * @param {Object} metadata - Optional metadata object mapping unified_key_metadata to {sample_name, ...}
 * @returns {Object} - Object mapping unified_key_metadata to analysis results: {unified_key_metadata: {hmw_percent, main_percent, ...}}
 */
function analyzeAllSamples(peakData, settings, metadata = {}) {
    const startTime = performance.now();
    const results = {};

    // Extract settings with defaults
    const peakMode = settings.peakMode || 'height';
    const mainPeakRt = parseFloat(settings.mainPeakRt || 10.5);
    const lowMwCutoff = parseFloat(settings.lowMwCutoff || 12);

    const sampleCount = Object.keys(peakData).length;
    console.log(`    🔬 Analyzing ${sampleCount} samples (mode=${peakMode}, mainPeakRt=${mainPeakRt}, lowMwCutoff=${lowMwCutoff})...`);

    // Analyze each sample
    let idx = 0;
    for (const [unifiedKey, peaks] of Object.entries(peakData)) {
        idx++;
        const sampleName = metadata[unifiedKey]?.sample_name || `Sample ${unifiedKey}`;

        console.log(`    🔬 [${idx}/${sampleCount}] Analyzing ${sampleName} (unified_key_metadata=${unifiedKey})`);

        if (!peaks || peaks.length === 0) {
            console.log(`        ⚠️  [${sampleName}] No peaks found`);
            // No peaks found for this sample
            results[unifiedKey] = {
                hmw_percent: 0.0,
                main_percent: 0.0,
                lmw_percent: 0.0,
                main_peak_rt: null,
                main_peak_start: null,
                main_peak_end: null
            };
            continue;
        }

        // Identify main peak
        const mainPeak = identifyMainPeak(peaks, peakMode, mainPeakRt, sampleName);

        // Calculate region percentages
        results[unifiedKey] = calculateRegionPercentages(peaks, mainPeak, lowMwCutoff, sampleName);
    }

    const endTime = performance.now();
    console.log(`    ✅ analyze_samples() completed in ${(endTime - startTime).toFixed(0)}ms`);

    return results;
}


/**
 * Format analysis results for Tabulator results table
 *
 * @param {Object} analysisResults - Analysis results from analyzeAllSamples()
 * @param {Array} samples - Sample metadata array
 * @param {Object} peakData - Optional peak data mapping unified_key_metadata to peaks array
 * @returns {Object} - Formatted data for Tabulator: {results: [{sample_name, hmw_percent, ...}]}
 */
function formatResultsForTable(analysisResults, samples, peakData = {}) {
    const results = [];

    // Helper function for natural sorting (matches Python implementation)
    function naturalSortKey(sampleName) {
        const match = sampleName.match(/([A-Za-z]+)(\d+)/);
        if (match) {
            return {
                prefix: match[1],
                number: parseInt(match[2], 10)
            };
        }
        return {
            prefix: sampleName,
            number: 0
        };
    }

    // Build results array
    for (const sample of samples) {
        const unifiedKey = sample.unified_key_metadata;
        const analysis = analysisResults[unifiedKey];

        if (analysis) {
            results.push({
                unified_key_metadata: unifiedKey,
                sample_name: sample.sample_name || `Sample ${unifiedKey}`,
                sample_set_name: sample.sample_set_name || '',
                hmw_percent: analysis.hmw_percent,
                main_percent: analysis.main_percent,
                lmw_percent: analysis.lmw_percent,
                main_peak_rt: analysis.main_peak_rt,
                main_peak_start: analysis.main_peak_start,
                main_peak_end: analysis.main_peak_end,
                date_acquired: sample.date_acquired || '',
                column_name: sample.column_name || '',
                peaks: peakData[unifiedKey] || []  // Include peak data
            });
        }
    }

    // Sort results by sample name (natural sort: prefix then number)
    results.sort((a, b) => {
        const aKey = naturalSortKey(a.sample_name);
        const bKey = naturalSortKey(b.sample_name);

        // Compare prefix first
        if (aKey.prefix !== bKey.prefix) {
            return aKey.prefix.localeCompare(bKey.prefix);
        }

        // Then compare number
        return aKey.number - bKey.number;
    });

    return {
        results: results,
        count: results.length
    };
}


/**
 * Create color palette for samples/groups
 * Matches Python implementation in sec_plotting.py
 */
function getColorPalette() {
    return [
        '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
        '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf'
    ];
}


/**
 * Get color for a sample index
 *
 * @param {number} index - Sample index
 * @returns {string} - Hex color code
 */
function getSampleColor(index) {
    const palette = getColorPalette();
    return palette[index % palette.length];
}


// Export functions to global scope (for use in other scripts)
window.SECAnalysis = {
    identifyMainPeak,
    calculateRegionPercentages,
    analyzeAllSamples,
    formatResultsForTable,
    getColorPalette,
    getSampleColor
};


console.log('[SEC Analysis] ✅ Client-side analysis module loaded');
