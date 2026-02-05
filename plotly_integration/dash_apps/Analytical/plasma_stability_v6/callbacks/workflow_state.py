"""
Workflow State Tracking Callbacks
Updates the workflow stepper as users progress through the app
"""

from dash import Input, Output, State, html, no_update
from ..components.workflow_stepper import create_workflow_stepper


def register_workflow_state_callbacks(app):
    """
    Register callbacks to track and update workflow progress.

    Workflow steps:
    0: Download Template (initial state)
    1: Upload Data (user needs to upload)
    2: Analysis (auto-generates on upload)
    3: Export Results (after analysis complete, export button visible)

    Note: Settings is optional and not in workflow
    """

    @app.callback(
        Output('workflow-stepper', 'children'),
        [
            Input('template-data-store', 'data'),
            Input('analysis-results-store', 'data'),
        ],
        prevent_initial_call=True
    )
    def update_workflow_stepper(template_data, analysis_data):
        """
        Update workflow stepper based on current app state.

        Args:
            template_data: Uploaded template data
            analysis_data: Analysis results

        Returns:
            Updated workflow stepper component with proper step activation
        """
        # Determine current step based on workflow progress
        # Logic: Show the NEXT action the user should take

        if analysis_data is not None:
            # Analysis complete → Next: Export PowerPoint
            current_step = 3
        elif template_data is not None:
            # Template uploaded → Analysis auto-generates (step 2)
            current_step = 2
        else:
            # Nothing uploaded yet → Next: Upload Template (Download is always available)
            current_step = 1

        # Return updated stepper
        return create_workflow_stepper(current_step=current_step)
