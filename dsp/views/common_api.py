"""
Common API endpoints shared across DSP apps
"""
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from dsp.utils.api_helpers import success_response, error_response, get_unique_projects, search_samples
import logging

logger = logging.getLogger(__name__)


@require_http_methods(['GET'])
def get_projects(request):
    """
    API endpoint to get list of unique project IDs
    Used by project filter dropdowns across all apps
    """
    try:
        projects = get_unique_projects()
        return success_response(projects)
    except Exception as e:
        logger.error(f"Error in get_projects: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['GET'])
def samples_autocomplete(request):
    """
    API endpoint for sample ID autocomplete
    Used by sample lookup components

    Query params:
        q: Search query
        types: Comma-separated sample types (UP=1, FB=2, PD=3)
        limit: Max results (default 20)
    """
    try:
        query = request.GET.get('q', '').strip()
        types_str = request.GET.get('types', '')
        limit = int(request.GET.get('limit', 20))

        if not query:
            return success_response([])

        # Parse sample types
        sample_types = None
        if types_str:
            type_map = {'UP': 1, 'FB': 2, 'PD': 3}
            type_list = [t.strip().upper() for t in types_str.split(',')]
            sample_types = [type_map.get(t) for t in type_list if t in type_map]

        results = search_samples(query, sample_types, limit)
        return success_response(results)

    except Exception as e:
        logger.error(f"Error in samples_autocomplete: {e}", exc_info=True)
        return error_response(str(e), status=500)
