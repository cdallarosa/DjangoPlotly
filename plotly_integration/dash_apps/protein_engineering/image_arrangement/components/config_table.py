"""
Configuration DataTable Component
Defines the editable table for configuring image arrangements
"""

from dash import dash_table, html
import dash_bootstrap_components as dbc

# Phase options for dropdown
PHASE_OPTIONS = [
    "Sequence Design",
    "Plasmid Design",
    "Transfection Purification",
    "UCOE Clone",
    "CLD Development"
]

# Table styling
TABLE_STYLE_CELL = {
    'textAlign': 'left',
    'padding': '10px',
    'fontSize': '14px',
    'fontFamily': 'Arial, sans-serif'
}

TABLE_STYLE_HEADER = {
    'backgroundColor': '#007bff',
    'color': 'white',
    'fontWeight': 'bold',
    'textAlign': 'center',
    'padding': '12px'
}

TABLE_STYLE_DATA = {
    'backgroundColor': 'white',
    'color': 'black',
    'border': '1px solid #dee2e6'
}

TABLE_STYLE_DATA_CONDITIONAL = [
    {
        'if': {'row_index': 'odd'},
        'backgroundColor': '#f8f9fa'
    }
]


def create_config_table():
    """
    Create the configuration DataTable component

    Returns:
        dash_table.DataTable: The configured DataTable component
    """
    return dash_table.DataTable(
        id='image-config-table',
        columns=[
            {
                'name': 'Molecule ID',
                'id': 'molecule_id',
                'type': 'text',
                'editable': True
            },
            {
                'name': 'Phase',
                'id': 'phase',
                'presentation': 'dropdown',
                'editable': True
            },
            {
                'name': 'Project ID',
                'id': 'project_id',
                'type': 'text',
                'editable': True
            },
            {
                'name': 'Group',
                'id': 'group',
                'type': 'text',
                'editable': True
            },
            {
                'name': 'Subset',
                'id': 'subset',
                'type': 'text',
                'editable': True
            },
            {
                'name': 'Notes',
                'id': 'notes',
                'type': 'text',
                'editable': True
            }
        ],
        data=[],  # Start with empty data
        dropdown={
            'phase': {
                'options': [{'label': phase, 'value': phase} for phase in PHASE_OPTIONS]
            }
        },
        editable=True,
        row_deletable=True,
        style_cell=TABLE_STYLE_CELL,
        style_header=TABLE_STYLE_HEADER,
        style_data=TABLE_STYLE_DATA,
        style_data_conditional=TABLE_STYLE_DATA_CONDITIONAL,
        style_table={
            'overflowX': 'auto',
            'maxHeight': '400px',
            'overflowY': 'auto'
        },
        page_action='none',  # Show all rows
        fixed_rows={'headers': True}
    )


def create_table_controls():
    """
    Create control buttons for the DataTable

    Returns:
        dbc.Row: Row containing control buttons
    """
    return dbc.Row([
        dbc.Col([
            dbc.Button(
                [html.I(className="fas fa-plus me-2"), "Add Row"],
                id='add-row-btn',
                color='primary',
                className='me-2'
            ),
            dbc.Button(
                [html.I(className="fas fa-file-import me-2"), "Load Sample Data"],
                id='load-sample-btn',
                color='secondary',
                className='me-2'
            ),
            dbc.Button(
                [html.I(className="fas fa-trash me-2"), "Clear All"],
                id='clear-table-btn',
                color='danger',
                outline=True
            )
        ], width=12)
    ], className='mb-3')


def get_sample_data():
    """
    Get sample data for demonstration purposes

    Returns:
        list: Sample data rows
    """
    return [
        {
            'molecule_id': 'SI_205X1',
            'phase': 'Sequence Design',
            'project_id': 'P001',
            'group': 'Standard',
            'subset': 'A',
            'notes': 'Control - Original design'
        },
        {
            'molecule_id': 'SI_205X2',
            'phase': 'Sequence Design',
            'project_id': 'P001',
            'group': 'Variant',
            'subset': 'A',
            'notes': 'Modified CDR1'
        },
        {
            'molecule_id': 'SI_205X3',
            'phase': 'Sequence Design',
            'project_id': 'P001',
            'group': 'Variant',
            'subset': 'A',
            'notes': 'Modified CDR2'
        },
        {
            'molecule_id': 'SI_206X1',
            'phase': 'Plasmid Design',
            'project_id': 'P002',
            'group': 'Standard',
            'subset': 'B',
            'notes': 'Vector control'
        },
        {
            'molecule_id': 'SI_206X2',
            'phase': 'Plasmid Design',
            'project_id': 'P002',
            'group': 'Variant',
            'subset': 'B',
            'notes': 'Optimized expression'
        }
    ]
