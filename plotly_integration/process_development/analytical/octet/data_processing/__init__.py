"""
Data Processing Module for Octet Analysis

This module contains all data import and processing utilities:
- parse_frd.py: Parse FRD binary files from Octet instrument
- analyze_frd.py: Analyze FRD file contents
- analyze_steps.py: Step-by-step analysis of Octet experiments
- create_excel_report.py: Generate Excel reports from Octet data
- consolidate_experiment.py: Consolidate multiple experiment files
- import_to_database.py: Import Octet data to Django database
- verify_import.py: Verify data import integrity
"""

from .parse_frd import *
from .analyze_frd import *
from .import_to_database import *
