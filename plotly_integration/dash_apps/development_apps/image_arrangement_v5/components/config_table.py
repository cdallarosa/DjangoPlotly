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
                'name': 'Project ID',
                'id': 'project_id',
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
                'name': 'Annotations',
                'id': 'notes',
                'type': 'text',
                'editable': True
            }
        ],
        data=get_sample_data(),  # Start with sample data loaded
        dropdown={
            'phase': {
                'options': [{'label': phase, 'value': phase} for phase in PHASE_OPTIONS]
            }
        },
        editable=True,
        row_deletable=True,
        row_selectable='multi',  # Enable row selection for comparison mode
        selected_rows=[0],  # Pre-select first row as control
        style_cell=TABLE_STYLE_CELL,
        style_cell_conditional=[
            {
                'if': {'column_id': 'select-all'},
                'display': 'none'  # Hide the select-all checkbox
            }
        ],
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
                [html.I(className="fas fa-layer-group me-2"), "Load Multi-Group Data"],
                id='load-multi-group-btn',
                color='info',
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
    Get sample data for demonstration purposes (single group)

    Returns:
        list: Sample data rows
    """
    return [
        # Group 1: K-1 EGFR (Cetux.) Alternatives
        {
            'project_id': 'SI-207X6',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'K-1 (Cetux.)',
            'notes': 'Control - Original design',
            'molecule_id': 'SI-207X6'
        },
        {
            'project_id': 'SI-207X3',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv H-L',
            'notes': 'Modified CDR1',
            'molecule_id': 'SI-207X3'
        },
        {
            'project_id': 'SI-207X4',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv H-L',
            'notes': 'Modified CDR2',
            'molecule_id': 'SI-207X4'
        },
        {
            'project_id': 'SI-207X5',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv H-L',
            'notes': 'Vector control',
            'molecule_id': 'SI-207X5'
        },
        {
            'project_id': 'SI-207X10',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv L-H',
            'notes': 'Optimized expression',
            'molecule_id': 'SI-207X10'
        },
        {
            'project_id': 'SI-207X7',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv L-H',
            'notes': 'Optimized expression',
            'molecule_id': 'SI-207X7'
        },
        {
            'project_id': 'SI-207X8',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv L-H',
            'notes': 'Optimized expression',
            'molecule_id': 'SI-207X8'
        },
        {
            'project_id': 'SI-207X9',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv L-H',
            'notes': 'Optimized expression',
            'molecule_id': 'SI-207X9'
        },
        {
            'project_id': 'SI-212X1',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv L-H',
            'notes': 'Optimized expression',
            'molecule_id': 'SI-212X1'
        }
    ]


def get_multi_group_sample_data():
    """
    Get multi-group sample data for demonstration purposes (4 groups)

    Returns:
        list: Sample data rows with multiple groups
    """
    return [
        # Group 1: K-1 EGFR (Cetux.) Alternatives
        {
            'project_id': 'SI-207X6',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'K-1 (Cetux.)',
            'notes': 'Control - Original design',
            'molecule_id': 'SI-207X6'
        },
        {
            'project_id': 'SI-207X3',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv H-L',
            'notes': 'Modified CDR1',
            'molecule_id': 'SI-207X3'
        },
        {
            'project_id': 'SI-207X4',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv H-L',
            'notes': 'Modified CDR2',
            'molecule_id': 'SI-207X4'
        },
        {
            'project_id': 'SI-207X5',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv H-L',
            'notes': 'Vector control',
            'molecule_id': 'SI-207X5'
        },
        {
            'project_id': 'SI-207X10',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv L-H',
            'notes': 'Optimized expression',
            'molecule_id': 'SI-207X10'
        },
        {
            'project_id': 'SI-207X7',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv L-H',
            'notes': 'Optimized expression',
            'molecule_id': 'SI-207X7'
        },
        {
            'project_id': 'SI-207X8',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv L-H',
            'notes': 'Optimized expression',
            'molecule_id': 'SI-207X8'
        },
        {
            'project_id': 'SI-207X9',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv L-H',
            'notes': 'Optimized expression',
            'molecule_id': 'SI-207X9'
        },
        {
            'project_id': 'SI-212X1',
            'phase': 'Sequence Design',
            'group': 'K-1 EGFR (Cetux.) Alternatives',
            'subset': 'Cetux, scFv L-H',
            'notes': 'Optimized expression',
            'molecule_id': 'SI-212X1'
        },
        # Group 2: K-2 EGFR (Cetux.) Alternatives
        {
            'project_id': 'SI-207T3',
            'phase': 'Sequence Design',
            'group': 'K-2 EGFR (Cetux.) Alternatives',
            'subset': 'K-2 (Cetux.)',
            'notes': 'Control - Kd = 1.050',
            'molecule_id': 'SI-207T3'
        },
        {
            'project_id': 'SI-207T4',
            'phase': 'Sequence Design',
            'group': 'K-2 EGFR (Cetux.) Alternatives',
            'subset': 'K-2 (Cetux.)',
            'notes': 'Kd = 1.050',
            'molecule_id': 'SI-207T4'
        },
        # Group 3: K-3 EGFR (Cetux.) Alternatives
        {
            'project_id': 'SI-207T5',
            'phase': 'Sequence Design',
            'group': 'K-3 EGFR (Cetux.) Alternatives',
            'subset': 'K-3 (Cetux.)',
            'notes': 'Control - Kd = 1.050',
            'molecule_id': 'SI-207T5'
        },
        {
            'project_id': 'SI-207T6',
            'phase': 'Sequence Design',
            'group': 'K-3 EGFR (Cetux.) Alternatives',
            'subset': 'K-3 (Cetux.)',
            'notes': 'Kd = 1.050',
            'molecule_id': 'SI-207T6'
        },
        # Group 4: K-9 EGFR (Cetux.) Alternatives
        {
            'project_id': 'SI-207X19',
            'phase': 'Sequence Design',
            'group': 'K-9 EGFR (Cetux.) Alternatives',
            'subset': 'K-9 (Cetux.)',
            'notes': 'Control - Kd = 1.050',
            'molecule_id': 'SI-207X19'
        },
        {
            'project_id': 'SI-207X20',
            'phase': 'Sequence Design',
            'group': 'K-9 EGFR (Cetux.) Alternatives',
            'subset': 'K-9 (Cetux.)',
            'notes': 'Kd = 1.050',
            'molecule_id': 'SI-207X20'
        }
    ]
