"""
Set Management Callbacks
Handles saving, loading, and deleting configuration sets
"""

from dash import callback, Input, Output, State, no_update
from dash.exceptions import PreventUpdate
import json
from datetime import datetime


def register_callbacks(app):
    """Register set management callbacks"""

    @app.callback(
        Output('saved-sets-dropdown', 'options'),
        [Input('save-set-btn', 'n_clicks'),
         Input('delete-set-btn', 'n_clicks')],
        prevent_initial_call=False
    )
    def refresh_saved_sets_list(save_clicks, delete_clicks):
        """
        Refresh the list of saved configuration sets
        Called on app load and after save/delete operations

        Returns:
            List of dropdown options with set name, creation date
        """
        try:
            # Import Django model
            import sys
            import os
            import django

            # Add Django project to path
            django_project_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
            if django_project_path not in sys.path:
                sys.path.insert(0, django_project_path)

            # Setup Django
            os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
            django.setup()

            from plotly_integration.models import ImageArrangementSet

            # Get all saved sets
            saved_sets = ImageArrangementSet.objects.all().order_by('-created_date')

            # Create dropdown options
            options = [
                {
                    'label': f"{s.set_name} ({s.created_date.strftime('%Y-%m-%d %H:%M')})",
                    'value': s.set_name
                }
                for s in saved_sets
            ]

            return options

        except Exception as e:
            print(f"Error loading saved sets: {e}")
            return []

    @app.callback(
        [Output('table-alert', 'children', allow_duplicate=True),
         Output('table-alert', 'color', allow_duplicate=True),
         Output('table-alert', 'is_open', allow_duplicate=True),
         Output('new-set-name-input', 'value')],
        [Input('save-set-btn', 'n_clicks')],
        [State('new-set-name-input', 'value'),
         State('table-data-store', 'data'),
         State('layout-mode-store', 'data')],
        prevent_initial_call=True
    )
    def save_configuration_set(n_clicks, set_name, table_data, layout_mode):
        """
        Save the current configuration as a named set

        Args:
            n_clicks: Number of clicks on save button
            set_name: Name for the configuration set
            table_data: Current table configuration
            layout_mode: Current layout mode

        Returns:
            Tuple of (alert_msg, alert_color, alert_open, clear_input)
        """
        if not n_clicks:
            raise PreventUpdate

        if not set_name or not set_name.strip():
            return (
                "Please enter a name for the configuration set.",
                "warning",
                True,
                no_update
            )

        if not table_data:
            return (
                "No configuration to save. Please configure images first.",
                "warning",
                True,
                no_update
            )

        try:
            # Import Django model
            import sys
            import os
            import django

            # Add Django project to path
            django_project_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
            if django_project_path not in sys.path:
                sys.path.insert(0, django_project_path)

            # Setup Django
            os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
            django.setup()

            from plotly_integration.models import ImageArrangementSet

            # Check if set with this name already exists
            existing_set = ImageArrangementSet.objects.filter(set_name=set_name.strip()).first()

            if existing_set:
                # Update existing set
                existing_set.configuration_data = table_data
                existing_set.layout_mode = layout_mode
                existing_set.modified_date = datetime.now()
                existing_set.save()

                return (
                    f"Configuration set '{set_name}' updated successfully!",
                    "success",
                    True,
                    ""  # Clear input
                )
            else:
                # Create new set
                new_set = ImageArrangementSet(
                    set_name=set_name.strip(),
                    configuration_data=table_data,
                    layout_mode=layout_mode
                )
                new_set.save()

                return (
                    f"Configuration set '{set_name}' saved successfully!",
                    "success",
                    True,
                    ""  # Clear input
                )

        except Exception as e:
            print(f"Error saving configuration set: {e}")
            import traceback
            traceback.print_exc()
            return (
                f"Error saving configuration: {str(e)}",
                "danger",
                True,
                no_update
            )

    @app.callback(
        [Output('table-data-store', 'data', allow_duplicate=True),
         Output('image-config-table', 'data', allow_duplicate=True),
         Output('layout-mode-radio', 'value', allow_duplicate=True),
         Output('table-alert', 'children', allow_duplicate=True),
         Output('table-alert', 'color', allow_duplicate=True),
         Output('table-alert', 'is_open', allow_duplicate=True)],
        [Input('load-set-btn', 'n_clicks')],
        [State('saved-sets-dropdown', 'value')],
        prevent_initial_call=True
    )
    def load_configuration_set(n_clicks, selected_set_name):
        """
        Load a saved configuration set

        Args:
            n_clicks: Number of clicks on load button
            selected_set_name: Name of the selected set

        Returns:
            Tuple of (table_data_store, table_data, layout_mode, alert_msg, alert_color, alert_open)
        """
        if not n_clicks:
            raise PreventUpdate

        if not selected_set_name:
            return (
                no_update,
                no_update,
                no_update,
                "Please select a configuration set to load.",
                "warning",
                True
            )

        try:
            # Import Django model
            import sys
            import os
            import django

            # Add Django project to path
            django_project_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
            if django_project_path not in sys.path:
                sys.path.insert(0, django_project_path)

            # Setup Django
            os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
            django.setup()

            from plotly_integration.models import ImageArrangementSet

            # Load the set
            saved_set = ImageArrangementSet.objects.filter(set_name=selected_set_name).first()

            if not saved_set:
                return (
                    no_update,
                    no_update,
                    no_update,
                    f"Configuration set '{selected_set_name}' not found.",
                    "danger",
                    True
                )

            # Return the loaded configuration
            return (
                saved_set.configuration_data,
                saved_set.configuration_data,
                saved_set.layout_mode,
                f"Configuration set '{selected_set_name}' loaded successfully!",
                "success",
                True
            )

        except Exception as e:
            print(f"Error loading configuration set: {e}")
            import traceback
            traceback.print_exc()
            return (
                no_update,
                no_update,
                no_update,
                f"Error loading configuration: {str(e)}",
                "danger",
                True
            )

    @app.callback(
        [Output('table-alert', 'children', allow_duplicate=True),
         Output('table-alert', 'color', allow_duplicate=True),
         Output('table-alert', 'is_open', allow_duplicate=True),
         Output('saved-sets-dropdown', 'value', allow_duplicate=True)],
        [Input('delete-set-btn', 'n_clicks')],
        [State('saved-sets-dropdown', 'value')],
        prevent_initial_call=True
    )
    def delete_configuration_set(n_clicks, selected_set_name):
        """
        Delete a saved configuration set

        Args:
            n_clicks: Number of clicks on delete button
            selected_set_name: Name of the selected set to delete

        Returns:
            Tuple of (alert_msg, alert_color, alert_open, clear_dropdown)
        """
        if not n_clicks:
            raise PreventUpdate

        if not selected_set_name:
            return (
                "Please select a configuration set to delete.",
                "warning",
                True,
                no_update
            )

        try:
            # Import Django model
            import sys
            import os
            import django

            # Add Django project to path
            django_project_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
            if django_project_path not in sys.path:
                sys.path.insert(0, django_project_path)

            # Setup Django
            os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
            django.setup()

            from plotly_integration.models import ImageArrangementSet

            # Delete the set
            deleted_count = ImageArrangementSet.objects.filter(set_name=selected_set_name).delete()[0]

            if deleted_count > 0:
                return (
                    f"Configuration set '{selected_set_name}' deleted successfully!",
                    "success",
                    True,
                    None  # Clear dropdown selection
                )
            else:
                return (
                    f"Configuration set '{selected_set_name}' not found.",
                    "warning",
                    True,
                    no_update
                )

        except Exception as e:
            print(f"Error deleting configuration set: {e}")
            import traceback
            traceback.print_exc()
            return (
                f"Error deleting configuration: {str(e)}",
                "danger",
                True,
                no_update
            )
