# Molecular Image Arrangement Tool

A Dash application for arranging and comparing molecular images with grouping, phases, and annotations.

## Features

- **Editable Configuration Table**: Set up your images with metadata (Molecule ID, Phase, Project ID, Group, Subset, Notes)
- **Visual Layout Generation**: Automatically generates a grouped visual layout from your table configuration
- **Grid View**: View all images organized by groups and subsets
- **Comparison Mode**: Select and compare multiple images side-by-side
- **Statistics Dashboard**: Real-time stats on images, groups, phases, and projects
- **Export Functionality**: Export configuration as CSV or JSON (PDF/Image export coming soon)
- **Modal Preview**: Click any image for full-size preview with metadata

## Project Phases Supported

- Sequence Design
- Plasmid Design
- Transfection Purification
- UCOE Clone
- CLD Development

## How to Use

### 1. Configure Images

- Click "Add Row" to add new entries
- Fill in the required fields:
  - **Molecule ID**: The identifier (e.g., SI_205X1)
  - **Phase**: Select from dropdown
  - **Project ID**: Your project identifier
  - **Group**: Main grouping (e.g., "Standard", "Variant")
  - **Subset**: Sub-grouping within the group
  - **Notes**: Optional annotations

### 2. Load Sample Data

- Click "Load Sample Data" to see an example configuration
- This will populate the table with sample molecules

### 3. Generate Layout

- Click "Generate Layout" to create the visual display
- Images are fetched from: `http://fs2.systimmune.net/imgs/{molecule_id}.png`
- Images are grouped by Group → Subset

### 4. View Modes

- **Grid View**: Default view showing all images in grouped cards
- **Comparison View**: Select images using checkboxes to compare side-by-side

### 5. Export

- **Export as PDF**: Saves configuration as CSV (PDF with images coming soon)
- **Export as Image**: Saves configuration as JSON (screenshot export coming soon)

## Installation

### Requirements

```bash
pip install dash dash-bootstrap-components
```

### Running the App

From the parent directory:

```bash
python run_image_arrangement.py
```

Or directly:

```bash
python -m image_arrangement.app
```

Then open your browser to: `http://127.0.0.1:8050`

## File Structure

```
image_arrangement/
├── app.py                      # Main application file
├── layout.py                   # Layout definition
├── callbacks/
│   ├── __init__.py            # Callback registration
│   ├── table_management.py    # Table operations
│   ├── image_generation.py    # Layout generation
│   ├── comparison_mode.py     # Comparison view
│   └── export_layout.py       # Export functionality
├── components/
│   ├── config_table.py        # DataTable component
│   ├── image_display.py       # Image display components
│   └── controls.py            # Control buttons
└── utils/
    └── layout_helpers.py      # Helper functions
```

## Image URL Pattern

Images are fetched using the pattern:
```
http://fs2.systimmune.net/imgs/{molecule_id}.png
```

Based on the `molecule_id` entered in the table.

## Tips

- Use consistent naming for Groups and Subsets to keep images organized
- The Phase field uses a dropdown for consistency
- Notes field supports any text for annotations
- Click on any image in the layout for a full-size preview
- Use the statistics panel to track your configuration

## Future Enhancements

- [ ] True PDF export with embedded images
- [ ] Screenshot/image export of the layout
- [ ] Drag-and-drop reordering
- [ ] Save/load configurations from database
- [ ] Zoom and pan controls for comparison mode
- [ ] Annotation overlay on images
