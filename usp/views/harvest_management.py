"""
Harvest management page view.
"""
from django.shortcuts import render


def harvest_index(request):
    """
    Render the harvest management page with dual tables:
    - Left table: Unharvested vessels
    - Right table: Harvested vessels with PD# links

    Template: usp/harvest/index.html
    """
    context = {
        'page_title': 'Harvest Management',
        'app_name': 'USP',
    }

    return render(request, 'usp/harvest/index.html', context)
