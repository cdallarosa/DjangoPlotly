# UPFB Purification Tracking Dashboard

## Overview

This Dash application provides comprehensive tracking of UPFB (Upstream Fed Batch) vessels through their downstream purification steps, automatically linking to DN assignments and output PD samples with SEC analytical results.

## Features

- **Automatic Data Lookup**: Automatically retrieves and displays:
  - Protein A (ProA) purification step DN# and date
  - PSEC purification step DN# and date
  - Output PD sample IDs with concentration and SEC metrics

- **Comprehensive Display**: Shows all UPFB records with:
  - Project ID
  - Fed batch volume
  - Purification step details (DN# and dates)
  - PD sample information
  - SEC results (%HMW, %MP, %LMW)

- **Real-time Refresh**: Manual refresh button to reload data from database

- **Summary Statistics**: Dashboard cards showing:
  - Total UPFB count
  - Number with ProA step complete
  - Number with PSEC step complete
  - Number with complete PD# and SEC data

- **Visual Indicators**: Color-coded cells to highlight missing data
  - Yellow: Missing ProA or PSEC data
  - Red: Missing PD# data

- **Interactive Features**:
  - Row selection
  - Column filtering (native)
  - Multi-column sorting
  - Pagination (25 rows per page)

## Architecture

### Directory Structure
```
plasma_stability/
├── __init__.py
├── upfb_purification_app.py    # Main app entry point
├── README.md                     # This file
├── templates/                    # Excel templates
│   └── UPFB page for plasma stability.xlsx
├── utils/
│   ├── __init__.py
│   └── data_helpers.py          # Database query functions
├── components/
│   ├── __init__.py
│   └── tables.py                # DataTable component
├── layout/
│   ├── __init__.py
│   └── upfb_layout.py           # Page layout
└── callbacks/
    ├── __init__.py
    └── table_callbacks.py       # Data loading callbacks
```

### Data Flow

1. **UPFB Query** (`utils/data_helpers.py`)
   - Queries all records from `USPVessel` table
   - For each UPFB, finds corresponding DN assignments by project_id:
     - ProA DN: `unit_operation` matches 'ProA' or 'Protein A'
     - PSEC DN: `unit_operation` matches 'PSEC'
   - Retrieves output PD sample from PSEC DN
   - Gets SEC results from PD sample

2. **Data Display** (`components/tables.py`)
   - Creates Dash DataTable with 11 columns
   - Applies conditional formatting for missing data
   - Configures filtering, sorting, and pagination

3. **Layout** (`layout/upfb_layout.py`)
   - Page header with refresh button
   - Summary statistics cards
   - Info legend
   - Main data table

4. **Callbacks** (`callbacks/table_callbacks.py`)
   - Loads data on page load
   - Refreshes data on button click
   - Updates summary statistics
   - Shows toast notifications

## Database Schema

### Tables Used

1. **USPVessel** - UPFB vessels
   - `vessel_id`: UPFB identifier (e.g., 'UPFB0517')
   - `project_id`: Project identifier
   - `harvest_volume`: Fed batch volume in mL

2. **LimsDnAssignment** - DN experiments
   - `dn`: DN number (primary key)
   - `project_id`: Project identifier
   - `unit_operation`: Type of operation ('ProA', 'PSEC', etc.)
   - `output_pd_sample`: Output PD sample (ForeignKey)
   - `created_at`: Timestamp

3. **LimsSampleAnalysis** - PD samples
   - `sample_id`: PD identifier (primary key)
   - `a280_result`: Concentration (mg/mL)
   - `sec_result`: Link to SEC results (OneToOneField)

4. **LimsSecResult** - SEC analytical results
   - `sample_id`: Link to PD sample (primary key)
   - `hmw`: High Molecular Weight percentage
   - `main_peak`: Main Peak percentage
   - `lmw`: Low Molecular Weight percentage

## Access

### URL
The app is accessible at:
- **Embedded**: `#!/dev-apps/plasma-stability` (from main dashboard)
- **Direct**: `/plotly_integration/dash-app/app/PlasmaStabilityDashboardApp/`

### Navigation
Located in the sidebar under: **Formulation → UPFB Purification Tracking**

## Usage

1. Navigate to the app via the sidebar
2. Data loads automatically on page load
3. Use the **Refresh Data** button to reload from database
4. Use column filters to search for specific records
5. Click column headers to sort
6. Select a row to highlight it
7. Review summary cards for quick statistics

## Data Validation

The app handles missing data gracefully:
- Empty DN assignments show as blank
- Missing PD samples show as blank
- Missing SEC results show as "-"
- Color coding highlights incomplete data

## Technical Notes

- Uses `iregex` for case-insensitive unit operation matching
- Supports variations: 'ProA', 'Protein A', 'proa', 'PROA'
- Rounds numeric values to 2 decimal places
- Orders DN queries by `-created_at` (most recent first)
- Uses `select_related` for efficient database queries

## Future Enhancements

Potential additions:
- Export to Excel functionality
- Additional filtering options (date range, project)
- Detailed PD sample view on row selection
- Timeline visualization of purification progress
- Batch editing capabilities
- Email notifications for incomplete data

## Maintenance

### Adding New Fields
To add new columns to the table:
1. Update `get_upfb_purification_data()` in `utils/data_helpers.py`
2. Add column definition in `create_upfb_table()` in `components/tables.py`
3. Update conditional styling if needed

### Modifying Queries
Database queries are centralized in `utils/data_helpers.py`:
- `get_upfb_purification_data()`: Main query function
- `format_upfb_data_for_display()`: Data formatting
- `refresh_upfb_data()`: Convenience function for callbacks

## Dependencies

- django-plotly-dash
- dash
- dash-bootstrap-components
- plotly
- pandas
- Django ORM

## Version History

- **v1.0** (2024-11-10): Initial implementation
  - Basic UPFB tracking with ProA and PSEC DN lookup
  - SEC metrics display
  - Summary statistics
  - Color-coded missing data indicators
