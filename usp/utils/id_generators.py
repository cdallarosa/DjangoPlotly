"""
Utility functions for generating unique IDs for USP-related entities.
"""
from analytical.models import AnalyticalSampleAnalysis


def generate_pd_sample_id():
    """
    Generate the next PD Sample ID in format PD#####

    Queries the AnalyticalSampleAnalysis table for the last PD# and increments.
    Format: PD00001, PD00002, etc.

    Returns:
        str: Next available PD sample ID (e.g., 'PD00001')
    """
    try:
        # Find all samples with IDs starting with 'PD'
        last_sample = AnalyticalSampleAnalysis.objects.filter(
            sample_id__startswith='PD'
        ).order_by('-sample_id').first()

        if last_sample and last_sample.sample_id.startswith('PD'):
            # Extract the numeric portion (skip 'PD' prefix)
            last_number_str = last_sample.sample_id[2:]

            # Try to parse as integer
            try:
                last_number = int(last_number_str)
                next_number = last_number + 1
            except ValueError:
                # If not a pure number, start from 1
                next_number = 1
        else:
            # No PD samples exist yet
            next_number = 1

        # Format as PD##### (5 digits, zero-padded)
        return f"PD{next_number:05d}"

    except Exception as e:
        # Fallback in case of any errors
        print(f"Error generating PD sample ID: {e}")
        return "PD00001"
