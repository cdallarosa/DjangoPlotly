/**
 * Lineage Viewer Component
 * Interactive genealogy/lineage visualization using Cytoscape.js
 * Shared by DN Assignment and PD Samples apps
 */

(function() {
    'use strict';

    class LineageViewer {
        constructor(containerElementId, options = {}) {
            this.container = document.getElementById(containerElementId);
            this.options = {
                maxDepth: options.maxDepth || 2,
                layout: options.layout || 'breadthfirst',
                showControls: options.showControls !== false,
                onNodeClick: options.onNodeClick || null,
                ...options
            };

            if (!this.container) {
                console.error(`Lineage viewer container #${containerElementId} not found`);
                return;
            }

            this.cy = null;
            this.currentData = null;

            this.init();
        }

        init() {
            // Add controls if enabled
            if (this.options.showControls) {
                this.renderControls();
            }

            // Create Cytoscape container
            const cyContainer = document.createElement('div');
            cyContainer.id = `${this.container.id}-cy`;
            cyContainer.style.cssText = 'width: 100%; height: 600px; border: 1px solid #dee2e6; border-radius: 4px;';
            this.container.appendChild(cyContainer);

            // Initialize Cytoscape (will be loaded when data is set)
        }

        renderControls() {
            const controls = document.createElement('div');
            controls.className = 'lineage-controls d-flex gap-2 mb-3';
            controls.innerHTML = `
                <button class="btn btn-sm btn-outline-secondary" id="lineage-zoom-in">
                    <i class="bi bi-zoom-in"></i> Zoom In
                </button>
                <button class="btn btn-sm btn-outline-secondary" id="lineage-zoom-out">
                    <i class="bi bi-zoom-out"></i> Zoom Out
                </button>
                <button class="btn btn-sm btn-outline-secondary" id="lineage-fit">
                    <i class="bi bi-arrows-fullscreen"></i> Fit to View
                </button>
                <button class="btn btn-sm btn-outline-secondary" id="lineage-reset">
                    <i class="bi bi-arrow-clockwise"></i> Reset
                </button>
                <div class="ms-auto">
                    <select class="form-select form-select-sm" id="lineage-layout">
                        <option value="breadthfirst">Tree (Top-Down)</option>
                        <option value="cose">Force-Directed</option>
                        <option value="circle">Circle</option>
                        <option value="grid">Grid</option>
                    </select>
                </div>
            `;
            this.container.appendChild(controls);

            // Attach event listeners
            this.attachControlListeners();
        }

        attachControlListeners() {
            document.getElementById('lineage-zoom-in')?.addEventListener('click', () => {
                if (this.cy) this.cy.zoom(this.cy.zoom() * 1.2);
            });

            document.getElementById('lineage-zoom-out')?.addEventListener('click', () => {
                if (this.cy) this.cy.zoom(this.cy.zoom() * 0.8);
            });

            document.getElementById('lineage-fit')?.addEventListener('click', () => {
                if (this.cy) this.cy.fit();
            });

            document.getElementById('lineage-reset')?.addEventListener('click', () => {
                if (this.currentData) this.render(this.currentData);
            });

            document.getElementById('lineage-layout')?.addEventListener('change', (e) => {
                this.options.layout = e.target.value;
                if (this.cy) this.applyLayout();
            });
        }

        async loadLineage(entityType, entityId) {
            try {
                DSPUtils.showLoading(this.container.id);

                const response = await DSPUtils.apiCall(
                    `/dsp/api/lineage/${entityType}/${entityId}/`
                );

                this.currentData = response.data;
                this.render(this.currentData);

            } catch (error) {
                console.error('Failed to load lineage:', error);
                DSPUtils.showError(this.container.id, 'Failed to load lineage data');
            }
        }

        render(data) {
            if (!data || !data.nodes || !data.edges) {
                this.container.innerHTML = '<div class="alert alert-info">No lineage data available</div>';
                return;
            }

            // Clear container and re-create
            const cyContainer = this.container.querySelector(`#${this.container.id}-cy`);
            if (cyContainer) cyContainer.remove();

            const newCyContainer = document.createElement('div');
            newCyContainer.id = `${this.container.id}-cy`;
            newCyContainer.style.cssText = 'width: 100%; height: 600px; border: 1px solid #dee2e6; border-radius: 4px;';
            this.container.appendChild(newCyContainer);

            // Initialize Cytoscape
            this.cy = cytoscape({
                container: newCyContainer,
                elements: {
                    nodes: data.nodes,
                    edges: data.edges
                },
                style: this.getStylesheet(),
                layout: this.getLayoutConfig()
            });

            // Attach event handlers
            this.cy.on('tap', 'node', (evt) => {
                const node = evt.target;
                if (this.options.onNodeClick) {
                    this.options.onNodeClick(node.data());
                }
            });

            // Highlight on hover
            this.cy.on('mouseover', 'node', (evt) => {
                const node = evt.target;
                node.addClass('highlighted');
            });

            this.cy.on('mouseout', 'node', (evt) => {
                const node = evt.target;
                node.removeClass('highlighted');
            });
        }

        getStylesheet() {
            return [
                {
                    selector: 'node',
                    style: {
                        'label': 'data(label)',
                        'text-valign': 'center',
                        'text-halign': 'center',
                        'background-color': 'data(color)',
                        'width': '60px',
                        'height': '60px',
                        'font-size': '12px',
                        'text-wrap': 'wrap',
                        'text-max-width': '100px'
                    }
                },
                {
                    selector: 'node.highlighted',
                    style: {
                        'border-width': '3px',
                        'border-color': '#007bff'
                    }
                },
                {
                    selector: 'node[type="PD"]',
                    style: {
                        'background-color': '#0d6efd',
                        'color': '#fff'
                    }
                },
                {
                    selector: 'node[type="UP"]',
                    style: {
                        'background-color': '#198754',
                        'color': '#fff'
                    }
                },
                {
                    selector: 'node[type="FB"]',
                    style: {
                        'background-color': '#ffc107',
                        'color': '#000'
                    }
                },
                {
                    selector: 'node[type="DN"]',
                    style: {
                        'background-color': '#6f42c1',
                        'color': '#fff',
                        'shape': 'rectangle'
                    }
                },
                {
                    selector: 'node[type="SM"]',
                    style: {
                        'background-color': '#fd7e14',
                        'color': '#fff'
                    }
                },
                {
                    selector: 'node[type="Bioreactor"]',
                    style: {
                        'background-color': '#6c757d',
                        'color': '#fff'
                    }
                },
                {
                    selector: 'edge',
                    style: {
                        'width': 2,
                        'line-color': '#adb5bd',
                        'target-arrow-color': '#adb5bd',
                        'target-arrow-shape': 'triangle',
                        'curve-style': 'bezier',
                        'label': 'data(label)',
                        'font-size': '10px',
                        'text-rotation': 'autorotate'
                    }
                }
            ];
        }

        getLayoutConfig() {
            const layouts = {
                breadthfirst: {
                    name: 'breadthfirst',
                    directed: true,
                    padding: 20,
                    spacingFactor: 1.5
                },
                cose: {
                    name: 'cose',
                    animate: true,
                    animationDuration: 500,
                    nodeRepulsion: 8000,
                    idealEdgeLength: 100
                },
                circle: {
                    name: 'circle',
                    padding: 30
                },
                grid: {
                    name: 'grid',
                    padding: 30,
                    cols: 4
                }
            };

            return layouts[this.options.layout] || layouts.breadthfirst;
        }

        applyLayout() {
            if (this.cy) {
                this.cy.layout(this.getLayoutConfig()).run();
            }
        }

        destroy() {
            if (this.cy) {
                this.cy.destroy();
                this.cy = null;
            }
        }
    }

    // Export to window
    window.LineageViewer = LineageViewer;
})();
