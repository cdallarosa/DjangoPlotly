"""
API endpoints for USP harvest management.
"""
import json
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db.models import Q
from django.utils.dateparse import parse_date

from plotly_integration.models import USPVessel
from analytical.models import AnalyticalSampleAnalysis
from usp.utils.sample_helpers import create_pd_sample_from_harvest, create_pooled_pd_sample


@require_http_methods(['GET'])
def list_unharvested_vessels(request):
    """
    List all vessels that have not been harvested yet.

    Returns vessels where is_harvested=False, ordered by inoculation date (oldest first).

    Response:
        {
            "success": true,
            "count": int,
            "vessels": [
                {
                    "vessel_id": str,
                    "project_id": str,
                    "cell_line": str,
                    "program": str,
                    "clone": str,
                    "vessel_type": str,
                    "vessel_size": str,
                    "inoculation_date": str (YYYY-MM-DD),
                    "status": str
                },
                ...
            ]
        }
    """
    try:
        # Query unharvested vessels
        vessels = USPVessel.objects.filter(
            is_harvested=False,
            is_archived=False,
            is_discarded=False
        ).order_by('inoculation_date')

        # Optional filters from query params
        project_filter = request.GET.get('project_id')
        if project_filter:
            vessels = vessels.filter(project_id__icontains=project_filter)

        cell_line_filter = request.GET.get('cell_line')
        if cell_line_filter:
            vessels = vessels.filter(cell_line__icontains=cell_line_filter)

        # Serialize vessel data
        vessels_data = []
        for vessel in vessels:
            vessels_data.append({
                'vessel_id': vessel.vessel_id,
                'project_id': vessel.project_id or '',
                'cell_line': vessel.cell_line or '',
                'program': vessel.program or '',
                'clone': vessel.clone or '',
                'vessel_type': vessel.vessel_type or '',
                'vessel_size': vessel.vessel_size or '',
                'inoculation_date': vessel.inoculation_date.isoformat() if vessel.inoculation_date else None,
                'status': vessel.status or 'Active',
                'pool_or_clone': vessel.pool_or_clone or '',
            })

        return JsonResponse({
            'success': True,
            'count': len(vessels_data),
            'vessels': vessels_data
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@require_http_methods(['GET'])
def list_harvested_vessels(request):
    """
    List all vessels that have been harvested, with their linked PD# samples.

    Returns vessels where is_harvested=True, ordered by harvest date (newest first).

    Response:
        {
            "success": true,
            "count": int,
            "vessels": [
                {
                    "vessel_id": str,
                    "project_id": str,
                    "cell_line": str,
                    "program": str,
                    "clone": str,
                    "harvest_date": str (YYYY-MM-DD),
                    "harvest_viability": float,
                    "harvest_vcd": float,
                    "harvest_volume": float,
                    "pd_sample_id": str,
                    "pd_status": str
                },
                ...
            ]
        }
    """
    try:
        # Query harvested vessels
        vessels = USPVessel.objects.filter(
            is_harvested=True
        ).select_related().order_by('-harvest_date')

        # Optional filters
        project_filter = request.GET.get('project_id')
        if project_filter:
            vessels = vessels.filter(project_id__icontains=project_filter)

        # Serialize vessel data with PD# link
        vessels_data = []
        for vessel in vessels:
            # Find linked PD# sample (ManyToMany relationship)
            pd_sample = vessel.analytical_samples.first()

            vessels_data.append({
                'vessel_id': vessel.vessel_id,
                'project_id': vessel.project_id or '',
                'cell_line': vessel.cell_line or '',
                'program': vessel.program or '',
                'clone': vessel.clone or '',
                'harvest_date': vessel.harvest_date.isoformat() if vessel.harvest_date else None,
                'harvest_viability': vessel.harvest_viability,
                'harvest_vcd': vessel.harvest_vcd,
                'harvest_volume': vessel.harvest_volume,
                'pd_sample_id': pd_sample.sample_id if pd_sample else None,
                'pd_status': pd_sample.status if pd_sample else None,
                'is_pool': pd_sample.vessels.count() > 1 if pd_sample else False,  # Pool indicator
            })

        return JsonResponse({
            'success': True,
            'count': len(vessels_data),
            'vessels': vessels_data
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@require_http_methods(['POST'])
def record_harvest(request):
    """
    Record harvest data for multiple vessels and create PD# samples.

    Request body:
        {
            "harvests": [
                {
                    "vessel_id": str (required),
                    "harvest_date": str (YYYY-MM-DD, required),
                    "harvest_viability": float (optional),
                    "harvest_vcd": float (optional),
                    "harvest_volume": float (optional),
                    "notes": str (optional)
                },
                ...
            ],
            "analyst": str (required)
        }

    Response:
        {
            "success": true,
            "updated_count": int,
            "created_samples": [
                {
                    "vessel_id": str,
                    "pd_sample_id": str
                },
                ...
            ],
            "errors": []
        }
    """
    try:
        data = json.loads(request.body)
        harvests_data = data.get('harvests', [])
        is_pool = data.get('is_pool', False)
        analyst = data.get('analyst', 'System')

        if not harvests_data:
            return JsonResponse({
                'success': False,
                'error': 'No harvest data provided'
            }, status=400)

        updated_vessels = []
        created_samples = []
        errors = []

        # POOLED WORKFLOW: Create single PD# for multiple vessels
        if is_pool:
            try:
                # Extract vessel IDs and get pool data
                vessel_ids = [h.get('vessel_id') for h in harvests_data]
                pool_data = harvests_data[0]  # Single set of harvest data for the pool

                # Parse harvest date
                harvest_date_str = pool_data.get('harvest_date')
                if not harvest_date_str:
                    return JsonResponse({
                        'success': False,
                        'error': 'Missing harvest_date for pool'
                    }, status=400)

                harvest_date = parse_date(harvest_date_str)

                # Get all vessels
                vessels = USPVessel.objects.filter(vessel_id__in=vessel_ids)

                # Check if any already harvested
                already_harvested = vessels.filter(is_harvested=True)
                if already_harvested.exists():
                    return JsonResponse({
                        'success': False,
                        'error': f'Some vessels already harvested: {", ".join(already_harvested.values_list("vessel_id", flat=True))}'
                    }, status=400)

                # Create single pooled PD# sample
                pd_sample = create_pooled_pd_sample(
                    vessels=vessels,
                    pool_data={
                        'harvest_date': harvest_date,
                        'harvest_volume': pool_data.get('harvest_volume'),
                        'harvest_viability': pool_data.get('harvest_viability'),
                        'harvest_vcd': pool_data.get('harvest_vcd'),
                        'notes': pool_data.get('notes', '')
                    },
                    analyst=analyst
                )

                # Update all vessels in pool
                vessel_count = vessels.count()
                volume_per_vessel = pool_data.get('harvest_volume', 0) / vessel_count if vessel_count > 0 else 0

                for vessel in vessels:
                    vessel.harvest_date = harvest_date
                    vessel.harvest_viability = pool_data.get('harvest_viability')
                    vessel.harvest_vcd = pool_data.get('harvest_vcd')
                    vessel.harvest_volume = volume_per_vessel
                    vessel.is_harvested = True
                    vessel.status = 'Complete'

                    # Append pool notes
                    pool_note = f"[Harvest {harvest_date}] Pooled into {pd_sample.sample_id}"
                    if pool_data.get('notes'):
                        pool_note += f" | {pool_data['notes']}"

                    if vessel.notes:
                        vessel.notes += f"\n\n{pool_note}"
                    else:
                        vessel.notes = pool_note

                    vessel.save()
                    updated_vessels.append(vessel.vessel_id)

                created_samples.append({
                    'is_pool': True,
                    'vessel_ids': vessel_ids,
                    'vessel_count': vessel_count,
                    'pd_sample_id': pd_sample.sample_id
                })

                return JsonResponse({
                    'success': True,
                    'is_pool': True,
                    'updated_count': len(updated_vessels),
                    'created_samples': created_samples,
                    'errors': []
                })

            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'error': f'Pool creation failed: {str(e)}'
                }, status=500)

        # INDIVIDUAL WORKFLOW: Create separate PD# for each vessel
        for harvest_data in harvests_data:
            try:
                vessel_id = harvest_data.get('vessel_id')
                if not vessel_id:
                    errors.append({'error': 'Missing vessel_id', 'data': harvest_data})
                    continue

                # Get the vessel
                vessel = USPVessel.objects.get(vessel_id=vessel_id)

                # Check if already harvested
                if vessel.is_harvested:
                    errors.append({
                        'vessel_id': vessel_id,
                        'error': 'Vessel already harvested'
                    })
                    continue

                # Parse harvest date
                harvest_date_str = harvest_data.get('harvest_date')
                if harvest_date_str:
                    harvest_date = parse_date(harvest_date_str)
                else:
                    errors.append({
                        'vessel_id': vessel_id,
                        'error': 'Missing harvest_date'
                    })
                    continue

                # Update vessel with harvest data
                vessel.harvest_date = harvest_date
                vessel.harvest_viability = harvest_data.get('harvest_viability')
                vessel.harvest_vcd = harvest_data.get('harvest_vcd')
                vessel.harvest_volume = harvest_data.get('harvest_volume')
                vessel.is_harvested = True
                vessel.status = 'Complete'

                # Append notes if provided
                if harvest_data.get('notes'):
                    if vessel.notes:
                        vessel.notes += f"\n\n[Harvest {harvest_date}] {harvest_data['notes']}"
                    else:
                        vessel.notes = f"[Harvest {harvest_date}] {harvest_data['notes']}"

                vessel.save()
                updated_vessels.append(vessel_id)

                # Create PD# sample
                pd_sample = create_pd_sample_from_harvest(
                    vessel=vessel,
                    harvest_data={
                        'harvest_date': harvest_date,
                        'harvest_viability': harvest_data.get('harvest_viability'),
                        'harvest_vcd': harvest_data.get('harvest_vcd'),
                        'harvest_volume': harvest_data.get('harvest_volume'),
                        'notes': harvest_data.get('notes', '')
                    },
                    analyst=analyst
                )

                created_samples.append({
                    'vessel_id': vessel_id,
                    'pd_sample_id': pd_sample.sample_id
                })

            except USPVessel.DoesNotExist:
                errors.append({
                    'vessel_id': vessel_id,
                    'error': 'Vessel not found'
                })
            except Exception as e:
                errors.append({
                    'vessel_id': vessel_id,
                    'error': str(e)
                })

        return JsonResponse({
            'success': len(errors) == 0,
            'updated_count': len(updated_vessels),
            'created_samples': created_samples,
            'errors': errors
        })

    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON in request body'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@require_http_methods(['GET'])
def vessel_details(request, vessel_id):
    """
    Get detailed information for a specific vessel.

    Args:
        vessel_id (str): Vessel ID (e.g., 'UPFB0001')

    Response:
        {
            "success": true,
            "vessel": {
                ... full vessel data ...
            }
        }
    """
    try:
        vessel = USPVessel.objects.get(vessel_id=vessel_id)

        vessel_data = {
            'vessel_id': vessel.vessel_id,
            'project_id': vessel.project_id or '',
            'cell_line': vessel.cell_line or '',
            'program': vessel.program or '',
            'clone': vessel.clone or '',
            'vessel_type': vessel.vessel_type or '',
            'vessel_size': vessel.vessel_size or '',
            'inoculation_date': vessel.inoculation_date.isoformat() if vessel.inoculation_date else None,
            'inoculation_density': vessel.inoculation_density,
            'harvest_date': vessel.harvest_date.isoformat() if vessel.harvest_date else None,
            'harvest_viability': vessel.harvest_viability,
            'harvest_vcd': vessel.harvest_vcd,
            'harvest_volume': vessel.harvest_volume,
            'is_harvested': vessel.is_harvested,
            'status': vessel.status or '',
            'notes': vessel.notes or '',
        }

        return JsonResponse({
            'success': True,
            'vessel': vessel_data
        })

    except USPVessel.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Vessel not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
