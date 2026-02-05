"""
Callbacks for UPFB Purification Tracking Dashboard.
"""

from dash import Input, Output, State, callback_context
from dash.exceptions import PreventUpdate

from ..utils.data_helpers import refresh_upfb_data


def register_callbacks(app):
    """
    Register all callbacks for the UPFB Purification Tracking Dashboard.

    Args:
        app: DjangoDash app instance
    """

    @app.callback(
        [
            Output('upfb-purification-table', 'data'),
            Output('total-upfbs-count', 'children'),
            Output('proa-complete-count', 'children'),
            Output('psec-complete-count', 'children'),
            Output('pd-complete-count', 'children'),
            Output('upfb-toast', 'is_open'),
            Output('upfb-toast', 'children'),
            Output('upfb-toast', 'header'),
            Output('upfb-toast', 'icon'),
        ],
        [
            Input('refresh-upfb-data-btn', 'n_clicks'),
            Input('upfb-purification-table', 'id'),  # Trigger on page load
        ],
        prevent_initial_call=False,
    )
    def load_upfb_data(refresh_clicks, table_id):
        """
        Load UPFB purification data into the table.

        This callback is triggered:
        1. On page load (initial call)
        2. When the refresh button is clicked

        Args:
            refresh_clicks: Number of times refresh button clicked
            table_id: Table component ID (used to trigger on page load)

        Returns:
            Tuple of (table_data, total_count, proa_count, psec_count, pd_count,
                     toast_open, toast_message, toast_header, toast_icon)
        """
        # Determine which input triggered the callback
        triggered_by_refresh = False
        try:
            ctx = callback_context
            if ctx.triggered:
                triggered_id = ctx.triggered[0]['prop_id'].split('.')[0]
                triggered_by_refresh = triggered_id == 'refresh-upfb-data-btn'
        except (LookupError, RuntimeError):
            # Context not available on initial call
            triggered_by_refresh = False

        try:
            # Get fresh data from database
            data = refresh_upfb_data()

            # Calculate summary statistics
            total_count = len(data)
            proa_complete = sum(1 for row in data if row.get('protein_a_step', '') != '')
            psec_complete = sum(1 for row in data if row.get('psec_step', '') != '')
            pd_complete = sum(1 for row in data if row.get('pd_number', '') != '' and row.get('mp', '-') != '-')

            # Prepare toast notification
            if triggered_by_refresh:
                toast_open = True
                toast_message = f"Loaded {total_count} UPFB records successfully!"
                toast_header = "Data Refreshed"
                toast_icon = "success"
            else:
                # Don't show toast on initial page load
                toast_open = False
                toast_message = ""
                toast_header = "Notification"
                toast_icon = "info"

            return (
                data,
                str(total_count),
                str(proa_complete),
                str(psec_complete),
                str(pd_complete),
                toast_open,
                toast_message,
                toast_header,
                toast_icon,
            )

        except Exception as e:
            # Handle errors gracefully
            error_message = f"Error loading data: {str(e)}"
            print(f"ERROR in load_upfb_data: {error_message}")

            return (
                [],  # Empty data
                "0",  # Zero counts
                "0",
                "0",
                "0",
                True,  # Show toast
                error_message,
                "Error",
                "danger",
            )

    @app.callback(
        Output('loading-output', 'children'),
        [Input('upfb-purification-table', 'data')],
    )
    def update_loading_state(data):
        """
        Update loading state indicator.

        Args:
            data: Table data

        Returns:
            Empty string (just used to trigger loading spinner)
        """
        return ""
