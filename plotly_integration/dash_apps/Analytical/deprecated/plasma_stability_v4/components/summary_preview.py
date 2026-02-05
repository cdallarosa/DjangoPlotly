"""
Summary Preview Component
Display preview of starting materials and slide configuration
"""

from dash import html, dash_table
import pandas as pd
from typing import Dict, List


def create_summary_preview_section(starting_materials: Dict, slide_config: Dict) -> html.Div:
    """
    Create complete summary preview section

    Args:
        starting_materials: Dict from starting_material_handler
        slide_config: Dict from summary_config_parser

    Returns:
        Dash HTML component with preview tables
    """
    return html.Div([
        # Starting Materials Section
        html.Div([
            html.H3("Starting Materials (Unpurified Samples)", style={
                'color': '#374151',
                'fontSize': '20px',
                'fontWeight': '700',
                'marginBottom': '16px',
                'borderBottom': '2px solid #2563eb',
                'paddingBottom': '8px'
            }),
            create_starting_materials_table(starting_materials)
        ], style={'marginBottom': '32px'}),

        # Slide Configuration Section
        html.Div([
            html.H3("Summary Slide Configuration", style={
                'color': '#374151',
                'fontSize': '20px',
                'fontWeight': '700',
                'marginBottom': '16px',
                'borderBottom': '2px solid #2563eb',
                'paddingBottom': '8px'
            }),
            create_slide_config_table(slide_config)
        ])
    ], style={
        'backgroundColor': '#f9fafb',
        'padding': '24px',
        'borderRadius': '12px',
        'border': '1px solid #e5e7eb',
        'marginTop': '24px'
    })


def create_starting_materials_table(starting_materials: Dict) -> dash_table.DataTable:
    """
    Create DataTable showing starting materials

    Args:
        starting_materials: Dict mapping molecule_id to {result_id, monomer_pct, error}

    Returns:
        Dash DataTable component
    """
    if not starting_materials:
        return html.Div("No starting materials found", style={
            'color': '#ef4444',
            'padding': '16px',
            'backgroundColor': '#fee2e2',
            'borderRadius': '8px'
        })

    # Convert to DataFrame
    table_data = []
    for molecule_id, data in starting_materials.items():
        monomer_pct = data.get('monomer_pct')
        error = data.get('error')

        table_data.append({
            'Molecule ID': molecule_id,
            'Result ID': data.get('result_id', 'N/A'),
            'Sample ID': data.get('sample_id', 'N/A'),
            'Monomer %': f"{monomer_pct:.2f}" if monomer_pct is not None else 'ERROR',
            'Status': '✓ OK' if error is None else f'✗ {error}'
        })

    df = pd.DataFrame(table_data)

    return dash_table.DataTable(
        data=df.to_dict('records'),
        columns=[{'name': col, 'id': col} for col in df.columns],
        style_table={
            'overflowX': 'auto',
            'borderRadius': '8px'
        },
        style_header={
            'backgroundColor': '#2563eb',
            'color': 'white',
            'fontWeight': '700',
            'fontSize': '14px',
            'padding': '12px',
            'textAlign': 'left'
        },
        style_cell={
            'textAlign': 'left',
            'padding': '12px',
            'fontSize': '13px',
            'fontFamily': 'Inter, system-ui, sans-serif'
        },
        style_data={
            'backgroundColor': 'white',
            'border': '1px solid #e5e7eb'
        },
        style_data_conditional=[
            {
                'if': {'filter_query': '{Status} contains "ERROR"'},
                'backgroundColor': '#fee2e2',
                'color': '#dc2626',
                'fontWeight': '600'
            },
            {
                'if': {'filter_query': '{Status} contains "✓"'},
                'backgroundColor': '#d1fae5',
                'color': '#065f46'
            }
        ]
    )


def create_slide_config_table(slide_config: Dict) -> dash_table.DataTable:
    """
    Create DataTable showing slide configuration

    Args:
        slide_config: Dict mapping slide_num to list of molecule configs

    Returns:
        Dash DataTable component
    """
    if not slide_config:
        return html.Div("No slide configuration found", style={
            'color': '#f59e0b',
            'padding': '16px',
            'backgroundColor': '#fef3c7',
            'borderRadius': '8px'
        })

    # Convert to DataFrame
    table_data = []
    for slide_num in sorted(slide_config.keys()):
        molecules = slide_config[slide_num]

        for molecule_info in sorted(molecules, key=lambda x: x['position']):
            table_data.append({
                'Slide #': slide_num,
                'Position': molecule_info['position'],
                'Molecule ID': molecule_info['molecule_id'],
                'Label': molecule_info.get('label', '') or '(default)',
                'Notes': molecule_info.get('notes', '')[:50] + ('...' if len(molecule_info.get('notes', '')) > 50 else '')
            })

    df = pd.DataFrame(table_data)

    return dash_table.DataTable(
        data=df.to_dict('records'),
        columns=[{'name': col, 'id': col} for col in df.columns],
        style_table={
            'overflowX': 'auto',
            'borderRadius': '8px'
        },
        style_header={
            'backgroundColor': '#10b981',
            'color': 'white',
            'fontWeight': '700',
            'fontSize': '14px',
            'padding': '12px',
            'textAlign': 'left'
        },
        style_cell={
            'textAlign': 'left',
            'padding': '12px',
            'fontSize': '13px',
            'fontFamily': 'Inter, system-ui, sans-serif'
        },
        style_data={
            'backgroundColor': 'white',
            'border': '1px solid #e5e7eb'
        },
        style_cell_conditional=[
            {'if': {'column_id': 'Slide #'}, 'width': '80px', 'textAlign': 'center'},
            {'if': {'column_id': 'Position'}, 'width': '80px', 'textAlign': 'center'},
            {'if': {'column_id': 'Molecule ID'}, 'width': '150px'},
            {'if': {'column_id': 'Label'}, 'width': '150px'},
            {'if': {'column_id': 'Notes'}, 'width': '300px'}
        ]
    )


def create_validation_summary(starting_materials: Dict, slide_config: Dict, purified_molecules: List[str]) -> html.Div:
    """
    Create validation summary showing data completeness

    Args:
        starting_materials: Dict from starting_material_handler
        slide_config: Dict from summary_config_parser
        purified_molecules: List of molecule IDs with purified samples

    Returns:
        Dash HTML component with validation status
    """
    # Count molecules with starting materials
    molecules_with_sm = len([m for m, d in starting_materials.items() if d.get('error') is None])
    total_sm = len(starting_materials)

    # Count molecules in slide config
    molecules_in_config = set()
    for molecules in slide_config.values():
        for mol_info in molecules:
            molecules_in_config.add(mol_info['molecule_id'])

    # Check if all configured molecules have purified samples
    missing_purified = [m for m in molecules_in_config if m not in purified_molecules]

    # Check if all configured molecules have starting materials
    missing_sm = [m for m in molecules_in_config if m not in starting_materials or starting_materials[m].get('error') is not None]

    # Overall status
    all_valid = (molecules_with_sm == total_sm and
                 len(missing_purified) == 0 and
                 len(missing_sm) == 0)

    status_color = '#10b981' if all_valid else ('#f59e0b' if len(missing_purified) == 0 else '#ef4444')
    status_icon = '✓' if all_valid else ('⚠' if len(missing_purified) == 0 else '✗')
    status_text = 'All validations passed' if all_valid else 'Validation warnings/errors'

    return html.Div([
        html.Div([
            html.I(className=f'fas fa-{"check" if all_valid else "exclamation"}-circle', style={
                'color': status_color,
                'fontSize': '24px',
                'marginRight': '12px'
            }),
            html.Span(status_text, style={
                'color': status_color,
                'fontSize': '18px',
                'fontWeight': '700'
            })
        ], style={'marginBottom': '16px'}),

        html.Div([
            html.P(f"{status_icon} Starting Materials: {molecules_with_sm}/{total_sm} valid",
                   style={'margin': '8px 0', 'fontSize': '14px'}),
            html.P(f"{status_icon} Purified Samples: {len(purified_molecules)} molecules",
                   style={'margin': '8px 0', 'fontSize': '14px'}),
            html.P(f"{status_icon} Slide Configuration: {len(slide_config)} slides, {len(molecules_in_config)} molecules",
                   style={'margin': '8px 0', 'fontSize': '14px'}),
        ]),

        html.Div([
            html.Ul([
                html.Li(f"Missing purified samples: {', '.join(missing_purified)}", style={'color': '#ef4444'})
            ]) if missing_purified else None,
            html.Ul([
                html.Li(f"Missing/invalid starting materials: {', '.join(missing_sm)}", style={'color': '#f59e0b'})
            ]) if missing_sm else None
        ], style={'marginTop': '12px'}) if (missing_purified or missing_sm) else None

    ], style={
        'padding': '16px',
        'backgroundColor': '#f0fdf4' if all_valid else '#fef3c7',
        'borderRadius': '8px',
        'border': f'2px solid {status_color}',
        'marginTop': '16px'
    })
