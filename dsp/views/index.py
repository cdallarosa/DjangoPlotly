"""
DSP Landing Page View
"""
from django.shortcuts import render


def index(request):
    """DSP landing page showing all available modules"""
    return render(request, 'base.html')
