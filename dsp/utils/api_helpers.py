"""
Common API helper functions for DSP apps
"""
from django.http import JsonResponse
from django.db.models import Q
from plotly_integration.models import LimsSampleAnalysis
import logging

logger = logging.getLogger(__name__)


def success_response(data, message=None):
    """Standard success response format"""
    response = {'status': 'success', 'data': data}
    if message:
        response['message'] = message
    return JsonResponse(response)


def error_response(error_message, status=400):
    """Standard error response format"""
    return JsonResponse({
        'status': 'error',
        'error': error_message
    }, status=status)


def get_unique_projects():
    """Get list of unique project IDs from all relevant tables"""
    try:
        # Get unique projects from samples
        projects = LimsSampleAnalysis.objects.values_list(
            'project_id', flat=True
        ).distinct().order_by('project_id')

        # Filter out None/empty values
        projects = [p for p in projects if p]

        return list(projects)
    except Exception as e:
        logger.error(f"Error getting unique projects: {e}", exc_info=True)
        return []


def search_samples(query, sample_types=None, limit=20):
    """
    Search for samples by ID with autocomplete

    Args:
        query: Search string
        sample_types: List of sample types to filter (1=UP, 2=FB, 3=PD)
        limit: Max results to return
    """
    try:
        queryset = LimsSampleAnalysis.objects.filter(
            sample_id__icontains=query
        )

        if sample_types:
            queryset = queryset.filter(sample_type__in=sample_types)

        queryset = queryset.select_related('dn').values(
            'sample_id',
            'project_id',
            'sample_type',
            'description',
            'sample_date',
            'a280_result'
        )[:limit]

        return list(queryset)
    except Exception as e:
        logger.error(f"Error searching samples: {e}", exc_info=True)
        return []


def normalize_project_id(project_id):
    """Normalize project ID to SI-XXXXX format"""
    if not project_id:
        return ''

    project_id = project_id.strip().upper()

    # If already has SI- prefix, return as-is
    if project_id.startswith('SI-'):
        return project_id

    # Remove any existing prefix and add SI-
    project_id = project_id.replace('SI', '').replace('FD', '').replace('PD', '').replace('-', '')
    return f'SI-{project_id}'


def validate_required_fields(data, required_fields):
    """
    Validate that required fields are present in data

    Args:
        data: Dictionary of form data
        required_fields: List of required field names

    Returns:
        Tuple of (is_valid, missing_fields)
    """
    missing_fields = []
    for field in required_fields:
        if field not in data or not data[field]:
            missing_fields.append(field)

    return len(missing_fields) == 0, missing_fields


def parse_pagination_params(request):
    """Parse common pagination parameters from request"""
    try:
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 50))

        # Limit page size
        page_size = min(page_size, 500)

        offset = (page - 1) * page_size

        return {
            'page': page,
            'page_size': page_size,
            'offset': offset
        }
    except (ValueError, TypeError):
        return {
            'page': 1,
            'page_size': 50,
            'offset': 0
        }


def parse_filter_params(request, allowed_filters):
    """
    Parse filter parameters from request

    Args:
        request: Django request object
        allowed_filters: List of allowed filter field names

    Returns:
        Dictionary of filter kwargs for QuerySet.filter()
    """
    filters = {}

    for filter_name in allowed_filters:
        value = request.GET.get(filter_name)
        if value:
            filters[filter_name] = value

    return filters
