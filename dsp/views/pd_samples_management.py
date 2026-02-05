"""
Views for PD Samples Management app
Handles both page rendering and API endpoints
"""
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db.models import Q, Prefetch
from django.contrib.auth.decorators import login_required
from plotly_integration.models import LimsSampleAnalysis, LimsDnAssignment
from dsp.models import DspDnAssignment, DspPdSample
from dsp.utils.api_helpers import (
    success_response, error_response,
    validate_required_fields
)
import logging
import json
from datetime import datetime

logger = logging.getLogger(__name__)


# ===========================
# Helper Functions
# ===========================

def _format_project_id(value):
    """
    Format project ID to SI-### format.
    Handles: "SI-123", "si-123", "SI 123", "si 123", "123", "212x19" -> "SI-123", "SI-212X19"
    """
    if not value:
        return None

    value = str(value).strip()
    if not value:
        return None

    import re

    if re.match(r'^si-', value, re.IGNORECASE):
        identifier = re.sub(r'^si-\s*', '', value, flags=re.IGNORECASE)
        identifier = identifier.lstrip('- ')
        return f"SI-{identifier.upper()}" if identifier else value

    if re.match(r'^si\s+', value, re.IGNORECASE):
        identifier = re.sub(r'^si\s+', '', value, flags=re.IGNORECASE)
        return f"SI-{identifier.upper()}" if identifier else value

    return f"SI-{value.upper()}"


def _format_sample_id(value, prefix='PD'):
    """
    Format sample ID to PD### format.
    Handles: "PD123", "pd123", "PD 123", "pd 123", "123" -> "PD123"
    """
    if not value:
        return None

    value = str(value).strip()
    if not value:
        return None

    import re

    pattern = f'^{prefix}[-\\s]*'
    if re.match(pattern, value, re.IGNORECASE):
        identifier = re.sub(pattern, '', value, flags=re.IGNORECASE)
        return f"{prefix}{identifier.upper()}" if identifier else value

    return f"{prefix}{value.upper()}"


# ===========================
# Page Views
# ===========================

def index(request):
    """Main PD Samples list page"""
    return render(request, 'pd_samples_management/index.html')


def edit(request, sample_id):
    """PD sample edit page"""
    sample = get_object_or_404(
        LimsSampleAnalysis.objects.select_related(
            'dn',
            'up'
        ),
        sample_id=sample_id,
        sample_type=3  # Only PD samples
    )

    # Try to get DSP-specific metadata
    try:
        dsp_sample = DspPdSample.objects.get(sample=sample)
    except DspPdSample.DoesNotExist:
        dsp_sample = None

    return render(request, 'pd_samples_management/edit.html', {
        'sample': sample,
        'dsp_sample': dsp_sample
    })


def lineage(request, sample_id):
    """PD sample lineage visualization page"""
    sample = get_object_or_404(
        LimsSampleAnalysis,
        sample_id=sample_id,
        sample_type=3
    )
    return render(request, 'pd_samples_management/lineage.html', {'sample': sample})


# ===========================
# API Endpoints
# ===========================

@require_http_methods(['GET'])
def api_list_samples(request):
    """
    List PD samples with filtering and pagination

    Query params:
        project: Filter by project ID
        date_from: Filter samples from this date (YYYY-MM-DD)
        date_to: Filter samples to this date (YYYY-MM-DD)
        search: Search in sample ID, description, notes
        dn: Filter by linked DN
        page: Page number (default 1)
        page_size: Items per page (default 50)
    """
    try:
        # Base queryset - only PD samples (sample_type=3)
        queryset = LimsSampleAnalysis.objects.filter(
            sample_type=3
        ).select_related(
            'dn',
            'up'
        ).order_by('-sample_date', '-sample_id')[:500]  # Limit to recent 500 samples

        # Apply filters
        project = request.GET.get('project', '').strip()
        if project:
            queryset = queryset.filter(project_id__icontains=project)

        date_from = request.GET.get('date_from', '').strip()
        if date_from:
            try:
                date_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
                queryset = queryset.filter(sample_date__gte=date_obj)
            except ValueError:
                pass  # Invalid date format, skip filter

        date_to = request.GET.get('date_to', '').strip()
        if date_to:
            try:
                date_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
                queryset = queryset.filter(sample_date__lte=date_obj)
            except ValueError:
                pass  # Invalid date format, skip filter

        dn_filter = request.GET.get('dn', '').strip()
        if dn_filter:
            queryset = queryset.filter(dn__dn__icontains=dn_filter)

        # Search across multiple fields
        search = request.GET.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(sample_id__icontains=search) |
                Q(description__icontains=search) |
                Q(notes__icontains=search) |
                Q(analyst__icontains=search)
            )

        # Get total count before pagination
        total_count = queryset.count()

        # Pagination
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 50))
        start = (page - 1) * page_size
        end = start + page_size

        queryset = queryset[start:end]

        # Serialize data
        data = []
        for sample in queryset:
            data.append({
                'sample_id': sample.sample_id,
                'sample_type': 'PD',
                'project_id': sample.project_id or '',
                'sample_date': sample.sample_date.isoformat() if sample.sample_date else None,
                'analyst': sample.analyst or '',
                'description': sample.description or '',
                'a280_result': sample.a280_result,
                'dn': sample.dn.dn if sample.dn else None,
                'up_sample': sample.up.sample_id if sample.up else None,
                'notes': sample.notes or '',
                'status': sample.status or '',
                'created_at': sample.created_at.isoformat() if sample.created_at else None,
                'updated_at': sample.updated_at.isoformat() if sample.updated_at else None,
            })

        return success_response({
            'samples': data,
            'total_count': total_count,
            'page': page,
            'page_size': page_size,
            'total_pages': (total_count + page_size - 1) // page_size
        })

    except Exception as e:
        logger.error(f"Error in api_list_samples: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['GET'])
def api_get_sample(request, sample_id):
    """Get single PD sample details"""
    try:
        sample = get_object_or_404(
            LimsSampleAnalysis.objects.select_related(
                'dn',
                'up'
            ),
            sample_id=sample_id,
            sample_type=3
        )

        # Try to get DSP metadata
        dsp_data = None
        try:
            dsp_sample = DspPdSample.objects.select_related('parent_dn').get(sample=sample)
            dsp_data = {
                'storage_location': dsp_sample.storage_location or '',
                'storage_conditions': dsp_sample.storage_conditions or '',
                'is_qualified': dsp_sample.is_qualified,
                'qualification_date': dsp_sample.qualification_date.isoformat() if dsp_sample.qualification_date else None,
                'parent_dn': dsp_sample.parent_dn.dn if dsp_sample.parent_dn else None,
                'dsp_notes': dsp_sample.dsp_notes or ''
            }
        except DspPdSample.DoesNotExist:
            pass

        data = {
            'sample_id': sample.sample_id,
            'sample_type': 'PD',
            'project_id': sample.project_id or '',
            'sample_date': sample.sample_date.isoformat() if sample.sample_date else None,
            'analyst': sample.analyst or '',
            'description': sample.description or '',
            'a280_result': sample.a280_result,
            'dn_id': sample.dn.dn if sample.dn else None,
            'up_sample_id': sample.up.sample_id if sample.up else None,
            'notes': sample.notes or '',
            'status': sample.status or '',
            'dsp_metadata': dsp_data,
            'created_at': sample.created_at.isoformat() if sample.created_at else None,
            'updated_at': sample.updated_at.isoformat() if sample.updated_at else None,
        }

        return success_response(data)

    except Exception as e:
        logger.error(f"Error in api_get_sample: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['POST'])
def api_create_samples(request):
    """
    Create multiple PD samples from batch entry

    Expects JSON body:
    {
        "samples": [
            {
                "sample_id": "PD123",
                "project_id": "SI-001",
                "sample_date": "2025-01-17",
                "analyst": "JDoe",
                ...
            }
        ]
    }
    """
    try:
        data = json.loads(request.body)
        samples_data = data.get('samples', [])

        if not samples_data:
            return error_response("No sample data provided", status=400)

        created_samples = []
        errors = []

        for idx, sample_data in enumerate(samples_data):
            try:
                # Validate required fields (only project_id is required)
                required = ['project_id']
                missing = validate_required_fields(sample_data, required)
                if missing:
                    errors.append(f"Row {idx + 1}: Missing fields: {', '.join(missing)}")
                    continue

                # Auto-generate sample ID: Find next available PD number
                last_pd = LimsSampleAnalysis.objects.filter(
                    sample_type=3,
                    sample_id__startswith='PD'
                ).order_by('-sample_id').first()

                if last_pd:
                    # Extract number from last PD sample (e.g., "PD123" -> 123)
                    import re
                    match = re.search(r'PD(\d+)', last_pd.sample_id)
                    if match:
                        next_num = int(match.group(1)) + 1
                    else:
                        next_num = 1
                else:
                    next_num = 1

                sample_id = f"PD{next_num}"

                # Parse date if provided
                sample_date = None
                if sample_data.get('sample_date'):
                    try:
                        sample_date = datetime.strptime(sample_data['sample_date'], '%Y-%m-%d').date()
                    except ValueError:
                        errors.append(f"Row {idx + 1}: Invalid date format (use YYYY-MM-DD)")
                        continue

                # Parse A280 result if provided
                a280_result = None
                if sample_data.get('a280_result'):
                    try:
                        a280_result = float(sample_data['a280_result'])
                    except (ValueError, TypeError):
                        pass

                # Create sample
                sample = LimsSampleAnalysis.objects.create(
                    sample_id=sample_id,
                    sample_type=3,  # PD sample
                    project_id=_format_project_id(sample_data['project_id']),
                    sample_date=sample_date,
                    analyst=sample_data.get('analyst', ''),
                    description=sample_data.get('description', ''),
                    notes=sample_data.get('notes', ''),
                    a280_result=a280_result,
                    status=sample_data.get('status', 'Active')
                )

                # Link to DN if provided
                if sample_data.get('linked_dn'):
                    try:
                        dn = LimsDnAssignment.objects.get(dn=sample_data['linked_dn'])
                        sample.dn = dn
                        sample.save()
                    except LimsDnAssignment.DoesNotExist:
                        pass  # Silently ignore invalid DN

                created_samples.append({
                    'sample_id': sample.sample_id,
                    'project_id': sample.project_id
                })

            except Exception as e:
                errors.append(f"Row {idx + 1}: {str(e)}")

        if errors and not created_samples:
            return error_response("Failed to create any samples: " + "; ".join(errors), status=400)

        response_data = {
            'created': created_samples,
            'created_count': len(created_samples)
        }

        if errors:
            response_data['errors'] = errors

        return success_response(response_data)

    except json.JSONDecodeError:
        return error_response("Invalid JSON data", status=400)
    except Exception as e:
        logger.error(f"Error in api_create_samples: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['POST', 'PUT', 'PATCH'])
def api_update_sample(request, sample_id):
    """
    Update PD sample details

    Expects JSON body with fields to update
    """
    try:
        sample = get_object_or_404(
            LimsSampleAnalysis,
            sample_id=sample_id,
            sample_type=3
        )
        data = json.loads(request.body)

        # Update allowed fields
        updatable_fields = [
            'project_id', 'sample_date', 'analyst', 'description',
            'notes', 'status', 'a280_result'
        ]

        for field in updatable_fields:
            if field in data:
                value = data[field]

                # Handle date parsing
                if field == 'sample_date' and value:
                    try:
                        value = datetime.strptime(value, '%Y-%m-%d').date()
                    except ValueError:
                        return error_response("Invalid date format (use YYYY-MM-DD)", status=400)

                # Format project ID
                if field == 'project_id' and value:
                    value = _format_project_id(value)

                # Handle numeric fields
                if field == 'a280_result':
                    if value is not None and value != '':
                        try:
                            value = float(value)
                        except (ValueError, TypeError):
                            return error_response(f"Invalid number for {field}", status=400)
                    else:
                        value = None

                setattr(sample, field, value)

        # Handle DN linking (can be 'dn' or 'dn_id')
        dn_value = data.get('dn') or data.get('dn_id')
        if 'dn' in data or 'dn_id' in data:
            if dn_value:
                try:
                    dn = LimsDnAssignment.objects.get(dn=dn_value)
                    sample.dn = dn
                except LimsDnAssignment.DoesNotExist:
                    return error_response(f"DN {dn_value} not found", status=404)
            else:
                sample.dn = None

        sample.save()

        return success_response({
            'message': 'Sample updated successfully',
            'sample_id': sample.sample_id
        })

    except json.JSONDecodeError:
        return error_response("Invalid JSON data", status=400)
    except Exception as e:
        logger.error(f"Error in api_update_sample: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['PATCH'])
def api_update_sample_field(request, sample_id):
    """
    Update single sample field (for inline editing with optimistic locking)

    Expects JSON body:
    {
        "field": "field_name",
        "value": "new_value",
        "updated_at": "2025-01-17T10:30:00.123456"  # For concurrency check
    }
    """
    try:
        data = json.loads(request.body)
        field = data.get('field')
        value = data.get('value')
        client_updated_at = data.get('updated_at')

        # Get current record
        sample = get_object_or_404(
            LimsSampleAnalysis,
            sample_id=sample_id,
            sample_type=3
        )

        # Optimistic lock check using timestamp
        if client_updated_at:
            server_updated_at = sample.updated_at.isoformat()

            if server_updated_at != client_updated_at:
                return JsonResponse({
                    'status': 'error',
                    'error': 'This record was modified by another user. Please refresh.',
                    'server_updated_at': server_updated_at
                }, status=409)  # 409 Conflict

        # Validate field is editable
        updatable_fields = [
            'project_id', 'sample_date', 'analyst', 'description',
            'notes', 'status', 'a280_result'
        ]

        if field not in updatable_fields:
            return error_response(f"Field '{field}' is not editable", status=403)

        # Handle date parsing
        if field == 'sample_date' and value:
            try:
                value = datetime.strptime(value, '%Y-%m-%d').date()
            except ValueError:
                return error_response("Invalid date format (use YYYY-MM-DD)", status=400)

        # Format project ID
        if field == 'project_id' and value:
            value = _format_project_id(value)

        # Handle numeric fields
        if field == 'a280_result':
            if value is not None and value != '':
                try:
                    value = float(value)
                except (ValueError, TypeError):
                    return error_response(f"Invalid number for {field}", status=400)
            else:
                value = None

        # Update field
        setattr(sample, field, value)
        sample.save()

        return success_response({
            'sample_id': sample.sample_id,
            'field': field,
            'value': value if field != 'sample_date' else value.isoformat() if value else None,
            'updated_at': sample.updated_at.isoformat()
        })

    except json.JSONDecodeError:
        return error_response("Invalid JSON data", status=400)
    except Exception as e:
        logger.error(f"Error updating sample field: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['GET'])
def api_sample_lineage(request, sample_id):
    """
    Get PD sample lineage data for visualization

    Returns full genealogy: Bioreactor -> UP -> FB -> PD -> DN
    """
    try:
        sample = get_object_or_404(
            LimsSampleAnalysis.objects.select_related('dn', 'up'),
            sample_id=sample_id,
            sample_type=3
        )

        nodes = []
        edges = []

        # Add the PD sample node (center of graph)
        nodes.append({
            'data': {
                'id': f'pd_{sample.sample_id}',
                'label': sample.sample_id,
                'type': 'pd_sample',

                'sample_id': sample.sample_id,
                'project_id': sample.project_id,
                'sample_date': sample.sample_date.isoformat() if sample.sample_date else None
            
            }
        })

        # Traverse upstream: PD -> UP/FB
        if sample.up:
            up_sample = sample.up
            nodes.append({
            'data': {
                'id': f'up_{up_sample.sample_id}',
                'label': up_sample.sample_id,
                'type': 'up_sample',

                    'sample_id': up_sample.sample_id,
                    'sample_type': 'UP' if up_sample.sample_type == 1 else 'FB'
                
            }
        })
            edges.append({
            'data': {
                'id': f'edge_up_{up_sample.sample_id}_to_pd_{sample.sample_id}',
                'source': f'up_{up_sample.sample_id}',
                'target': f'pd_{sample.sample_id}',
                'label': 'processed to'
            }
        })

            # Try to go further upstream if UP has parent
            if hasattr(up_sample, 'fb') and up_sample.fb:
                fb_sample = up_sample.fb
                nodes.append({
            'data': {
                'id': f'fb_{fb_sample.sample_id}',
                'label': fb_sample.sample_id,
                'type': 'fb_sample',

                        'sample_id': fb_sample.sample_id,
                        'sample_type': 'FB'
                    
            }
        })
                edges.append({
            'data': {
                'id': f'edge_fb_{fb_sample.sample_id}_to_up_{up_sample.sample_id}',
                'source': f'fb_{fb_sample.sample_id}',
                'target': f'up_{up_sample.sample_id}',
                'label': 'processed to'
            }
        })

        # Traverse downstream: PD -> DN
        if sample.dn:
            dn = sample.dn
            nodes.append({
            'data': {
                'id': f'dn_{dn.dn}',
                'label': f'DN-{dn.dn}',
                'type': 'dn',

                    'dn': dn.dn,
                    'project_id': dn.project_id if hasattr(dn, 'project_id') else None
                
            }
        })
            edges.append({
            'data': {
                'id': f'edge_1',
                'source': f'pd_{sample.sample_id}',
                'target': f'dn_{dn.dn}',
                'label': 'input to'
            }
        })

        # Also check if this PD is output of any DSP DN
        dsp_dns_as_output = DspDnAssignment.objects.filter(
            output_pd_sample__sample_id=sample_id
        ).select_related('input_pd_sample')

        for dsp_dn in dsp_dns_as_output:
            # Add DSP DN node
            dn_node_id = f'dsp_dn_{dsp_dn.dn}'
            if not any(n.get('data', {}).get('id') == dn_node_id for n in nodes):
                nodes.append({
            'data': {
                'id': dn_node_id,
                'label': f'DN-{dsp_dn.dn}',
                'type': 'dsp_dn',

                        'dn': dsp_dn.dn,
                        'project_id': dsp_dn.project_id,
                        'unit_operation': dsp_dn.unit_operation
                    
            }
        })

            # Add edge: DN -> PD (output)
            edges.append({
            'data': {
                'id': f'edge_2',
                'source': dn_node_id,
                'target': f'pd_{sample.sample_id}',
                'label': 'output'
            }
        })

            # Add input PD if exists
            if dsp_dn.input_pd_sample:
                input_pd = dsp_dn.input_pd_sample
                input_node_id = f'pd_{input_pd.sample_id}'
                if not any(n.get('data', {}).get('id') == input_node_id for n in nodes):
                    nodes.append({
            'data': {
                'id': input_node_id,
                'label': input_pd.sample_id,
                'type': 'pd_sample',

                            'sample_id': input_pd.sample_id
                        
            }
        })

                # Add edge: input PD -> DN
                edges.append({
            'data': {
                'id': f'edge_input_pd_{input_pd.sample_id}_to_dspdn_{dsp_dn.dn}',
                'source': input_node_id,
                'target': dn_node_id,
                'label': 'input'
            }
        })


        # Also check if this PD is input to any DSP DN
        dsp_dns_as_input = DspDnAssignment.objects.filter(
            input_pd_sample__sample_id=sample_id
        ).select_related('output_pd_sample')

        for dsp_dn in dsp_dns_as_input:
            # Add DSP DN node
            dn_node_id = f'dsp_dn_{dsp_dn.dn}'
            if not any(n.get('data', {}).get('id') == dn_node_id for n in nodes):
                nodes.append({
            'data': {
                'id': dn_node_id,
                'label': f'DN-{dsp_dn.dn}',
                'type': 'dsp_dn',

                        'dn': dsp_dn.dn,
                        'project_id': dsp_dn.project_id,
                        'unit_operation': dsp_dn.unit_operation
                    
            }
        })

            # Edge already added above (PD -> DN as input)
            if not any(e.get('data', {}).get('source') == f'pd_{sample.sample_id}' and e.get('data', {}).get('target') == dn_node_id for e in edges):
                edges.append({
            'data': {
                'id': f'edge_3',
                'source': f'pd_{sample.sample_id}',
                'target': dn_node_id,
                'label': 'input'
            }
        })

            # Add output PD if exists
            if dsp_dn.output_pd_sample:
                output_pd = dsp_dn.output_pd_sample
                output_node_id = f'pd_{output_pd.sample_id}'
                if not any(n.get('data', {}).get('id') == output_node_id for n in nodes):
                    nodes.append({
            'data': {
                'id': output_node_id,
                'label': output_pd.sample_id,
                'type': 'pd_sample',

                            'sample_id': output_pd.sample_id
                        
            }
        })

                # Add edge: DN -> output PD
                edges.append({
            'data': {
                'id': f'edge_dspdn_{dsp_dn.dn}_to_output_pd_{output_pd.sample_id}',
                'source': dn_node_id,
                'target': output_node_id,
                'label': 'output'
            }
        })


        return success_response({
            'nodes': nodes,
            'edges': edges
        })

    except Exception as e:
        logger.error(f"Error in api_sample_lineage: {e}", exc_info=True)
        return error_response(str(e), status=500)
