/**
 * SEC Plot Manager
 * Handles plot trace manipulation, channel toggling, and plot updates
 */

/**
 * Update plot when channel checkboxes change
 */
function onChannelToggle() {
    console.log('[Plot Manager] Channel toggled, re-rendering plot...');

    if (!window.secData || !window.secData.reportId) {
        console.warn('[Plot Manager] No data loaded yet');
        return;
    }

    // Use the loader's renderPlot function
    if (window.secLoader && window.secLoader.renderPlot) {
        window.secLoader.renderPlot();
    }
}

/**
 * Apply settings - reload data with new settings
 */
async function applySettings() {
    console.log('[Plot Manager] Applying new settings...');

    if (!window.secData || !window.secData.reportId) {
        showError('No Report Loaded', 'Please load a report first');
        return;
    }

    // Capture current plot type from radio button before reloading
    const currentPlotType = document.querySelector('input[name="plot-type"]:checked')?.value || 'overlay';
    window.secData.currentPlotType = currentPlotType;
    console.log('[Plot Manager] Preserving plot type:', currentPlotType);

    // Show loading
    const btn = document.getElementById('btn-apply-settings');
    const originalText = btn.innerHTML;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Applying...';
    btn.disabled = true;

    try {
        // CLIENT-SIDE: Re-analyze with new settings (no server call needed!)
        await window.secLoader.reanalyzeClientSide();
        showSuccess('Settings Applied', 'Plot settings updated successfully');
        console.log('[Plot Manager] ✓ Settings applied successfully (client-side)');
    } catch (error) {
        console.error('[Plot Manager] ❌ Error applying settings:', error);
        showError('Failed to Apply Settings', error.message || 'An unexpected error occurred');
    } finally {
        btn.innerHTML = originalText;
        btn.disabled = false;
    }
}

/**
 * Save current settings to session
 */
async function saveSettings() {
    console.log('[Plot Manager] Saving settings...');

    if (!window.secData || !window.secData.currentSettings) {
        showError('No Settings', 'No settings available to save');
        return;
    }

    const btn = document.getElementById('btn-save-settings');
    const originalText = btn.innerHTML;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Saving...';
    btn.disabled = true;

    try {
        const response = await fetch('/analytical/sec/api/save-settings/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify(window.secData.currentSettings)
        });

        if (!response.ok) {
            throw new Error('Failed to save settings');
        }

        showSuccess('Settings Saved', 'Your plot settings have been saved successfully');
        console.log('[Plot Manager] ✓ Settings saved');
    } catch (error) {
        console.error('[Plot Manager] ❌ Error saving settings:', error);
        showError('Save Failed', error.message || 'Failed to save settings');
    } finally {
        btn.innerHTML = originalText;
        btn.disabled = false;
    }
}

/**
 * Export to Excel
 */
async function exportToExcel() {
    console.log('[Plot Manager] Exporting to Excel...');

    if (!window.secData || !window.secData.reportId) {
        showError('No Report Loaded', 'Please load a report first');
        return;
    }

    if (!window.secData.loadingStates.results) {
        showError('Data Not Ready', 'Results data is still loading. Please wait...');
        return;
    }

    const loadingIndicator = showLoadingIndicator('Exporting to Excel...');

    try {
        const settings = window.secData.currentSettings;
        const response = await fetch(`/analytical/sec/api/export-excel/${window.secData.reportId}/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify(settings)
        });

        if (!response.ok) {
            throw new Error('Export failed');
        }

        // Trigger download
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `sec_results_${window.secData.reportId}.xlsx`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        a.remove();

        showSuccess('Export Successful', 'Excel file downloaded successfully');
        console.log('[Plot Manager] ✓ Excel exported');
    } catch (error) {
        console.error('[Plot Manager] ❌ Error exporting to Excel:', error);
        showError('Export Failed', error.message || 'Failed to export to Excel');
    } finally {
        hideLoadingIndicator(loadingIndicator);
    }
}

/**
 * Export to PowerPoint
 */
async function exportToPPT() {
    console.log('[Plot Manager] Exporting to PowerPoint...');

    if (!window.secData || !window.secData.reportId) {
        showError('No Report Loaded', 'Please load a report first');
        return;
    }

    if (!window.secData.loadingStates.results) {
        showError('Data Not Ready', 'Results data is still loading. Please wait...');
        return;
    }

    const loadingIndicator = showLoadingIndicator('Exporting to PowerPoint...');

    try {
        // Get plot image
        const plotDiv = document.getElementById('plotly-chart');
        if (!plotDiv || !plotDiv.data || plotDiv.data.length === 0) {
            throw new Error('No plot data available');
        }

        // Convert plot to image
        const imgData = await Plotly.toImage(plotDiv, {
            format: 'png',
            width: 1200,
            height: 800
        });

        // Send to server for PPT generation
        const settings = window.secData.currentSettings;
        const response = await fetch(`/analytical/sec/api/export-ppt/${window.secData.reportId}/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({
                settings: settings,
                plot_image: imgData
            })
        });

        if (!response.ok) {
            throw new Error('Export failed');
        }

        // Trigger download
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `sec_report_${window.secData.reportId}.pptx`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        a.remove();

        showSuccess('Export Successful', 'PowerPoint file downloaded successfully');
        console.log('[Plot Manager] ✓ PowerPoint exported');
    } catch (error) {
        console.error('[Plot Manager] ❌ Error exporting to PowerPoint:', error);
        showError('Export Failed', error.message || 'Failed to export to PowerPoint');
    } finally {
        hideLoadingIndicator(loadingIndicator);
    }
}

/**
 * Update the re-integrate button text based on plot type
 */
function updateReintegrateButtonText(plotType) {
    const btnText = document.getElementById('reintegrate-btn-text');
    const helpText = document.getElementById('integration-help-text');

    if (plotType === 'individual') {
        if (btnText) btnText.textContent = 'Re-integrate This Sample';
        if (helpText) helpText.textContent = 'Re-integrate peaks for the currently displayed sample.';
    } else {
        if (btnText) btnText.textContent = 'Re-integrate All Peaks';
        if (helpText) helpText.textContent = 'Manual integration uses custom algorithms to recalculate peak areas.';
    }
}

/**
 * Handle integration mode change (automatic vs manual)
 */
function onIntegrationModeChange() {
    const integrationMode = document.querySelector('input[name="integration-mode"]:checked')?.value;
    const manualSettingsDiv = document.getElementById('manual-integration-settings');

    console.log('[Plot Manager] Integration mode changed to:', integrationMode);

    // Show/hide manual integration settings
    if (manualSettingsDiv) {
        manualSettingsDiv.style.display = integrationMode === 'manual' ? 'block' : 'none';
    }

    // Update button text based on current plot type
    const plotType = document.querySelector('input[name="plot-type"]:checked')?.value;
    updateReintegrateButtonText(plotType);

    // If switching to manual mode, trigger reanalysis to fetch manual peaks
    if (integrationMode === 'manual') {
        console.log('[Plot Manager] Switching to manual integration - will fetch manual peaks on next analysis');
        // Manual peaks will be fetched when Apply Settings is clicked
    } else {
        console.log('[Plot Manager] Switching to automatic integration - will use Empower peaks');
    }
}

/**
 * Toggle between overlay and subplot mode
 */
function togglePlotType() {
    const plotType = document.querySelector('input[name="plot-type"]:checked')?.value;
    const subplotMode = document.querySelector('input[name="subplot-mode"]:checked')?.value || 'all';

    // Show/hide mode-specific controls
    const subplotModeContainer = document.getElementById('subplot-mode-container');
    if (subplotModeContainer) {
        subplotModeContainer.style.display = plotType === 'subplots' ? 'block' : 'none';
    }

    const groupFilterContainer = document.getElementById('group-filter-container');
    if (groupFilterContainer) {
        groupFilterContainer.style.display = (plotType === 'subplots' && subplotMode === 'grouped') ? 'block' : 'none';
    }

    // Individual mode controls
    const individualModeNav = document.getElementById('individual-mode-nav');
    if (individualModeNav) {
        individualModeNav.style.display = plotType === 'individual' ? 'block' : 'none';
    }

    // Get current integration mode
    const integrationMode = document.querySelector('input[name="integration-mode"]:checked')?.value;

    // Show manual integration settings when in manual mode
    const manualIntegrationSettings = document.getElementById('manual-integration-settings');
    if (manualIntegrationSettings) {
        manualIntegrationSettings.style.display = integrationMode === 'manual' ? 'block' : 'none';
    }

    // Update button text and help text based on plot type
    updateReintegrateButtonText(plotType);

    console.log('[Plot Manager] ⏱️ Plot type changed to:', plotType, 'subplot mode:', subplotMode);

    if (!window.secData || !window.secData.reportId) {
        console.warn('[Plot Manager] No data loaded');
        return;
    }

    // Store plot type in global state
    window.secData.currentPlotType = plotType;

    const startTime = performance.now();

    // Route to appropriate rendering function
    if (plotType === 'subplots') {
        console.log('[Plot Manager] Switching to subplots - applying current settings...');
        // Reset results table to show all samples
        if (window.secLoader && window.secLoader.displayResultsTable) {
            window.secLoader.displayResultsTable(null);
        }
        if (window.secLoader && window.secLoader.displayStdAnalysis) {
            window.secLoader.displayStdAnalysis(null);
        }

        if (window.secLoader && window.secLoader.reanalyzeClientSide) {
            window.secLoader.reanalyzeClientSide();
        } else {
            // Fallback if reanalyze not available
            if (subplotMode === 'grouped') {
                console.log('[Plot Manager] Rendering grouped subplots...');
                renderGroupedPlots();
            } else {
                console.log('[Plot Manager] Rendering all-sample subplots...');
                renderSubplots();
            }
        }
    } else if (plotType === 'individual') {
        console.log('[Plot Manager] Switching to individual mode...');

        // Helper to check if sample should be excluded
        function shouldExcludeSample(sample) {
            if (!window.secData.groups) return false;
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

        // Initialize individual mode - find first non-excluded sample
        if (!window.secData.currentSampleIndex || shouldExcludeSample(window.secData.samples[window.secData.currentSampleIndex])) {
            // Find first non-excluded sample
            let firstValidIndex = 0;
            for (let i = 0; i < window.secData.samples.length; i++) {
                if (!shouldExcludeSample(window.secData.samples[i])) {
                    firstValidIndex = i;
                    break;
                }
            }
            window.secData.currentSampleIndex = firstValidIndex;
        }

        // Populate sample selector
        populateSampleSelector();
        // Render current sample (this will also filter results table)
        renderIndividualPlot(window.secData.currentSampleIndex);
    } else {
        console.log('[Plot Manager] Rendering overlay mode...');
        // Reset results table to show all samples
        if (window.secLoader && window.secLoader.displayResultsTable) {
            window.secLoader.displayResultsTable(null);
        }
        if (window.secLoader && window.secLoader.displayStdAnalysis) {
            window.secLoader.displayStdAnalysis(null);
        }

        window.secLoader.renderPlot();
    }

    const endTime = performance.now();
    console.log(`[Plot Manager] ⏱️ Plot type switch completed in ${(endTime - startTime).toFixed(2)}ms`);
}

/**
 * Helper function to sort sample names (FD-###-### format)
 */
function sortSamplesByName(samples) {
    return samples.sort((a, b) => {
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
}

/**
 * Render plots in subplot mode
 */
function renderSubplots() {
    console.log('[Plot Manager] 📊 Creating subplots...');

    const plotDiv = document.getElementById('plotly-chart');
    if (!plotDiv) {
        console.error('[Plot Manager] Plot div not found');
        return;
    }

    // Get selected channel (single selection from radio buttons)
    const selectedChannel = document.querySelector('input[name="display-channel"]:checked')?.value || 'uv280';
    const channels = [selectedChannel];

    // Get line styling settings
    const lineWidth = parseFloat(document.getElementById('line-width')?.value) || 1.5;
    const subplotColor = document.getElementById('subplot-color')?.value || '#000000';

    // Get all unified keys, filter out Standards/Blanks, and sort by sample name
    let unifiedKeys = window.secData.metadata?.unified_keys || [];

    // Helper function to check if a sample should be excluded (Standards/Blanks)
    function shouldExcludeResult(unifiedKey) {
        if (!window.secData.groups) {
            console.log('[Plot Manager] ⚠️ No groups data available for filtering');
            console.log('[Plot Manager] window.secData:', window.secData);
            return false;
        }

        console.log(`[Plot Manager] 🔍 Checking unified_key_metadata: ${unifiedKey}`);

        for (const [groupName, samples] of Object.entries(window.secData.groups)) {
            console.log(`[Plot Manager]   Checking group "${groupName}" (${samples.length} samples)`);

            if (samples.some(s => s.unified_key === unifiedKey)) {
                const groupLower = groupName.toLowerCase();
                if (groupLower.includes('std') || groupLower.includes('standard') || groupLower.includes('blank')) {
                    console.log(`[Plot Manager] ❌ EXCLUDING unified_key ${unifiedKey} (group: "${groupName}")`);
                    return true;
                }
                console.log(`[Plot Manager] ✅ INCLUDING unified_key ${unifiedKey} (group: "${groupName}")`);
                break;
            }
        }
        console.log(`[Plot Manager] ⚠️ Unified key ${unifiedKey} not found in any group - INCLUDING by default`);
        return false;
    }

    console.log('[Plot Manager] Filtering unified_keys. Original count:', unifiedKeys.length);
    console.log('[Plot Manager] Original unified_keys:', unifiedKeys);

    // Filter out Standards and Blanks
    unifiedKeys = unifiedKeys.filter(key => !shouldExcludeResult(key));

    console.log('[Plot Manager] After filtering. New count:', unifiedKeys.length);
    console.log('[Plot Manager] Filtered unified_keys:', unifiedKeys);

    // Create a map of unified_key_metadata to sample data for sorting
    if (window.secData.resultsTable && window.secData.resultsTable.results) {
        const resultsMap = {};
        window.secData.resultsTable.results.forEach(r => {
            resultsMap[r.unified_key_metadata] = r;
        });

        // Create sorted array
        const samplesWithKeys = unifiedKeys.map(key => ({
            unified_key_metadata: key,
            sample_name: resultsMap[key]?.sample_name || ''
        }));

        sortSamplesByName(samplesWithKeys);
        unifiedKeys = samplesWithKeys.map(s => s.unified_key_metadata);
    }

    const numSamples = unifiedKeys.length;

    if (numSamples === 0) {
        console.warn('[Plot Manager] No samples to plot');
        return;
    }

    console.log(`[Plot Manager] Creating ${numSamples} subplots for ${channels.length} channels`);

    // Create subplot index mapping
    const subplotMap = {};
    unifiedKeys.forEach((key, idx) => {
        subplotMap[key] = idx + 1;
    });

    // ============================================================
    // STEP 1: Build all data traces first
    // ============================================================
    const allTraces = [];
    const cols = 2;  // 2 columns of subplots
    const rows = Math.ceil(numSamples / cols);

    console.log(`[Plot Manager] 🔨 STEP 1: Building data traces for ${numSamples} samples...`);

    // For each sample, create traces for selected channels
    unifiedKeys.forEach((unifiedKey, sampleIdx) => {
        const subplotNum = sampleIdx + 1;

        // Add traces for each channel for this specific sample
        channels.forEach(channel => {
            const channelKey = `${channel}Traces`;
            const traces = window.secData[channelKey] || [];

            // Find trace by unified_key_metadata
            const trace = traces.find(t =>
                t.customdata && t.customdata[0] && t.customdata[0].unified_key_metadata === unifiedKey
            );

            if (trace) {
                // Deep copy to avoid modifying original trace
                const subplotTrace = JSON.parse(JSON.stringify(trace));

                // Apply user-selected line styling
                if (subplotTrace.line) {
                    subplotTrace.line = {
                        ...subplotTrace.line,
                        color: subplotColor,
                        width: lineWidth
                    };
                }

                // Assign to correct subplot axes
                const xaxis = subplotNum === 1 ? 'x' : `x${subplotNum}`;
                const yaxis = subplotNum === 1 ? 'y' : `y${subplotNum}`;

                subplotTrace.xaxis = xaxis;
                subplotTrace.yaxis = yaxis;

                // For pressure channel, use secondary y-axis in each subplot
                if (channel === 'pressure') {
                    subplotTrace.yaxis = subplotNum === 1 ? 'y2' : `y${subplotNum * 2}`;
                }

                // Mark as data trace (not a fill trace for shading)
                subplotTrace.isDataTrace = true;

                allTraces.push(subplotTrace);
            }
        });
    });

    // Build layout with subplot axes
    const layout = {
        title: {
            text: 'SEC Chromatography Results (Subplots)',
            font: {size: 20, color: '#0056b3'}
        },
        plot_bgcolor: 'white',
        paper_bgcolor: 'white',
        hovermode: 'closest',
        height: Math.max(700, rows * 350),
        margin: {l: 60, r: 60, t: 80, b: 60},
        showlegend: false,  // Hide legend in subplot mode
        grid: {rows: rows, columns: cols, pattern: 'independent'}
    };

    // Add axis configs for each subplot
    const hasPressure = channels.includes('pressure');

    for (let i = 1; i <= numSamples; i++) {
        const xaxis = i === 1 ? 'xaxis' : `xaxis${i}`;
        const yaxis = i === 1 ? 'yaxis' : `yaxis${i}`;

        layout[xaxis] = {
            title: 'RT (min)',
            gridcolor: '#e3e6ea',
            showline: true,
            linewidth: 1,
            linecolor: '#343a40'
        };

        layout[yaxis] = {
            title: 'UV (mAU)',
            gridcolor: '#e3e6ea',
            showline: true,
            linewidth: 1,
            linecolor: '#343a40'
        };

        // Add secondary y-axis for pressure if needed
        if (hasPressure) {
            const yaxis2 = i === 1 ? 'yaxis2' : `yaxis${i * 2}`;
            layout[yaxis2] = {
                title: 'Pressure (MPa)',
                gridcolor: '#e3e6ea',
                showline: true,
                linewidth: 1,
                linecolor: '#343a40',
                overlaying: yaxis.replace('axis', ''),
                side: 'right'
            };
        }
    }

    // Add sample names as subplot titles (always show)
    layout.annotations = [];

    // Create a map of unified_key_metadata to sample_name from samples metadata
    const sampleMap = {};
    if (window.secData.samples && window.secData.samples.length > 0) {
        window.secData.samples.forEach(s => {
            sampleMap[s.unified_key_metadata] = s.sample_name || `Sample ${s.unified_key_metadata}`;
        });
    }

    // Add titles for each subplot
    unifiedKeys.forEach((unifiedKey, sampleIdx) => {
        const subplotNum = sampleIdx + 1;
        const xRef = subplotNum === 1 ? 'x' : `x${subplotNum}`;
        const yRef = subplotNum === 1 ? 'y' : `y${subplotNum}`;

        const sampleName = sampleMap[unifiedKey] || `Sample ${unifiedKey}`;

        layout.annotations.push({
            text: `<b>${sampleName}</b>`,
            xref: xRef + ' domain',
            yref: yRef + ' domain',
            x: 0.5,
            y: 1.05,
            xanchor: 'center',
            yanchor: 'bottom',
            showarrow: false,
            font: {
                size: 14,
                color: '#343a40',
                family: 'Arial, sans-serif'
            }
        });
    });

    console.log(`[Plot Manager] Added ${layout.annotations.length} subplot titles`);

    // Add region shading as filled traces under the curve
    const showShading = document.getElementById('show-shading')?.checked || false;
    const showDroplines = document.getElementById('show-droplines')?.checked || false;
    const lowMwCutoff = parseFloat(document.getElementById('low-mw-cutoff')?.value) || 12;

    if (showShading && window.secData.loadingStates.results && window.secData.resultsTable) {
        const results = window.secData.resultsTable.results || [];
        console.log(`[Plot Manager] 🎨 Shading enabled for ${results.length} results`);
        console.log(`[Plot Manager] 🎨 Current allTraces.length BEFORE shading: ${allTraces.length}`);

        // Create a map of unified_key_metadata to result for quick lookup
        const resultsMap = {};
        results.forEach(r => {
            resultsMap[r.unified_key_metadata] = r;
        });

        // Create filled area traces for each region, using the sorted unifiedKeys array
        unifiedKeys.forEach((unifiedKey, sampleIdx) => {
            const result = resultsMap[unifiedKey];
            if (!result) {
                console.warn(`  [WARN] No result found for unified_key_metadata ${unifiedKey}`);
                return;
            }

            const subplotNum = sampleIdx + 1;
            const xaxis = subplotNum === 1 ? 'x' : `x${subplotNum}`;
            const yaxis = subplotNum === 1 ? 'y' : `y${subplotNum}`;

            const mainStart = result.main_peak_start;
            const mainEnd = result.main_peak_end;

            console.log(`  [DEBUG] Sample ${sampleIdx} (${result.sample_name}, unified_key_metadata=${unifiedKey}): main_peak_start=${mainStart}, main_peak_end=${mainEnd}`);
            if (!mainStart || !mainEnd) {
                console.warn(`  [WARN] Sample ${result.sample_name} has missing peak boundaries - shading will be skipped!`);
            }
            if (mainStart && mainEnd) {
                // Find the original DATA trace for this sample (not fill traces)
                // Look for trace matching this subplot's axes AND marked as data trace
                const originalTrace = allTraces.find(t => {
                    const traceXAxis = t.xaxis || 'x';
                    const traceYAxis = t.yaxis || 'y';
                    return t.isDataTrace && traceXAxis === xaxis && traceYAxis === yaxis;
                });

                console.log(`  [DEBUG] Looking for DATA trace with xaxis=${xaxis}, yaxis=${yaxis}. Found:`, !!originalTrace);

                if (originalTrace && originalTrace.x && originalTrace.y) {
                    // Check if peaks exist for each region
                    const peaks = result.peaks || [];
                    const hmwPeaks = peaks.filter(p => p.peak_retention_time < mainStart);
                    const lmwPeaks = peaks.filter(p => p.peak_retention_time > mainEnd && p.peak_retention_time <= lowMwCutoff);

                    // HMW region - Red fill (only if HMW peak detected)
                    // Use first peak_start_time to last peak_end_time for HMW peaks
                    if (hmwPeaks.length > 0) {
                        const hmwStart = Math.min(...hmwPeaks.map(p => p.peak_start_time));
                        const hmwEnd = Math.max(...hmwPeaks.map(p => p.peak_end_time));
                        const hmwIndices = originalTrace.x.map((x, i) => (x >= hmwStart && x <= hmwEnd) ? i : -1).filter(i => i >= 0);
                        if (hmwIndices.length > 0) {
                            allTraces.push({
                                x: hmwIndices.map(i => originalTrace.x[i]),
                                y: hmwIndices.map(i => originalTrace.y[i]),
                                fill: 'tozeroy',
                                type: 'scatter',
                                mode: 'none',
                                fillcolor: 'rgba(220, 53, 69, 0.2)',
                                showlegend: false,
                                xaxis: xaxis,
                                yaxis: yaxis,
                                hoverinfo: 'skip'
                            });
                        }
                    }

                    // Monomer region (mainStart to mainEnd) - Green fill
                    const monomerIndices = originalTrace.x.map((x, i) => (x >= mainStart && x <= mainEnd) ? i : -1).filter(i => i >= 0);
                    if (monomerIndices.length > 0) {
                        allTraces.push({
                            x: monomerIndices.map(i => originalTrace.x[i]),
                            y: monomerIndices.map(i => originalTrace.y[i]),
                            fill: 'tozeroy',
                            type: 'scatter',
                            mode: 'none',
                            fillcolor: 'rgba(40, 167, 69, 0.2)',
                            showlegend: false,
                            xaxis: xaxis,
                            yaxis: yaxis,
                            hoverinfo: 'skip'
                        });
                    }

                    // LMW region - Blue fill (only if LMW peak detected)
                    // Use first peak_start_time to last peak_end_time for LMW peaks
                    if (lmwPeaks.length > 0) {
                        const lmwStart = Math.min(...lmwPeaks.map(p => p.peak_start_time));
                        const lmwEnd = Math.max(...lmwPeaks.map(p => p.peak_end_time));
                        const lmwIndices = originalTrace.x.map((x, i) => (x >= lmwStart && x <= lmwEnd) ? i : -1).filter(i => i >= 0);
                        if (lmwIndices.length > 0) {
                            allTraces.push({
                                x: lmwIndices.map(i => originalTrace.x[i]),
                                y: lmwIndices.map(i => originalTrace.y[i]),
                                fill: 'tozeroy',
                                type: 'scatter',
                                mode: 'none',
                                fillcolor: 'rgba(0, 123, 255, 0.2)',
                                showlegend: false,
                                xaxis: xaxis,
                                yaxis: yaxis,
                                hoverinfo: 'skip'
                            });
                        }
                    }
                }
            }
        });

        console.log(`[Plot Manager] Added filled area traces for region shading`);
    }

    // Add baseline visualization if enabled (only in manual mode)
    const showBaseline = document.getElementById('show-baseline')?.checked || false;
    const integrationMode = document.querySelector('input[name="integration-mode"]:checked')?.value;
    if (showBaseline && integrationMode === 'manual' && window.secData.peakData) {
        console.log(`[Plot Manager] Adding baseline visualization...`);

        // Add baseline for each sample
        unifiedKeys.forEach((unifiedKey, sampleIdx) => {
            const peaks = window.secData.peakData[unifiedKey];
            if (!peaks || peaks.length === 0) return;

            // Get the first peak to extract baseline parameters
            // (All peaks for a sample should have same baseline method/params)
            const firstPeak = peaks[0];
            if (!firstPeak.baseline || !firstPeak.baseline_method) return;

            // Find the data trace for this sample to get time range
            const subplotNum = sampleIdx + 1;
            const xRef = subplotNum === 1 ? 'x' : `x${subplotNum}`;
            const yRef = subplotNum === 1 ? 'y' : `y${subplotNum}`;

            const dataTrace = allTraces.find(t => {
                const traceXAxis = t.xaxis || 'x';
                const traceYAxis = t.yaxis || 'y';
                return t.isDataTrace && traceXAxis === xRef && traceYAxis === yRef;
            });

            if (!dataTrace || !dataTrace.x || !dataTrace.y) return;

            // Reconstruct baseline based on method
            const baselineX = [];
            const baselineY = [];

            if (firstPeak.baseline_method === 'minimum') {
                // Simple flat baseline
                baselineX.push(dataTrace.x[0], dataTrace.x[dataTrace.x.length - 1]);
                baselineY.push(firstPeak.baseline, firstPeak.baseline);

            } else if (firstPeak.baseline_method === 'linear') {
                // Linear baseline - need to calculate from peak data
                // The baseline value stored is the intercept at the start of the peak region
                // For full trace visualization, we'll draw a simple line from first to last peak boundaries
                const firstPeakStart = Math.min(...peaks.map(p => p.peak_start_time));
                const lastPeakEnd = Math.max(...peaks.map(p => p.peak_end_time));

                // Find baseline values at start and end
                // Approximate using stored baseline as the minimum value
                const startIdx = dataTrace.x.findIndex(x => x >= firstPeakStart);
                const endIdx = dataTrace.x.findIndex(x => x >= lastPeakEnd);

                if (startIdx >= 0 && endIdx >= 0) {
                    baselineX.push(dataTrace.x[startIdx], dataTrace.x[endIdx]);
                    baselineY.push(firstPeak.baseline, firstPeak.baseline);
                }

            } else {
                // For polynomial or unknown methods, just show flat baseline
                baselineX.push(dataTrace.x[0], dataTrace.x[dataTrace.x.length - 1]);
                baselineY.push(firstPeak.baseline, firstPeak.baseline);
            }

            if (baselineX.length > 0) {
                allTraces.push({
                    x: baselineX,
                    y: baselineY,
                    mode: 'lines',
                    line: {
                        color: 'red',
                        width: 1,
                        dash: 'dash'
                    },
                    name: 'Baseline',
                    xaxis: xRef,
                    yaxis: yRef,
                    showlegend: false,
                    hoverinfo: 'text',
                    text: baselineY.map(y => `Baseline: ${y.toFixed(2)} mAU`)
                });
            }
        });

        console.log(`[Plot Manager] Added baseline visualization`);
    }

    // Add peak labels if enabled
    const showPeakLabels = document.getElementById('show-peak-labels')?.checked || false;
    if (showPeakLabels && window.secData.loadingStates.results && window.secData.resultsTable) {
        const results = window.secData.resultsTable.results || [];

        // Get label options
        const showRT = document.getElementById('label-show-rt')?.checked !== false; // Default true
        const showPercent = document.getElementById('label-show-percent')?.checked !== false; // Default true

        // Helper function to build peak label text - simplified to show only peak name
        function buildPeakLabel(peakName, rt, percent) {
            // Just return the peak name - RT and percent will be in the table
            return peakName;
        }

        // Create a map of unified_key_metadata to result for quick lookup
        const resultsMap = {};
        results.forEach(r => {
            resultsMap[r.unified_key_metadata] = r;
        });

        // Add peak labels and percentage table for each subplot
        unifiedKeys.forEach((unifiedKey, sampleIdx) => {
            const result = resultsMap[unifiedKey];
            if (!result || !result.main_peak_start || !result.main_peak_end) return;

            const subplotNum = sampleIdx + 1;
            const xRef = subplotNum === 1 ? 'x' : `x${subplotNum}`;
            const yRef = subplotNum === 1 ? 'y' : `y${subplotNum}`;

            // Get peak retention times
            const peaks = result.peaks || [];
            const lowMwCutoff = parseFloat(document.getElementById('low-mw-cutoff')?.value) || 12;
            const hmwPeaks = peaks.filter(p => p.peak_retention_time < result.main_peak_start);
            const hmwPeak = hmwPeaks.length > 0 ? hmwPeaks.reduce((max, p) => p.height > max.height ? p : max) : null;
            const lmwPeaks = peaks.filter(p => p.peak_retention_time > result.main_peak_end && p.peak_retention_time <= lowMwCutoff);
            const lmwPeak = lmwPeaks.length > 0 ? lmwPeaks.reduce((max, p) => p.height > max.height ? p : max) : null;

            // Get user-selected colors for peak labels
            const hmwColor = document.getElementById('hmw-shading-color')?.value || '#dc3545';
            const mainColor = document.getElementById('main-shading-color')?.value || '#198754';
            const lmwColor = document.getElementById('lmw-shading-color')?.value || '#0d6efd';

            // Add percentage table in top-left corner with RT information
            const tableText = [
                `HMW: ${result.hmw_percent.toFixed(1)}%`,
                `RT: ${hmwPeak ? hmwPeak.peak_retention_time.toFixed(2) + ' min' : 'N/A'}`,
                `Main: ${result.main_percent.toFixed(1)}%`,
                `RT: ${result.main_peak_rt.toFixed(2)} min`,
                `LMW: ${result.lmw_percent.toFixed(1)}%`,
                `RT: ${lmwPeak ? lmwPeak.peak_retention_time.toFixed(2) + ' min' : 'N/A'}`
            ].join('<br>');

            layout.annotations.push({
                text: `<b>${tableText}</b>`,
                xref: xRef + ' domain',
                yref: yRef + ' domain',
                x: 0.02,  // 2% from left edge
                y: 0.98,  // 2% from top edge
                xanchor: 'left',
                yanchor: 'top',
                showarrow: false,
                font: {
                    size: 10,
                    family: 'monospace',
                    color: '#333'
                },
                bgcolor: 'rgba(255, 255, 255, 0.85)',
                bordercolor: '#ccc',
                borderwidth: 1,
                borderpad: 4
            });

            // Find the DATA trace for this subplot to get Y data (not fill traces)
            const originalTrace = allTraces.find(t => {
                const traceXAxis = t.xaxis || 'x';
                const traceYAxis = t.yaxis || 'y';
                return t.isDataTrace && traceXAxis === xRef && traceYAxis === yRef;
            });

            if (!originalTrace || !originalTrace.y) {
                console.log(`  [DEBUG] Could not find DATA trace for subplot ${subplotNum} (xRef=${xRef}, yRef=${yRef})`);
                return;
            }

            // Find the maximum Y value in the trace data for offset calculation
            const maxY = Math.max(...originalTrace.y);
            const yOffsetPercent = 0.02;  // 2% offset from peak height

            // Add vertical peak labels at the actual peak retention times for each region
            // (peaks, hmwPeaks, lmwPeaks already declared above for the table)

            // Find HMW peak (highest peak before main peak start)
            if (hmwPeaks.length > 0) {
                const hmwPeak = hmwPeaks.reduce((max, p) => p.height > max.height ? p : max);

                // Find Y value at this retention time from the trace data
                const rtIndex = originalTrace.x.findIndex(x => Math.abs(x - hmwPeak.peak_retention_time) < 0.01);
                const peakY = rtIndex >= 0 ? originalTrace.y[rtIndex] : maxY;
                const yPos = peakY + (maxY * yOffsetPercent);

                layout.annotations.push({
                    text: buildPeakLabel('HMW', hmwPeak.peak_retention_time, result.hmw_percent),
                    x: hmwPeak.peak_retention_time,
                    y: yPos,
                    xref: xRef,
                    yref: yRef,
                    xanchor: 'center',
                    yanchor: 'bottom',
                    showarrow: false,
                    font: { size: 9, color: hmwColor },
                    textangle: -90,
                    bgcolor: 'rgba(255, 255, 255, 0.7)',
                    borderpad: 2
                });
            }

            // Monomer label at main peak RT
            // Find the main peak from peaks array
            const mainPeak = peaks.find(p =>
                p.peak_retention_time >= result.main_peak_start &&
                p.peak_retention_time <= result.main_peak_end
            );
            if (mainPeak) {
                // Find Y value at this retention time from the trace data
                const rtIndex = originalTrace.x.findIndex(x => Math.abs(x - result.main_peak_rt) < 0.01);
                const peakY = rtIndex >= 0 ? originalTrace.y[rtIndex] : maxY;
                const yPos = peakY + (maxY * yOffsetPercent);

                layout.annotations.push({
                    text: buildPeakLabel('Monomer', result.main_peak_rt, result.main_percent),
                    x: result.main_peak_rt,
                    y: yPos,
                    xref: xRef,
                    yref: yRef,
                    xanchor: 'center',
                    yanchor: 'bottom',
                    showarrow: false,
                    font: { size: 9, color: mainColor },
                    textangle: -90,
                    bgcolor: 'rgba(255, 255, 255, 0.7)',
                    borderpad: 2
                });
            }

            // Find LMW peak (highest peak after main peak end, before cutoff)
            // (lmwPeaks already declared above for the table)
            if (lmwPeaks.length > 0) {
                const lmwPeak = lmwPeaks.reduce((max, p) => p.height > max.height ? p : max);

                // Find Y value at this retention time from the trace data
                const rtIndex = originalTrace.x.findIndex(x => Math.abs(x - lmwPeak.peak_retention_time) < 0.01);
                const peakY = rtIndex >= 0 ? originalTrace.y[rtIndex] : maxY;
                const yPos = peakY + (maxY * yOffsetPercent);

                layout.annotations.push({
                    text: buildPeakLabel('LMW', lmwPeak.peak_retention_time, result.lmw_percent),
                    x: lmwPeak.peak_retention_time,
                    y: yPos,
                    xref: xRef,
                    yref: yRef,
                    xanchor: 'center',
                    yanchor: 'bottom',
                    showarrow: false,
                    font: { size: 9, color: lmwColor },
                    textangle: -90,
                    bgcolor: 'rgba(255, 255, 255, 0.7)',
                    borderpad: 2
                });
            }
        });

        console.log(`[Plot Manager] Added peak labels and percentage tables`);
    }

    // Add droplines if enabled
    if (showDroplines && window.secData.loadingStates.results && window.secData.resultsTable) {
        layout.shapes = [];
        const results = window.secData.resultsTable.results || [];

        // Create a map of unified_key_metadata to result for quick lookup
        const resultsMap = {};
        results.forEach(r => {
            resultsMap[r.unified_key_metadata] = r;
        });

        // Create droplines for each sample, using the sorted unifiedKeys array
        unifiedKeys.forEach((unifiedKey, sampleIdx) => {
            const result = resultsMap[unifiedKey];
            if (!result) return;

            const subplotNum = sampleIdx + 1;
            const yRef = subplotNum === 1 ? 'y' : `y${subplotNum}`;
            const xRef = subplotNum === 1 ? 'x' : `x${subplotNum}`;

            const mainStart = result.main_peak_start;
            const mainEnd = result.main_peak_end;

            if (mainStart && mainEnd) {
                const yTop = 1; // Domain coordinates

                // Dropline at main peak start (HMW/Monomer boundary)
                layout.shapes.push({
                    type: 'line',
                    xref: xRef,
                    yref: yRef + ' domain',  // Domain coordinates
                    x0: mainStart,
                    x1: mainStart,
                    y0: 0,
                    y1: yTop,
                    line: {
                        color: 'rgba(220, 53, 69, 0.8)',
                        width: 2,
                        dash: 'dash'
                    },
                    layer: 'above'
                });

                // Dropline at main peak end (Monomer/LMW boundary)
                layout.shapes.push({
                    type: 'line',
                    xref: xRef,
                    yref: yRef + ' domain',  // Domain coordinates
                    x0: mainEnd,
                    x1: mainEnd,
                    y0: 0,
                    y1: yTop,
                    line: {
                        color: 'rgba(40, 167, 69, 0.8)',
                        width: 2,
                        dash: 'dash'
                    },
                    layer: 'above'
                });

                // Dropline at low MW cutoff (end of analysis)
                layout.shapes.push({
                    type: 'line',
                    xref: xRef,
                    yref: yRef + ' domain',  // Domain coordinates
                    x0: lowMwCutoff,
                    x1: lowMwCutoff,
                    y0: 0,
                    y1: yTop,
                    line: {
                        color: 'rgba(0, 123, 255, 0.8)',
                        width: 2,
                        dash: 'dash'
                    },
                    layer: 'above'
                });
            }
        });

        console.log(`[Plot Manager] Added ${layout.shapes.length} droplines`);
    }

    console.log(`[Plot Manager] Rendering ${allTraces.length} traces across ${numSamples} subplots`);
    console.log(`[Plot Manager] First few traces:`, allTraces.slice(0, 3).map(t => ({
        name: t.name,
        xaxis: t.xaxis || 'x',
        yaxis: t.yaxis || 'y',
        mode: t.mode,
        fill: t.fill,
        dataPoints: t.x?.length || 0
    })));

    // Render with Plotly
    Plotly.newPlot(plotDiv, allTraces, layout, {
        responsive: true,
        displayModeBar: true,
        displaylogo: false,
        modeBarButtonsToRemove: ['sendDataToCloud', 'lasso2d', 'select2d']
    });

    console.log('[Plot Manager] ✓ Subplots rendered successfully');
}

/**
 * Render plots in group subplot mode (each group gets one subplot, excluding Standards/Blanks)
 */
function renderGroupedPlots() {
    console.log('[Plot Manager] 📊 Creating vertically stacked group plots...');

    const plotContainer = document.getElementById('plotly-chart');
    if (!plotContainer) {
        console.error('[Plot Manager] Plot container not found');
        return;
    }

    // Get selected channel
    const selectedChannel = document.querySelector('input[name="display-channel"]:checked')?.value || 'uv280';

    // Get line styling settings
    const lineWidth = parseFloat(document.getElementById('line-width')?.value) || 1.5;

    // Check if we should include excluded groups
    const includeExcluded = document.getElementById('include-excluded-groups')?.checked || false;

    // Get groups
    if (!window.secData.groups || !window.secData.groupColors) {
        console.error('[Plot Manager] No group data available');
        return;
    }

    // Filter groups based on user preference
    const groupsToPlot = {};
    for (const [groupName, samples] of Object.entries(window.secData.groups)) {
        const groupLower = groupName.toLowerCase();
        const isExcluded = groupLower.includes('std') || groupLower.includes('standard') || groupLower.includes('blank');

        if (includeExcluded || !isExcluded) {
            groupsToPlot[groupName] = samples;
        }
    }

    const groupNames = Object.keys(groupsToPlot);
    if (groupNames.length === 0) {
        console.warn('[Plot Manager] No groups to plot after filtering');
        return;
    }

    console.log(`[Plot Manager] Creating ${groupNames.length} vertically stacked plots for channel: ${selectedChannel}`);

    // Clear existing content
    plotContainer.innerHTML = '';

    // Plotly default color palette
    const colorPalette = [
        '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
        '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf'
    ];

    // Track global sample index for color assignment
    let globalSampleIndex = 0;

    // Create a plot for each group
    groupNames.forEach((groupName, groupIdx) => {
        const samples = groupsToPlot[groupName];

        // Create a div for this group's plot
        const plotDiv = document.createElement('div');
        plotDiv.id = `group-plot-${groupIdx}`;
        plotDiv.style.width = '100%';
        plotDiv.style.marginBottom = '30px';
        plotContainer.appendChild(plotDiv);

        // Get traces for this channel
        const channelKey = `${selectedChannel}Traces`;
        const traces = window.secData[channelKey] || [];

        // Collect traces for this group
        const groupTraces = [];
        samples.forEach((sample) => {
            const trace = traces.find(t =>
                t.customdata && t.customdata[0] && t.customdata[0].unified_key_metadata === sample.unified_key_metadata
            );

            if (trace) {
                // Deep copy to avoid modifying original trace
                const plotTrace = JSON.parse(JSON.stringify(trace));

                // Assign unique color from palette (cycle if more traces than colors)
                const traceColor = colorPalette[globalSampleIndex % colorPalette.length];
                globalSampleIndex++;

                if (plotTrace.line) {
                    plotTrace.line = {
                        ...plotTrace.line,
                        color: traceColor,
                        width: lineWidth
                    };
                } else {
                    plotTrace.line = {
                        color: traceColor,
                        width: lineWidth
                    };
                }

                // Make sure trace name is visible
                plotTrace.name = plotTrace.name || sample.sample_name;
                plotTrace.showlegend = true;

                groupTraces.push(plotTrace);
            }
        });

        if (groupTraces.length === 0) {
            console.warn(`[Plot Manager] No traces found for group: ${groupName}`);
            plotDiv.innerHTML = `<div class="alert alert-warning">No data for group: ${groupName}</div>`;
            return;
        }

        // Create layout for this plot
        const layout = {
            title: {
                text: `${groupName} (${groupTraces.length} samples)`,
                font: { size: 16, color: '#343a40', family: 'Arial, sans-serif' }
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
                title: selectedChannel === 'pressure' ? 'Pressure (bar)' : 'Absorbance (mAU)',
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
            margin: { l: 60, r: 150, t: 60, b: 50 },
            paper_bgcolor: 'white',
            plot_bgcolor: 'white',
            height: 400
        };

        // Render the plot
        Plotly.newPlot(plotDiv, groupTraces, layout, {
            responsive: true,
            displayModeBar: true,
            displaylogo: false,
            modeBarButtonsToRemove: ['sendDataToCloud', 'lasso2d', 'select2d']
        });

        console.log(`[Plot Manager] ✓ Created plot for group "${groupName}" with ${groupTraces.length} traces`);
    });

    console.log('[Plot Manager] ✓ All group plots rendered successfully');
}

/**
 * Render Individual Plot Mode - single full-size plot for one sample
 * @param {number} sampleIndex - Index of sample to render
 */
function renderIndividualPlot(sampleIndex) {
    console.log(`[Plot Manager] Rendering individual plot for sample index ${sampleIndex}`);

    if (!window.secData || !window.secData.samples || window.secData.samples.length === 0) {
        console.error('[Plot Manager] No samples loaded');
        return;
    }

    // Validate sample index
    if (sampleIndex < 0 || sampleIndex >= window.secData.samples.length) {
        console.error(`[Plot Manager] Invalid sample index: ${sampleIndex}`);
        return;
    }

    const sample = window.secData.samples[sampleIndex];
    const unifiedKey = sample.unified_key_metadata;

    console.log(`[Plot Manager] Rendering sample: ${sample.sample_name} (${unifiedKey})`);

    // Update sample counter
    updateSampleCounter(sampleIndex);

    // Load sample-specific settings
    if (window.loadSampleSettings) {
        window.loadSampleSettings(unifiedKey);
    }

    // Get current settings
    const currentSettings = window.secData.currentSettings || {};
    const showShading = currentSettings.showShading !== false;
    const showPeakLabels = currentSettings.showPeakLabels !== false;
    const showDroplines = currentSettings.showDroplines !== false;

    // Find the trace for this sample
    const trace = window.secData.uv280Traces.find(t =>
        t.customdata && t.customdata[0].unified_key_metadata === unifiedKey
    );

    if (!trace) {
        console.error(`[Plot Manager] No trace found for sample ${unifiedKey}`);
        return;
    }

    // Get analysis results for this sample
    const result = window.secData.resultsTable?.results?.find(r =>
        r.unified_key_metadata === unifiedKey
    );

    // Get subplot color from user settings
    const subplotColor = document.getElementById('subplot-color')?.value || '#000000';

    // Create plot data array with user's color setting
    const plotData = [{
        ...trace,
        line: {
            ...trace.line,
            color: subplotColor,
            width: currentSettings.lineWidth || 1.5
        },
        xaxis: 'x',
        yaxis: 'y',
        isDataTrace: true
    }];

    // Add region shading if enabled
    if (showShading && result) {
        const annotations = [];
        const shapes = [];

        // Check if peaks exist for each region
        const peaks = result.peaks || [];
        const hmwPeaks = peaks.filter(p => p.peak_retention_time < result.main_peak_start);
        const lowMwCutoff = currentSettings.lowMwCutoff || 12;
        const lmwPeaks = peaks.filter(p => p.peak_retention_time > result.main_peak_end && p.peak_retention_time <= lowMwCutoff);

        // Add HMW shading (only if HMW peak detected)
        // Use first peak_start_time to last peak_end_time for HMW peaks
        if (result.main_peak_start && hmwPeaks.length > 0) {
            const hmwStart = Math.min(...hmwPeaks.map(p => p.peak_start_time));
            const hmwEnd = Math.max(...hmwPeaks.map(p => p.peak_end_time));
            const hmwIndices = [];
            for (let i = 0; i < trace.x.length; i++) {
                if (trace.x[i] >= hmwStart && trace.x[i] <= hmwEnd) {
                    hmwIndices.push(i);
                }
            }
            if (hmwIndices.length > 0) {
                plotData.push({
                    x: hmwIndices.map(i => trace.x[i]),
                    y: hmwIndices.map(i => trace.y[i]),
                    fill: 'tozeroy',
                    fillcolor: 'rgba(220, 53, 69, 0.2)',
                    line: { width: 0 },
                    showlegend: false,
                    hoverinfo: 'skip',
                    xaxis: 'x',
                    yaxis: 'y'
                });
            }
        }

        // Add Main Peak shading
        if (result.main_peak_start && result.main_peak_end) {
            const mainIndices = [];
            for (let i = 0; i < trace.x.length; i++) {
                if (trace.x[i] >= result.main_peak_start && trace.x[i] <= result.main_peak_end) {
                    mainIndices.push(i);
                }
            }
            if (mainIndices.length > 0) {
                plotData.push({
                    x: mainIndices.map(i => trace.x[i]),
                    y: mainIndices.map(i => trace.y[i]),
                    fill: 'tozeroy',
                    fillcolor: 'rgba(25, 135, 84, 0.2)',
                    line: { width: 0 },
                    showlegend: false,
                    hoverinfo: 'skip',
                    xaxis: 'x',
                    yaxis: 'y'
                });
            }
        }

        // Add LMW shading (only if LMW peak detected)
        // Use first peak_start_time to last peak_end_time for LMW peaks
        if (result.main_peak_end && lmwPeaks.length > 0) {
            const lmwStart = Math.min(...lmwPeaks.map(p => p.peak_start_time));
            const lmwEnd = Math.max(...lmwPeaks.map(p => p.peak_end_time));
            const lmwIndices = [];
            for (let i = 0; i < trace.x.length; i++) {
                if (trace.x[i] >= lmwStart && trace.x[i] <= lmwEnd) {
                    lmwIndices.push(i);
                }
            }
            if (lmwIndices.length > 0) {
                plotData.push({
                    x: lmwIndices.map(i => trace.x[i]),
                    y: lmwIndices.map(i => trace.y[i]),
                    fill: 'tozeroy',
                    fillcolor: 'rgba(13, 110, 253, 0.2)',
                    line: { width: 0 },
                    showlegend: false,
                    hoverinfo: 'skip',
                    xaxis: 'x',
                    yaxis: 'y'
                });
            }
        }
    }

    // Add baseline visualization if enabled (only in manual mode)
    const showBaseline = document.getElementById('show-baseline')?.checked || false;
    const integrationMode = document.querySelector('input[name="integration-mode"]:checked')?.value;
    if (showBaseline && integrationMode === 'manual' && window.secData.peakData) {
        const peaks = window.secData.peakData[unifiedKey];
        if (peaks && peaks.length > 0) {
            const firstPeak = peaks[0];
            if (firstPeak.baseline && firstPeak.baseline_method) {
                const baselineX = [];
                const baselineY = [];

                if (firstPeak.baseline_method === 'minimum') {
                    baselineX.push(trace.x[0], trace.x[trace.x.length - 1]);
                    baselineY.push(firstPeak.baseline, firstPeak.baseline);
                } else if (firstPeak.baseline_method === 'linear') {
                    const firstPeakStart = Math.min(...peaks.map(p => p.peak_start_time));
                    const lastPeakEnd = Math.max(...peaks.map(p => p.peak_end_time));
                    const startIdx = trace.x.findIndex(x => x >= firstPeakStart);
                    const endIdx = trace.x.findIndex(x => x >= lastPeakEnd);
                    if (startIdx >= 0 && endIdx >= 0) {
                        baselineX.push(trace.x[startIdx], trace.x[endIdx]);
                        baselineY.push(firstPeak.baseline, firstPeak.baseline);
                    }
                } else {
                    baselineX.push(trace.x[0], trace.x[trace.x.length - 1]);
                    baselineY.push(firstPeak.baseline, firstPeak.baseline);
                }

                if (baselineX.length > 0) {
                    plotData.push({
                        x: baselineX,
                        y: baselineY,
                        mode: 'lines',
                        line: { color: 'red', width: 1, dash: 'dash' },
                        name: 'Baseline',
                        showlegend: false,
                        hoverinfo: 'text',
                        text: baselineY.map(y => `Baseline: ${y.toFixed(2)} mAU`)
                    });
                }
            }
        }
    }

    // Create layout
    const layout = {
        title: {
            text: `SEC Chromatogram - ${sample.sample_name}`,
            font: { size: 16, weight: 'bold' }
        },
        xaxis: {
            title: 'Retention Time (min)',
            showgrid: true,
            gridcolor: '#e9ecef',
            zeroline: false,
            showline: true,
            linewidth: 1,
            linecolor: '#343a40'
        },
        yaxis: {
            title: 'UV280 (mAU)',
            showgrid: true,
            gridcolor: '#e9ecef',
            zeroline: false,
            showline: true,
            linewidth: 1,
            linecolor: '#343a40'
        },
        showlegend: false,
        hovermode: 'closest',
        margin: { l: 60, r: 40, t: 80, b: 50 },
        paper_bgcolor: 'white',
        plot_bgcolor: 'white',
        height: 600,
        annotations: []
    };

    // Add peak labels if enabled
    if (showPeakLabels && result) {
        // Get label options
        const showRT = document.getElementById('label-show-rt')?.checked !== false;
        const showPercent = document.getElementById('label-show-percent')?.checked !== false;

        // Helper function to build peak label text - simplified to show only peak name
        function buildPeakLabel(peakName, rt, percent) {
            // Just return the peak name - RT and percent will be in the table
            return peakName;
        }

        // Get peak retention times
        const peaks = result.peaks || [];
        const lowMwCutoff = currentSettings.lowMwCutoff || 12;
        const hmwPeaks = peaks.filter(p => p.peak_retention_time < result.main_peak_start);
        const hmwPeak = hmwPeaks.length > 0 ? hmwPeaks.reduce((max, p) => p.height > max.height ? p : max) : null;
        const lmwPeaks = peaks.filter(p => p.peak_retention_time > result.main_peak_end && p.peak_retention_time <= lowMwCutoff);
        const lmwPeak = lmwPeaks.length > 0 ? lmwPeaks.reduce((max, p) => p.height > max.height ? p : max) : null;

        // Get user-selected colors for peak labels
        const hmwColor = document.getElementById('hmw-shading-color')?.value || '#dc3545';
        const mainColor = document.getElementById('main-shading-color')?.value || '#198754';
        const lmwColor = document.getElementById('lmw-shading-color')?.value || '#0d6efd';

        // Add percentage table in top-left corner with RT information
        const tableText = [
            `HMW: ${result.hmw_percent.toFixed(1)}%`,
            `RT: ${hmwPeak ? hmwPeak.peak_retention_time.toFixed(2) + ' min' : 'N/A'}`,
            `Main: ${result.main_percent.toFixed(1)}%`,
            `RT: ${result.main_peak_rt.toFixed(2)} min`,
            `LMW: ${result.lmw_percent.toFixed(1)}%`,
            `RT: ${lmwPeak ? lmwPeak.peak_retention_time.toFixed(2) + ' min' : 'N/A'}`
        ].join('<br>');

        layout.annotations.push({
            text: `<b>${tableText}</b>`,
            xref: 'paper',
            yref: 'paper',
            x: 0.02,
            y: 0.98,
            xanchor: 'left',
            yanchor: 'top',
            showarrow: false,
            font: { size: 10, family: 'monospace', color: '#333' },
            bgcolor: 'rgba(255, 255, 255, 0.85)',
            bordercolor: '#ccc',
            borderwidth: 1,
            borderpad: 4
        });

        // Add vertical peak labels at retention times
        const maxY = Math.max(...trace.y);
        const yOffsetPercent = 0.02;

        // Find HMW peak (hmwPeaks already declared above for the table)
        if (hmwPeaks.length > 0) {
            const hmwPeak = hmwPeaks.reduce((max, p) => p.height > max.height ? p : max);
            const rtIndex = trace.x.findIndex(x => Math.abs(x - hmwPeak.peak_retention_time) < 0.01);
            const peakY = rtIndex >= 0 ? trace.y[rtIndex] : maxY;
            const yPos = peakY + (maxY * yOffsetPercent);

            layout.annotations.push({
                text: buildPeakLabel('HMW', hmwPeak.peak_retention_time, result.hmw_percent),
                x: hmwPeak.peak_retention_time,
                y: yPos,
                xanchor: 'center',
                yanchor: 'bottom',
                showarrow: false,
                font: { size: 9, color: hmwColor },
                textangle: -90,
                bgcolor: 'rgba(255, 255, 255, 0.7)',
                borderpad: 2
            });
        }

        // Find Main/Monomer peak
        const mainPeak = peaks.find(p =>
            p.peak_retention_time >= result.main_peak_start &&
            p.peak_retention_time <= result.main_peak_end
        );
        if (mainPeak) {
            const rtIndex = trace.x.findIndex(x => Math.abs(x - result.main_peak_rt) < 0.01);
            const peakY = rtIndex >= 0 ? trace.y[rtIndex] : maxY;
            const yPos = peakY + (maxY * yOffsetPercent);

            layout.annotations.push({
                text: buildPeakLabel('Monomer', result.main_peak_rt, result.main_percent),
                x: result.main_peak_rt,
                y: yPos,
                xanchor: 'center',
                yanchor: 'bottom',
                showarrow: false,
                font: { size: 9, color: mainColor },
                textangle: -90,
                bgcolor: 'rgba(255, 255, 255, 0.7)',
                borderpad: 2
            });
        }

        // Find LMW peak (lmwPeaks already declared above for the table)
        if (lmwPeaks.length > 0) {
            const lmwPeak = lmwPeaks.reduce((max, p) => p.height > max.height ? p : max);
            const rtIndex = trace.x.findIndex(x => Math.abs(x - lmwPeak.peak_retention_time) < 0.01);
            const peakY = rtIndex >= 0 ? trace.y[rtIndex] : maxY;
            const yPos = peakY + (maxY * yOffsetPercent);

            layout.annotations.push({
                text: buildPeakLabel('LMW', lmwPeak.peak_retention_time, result.lmw_percent),
                x: lmwPeak.peak_retention_time,
                y: yPos,
                xanchor: 'center',
                yanchor: 'bottom',
                showarrow: false,
                font: { size: 9, color: lmwColor },
                textangle: -90,
                bgcolor: 'rgba(255, 255, 255, 0.7)',
                borderpad: 2
            });
        }
    }

    // Render the plot
    const plotDiv = document.getElementById('plotly-chart');
    if (!plotDiv) {
        console.error('[Plot Manager] Plot div (plotly-chart) not found');
        return;
    }

    Plotly.newPlot(plotDiv, plotData, layout, {
        responsive: true,
        displayModeBar: true,
        displaylogo: false,
        modeBarButtonsToRemove: ['lasso2d', 'select2d']
    });

    // Update results table to show only this sample
    if (window.secLoader && window.secLoader.displayResultsTable) {
        window.secLoader.displayResultsTable(unifiedKey);
    }

    // Update STD analysis to show only this sample (if applicable)
    if (window.secLoader && window.secLoader.displayStdAnalysis) {
        window.secLoader.displayStdAnalysis(unifiedKey);
    }

    console.log('[Plot Manager] ✓ Individual plot rendered successfully');
}

/**
 * Populate sample selector dropdown (excludes blanks and standards)
 */
function populateSampleSelector() {
    const selector = document.getElementById('sample-selector');
    if (!selector) {
        console.error('[Plot Manager] Sample selector not found');
        return;
    }

    if (!window.secData || !window.secData.samples) {
        console.warn('[Plot Manager] No samples to populate');
        return;
    }

    // Helper function to check if sample should be excluded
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

    // Clear existing options
    selector.innerHTML = '';

    // Filter out blanks and standards, then add options
    let optionIndex = 0;
    window.secData.samples.forEach((sample, originalIndex) => {
        // Skip blanks and standards
        if (shouldExcludeSample(sample)) {
            return;
        }

        const option = document.createElement('option');
        option.value = originalIndex;  // Use original index for navigation
        option.textContent = `${sample.sample_name} (${sample.result_id})`;

        // Check if sample has custom settings
        if (window.hasCustomSettings && window.hasCustomSettings(sample.unified_key_metadata)) {
            option.textContent += ' ★';
        }

        selector.appendChild(option);
        optionIndex++;
    });

    // Set current selection
    if (window.secData.currentSampleIndex !== undefined) {
        selector.value = window.secData.currentSampleIndex;
    }

    console.log(`[Plot Manager] Populated sample selector with ${optionIndex} samples (excluding blanks/standards)`);
}

/**
 * Update sample counter display
 * @param {number} sampleIndex - Current sample index (in original unfiltered array)
 */
function updateSampleCounter(sampleIndex) {
    const counter = document.getElementById('sample-counter');
    if (!counter) return;

    if (!window.secData?.samples) {
        counter.textContent = 'Sample 0 of 0';
        return;
    }

    // Helper to check if sample should be excluded
    function shouldExcludeSample(sample) {
        if (!window.secData.groups) return false;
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

    // Build list of non-excluded sample indices
    const visibleIndices = [];
    window.secData.samples.forEach((sample, idx) => {
        if (!shouldExcludeSample(sample)) {
            visibleIndices.push(idx);
        }
    });

    // Find position of current sample in visible list
    const positionInVisible = visibleIndices.indexOf(sampleIndex);
    const current = positionInVisible >= 0 ? positionInVisible + 1 : sampleIndex + 1;
    const total = visibleIndices.length;

    let text = `Sample ${current} of ${total}`;

    // Add star if sample has custom settings
    if (window.hasCustomSettings) {
        const sample = window.secData.samples[sampleIndex];
        if (sample && window.hasCustomSettings(sample.unified_key_metadata)) {
            text += ' ★';
        }
    }

    counter.textContent = text;
}

/**
 * Show toast notification
 */
function showToast(message, type = 'info') {
    // Create toast container if it doesn't exist
    let toastContainer = document.getElementById('toast-container');
    if (!toastContainer) {
        toastContainer = document.createElement('div');
        toastContainer.id = 'toast-container';
        toastContainer.className = 'position-fixed top-0 end-0 p-3';
        toastContainer.style.zIndex = '9999';
        document.body.appendChild(toastContainer);
    }

    // Create toast
    const toastId = 'toast-' + Date.now();
    const toast = document.createElement('div');
    toast.id = toastId;
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;

    toastContainer.appendChild(toast);

    // Show toast
    const bsToast = new bootstrap.Toast(toast, { delay: 3000 });
    bsToast.show();

    // Remove after hidden
    toast.addEventListener('hidden.bs.toast', function() {
        toast.remove();
    });
}

/**
 * Get CSRF token helper (duplicate from sec_loader.js for standalone use)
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
 * Main initialization function
 */
function initializePlotManager() {
    // Check if already initialized to prevent duplicate event listeners
    if (window.plotManagerInitialized) {
        console.log('[Plot Manager] Already initialized, skipping...');
        return;
    }
    window.plotManagerInitialized = true;

    console.log('[Plot Manager] Initializing event listeners...');

    // Channel radio button listeners
    const channelRadios = document.querySelectorAll('input[name="display-channel"]');
    channelRadios.forEach(radio => {
        radio.addEventListener('change', onChannelToggle);
    });

    // Plot type radio listeners
    const plotTypeRadios = document.querySelectorAll('input[name="plot-type"]');
    plotTypeRadios.forEach(radio => {
        radio.addEventListener('change', togglePlotType);
    });

    // Subplot mode radio listeners
    const subplotModeRadios = document.querySelectorAll('input[name="subplot-mode"]');
    subplotModeRadios.forEach(radio => {
        radio.addEventListener('change', togglePlotType);
    });

    // Group filter checkbox
    const groupFilterCheckbox = document.getElementById('include-excluded-groups');
    if (groupFilterCheckbox) {
        groupFilterCheckbox.addEventListener('change', togglePlotType);
    }

    // Integration mode radio listeners
    const integrationModeRadios = document.querySelectorAll('input[name="integration-mode"]');
    integrationModeRadios.forEach(radio => {
        radio.addEventListener('change', onIntegrationModeChange);
    });

    // Re-integrate peaks button
    const reintegrateBtn = document.getElementById('reintegrate-peaks-btn');
    if (reintegrateBtn) {
        reintegrateBtn.addEventListener('click', function() {
            if (window.reintegratePeaks) {
                window.reintegratePeaks();
            } else {
                console.error('[Plot Manager] reintegratePeaks function not found');
            }
        });
    }

    // Baseline window size slider
    const windowSizeSlider = document.getElementById('baseline-window-size');
    const windowSizeValue = document.getElementById('window-size-value');
    if (windowSizeSlider && windowSizeValue) {
        windowSizeSlider.addEventListener('input', function() {
            windowSizeValue.textContent = this.value;
        });
    }

    // Individual mode navigation buttons
    const prevSampleBtn = document.getElementById('prev-sample');
    if (prevSampleBtn) {
        prevSampleBtn.addEventListener('click', () => {
            if (window.navigateSample) {
                window.navigateSample(-1);
            } else {
                console.error('[Plot Manager] navigateSample function not found');
            }
        });
    }

    const nextSampleBtn = document.getElementById('next-sample');
    if (nextSampleBtn) {
        nextSampleBtn.addEventListener('click', () => {
            if (window.navigateSample) {
                window.navigateSample(1);
            } else {
                console.error('[Plot Manager] navigateSample function not found');
            }
        });
    }

    // Sample selector dropdown
    const sampleSelector = document.getElementById('sample-selector');
    if (sampleSelector) {
        sampleSelector.addEventListener('change', (e) => {
            if (window.selectSample) {
                window.selectSample(e.target.value);
            } else {
                console.error('[Plot Manager] selectSample function not found');
            }
        });
    }

    // Per-sample baseline window size slider
    const sampleWindowSlider = document.getElementById('sample-baseline-window');
    const sampleWindowValue = document.getElementById('sample-window-size-value');
    if (sampleWindowSlider && sampleWindowValue) {
        sampleWindowSlider.addEventListener('input', function() {
            sampleWindowValue.textContent = this.value;
        });
    }

    // Per-sample settings buttons
    const applyToCurrentBtn = document.getElementById('apply-to-current-sample');
    if (applyToCurrentBtn) {
        applyToCurrentBtn.addEventListener('click', () => {
            if (window.applyToCurrentSample) {
                window.applyToCurrentSample();
            } else {
                console.error('[Plot Manager] applyToCurrentSample function not found');
            }
        });
    }

    const applyToAllBtn = document.getElementById('apply-to-all-samples');
    if (applyToAllBtn) {
        applyToAllBtn.addEventListener('click', () => {
            if (window.applyToAllSamples) {
                window.applyToAllSamples();
            } else {
                console.error('[Plot Manager] applyToAllSamples function not found');
            }
        });
    }

    const resetToGlobalBtn = document.getElementById('reset-to-global');
    if (resetToGlobalBtn) {
        resetToGlobalBtn.addEventListener('click', () => {
            if (window.resetSampleToGlobal) {
                window.resetSampleToGlobal();
            } else {
                console.error('[Plot Manager] resetSampleToGlobal function not found');
            }
        });
    }

    // Apply settings button
    const applyBtn = document.getElementById('btn-apply-settings');
    if (applyBtn) {
        applyBtn.addEventListener('click', applySettings);
    }

    // Save settings button
    const saveBtn = document.getElementById('btn-save-settings');
    if (saveBtn) {
        saveBtn.addEventListener('click', saveSettings);
    }

    // Export buttons
    const exportExcelBtn = document.getElementById('export-excel');
    if (exportExcelBtn) {
        exportExcelBtn.addEventListener('click', function(e) {
            e.preventDefault();
            exportToExcel();
        });
    }

    const exportPPTBtn = document.getElementById('export-ppt');
    if (exportPPTBtn) {
        exportPPTBtn.addEventListener('click', function(e) {
            e.preventDefault();
            exportToPPT();
        });
    }

    const exportResultsBtn = document.getElementById('export-results-excel');
    if (exportResultsBtn) {
        exportResultsBtn.addEventListener('click', exportToExcel);
    }

    // Keyboard shortcuts for individual mode navigation
    document.addEventListener('keydown', function(e) {
        // Only handle keyboard shortcuts when in individual mode
        const plotType = document.querySelector('input[name="plot-type"]:checked')?.value;
        if (plotType !== 'individual') {
            return;
        }

        // Ignore shortcuts if user is typing in an input/textarea
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT') {
            return;
        }

        // Left Arrow or 'p' = Previous sample
        if (e.key === 'ArrowLeft' || e.key.toLowerCase() === 'p') {
            e.preventDefault();
            if (window.navigateSample) {
                window.navigateSample(-1);
            }
        }

        // Right Arrow or 'n' = Next sample
        if (e.key === 'ArrowRight' || e.key.toLowerCase() === 'n') {
            e.preventDefault();
            if (window.navigateSample) {
                window.navigateSample(1);
            }
        }
    });

    console.log('[Plot Manager] ✓ Event listeners initialized');
}

// Initialize on DOM ready (for full page loads)
document.addEventListener('DOMContentLoaded', function() {
    console.log('[Plot Manager] DOMContentLoaded fired');
    initializePlotManager();
});

// Initialize after HTMX content swap (for sidebar navigation)
document.body.addEventListener('htmx:afterSwap', function(event) {
    // Only initialize if the SEC page was loaded into main content
    if (event.detail.target.id === 'main-content') {
        const secApp = document.getElementById('sec-app');
        if (secApp && !window.plotManagerInitialized) {
            console.log('[Plot Manager] HTMX afterSwap detected, initializing...');
            initializePlotManager();
        }
    }
});

// Export functions
window.secPlotManager = {
    onChannelToggle,
    applySettings,
    saveSettings,
    exportToExcel,
    exportToPPT,
    togglePlotType,
    renderSubplots,
    renderGroupedPlots,
    renderIndividualPlot,
    populateSampleSelector,
    updateSampleCounter,
    renderPlot: function() {
        // Delegate to secLoader's renderPlot function
        if (window.secLoader && window.secLoader.renderPlot) {
            window.secLoader.renderPlot();
        }
    }
};
