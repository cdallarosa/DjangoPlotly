"""
Data helper functions for UPFB Purification Tracking Dashboard.

This module provides functions to query and aggregate data from multiple tables
to display UPFB purification tracking information.
"""

from typing import List, Dict, Any, Optional
from plotly_integration.models import (
    USPVessel,
    LimsDnAssignment,
    LimsSampleAnalysis,
)


def get_upfb_purification_data() -> List[Dict[str, Any]]:
    """
    Get all UPFB records with their associated ProA DN#, PSEC DN#,
    and output PD# with SEC metrics.

    Returns:
        List of dictionaries containing UPFB purification data with columns:
        - upfb: UPFB vessel ID (e.g., 'UPFB0517')
        - project_id: Project identifier (e.g., 'SI-49T5')
        - fed_batch_volume: Harvest volume in mL
        - protein_a_step: ProA DN# and date (e.g., 'DN1234 (2024-01-15)')
        - psec_step: PSEC DN# and date (e.g., 'DN1235 (2024-01-20)')
        - pd_number: Output PD sample ID (e.g., 'PD456')
        - volume: Sample volume (if available)
        - concentration: Protein concentration in mg/mL (A280 result)
        - hmw: High Molecular Weight percentage from SEC
        - mp: Main Peak percentage from SEC
        - lmw: Low Molecular Weight percentage from SEC
    """
    data = []

    # Get all UPFB records
    upfbs = USPVessel.objects.all().select_related('process_step')

    for upfb in upfbs:
        # Initialize row data with UPFB information
        row = {
            'upfb': upfb.vessel_id or '',
            'project_id': upfb.project_id or '',
            'fed_batch_volume': upfb.harvest_volume if upfb.harvest_volume is not None else None,
            'protein_a_step': '',
            'psec_step': '',
            'pd_number': '',
            'volume': None,
            'concentration': None,
            'hmw': None,
            'mp': None,
            'lmw': None
        }

        if not upfb.project_id:
            # If no project_id, we can't look up DN assignments
            data.append(row)
            continue

        # Find Protein A (ProA) DN assignment
        # Unit operation can be 'ProA', 'Protein A', etc. - case insensitive
        proa_dn = LimsDnAssignment.objects.filter(
            project_id=upfb.project_id,
            unit_operation__iregex=r'^proa|protein\s*a$'
        ).order_by('-created_at').first()

        if proa_dn:
            date_str = proa_dn.created_at.strftime('%Y-%m-%d') if proa_dn.created_at else ''
            row['protein_a_step'] = f"DN{proa_dn.dn} ({date_str})" if date_str else f"DN{proa_dn.dn}"

        # Find PSEC DN assignment
        psec_dn = LimsDnAssignment.objects.filter(
            project_id=upfb.project_id,
            unit_operation__iexact='PSEC'
        ).select_related(
            'output_pd_sample__sec_result'
        ).order_by('-created_at').first()

        if psec_dn:
            # Add PSEC DN info
            date_str = psec_dn.created_at.strftime('%Y-%m-%d') if psec_dn.created_at else ''
            row['psec_step'] = f"DN{psec_dn.dn} ({date_str})" if date_str else f"DN{psec_dn.dn}"

            # Get output PD sample from PSEC DN
            if psec_dn.output_pd_sample:
                pd_sample = psec_dn.output_pd_sample
                row['pd_number'] = pd_sample.sample_id or ''

                # Get concentration (A280 result)
                if pd_sample.a280_result is not None:
                    row['concentration'] = round(pd_sample.a280_result, 2)

                # Get SEC results (HMW, MP, LMW percentages)
                if hasattr(pd_sample, 'sec_result') and pd_sample.sec_result:
                    sec_result = pd_sample.sec_result
                    if sec_result.hmw is not None:
                        row['hmw'] = round(sec_result.hmw, 2)
                    if sec_result.main_peak is not None:
                        row['mp'] = round(sec_result.main_peak, 2)
                    if sec_result.lmw is not None:
                        row['lmw'] = round(sec_result.lmw, 2)

        data.append(row)

    return data


def format_upfb_data_for_display(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Format UPFB data for display in DataTable.
    Replaces None values with display-friendly alternatives.

    Args:
        data: Raw data from get_upfb_purification_data()

    Returns:
        Formatted data ready for display
    """
    formatted = []

    for row in data:
        formatted_row = {}
        for key, value in row.items():
            if value is None or value == '':
                # Display '-' for missing numeric values, empty string for text
                if key in ['fed_batch_volume', 'volume', 'concentration', 'hmw', 'mp', 'lmw']:
                    formatted_row[key] = '-'
                else:
                    formatted_row[key] = ''
            else:
                formatted_row[key] = value

        formatted.append(formatted_row)

    return formatted


def get_upfb_count() -> int:
    """Get the total count of UPFB records."""
    return USPVessel.objects.count()


def refresh_upfb_data() -> List[Dict[str, Any]]:
    """
    Convenience function to get fresh UPFB data.
    Useful for refresh button callbacks.

    Returns:
        Formatted UPFB purification data ready for display
    """
    raw_data = get_upfb_purification_data()
    return format_upfb_data_for_display(raw_data)
