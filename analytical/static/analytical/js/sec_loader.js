/**
 * SEC Tiered Data Loader
 * Handles progressive data loading: UV280 first, then background fetch of other channels
 */

// Global data cache
window.secData = {
    reportId: null,
    metadata: {},
    uv280Traces: [],
    uv260Traces: [],
    pressureTraces: [],
    resultsTable: null,
    stdAnalysis: null,
    layout: {},
    loadingStates: {
        uv280: false,
        uv260: false,
        pressure: false,
        results: false,
        std: false
    },
    currentSettings: {
        peakMode: 'height',  // Changed default from 'rt' to 'height'
        mainPeakRt: 10.5,
        lowMwCutoff: 12,
        useStdCurve: false,
        showShading: true,
        lineWidth: 1.5,
        subplotColor: '#000000'
    },
    // UI state
    currentPlotType: 'subplots', // 'overlay', 'subplots', or 'individual'
    currentIntegrationMode: 'automatic', // 'automatic' or 'manual'
    currentSampleIndex: 0, // For individual plot mode - current sample being viewed
    // Group data
    groups: null,  // Parsed group configuration: { groupName: [result_ids...] }
    groupColors: {},  // Color mapping for groups
    // Per-sample settings
    perSampleSettings: {},  // Per-sample integration settings: {unified_key_metadata: {integration_method, baseline_method, ...}}
    manualPeakResults: {},  // Manual peak integration results: {unified_key_metadata: [peaks...]}
    peakBoundaries: null,   // Peak boundaries for integration: {hmw_start, hmw_end, main_start, main_end, lmw_start, lmw_end}
    // NEW: Raw data for client-side analysis
    report: null,      // Report metadata
    samples: [],       // Sample metadata array
    timeSeries: {},    // Raw time series data: {result_id: {time: [], uv280: [], uv260: [], pressure: []}}
    peakData: {},      // Raw peak data: {result_id: [peaks...]}
    analysisResults: {}  // Computed analysis results: {result_id: {hmw_percent, main_percent, ...}}
};


/**
 * Parse group configuration and create group mappings
 */
function parseGroupConfiguration(groupConfig) {
    console.log('[SEC Loader] ========================================');
    console.log('[SEC Loader] 🔧 Parsing group configuration');
    console.log('[SEC Loader] Raw groupConfig:', groupConfig);
    console.log('[SEC Loader] Is Array?', Array.isArray(groupConfig));
    console.log('[SEC Loader] Length:', groupConfig?.length);

    if (!groupConfig || !Array.isArray(groupConfig)) {
        console.log('[SEC Loader] ⚠️ No group configuration found, treating all samples as ungrouped');
        console.log('[SEC Loader] ========================================');
        return null;
    }

    // Group samples by group name
    const groups = {};
    groupConfig.forEach((item, idx) => {
        const groupName = item.group || 'Default';
        console.log(`[SEC Loader]   Item ${idx}: unified_key="${item.unified_key_metadata}", sample_name="${item.sample_name}", group="${groupName}"`);
        if (!groups[groupName]) {
            groups[groupName] = [];
        }
        groups[groupName].push({
            unified_key: item.unified_key_metadata,  // Primary key
            sample_name: item.sample_name,           // For display
            result_id: item.result_id                // Legacy support
        });
    });

    // Assign colors to each group
    const colorPalette = [
        '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
        '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf'
    ];

    const groupColors = {};
    const groupNames = Object.keys(groups);
    groupNames.forEach((name, idx) => {
        groupColors[name] = colorPalette[idx % colorPalette.length];
    });

    console.log('[SEC Loader] ✅ Final parsed groups:', groups);
    console.log('[SEC Loader] Group breakdown:');
    for (const [groupName, samples] of Object.entries(groups)) {
        const groupLower = groupName.toLowerCase();
        const isStandardOrBlank = groupLower.includes('std') || groupLower.includes('standard') || groupLower.includes('blank');
        console.log(`[SEC Loader]   "${groupName}" (${samples.length} samples) - EXCLUDE? ${isStandardOrBlank}`);
        console.log(`[SEC Loader]     Unified Keys:`, samples.map(s => s.unified_key));
        console.log(`[SEC Loader]     Sample Names:`, samples.map(s => s.sample_name));
    }
    console.log('[SEC Loader] Group colors:', groupColors);
    console.log('[SEC Loader] ========================================');

    return { groups, groupColors };
}

/**
 * Clear all cached data when switching reports
 */
function clearCache() {
    console.log('[SEC Loader] 🗑️ Clearing cache for report switch');

    window.secData = {
        reportId: null,
        metadata: {},
        uv280Traces: [],
        uv260Traces: [],
        pressureTraces: [],
        resultsTable: null,
        stdAnalysis: null,
        layout: {},
        loadingStates: {
            uv280: false,
            uv260: false,
            pressure: false,
            results: false,
            std: false
        },
        currentSettings: {
            peakMode: 'height',
            mainPeakRt: 10.5,
            lowMwCutoff: 12,
            useStdCurve: false,
            showShading: true,
            lineWidth: 1.5,
            subplotColor: '#000000'
        },
        currentPlotType: 'subplots',
        groups: null,
        groupColors: {},
        report: null,
        samples: [],
        timeSeries: {},
        peakData: {},
        analysisResults: {}
    };
}

/**
 * Build Plotly traces from raw time series data
 * @param {Object} timeSeriesDict - { unified_key_timeseries: { time: [], channel_X: [] } }
 * @param {Array} metadataArray - [{ result_id, unified_key_metadata, unified_key_timeseries, sample_name }, ...]
 * @param {String} channelKey - 'channel_1', 'channel_2', or 'channel_3'
 * @param {String} label - Display label (e.g., 'UV280', 'UV260', 'Pressure')
 * @returns {Array} Array of Plotly trace objects
 */
function buildTracesFromTimeSeries(timeSeriesDict, metadataArray, channelKey, label) {
    const startTime = performance.now();
    console.log(`[SEC Loader] 🔨 Building ${label} traces from raw data...`);

    // Color palette for individual traces
    const colors = [
        '#0056b3', '#dc3545', '#28a745', '#ffc107', '#17a2b8',
        '#6f42c1', '#e83e8c', '#fd7e14', '#20c997', '#6c757d'
    ];

    const traces = [];
    const timeseriesKeys = Object.keys(timeSeriesDict);

    timeseriesKeys.forEach((timeseries_key, idx) => {
        const data = timeSeriesDict[timeseries_key];

        // Find metadata for this unified_key_timeseries
        const meta = metadataArray.find(m => String(m.unified_key_timeseries) === String(timeseries_key));
        if (!meta) {
            console.warn(`[SEC Loader] ⚠️ No metadata found for unified_key_timeseries ${timeseries_key}, skipping`);
            return;
        }

        // Assign cycling color
        const color = colors[idx % colors.length];

        // Build customdata array (same object for each point)
        const customdataObj = {
            unified_key_metadata: meta.unified_key_metadata,  // Primary key for linking
            unified_key: meta.unified_key_metadata,  // Legacy field for group filtering
            unified_key_timeseries: timeseries_key,   // For data lookups
            sample_name: meta.sample_name
        };
        const customdataArray = new Array(data.time.length).fill(customdataObj);

        // Create trace
        const trace = {
            x: data.time,
            y: data[channelKey],
            mode: 'lines',
            name: meta.sample_name,
            line: {
                color: color,
                width: 2
            },
            customdata: customdataArray,
            hovertemplate: `<b>${meta.sample_name}</b><br>Time: %{x:.2f} min<br>${label}: %{y:.2f}<extra></extra>`
        };

        traces.push(trace);
    });

    const elapsed = performance.now() - startTime;
    console.log(`[SEC Loader] ✅ Built ${traces.length} ${label} traces in ${elapsed.toFixed(0)}ms`);

    return traces;
}

// Show/hide loading overlay
function showLoading(show = true) {
    const overlay = document.getElementById('plot-loading');
    if (overlay) {
        if (show) {
            overlay.classList.add('active');
        } else {
            overlay.classList.remove('active');
        }
    }
}

// Show/hide welcome message
function showWelcome(show = true) {
    const welcome = document.getElementById('plot-welcome');
    if (welcome) {
        welcome.style.display = show ? 'block' : 'none';
    }
}

// Get CSRF token from cookies
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

const csrftoken = getCookie('csrftoken');

/**
 * FAST: Load UV280 data and render immediately, then load other data in background
 * Uses optimized endpoints with client-side trace building for maximum performance
 */
async function loadReportDataClientSide(reportId) {
    const startTime = performance.now();
    console.log('[SEC Loader] ⚡ [FAST MODE] Loading report', reportId);

    // Clear cache if switching reports
    if (window.secData.reportId && window.secData.reportId !== reportId) {
        clearCache();
    }

    showLoading(true);
    showWelcome(false);

    try {
        // Get current settings
        collectCurrentSettings();

        // ============================================================
        // STEP 1: Fetch UV280 data + metadata (FAST - ~100-300ms)
        // ============================================================
        const fetchStart = performance.now();
        const response = await fetch(`/analytical/sec/api/reports/${reportId}/uv280/`);
        const fetchEnd = performance.now();

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        const parseEnd = performance.now();

        console.log(`[SEC Loader] ⏱️ UV280 fetch: ${(fetchEnd - fetchStart).toFixed(0)}ms | JSON parse: ${(parseEnd - fetchEnd).toFixed(0)}ms`);

        // Store metadata in cache
        window.secData.reportId = reportId;
        window.secData.report = {
            report_id: data.metadata.report_id,
            report_name: data.metadata.report_name
        };
        window.secData.samples = data.metadata.samples || [];

        // Store result_ids for subplot rendering
        window.secData.metadata = {
            report_id: data.metadata.report_id,
            report_name: data.metadata.report_name,
            unified_keys: (data.metadata.samples || []).map(s => s.unified_key_metadata)
        };

        // Store plot settings
        if (data.metadata.plot_settings) {
            // Parse per-sample overrides
            if (data.metadata.plot_settings.per_sample_overrides) {
                window.secData.perSampleSettings = data.metadata.plot_settings.per_sample_overrides;
                const numCustomSamples = Object.keys(window.secData.perSampleSettings).length;
                console.log(`[SEC Loader] 📋 Loaded per-sample settings for ${numCustomSamples} samples`);
            }

            // Apply global settings if they exist
            if (data.metadata.plot_settings.global_settings) {
                window.secData.currentSettings = {
                    ...window.secData.currentSettings,
                    ...data.metadata.plot_settings.global_settings
                };
                console.log('[SEC Loader] 📋 Applied global plot settings:', data.metadata.plot_settings.global_settings);
            }

            // Legacy support: if no versioned structure, apply directly
            if (!data.metadata.plot_settings.version && !data.metadata.plot_settings.global_settings) {
                window.secData.currentSettings = {
                    ...window.secData.currentSettings,
                    ...data.metadata.plot_settings
                };
                console.log('[SEC Loader] 📋 Applied legacy plot settings:', data.metadata.plot_settings);
            }
        }

        // Parse group configuration
        const groupData = parseGroupConfiguration(data.metadata.samples);
        if (groupData) {
            window.secData.groups = data.metadata.groups;
            window.secData.groupColors = data.metadata.group_colors;
        }

        console.log(`[SEC Loader] 📦 Loaded metadata for ${window.secData.samples.length} samples`);

        // Set default layout for plots
        window.secData.layout = {
            title: {
                text: 'SEC Chromatography Results',
                font: { size: 20, color: '#0056b3' }
            },
            xaxis: {
                title: 'Retention Time (min)',
                gridcolor: '#e9ecef',
                showgrid: true,
                zeroline: false,
                showline: true,
                linewidth: 1,
                linecolor: '#343a40'
            },
            yaxis: {
                title: 'Absorbance (mAU)',
                gridcolor: '#e9ecef',
                showgrid: true,
                zeroline: false,
                showline: true,
                linewidth: 1,
                linecolor: '#343a40'
            },
            showlegend: true,
            legend: {
                orientation: 'v',
                x: 1.0,
                y: 1.0,
                xanchor: 'left',
                yanchor: 'top',
                bgcolor: 'rgba(255, 255, 255, 0.8)',
                bordercolor: '#dee2e6',
                borderwidth: 1
            },
            hovermode: 'closest',
            margin: { l: 60, r: 150, t: 80, b: 60 },
            paper_bgcolor: 'white',
            plot_bgcolor: 'white'
        };

        // ============================================================
        // STEP 2: Build UV280 traces client-side
        // ============================================================
        const traceStart = performance.now();
        window.secData.uv280Traces = buildTracesFromTimeSeries(
            data.time_series,
            window.secData.samples,
            'channel_1',
            'UV280'
        );
        window.secData.loadingStates.uv280 = true;
        window.secData.timeSeries = data.time_series;  // Cache raw data
        const traceEnd = performance.now();
        console.log(`[SEC Loader] ⏱️ Trace building: ${(traceEnd - traceStart).toFixed(0)}ms`);

        // ============================================================
        // STEP 3: RENDER PLOT IMMEDIATELY - Don't wait for anything else!
        // ============================================================
        const renderStart = performance.now();

        // Respect current plot type (overlay vs subplots vs individual)
        const plotType = window.secData.currentPlotType || 'subplots';
        console.log(`[SEC Loader] 📊 Initial render - plot type: ${plotType}`);

        if (plotType === 'subplots' && window.secPlotManager && window.secPlotManager.renderSubplots) {
            window.secPlotManager.renderSubplots();
        } else if (plotType === 'individual' && window.secPlotManager && window.secPlotManager.renderIndividualPlot) {
            const currentIndex = window.secData.currentSampleIndex || 0;
            window.secPlotManager.renderIndividualPlot(currentIndex);
        } else if (window.secPlotManager && window.secPlotManager.renderPlot) {
            window.secPlotManager.renderPlot();  // Overlay mode
        }

        const renderEnd = performance.now();
        console.log(`[SEC Loader] 🎨 Initial plot render: ${(renderEnd - renderStart).toFixed(0)}ms`);

        showLoading(false);

        // ============================================================
        // STEP 4: Load peak data in background for analysis
        // ============================================================
        setTimeout(async () => {
            try {
                console.log('[SEC Loader] 📊 Loading peak data in background...');
                const peakStart = performance.now();

                // Check integration mode (automatic or manual)
                const integrationMode = document.querySelector('input[name="integration-mode"]:checked')?.value || 'automatic';
                console.log(`[SEC Loader] Integration mode: ${integrationMode}`);

                let peakData;
                if (integrationMode === 'manual') {
                    // Load manual peaks from EmpowerManualPeakResults
                    console.log('[SEC Loader] Fetching manual integration peaks...');
                    peakData = await loadManualPeaks(reportId);
                } else {
                    // Load automatic peaks from EmpowerPeakResults
                    console.log('[SEC Loader] Fetching automatic Empower peaks...');
                    const peakResponse = await fetch(`/analytical/sec/api/reports/${reportId}/peaks/`);
                    if (peakResponse.ok) {
                        const data = await peakResponse.json();
                        peakData = data.peaks || {};
                    }
                }

                if (peakData) {
                    window.secData.peakData = peakData;
                    window.secData.loadingStates.peaks = true;

                    console.log(`[SEC Loader] ⏱️ Peak data loaded: ${(performance.now() - peakStart).toFixed(0)}ms`);
                    console.log(`[SEC Loader] 🔑 Peak data keys (first 5):`, Object.keys(window.secData.peakData).slice(0, 5));

                    // Create metadata mapping (unified_key_metadata -> sample info)
                    const unifiedKeyToSample = {};
                    window.secData.samples.forEach(sample => {
                        if (sample.unified_key_metadata) {
                            unifiedKeyToSample[sample.unified_key_metadata] = {
                                sample_name: sample.sample_name,
                                unified_key_metadata: sample.unified_key_metadata
                            };
                        }
                    });

                    // Peak data is already keyed by unified_key_metadata - use it directly
                    // No need to remap to result_id
                    console.log(`[SEC Loader] 🔑 Peak data keys (unified_key_metadata):`, Object.keys(window.secData.peakData).slice(0, 5));
                    console.log(`[SEC Loader] 🔑 Sample unified_key_metadata:`, window.secData.samples.slice(0, 5).map(s => s.unified_key_metadata));

                    // Run analysis with peak data keyed by unified_key_metadata
                    if (window.SECAnalysis) {
                        const analysisStart = performance.now();
                        window.secData.analysisResults = window.SECAnalysis.analyzeAllSamples(
                            window.secData.peakData,  // Use unified_key_metadata keys
                            window.secData.currentSettings,
                            unifiedKeyToSample  // Pass metadata mapping
                        );

                        const tableData = window.SECAnalysis.formatResultsForTable(
                            window.secData.analysisResults,
                            window.secData.samples,
                            window.secData.peakData  // Pass peak data keyed by unified_key_metadata
                        );
                        window.secData.resultsTable = tableData;
                        window.secData.loadingStates.results = true;

                        console.log(`[SEC Loader] ✅ Analysis complete: ${(performance.now() - analysisStart).toFixed(0)}ms`);

                        // Update results table display
                        displayResultsTable();

                        // Update STD analysis display
                        displayStdAnalysis();

                        // Re-render plot with shading and analysis results
                        console.log('[SEC Loader] 🎨 Re-rendering plot with analysis results and shading...');
                        const currentPlotType = window.secData.currentPlotType || 'subplots';
                        if (currentPlotType === 'subplots' && window.secPlotManager && window.secPlotManager.renderSubplots) {
                            window.secPlotManager.renderSubplots();
                        } else if (currentPlotType === 'overlay' && window.secPlotManager && window.secPlotManager.renderPlot) {
                            window.secPlotManager.renderPlot();
                        } else if (currentPlotType === 'individual' && window.secPlotManager && window.secPlotManager.renderIndividualPlot) {
                            const currentIndex = window.secData.currentSampleIndex || 0;
                            window.secPlotManager.renderIndividualPlot(currentIndex);
                        }
                    }
                }

                // Also load UV260 and Pressure channels in background
                loadUV260Channel(reportId);
                loadPressureChannel(reportId);

            } catch (error) {
                console.error('[SEC Loader] ❌ Error loading peak data:', error);
            }
        }, 10);

        const totalTime = performance.now() - startTime;
        console.log(`[SEC Loader] ✅ [FAST MODE] Initial render complete: ${totalTime.toFixed(0)}ms total`);

        return data;

    } catch (error) {
        console.error('[SEC Loader] ❌ Error loading report data:', error);
        showLoading(false);
        showError('Failed to load report data: ' + error.message);
        throw error;
    }
}

/**
 * FAST: Load UV260 channel data with client-side trace building
 * Checks cache first to avoid redundant fetches
 */
async function loadUV260Channel(reportId) {
    // Check cache first
    if (window.secData.loadingStates.uv260) {
        console.log('[SEC Loader] ✅ UV260 already loaded from cache');
        return window.secData.uv260Traces;
    }

    const loadingIndicator = showLoadingIndicator('Loading UV260 data...');

    try {
        const fetchStart = performance.now();
        const response = await fetch(`/analytical/sec/api/reports/${reportId}/uv260/`);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        console.log(`[SEC Loader] ⏱️ UV260 fetch: ${(performance.now() - fetchStart).toFixed(0)}ms`);

        // Build traces client-side
        window.secData.uv260Traces = buildTracesFromTimeSeries(
            data.time_series,
            window.secData.samples,
            'channel_2',
            'UV260'
        );
        window.secData.loadingStates.uv260 = true;

        console.log('[SEC Loader] ✅ UV260 data loaded successfully');
        return window.secData.uv260Traces;

    } catch (error) {
        console.error('[SEC Loader] ❌ UV260 load failed:', error);
        showError('Failed to load UV260', error.message || 'An unexpected error occurred');
        window.secData.loadingStates.uv260 = false;
        return null;
    } finally {
        hideLoadingIndicator(loadingIndicator);
    }
}

/**
 * FAST: Load Pressure channel data with client-side trace building
 * Checks cache first to avoid redundant fetches
 */
async function loadPressureChannel(reportId) {
    // Check cache first
    if (window.secData.loadingStates.pressure) {
        console.log('[SEC Loader] ✅ Pressure already loaded from cache');
        return window.secData.pressureTraces;
    }

    const loadingIndicator = showLoadingIndicator('Loading Pressure data...');

    try {
        const fetchStart = performance.now();
        const response = await fetch(`/analytical/sec/api/reports/${reportId}/pressure/`);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        console.log(`[SEC Loader] ⏱️ Pressure fetch: ${(performance.now() - fetchStart).toFixed(0)}ms`);

        // Build traces client-side
        window.secData.pressureTraces = buildTracesFromTimeSeries(
            data.time_series,
            window.secData.samples,
            'channel_3',
            'Pressure'
        );
        window.secData.loadingStates.pressure = true;

        console.log('[SEC Loader] ✅ Pressure data loaded successfully');
        return window.secData.pressureTraces;

    } catch (error) {
        console.error('[SEC Loader] ❌ Pressure load failed:', error);
        showError('Failed to load Pressure', error.message || 'An unexpected error occurred');
        window.secData.loadingStates.pressure = false;
        return null;
    } finally {
        hideLoadingIndicator(loadingIndicator);
    }
}


/**
 * Collect current settings from form inputs
 */
function collectCurrentSettings() {
    window.secData.currentSettings = {
        peakMode: document.querySelector('input[name="peak-mode"]:checked')?.value || 'rt',
        mainPeakRt: parseFloat(document.getElementById('main-peak-rt')?.value) || 10.5,
        lowMwCutoff: parseFloat(document.getElementById('low-mw-cutoff')?.value) || 12,
        useStdCurve: document.getElementById('use-std-curve')?.checked || false,
        showShading: document.getElementById('show-shading')?.checked || true,
        lineWidth: parseFloat(document.getElementById('line-width')?.value) || 1.5,
        subplotColor: document.getElementById('subplot-color')?.value || '#000000',
        hmwShadingColor: document.getElementById('hmw-shading-color')?.value || '#dc3545',
        mainShadingColor: document.getElementById('main-shading-color')?.value || '#198754',
        lmwShadingColor: document.getElementById('lmw-shading-color')?.value || '#0d6efd'
    };
    return window.secData.currentSettings;
}

/**
 * NEW: Re-analyze data client-side when settings change (INSTANT - no server call)
 * This is orders of magnitude faster than server-side re-analysis
 */
async function reanalyzeClientSide() {
    const startTime = performance.now();
    console.log('[SEC Loader] 🔄 Re-analyzing with new settings (client-side)...');

    // Collect current settings
    collectCurrentSettings();

    // Check if integration mode changed - reload peaks if needed
    const integrationMode = document.querySelector('input[name="integration-mode"]:checked')?.value || 'automatic';
    const currentMode = window.secData.currentIntegrationMode || 'automatic';

    if (integrationMode !== currentMode) {
        console.log(`[SEC Loader] Integration mode changed from ${currentMode} to ${integrationMode} - reloading peaks...`);
        window.secData.currentIntegrationMode = integrationMode;

        // Reload peak data based on new integration mode
        let peakData;
        if (integrationMode === 'manual') {
            peakData = await loadManualPeaks(window.secData.reportId);
        } else {
            const peakResponse = await fetch(`/analytical/sec/api/reports/${window.secData.reportId}/peaks/`);
            if (peakResponse.ok) {
                const data = await peakResponse.json();
                peakData = data.peaks || {};
            }
        }

        if (peakData) {
            window.secData.peakData = peakData;
            window.secData.loadingStates.peaks = true;
            console.log(`[SEC Loader] Reloaded peak data with ${Object.keys(peakData).length} samples`);
        }
    }

    // Check if we have peak data loaded
    if (!window.secData.peakData || Object.keys(window.secData.peakData).length === 0) {
        console.warn('[SEC Loader] ⚠️ No peak data available for re-analysis');
        return;
    }

    // Check if analysis module is loaded
    if (!window.SECAnalysis) {
        console.error('[SEC Loader] ❌ SECAnalysis module not loaded');
        return;
    }

    // Create metadata mapping (unified_key_metadata -> sample info)
    const unifiedKeyToSample = {};
    window.secData.samples.forEach(sample => {
        if (sample.unified_key_metadata) {
            unifiedKeyToSample[sample.unified_key_metadata] = {
                sample_name: sample.sample_name,
                unified_key_metadata: sample.unified_key_metadata
            };
        }
    });

    // Re-run analysis with new settings (peak data already keyed by unified_key_metadata)
    window.secData.analysisResults = window.SECAnalysis.analyzeAllSamples(
        window.secData.peakData,  // Use unified_key_metadata keys
        window.secData.currentSettings,
        unifiedKeyToSample  // Pass metadata mapping
    );

    // Update results table
    const tableData = window.SECAnalysis.formatResultsForTable(
        window.secData.analysisResults,
        window.secData.samples,
        window.secData.peakData  // Pass peak data keyed by unified_key_metadata
    );
    window.secData.resultsTable = tableData;

    const analysisTime = performance.now() - startTime;
    console.log(`[SEC Loader] ✅ Re-analysis complete: ${analysisTime.toFixed(2)}ms (${Object.keys(window.secData.analysisResults).length} samples)`);

    // Update results table display if results tab is active
    const resultsTab = document.getElementById('results-tab');
    if (resultsTab && resultsTab.classList.contains('active')) {
        displayResultsTable();
    }

    // Trigger plot update - respect current plot type (overlay vs subplot vs individual)
    const renderStart = performance.now();
    const plotType = window.secData.currentPlotType || 'overlay';
    console.log(`[SEC Loader] 📊 Rendering plot type: ${plotType}`);

    if (plotType === 'subplots' && window.secPlotManager && window.secPlotManager.renderSubplots) {
        window.secPlotManager.renderSubplots();
    } else if (plotType === 'individual' && window.secPlotManager && window.secPlotManager.renderIndividualPlot) {
        // Re-render the current sample in individual mode
        const currentIndex = window.secData.currentSampleIndex || 0;
        window.secPlotManager.renderIndividualPlot(currentIndex);
    } else if (window.secPlotManager) {
        window.secPlotManager.renderPlot();  // Overlay mode
    }

    const renderTime = performance.now() - renderStart;
    console.log(`[SEC Loader] 🎨 Plot updated: ${renderTime.toFixed(2)}ms`);

    const totalTime = performance.now() - startTime;
    console.log(`[SEC Loader] ⚡ TOTAL re-analysis time: ${totalTime.toFixed(2)}ms (analysis: ${analysisTime.toFixed(2)}ms, render: ${(totalTime - analysisTime).toFixed(2)}ms)`);

    return totalTime;
}

/**
 * Render plot with current channel selection
 */
function renderPlot() {
    console.log('[SEC Loader] Rendering plot...');

    const plotDiv = document.getElementById('plotly-chart');
    if (!plotDiv) {
        console.error('[SEC Loader] Plot div not found');
        return;
    }

    try {
        // Get selected channel (single selection from radio buttons)
        const selectedChannel = document.querySelector('input[name="display-channel"]:checked')?.value || 'uv280';
        const channels = [selectedChannel];

        // Get line width setting
        const lineWidth = parseFloat(document.getElementById('line-width')?.value) || 1.5;

        console.log('[SEC Loader] Selected channels:', channels);

        // Collect all traces from selected channels and apply line width
        const allTraces = [];

        // Helper function to check if a trace should be excluded from main plots
        function shouldExcludeTrace(trace) {
            if (!window.secData.groups) {
                console.log('[SEC Loader] ⚠️ No groups data available for filtering');
                return false;  // No groups, don't exclude
            }

            const traceName = trace.name || '';
            // Get unified_key from customdata (first element contains metadata)
            const traceUnifiedKey = trace.customdata && trace.customdata[0] ? trace.customdata[0].unified_key : null;

            console.log(`[SEC Loader] 🔍 Checking trace: "${traceName}", unified_key: "${traceUnifiedKey}"`);

            // Find which group this trace belongs to
            for (const [groupName, samples] of Object.entries(window.secData.groups)) {
                const unifiedKeys = samples.map(s => s.unified_key).filter(key => key);
                console.log(`[SEC Loader]   Checking group "${groupName}" (${samples.length} samples):`, unifiedKeys);

                // Check if trace belongs to this group by unified_key (primary) or sample_name (fallback)
                const belongsToGroup = traceUnifiedKey && unifiedKeys.includes(traceUnifiedKey);

                if (belongsToGroup) {
                    const groupLower = groupName.toLowerCase();
                    // Exclude if group name contains 'std', 'standard', or 'blank'
                    if (groupLower.includes('std') || groupLower.includes('standard') || groupLower.includes('blank')) {
                        console.log(`[SEC Loader] ❌ EXCLUDING "${traceName}" (unified_key: ${traceUnifiedKey}) from main plot (group: "${groupName}")`);
                        return true;
                    }
                    console.log(`[SEC Loader] ✅ INCLUDING "${traceName}" (unified_key: ${traceUnifiedKey}) in main plot (group: "${groupName}")`);
                    break;
                } else {
                    console.log(`[SEC Loader]   ➜ Trace does not belong to group "${groupName}"`);
                }
            }
            console.log(`[SEC Loader] ⚠️ Trace "${traceName}" (unified_key: ${traceUnifiedKey}) not found in any group - INCLUDING by default`);
            return false;
        }

        // Helper function to apply group colors
        function applyGroupColor(trace, traceName) {
            if (!window.secData.groups || !window.secData.groupColors) {
                return trace;  // No groups, return unchanged
            }

            // Get unified_key from customdata
            const traceUnifiedKey = trace.customdata && trace.customdata[0] ? trace.customdata[0].unified_key : null;

            // Find which group this trace belongs to
            for (const [groupName, samples] of Object.entries(window.secData.groups)) {
                const unifiedKeys = samples.map(s => s.unified_key).filter(key => key);

                // Check if trace belongs to this group by unified_key
                if (traceUnifiedKey && unifiedKeys.includes(traceUnifiedKey)) {
                    if (trace.line) {
                        trace.line.color = window.secData.groupColors[groupName];
                    }
                    // Add group to legend name if not already there
                    if (!traceName.includes(`[${groupName}]`)) {
                        trace.name = `${traceName} [${groupName}]`;
                    }
                    console.log(`[SEC Loader] Applied group color to ${traceName} (unified_key: ${traceUnifiedKey}) -> ${groupName} (${trace.line.color})`);
                    break;
                }
            }
            return trace;
        }

        if (channels.includes('uv280') && window.secData.uv280Traces.length > 0) {
            window.secData.uv280Traces.forEach(t => {
                try {
                    if (!shouldExcludeTrace(t)) {
                        // Deep copy to avoid modifying original trace
                        const trace = JSON.parse(JSON.stringify(t));
                        if (trace.line) trace.line.width = lineWidth;
                        // Individual colors already assigned in buildTracesFromTimeSeries()
                        allTraces.push(trace);
                    }
                } catch (error) {
                    console.warn(`[SEC Loader] ⚠️ Skipping UV280 trace "${t.name || 'unknown'}":`, error.message);
                }
            });
        }

        if (channels.includes('uv260') && window.secData.uv260Traces.length > 0) {
            window.secData.uv260Traces.forEach(t => {
                try {
                    if (!shouldExcludeTrace(t)) {
                        // Deep copy to avoid modifying original trace
                        const trace = JSON.parse(JSON.stringify(t));
                        if (trace.line) trace.line.width = lineWidth;
                        // Individual colors already assigned in buildTracesFromTimeSeries()
                        allTraces.push(trace);
                    }
                } catch (error) {
                    console.warn(`[SEC Loader] ⚠️ Skipping UV260 trace "${t.name || 'unknown'}":`, error.message);
                }
            });
        }

        if (channels.includes('pressure') && window.secData.pressureTraces.length > 0) {
            window.secData.pressureTraces.forEach(t => {
                try {
                    if (!shouldExcludeTrace(t)) {
                        // Deep copy to avoid modifying original trace
                        const trace = JSON.parse(JSON.stringify(t));
                        if (trace.line) trace.line.width = lineWidth;
                        // Individual colors already assigned in buildTracesFromTimeSeries()
                        allTraces.push(trace);
                    }
                } catch (error) {
                    console.warn(`[SEC Loader] ⚠️ Skipping Pressure trace "${t.name || 'unknown'}":`, error.message);
                }
            });
        }

        console.log('[SEC Loader] Total traces to render:', allTraces.length);

        if (allTraces.length === 0) {
            console.warn('[SEC Loader] No traces available to render');
            return;
        }

        // Create layout with fixed height for overlay mode
        const overlayLayout = {
            ...window.secData.layout,
            height: 600,  // Fixed height for overlay plots
            autosize: true
        };

        // Render with Plotly
        Plotly.newPlot(plotDiv, allTraces, overlayLayout, {
            responsive: true,
            displayModeBar: true,
            displaylogo: false,
            modeBarButtonsToRemove: ['sendDataToCloud', 'lasso2d', 'select2d']
        });

        console.log('[SEC Loader] ✓ Plot rendered successfully');

    } catch (error) {
        console.error('[SEC Loader] ❌ Error rendering plot:', error);
        plotDiv.innerHTML = `
            <div class="alert alert-warning text-center m-4">
                <i class="bi bi-exclamation-triangle-fill me-2"></i>
                <strong>Error rendering plot:</strong> ${error.message}
                <br><small>Some data may be unavailable. Check console for details.</small>
            </div>
        `;
    }
}

/**
 * Display results table (excluding Standards and Blanks)
 */
function displayResultsTable(filterByUnifiedKey = null) {
    const container = document.getElementById('results-table-container');
    if (!container) return;

    console.log('[SEC Loader] 📊 displayResultsTable() called');
    console.log('[SEC Loader]   resultsTable:', window.secData.resultsTable);
    console.log('[SEC Loader]   loadingStates.results:', window.secData.loadingStates.results);
    console.log('[SEC Loader]   filterByUnifiedKey:', filterByUnifiedKey);

    if (!window.secData.resultsTable || !window.secData.loadingStates.results) {
        console.log('[SEC Loader] ⚠️ Results not ready yet');
        container.innerHTML = `
            <div class="text-center py-5 text-muted">
                <div class="spinner-border mb-3"></div>
                <p>Loading results...</p>
            </div>
        `;
        return;
    }

    const data = window.secData.resultsTable;
    console.log('[SEC Loader] 📋 Rendering table with', data.results?.length, 'results');

    // Helper function to check if a result should be excluded
    function shouldExcludeResult(resultId) {
        if (!window.secData.groups) {
            return false;
        }

        for (const [groupName, samples] of Object.entries(window.secData.groups)) {
            if (samples.some(s => s.result_id === resultId)) {
                const groupLower = groupName.toLowerCase();
                // Exclude if group name contains 'std', 'standard', or 'blank'
                if (groupLower.includes('std') || groupLower.includes('standard') || groupLower.includes('blank')) {
                    return true;
                }
                break;
            }
        }
        return false;
    }

    // Filter out Standards and Blanks from results
    let filteredResults = (data.results || []).filter(row => !shouldExcludeResult(row.result_id));

    // If in individual mode, filter to only show the selected sample
    if (filterByUnifiedKey !== null) {
        console.log(`[SEC Loader] 🔍 Filtering results for unified_key_metadata: ${filterByUnifiedKey}`);
        filteredResults = filteredResults.filter(row => {
            // Convert both to strings for comparison (unified keys can be large integers)
            return String(row.unified_key_metadata) === String(filterByUnifiedKey);
        });
        console.log(`[SEC Loader] ✅ Filtered to ${filteredResults.length} result(s)`);
    }

    // Sort samples by name: prefix first, then numbers
    filteredResults.sort((a, b) => {
        const nameA = (a.sample_name || '').trim();
        const nameB = (b.sample_name || '').trim();

        // Extract FD-###-### pattern or other patterns
        const fdPattern = /^([A-Z]+)-(\d+)-(\d+)/i;
        const matchA = nameA.match(fdPattern);
        const matchB = nameB.match(fdPattern);

        if (matchA && matchB) {
            // Both are FD-###-### format
            const prefixA = matchA[1].toUpperCase();
            const prefixB = matchB[1].toUpperCase();

            if (prefixA !== prefixB) {
                return prefixA.localeCompare(prefixB);
            }

            // Same prefix, compare first number
            const num1A = parseInt(matchA[2], 10);
            const num1B = parseInt(matchB[2], 10);
            if (num1A !== num1B) {
                return num1A - num1B;
            }

            // Same first number, compare second number
            const num2A = parseInt(matchA[3], 10);
            const num2B = parseInt(matchB[3], 10);
            return num2A - num2B;
        } else if (matchA) {
            // A is FD format, B is not - A comes first
            return -1;
        } else if (matchB) {
            // B is FD format, A is not - B comes first
            return 1;
        } else {
            // Neither match FD format, alphabetical sort
            return nameA.localeCompare(nameB);
        }
    });

    // Build table HTML
    let tableHtml = `
        <div class="table-responsive">
            <table class="table table-striped table-hover">
                <thead>
                    <tr>
                        <th>Sample</th>
                        <th>HMW (%)</th>
                        <th>Main (%)</th>
                        <th>LMW (%)</th>
                        <th>Main Peak RT</th>
                    </tr>
                </thead>
                <tbody>
    `;

    if (filteredResults.length > 0) {
        filteredResults.forEach(row => {
            console.log('[SEC Loader]   Row data:', row);
            const hmw = (row.hmw_percent !== null && row.hmw_percent !== undefined) ? row.hmw_percent.toFixed(2) : 'N/A';
            const main = (row.main_percent !== null && row.main_percent !== undefined) ? row.main_percent.toFixed(2) : 'N/A';
            const lmw = (row.lmw_percent !== null && row.lmw_percent !== undefined) ? row.lmw_percent.toFixed(2) : 'N/A';
            const rt = (row.main_peak_rt !== null && row.main_peak_rt !== undefined) ?
                       (typeof row.main_peak_rt === 'number' ? row.main_peak_rt.toFixed(3) : row.main_peak_rt) : 'N/A';

            tableHtml += `
                <tr>
                    <td>${row.sample_name || 'N/A'}</td>
                    <td>${hmw}</td>
                    <td>${main}</td>
                    <td>${lmw}</td>
                    <td>${rt}</td>
                </tr>
            `;
        });
    } else {
        tableHtml += `
            <tr>
                <td colspan="5" class="text-center text-muted">No results available</td>
            </tr>
        `;
    }

    tableHtml += `
                </tbody>
            </table>
        </div>
    `;

    container.innerHTML = tableHtml;
}

/**
 * Display STD analysis with dropdown for multiple standards
 * @param {number|null} filterByUnifiedKey - If provided, only show this standard sample (for individual mode)
 */
function displayStdAnalysis(filterByUnifiedKey = null) {
    const container = document.getElementById('std-analysis-container');
    if (!container) return;

    console.log('[SEC Loader] 📊 displayStdAnalysis() called');
    console.log('[SEC Loader]   filterByUnifiedKey:', filterByUnifiedKey);

    if (!window.secData.loadingStates.results) {
        container.innerHTML = `
            <div class="text-center py-5 text-muted">
                <div class="spinner-border mb-3"></div>
                <p>Loading standard analysis...</p>
            </div>
        `;
        return;
    }

    // Find all standard samples from groups
    let stdSamples = [];
    if (window.secData.groups) {
        for (const [groupName, samples] of Object.entries(window.secData.groups)) {
            const groupLower = groupName.toLowerCase();
            if (groupLower.includes('std') || groupLower.includes('standard')) {
                samples.forEach(s => stdSamples.push({
                    ...s,
                    groupName: groupName
                }));
            }
        }
    }

    // If in individual mode and filtering by unified key, only show that specific standard
    if (filterByUnifiedKey !== null) {
        console.log(`[SEC Loader] 🔍 Filtering standards for unified_key_metadata: ${filterByUnifiedKey}`);
        stdSamples = stdSamples.filter(s => String(s.unified_key) === String(filterByUnifiedKey));
        console.log(`[SEC Loader] ✅ Filtered to ${stdSamples.length} standard(s)`);
    }

    if (stdSamples.length === 0) {
        container.innerHTML = `
            <div class="alert alert-info">
                <i class="bi bi-info-circle"></i> No standard samples found in this report.
            </div>
        `;
        return;
    }

    // Create dropdown for selecting standard (if multiple)
    let html = '';
    if (stdSamples.length > 1) {
        html += `
            <div class="mb-3">
                <label for="std-select" class="form-label fw-bold">Select Standard:</label>
                <select class="form-select" id="std-select">
                    ${stdSamples.map((std, idx) =>
                        `<option value="${idx}">${std.sample_name} (ID: ${std.result_id})</option>`
                    ).join('')}
                </select>
            </div>
        `;
    }

    html += '<div id="std-plot-container"></div>';
    html += '<div id="std-peaks-table-container" class="mt-4"></div>';

    container.innerHTML = html;

    // Function to display selected standard
    function displaySelectedStd(idx) {
        const stdSample = stdSamples[idx];
        const plotContainer = document.getElementById('std-plot-container');
        const tableContainer = document.getElementById('std-peaks-table-container');

        // Find trace for this standard
        const stdTrace = window.secData.uv280Traces.find(t =>
            t.customdata && t.customdata[0] && t.customdata[0].unified_key_metadata === stdSample.unified_key_metadata
        );

        if (stdTrace) {
            // Plot the standard trace (enlarged)
            const layout = {
                title: `Standard: ${stdSample.sample_name}`,
                xaxis: { title: 'Retention Time (min)', showgrid: true, gridcolor: '#e3e6ea' },
                yaxis: { title: 'UV280 (mAU)', showgrid: true, gridcolor: '#e3e6ea' },
                showlegend: false,
                height: 600,  // Enlarged from 400 to 600
                margin: { l: 60, r: 60, t: 80, b: 60 }
            };

            Plotly.newPlot(plotContainer, [stdTrace], layout, {
                responsive: true,
                displayModeBar: true,
                displaylogo: false
            });
        }

        // Find peak results for this standard
        const stdResult = window.secData.resultsTable?.results?.find(r =>
            r.result_id === stdSample.result_id
        );

        // Show summary results and peak details
        if (stdResult) {
            let peaksHtml = `
                <div class="row">
                    <div class="col-md-6">
                        <h6 class="mb-3">Summary Results</h6>
                        <div class="table-responsive">
                            <table class="table table-sm table-bordered">
                                <tbody>
                                    <tr>
                                        <th>Sample Name</th>
                                        <td>${stdResult.sample_name || 'N/A'}</td>
                                    </tr>
                                    <tr>
                                        <th>HMW (%)</th>
                                        <td>${stdResult.hmw_percent !== null ? stdResult.hmw_percent.toFixed(2) : 'N/A'}</td>
                                    </tr>
                                    <tr>
                                        <th>Main (%)</th>
                                        <td>${stdResult.main_percent !== null ? stdResult.main_percent.toFixed(2) : 'N/A'}</td>
                                    </tr>
                                    <tr>
                                        <th>LMW (%)</th>
                                        <td>${stdResult.lmw_percent !== null ? stdResult.lmw_percent.toFixed(2) : 'N/A'}</td>
                                    </tr>
                                    <tr>
                                        <th>Main Peak RT (min)</th>
                                        <td>${stdResult.main_peak_rt !== null ? stdResult.main_peak_rt.toFixed(3) : 'N/A'}</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <h6 class="mb-3">All Detected Peaks</h6>
            `;

            if (stdResult.peaks && stdResult.peaks.length > 0) {
                peaksHtml += `
                        <div class="table-responsive">
                            <table class="table table-sm table-striped table-hover">
                                <thead class="table-dark">
                                    <tr>
                                        <th>Peak #</th>
                                        <th>Peak Name</th>
                                        <th>RT (min)</th>
                                        <th>Start (min)</th>
                                        <th>End (min)</th>
                                        <th>Area</th>
                                        <th>Area %</th>
                                        <th>Height</th>
                                        <th>Asym 10%</th>
                                        <th>Plate Count</th>
                                        <th>Res (HH)</th>
                                    </tr>
                                </thead>
                                <tbody>
                `;

                stdResult.peaks.forEach((peak, idx) => {
                    peaksHtml += `
                        <tr>
                            <td><strong>${idx + 1}</strong></td>
                            <td>${peak.peak_name || 'N/A'}</td>
                            <td>${peak.peak_retention_time?.toFixed(3) || peak.rt?.toFixed(3) || 'N/A'}</td>
                            <td>${peak.peak_start_time?.toFixed(3) || 'N/A'}</td>
                            <td>${peak.peak_end_time?.toFixed(3) || 'N/A'}</td>
                            <td>${peak.area?.toLocaleString() || 'N/A'}</td>
                            <td>${peak.percent_area?.toFixed(2) || peak.area_percent?.toFixed(2) || 'N/A'}%</td>
                            <td>${peak.height?.toLocaleString() || 'N/A'}</td>
                            <td>${peak.asym_at_10?.toFixed(2) || 'N/A'}</td>
                            <td>${peak.plate_count?.toFixed(0) || 'N/A'}</td>
                            <td>${peak.res_hh?.toFixed(2) || 'N/A'}</td>
                        </tr>
                    `;
                });

                peaksHtml += `
                                </tbody>
                            </table>
                        </div>
                `;
            } else {
                peaksHtml += '<p class="text-muted">No individual peak data available.</p>';
            }

            peaksHtml += `
                    </div>
                </div>
            `;
            tableContainer.innerHTML = peaksHtml;
        } else {
            tableContainer.innerHTML = '<p class="text-muted">No analysis results available for this standard.</p>';
        }
    }

    // Display first standard by default
    displaySelectedStd(0);

    // Add event listener for dropdown
    if (stdSamples.length > 1) {
        document.getElementById('std-select')?.addEventListener('change', function(e) {
            displaySelectedStd(parseInt(e.target.value));
        });
    }
}

/**
 * Display Blanks analysis with UV280 and Pressure plots side-by-side
 */
function displayBlanksAnalysis() {
    const uv280Container = document.getElementById('blanks-uv280-plot');
    const pressureContainer = document.getElementById('blanks-pressure-plot');
    const uv280Welcome = document.getElementById('blanks-uv280-welcome');
    const pressureWelcome = document.getElementById('blanks-pressure-welcome');
    const sharedLegend = document.getElementById('blanks-shared-legend');

    if (!uv280Container || !pressureContainer) return;

    // Filter blank samples from parsed groups
    const blankSamples = [];
    if (window.secData.groups) {
        for (const [groupName, samples] of Object.entries(window.secData.groups)) {
            const groupLower = groupName.toLowerCase();
            if (groupLower.includes('blank')) {
                console.log(`[Blanks Tab] Found blank group: ${groupName} with ${samples.length} samples`);
                samples.forEach(s => {
                    const key = String(s.unified_key);
                    if (key) {
                        blankSamples.push(key);
                    }
                });
            }
        }
    }

    console.log(`[Blanks Tab] Total blank samples found: ${blankSamples.length}`, blankSamples);
    console.log(`[Blanks Tab] Sample types:`, blankSamples.map(id => typeof id));

    if (blankSamples.length === 0) {
        uv280Container.style.display = 'none';
        pressureContainer.style.display = 'none';
        uv280Welcome.style.display = 'block';
        pressureWelcome.style.display = 'block';
        if (sharedLegend) sharedLegend.style.display = 'none';
        uv280Welcome.innerHTML = `
            <i class="bi bi-droplet display-4 text-muted"></i>
            <p class="mt-3 text-muted">No blank samples found in this report</p>
        `;
        pressureWelcome.innerHTML = `
            <i class="bi bi-speedometer2 display-4 text-muted"></i>
            <p class="mt-3 text-muted">No blank samples found in this report</p>
        `;
        return;
    }

    // UV280 Plot - with multicolored traces
    if (window.secData.uv280Traces && window.secData.loadingStates.uv280) {
        console.log(`[Blanks Tab] UV280 traces available: ${window.secData.uv280Traces.length}`);
        console.log(`[Blanks Tab] UV280 loading state:`, window.secData.loadingStates.uv280);

        const blankUv280Traces = window.secData.uv280Traces.filter(trace => {
            if (!trace.customdata || !trace.customdata[0]) return false;
            const traceKey = String(trace.customdata[0].unified_key_metadata);
            return traceKey && blankSamples.includes(traceKey);
        });

        console.log(`[Blanks Tab] Filtered blank UV280 traces: ${blankUv280Traces.length}`);

        if (blankUv280Traces.length > 0) {
            uv280Welcome.style.display = 'none';
            uv280Container.style.display = 'block';

            // Assign different colors to each blank trace
            const colorPalette = [
                '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
                '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf'
            ];

            const coloredTraces = blankUv280Traces.map((trace, idx) => {
                const newTrace = {...trace};
                if (newTrace.line) {
                    newTrace.line = {...newTrace.line, color: colorPalette[idx % colorPalette.length]};
                }
                return newTrace;
            });

            const layout = {
                ...window.secData.layout,
                title: 'Blank Samples - UV280',
                showlegend: false,
                height: 500,
                margin: { t: 50, r: 20, b: 50, l: 60 }
            };

            Plotly.newPlot(uv280Container, coloredTraces, layout, {
                responsive: true,
                displayModeBar: true,
                displaylogo: false
            });
        } else {
            uv280Container.style.display = 'none';
            uv280Welcome.style.display = 'block';
        }
    }

    // Pressure Plot - with multicolored traces and NaN filtering
    if (window.secData.pressureTraces && window.secData.loadingStates.pressure) {
        console.log(`[Blanks Tab] Pressure traces available: ${window.secData.pressureTraces.length}`);
        console.log(`[Blanks Tab] Pressure loading state:`, window.secData.loadingStates.pressure);

        const blankPressureTraces = window.secData.pressureTraces.filter(trace => {
            if (!trace.customdata || !trace.customdata[0]) return false;
            const traceKey = String(trace.customdata[0].unified_key_metadata);
            return traceKey && blankSamples.includes(traceKey);
        });

        console.log(`[Blanks Tab] Filtered blank pressure traces: ${blankPressureTraces.length}`);

        if (blankPressureTraces.length > 0) {
            pressureWelcome.style.display = 'none';
            pressureContainer.style.display = 'block';

            // Assign different colors to each blank trace
            const colorPalette = [
                '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
                '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf'
            ];

            const coloredTraces = blankPressureTraces.map((trace, idx) => {
                const newTrace = {...trace};

                // Filter out NaN values from x and y arrays
                if (newTrace.x && newTrace.y) {
                    const validIndices = [];
                    for (let i = 0; i < newTrace.x.length; i++) {
                        const xVal = parseFloat(newTrace.x[i]);
                        const yVal = parseFloat(newTrace.y[i]);
                        if (!isNaN(xVal) && !isNaN(yVal) && isFinite(xVal) && isFinite(yVal)) {
                            validIndices.push(i);
                        }
                    }

                    newTrace.x = validIndices.map(i => newTrace.x[i]);
                    newTrace.y = validIndices.map(i => newTrace.y[i]);
                }

                // Apply color
                if (newTrace.line) {
                    newTrace.line = {...newTrace.line, color: colorPalette[idx % colorPalette.length]};
                }
                return newTrace;
            });

            const layout = {
                xaxis: { title: 'Retention Time (min)' },
                yaxis: { title: 'Pressure (bar)' },
                title: 'Blank Samples - Pressure',
                showlegend: false,
                height: 500,
                margin: { t: 50, r: 20, b: 50, l: 60 }
            };

            Plotly.newPlot(pressureContainer, coloredTraces, layout, {
                responsive: true,
                displayModeBar: true,
                displaylogo: false
            });
        } else {
            pressureContainer.style.display = 'none';
            pressureWelcome.style.display = 'block';
        }
    } else {
        // Pressure data not loaded yet
        pressureWelcome.innerHTML = `
            <i class="bi bi-speedometer2 display-4 text-muted"></i>
            <p class="mt-3 text-muted">Loading pressure data...</p>
        `;
    }

    // Generate shared legend for both plots
    if (sharedLegend && blankSamples.length > 0) {
        const colorPalette = [
            '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
            '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf'
        ];

        // Get unique blank traces from UV280 (or pressure if UV280 not available)
        let legendItems = [];
        if (window.secData.uv280Traces && window.secData.loadingStates.uv280) {
            const blankUv280Traces = window.secData.uv280Traces.filter(trace =>
                trace.customdata && trace.customdata[0] && blankSamples.includes(String(trace.customdata[0].unified_key_metadata))
            );
            legendItems = blankUv280Traces.map((trace, idx) => ({
                name: trace.name,
                color: colorPalette[idx % colorPalette.length]
            }));
        } else if (window.secData.pressureTraces && window.secData.loadingStates.pressure) {
            const blankPressureTraces = window.secData.pressureTraces.filter(trace =>
                trace.customdata && trace.customdata[0] && blankSamples.includes(String(trace.customdata[0].unified_key_metadata))
            );
            legendItems = blankPressureTraces.map((trace, idx) => ({
                name: trace.name,
                color: colorPalette[idx % colorPalette.length]
            }));
        }

        // Build legend HTML
        if (legendItems.length > 0) {
            const legendContainer = sharedLegend.querySelector('.d-flex');
            legendContainer.innerHTML = legendItems.map(item => `
                <div class="d-flex align-items-center">
                    <div style="width: 20px; height: 3px; background-color: ${item.color}; margin-right: 6px;"></div>
                    <span style="font-size: 0.9em;">${item.name}</span>
                </div>
            `).join('');
            sharedLegend.style.display = 'block';
        } else {
            sharedLegend.style.display = 'none';
        }
    }
}

/**
 * Show error message
 */
function showError(message) {
    const plotContainer = document.querySelector('.plot-container');
    if (plotContainer) {
        const alertDiv = document.createElement('div');
        alertDiv.className = 'alert alert-danger m-3';
        alertDiv.innerHTML = `<strong>Error:</strong> ${message}`;
        plotContainer.prepend(alertDiv);

        setTimeout(() => alertDiv.remove(), 5000);
    }
}

/**
 * Main initialization function
 */
function initializeSecLoader() {
    // Check if already initialized to prevent duplicate event listeners
    if (window.secLoaderInitialized) {
        console.log('[SEC Loader] Already initialized, skipping...');
        return;
    }
    window.secLoaderInitialized = true;

    console.log('[SEC Loader] Initializing...');

    // Load report modal handler
    const loadBtn = document.getElementById('modal-load-btn');
    const reportIdInput = document.getElementById('modal-report-id');
    const modal = document.getElementById('loadReportModal');

    if (loadBtn && reportIdInput) {
        loadBtn.addEventListener('click', async function() {
            const reportId = reportIdInput.value.trim();

            if (!reportId) {
                showError('Missing Report ID', 'Please enter a valid Report ID to load');
                return;
            }

            // Show loading
            document.getElementById('modal-loading').classList.remove('d-none');
            loadBtn.disabled = true;

            try {
                // CLIENT-SIDE: Load data using fast client-side analysis
                await loadReportDataClientSide(reportId);

                // Close modal
                bootstrap.Modal.getInstance(modal).hide();
                showSuccess('Report Loaded', `Successfully loaded report ${reportId}`);
            } catch (error) {
                console.error('[SEC Loader] ❌ Failed to load report:', error);
                showError('Failed to load report',
                    error.message || 'An unexpected error occurred. Please try again.');
            } finally {
                document.getElementById('modal-loading').classList.add('d-none');
                loadBtn.disabled = false;
            }
        });

        // Enter key in input
        reportIdInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                loadBtn.click();
            }
        });
    }

    // Tab switch handlers - load data if not already loaded
    document.getElementById('results-tab')?.addEventListener('click', function() {
        setTimeout(() => {
            if (window.secData.loadingStates.results) {
                displayResultsTable();
            }
        }, 100);
    });

    document.getElementById('std-tab')?.addEventListener('click', function() {
        setTimeout(() => {
            if (window.secData.loadingStates.results) {
                displayStdAnalysis();
            }
        }, 100);
    });

    document.getElementById('blanks-tab')?.addEventListener('click', function() {
        setTimeout(() => {
            if (window.secData.loadingStates.uv280 || window.secData.loadingStates.pressure) {
                displayBlanksAnalysis();
            }
        }, 100);
    });

    console.log('[SEC Loader] ✓ Initialization complete');
}

/**
 * Show error toast notification
 * @param {string} title - Error title
 * @param {string} message - Error message details
 */
function showError(title, message) {
    const toastContainer = document.getElementById('toast-container');
    if (!toastContainer) {
        console.error('[SEC Loader] Toast container not found - falling back to console');
        console.error(`${title}: ${message}`);
        return;
    }

    const toastId = 'toast-' + Date.now();
    const toastHtml = `
        <div class="toast align-items-center text-white bg-danger border-0" role="alert" id="${toastId}">
            <div class="d-flex">
                <div class="toast-body">
                    <strong>${title}</strong><br>
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `;

    toastContainer.insertAdjacentHTML('beforeend', toastHtml);
    const toastElement = document.getElementById(toastId);
    const toast = new bootstrap.Toast(toastElement, { delay: 5000 });
    toast.show();

    // Remove from DOM after hidden
    toastElement.addEventListener('hidden.bs.toast', () => {
        toastElement.remove();
    });
}

/**
 * Show success toast notification
 * @param {string} title - Success title
 * @param {string} message - Success message details
 */
function showSuccess(title, message) {
    const toastContainer = document.getElementById('toast-container');
    if (!toastContainer) {
        console.warn('[SEC Loader] Toast container not found - falling back to console');
        console.log(`${title}: ${message}`);
        return;
    }

    const toastId = 'toast-' + Date.now();
    const toastHtml = `
        <div class="toast align-items-center text-white bg-success border-0" role="alert" id="${toastId}">
            <div class="d-flex">
                <div class="toast-body">
                    <strong>${title}</strong><br>
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `;

    toastContainer.insertAdjacentHTML('beforeend', toastHtml);
    const toastElement = document.getElementById(toastId);
    const toast = new bootstrap.Toast(toastElement, { delay: 3000 });
    toast.show();

    toastElement.addEventListener('hidden.bs.toast', () => {
        toastElement.remove();
    });
}

/**
 * Show loading indicator overlay
 * @param {string} message - Loading message to display
 * @returns {HTMLElement} The loading indicator element
 */
function showLoadingIndicator(message = 'Loading...') {
    // Check if already exists
    const existingIndicator = document.getElementById('loading-indicator');
    if (existingIndicator) {
        return existingIndicator;
    }

    const indicator = document.createElement('div');
    indicator.id = 'loading-indicator';
    indicator.className = 'loading-overlay';
    indicator.innerHTML = `
        <div class="loading-spinner">
            <div class="spinner-border text-primary" role="status">
                <span class="visually-hidden">Loading...</span>
            </div>
            <div class="loading-message mt-2">${message}</div>
        </div>
    `;
    document.body.appendChild(indicator);
    return indicator;
}

/**
 * Hide loading indicator overlay
 * @param {HTMLElement} indicator - The loading indicator element to remove
 */
function hideLoadingIndicator(indicator) {
    if (indicator && indicator.parentNode) {
        indicator.parentNode.removeChild(indicator);
    }
}

/**
 * Load manual integration peaks for all samples in a report
 * @param {number} reportId - The report ID
 * @returns {Promise<Object>} - Peak data keyed by unified_key_metadata
 */
async function loadManualPeaks(reportId) {
    try {
        // First, get the report to find all unified_key_metadata values
        const reportResponse = await fetch(`/analytical/sec/api/get-report/${reportId}/`);
        if (!reportResponse.ok) {
            throw new Error('Failed to fetch report metadata');
        }

        const reportData = await reportResponse.json();
        const samples = reportData.samples || [];

        if (samples.length === 0) {
            console.warn('[SEC Loader] No samples found in report');
            return {};
        }

        // Fetch manual peaks for each sample
        const peaksByKey = {};
        const fetchPromises = samples.map(async (sample) => {
            const unifiedKey = sample.unified_key_metadata;
            try {
                const response = await fetch(`/analytical/sec/api/manual-peaks/${unifiedKey}/?channel_name=ACQUITY+TUV+ChA`);
                if (response.ok) {
                    const data = await response.json();
                    if (data.success && data.peaks && data.peaks.length > 0) {
                        peaksByKey[unifiedKey] = data.peaks;
                        console.log(`[SEC Loader] Loaded ${data.peaks.length} manual peaks for unified_key=${unifiedKey}`);
                    } else {
                        console.log(`[SEC Loader] No manual peaks found for unified_key=${unifiedKey}, will use automatic peaks`);
                    }
                }
            } catch (error) {
                console.error(`[SEC Loader] Error fetching manual peaks for unified_key=${unifiedKey}:`, error);
            }
        });

        await Promise.all(fetchPromises);

        console.log(`[SEC Loader] Loaded manual peaks for ${Object.keys(peaksByKey).length} / ${samples.length} samples`);
        return peaksByKey;

    } catch (error) {
        console.error('[SEC Loader] Error loading manual peaks:', error);
        return {};
    }
}

/**
 * Re-integrate all peaks using manual integration method
 * Takes current automatic peak boundaries and sends them to the integration endpoint
 */
async function reintegratePeaks() {
    try {
        // Check if we're in individual mode
        const currentPlotType = window.secData.currentPlotType || 'subplots';
        const isIndividualMode = currentPlotType === 'individual';

        if (isIndividualMode) {
            console.log('[SEC Loader] Individual mode detected - re-integrating current sample only');
        } else {
            console.log('[SEC Loader] Starting manual re-integration of all peaks...');
        }

        // Get current report and peak data
        const reportId = window.secData.reportId;
        const peakData = window.secData.peakData;

        if (!reportId || !peakData) {
            alert('No report loaded. Please load a report first.');
            return;
        }

        // Get integration settings
        const integrationMethod = document.getElementById('integration-method')?.value || 'trapezoid';
        const baselineCorrection = document.getElementById('baseline-correction')?.checked || false;

        // Get advanced parameters
        const baselineMethod = document.getElementById('baseline-method')?.value || 'linear';
        const baselineWindowSize = parseInt(document.getElementById('baseline-window-size')?.value) || 10;
        const calculateQualityMetrics = document.getElementById('calculate-quality-metrics')?.checked !== false;

        console.log(`[SEC Loader] Integration settings:`);
        console.log(`  Method: ${integrationMethod}`);
        console.log(`  Baseline Correction: ${baselineCorrection}`);
        console.log(`  Baseline Method: ${baselineMethod}`);
        console.log(`  Baseline Window Size: ${baselineWindowSize}`);
        console.log(`  Calculate Quality Metrics: ${calculateQualityMetrics}`);

        // Get report samples to get unified_key_timeseries for each sample
        const reportResponse = await fetch(`/analytical/sec/api/get-report/${reportId}/`);
        if (!reportResponse.ok) {
            throw new Error('Failed to fetch report data');
        }
        const reportData = await reportResponse.json();
        let samples = reportData.samples || [];

        // If in individual mode, only process the current sample
        if (isIndividualMode) {
            const currentIndex = window.secData.currentSampleIndex || 0;
            const currentSample = window.secData.samples[currentIndex];
            if (currentSample) {
                samples = samples.filter(s => s.unified_key_metadata === currentSample.unified_key_metadata);
                console.log(`[SEC Loader] Processing current sample only: ${currentSample.sample_name}`);
            } else {
                alert('No sample currently selected.');
                return;
            }
        } else {
            console.log(`[SEC Loader] Processing ${samples.length} samples for re-integration`);
        }

        // Show progress
        const reintegrateBtn = document.getElementById('reintegrate-peaks-btn');
        const originalBtnText = reintegrateBtn.innerHTML;
        reintegrateBtn.disabled = true;
        reintegrateBtn.innerHTML = '<i class="bi bi-hourglass-split"></i> Integrating...';

        let successCount = 0;
        let errorCount = 0;

        // Process each sample
        for (const sample of samples) {
            const unifiedKeyMetadata = sample.unified_key_metadata;
            const unifiedKeyTimeseries = sample.unified_key_timeseries;
            const peaks = peakData[unifiedKeyMetadata];

            if (!peaks || peaks.length === 0) {
                console.log(`[SEC Loader] No peaks found for sample unified_key=${unifiedKeyMetadata}, skipping`);
                continue;
            }

            console.log(`[SEC Loader] Re-integrating ${peaks.length} peaks for sample unified_key=${unifiedKeyMetadata}`);

            // Prepare peaks array with boundaries
            const peaksForIntegration = peaks.map(peak => ({
                peak_start_time: peak.peak_start_time,
                peak_end_time: peak.peak_end_time,
                peak_name: peak.peak_name || ''
            }));

            // Call integration endpoint
            try {
                const response = await fetch('/analytical/sec/api/integrate-peaks/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        unified_key_metadata: unifiedKeyMetadata,
                        unified_key_timeseries: unifiedKeyTimeseries,
                        peaks: peaksForIntegration,
                        integration_method: integrationMethod,
                        channel_name: 'ACQUITY TUV ChA',
                        baseline_correction: baselineCorrection,
                        // Advanced parameters
                        baseline_method: baselineMethod,
                        baseline_window_size: baselineWindowSize,
                        calculate_quality_metrics: calculateQualityMetrics
                    })
                });

                if (!response.ok) {
                    throw new Error(`Integration failed with status ${response.status}`);
                }

                const result = await response.json();
                if (result.success) {
                    console.log(`[SEC Loader] ✓ Successfully integrated ${result.peaks.length} peaks for sample ${unifiedKeyMetadata}`);
                    successCount++;
                } else {
                    console.error(`[SEC Loader] ✗ Integration failed for sample ${unifiedKeyMetadata}:`, result.error);
                    errorCount++;
                }
            } catch (error) {
                console.error(`[SEC Loader] ✗ Error integrating sample ${unifiedKeyMetadata}:`, error);
                errorCount++;
            }
        }

        // Restore button
        reintegrateBtn.disabled = false;
        reintegrateBtn.innerHTML = originalBtnText;

        // Show results
        console.log(`[SEC Loader] Re-integration complete: ${successCount} successful, ${errorCount} errors`);

        if (isIndividualMode) {
            if (successCount > 0) {
                alert(`Re-integration complete for current sample!\n\nSwitch to "Manual Integration" mode and click "Apply Settings" to view the results.`);
            } else {
                alert(`Re-integration failed for current sample.\n\nPlease check the console for details.`);
            }
        } else {
            alert(`Re-integration complete!\n\nSuccessful: ${successCount} samples\nErrors: ${errorCount} samples\n\nSwitch to "Manual Integration" mode and click "Apply Settings" to view the results.`);
        }

        // If already in manual mode, reload the peaks (reanalyzeClientSide will handle plot type)
        const integrationMode = document.querySelector('input[name="integration-mode"]:checked')?.value;
        if (integrationMode === 'manual') {
            console.log('[SEC Loader] Already in manual mode, reloading peaks...');
            if (window.secLoader && window.secLoader.reanalyzeClientSide) {
                await window.secLoader.reanalyzeClientSide();  // This now correctly handles individual mode
            }
        } else if (isIndividualMode && window.secPlotManager?.renderIndividualPlot) {
            // If NOT in manual mode but in individual mode, re-render current sample
            const currentIndex = window.secData.currentSampleIndex || 0;
            window.secPlotManager.renderIndividualPlot(currentIndex);
        }

    } catch (error) {
        console.error('[SEC Loader] Error during re-integration:', error);
        alert(`Error during re-integration: ${error.message}`);

        // Restore button
        const reintegrateBtn = document.getElementById('reintegrate-peaks-btn');
        if (reintegrateBtn) {
            reintegrateBtn.disabled = false;
            reintegrateBtn.innerHTML = '<i class="bi bi-calculator"></i> Re-integrate All Peaks';
        }
    }
}

// Initialize on DOM ready (for full page loads)
// Handle both cases: DOMContentLoaded already fired or not yet fired
if (document.readyState === 'loading') {
    // DOM is still loading, wait for DOMContentLoaded
    document.addEventListener('DOMContentLoaded', function() {
        console.log('[SEC Loader] DOMContentLoaded fired');
        initializeSecLoader();
    });
} else {
    // DOM already loaded, initialize immediately
    console.log('[SEC Loader] DOM already loaded, initializing immediately');
    initializeSecLoader();
}

// Initialize after HTMX content swap (for sidebar navigation)
document.body.addEventListener('htmx:afterSwap', function(event) {
    // Only initialize if the SEC page was loaded into main content
    if (event.detail.target.id === 'main-content') {
        const secApp = document.getElementById('sec-app');
        if (secApp && !window.secLoaderInitialized) {
            console.log('[SEC Loader] HTMX afterSwap detected, initializing...');
            initializeSecLoader();
        }
    }
});

/**
 * Check if a sample should be excluded (blank or standard)
 */
function shouldExcludeSample(sample) {
    if (!window.secData.groups) {
        return false;
    }

    const unifiedKey = sample.unified_key_metadata;
    for (const [groupName, samples] of Object.entries(window.secData.groups)) {
        if (samples.some(s => s.unified_key === unifiedKey)) {
            const groupLower = groupName.toLowerCase();
            if (groupLower.includes('std') || groupLower.includes('standard') || groupLower.includes('blank')) {
                return true;
            }
            break;
        }
    }
    return false;
}

/**
 * Navigate to a different sample in Individual Plot mode (skips blanks and standards)
 * @param {number} direction - Direction to navigate: 1 for next, -1 for previous
 */
function navigateSample(direction) {
    if (!window.secData || !window.secData.samples || window.secData.samples.length === 0) {
        console.warn('[SEC Loader] No samples loaded');
        return;
    }

    // Build sorted list of non-excluded samples with original indices
    const sortedSamples = [];
    window.secData.samples.forEach((sample, idx) => {
        if (!shouldExcludeSample(sample)) {
            sortedSamples.push({
                sample: sample,
                originalIndex: idx
            });
        }
    });

    // Sort using the same logic as the selector and subplots
    sortedSamples.sort((a, b) => {
        const nameA = (a.sample.sample_name || '').trim();
        const nameB = (b.sample.sample_name || '').trim();

        const fdPattern = /^([A-Z]+)-(\d+)-(\d+)/i;
        const matchA = nameA.match(fdPattern);
        const matchB = nameB.match(fdPattern);

        if (matchA && matchB) {
            const prefixA = matchA[1].toUpperCase();
            const prefixB = matchB[1].toUpperCase();
            if (prefixA !== prefixB) return prefixA.localeCompare(prefixB);

            const num1A = parseInt(matchA[2], 10);
            const num1B = parseInt(matchB[2], 10);
            if (num1A !== num1B) return num1A - num1B;

            const num2A = parseInt(matchA[3], 10);
            const num2B = parseInt(matchB[3], 10);
            return num2A - num2B;
        } else if (matchA) {
            return -1;
        } else if (matchB) {
            return 1;
        } else {
            return nameA.localeCompare(nameB);
        }
    });

    if (sortedSamples.length === 0) {
        console.warn('[SEC Loader] No non-excluded samples found');
        return;
    }

    // Find current sample position in sorted list
    const currentIndex = window.secData.currentSampleIndex || 0;
    const currentPosInSorted = sortedSamples.findIndex(s => s.originalIndex === currentIndex);

    // Calculate new position in sorted list
    let newPosInSorted = currentPosInSorted >= 0 ? currentPosInSorted + direction : 0;

    // Wrap around
    if (newPosInSorted < 0) {
        newPosInSorted = sortedSamples.length - 1;
    } else if (newPosInSorted >= sortedSamples.length) {
        newPosInSorted = 0;
    }

    // Get the original index of the new sample
    const newIndex = sortedSamples[newPosInSorted].originalIndex;

    selectSample(newIndex);
}

/**
 * Select a specific sample by index
 * @param {number} sampleIndex - Index of sample to display
 */
function selectSample(sampleIndex) {
    if (!window.secData || !window.secData.samples) {
        console.warn('[SEC Loader] No samples loaded');
        return;
    }

    // Validate index
    sampleIndex = parseInt(sampleIndex);
    if (isNaN(sampleIndex) || sampleIndex < 0 || sampleIndex >= window.secData.samples.length) {
        console.error(`[SEC Loader] Invalid sample index: ${sampleIndex}`);
        return;
    }

    console.log(`[SEC Loader] Selecting sample index ${sampleIndex}`);

    // Update state
    window.secData.currentSampleIndex = sampleIndex;

    // Update selector dropdown
    const selector = document.getElementById('sample-selector');
    if (selector) {
        selector.value = sampleIndex;
    }

    // Render the selected sample
    if (window.secPlotManager && window.secPlotManager.renderIndividualPlot) {
        window.secPlotManager.renderIndividualPlot(sampleIndex);
    }
}

/**
 * Check if a sample has custom settings
 * @param {number} unifiedKey - Sample's unified_key_metadata
 * @returns {boolean} True if sample has custom settings
 */
function hasCustomSettings(unifiedKey) {
    if (!window.secData.perSampleSettings) {
        return false;
    }
    return window.secData.perSampleSettings.hasOwnProperty(unifiedKey);
}

/**
 * Load settings for a specific sample into the per-sample settings UI
 * Uses sample-specific settings if available, otherwise falls back to global settings
 * @param {number} unifiedKey - Sample's unified_key_metadata
 */
function loadSampleSettings(unifiedKey) {
    console.log(`[SEC Loader] Loading settings for sample ${unifiedKey}`);

    // Get sample-specific settings or fall back to global
    const hasCustom = hasCustomSettings(unifiedKey);
    const sampleSettings = hasCustom
        ? window.secData.perSampleSettings[unifiedKey]
        : null;

    // Determine which settings to use
    const integrationMethod = sampleSettings?.integration_method
        || document.getElementById('integration-method')?.value
        || 'trapezoid';

    const baselineMethod = sampleSettings?.baseline_method
        || document.getElementById('baseline-method')?.value
        || 'linear';

    const baselineWindow = sampleSettings?.baseline_window_size
        || parseInt(document.getElementById('baseline-window-size')?.value)
        || 10;

    const baselineCorrection = sampleSettings?.baseline_correction !== undefined
        ? sampleSettings.baseline_correction
        : document.getElementById('baseline-correction')?.checked
        || true;

    // Update UI elements
    const sampleIntegrationMethod = document.getElementById('sample-integration-method');
    if (sampleIntegrationMethod) {
        sampleIntegrationMethod.value = integrationMethod;
    }

    const sampleBaselineMethod = document.getElementById('sample-baseline-method');
    if (sampleBaselineMethod) {
        sampleBaselineMethod.value = baselineMethod;
    }

    const sampleBaselineWindow = document.getElementById('sample-baseline-window');
    const sampleWindowValue = document.getElementById('sample-window-size-value');
    if (sampleBaselineWindow) {
        sampleBaselineWindow.value = baselineWindow;
        if (sampleWindowValue) {
            sampleWindowValue.textContent = baselineWindow;
        }
    }

    const sampleBaselineCorrection = document.getElementById('sample-baseline-correction');
    if (sampleBaselineCorrection) {
        sampleBaselineCorrection.checked = baselineCorrection;
    }

    // Show/hide custom settings indicator
    const indicator = document.getElementById('sample-settings-indicator');
    if (indicator) {
        indicator.style.display = hasCustom ? 'block' : 'none';
    }

    console.log(`[SEC Loader] Settings loaded: method=${integrationMethod}, baseline=${baselineMethod}, window=${baselineWindow}, custom=${hasCustom}`);
}

/**
 * Save per-sample settings to the backend
 * @param {number} unifiedKey - Sample's unified_key_metadata
 * @param {Object} settings - Settings object to save
 * @param {string} mode - 'sample' for single sample, 'global' for all samples
 * @returns {Promise} Resolves when settings are saved
 */
async function saveSampleSettings(unifiedKey, settings, mode = 'sample') {
    console.log(`[SEC Loader] Saving settings for ${mode} mode:`, settings);

    const reportId = window.secData.reportId;
    if (!reportId) {
        throw new Error('No report ID available');
    }

    try {
        const response = await fetch(`/analytical/sec/save-sample-settings/${reportId}/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({
                unified_key_metadata: unifiedKey,
                settings: settings,
                mode: mode
            })
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Failed to save settings');
        }

        const data = await response.json();
        console.log('[SEC Loader] Settings saved successfully:', data);

        // Update local state
        if (mode === 'sample') {
            if (!window.secData.perSampleSettings) {
                window.secData.perSampleSettings = {};
            }
            window.secData.perSampleSettings[unifiedKey] = settings;
        } else if (mode === 'global') {
            // Clear per-sample overrides and update global
            window.secData.perSampleSettings = {};
            // Update global UI controls
            updateGlobalSettingsUI(settings);
        }

        return data;
    } catch (error) {
        console.error('[SEC Loader] Error saving settings:', error);
        throw error;
    }
}

/**
 * Update global settings UI controls
 * @param {Object} settings - Settings to apply to global UI
 */
function updateGlobalSettingsUI(settings) {
    if (settings.integration_method) {
        const integrationMethod = document.getElementById('integration-method');
        if (integrationMethod) integrationMethod.value = settings.integration_method;
    }

    if (settings.baseline_method) {
        const baselineMethod = document.getElementById('baseline-method');
        if (baselineMethod) baselineMethod.value = settings.baseline_method;
    }

    if (settings.baseline_window_size) {
        const baselineWindow = document.getElementById('baseline-window-size');
        const windowValue = document.getElementById('window-size-value');
        if (baselineWindow) {
            baselineWindow.value = settings.baseline_window_size;
            if (windowValue) windowValue.textContent = settings.baseline_window_size;
        }
    }

    if (settings.baseline_correction !== undefined) {
        const baselineCorrection = document.getElementById('baseline-correction');
        if (baselineCorrection) baselineCorrection.checked = settings.baseline_correction;
    }
}

/**
 * Apply settings to the current sample and re-integrate
 */
async function applyToCurrentSample() {
    const currentIndex = window.secData.currentSampleIndex || 0;
    const sample = window.secData.samples[currentIndex];

    if (!sample) {
        console.error('[SEC Loader] No current sample found');
        showToast('Error: No sample selected', 'danger');
        return;
    }

    console.log(`[SEC Loader] Applying settings to current sample: ${sample.sample_name}`);

    // Gather settings from per-sample UI
    const settings = {
        integration_method: document.getElementById('sample-integration-method')?.value || 'trapezoid',
        baseline_method: document.getElementById('sample-baseline-method')?.value || 'linear',
        baseline_window_size: parseInt(document.getElementById('sample-baseline-window')?.value) || 10,
        baseline_correction: document.getElementById('sample-baseline-correction')?.checked !== false
    };

    try {
        // Save settings to backend
        await saveSampleSettings(sample.unified_key_metadata, settings, 'sample');

        // Re-integrate this specific sample with custom settings
        await reintegrateSingleSample(sample.unified_key_metadata, settings);

        // Update visual indicators
        if (window.secPlotManager?.updateSampleCounter) {
            window.secPlotManager.updateSampleCounter(currentIndex);
        }
        if (window.secPlotManager?.populateSampleSelector) {
            window.secPlotManager.populateSampleSelector();
        }

        // Show indicator
        const indicator = document.getElementById('sample-settings-indicator');
        if (indicator) {
            indicator.style.display = 'block';
        }

        showToast('Settings applied to current sample', 'success');
    } catch (error) {
        console.error('[SEC Loader] Error applying settings:', error);
        showToast(`Error: ${error.message}`, 'danger');
    }
}

/**
 * Apply settings to all samples and re-integrate
 */
async function applyToAllSamples() {
    console.log('[SEC Loader] Applying settings to all samples');

    if (!window.secData.samples || window.secData.samples.length === 0) {
        showToast('Error: No samples available', 'danger');
        return;
    }

    // Gather settings from per-sample UI (will become global)
    const settings = {
        integration_method: document.getElementById('sample-integration-method')?.value || 'trapezoid',
        baseline_method: document.getElementById('sample-baseline-method')?.value || 'linear',
        baseline_window_size: parseInt(document.getElementById('sample-baseline-window')?.value) || 10,
        baseline_correction: document.getElementById('sample-baseline-correction')?.checked !== false
    };

    try {
        // Save as global settings (clears per-sample overrides)
        await saveSampleSettings(null, settings, 'global');

        // Update global UI
        updateGlobalSettingsUI(settings);

        // Re-integrate all samples
        showToast('Re-integrating all samples...', 'info');

        for (let i = 0; i < window.secData.samples.length; i++) {
            const sample = window.secData.samples[i];
            console.log(`[SEC Loader] Re-integrating sample ${i + 1}/${window.secData.samples.length}: ${sample.sample_name}`);
            await reintegrateSingleSample(sample.unified_key_metadata, settings);
        }

        // Hide custom settings indicators (all samples now use global)
        const indicator = document.getElementById('sample-settings-indicator');
        if (indicator) {
            indicator.style.display = 'none';
        }

        // Update visual indicators
        if (window.secPlotManager?.updateSampleCounter) {
            window.secPlotManager.updateSampleCounter(window.secData.currentSampleIndex || 0);
        }
        if (window.secPlotManager?.populateSampleSelector) {
            window.secPlotManager.populateSampleSelector();
        }

        showToast('Settings applied to all samples', 'success');
    } catch (error) {
        console.error('[SEC Loader] Error applying settings to all:', error);
        showToast(`Error: ${error.message}`, 'danger');
    }
}

/**
 * Reset current sample to global settings
 */
async function resetSampleToGlobal() {
    const currentIndex = window.secData.currentSampleIndex || 0;
    const sample = window.secData.samples[currentIndex];

    if (!sample) {
        console.error('[SEC Loader] No current sample found');
        showToast('Error: No sample selected', 'danger');
        return;
    }

    console.log(`[SEC Loader] Resetting sample to global settings: ${sample.sample_name}`);

    const reportId = window.secData.reportId;
    if (!reportId) {
        showToast('Error: No report ID available', 'danger');
        return;
    }

    try {
        // Delete per-sample override from backend
        const response = await fetch(`/analytical/sec/delete-sample-settings/${reportId}/${sample.unified_key_metadata}/`, {
            method: 'DELETE',
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            }
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Failed to reset settings');
        }

        // Remove from local state
        if (window.secData.perSampleSettings) {
            delete window.secData.perSampleSettings[sample.unified_key_metadata];
        }

        // Get global settings
        const globalSettings = {
            integration_method: document.getElementById('integration-method')?.value || 'trapezoid',
            baseline_method: document.getElementById('baseline-method')?.value || 'linear',
            baseline_window_size: parseInt(document.getElementById('baseline-window-size')?.value) || 10,
            baseline_correction: document.getElementById('baseline-correction')?.checked !== false
        };

        // Re-integrate with global settings
        await reintegrateSingleSample(sample.unified_key_metadata, globalSettings);

        // Reload UI with global settings
        loadSampleSettings(sample.unified_key_metadata);

        // Update visual indicators
        if (window.secPlotManager?.updateSampleCounter) {
            window.secPlotManager.updateSampleCounter(currentIndex);
        }
        if (window.secPlotManager?.populateSampleSelector) {
            window.secPlotManager.populateSampleSelector();
        }

        showToast('Sample reset to global settings', 'success');
    } catch (error) {
        console.error('[SEC Loader] Error resetting settings:', error);
        showToast(`Error: ${error.message}`, 'danger');
    }
}

/**
 * Re-integrate a single sample with given settings
 * @param {number} unifiedKey - Sample's unified_key_metadata
 * @param {Object} settings - Integration settings
 */
async function reintegrateSingleSample(unifiedKey, settings) {
    console.log(`[SEC Loader] Re-integrating sample ${unifiedKey} with settings:`, settings);

    // Find sample data
    const sample = window.secData.samples.find(s => s.unified_key_metadata === unifiedKey);
    if (!sample) {
        throw new Error(`Sample not found: ${unifiedKey}`);
    }

    // Get current peak boundaries
    const peakBoundaries = window.secData.peakBoundaries || {
        hmw_start: 0,
        hmw_end: 0,
        main_start: 0,
        main_end: 0,
        lmw_start: 0,
        lmw_end: 0
    };

    // Build peaks array
    const peaks = [];
    if (peakBoundaries.hmw_start && peakBoundaries.hmw_end) {
        peaks.push({
            peak_start_time: peakBoundaries.hmw_start,
            peak_end_time: peakBoundaries.hmw_end,
            peak_name: 'HMW'
        });
    }
    if (peakBoundaries.main_start && peakBoundaries.main_end) {
        peaks.push({
            peak_start_time: peakBoundaries.main_start,
            peak_end_time: peakBoundaries.main_end,
            peak_name: 'Main'
        });
    }
    if (peakBoundaries.lmw_start && peakBoundaries.lmw_end) {
        peaks.push({
            peak_start_time: peakBoundaries.lmw_start,
            peak_end_time: peakBoundaries.lmw_end,
            peak_name: 'LMW'
        });
    }

    if (peaks.length === 0) {
        console.warn('[SEC Loader] No peak boundaries defined, skipping integration');
        return;
    }

    // Call integration endpoint
    const response = await fetch('/analytical/sec/integrate-peaks/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({
            unified_key_metadata: unifiedKey,
            unified_key_timeseries: sample.unified_key_timeseries,
            peaks: peaks,
            integration_method: settings.integration_method,
            baseline_method: settings.baseline_method,
            baseline_window_size: settings.baseline_window_size,
            baseline_correction: settings.baseline_correction,
            channel_name: 'ACQUITY TUV ChA',
            calculate_quality_metrics: true
        })
    });

    if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Integration failed');
    }

    const data = await response.json();
    console.log(`[SEC Loader] Sample ${unifiedKey} re-integrated successfully:`, data);

    // Update results in window.secData
    if (!window.secData.manualPeakResults) {
        window.secData.manualPeakResults = {};
    }
    window.secData.manualPeakResults[unifiedKey] = data.peaks;

    // Re-render the plot if this is the current sample
    const currentIndex = window.secData.currentSampleIndex || 0;
    const currentSample = window.secData.samples[currentIndex];
    if (currentSample && currentSample.unified_key_metadata === unifiedKey) {
        if (window.secPlotManager?.renderIndividualPlot) {
            window.secPlotManager.renderIndividualPlot(currentIndex);
        }
    }

    // Update results table if visible
    if (window.secLoader?.displayResultsTable) {
        window.secLoader.displayResultsTable();
    }
}

/**
 * Helper to get CSRF token from cookies
 */
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

/**
 * Show toast notification
 */
function showToast(message, type = 'info') {
    console.log(`[Toast ${type}] ${message}`);
    // TODO: Implement actual toast UI component
    // For now, just use alert for critical errors
    if (type === 'danger') {
        alert(message);
    }
}

// Export functions for external use
window.secLoader = {
    // Client-side analysis functions
    loadReportDataClientSide,
    reanalyzeClientSide,
    // Common functions
    renderPlot,
    displayResultsTable,
    displayStdAnalysis,
    // Individual mode navigation
    navigateSample,
    selectSample,
    // Per-sample settings management
    hasCustomSettings,
    loadSampleSettings,
    saveSampleSettings,
    applyToCurrentSample,
    applyToAllSamples,
    resetSampleToGlobal
};

// Export globally for button click handlers
window.reintegratePeaks = reintegratePeaks;
window.navigateSample = navigateSample;
window.selectSample = selectSample;
window.hasCustomSettings = hasCustomSettings;

// Export loadInitialData as a convenience wrapper for auto-loading from URL
window.loadInitialData = loadReportDataClientSide;
window.loadSampleSettings = loadSampleSettings;
window.saveSampleSettings = saveSampleSettings;
window.applyToCurrentSample = applyToCurrentSample;
window.applyToAllSamples = applyToAllSamples;
window.resetSampleToGlobal = resetSampleToGlobal;
