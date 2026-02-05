"""
Template Upload Callbacks - Enhanced for V4
Handle Excel template download and upload processing with Summary Config support
"""

from dash import Input, Output, State, html, no_update, dcc
from dash.exceptions import PreventUpdate
import pandas as pd
import io
import base64
from datetime import datetime
import os
from ..utils.summary_config_parser import parse_summary_config, validate_slide_config_with_samples, create_default_slide_config, get_slide_summary
from ..components.toast import create_toast


def register_upload_callbacks(app):
    """Register template upload and download callbacks"""

    @app.callback(
        Output('download-template', 'data'),
        Input('download-template-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    def download_template(n_clicks):
        """Provide template file for download"""
        print("\n" + "="*80)
        print("DOWNLOAD TEMPLATE CALLBACK")
        print("="*80)

        try:
            # Get template path
            template_dir = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                'template'
            )
            template_path = os.path.join(template_dir, 'Plasma_Stability_Template_v4.xlsx')

            # Check if file exists
            if not os.path.exists(template_path):
                print(f"✗ Template not found at {template_path}")
                raise FileNotFoundError(f"Template not found at {template_path}")

            print(f"✓ Template found: {template_path}")

            # Read template
            with open(template_path, 'rb') as f:
                template_content = f.read()

            filename = f'Plasma_Stability_Template_{datetime.now().strftime("%Y%m%d")}.xlsx'
            print(f"✓ Sending download: {filename}")
            print("="*80 + "\n")

            return dcc.send_bytes(template_content, filename)

        except Exception as e:
            print(f"✗ Error in download_template: {str(e)}")
            import traceback
            traceback.print_exc()
            print("="*80 + "\n")
            raise

    @app.callback(
        [Output('template-data-store', 'data'),
         Output('summary-config-store', 'data'),
         Output('upload-status', 'children'),
         Output('toast-container', 'children')],
        Input('upload-template', 'contents'),
        State('upload-template', 'filename'),
        prevent_initial_call=True
    )
    def process_template(contents, filename):
        """Process uploaded template file with V4 enhancements"""
        print("\n" + "="*80)
        print("PROCESS TEMPLATE CALLBACK (V4 ENHANCED)")
        print(f"Filename: {filename}")
        print("="*80)

        if contents is None:
            raise PreventUpdate

        try:
            # Decode uploaded file
            content_type, content_string = contents.split(',')
            decoded = base64.b64decode(content_string)
            print(f"✓ File decoded: {len(decoded)} bytes")

            # Read both sheets
            excel_file = io.BytesIO(decoded)

            # Read Sample Configuration sheet
            sample_df = pd.read_excel(excel_file, sheet_name='Sample Configuration', header=1)
            print(f"✓ Sample Configuration read: {sample_df.shape}")
            print(f"  Columns: {list(sample_df.columns)}")

            # Clean up
            sample_df = sample_df.dropna(how='all')
            print(f"✓ After cleanup: {sample_df.shape}")

            # Validate required columns (Condition is optional now)
            required_cols = ['Instrument', 'Result ID', 'Molecule ID', 'Matrix', 'Day', 'Peak RT Type']
            missing_cols = [col for col in required_cols if col not in sample_df.columns]

            if missing_cols:
                error_msg = f"Missing required columns: {', '.join(missing_cols)}"
                print(f"✗ {error_msg}")
                print("="*80 + "\n")
                toast = create_toast(error_msg, toast_type="error", header="Template Error")
                return None, None, None, toast

            # Remove example rows
            sample_df = sample_df[~sample_df['Result ID'].astype(str).str.contains('#', na=False)]
            print(f"✓ After removing examples: {len(sample_df)} rows")

            if len(sample_df) == 0:
                error_msg = "No valid data found in Sample Configuration"
                print(f"✗ {error_msg}")
                print("="*80 + "\n")
                toast = create_toast(error_msg, toast_type="error", header="Template Error")
                return None, None, None, toast

            # Read Summary Config sheet (optional)
            try:
                excel_file.seek(0)
                summary_config_df = pd.read_excel(excel_file, sheet_name='Summary Config', header=0)
                summary_config_df = summary_config_df.dropna(how='all')
                print(f"✓ Summary Config read: {summary_config_df.shape}")

                # Parse summary config
                slide_config, config_errors = parse_summary_config(summary_config_df)

                if config_errors:
                    error_msg = "Summary Config errors: " + "; ".join(config_errors)
                    print(f"✗ {error_msg}")
                    print("="*80 + "\n")
                    toast = create_toast(error_msg, toast_type="error", header="Config Error")
                    return None, None, None, toast

                # Validate molecules exist in sample data
                molecules = sample_df['Molecule ID'].unique().tolist()
                validation_errors = validate_slide_config_with_samples(slide_config, molecules)

                if validation_errors:
                    error_msg = "Slide Config validation errors: " + "; ".join(validation_errors)
                    print(f"✗ {error_msg}")
                    print("="*80 + "\n")
                    toast = create_toast(error_msg, toast_type="error", header="Validation Error")
                    return None, None, None, toast

            except Exception as summary_error:
                print(f"⚠ No Summary Config sheet found or error reading it: {summary_error}")
                print("  → Creating default slide configuration")

                # Create default configuration
                molecules = sample_df['Molecule ID'].unique().tolist()
                slide_config = create_default_slide_config(molecules)

            # Convert to records for storage
            template_data = sample_df.to_dict('records')

            # Get summary info
            molecules = sample_df['Molecule ID'].unique()
            print(f"✓ Found {len(molecules)} molecules: {list(molecules)}")
            print(f"✓ Total samples: {len(template_data)}")

            # Create success toast
            toast_msg = f"✓ {len(molecules)} molecules found: {', '.join(molecules)}\n✓ {len(template_data)} total samples\n✓ {len(slide_config)} summary slide(s) configured"
            toast = create_toast(toast_msg, toast_type="success", header="Template Loaded Successfully!")

            # Create Generate Analysis button for upload-status area
            status_html = html.Div([
                html.Button(
                    "Generate Analysis",
                    id='generate-from-template-btn',
                    n_clicks=0,
                    style={
                        'backgroundColor': '#2563eb',
                        'color': 'white',
                        'border': 'none',
                        'padding': '14px 36px',
                        'fontSize': '16px',
                        'cursor': 'pointer',
                        'borderRadius': '10px',
                        'fontWeight': '700',
                        'marginTop': '8px',
                        'boxShadow': '0 4px 12px rgba(37, 99, 235, 0.4)',
                        'transition': 'all 0.2s'
                    }
                )
            ])

            print("✓ Template processed successfully")
            print("="*80 + "\n")

            return template_data, slide_config, status_html, toast

        except Exception as e:
            error_msg = f"Error processing template: {str(e)}"
            print(f"✗ {error_msg}")
            import traceback
            traceback.print_exc()
            print("="*80 + "\n")

            toast = create_toast(error_msg, toast_type="error", header="Processing Error")
            return None, None, None, toast


def create_success_status(num_molecules, molecules, total_samples, slide_config):
    """Create success status HTML with summary information"""
    return html.Div([
        html.Div([
            html.I(className='fas fa-check-circle', style={
                'color': '#10b981', 'fontSize': '20px', 'marginRight': '8px'
            }),
            html.Span(
                f"Template loaded successfully!",
                style={'color': '#10b981', 'fontWeight': '600'}
            ),
        ], style={'marginTop': '12px'}),
        html.Div([
            html.P(f"✓ {num_molecules} molecules found: {', '.join(molecules)}",
                   style={'color': '#374151', 'fontSize': '14px', 'margin': '8px 0'}),
            html.P(f"✓ {total_samples} total samples",
                   style={'color': '#374151', 'fontSize': '14px', 'margin': '8px 0'}),
            html.P(f"✓ {len(slide_config)} summary slide(s) configured",
                   style={'color': '#374151', 'fontSize': '14px', 'margin': '8px 0'}),
            html.Button(
                "Generate Analysis",
                id='generate-from-template-btn',
                n_clicks=0,
                style={
                    'backgroundColor': '#2563eb',
                    'color': 'white',
                    'border': 'none',
                    'padding': '14px 36px',
                    'fontSize': '16px',
                    'cursor': 'pointer',
                    'borderRadius': '10px',
                    'fontWeight': '700',
                    'marginTop': '16px',
                    'boxShadow': '0 4px 12px rgba(37, 99, 235, 0.4)',
                    'transition': 'all 0.2s'
                }
            )
        ])
    ])
