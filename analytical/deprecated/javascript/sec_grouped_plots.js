/**
 * Render vertically stacked plots for grouped mode
 * Each group gets its own independent plot with colorful traces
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

    // Create a plot for each group
    groupNames.forEach((groupName, groupIdx) => {
        const samples = groupsToPlot[groupName];

        // Create a div for this group's plot
        const plotDiv = document.createElement('div');
        plotDiv.id = `group-plot-${groupIdx}`;
        plotDiv.style.width = '100%';
        plotDiv.style.marginBottom = '20px';
        plotContainer.appendChild(plotDiv);

        // Get traces for this channel
        const channelKey = `${selectedChannel}Traces`;
        const traces = window.secData[channelKey] || [];

        // Collect traces for this group
        const groupTraces = [];
        samples.forEach((sample, sampleIdx) => {
            const trace = traces.find(t =>
                t.customdata && t.customdata[0] && t.customdata[0].result_id === sample.result_id
            );

            if (trace) {
                // Deep copy to avoid modifying original trace
                const plotTrace = JSON.parse(JSON.stringify(trace));

                // Assign unique color from palette (cycle if more traces than colors)
                const traceColor = colorPalette[sampleIdx % colorPalette.length];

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
                zeroline: false
            },
            yaxis: {
                title: selectedChannel === 'pressure' ? 'Pressure (bar)' : 'Absorbance (mAU)',
                gridcolor: '#e9ecef',
                showgrid: true,
                zeroline: false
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

// Export for use in sec_plot_manager.js
window.renderGroupedPlots = renderGroupedPlots;
