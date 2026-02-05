"""
SEC Plotting Utilities
Functions for generating SEC chromatography plots and analysis
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import json
import re


def natural_sort_key(sample_name):
    """
    Extract prefix and numeric components from sample name for natural sorting.

    Examples:
        'UP001' -> ('UP', 1)
        'UPFB0012' -> ('UPFB', 12)
        'FB10' -> ('FB', 10)
        'PD002' -> ('PD', 2)

    This ensures samples are sorted by prefix first, then numerically within each prefix.
    """
    # Match pattern: prefix (letters) + number
    match = re.match(r'([A-Za-z]+)(\d+)', sample_name)
    if match:
        prefix = match.group(1)
        number = int(match.group(2))
        return (prefix, number)
    # Fallback for non-standard names
    return (sample_name, 0)


def fetch_time_series_data(unified_keys_timeseries, channel=None):
    """
    Fetch time series data using unified_key_timeseries directly
    OPTIMIZED: Uses values_list() and defaultdict for faster data grouping

    PERFORMANCE OPTIMIZATIONS:
    - values_list() instead of values() for faster iteration (tuples vs dicts)
    - defaultdict for O(1) group creation instead of dict.setdefault()
    - Build dict-of-lists directly for faster DataFrame creation
    - Reduced memory allocations by building lists instead of list-of-dicts

    Args:
        unified_keys_timeseries: List of unified_key_timeseries values (integers)
        channel: Optional channel filter (1=UV280, 2=UV260, 3=Pressure, None=all channels)

    Returns:
        dict: {unified_key_timeseries: DataFrame with time + requested channel(s)}
    """
    from analytical.models import EmpowerTimeSeriesData
    from collections import defaultdict

    # Convert to integers if needed
    timeseries_keys = [int(key) if isinstance(key, str) else key for key in unified_keys_timeseries]
    print(f"    [FETCH] fetch_time_series_data: Fetching {len(timeseries_keys)} timeseries, channel={channel or 'ALL'}")

    # Determine which columns to fetch based on channel parameter
    if channel == 1:
        fields = ('unified_key_timeseries', 'time', 'channel_1')
        channel_names = ['channel_1']
    elif channel == 2:
        fields = ('unified_key_timeseries', 'time', 'channel_2')
        channel_names = ['channel_2']
    elif channel == 3:
        fields = ('unified_key_timeseries', 'time', 'channel_3')
        channel_names = ['channel_3']
    else:
        # Fetch all channels
        fields = ('unified_key_timeseries', 'time', 'channel_1', 'channel_2', 'channel_3')
        channel_names = ['channel_1', 'channel_2', 'channel_3']

    # OPTIMIZED: Use values_list() for faster iteration (returns tuples, not dicts)
    timeseries_qs = EmpowerTimeSeriesData.objects.filter(
        unified_key_timeseries__in=timeseries_keys
    ).values_list(*fields).order_by('unified_key_timeseries', 'time')

    timeseries_count = len(timeseries_qs)
    print(f"    [FETCH] Found {timeseries_count} timeseries rows")

    # OPTIMIZED: Use defaultdict with lambda to create dict-of-lists structure
    # This is ~2x faster than list-of-dicts for DataFrame creation
    timeseries_by_key = defaultdict(lambda: defaultdict(list))

    # Group data by unified_key_timeseries
    if channel:
        # Single channel case: unpack 3 values (ts_key, time, channel_value)
        for ts_key, time_val, channel_val in timeseries_qs:
            timeseries_by_key[ts_key]['time'].append(time_val)
            timeseries_by_key[ts_key][channel_names[0]].append(channel_val)
    else:
        # All channels case: unpack 5 values (ts_key, time, ch1, ch2, ch3)
        for ts_key, time_val, ch1, ch2, ch3 in timeseries_qs:
            timeseries_by_key[ts_key]['time'].append(time_val)
            timeseries_by_key[ts_key]['channel_1'].append(ch1)
            timeseries_by_key[ts_key]['channel_2'].append(ch2)
            timeseries_by_key[ts_key]['channel_3'].append(ch3)

    print(f"    [FETCH] Grouped into {len(timeseries_by_key)} timeseries")

    # Create DataFrames for each timeseries key
    # OPTIMIZED: pd.DataFrame(dict_of_lists) is much faster than pd.DataFrame(list_of_dicts)
    data_dict = {}
    for ts_key in timeseries_keys:
        if ts_key in timeseries_by_key:
            # Convert defaultdict to regular dict for pandas
            df = pd.DataFrame(dict(timeseries_by_key[ts_key]))
            data_dict[ts_key] = df
            print(f"    [OK] timeseries_key {ts_key} -> {len(df)} rows")
        else:
            # Empty DataFrame with correct columns
            empty_df = pd.DataFrame(columns=['time'] + channel_names)
            data_dict[ts_key] = empty_df
            print(f"    [WARN] timeseries_key {ts_key} -> NO DATA")

    return data_dict


def fetch_sample_metadata(unified_keys):
    """
    Fetch sample metadata using unified keys
    OPTIMIZED: Uses bulk query instead of N+1 queries

    Args:
        unified_keys: List of unified_key_metadata values (integers)

    Returns:
        dict: {
            'by_unified_key': {unified_key_metadata: metadata_dict},
            'by_result_id': {result_id: metadata_dict}  # For JS compatibility
        }
    """
    from analytical.models import EmpowerSampleMetadata

    # IMPORTANT: Convert unified_keys to integers if needed
    unified_keys_int = [int(key) if isinstance(key, str) else key for key in unified_keys]
    print(f"    [FETCH] fetch_sample_metadata: Looking for unified_keys={unified_keys_int}")

    # OPTIMIZED: Fetch all samples in ONE query using unified_key_metadata
    samples = EmpowerSampleMetadata.objects.filter(unified_key_metadata__in=unified_keys_int).values(
        'unified_key_metadata', 'unified_key_timeseries', 'result_id', 'sample_name',
        'sample_set_name', 'injection_id', 'column_name', 'system_name', 'date_acquired'
    )

    print(f"    [FETCH] Found {len(samples)} samples")

    # Build dicts keyed by both unified_key and result_id
    metadata_by_unified = {}
    metadata_by_result = {}

    for sample in samples:
        metadata = {
            'unified_key_metadata': sample['unified_key_metadata'],
            'unified_key_timeseries': sample['unified_key_timeseries'],
            'result_id': sample['result_id'],
            'sample_name': sample['sample_name'],
            'sample_set_name': sample['sample_set_name'],
            'injection_id': sample['injection_id'],
            'column_name': sample['column_name'],
            'system_name': sample['system_name'],
            'date_acquired': str(sample['date_acquired']) if sample['date_acquired'] else None,
        }

        # Key by unified_key_metadata
        metadata_by_unified[sample['unified_key_metadata']] = metadata

        # Also key by result_id for JS compatibility
        metadata_by_result[sample['result_id']] = metadata

    return {
        'by_unified_key': metadata_by_unified,
        'by_result_id': metadata_by_result
    }


def fetch_peak_results(unified_keys):
    """
    Fetch peak results using unified keys (filtered for UV280 channels only)
    OPTIMIZED: Uses values_list() and defaultdict for faster grouping

    PERFORMANCE OPTIMIZATIONS:
    - values_list() instead of values() for faster iteration (tuples vs dicts)
    - defaultdict for O(1) group creation
    - Build dict-of-lists directly for faster DataFrame creation
    - Reduced memory allocations
    - Always filters by UV280 channel names

    Args:
        unified_keys: List of unified_key_metadata values (integers)

    Returns:
        dict: {unified_key_metadata: DataFrame with peak data}
    """
    from analytical.models import EmpowerPeakResults
    from collections import defaultdict

    # IMPORTANT: Convert unified_keys to integers if needed
    unified_keys_int = [int(key) if isinstance(key, str) else key for key in unified_keys]
    print(f"    [FETCH] fetch_peak_results: Looking for unified_keys={unified_keys_int}")

    # UV280 channel names for SEC analysis
    UV280_CHANNELS = ['ACQUITY TUV ChA', '2998 Ch1 280nm@6.0nm']

    # OPTIMIZED: Fetch all peaks in ONE query using unified_key_metadata + UV280 filter
    peaks_qs = EmpowerPeakResults.objects.filter(
        unified_key_metadata__in=unified_keys_int,
        channel_name__in=UV280_CHANNELS
    ).values_list(
        'unified_key_metadata', 'peak_retention_time', 'peak_start_time',
        'peak_end_time', 'area', 'height', 'percent_area'
    )

    peak_count = len(peaks_qs)
    print(f"    [FETCH] Found {peak_count} peak records (UV280 channels only)")

    # OPTIMIZED: Use defaultdict to build dict-of-lists directly
    peaks_by_unified = defaultdict(lambda: defaultdict(list))

    # Group peaks by unified_key_metadata
    for unified_key, rt, start, end, area, height, pct_area in peaks_qs:
        peaks_by_unified[unified_key]['peak_retention_time'].append(rt)
        peaks_by_unified[unified_key]['peak_start_time'].append(start)
        peaks_by_unified[unified_key]['peak_end_time'].append(end)
        peaks_by_unified[unified_key]['area'].append(area)
        peaks_by_unified[unified_key]['height'].append(height)
        peaks_by_unified[unified_key]['percent_area'].append(pct_area)

    # Create DataFrames for each key (dict-of-lists is faster than list-of-dicts)
    peak_dict = {key: pd.DataFrame(dict(peaks)) for key, peaks in peaks_by_unified.items()}

    # Add empty DataFrames for keys with no peaks
    for key in unified_keys_int:
        if key not in peak_dict:
            peak_dict[key] = pd.DataFrame()

    return peak_dict


class PlotlyJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder for Plotly figures"""

    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif pd.isna(obj):
            return None
        return super().default(obj)


def format_results_for_table(analysis_results, metadata_dict):
    """
    Format analysis results for display in results table

    Args:
        analysis_results: {result_id: analysis_dict}
        metadata_dict: {result_id: metadata_dict}

    Returns:
        dict: Formatted results data
    """
    results = []

    for result_id, analysis in analysis_results.items():
        metadata = metadata_dict.get(result_id, {})

        results.append({
            'result_id': result_id,
            'sample_name': analysis.get('sample_name') or metadata.get('sample_name', f'Sample {result_id}'),
            'sample_set_name': metadata.get('sample_set_name', 'N/A'),
            'hmw_percent': analysis.get('hmw_percent'),
            'main_percent': analysis.get('main_percent'),
            'lmw_percent': analysis.get('lmw_percent'),
            'main_peak_rt': analysis.get('main_peak_rt'),
            'main_peak_start': analysis.get('main_peak_start'),
            'main_peak_end': analysis.get('main_peak_end'),
            'date_acquired': metadata.get('date_acquired')
        })

    return {'results': results}
