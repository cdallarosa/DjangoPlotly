"""
Enhanced Error Message System
Provides user-friendly error messages with recovery suggestions
"""

from dash import html
import dash_bootstrap_components as dbc
from ..config import COLORS, SPACING, TYPOGRAPHY


# Error message templates with recovery suggestions
ERROR_MESSAGES = {
    # Template Upload Errors
    'template_not_found': {
        'title': 'Template File Not Found',
        'message': 'The Excel template could not be read.',
        'suggestions': [
            'Make sure you selected a valid Excel file (.xlsx)',
            'Try downloading a fresh template and filling it out again',
            'Check that the file is not corrupted or password-protected',
        ]
    },

    'missing_columns': {
        'title': 'Missing Required Columns',
        'message': 'The uploaded template is missing required columns.',
        'suggestions': [
            'Required columns: Result ID, Molecule ID, Matrix, Day',
            'Download the latest template to ensure correct format',
            'Do not rename or delete any columns from the template',
        ]
    },

    'invalid_result_ids': {
        'title': 'Invalid Result IDs',
        'message': 'Some Result IDs in your template could not be processed.',
        'suggestions': [
            'Result IDs must be numeric values',
            'Check that Result ID column is formatted as numbers in Excel',
            'Remove any text or special characters from Result ID cells',
        ]
    },

    'no_data': {
        'title': 'No Data Found',
        'message': 'The template appears to be empty or has no valid data rows.',
        'suggestions': [
            'Make sure you filled in sample information in the template',
            'Check that data starts at the correct row (usually row 2)',
            'Verify that no required fields are blank',
        ]
    },

    'missing_summary_config': {
        'title': 'Summary Config Sheet Missing',
        'message': 'Could not find the "Summary Config" sheet in your template.',
        'suggestions': [
            'Download a fresh template - it should have multiple sheets',
            'Do not delete or rename the "Summary Config" sheet',
            'Copy your data to a new template if you modified the structure',
        ]
    },

    # Data Fetching Errors
    'database_connection': {
        'title': 'Database Connection Error',
        'message': 'Could not connect to the database to fetch sample data.',
        'suggestions': [
            'Check your network connection',
            'Verify VPN is connected if required',
            'Wait a moment and try again',
            'Contact IT support if the issue persists',
        ]
    },

    'sample_not_found': {
        'title': 'Sample Data Not Found',
        'message': 'One or more Result IDs could not be found in the database.',
        'suggestions': [
            'Verify Result IDs are correct and exist in Empower',
            'Check that samples have been processed and uploaded',
            'Confirm you have access to view these samples',
            'Use the Sample ID Lookup tool to verify Result IDs',
        ]
    },

    # Analysis Errors
    'no_samples_uploaded': {
        'title': 'No Data Uploaded',
        'message': 'Please upload a template before generating analysis.',
        'suggestions': [
            'Click "Download Template" to get the Excel template',
            'Fill in your sample information',
            'Click "Upload Completed Template"',
        ]
    },

    'peak_detection_failed': {
        'title': 'Peak Detection Failed',
        'message': 'Could not detect peaks in the chromatogram data.',
        'suggestions': [
            'Try adjusting the peak detection settings',
            'Verify the chromatogram data is valid',
            'Check that retention time ranges are reasonable',
            'Consider using manual peak selection mode',
        ]
    },

    'insufficient_timepoints': {
        'title': 'Insufficient Timepoints',
        'message': 'Not enough timepoints found for stability analysis.',
        'suggestions': [
            'Stability analysis requires at least 2 timepoints',
            'Verify you have samples for multiple days (D0, D3, D7)',
            'Check that Matrix and Day columns are filled correctly',
        ]
    },

    # Export Errors
    'export_failed': {
        'title': 'Export Failed',
        'message': 'Could not generate the PowerPoint presentation.',
        'suggestions': [
            'Make sure analysis has been completed first',
            'Check that all required data is present',
            'Try exporting again - this might be a temporary issue',
            'If error persists, try with fewer molecules',
        ]
    },

    'template_load_failed': {
        'title': 'PowerPoint Template Error',
        'message': 'Could not load the PowerPoint template file.',
        'suggestions': [
            'The template file may be missing or corrupted',
            'Contact support to restore the template file',
        ]
    },

    # Settings Errors
    'invalid_settings': {
        'title': 'Invalid Settings',
        'message': 'One or more analysis settings are invalid.',
        'suggestions': [
            'Check that retention time ranges are in correct format (e.g., 4-12)',
            'Verify all numeric values are valid numbers',
            'Reset to default settings if unsure',
        ]
    },

    # Generic Error
    'unexpected_error': {
        'title': 'Unexpected Error',
        'message': 'An unexpected error occurred during processing.',
        'suggestions': [
            'Please try the operation again',
            'If the problem persists, try refreshing the page',
            'Contact support if you continue to see this error',
        ]
    },
}


def create_error_alert(error_key, details=None, additional_suggestions=None):
    """
    Create a user-friendly error alert with recovery suggestions.

    Args:
        error_key: Key from ERROR_MESSAGES dict
        details: Optional additional details to show
        additional_suggestions: Optional list of extra suggestions

    Returns:
        dbc.Alert component with error message
    """
    error_info = ERROR_MESSAGES.get(error_key, ERROR_MESSAGES['unexpected_error'])

    # Build suggestions list
    suggestions = error_info['suggestions'].copy()
    if additional_suggestions:
        suggestions.extend(additional_suggestions)

    suggestions_html = html.Ul([
        html.Li(suggestion, style={
            'marginBottom': SPACING['xs'],
            'fontSize': TYPOGRAPHY['size_sm'],
        }) for suggestion in suggestions
    ], style={
        'marginTop': SPACING['sm'],
        'marginBottom': '0',
        'paddingLeft': SPACING['lg'],
    })

    return dbc.Alert([
        html.Div([
            html.I(className="fas fa-exclamation-triangle", style={
                'marginRight': SPACING['sm'],
                'fontSize': TYPOGRAPHY['size_lg'],
            }),
            html.Strong(error_info['title'], style={
                'fontSize': TYPOGRAPHY['size_md'],
            })
        ], style={
            'display': 'flex',
            'alignItems': 'center',
            'marginBottom': SPACING['sm'],
        }),
        html.P(error_info['message'], style={
            'marginBottom': SPACING['sm'],
            'fontSize': TYPOGRAPHY['size_base'],
        }),
        html.Div([
            details
        ], style={
            'marginBottom': SPACING['sm'],
            'padding': SPACING['sm'],
            'backgroundColor': 'rgba(0, 0, 0, 0.05)',
            'borderRadius': '4px',
            'fontSize': TYPOGRAPHY['size_sm'],
            'fontFamily': 'monospace',
        }) if details else None,
        html.Hr(style={'margin': f"{SPACING['sm']} 0"}),
        html.P("What to try:", style={
            'fontWeight': TYPOGRAPHY['weight_semibold'],
            'marginBottom': SPACING['xs'],
            'fontSize': TYPOGRAPHY['size_sm'],
        }),
        suggestions_html
    ], color="danger", style={
        'marginTop': SPACING['lg'],
        'marginBottom': SPACING['lg'],
    })


def create_warning_alert(title, message, suggestions=None):
    """
    Create a warning alert (less severe than error).

    Args:
        title: Warning title
        message: Warning message
        suggestions: Optional list of suggestions

    Returns:
        dbc.Alert component
    """
    return dbc.Alert([
        html.Div([
            html.I(className="fas fa-exclamation-circle", style={
                'marginRight': SPACING['sm'],
            }),
            html.Strong(title)
        ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': SPACING['sm']}),
        html.P(message),
        html.Ul([
            html.Li(suggestion) for suggestion in (suggestions or [])
        ]) if suggestions else None
    ], color="warning")


def create_success_message(title, message):
    """
    Create a success message alert.

    Args:
        title: Success title
        message: Success message

    Returns:
        dbc.Alert component
    """
    return dbc.Alert([
        html.Div([
            html.I(className="fas fa-check-circle", style={
                'marginRight': SPACING['sm'],
            }),
            html.Strong(title)
        ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': SPACING['xs']}),
        html.P(message, style={'marginBottom': '0'})
    ], color="success")


def create_info_message(title, message):
    """
    Create an info message alert.

    Args:
        title: Info title
        message: Info message

    Returns:
        dbc.Alert component
    """
    return dbc.Alert([
        html.Div([
            html.I(className="fas fa-info-circle", style={
                'marginRight': SPACING['sm'],
            }),
            html.Strong(title)
        ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': SPACING['xs']}),
        html.P(message, style={'marginBottom': '0'})
    ], color="info")
