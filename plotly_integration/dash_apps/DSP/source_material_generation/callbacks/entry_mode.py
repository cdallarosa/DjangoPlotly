"""Callbacks for switching between entry modes (Single, Bulk)."""
from dash import Input, Output
from dash.exceptions import PreventUpdate
from ..entry_mode_layouts import (
    create_single_entry_layout,
    create_bulk_entry_layout
)


def register_entry_mode_callbacks(app):
    """Register callbacks for entry mode switching."""

    @app.callback(
        Output("sm-gen-entry-mode-container", "children"),
        Output("sm-gen-mode-help-text", "children"),
        Input("sm-gen-entry-mode", "value"),
        prevent_initial_call=False
    )
    def switch_entry_mode(mode):
        """
        Switch between single and bulk entry modes.

        Args:
            mode: "single" or "bulk"

        Returns:
            Tuple of (layout, help_text)
        """
        if mode == "bulk":
            return (
                create_bulk_entry_layout(),
                "Create multiple source materials at once - paste from Excel or enter manually"
            )
        else:  # single
            return (
                create_single_entry_layout(),
                "Create one source material at a time"
            )
