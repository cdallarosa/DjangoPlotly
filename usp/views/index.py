from django.shortcuts import render


def index(request):
    """USP app homepage showing all available modules"""
    context = {
        'page_title': 'USP Home',
    }
    return render(request, 'usp/index.html', context)
