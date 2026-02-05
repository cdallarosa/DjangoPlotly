"""
Workflow Stepper Component
Interactive workflow guidance - click steps to perform actions
"""

from dash import html, dcc
import dash_bootstrap_components as dbc
from ..config import COLORS, SPACING, TYPOGRAPHY, RADIUS


def create_workflow_stepper(current_step=0):
    """
    Create a VISUAL workflow stepper showing progress through the app.

    This is a purely visual indicator - functional buttons are located in the main layout.

    Steps:
    0: Download Template (user clicks download button in main layout)
    1: Upload Data (user uses upload area in main layout)
    2: Analysis (auto-generates on upload)
    3: Export Results (user clicks export button in main layout)

    Note: Settings is optional and accessed via separate button

    Args:
        current_step: Index of the current step (0-3)

    Returns:
        html.Div containing the visual workflow stepper
    """

    steps = [
        {'label': 'Download', 'icon': 'fa-download', 'description': 'Get Excel template', 'id': 'workflow-step-0'},
        {'label': 'Upload', 'icon': 'fa-upload', 'description': 'Upload your data', 'id': 'workflow-step-1'},
        {'label': 'Analysis', 'icon': 'fa-chart-line', 'description': 'Auto-generates', 'id': 'workflow-step-2'},
        {'label': 'Export', 'icon': 'fa-file-powerpoint', 'description': 'Export PowerPoint', 'id': 'workflow-step-3'},
    ]

    step_elements = []

    for idx, step in enumerate(steps):
        # Determine step state
        if idx < current_step:
            # Completed step
            state = 'completed'
            bg_color = COLORS['success']
            text_color = COLORS['white']
            border_color = COLORS['success']
            is_clickable = True
        elif idx == current_step:
            # Active step - clickable
            state = 'active'
            bg_color = COLORS['primary']
            text_color = COLORS['white']
            border_color = COLORS['primary']
            is_clickable = True
        else:
            # Pending step - not clickable yet
            state = 'pending'
            bg_color = COLORS['gray_100']
            text_color = COLORS['text_secondary']
            border_color = COLORS['border_medium']
            is_clickable = False

        # Step indicator styling (purely visual, compact)
        step_button_style = {
            'width': '40px',
            'height': '40px',
            'borderRadius': RADIUS['full'],
            'backgroundColor': bg_color,
            'border': f"2px solid {border_color}",
            'display': 'flex',
            'alignItems': 'center',
            'justifyContent': 'center',
            'color': text_color,
            'position': 'relative',
            'zIndex': '2',
            'transition': 'all 0.3s ease-in-out',
            'cursor': 'default',
            'opacity': '1' if is_clickable else '0.5',
            'boxShadow': f"0 2px 8px {COLORS['primary']}30" if state == 'active' else '0 1px 3px rgba(0,0,0,0.1)',
        }

        # Create the button content
        button_icon = html.I(
            className=f"fas {step['icon']}" if state != 'completed' else "fas fa-check",
            style={'fontSize': '16px'}
        )

        # Create visual indicator (div, not button - purely visual)
        step_button = html.Div(
            button_icon,
            id=step['id'],
            style=step_button_style,
            className='workflow-step-indicator'
        )

        # Step label (compact)
        step_label = html.Div([
            html.Div(step['label'], style={
                'fontWeight': TYPOGRAPHY['weight_bold'] if state == 'active' else TYPOGRAPHY['weight_semibold'],
                'fontSize': TYPOGRAPHY['size_sm'],
                'color': COLORS['text_primary'] if state != 'pending' else COLORS['text_secondary'],
                'marginBottom': '2px',
            }),
            html.Div(step['description'], style={
                'fontSize': '11px',
                'color': COLORS['text_tertiary'],
            })
        ], style={
            'marginTop': SPACING['xs'],
            'textAlign': 'center',
        })

        # Connector line (except for last step, thinner)
        if idx < len(steps) - 1:
            connector = html.Div(style={
                'flex': '1',
                'height': '2px',
                'backgroundColor': COLORS['success'] if idx < current_step else COLORS['border_light'],
                'position': 'absolute',
                'top': '20px',  # Center of smaller circle
                'left': '50%',
                'right': '-50%',
                'zIndex': '1',
                'transition': 'background-color 0.3s ease-in-out',
            })
        else:
            connector = None

        # Step container
        step_container = html.Div([
            html.Div([
                step_button,
                connector
            ], style={
                'position': 'relative',
                'display': 'flex',
                'alignItems': 'center',
                'justifyContent': 'center',
            }),
            step_label
        ], style={
            'flex': '1',
            'display': 'flex',
            'flexDirection': 'column',
            'alignItems': 'center',
            'position': 'relative',
        })

        step_elements.append(step_container)

    return html.Div([
        html.Div([
            html.H5("Workflow", style={
                'textAlign': 'center',
                'marginBottom': SPACING['xs'],
                'color': COLORS['text_primary'],
                'fontWeight': TYPOGRAPHY['weight_bold'],
                'fontSize': TYPOGRAPHY['size_base']
            }),
            html.Div(step_elements, style={
                'display': 'flex',
                'justifyContent': 'space-between',
                'alignItems': 'flex-start',
                'maxWidth': '700px',
                'margin': '0 auto',
                'padding': f"0 {SPACING['lg']}",
            })
        ], style={'padding': f"{SPACING['md']} 0 {SPACING['sm']} 0"})
    ], id='workflow-stepper', style={
        'backgroundColor': COLORS['bg_secondary'],
        'marginBottom': SPACING['md'],
        'borderBottom': f"1px solid {COLORS['border_light']}",
    })


# Helper component for workflow progress bar (alternative simpler design)
def create_progress_bar(current_step=0, total_steps=5):
    """
    Create a simple progress bar for workflow.

    Args:
        current_step: Current step number (0-indexed)
        total_steps: Total number of steps

    Returns:
        html.Div containing progress bar
    """
    progress_percentage = ((current_step + 1) / total_steps) * 100

    return html.Div([
        html.Div([
            html.Span(f"Step {current_step + 1} of {total_steps}", style={
                'fontSize': TYPOGRAPHY['size_sm'],
                'fontWeight': TYPOGRAPHY['weight_medium'],
                'color': COLORS['text_secondary'],
            })
        ], style={'marginBottom': SPACING['sm']}),
        html.Div([
            html.Div(style={
                'width': f"{progress_percentage}%",
                'height': '100%',
                'backgroundColor': COLORS['primary'],
                'borderRadius': RADIUS['full'],
                'transition': 'width 0.3s ease-in-out',
            })
        ], style={
            'width': '100%',
            'height': '8px',
            'backgroundColor': COLORS['gray_200'],
            'borderRadius': RADIUS['full'],
            'overflow': 'hidden',
        })
    ], style={
        'marginBottom': SPACING['section_margin'],
    })
