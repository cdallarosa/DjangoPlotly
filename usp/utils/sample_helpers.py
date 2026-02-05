"""
Utility functions for creating analytical samples from harvested vessels.
"""
from django.utils import timezone
from analytical.models import AnalyticalSampleAnalysis
from plotly_integration.models import USPVessel
from .id_generators import generate_pd_sample_id


def create_pd_sample_from_harvest(vessel, harvest_data, analyst='System'):
    """
    Create an AnalyticalSampleAnalysis (PD#) record from a harvested vessel.

    Args:
        vessel (USPVessel): The vessel that was harvested
        harvest_data (dict): Dictionary containing:
            - harvest_date: Date the vessel was harvested
            - harvest_viability: Viability percentage (optional)
            - harvest_vcd: Viable cell density in cells/mL (optional)
            - harvest_volume: Harvest volume in mL (optional)
            - notes: Additional notes (optional)
        analyst (str): Name of the analyst creating the sample

    Returns:
        AnalyticalSampleAnalysis: The created PD sample record

    Raises:
        ValueError: If vessel is None or harvest_date is missing
    """
    if vessel is None:
        raise ValueError("Vessel cannot be None")

    if not harvest_data.get('harvest_date'):
        raise ValueError("harvest_date is required")

    # Generate new PD#
    pd_sample_id = generate_pd_sample_id()

    # Build description from vessel metadata
    description_parts = []
    if vessel.cell_line:
        description_parts.append(vessel.cell_line)
    if vessel.program:
        description_parts.append(f"Program: {vessel.program}")
    if vessel.clone:
        description_parts.append(f"Clone: {vessel.clone}")
    if vessel.vessel_type:
        description_parts.append(f"Vessel: {vessel.vessel_type}")

    description = " | ".join(description_parts)

    # Build notes from harvest data
    notes_parts = [f"Harvested from {vessel.vessel_id}"]
    if harvest_data.get('harvest_viability'):
        notes_parts.append(f"Viability: {harvest_data['harvest_viability']}%")
    if harvest_data.get('harvest_vcd'):
        vcd_millions = harvest_data['harvest_vcd'] / 1e6
        notes_parts.append(f"VCD: {vcd_millions:.2f}M cells/mL")
    if harvest_data.get('harvest_volume'):
        notes_parts.append(f"Volume: {harvest_data['harvest_volume']} mL")
    if harvest_data.get('notes'):
        notes_parts.append(f"Notes: {harvest_data['notes']}")

    combined_notes = " | ".join(notes_parts)

    # Create the analytical sample
    pd_sample = AnalyticalSampleAnalysis.objects.create(
        sample_id=pd_sample_id,
        sample_date=harvest_data['harvest_date'],
        project_id=vessel.project_id or '',
        description=description[:256],  # Truncate to max length
        analyst=analyst,
        notes=combined_notes,
        status='in_progress'  # New samples start as in progress
    )

    # Link vessel (ManyToMany relationship)
    pd_sample.vessels.add(vessel)

    return pd_sample


def create_pooled_pd_sample(vessels, pool_data, analyst='System'):
    """
    Create a single PD# sample from multiple pooled vessels.

    Args:
        vessels: QuerySet or list of USPVessel objects
        pool_data: Dict containing:
            - harvest_date: Date the vessels were harvested
            - harvest_volume: Total pooled volume in mL (required)
            - harvest_viability: Pool viability percentage (optional)
            - harvest_vcd: Pool VCD in cells/mL (optional)
            - notes: Additional notes (optional)
        analyst: Name of analyst creating the sample

    Returns:
        AnalyticalSampleAnalysis: The created pooled PD sample

    Raises:
        ValueError: If vessels is empty or harvest_date is missing
    """
    vessels_list = list(vessels)

    if not vessels_list:
        raise ValueError("Vessels list cannot be empty")

    if not pool_data.get('harvest_date'):
        raise ValueError("harvest_date is required")

    # Generate single PD#
    pd_sample_id = generate_pd_sample_id()

    # Build description from vessels
    vessel_ids = [v.vessel_id for v in vessels_list]
    vessel_list_str = ', '.join(vessel_ids)

    # Get project from first vessel (assuming all same project)
    project_id = vessels_list[0].project_id or ''

    # Get metadata from first vessel for description
    first_vessel = vessels_list[0]
    description_parts = []
    if first_vessel.cell_line:
        description_parts.append(first_vessel.cell_line)
    if first_vessel.program:
        description_parts.append(f"Program: {first_vessel.program}")
    if first_vessel.clone:
        description_parts.append(f"Clone: {first_vessel.clone}")
    description_parts.append(f"Pool of {len(vessels_list)} vessels")

    description = " | ".join(description_parts)

    # Build notes
    notes_parts = [f"Pooled sample from {len(vessels_list)} vessels: {vessel_list_str}"]
    if pool_data.get('harvest_viability'):
        notes_parts.append(f"Pool Viability: {pool_data['harvest_viability']}%")
    if pool_data.get('harvest_vcd'):
        vcd_millions = pool_data['harvest_vcd'] / 1e6
        notes_parts.append(f"Pool VCD: {vcd_millions:.2f}M cells/mL")
    if pool_data.get('harvest_volume'):
        notes_parts.append(f"Total Pool Volume: {pool_data['harvest_volume']} mL")
    if pool_data.get('notes'):
        notes_parts.append(f"Notes: {pool_data['notes']}")

    combined_notes = " | ".join(notes_parts)

    # Create the pooled PD sample
    pd_sample = AnalyticalSampleAnalysis.objects.create(
        sample_id=pd_sample_id,
        sample_date=pool_data['harvest_date'],
        project_id=project_id,
        description=description[:256],  # Truncate to max length
        analyst=analyst,
        notes=combined_notes,
        status='in_progress'
    )

    # Link all vessels to this PD# (ManyToMany)
    pd_sample.vessels.set(vessels_list)

    return pd_sample
