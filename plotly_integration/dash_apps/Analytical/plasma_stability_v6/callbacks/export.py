"""
Export Callbacks - Enhanced for V4
Generate PowerPoint with automated summary slides and metrics
"""

import base64
import pandas as pd
import io
from dash import Input, Output, State, no_update, dcc, callback_context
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
         State('plot-mode-store', 'data'),
         State('shading-options-ps', 'value'),
         State('dropline-options-ps', 'value'),
         State('channel-settings-store', 'data')],
        prevent_initial_call=True
    )
    def export_to_powerpoint(n_clicks, template_data, slide_config,
                            analysis_data, x_axis_range, show_trend, plot_mode,
                            shading_options, dropline_options, channels):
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
            # Use selected channel for peak lookup (mirrors analysis callback logic)
            ch = (channels[0] if isinstance(channels, list) else channels) if channels else 'channel_1'
            channel_num = 2 if ch == 'channel_2' else 1
            channel_list = channels if isinstance(channels, list) else ([channels] if channels else ['channel_1'])
            batch_data = batch_fetch_samples(all_result_ids, channel_num=channel_num)

            # Convert 'all' option to individual regions (same as analysis callback)
            if shading_options and 'all' in shading_options:
                shading_options = ['hmw', 'monomer', 'lmw']
            if dropline_options and 'all' in dropline_options:
                dropline_options = ['hmw', 'monomer', 'lmw']

            # Prepare analysis settings
            analysis_settings = {
                'x_axis_range': x_axis_range or [0, 6],
                'show_trend': show_trend if show_trend is not None else False,
                'plot_mode': plot_mode or 'overlay',
                'channels': channel_list,
                'shading_options': shading_options or [],
                'dropline_options': dropline_options or []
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

    @app.callback(
        Output('download-excel', 'data'),
        Input('export-excel-btn', 'n_clicks'),
        State('analysis-results-store', 'data'),
        prevent_initial_call=True
    )
    def export_to_excel(n_clicks, analysis_data):
        """
        Export all summary tables to Excel with multiple sheets

        Args:
            n_clicks: Export button clicks
            analysis_data: Processed analysis results

        Returns:
            Excel file download
        """
        print("\n" + "="*80)
        print("EXPORT TO EXCEL CALLBACK")
        print("="*80)

        if not analysis_data:
            print("✗ No data available for export")
            print("="*80 + "\n")
            return no_update

        try:
            # Extract molecule data from analysis results
            molecule_data = analysis_data.get('molecule_data', {})

            if not molecule_data:
                print("✗ No molecule data available")
                print("="*80 + "\n")
                return no_update

            print(f"✓ Molecules in analysis: {list(molecule_data.keys())}")

            # Build data for each table
            molecule_ids = list(molecule_data.keys())

            # Helper function to get metric value
            def get_metric(mol_id, condition, day, metric_name):
                conditions = molecule_data[mol_id].get('conditions', {})
                cond_data = conditions.get(condition, {})
                day_data = cond_data.get(day, {})
                if not day_data:
                    day_data = cond_data.get(str(day), {})
                if not day_data:
                    return None

                if 'peak_areas' in day_data:
                    return day_data['peak_areas'].get(metric_name)
                elif metric_name in day_data:
                    return day_data[metric_name]
                return None

            # Table 1: % Aggregate by SEC (HMW)
            aggregate_data = []
            # Table 2: % Fragment by SEC (LMW)
            fragment_data = []
            # Table 3: % Monomer by SEC
            monomer_data = []
            # Table 4: Change in % Monomer (from Buffer D0)
            change_data = []
            # Table 5: Detailed Sample Metadata
            detailed_data = []

            for mol_id in molecule_ids:
                mol_info = molecule_data[mol_id]
                conditions = mol_info.get('conditions', {})

                # Get Buffer D0 baseline for monomer change calculation
                buffer_d0_monomer = get_metric(mol_id, 'Buffer', 0, 'monomer_pct')

                # Build row for each summary table
                aggregate_row = {'Molecule': mol_id}
                fragment_row = {'Molecule': mol_id}
                monomer_row = {'Molecule': mol_id}
                change_row = {'Molecule': mol_id}

                for day in [0, 3, 7]:
                    # Plasma values
                    plasma_agg = get_metric(mol_id, 'Plasma', day, 'hmw_pct')
                    plasma_frag = get_metric(mol_id, 'Plasma', day, 'lmw_pct')
                    plasma_mono = get_metric(mol_id, 'Plasma', day, 'monomer_pct')

                    # Buffer values
                    buffer_agg = get_metric(mol_id, 'Buffer', day, 'hmw_pct')
                    buffer_frag = get_metric(mol_id, 'Buffer', day, 'lmw_pct')
                    buffer_mono = get_metric(mol_id, 'Buffer', day, 'monomer_pct')

                    # Format values (numeric for Excel)
                    aggregate_row[f'Plasma D{day}'] = plasma_agg if plasma_agg is not None else ''
                    aggregate_row[f'Buffer D{day}'] = buffer_agg if buffer_agg is not None else ''

                    fragment_row[f'Plasma D{day}'] = plasma_frag if plasma_frag is not None else ''
                    fragment_row[f'Buffer D{day}'] = buffer_frag if buffer_frag is not None else ''

                    monomer_row[f'Plasma D{day}'] = plasma_mono if plasma_mono is not None else ''
                    monomer_row[f'Buffer D{day}'] = buffer_mono if buffer_mono is not None else ''

                    # Calculate change from baseline
                    if plasma_mono is not None and buffer_d0_monomer is not None:
                        change_row[f'Plasma D{day}'] = plasma_mono - buffer_d0_monomer
                    else:
                        change_row[f'Plasma D{day}'] = ''

                    if buffer_mono is not None and buffer_d0_monomer is not None:
                        change_row[f'Buffer D{day}'] = buffer_mono - buffer_d0_monomer
                    else:
                        change_row[f'Buffer D{day}'] = ''

                aggregate_data.append(aggregate_row)
                fragment_data.append(fragment_row)
                monomer_data.append(monomer_row)
                change_data.append(change_row)

                # Build detailed sample data
                for condition_name in sorted(conditions.keys()):
                    cond_data = conditions[condition_name]
                    day_keys = list(cond_data.keys())
                    for day_key in sorted(day_keys, key=lambda x: int(x) if isinstance(x, int) else int(x) if x.isdigit() else 0):
                        day_data = cond_data[day_key]

                        result_id = day_data.get('result_id', '')
                        sample_name = day_data.get('sample_name', '')
                        day = day_data.get('day', day_key)
                        peak_areas = day_data.get('peak_areas', {})

                        # Calculate section peak RTs (midpoint of region)
                        hmw_start = peak_areas.get('hmw_start', 0)
                        hmw_end = peak_areas.get('hmw_end', 0)
                        hmw_section_rt = (hmw_start + hmw_end) / 2 if hmw_start and hmw_end else 0

                        lmw_start = peak_areas.get('lmw_start', 0)
                        lmw_end = peak_areas.get('lmw_end', 0)
                        lmw_section_rt = (lmw_start + lmw_end) / 2 if lmw_start and lmw_end else 0

                        detailed_data.append({
                            'Result ID': result_id,
                            'Sample Name': sample_name,
                            'Molecule': mol_id,
                            'Condition': condition_name,
                            'Day': f'D{day}',
                            'HMW %': peak_areas.get('hmw_pct', 0),
                            'HMW Section Peak RT (min)': hmw_section_rt,
                            'HMW Start (min)': hmw_start,
                            'HMW Stop (min)': hmw_end,
                            'HMW Area': peak_areas.get('hmw_area', 0),
                            'Monomer %': peak_areas.get('monomer_pct', 0),
                            'Monomer RT (min)': peak_areas.get('main_rt', 0),
                            'Monomer Start (min)': peak_areas.get('main_start', 0),
                            'Monomer Stop (min)': peak_areas.get('main_end', 0),
                            'Monomer Area': peak_areas.get('main_peak_area', 0),
                            'LMW %': peak_areas.get('lmw_pct', 0),
                            'LMW Section Peak RT (min)': lmw_section_rt,
                            'LMW Start (min)': lmw_start,
                            'LMW Stop (min)': lmw_end,
                            'LMW Area': peak_areas.get('lmw_area', 0),
                            'Total Area': peak_areas.get('total_area', 0)
                        })

            # Create DataFrames
            col_order = ['Molecule', 'Plasma D0', 'Plasma D3', 'Plasma D7', 'Buffer D0', 'Buffer D3', 'Buffer D7']

            aggregate_df = pd.DataFrame(aggregate_data)[col_order]
            fragment_df = pd.DataFrame(fragment_data)[col_order]
            monomer_df = pd.DataFrame(monomer_data)[col_order]
            change_df = pd.DataFrame(change_data)[col_order]
            detailed_df = pd.DataFrame(detailed_data)

            # Create Excel file with multiple sheets
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                aggregate_df.to_excel(writer, sheet_name='Aggregate (HMW)', index=False)
                monomer_df.to_excel(writer, sheet_name='Monomer', index=False)
                fragment_df.to_excel(writer, sheet_name='Fragment (LMW)', index=False)
                change_df.to_excel(writer, sheet_name='Change in Monomer', index=False)
                detailed_df.to_excel(writer, sheet_name='Detailed Sample Data', index=False)

            output.seek(0)
            excel_bytes = output.read()

            # Create filename
            filename = f'Plasma_Stability_Tables_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'

            print(f"\n✓ Excel file generated: {len(excel_bytes)} bytes")
            print(f"✓ Filename: {filename}")
            print(f"✓ Sheets: Aggregate (HMW), Monomer, Fragment (LMW), Change in Monomer, Detailed Sample Data")
            print("="*80 + "\n")

            return dcc.send_bytes(excel_bytes, filename)

        except Exception as e:
            error_msg = f"Error exporting Excel: {str(e)}"
            print(f"✗ {error_msg}")
            import traceback
            traceback.print_exc()
            print("="*80 + "\n")
            return no_update
