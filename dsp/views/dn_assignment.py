"""
Views for DN Assignment app
Handles both page rendering and API endpoints
"""
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db.models import Q, Prefetch
from django.contrib.auth.decorators import login_required
from dsp.models import DspDnAssignment
from plotly_integration.models import LimsSampleAnalysis
from dsp.utils.api_helpers import (
    success_response, error_response,
    validate_required_fields
)
import logging
import json

logger = logging.getLogger(__name__)


# ===========================
# Helper Functions
# ===========================

def _format_project_id(value):
    """
    Format project ID to SI-### format.
    Handles: "SI-123", "si-123", "SI 123", "si 123", "123", "212x19" -> "SI-123", "SI-212X19"
    Preserves full alphanumeric identifier and capitalizes letters (e.g., "212x19" -> "212X19")
    """
    if not value:
        return None

    # Strip whitespace and convert to string
    value = str(value).strip()
    if not value:
        return None

    import re

    # Check if it already starts with SI- (case insensitive)
    if re.match(r'^si-', value, re.IGNORECASE):
        # Extract everything after SI- and re-format properly
        identifier = re.sub(r'^si-\s*', '', value, flags=re.IGNORECASE)
        # Remove any extra spaces/dashes at the start
        identifier = identifier.lstrip('- ')
        return f"SI-{identifier.upper()}" if identifier else value

    # Check if it starts with SI (without dash)
    if re.match(r'^si\s+', value, re.IGNORECASE):
        # Extract everything after SI and spaces
        identifier = re.sub(r'^si\s+', '', value, flags=re.IGNORECASE)
        return f"SI-{identifier.upper()}" if identifier else value

    # Otherwise, add SI- prefix to the entire value and uppercase it
    return f"SI-{value.upper()}"


# ===========================
# Page Views
# ===========================

def index(request):
    """Main DN Assignment list page"""
    return render(request, 'dn_assignment/index.html')


def edit(request, dn_id):
    """DN edit page"""
    dn = get_object_or_404(
        DspDnAssignment.objects.select_related(
            'input_pd_sample',
            'output_pd_sample',
            'created_by',
            'assigned_to'
        ),
        dn=dn_id
    )
    return render(request, 'dn_assignment/edit.html', {'dn': dn})


def lineage(request, dn_id):
    """DN lineage visualization page"""
    dn = get_object_or_404(DspDnAssignment, dn=dn_id)
    return render(request, 'dn_assignment/lineage.html', {'dn': dn})


# ===========================
# API Endpoints
# ===========================

@require_http_methods(['GET'])
def api_list_dns(request):
    """
    List DNs with filtering and pagination

    Query params:
        project: Filter by project ID
        status: Filter by status
        unit_operation: Filter by unit operation
        search: Search in DN, project, notes
        page: Page number (default 1)
        page_size: Items per page (default 50)
    """
    try:
        # Base queryset with related data
        queryset = DspDnAssignment.objects.select_related(
            'input_pd_sample',
            'output_pd_sample',
            'created_by',
            'assigned_to'
        ).order_by('-dn')[:500]  # Limit to recent 500 DNs

        # Apply filters
        project = request.GET.get('project', '').strip()
        if project:
            queryset = queryset.filter(project_id__icontains=project)

        status = request.GET.get('status', '').strip()
        if status:
            queryset = queryset.filter(status=status)

        unit_op = request.GET.get('unit_operation', '').strip()
        if unit_op:
            queryset = queryset.filter(unit_operation=unit_op)

        # Search across multiple fields
        search = request.GET.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(dn__icontains=search) |
                Q(project_id__icontains=search) |
                Q(notes__icontains=search) |
                Q(scouting_details__icontains=search)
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
        for dn in queryset:
            data.append({
                'id': dn.id,
                'id': dn.id,
                'dn': dn.dn,
                'project_id': dn.project_id,
                'unit_operation': dn.unit_operation or '',
                'status': dn.status,
                'created_by': dn.created_by.username if dn.created_by else '',
                'assigned_to': dn.assigned_to.username if dn.assigned_to else '',
                'scouting_details': dn.scouting_details or '',
                'notes': dn.notes or '',
                'created_date': dn.created_at.isoformat() if dn.created_at else None,
                'created_at': dn.created_at.isoformat() if dn.created_at else None,
                'updated_at': dn.updated_at.isoformat() if dn.updated_at else None,
            })

        return success_response({
            'dns': data,
            'total_count': total_count,
            'page': page,
            'page_size': page_size,
            'total_pages': (total_count + page_size - 1) // page_size
        })

    except Exception as e:
        logger.error(f"Error in api_list_dns: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['GET'])
def api_get_dn(request, dn_id):
    """Get single DN details"""
    try:
        dn = get_object_or_404(
            DspDnAssignment.objects.select_related(
                'input_pd_sample',
                'output_pd_sample',
                'created_by',
                'assigned_to'
            ),
            dn=dn_id
        )

        data = {
            'dn': dn.dn,
            'project_id': dn.project_id,
            'unit_operation': dn.unit_operation or '',
            'status': dn.status,
            'created_by': dn.created_by.username if dn.created_by else '',
            'assigned_to': dn.assigned_to.username if dn.assigned_to else '',
            'scouting_details': dn.scouting_details or '',
            'notes': dn.notes or '',
            'input_sample_id': dn.input_pd_sample_id,
            'output_sample_id': dn.output_pd_sample_id,
            'input_volume': dn.input_volume,
            'input_concentration': dn.input_concentration,
            'output_volume': dn.output_volume,
            'output_concentration': dn.output_concentration,
            'created_at': dn.created_at.isoformat() if dn.created_at else None,
            'updated_at': dn.updated_at.isoformat() if dn.updated_at else None,
        }

        return success_response(data)

    except Exception as e:
        logger.error(f"Error in api_get_dn: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['POST'])
def api_create_dns(request):
    """
    Create multiple DNs from batch entry

    Expects JSON body:
    {
        "dns": [
            {
                "project_id": "FD-001",
                "unit_operation": "ProA",
                "status": "Pending",
                ...
            }
        ]
    }
    """
    try:
        data = json.loads(request.body)
        dns_data = data.get('dns', [])

        if not dns_data:
            return error_response("No DN data provided", status=400)

        created_dns = []
        errors = []

        for idx, dn_data in enumerate(dns_data):
            try:
                # Validate required fields
                required = ['project_id', 'unit_operation']
                missing = validate_required_fields(dn_data, required)
                if missing:
                    errors.append(f"Row {idx + 1}: Missing fields: {', '.join(missing)}")
                    continue

                # Get next DN number
                last_dn = DspDnAssignment.objects.order_by('-dn').first()
                next_dn = (last_dn.dn + 1) if last_dn else 1

                # Create DN
                dn = DspDnAssignment.objects.create(
                    dn=next_dn,
                    project_id=dn_data['project_id'],
                    unit_operation=dn_data['unit_operation'],
                    status=dn_data.get('status', 'Pending'),
                    scouting_details=dn_data.get('scouting_details', ''),
                    notes=dn_data.get('notes', ''),
                    study_name=dn_data.get('study_name', ''),
                    experiment_purpose=dn_data.get('experiment_purpose', ''),
                )

                created_dns.append({
                    'dn': dn.dn,
                    'project_id': dn.project_id,
                    'unit_operation': dn.unit_operation
                })

            except Exception as e:
                errors.append(f"Row {idx + 1}: {str(e)}")

        if errors and not created_dns:
            return error_response("Failed to create any DNs: " + "; ".join(errors), status=400)

        response_data = {
            'created': created_dns,
            'created_count': len(created_dns)
        }

        if errors:
            response_data['errors'] = errors

        return success_response(response_data)

    except json.JSONDecodeError:
        return error_response("Invalid JSON data", status=400)
    except Exception as e:
        logger.error(f"Error in api_create_dns: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['PUT', 'PATCH'])
def api_update_dn(request, dn_id):
    """
    Update DN details

    Expects JSON body with fields to update
    """
    try:
        dn = get_object_or_404(DspDnAssignment, dn=dn_id)
        data = json.loads(request.body)

        # Update allowed fields
        updatable_fields = [
            'project_id', 'unit_operation', 'status', 'scouting_details',
            'notes', 'study_name', 'experiment_purpose',
            'input_volume', 'input_concentration',
            'output_volume', 'output_concentration'
        ]

        for field in updatable_fields:
            if field in data:
                setattr(dn, field, data[field])

        # Handle sample linking
        if 'input_sample_id' in data:
            if data['input_sample_id']:
                dn.input_pd_sample_id = data['input_sample_id']
            else:
                dn.input_pd_sample_id = None

        if 'output_sample_id' in data:
            if data['output_sample_id']:
                dn.output_pd_sample_id = data['output_sample_id']
            else:
                dn.output_pd_sample_id = None

        dn.save()

        return success_response({
            'message': 'DN updated successfully',
            'dn': dn.dn
        })

    except json.JSONDecodeError:
        return error_response("Invalid JSON data", status=400)
    except Exception as e:
        logger.error(f"Error in api_update_dn: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['PATCH'])
def api_update_dn_field(request, dn_id):
    """
    Update single DN field (for inline editing with optimistic locking)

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
        dn = get_object_or_404(DspDnAssignment, dn=dn_id)

        # Optimistic lock check using timestamp
        if client_updated_at:
            server_updated_at = dn.updated_at.isoformat()

            # Compare timestamps - if different, another user modified the record
            if server_updated_at != client_updated_at:
                return JsonResponse({
                    'status': 'error',
                    'error': 'This record was modified by another user. Please refresh.',
                    'server_updated_at': server_updated_at
                }, status=409)  # 409 Conflict

        # Validate field is editable
        updatable_fields = [
            'project_id', 'unit_operation', 'status', 'scouting_details',
            'notes', 'study_name', 'experiment_purpose',
            'input_volume', 'input_concentration',
            'output_volume', 'output_concentration',
            'input_sample', 'output_sample'
        ]

        if field not in updatable_fields:
            return error_response(f"Field '{field}' is not editable", status=403)

        # Additional validation for specific fields
        if field in ['input_volume', 'output_volume', 'input_concentration', 'output_concentration']:
            # Convert to float and validate
            if value is not None and value != '':
                try:
                    value = float(value)
                    if value < 0:
                        return error_response(f"{field} cannot be negative", status=400)
                except (ValueError, TypeError):
                    return error_response(f"Invalid number for {field}", status=400)
            else:
                value = None

        # Handle fields with special formatting
        if field == 'project_id':
            # Smart formatting for project IDs
            # Handles: "SI-123", "si-123", "SI 123", "si 123", "123" -> "SI-123"
            formatted_value = _format_project_id(value)
            dn.project_id = formatted_value
            dn.save()
            value = formatted_value  # Return formatted value to client
        else:
            # Update regular field
            setattr(dn, field, value)
            dn.save()  # updated_at automatically incremented by auto_now

        return success_response({
            'dn': dn.dn,
            'field': field,
            'value': value,
            'updated_at': dn.updated_at.isoformat()
        })

    except json.JSONDecodeError:
        return error_response("Invalid JSON data", status=400)
    except Exception as e:
        logger.error(f"Error updating DN field: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['GET'])
def api_unit_operations(request):
    """Get list of available unit operations"""
    try:
        unit_ops = [
            'ProA', 'AEX', 'CEX', 'CHT', 'VI', 'UFDF', 'DF', 'SMG', 'PSEC', 'MM-AEX'
        ]
        return success_response(unit_ops)
    except Exception as e:
        logger.error(f"Error in api_unit_operations: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['GET'])
def api_pd_samples(request):
    """
    Search PD samples for autocomplete

    Query params:
        q: Search query
        limit: Max results (default 20)
    """
    try:
        query = request.GET.get('q', '').strip()
        limit = int(request.GET.get('limit', 20))

        if not query:
            return success_response([])

        # Search for PD samples (sample_type = 3)
        samples = LimsSampleAnalysis.objects.filter(
            sample_id__icontains=query,
            sample_type=3
        ).values('sample_id', 'id')[:limit]

        results = [
            {
                'id': s['id'],
                'sample_id': s['sample_id']
            }
            for s in samples
        ]

        return success_response(results)

    except Exception as e:
        logger.error(f"Error in api_pd_samples: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['GET'])
def api_dn_lineage(request, dn_id):
    """
    Get DN lineage data for visualization

    Returns genealogy showing input/output sample relationships
    """
    try:
        dn = get_object_or_404(
            DspDnAssignment.objects.select_related(
                'input_pd_sample',
                'output_pd_sample'
            ),
            dn=dn_id
        )

        nodes = []
        edges = []

        # Add DN node
        nodes.append({
            'id': f'dn_{dn.dn}',
            'label': f'DN-{dn.dn}',
            'type': 'dn',
            'data': {
                'dn': dn.dn,
                'project_id': dn.project_id,
                'unit_operation': dn.unit_operation,
                'status': dn.status
            }
        })

        # Add input sample if exists
        if dn.input_pd_sample:
            sample = dn.input_pd_sample
            nodes.append({
                'id': f'pd_{sample.id}',
                'label': sample.sample_id,
                'type': 'pd_sample',
                'data': {
                    'sample_id': sample.sample_id,
                    'sample_type': 'PD'
                }
            })
            edges.append({
                'source': f'pd_{sample.id}',
                'target': f'dn_{dn.dn}',
                'label': 'input'
            })

        # Add output sample if exists
        if dn.output_pd_sample:
            sample = dn.output_pd_sample
            nodes.append({
                'id': f'pd_{sample.id}',
                'label': sample.sample_id,
                'type': 'pd_sample',
                'data': {
                    'sample_id': sample.sample_id,
                    'sample_type': 'PD'
                }
            })
            edges.append({
                'source': f'dn_{dn.dn}',
                'target': f'pd_{sample.id}',
                'label': 'output'
            })

        return success_response({
            'nodes': nodes,
            'edges': edges
        })

    except Exception as e:
        logger.error(f"Error in api_dn_lineage: {e}", exc_info=True)
        return error_response(str(e), status=500)


# ===========================
# Mass Balance Views
# ===========================

def mass_balance(request):
    """Mass Balance table page"""
    return render(request, 'dn_assignment/mass_balance.html')


@require_http_methods(['GET'])
def api_mass_balance_list(request):
    """
    Get mass balance data for all DNs
    
    Returns DN data with mass balance fields and calculated values
    """
    try:
        # Get recent DNs with mass balance data
        dns = DspDnAssignment.objects.select_related(
            'input_pd_sample',
            'output_pd_sample'
        ).order_by('-dn')[:500]
        
        data = []
        for dn in dns:
            # Calculate values using model properties
            input_amount = dn.input_protein_mg
            output_amount = dn.output_protein_mg
            yield_pct = dn.yield_percentage
            
            data.append({
                'dn': dn.dn,
                'project_id': dn.project_id,
                'unit_operation': dn.unit_operation or '',
                'input_volume': dn.input_volume,
                'input_concentration': dn.input_concentration,
                'output_volume': dn.output_volume,
                'output_concentration': dn.output_concentration,
                'input_amount': round(input_amount, 2) if input_amount else None,
                'output_amount': round(output_amount, 2) if output_amount else None,
                'yield_pct': round(yield_pct, 1) if yield_pct else None,
            })
        
        return success_response(data)
        
    except Exception as e:
        logger.error(f"Error in api_mass_balance_list: {e}", exc_info=True)
        return error_response(str(e), status=500)


@require_http_methods(['POST'])
def api_mass_balance_update(request):
    """
    Update mass balance data for one or more DNs
    
    Expects JSON body:
    {
        "updates": [
            {
                "dn": 123,
                "input_volume": 100.0,
                "input_concentration": 5.2,
                "output_volume": 95.0,
                "output_concentration": 4.8
            }
        ]
    }
    """
    try:
        data = json.loads(request.body)
        updates = data.get('updates', [])
        
        if not updates:
            return error_response("No updates provided", status=400)
        
        updated_count = 0
        errors = []
        
        for update in updates:
            try:
                dn_number = update.get('dn')
                if not dn_number:
                    errors.append("Missing DN number in update")
                    continue
                
                dn = DspDnAssignment.objects.get(dn=dn_number)
                
                # Update mass balance fields
                if 'input_volume' in update:
                    value = update['input_volume']
                    dn.input_volume = float(value) if value not in [None, ''] else None
                    
                if 'input_concentration' in update:
                    value = update['input_concentration']
                    dn.input_concentration = float(value) if value not in [None, ''] else None
                    
                if 'output_volume' in update:
                    value = update['output_volume']
                    dn.output_volume = float(value) if value not in [None, ''] else None
                    
                if 'output_concentration' in update:
                    value = update['output_concentration']
                    dn.output_concentration = float(value) if value not in [None, ''] else None
                
                dn.save()
                updated_count += 1
                
            except DspDnAssignment.DoesNotExist:
                errors.append(f"DN {dn_number} not found")
            except (ValueError, TypeError) as e:
                errors.append(f"DN {dn_number}: Invalid value - {str(e)}")
            except Exception as e:
                errors.append(f"DN {dn_number}: {str(e)}")
        
        response_data = {
            'updated_count': updated_count,
            'message': f'Successfully updated {updated_count} DN(s)'
        }
        
        if errors:
            response_data['errors'] = errors
            
        return success_response(response_data)
        
    except json.JSONDecodeError:
        return error_response("Invalid JSON data", status=400)
    except Exception as e:
        logger.error(f"Error in api_mass_balance_update: {e}", exc_info=True)
        return error_response(str(e), status=500)
