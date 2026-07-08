"""
Analysis Callbacks
Generate molecule cards from template data
"""

from dash import Input, Output, State, html, callback_context
from dash.exceptions import PreventUpdate
import pandas as pd
from collections import defaultdict

from ..utils.data_fetchers import batch_fetch_samples
from ..utils.peak_detection import detect_main_peak, calculate_peak_areas
from ..utils.image_helper import get_molecule_image_url
from ..components.molecule_card import create_molecule_card, create_error_card


def register_analysis_callbacks(app):
    """Register analysis generation callbacks"""

    @app.callback(
        [Output('results-container', 'children'),
         Output('analysis-results-store', 'data')],
        [Input('template-data-store', 'data'),
         Input('apply-settings-btn', 'n_clicks')],
        [State('channel-settings-store', 'data'),
         State('shading-options-ps', 'value'),
         State('dropline-options-ps', 'value'),
         State('other-options-ps', 'value'),
         State('show-trend-store', 'data'),
         State('x-axis-range-store', 'data'),
         State('image-height-store', 'data'),
         State('plot-width-store', 'data'),
         State('plot-mode-store', 'data')],
        prevent_initial_call=True
    )
    def generate_analysis(template_data, n_clicks_settings, channels, shading_options, dropline_options, other_options,
                         show_trend, x_axis_range, image_height, plot_height, plot_mode):
        """
        Generate analysis from template data

        Auto-triggers when template data is uploaded, or when user applies new settings.

        Args:
            template_data: List of dicts from uploaded template
            n_clicks_settings: Apply settings button clicks
            channels: Selected channels to plot
            shading_options: List of regions to shade (hmw, monomer, lmw)
            dropline_options: List of regions to show droplines (hmw, monomer, lmw)
            other_options: Other display options (percentages)
            show_trend: Whether to show stability trend plot
            x_axis_range: X-axis range [min, max]
            image_height: Molecule image height in pixels
            plot_height: Plot height in pixels
            plot_mode: Plot mode ('overlay' or 'subplots')

        Returns:
            Tuple of (molecule_cards, analysis_data)
        """
        print("\n" + "="*80)
        print("GENERATE ANALYSIS CALLBACK")
        print("="*80)

        if not template_data:
            print("✗ No template data available")
            raise PreventUpdate

        # Convert 'all' option to individual regions
        if shading_options and 'all' in shading_options:
            shading_options = ['hmw', 'monomer', 'lmw']
        if dropline_options and 'all' in dropline_options:
            dropline_options = ['hmw', 'monomer', 'lmw']

        try:
            # Convert to DataFrame for easier processing
            df = pd.DataFrame(template_data)
            print(f"✓ Template data: {len(df)} samples")
            print(f"✓ Channels: {channels}")
            print(f"✓ Shading options: {shading_options}")
            print(f"✓ Dropline options: {dropline_options}")
            print(f"✓ Other options: {other_options}")
            print(f"✓ Show trend: {show_trend}")
            print(f"✓ Plot mode: {plot_mode or 'overlay'}")
            print(f"✓ X-axis range: {x_axis_range}")
            print(f"✓ Image height: {image_height}")
            print(f"✓ Plot height: {plot_height}")

            # Group by Molecule ID
            molecules = df['Molecule ID'].unique()
            print(f"✓ Found {len(molecules)} molecules: {list(molecules)}")

            # Fetch all data in batch (optimize database queries)
            all_result_ids = df['Result ID'].tolist()
            # Determine channel number from selected channels list
            ch = (channels[0] if isinstance(channels, list) else channels) if channels else 'channel_1'
            channel_num = 2 if ch == 'channel_2' else 1
            batch_data = batch_fetch_samples(all_result_ids, channel_num=channel_num)

            # Process each molecule
            molecule_cards = []
            molecule_data_dict = {}

            for idx, molecule_id in enumerate(molecules, 1):
                print(f"\n{'='*60}")
                print(f"MOLECULE {idx}/{len(molecules)}: {molecule_id}")
                print(f"{'='*60}")

                mol_df = df[df['Molecule ID'] == molecule_id].copy()
                print(f"Samples: {len(mol_df)}")

                try:
                    # Process this molecule
                    card, mol_data = process_molecule(
                        molecule_id=molecule_id,
                        mol_df=mol_df,
                        batch_data=batch_data,
                        channels=channels or ['channel_1'],
                        shading_options=shading_options or [],
                        dropline_options=dropline_options or [],
                        show_percentages='percentages' in (other_options or []),
                        show_trend=show_trend if show_trend is not None else False,
                        x_axis_range=x_axis_range or [0, 6],
                        image_height=image_height or 225,
                        plot_height=plot_height or 600,  # 600px height in container div
                        plot_mode=plot_mode or 'overlay'
                    )
                    molecule_cards.append(card)
                    molecule_data_dict[molecule_id] = mol_data

                except Exception as e:
                    print(f"✗ Error processing {molecule_id}: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    # Add error card
                    molecule_cards.append(create_error_card(molecule_id, str(e)))

            print(f"\n{'='*80}")
            print(f"✓ SUCCESS: Generated {len(molecule_cards)} molecule cards")
            print("="*80 + "\n")

            # Store analysis data for export
            analysis_data = {
                'template_data': template_data,
                'molecules': list(molecules),
                'channels': channels,
                'show_trend': show_trend,
                'molecule_data': molecule_data_dict
            }

            return molecule_cards, analysis_data

        except Exception as e:
            error_msg = f"Error generating analysis: {str(e)}"
            print(f"\n✗ {error_msg}")
            import traceback
            traceback.print_exc()
            print("="*80 + "\n")

            error_div = html.Div(
                error_msg,
                style={'color': '#dc2626', 'fontWeight': '600', 'padding': '20px',
                       'backgroundColor': '#fee2e2', 'borderRadius': '12px', 'marginTop': '20px'}
            )

            return error_div, None


def process_molecule(molecule_id, mol_df, batch_data, channels, shading_options=None, dropline_options=None,
                     show_percentages=False, show_trend=True,
                     x_axis_range=None, image_height=225, plot_height=600, plot_mode='overlay'):
    """
    Process one molecule and create its card

    Args:
        molecule_id: Molecule identifier
        mol_df: DataFrame with samples for this molecule
        batch_data: Batch-fetched database data
        channels: Channels to plot
        shading_options: List of regions to shade (hmw, monomer, lmw)
        dropline_options: List of regions to show droplines (hmw, monomer, lmw)
        show_percentages: Whether to show percentages on plot
        show_trend: Whether to show trend plot
        x_axis_range: X-axis range [min, max]
        image_height: Molecule image height in pixels
        plot_height: Plot height in pixels
        plot_mode: Plot mode ('overlay' or 'subplots')

    Returns:
        Tuple of (card_component, molecule_data_dict)
    """
    # Handle None values
    if shading_options is None:
        shading_options = []
    if dropline_options is None:
        dropline_options = []
    print(f"\n→ Processing {molecule_id}")

    # Get molecule image (base64 for browser display to avoid mixed content issues)
    image_url = get_molecule_image_url(molecule_id, for_display=True)
    print(f"  Image URL: {image_url[:100]}...")  # Truncate for readability if base64

    # Group by condition (Matrix)
    conditions = mol_df['Matrix'].unique()
    print(f"  Conditions: {list(conditions)}")

    # Store reference RTs for auto mode (Day 0 reference for each condition)
    reference_rts = {}

    # Organize data by condition
    conditions_data = defaultdict(list)

    for condition in conditions:
        print(f"\n  → Condition: {condition}")
        cond_df = mol_df[mol_df['Matrix'] == condition].sort_values('Day')

        # First pass: Find Day 0 reference RT for auto mode
        # Ensure Day column is integer for comparison
        cond_df['Day'] = cond_df['Day'].astype(int)
        day_0_samples = cond_df[cond_df['Day'] == 0]
        if not day_0_samples.empty:
            # Get first Day 0 sample for reference
            day_0_row = day_0_samples.iloc[0]
            result_id = day_0_row['Result ID']
            peak_rt_type = int(day_0_row.get('Peak RT Type', 0))
            user_peak_rt = day_0_row.get('Peak RT')

            # Get data for Day 0
            if result_id in batch_data and batch_data[result_id]['found']:
                peaks_df = batch_data[result_id]['peaks_df']

                # Detect main peak for Day 0
                if peak_rt_type == 0:
                    # Auto mode: Find highest peak (or closest to user RT if specified)
                    if pd.notna(user_peak_rt):
                        peak_info = detect_main_peak(peaks_df, mode=1, reference_rt=float(user_peak_rt))
                    else:
                        peak_info = detect_main_peak(peaks_df, mode=0, reference_rt=None)
                elif peak_rt_type == 1:
                    # Manual RT
                    peak_info = detect_main_peak(peaks_df, mode=1, reference_rt=float(user_peak_rt))
                else:
                    # Highest peak
                    peak_info = detect_main_peak(peaks_df, mode=2)

                if peak_info:
                    reference_rts[condition] = peak_info['main_peak_rt']
                    print(f"    Day 0 reference RT: {reference_rts[condition]:.3f}")

        # Second pass: Process all samples
        for _, row in cond_df.iterrows():
            result_id = row['Result ID']
            day = int(row['Day'])  # Convert to int to ensure consistent type
            peak_rt_type = int(row.get('Peak RT Type', 0))
            user_peak_rt = row.get('Peak RT')

            print(f"    Processing: Day {day}, Result ID {result_id}, Mode {peak_rt_type}")

            # Get batch data
            if result_id not in batch_data or not batch_data[result_id]['found']:
                print(f"      ✗ No data found")
                continue

            sample_info = batch_data[result_id]
            peaks_df = sample_info['peaks_df']
            ts_df = sample_info['timeseries_df']
            sample = sample_info['sample']

            # Detect main peak based on mode
            if peak_rt_type == 0:
                # Auto mode
                if day == 0:
                    # Day 0: Already calculated above, use reference
                    if condition in reference_rts:
                        peak_info = detect_main_peak(peaks_df, mode=1, reference_rt=reference_rts[condition])
                    else:
                        if pd.notna(user_peak_rt):
                            peak_info = detect_main_peak(peaks_df, mode=1, reference_rt=float(user_peak_rt))
                        else:
                            peak_info = detect_main_peak(peaks_df, mode=0, reference_rt=None)
                else:
                    # Day 3+: Use Day 0 reference
                    ref_rt = reference_rts.get(condition)
                    if ref_rt:
                        peak_info = detect_main_peak(peaks_df, mode=0, reference_rt=ref_rt)
                    else:
                        print(f"      ⚠ No Day 0 reference, using highest peak")
                        peak_info = detect_main_peak(peaks_df, mode=2)

            elif peak_rt_type == 1:
                # Manual RT
                if pd.notna(user_peak_rt):
                    peak_info = detect_main_peak(peaks_df, mode=1, reference_rt=float(user_peak_rt))
                else:
                    print(f"      ⚠ Manual mode but no Peak RT, using highest peak")
                    peak_info = detect_main_peak(peaks_df, mode=2)

            else:
                # Highest peak (mode 2)
                peak_info = detect_main_peak(peaks_df, mode=2)

            # Calculate peak areas
            if peak_info:
                peak_areas = calculate_peak_areas(peaks_df, peak_info['main_peak_index'])

                if peak_areas:
                    conditions_data[condition].append({
                        'day': day,
                        'result_id': result_id,
                        'sample_name': sample.sample_name if sample else None,
                        'timeseries_df': ts_df,
                        'peak_areas': peak_areas,
                        'monomer_pct': peak_areas['monomer_pct']
                    })
                    print(f"      ✓ Monomer: {peak_areas['monomer_pct']}%")
                else:
                    print(f"      ✗ Could not calculate peak areas")
            else:
                print(f"      ✗ Could not detect main peak")

    # Create molecule card
    print(f"\n  → Creating card for {molecule_id}")
    card = create_molecule_card(
        molecule_id=molecule_id,
        molecule_image_url=image_url,
        conditions_data=dict(conditions_data),
        channels=channels,
        shading_options=shading_options,
        dropline_options=dropline_options,
        show_percentages=show_percentages,
        show_trend=show_trend,
        x_axis_range=x_axis_range or [0, 6],
        image_height=image_height,
        plot_height=plot_height,
        plot_mode=plot_mode
    )

    # Build structured molecule data for export (organized by condition and day)
    structured_conditions = {}
    for condition, samples_list in conditions_data.items():
        structured_conditions[condition] = {}
        for sample in samples_list:
            day = sample['day']
            structured_conditions[condition][day] = {
                'day': day,
                'peak_areas': sample['peak_areas'],  # Store complete peak_areas (includes monomer, hmw, lmw)
                'monomer_pct': sample['monomer_pct'],
                'result_id': sample['result_id'],
                'sample_name': sample.get('sample_name')
            }

    # Debug print for first molecule
    if conditions_data:
        print(f"\n  → DEBUG: Stored data structure for {molecule_id}:")
        for cond_name, cond_dict in structured_conditions.items():
            print(f"     Condition '{cond_name}': days = {list(cond_dict.keys())}")
            for day_key, day_data in cond_dict.items():
                print(f"       Day {day_key} (type: {type(day_key)}): has peak_areas = {'peak_areas' in day_data}")
                if 'peak_areas' in day_data:
                    print(f"         peak_areas keys: {list(day_data['peak_areas'].keys())}")

    molecule_data = {
        'conditions': structured_conditions,
        'molecule_id': molecule_id,
        'image_url': image_url
    }

    print(f"  ✓ Card created successfully")
    return card, molecule_data
