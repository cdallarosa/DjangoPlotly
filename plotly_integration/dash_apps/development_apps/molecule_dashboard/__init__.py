"""
Molecule Stability Dashboard - Django Integration

A modular, high-performance Dash application for tracking molecule development
through various stability phases.

Features:
- DjangoDash integration
- Modular code architecture
- Performance optimizations (caching, lazy loading)
- Proper state management
- Type-safe code
- Reusable components

Usage:
    The app is automatically registered with Django via DjangoDash.
    Access it through the PD Dashboard at: #!/dev-apps/molecule-dashboard
"""

__version__ = '2.0.0'
__author__ = 'Refactored with Claude Code'

from .app import app

__all__ = ['app']
