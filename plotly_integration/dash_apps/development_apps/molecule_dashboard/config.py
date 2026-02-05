"""
Configuration constants for the Molecule Stability Dashboard
"""
from typing import Dict, List

# Phase configuration
PHASES: List[str] = ['Transfection', 'Purification', 'Analytics', 'Plasma Stability', 'Complete']
DAYS_PER_PHASE: int = 5

PHASE_COLORS: Dict[str, str] = {
    'Transfection': '#FF6B6B',
    'Purification': '#4ECDC4',
    'Analytics': '#45B7D1',
    'Plasma Stability': '#FF4444',  # Red for emphasis
    'Complete': '#98D8C8'
}

# Critical phases for decision making
CRITICAL_PHASES: List[str] = ['Analytics', 'Plasma Stability']

PHASE_WEIGHTS: Dict[str, int] = {
    'Transfection': 1,
    'Purification': 1,
    'Analytics': 3,  # Higher weight
    'Plasma Stability': 5,  # Highest weight
    'Complete': 1
}

# Priority configuration
PRIORITIES: List[str] = ['High', 'Medium', 'Low']

PRIORITY_COLORS: Dict[str, str] = {
    'High': '#28a745',    # Green
    'Medium': '#ffc107',  # Yellow/Orange
    'Low': '#fd7e14'      # Orange
}

# Plasma stability status
STABILITY_STATUS: List[str] = ['Stable', 'Borderline', 'Unstable', 'Not Tested']

STABILITY_COLORS: Dict[str, str] = {
    'Stable': '#28a745',      # Green
    'Borderline': '#ffc107',  # Yellow
    'Unstable': '#dc3545',    # Red
    'Not Tested': '#6c757d'   # Gray
}

# Availability status
AVAILABILITY_STATUS: List[str] = ['Available', 'Low Stock', 'Out of Stock', 'In Production']

AVAILABILITY_COLORS: Dict[str, str] = {
    'Available': '#28a745',
    'Low Stock': '#ffc107',
    'Out of Stock': '#dc3545',
    'In Production': '#17a2b8'
}

# Application settings
APP_TITLE: str = "Molecule Stability Study Dashboard"
APP_PORT: int = 8055
DEBUG_MODE: bool = True

# Image configuration - Network based
IMAGE_SERVER_URL: str = "http://fs2.systimmune.net/imgs"
PLACEHOLDER_IMAGE_URL: str = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='200'%3E%3Crect width='200' height='200' fill='%23f0f0f0'/%3E%3Ctext x='50%25' y='50%25' dominant-baseline='middle' text-anchor='middle' font-family='Arial' font-size='14' fill='%23999'%3ENo Image%3C/text%3E%3C/svg%3E"

# Data source
import os
_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE_PATH: str = os.path.join(_CURRENT_DIR, "data", "R&D_protein_production_forecast.xlsx")

# Stock level thresholds
STOCK_THRESHOLD_AVAILABLE: int = 200
STOCK_THRESHOLD_LOW: int = 100
STOCK_THRESHOLD_OUT: int = 0

# Table configuration
TABLE_PAGE_SIZE: int = 15
GANTT_CHART_HEIGHT: int = 1000
