# Octet Analysis System

A modular, template-based analysis system for Octet BLI experiments.

## Overview

This system provides a flexible framework for analyzing Octet data with different analysis methods (asymmetric, kinetics, titer, HCP, etc.). Users can create, save, and reuse analysis templates with customized parameters.

## Architecture

```
analysis/
├── base_analyzer.py          # Abstract base class - all analyzers inherit from this
├── analysis_manager.py        # Registry for all analyzer types (factory pattern)
├── template_manager.py        # Load/save analysis templates
├── __init__.py               # Public API exports
├── asymmetric/               # Asymmetric analysis (ProA/Kappa)
│   └── asymmetric_analyzer.py
├── kinetics/                 # Binding kinetics analyses
│   ├── one_to_one_binding.py
│   ├── steady_state.py
│   └── mass_transport.py
├── quantitation/             # Titer/concentration assays
│   └── titer_analyzer.py
└── helpers/                  # Shared analysis functions
    ├── curve_fitting.py
    ├── standard_curves.py
    └── baseline_correction.py
```

## Key Components

### 1. BaseOctetAnalyzer (Abstract Base Class)

All analyzers must inherit from this class and implement:

- **Properties:**
  - `name`: Display name (e.g., "Asymmetric Analysis")
  - `analysis_type_key`: Unique ID (e.g., "ASYMMETRIC")
  - `required_steps`: List of required step names
  - `description`: What the analysis does

- **Methods:**
  - `get_default_parameters()`: Default parameter values
  - `get_parameter_schema()`: UI schema for parameters
  - `validate_data()`: Check if experiment is suitable
  - `analyze()`: Perform the analysis
  - `get_results_table()`: Return results as DataFrame
  - `get_plot_figures()`: Generate plots

### 2. AnalysisManager (Registry)

Central registry for all analysis types. Provides factory methods:

```python
from plotly_integration.process_development.analytical.octet.analysis import AnalysisManager

# List available analyses
analyses = AnalysisManager.get_available_analyses()

# Create analyzer instance
analyzer = AnalysisManager.create_analyzer(
    analysis_type='ASYMMETRIC',
    experiment=experiment,
    template=template  # optional
)

# Run analysis
results = analyzer.analyze()
df = analyzer.get_results_table()
figures = analyzer.get_plot_figures()
```

### 3. AnalysisTemplateManager

Utilities for managing saved configurations:

```python
from plotly_integration.process_development.analytical.octet.analysis import AnalysisTemplateManager

# Save template
template = AnalysisTemplateManager.save_template(
    template_name='Standard Asymmetric v1',
    analysis_type='ASYMMETRIC',
    parameters={
        'proa_start': 420,
        'proa_end': 430,
        'kappa_start': 520,
        'kappa_end': 530,
        'buffer_baseline_correction': True
    },
    created_by='user@example.com'
)

# Load template
template = AnalysisTemplateManager.load_template('Standard Asymmetric v1')

# Get all templates for a type
templates = AnalysisTemplateManager.get_templates_by_type('ASYMMETRIC')
```

### 4. OctetAnalysisTemplate (Django Model)

Database model for storing analysis templates.

**Fields:**
- `template_name`: Unique name
- `analysis_type`: Analysis type (ASYMMETRIC, KINETICS_1TO1, etc.)
- `parameters`: JSON field with analysis parameters
- `description`: Optional description
- `created_by`: Creator username
- `is_default`: Whether this is the default template
- `created_date`, `modified_date`: Timestamps

## Creating a New Analyzer

### Step 1: Create the Analyzer Class

```python
# analysis/my_analysis/my_analyzer.py

from ..base_analyzer import BaseOctetAnalyzer
import pandas as pd
import plotly.graph_objects as go

class MyAnalyzer(BaseOctetAnalyzer):
    # Required properties
    name = "My Custom Analysis"
    analysis_type_key = "MY_ANALYSIS"
    required_steps = ['Association']  # or [] if no specific steps
    description = "Description of what this analysis does"

    def get_default_parameters(self):
        return {
            'param1': 100,
            'param2': True,
            'param3': 'value'
        }

    def get_parameter_schema(self):
        return [
            {
                'section': 'Section Name',
                'parameters': [
                    {
                        'id': 'param1',
                        'label': 'Parameter 1',
                        'type': 'numeric',
                        'default': 100,
                        'min': 0,
                        'unit': 's'
                    }
                ]
            }
        ]

    def validate_data(self):
        # Check if data is suitable
        if not self.sensors:
            return False, "No sensors found"
        return True, "Data is valid"

    def analyze(self):
        # Perform analysis
        results = {
            'samples': []
        }

        for sensor in self.sensors:
            # Get time series data
            time_series = self._get_time_series_data(sensor)
            # ... do analysis ...
            results['samples'].append({
                'sample_id': sensor.sample_id,
                'result': calculated_value
            })

        self.results = results
        return results

    def get_results_table(self):
        if not self.results:
            return pd.DataFrame()
        return pd.DataFrame(self.results['samples'])

    def get_plot_figures(self):
        fig = go.Figure()
        # ... create plot ...
        return {'main_plot': fig}
```

### Step 2: Register the Analyzer

```python
# In analysis_manager.py _auto_register_analyzers()

try:
    from .my_analysis.my_analyzer import MyAnalyzer
    AnalysisManager.register_analyzer(MyAnalyzer)
except ImportError:
    pass
```

### Step 3: Add to Model Choices

Update `plotly_integration/models.py` OctetAnalysisTemplate.analysis_type choices:

```python
analysis_type = models.CharField(
    max_length=50,
    choices=[
        # ... existing choices ...
        ('MY_ANALYSIS', 'My Custom Analysis'),
    ]
)
```

## Usage Examples

### Example 1: Simple Analysis

```python
from plotly_integration.models import OctetExperiment
from plotly_integration.process_development.analytical.octet.analysis import AnalysisManager

# Get experiment
experiment = OctetExperiment.objects.get(id=123)

# Create analyzer with default parameters
analyzer = AnalysisManager.create_analyzer(
    analysis_type='ASYMMETRIC',
    experiment=experiment
)

# Validate data
is_valid, message = analyzer.validate_data()
if is_valid:
    # Run analysis
    results = analyzer.analyze()

    # Get results
    df = analyzer.get_results_table()
    print(df)

    # Get plots
    figures = analyzer.get_plot_figures()
    for name, fig in figures.items():
        fig.show()
```

### Example 2: Using a Template

```python
from plotly_integration.process_development.analytical.octet.analysis import (
    AnalysisManager,
    AnalysisTemplateManager
)

# Load saved template
template = AnalysisTemplateManager.load_template('My Config v1')

# Create analyzer with template
analyzer = AnalysisManager.create_analyzer(
    analysis_type='ASYMMETRIC',
    experiment=experiment,
    template=template
)

# Run analysis
results = analyzer.analyze()
```

### Example 3: Override Parameters

```python
analyzer = AnalysisManager.create_analyzer(
    analysis_type='ASYMMETRIC',
    experiment=experiment,
    template=template,
    parameters={'proa_start': 425}  # Override just this parameter
)
```

### Example 4: Save Custom Template

```python
from plotly_integration.process_development.analytical.octet.analysis import AnalysisTemplateManager

# Create analyzer with custom params
analyzer = AnalysisManager.create_analyzer(
    analysis_type='ASYMMETRIC',
    experiment=experiment,
    parameters={
        'proa_start': 420,
        'proa_end': 430,
        'kappa_start': 520,
        'kappa_end': 530
    }
)

# Run analysis
results = analyzer.analyze()

# If you like the results, save as template
template = analyzer.export_template(
    template_name='My Perfect Config',
    description='Optimized for PE samples',
    created_by='user@example.com',
    is_default=True
)
```

## Parameter Schema Format

The `get_parameter_schema()` method returns a list of sections with parameters:

```python
[
    {
        'section': 'Section Name',
        'parameters': [
            {
                'id': 'parameter_key',          # Parameter name (required)
                'label': 'Display Label',       # Label shown in UI (required)
                'type': 'numeric',              # Type: numeric, text, checkbox, dropdown, slider
                'default': 420,                 # Default value
                'min': 0,                       # Min value (numeric only)
                'max': 1000,                    # Max value (numeric only)
                'step': 1,                      # Increment (numeric only)
                'unit': 's',                    # Display unit (optional)
                'help_text': 'Tooltip text',    # Help tooltip (optional)
                'options': [                    # For dropdown type
                    {'label': 'Option 1', 'value': 'val1'},
                    {'label': 'Option 2', 'value': 'val2'}
                ]
            }
        ]
    }
]
```

## Database Schema

### OctetAnalysisTemplate Table

```sql
CREATE TABLE octet_analysis_template (
    id INTEGER PRIMARY KEY,
    template_name VARCHAR(200) UNIQUE NOT NULL,
    analysis_type VARCHAR(50) NOT NULL,
    description TEXT,
    created_by VARCHAR(100),
    created_date DATETIME NOT NULL,
    modified_date DATETIME NOT NULL,
    is_default BOOLEAN DEFAULT 0,
    parameters JSON NOT NULL  -- Stores all analysis parameters
);

-- Indexes
CREATE INDEX idx_analysis_type ON octet_analysis_template(analysis_type);
CREATE INDEX idx_analysis_type_default ON octet_analysis_template(analysis_type, is_default);
```

## Testing

```python
# Test analyzer registration
from plotly_integration.process_development.analytical.octet.analysis import AnalysisManager

print("Registered analyzers:", AnalysisManager.list_registered_types())

# Test analyzer creation
analyzer = AnalysisManager.create_analyzer(
    analysis_type='ASYMMETRIC',
    experiment=experiment
)
print(f"Created: {analyzer}")
print(f"Default parameters: {analyzer.get_default_parameters()}")

# Test template save/load
from plotly_integration.process_development.analytical.octet.analysis import AnalysisTemplateManager

template = AnalysisTemplateManager.save_template(
    template_name='Test Template',
    analysis_type='ASYMMETRIC',
    parameters={'proa_start': 420}
)
print(f"Saved template: {template}")

loaded = AnalysisTemplateManager.load_template('Test Template')
print(f"Loaded template: {loaded}")
print(f"Parameters: {loaded.parameters}")
```

## Next Steps

1. **Implement Asymmetric Analyzer** - Port logic from existing asymmetric app
2. **Add Analysis Tab** - Integrate into octet_analysis_app_v2.py
3. **Create Helper Modules** - Shared functions for curve fitting, standard curves
4. **Implement Other Analyzers** - Kinetics, Titer, HCP
5. **Add Export Features** - Excel export with formatting
6. **Create Predefined Templates** - Standard templates for common assays

## See Also

- `base_analyzer.py` - Full documentation on abstract base class
- `analysis_manager.py` - Registry and factory methods
- `template_manager.py` - Template utilities
- `../apps/octet_analysis_app_v2.py` - Main Dash application
