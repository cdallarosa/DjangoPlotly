"""PNG Export Callback"""


def create_png_export_callback():
    """Return the PNG export callback code as a string"""
    return '''

@app.callback(
    Output('download-png-data', 'data'),
    Input({'type': 'export-png-btn', 'index': dash.dependencies.ALL}, 'n_clicks'),
    State({'type': 'plot-figure-store', 'index': dash.dependencies.ALL}, 'data'),
    prevent_initial_call=True
)
def export_plot_as_png(n_clicks_list, figure_list):
    """Export individual plot as PNG using pattern-matching callback"""
    from dash import callback_context

    if not callback_context.triggered:
        raise PreventUpdate

    # Find which button was clicked
    triggered_id = callback_context.triggered[0]['prop_id']
    if not triggered_id or '.n_clicks' not in triggered_id:
        raise PreventUpdate

    # Extract the index of the clicked button
    import json
    button_id = json.loads(triggered_id.split('.')[0])
    plot_index = button_id['index']

    # Find the corresponding figure in the list
    # The index in the list corresponds to plot_number - 1
    figure = None
    if 0 <= plot_index - 1 < len(figure_list):
        figure = figure_list[plot_index - 1]

    if not figure:
        print(f"No figure found for plot index {plot_index}")
        raise PreventUpdate

    # Convert Plotly figure to PNG using kaleido
    try:
        import plotly.graph_objects as go
        fig_obj = go.Figure(figure)
        img_bytes = fig_obj.to_image(format='png', width=1400, height=1400, scale=2)

        # Base64 encode
        content_base64 = base64.b64encode(img_bytes).decode('utf-8')

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        return {
            'content': content_base64,
            'filename': f'plot_{plot_index}_{timestamp}.png',
            'type': 'image/png',
            'base64': True
        }
    except Exception as e:
        print(f'Error exporting PNG: {e}')
        import traceback
        traceback.print_exc()
        raise PreventUpdate
'''
