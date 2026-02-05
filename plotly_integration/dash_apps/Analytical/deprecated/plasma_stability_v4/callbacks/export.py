"""
Export Callbacks - Enhanced for V4
Generate PowerPoint with automated summary slides and metrics
"""

import base64
import pandas as pd
from dash import Input, Output, State, no_update, dcc
from dash.exceptions import PreventUpdate
from datetime import datetime

from ..utils.ppt_export_enhanced import create_powerpoint_enhanced
from ..utils.metrics_calculator import calculate_all_metrics
from ..utils.stability_classifier import classify_all_molecules, rank_molecules
from ..utils.data_fetchers import batch_fetch_samples


def register_export_callbacks(app):
    """Register PowerPoint export callbacks"""

    # Clientside callback to show toast immediately when button is clicked
    app.clientside_callback(
        """
        function(n_clicks) {
            if (n_clicks) {
                return true;
            }
            return false;
        }
        """,
        Output('ppt-export-loading-toast', 'is_open', allow_duplicate=True),
        Input('export-ppt-btn', 'n_clicks'),
        prevent_initial_call=True
    )

    @app.callback(
        [Output('download-ppt', 'data'),
         Output('ppt-export-loading-toast', 'is_open')],
        Input('export-ppt-btn', 'n_clicks'),
        [State('template-data-store', 'data'),
         State('summary-config-store', 'data'),
         State('analysis-results-store', 'data'),
         State('x-axis-range-store', 'data'),
         State('show-trend-store', 'data'),
         State('plot-mode-store', 'data')],
        prevent_initial_call=True
    )
    def export_to_powerpoint(n_clicks, template_data, slide_config,
                            analysis_data, x_axis_range, show_trend, plot_mode):
        """
        Export analysis to PowerPoint with automated summary slides

        Args:
            n_clicks: Export button clicks
            template_data: All sample data from template
            slide_config: Dict from summary_config_parser
            analysis_data: Processed analysis results
            x_axis_range: X-axis range for plots
            show_trend: Whether to show trend plots
            plot_mode: Plot mode ('overlay' or 'subplots')

        Returns:
            Tuple of (PowerPoint file download, toast is_open state)
        """
        print("\n" + "="*80)
        print("EXPORT TO POWERPOINT CALLBACK (V4 ENHANCED)")
        print("="*80)

        if not template_data or not analysis_data:
            print("✗ No data available for export")
            print("="*80 + "\n")
            return no_update, False  # Close toast on error

        try:
            # Convert to DataFrame
            df = pd.DataFrame(template_data)

            print(f"✓ Total samples: {len(template_data)}")
            print(f"✓ Slide configuration: {len(slide_config)} slides")

            # Extract molecule data from analysis results
            molecule_data = analysis_data.get('molecule_data', {})

            print(f"\n=== Processing Molecules ===")
            print(f"Molecules in analysis: {list(molecule_data.keys())}")

            # Calculate metrics for all molecules (starting material = Buffer D0)
            metrics_dict = calculate_all_metrics(molecule_data=molecule_data)

            # Classify stability
            classifications = classify_all_molecules(metrics_dict)

            # Generate rankings
            rankings = rank_molecules(metrics_dict, classifications)

            # Batch fetch data for PowerPoint generation
            all_result_ids = df['Result ID'].tolist()
            batch_data = batch_fetch_samples(all_result_ids)

            # Prepare analysis settings
            analysis_settings = {
                'x_axis_range': x_axis_range or [4, 12],
                'show_trend': show_trend if show_trend is not None else False,
                'plot_mode': plot_mode or 'overlay',
                'channels': ['channel_1'],
                'show_shading': True,
                'show_drop_lines': False
            }

            # Generate PowerPoint
            ppt_bytes = create_powerpoint_enhanced(
                template_data=template_data,
                slide_config=slide_config,
                metrics_dict=metrics_dict,
                classifications=classifications,
                rankings=rankings,
                molecule_data=molecule_data,
                analysis_data=analysis_settings,
                batch_data=batch_data
            )

            # Create filename
            filename = f'Plasma_Stability_Report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pptx'

            print(f"\n✓ PowerPoint generated: {len(ppt_bytes)} bytes")
            print(f"✓ Filename: {filename}")
            print("="*80 + "\n")

            return dcc.send_bytes(ppt_bytes, filename), False  # Close toast on success

        except Exception as e:
            error_msg = f"Error exporting PowerPoint: {str(e)}"
            print(f"✗ {error_msg}")
            import traceback
            traceback.print_exc()
            print("="*80 + "\n")
            return no_update, False  # Close toast on error
