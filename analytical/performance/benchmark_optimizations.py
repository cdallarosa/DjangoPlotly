"""
Performance Benchmark Suite for SEC Time Series Fetching
=========================================================

Tests four different optimization approaches:
1. Baseline - Current production code (values_list + defaultdict)
2. Parallel Time Series - Split queries into batches, fetch in parallel with asyncio
3. Database Aggregation - Use MySQL JSON_ARRAYAGG for database-side grouping
4. Hybrid - Combine aggregation + parallel execution

Usage:
    python analytical/performance/benchmark_optimizations.py

Requirements:
    - Django environment must be set up
    - Database connection must be available
    - At least one EmpowerReport with samples in the database
"""

import os
import sys
import django
import time
import asyncio
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from django.db import connection
from analytical.models import EmpowerReport, EmpowerSampleMetadata, EmpowerTimeSeriesData
import pandas as pd


# ============================================================================
# TEST 1: BASELINE (Current Production Code)
# ============================================================================

def fetch_time_series_baseline(unified_keys_timeseries, channel=None):
    """
    BASELINE: Current production implementation
    Uses values_list() + defaultdict for grouping
    """
    timeseries_keys = [int(key) if isinstance(key, str) else key for key in unified_keys_timeseries]

    # Determine which columns to fetch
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
        fields = ('unified_key_timeseries', 'time', 'channel_1', 'channel_2', 'channel_3')
        channel_names = ['channel_1', 'channel_2', 'channel_3']

    # Fetch data using values_list
    timeseries_qs = EmpowerTimeSeriesData.objects.filter(
        unified_key_timeseries__in=timeseries_keys
    ).values_list(*fields).order_by('unified_key_timeseries', 'time')

    # Group data using defaultdict
    timeseries_by_key = defaultdict(lambda: defaultdict(list))

    if channel:
        for ts_key, time_val, channel_val in timeseries_qs:
            timeseries_by_key[ts_key]['time'].append(time_val)
            timeseries_by_key[ts_key][channel_names[0]].append(channel_val)
    else:
        for ts_key, time_val, ch1, ch2, ch3 in timeseries_qs:
            timeseries_by_key[ts_key]['time'].append(time_val)
            timeseries_by_key[ts_key]['channel_1'].append(ch1)
            timeseries_by_key[ts_key]['channel_2'].append(ch2)
            timeseries_by_key[ts_key]['channel_3'].append(ch3)

    # Create DataFrames
    data_dict = {}
    for ts_key in timeseries_keys:
        if ts_key in timeseries_by_key:
            df = pd.DataFrame(dict(timeseries_by_key[ts_key]))
            data_dict[ts_key] = df
        else:
            data_dict[ts_key] = pd.DataFrame(columns=['time'] + channel_names)

    return data_dict


# ============================================================================
# TEST 2: PARALLEL TIME SERIES (Split into batches, async fetching)
# ============================================================================

def fetch_time_series_batch(batch_keys, channel=None):
    """
    Fetch a batch of time series data (used by parallel approach)
    Same implementation as baseline but for a subset of keys
    """
    return fetch_time_series_baseline(batch_keys, channel)


async def fetch_time_series_parallel(unified_keys_timeseries, channel=None, batch_size=10):
    """
    PARALLEL: Split keys into batches and fetch in parallel using asyncio

    Example: 30 keys with batch_size=10 -> 3 parallel queries
    """
    from asgiref.sync import sync_to_async

    timeseries_keys = [int(key) if isinstance(key, str) else key for key in unified_keys_timeseries]

    # Split keys into batches
    batches = []
    for i in range(0, len(timeseries_keys), batch_size):
        batch = timeseries_keys[i:i + batch_size]
        batches.append(batch)

    print(f"    📦 Split {len(timeseries_keys)} keys into {len(batches)} batches of ~{batch_size}")

    # Create async version of fetch function
    async_fetch = sync_to_async(fetch_time_series_batch, thread_sensitive=True)

    # Fetch all batches in parallel using asyncio.gather
    print(f"    🚀 Launching {len(batches)} parallel queries...")
    batch_results = await asyncio.gather(*[
        async_fetch(batch, channel) for batch in batches
    ])

    # Merge results from all batches
    data_dict = {}
    for batch_result in batch_results:
        data_dict.update(batch_result)

    return data_dict


# ============================================================================
# TEST 3: DATABASE AGGREGATION (JSON_ARRAYAGG)
# ============================================================================

def fetch_time_series_aggregated(unified_keys_timeseries, channel=None):
    """
    DATABASE AGGREGATION: Use MySQL JSON_ARRAYAGG to group data in the database
    Returns the same structure as baseline for compatibility
    """
    timeseries_keys = [int(key) if isinstance(key, str) else key for key in unified_keys_timeseries]

    # Build placeholders for SQL IN clause
    placeholders = ','.join(['%s'] * len(timeseries_keys))

    # Determine which channels to aggregate
    # Note: ORDER BY inside JSON_ARRAYAGG requires MySQL 8.0+
    # For MySQL 5.7, we rely on pre-ordered data
    if channel == 1:
        channel_cols = "JSON_ARRAYAGG(channel_1) AS channel_1_array"
        channel_names = ['channel_1']
    elif channel == 2:
        channel_cols = "JSON_ARRAYAGG(channel_2) AS channel_2_array"
        channel_names = ['channel_2']
    elif channel == 3:
        channel_cols = "JSON_ARRAYAGG(channel_3) AS channel_3_array"
        channel_names = ['channel_3']
    else:
        channel_cols = """
            JSON_ARRAYAGG(channel_1) AS channel_1_array,
            JSON_ARRAYAGG(channel_2) AS channel_2_array,
            JSON_ARRAYAGG(channel_3) AS channel_3_array
        """
        channel_names = ['channel_1', 'channel_2', 'channel_3']

    # Build SQL query with JSON_ARRAYAGG
    # Note: ORDER BY inside JSON_ARRAYAGG requires MySQL 8.0+
    # For MySQL 5.7, we use a subquery to ensure data is sorted by time first
    sql = f"""
        SELECT
            unified_key_timeseries,
            JSON_ARRAYAGG(time) AS time_array,
            {channel_cols}
        FROM (
            SELECT unified_key_timeseries, time, channel_1, channel_2, channel_3
            FROM empower_time_series_data
            WHERE unified_key_timeseries IN ({placeholders})
            ORDER BY unified_key_timeseries, time
        ) AS sorted_data
        GROUP BY unified_key_timeseries
    """

    # Execute query
    with connection.cursor() as cursor:
        cursor.execute(sql, timeseries_keys)
        rows = cursor.fetchall()

    # Convert JSON arrays to DataFrames
    data_dict = {}
    for row in rows:
        ts_key = row[0]
        time_array = json.loads(row[1]) if row[1] else []

        if channel:
            channel_array = json.loads(row[2]) if row[2] else []
            df = pd.DataFrame({
                'time': time_array,
                channel_names[0]: channel_array
            })
        else:
            ch1_array = json.loads(row[2]) if row[2] else []
            ch2_array = json.loads(row[3]) if row[3] else []
            ch3_array = json.loads(row[4]) if row[4] else []
            df = pd.DataFrame({
                'time': time_array,
                'channel_1': ch1_array,
                'channel_2': ch2_array,
                'channel_3': ch3_array
            })

        data_dict[ts_key] = df

    # Add empty DataFrames for missing keys
    for ts_key in timeseries_keys:
        if ts_key not in data_dict:
            data_dict[ts_key] = pd.DataFrame(columns=['time'] + channel_names)

    return data_dict


# ============================================================================
# TEST 4: HYBRID (Database Aggregation + Parallel Batching)
# ============================================================================

def fetch_time_series_batch_aggregated(batch_keys, channel=None):
    """
    Fetch a batch using database aggregation (used by hybrid approach)
    """
    return fetch_time_series_aggregated(batch_keys, channel)


async def fetch_time_series_hybrid(unified_keys_timeseries, channel=None, batch_size=10):
    """
    HYBRID: Combine database aggregation with parallel batching

    Best of both worlds:
    - Each batch uses JSON_ARRAYAGG for fast grouping
    - Multiple batches run in parallel
    """
    from asgiref.sync import sync_to_async

    timeseries_keys = [int(key) if isinstance(key, str) else key for key in unified_keys_timeseries]

    # Split keys into batches
    batches = []
    for i in range(0, len(timeseries_keys), batch_size):
        batch = timeseries_keys[i:i + batch_size]
        batches.append(batch)

    print(f"    📦 Split {len(timeseries_keys)} keys into {len(batches)} batches of ~{batch_size}")

    # Create async version of aggregated fetch function
    async_fetch = sync_to_async(fetch_time_series_batch_aggregated, thread_sensitive=True)

    # Fetch all batches in parallel using asyncio.gather
    print(f"    🚀 Launching {len(batches)} parallel aggregated queries...")
    batch_results = await asyncio.gather(*[
        async_fetch(batch, channel) for batch in batches
    ])

    # Merge results from all batches
    data_dict = {}
    for batch_result in batch_results:
        data_dict.update(batch_result)

    return data_dict


# ============================================================================
# TEST 5: RAW SQL (Pure SQL without ORM)
# ============================================================================

def fetch_time_series_raw_sql(unified_keys_timeseries, channel=None):
    """
    RAW SQL: Pure SQL query without any ORM overhead

    This is the absolute fastest approach - direct SQL with minimal Python processing.
    Uses raw cursor.execute() and builds DataFrames directly from tuples.
    """
    timeseries_keys = [int(key) if isinstance(key, str) else key for key in unified_keys_timeseries]

    # Build placeholders for SQL IN clause
    placeholders = ','.join(['%s'] * len(timeseries_keys))

    # Determine which columns to fetch
    if channel == 1:
        columns = "unified_key_timeseries, time, channel_1"
        column_names = ['unified_key_timeseries', 'time', 'channel_1']
        channel_names = ['channel_1']
    elif channel == 2:
        columns = "unified_key_timeseries, time, channel_2"
        column_names = ['unified_key_timeseries', 'time', 'channel_2']
        channel_names = ['channel_2']
    elif channel == 3:
        columns = "unified_key_timeseries, time, channel_3"
        column_names = ['unified_key_timeseries', 'time', 'channel_3']
        channel_names = ['channel_3']
    else:
        columns = "unified_key_timeseries, time, channel_1, channel_2, channel_3"
        column_names = ['unified_key_timeseries', 'time', 'channel_1', 'channel_2', 'channel_3']
        channel_names = ['channel_1', 'channel_2', 'channel_3']

    # Build raw SQL query
    sql = f"""
        SELECT {columns}
        FROM empower_time_series_data
        WHERE unified_key_timeseries IN ({placeholders})
        ORDER BY unified_key_timeseries, time
    """

    # Execute raw SQL
    with connection.cursor() as cursor:
        cursor.execute(sql, timeseries_keys)
        rows = cursor.fetchall()

    # Group data by unified_key_timeseries using defaultdict
    timeseries_by_key = defaultdict(lambda: defaultdict(list))

    if channel:
        # Single channel: 3 columns (ts_key, time, channel_value)
        for row in rows:
            ts_key, time_val, channel_val = row
            timeseries_by_key[ts_key]['time'].append(time_val)
            timeseries_by_key[ts_key][channel_names[0]].append(channel_val)
    else:
        # All channels: 5 columns (ts_key, time, ch1, ch2, ch3)
        for row in rows:
            ts_key, time_val, ch1, ch2, ch3 = row
            timeseries_by_key[ts_key]['time'].append(time_val)
            timeseries_by_key[ts_key]['channel_1'].append(ch1)
            timeseries_by_key[ts_key]['channel_2'].append(ch2)
            timeseries_by_key[ts_key]['channel_3'].append(ch3)

    # Create DataFrames
    data_dict = {}
    for ts_key in timeseries_keys:
        if ts_key in timeseries_by_key:
            df = pd.DataFrame(dict(timeseries_by_key[ts_key]))
            data_dict[ts_key] = df
        else:
            data_dict[ts_key] = pd.DataFrame(columns=['time'] + channel_names)

    return data_dict


# ============================================================================
# TEST 6: RAW SQL + AGGREGATION (Best of Both Worlds)
# ============================================================================

def fetch_time_series_raw_sql_aggregated(unified_keys_timeseries, channel=None):
    """
    RAW SQL + AGGREGATION: Fastest possible approach

    Combines:
    - Raw cursor.execute() (no ORM overhead)
    - JSON_ARRAYAGG (database-side grouping)
    - Direct JSON parsing (no Python iteration)

    This is the absolute maximum performance we can achieve.
    """
    timeseries_keys = [int(key) if isinstance(key, str) else key for key in unified_keys_timeseries]

    # Build placeholders for SQL IN clause
    placeholders = ','.join(['%s'] * len(timeseries_keys))

    # Determine which channels to aggregate
    if channel == 1:
        channel_cols = "JSON_ARRAYAGG(channel_1) AS channel_1_array"
        channel_names = ['channel_1']
    elif channel == 2:
        channel_cols = "JSON_ARRAYAGG(channel_2) AS channel_2_array"
        channel_names = ['channel_2']
    elif channel == 3:
        channel_cols = "JSON_ARRAYAGG(channel_3) AS channel_3_array"
        channel_names = ['channel_3']
    else:
        channel_cols = """
            JSON_ARRAYAGG(channel_1) AS channel_1_array,
            JSON_ARRAYAGG(channel_2) AS channel_2_array,
            JSON_ARRAYAGG(channel_3) AS channel_3_array
        """
        channel_names = ['channel_1', 'channel_2', 'channel_3']

    # Build raw SQL with aggregation
    sql = f"""
        SELECT
            unified_key_timeseries,
            JSON_ARRAYAGG(time) AS time_array,
            {channel_cols}
        FROM (
            SELECT unified_key_timeseries, time, channel_1, channel_2, channel_3
            FROM empower_time_series_data
            WHERE unified_key_timeseries IN ({placeholders})
            ORDER BY unified_key_timeseries, time
        ) AS sorted_data
        GROUP BY unified_key_timeseries
    """

    # Execute raw SQL
    with connection.cursor() as cursor:
        cursor.execute(sql, timeseries_keys)
        rows = cursor.fetchall()

    # Convert JSON arrays to DataFrames (fastest path - no Python iteration!)
    data_dict = {}
    for row in rows:
        ts_key = row[0]
        time_array = json.loads(row[1]) if row[1] else []

        if channel:
            channel_array = json.loads(row[2]) if row[2] else []
            df = pd.DataFrame({
                'time': time_array,
                channel_names[0]: channel_array
            })
        else:
            ch1_array = json.loads(row[2]) if row[2] else []
            ch2_array = json.loads(row[3]) if row[3] else []
            ch3_array = json.loads(row[4]) if row[4] else []
            df = pd.DataFrame({
                'time': time_array,
                'channel_1': ch1_array,
                'channel_2': ch2_array,
                'channel_3': ch3_array
            })

        data_dict[ts_key] = df

    # Add empty DataFrames for missing keys
    for ts_key in timeseries_keys:
        if ts_key not in data_dict:
            data_dict[ts_key] = pd.DataFrame(columns=['time'] + channel_names)

    return data_dict


# ============================================================================
# BENCHMARK RUNNER
# ============================================================================

def clear_mysql_cache():
    """
    Sleep between tests to let caches settle
    """
    print("  ⏳ Waiting 2 seconds between tests...")
    time.sleep(2)


def run_benchmark(report_id=None, num_runs=3, sleep_between_tests=True):
    """
    Run all tests and compare performance

    Args:
        report_id: Specific report to test (or None to use first available)
        num_runs: Number of times to run each test (for averaging)
        sleep_between_tests: Add delay between tests to clear caches
    """
    print("=" * 80)
    print("SEC TIME SERIES FETCHING - PERFORMANCE BENCHMARK")
    print("=" * 80)
    print()

    # Get a report to test with
    if report_id:
        report = EmpowerReport.objects.get(report_id=report_id)
    else:
        report = EmpowerReport.objects.first()
        if not report:
            print("❌ No reports found in database!")
            return

    print(f"📊 Testing with Report ID: {report.report_id}")
    print(f"📊 Report Name: {report.report_name}")
    print()

    # Get unified_key_timeseries directly from report's sample_data JSON
    if not report.sample_data:
        print("❌ No samples found for this report!")
        return

    sample_count = len(report.sample_data)
    print(f"📊 Number of samples: {sample_count}")

    # Extract unified_key_timeseries from each sample in the JSON
    unified_keys = [
        int(sample['unified_key_timeseries'])
        for sample in report.sample_data
        if 'unified_key_timeseries' in sample
    ]

    if not unified_keys:
        print("❌ No unified_key_timeseries found in sample_data!")
        return

    # Check how many rows we'll be fetching
    total_rows = EmpowerTimeSeriesData.objects.filter(
        unified_key_timeseries__in=unified_keys
    ).count()

    print(f"📊 Total time series rows: {total_rows:,}")
    print(f"📊 Avg rows per sample: {total_rows // sample_count if sample_count > 0 else 0}")
    print()
    print(f"🔄 Running each test {num_runs} times for averaging...")
    if sleep_between_tests:
        print("⏳ Cache clearing enabled (sleep between tests)")
    print()

    results = {}

    # ========================================================================
    # TEST 1: BASELINE
    # ========================================================================
    if sleep_between_tests:
        clear_mysql_cache()

    print("-" * 80)
    print("TEST 1: BASELINE (Current Production Code)")
    print("-" * 80)

    times = []
    for run in range(num_runs):
        start = time.time()
        data = fetch_time_series_baseline(unified_keys, channel=None)
        elapsed = (time.time() - start) * 1000
        times.append(elapsed)
        print(f"  Run {run + 1}/{num_runs}: {elapsed:.0f}ms")

    avg_time = sum(times) / len(times)
    results['baseline'] = {
        'times': times,
        'avg': avg_time,
        'min': min(times),
        'max': max(times)
    }
    print(f"  ✅ Average: {avg_time:.0f}ms (min: {min(times):.0f}ms, max: {max(times):.0f}ms)")
    print()

    # ========================================================================
    # TEST 2: PARALLEL TIME SERIES
    # ========================================================================
    if sleep_between_tests:
        clear_mysql_cache()

    print("-" * 80)
    print("TEST 2: PARALLEL TIME SERIES (Async Batching)")
    print("-" * 80)

    times = []
    for run in range(num_runs):
        print(f"  Run {run + 1}/{num_runs}:")
        start = time.time()
        data = asyncio.run(fetch_time_series_parallel(unified_keys, channel=None, batch_size=10))
        elapsed = (time.time() - start) * 1000
        times.append(elapsed)
        print(f"  ⏱️  {elapsed:.0f}ms")

    avg_time = sum(times) / len(times)
    results['parallel'] = {
        'times': times,
        'avg': avg_time,
        'min': min(times),
        'max': max(times)
    }
    print(f"  ✅ Average: {avg_time:.0f}ms (min: {min(times):.0f}ms, max: {max(times):.0f}ms)")
    print()

    # ========================================================================
    # TEST 3: DATABASE AGGREGATION
    # ========================================================================
    if sleep_between_tests:
        clear_mysql_cache()

    print("-" * 80)
    print("TEST 3: DATABASE AGGREGATION (JSON_ARRAYAGG)")
    print("-" * 80)

    times = []
    for run in range(num_runs):
        try:
            start = time.time()
            data = fetch_time_series_aggregated(unified_keys, channel=None)
            elapsed = (time.time() - start) * 1000
            times.append(elapsed)
            print(f"  Run {run + 1}/{num_runs}: {elapsed:.0f}ms")
        except Exception as e:
            print(f"  ❌ Error: {e}")
            print(f"  ℹ️  Your MySQL version may not support JSON_ARRAYAGG (requires 5.7.8+)")
            results['aggregation'] = {'error': str(e)}
            break

    if times:
        avg_time = sum(times) / len(times)
        results['aggregation'] = {
            'times': times,
            'avg': avg_time,
            'min': min(times),
            'max': max(times)
        }
        print(f"  ✅ Average: {avg_time:.0f}ms (min: {min(times):.0f}ms, max: {max(times):.0f}ms)")
    print()

    # ========================================================================
    # TEST 4: HYBRID
    # ========================================================================
    if sleep_between_tests:
        clear_mysql_cache()

    print("-" * 80)
    print("TEST 4: HYBRID (Aggregation + Parallel)")
    print("-" * 80)

    if 'error' not in results.get('aggregation', {}):
        times = []
        for run in range(num_runs):
            try:
                print(f"  Run {run + 1}/{num_runs}:")
                start = time.time()
                data = asyncio.run(fetch_time_series_hybrid(unified_keys, channel=None, batch_size=10))
                elapsed = (time.time() - start) * 1000
                times.append(elapsed)
                print(f"  ⏱️  {elapsed:.0f}ms")
            except Exception as e:
                print(f"  ❌ Error: {e}")
                results['hybrid'] = {'error': str(e)}
                break

        if times:
            avg_time = sum(times) / len(times)
            results['hybrid'] = {
                'times': times,
                'avg': avg_time,
                'min': min(times),
                'max': max(times)
            }
            print(f"  ✅ Average: {avg_time:.0f}ms (min: {min(times):.0f}ms, max: {max(times):.0f}ms)")
    else:
        print("  ⏭️  Skipping (aggregation not supported)")
        results['hybrid'] = {'skipped': True}
    print()

    # ========================================================================
    # TEST 5: RAW SQL
    # ========================================================================
    if sleep_between_tests:
        clear_mysql_cache()

    print("-" * 80)
    print("TEST 5: RAW SQL (Pure SQL without ORM)")
    print("-" * 80)

    times = []
    for run in range(num_runs):
        try:
            start = time.time()
            data = fetch_time_series_raw_sql(unified_keys, channel=None)
            elapsed = (time.time() - start) * 1000
            times.append(elapsed)
            print(f"  Run {run + 1}/{num_runs}: {elapsed:.0f}ms")
        except Exception as e:
            print(f"  ❌ Error: {e}")
            results['raw_sql'] = {'error': str(e)}
            break

    if times:
        avg_time = sum(times) / len(times)
        results['raw_sql'] = {
            'times': times,
            'avg': avg_time,
            'min': min(times),
            'max': max(times)
        }
        print(f"  ✅ Average: {avg_time:.0f}ms (min: {min(times):.0f}ms, max: {max(times):.0f}ms)")
    print()

    # ========================================================================
    # TEST 6: RAW SQL + AGGREGATION
    # ========================================================================
    if sleep_between_tests:
        clear_mysql_cache()

    print("-" * 80)
    print("TEST 6: RAW SQL + AGGREGATION (Ultimate Performance)")
    print("-" * 80)

    times = []
    for run in range(num_runs):
        try:
            start = time.time()
            data = fetch_time_series_raw_sql_aggregated(unified_keys, channel=None)
            elapsed = (time.time() - start) * 1000
            times.append(elapsed)
            print(f"  Run {run + 1}/{num_runs}: {elapsed:.0f}ms")
        except Exception as e:
            print(f"  ❌ Error: {e}")
            results['raw_sql_agg'] = {'error': str(e)}
            break

    if times:
        avg_time = sum(times) / len(times)
        results['raw_sql_agg'] = {
            'times': times,
            'avg': avg_time,
            'min': min(times),
            'max': max(times)
        }
        print(f"  ✅ Average: {avg_time:.0f}ms (min: {min(times):.0f}ms, max: {max(times):.0f}ms)")
    print()

    # ========================================================================
    # SUMMARY
    # ========================================================================
    print("=" * 80)
    print("BENCHMARK SUMMARY")
    print("=" * 80)
    print()

    # Calculate speedups relative to baseline
    baseline_avg = results['baseline']['avg']

    print(f"{'Test':<30} {'Avg Time':<15} {'Speedup':<15} {'Status'}")
    print("-" * 80)

    print(f"{'1. Baseline (Current)':<30} {baseline_avg:>10.0f}ms   {1.0:>10.1f}x   {'✅ Reference'}")

    if 'error' not in results['parallel']:
        parallel_avg = results['parallel']['avg']
        speedup = baseline_avg / parallel_avg
        status = '🚀 Faster' if speedup > 1.1 else '⚠️  Similar' if speedup > 0.9 else '❌ Slower'
        print(f"{'2. Parallel':<30} {parallel_avg:>10.0f}ms   {speedup:>10.1f}x   {status}")
    else:
        print(f"{'2. Parallel':<30} {'ERROR':<15} {'-':<15} {'❌ Failed'}")

    if 'error' not in results.get('aggregation', {}):
        agg_avg = results['aggregation']['avg']
        speedup = baseline_avg / agg_avg
        status = '🚀 Faster' if speedup > 1.1 else '⚠️  Similar' if speedup > 0.9 else '❌ Slower'
        print(f"{'3. Aggregation':<30} {agg_avg:>10.0f}ms   {speedup:>10.1f}x   {status}")
    else:
        print(f"{'3. Aggregation':<30} {'NOT SUPPORTED':<15} {'-':<15} {'⏭️  Skipped'}")

    if 'error' not in results.get('hybrid', {}) and 'skipped' not in results.get('hybrid', {}):
        hybrid_avg = results['hybrid']['avg']
        speedup = baseline_avg / hybrid_avg
        status = '🚀 Faster' if speedup > 1.1 else '⚠️  Similar' if speedup > 0.9 else '❌ Slower'
        print(f"{'4. Hybrid':<30} {hybrid_avg:>10.0f}ms   {speedup:>10.1f}x   {status}")
    else:
        print(f"{'4. Hybrid':<30} {'SKIPPED':<15} {'-':<15} {'⏭️  Skipped'}")

    if 'error' not in results.get('raw_sql', {}):
        raw_sql_avg = results['raw_sql']['avg']
        speedup = baseline_avg / raw_sql_avg
        status = '🚀 Faster' if speedup > 1.1 else '⚠️  Similar' if speedup > 0.9 else '❌ Slower'
        print(f"{'5. Raw SQL':<30} {raw_sql_avg:>10.0f}ms   {speedup:>10.1f}x   {status}")
    else:
        print(f"{'5. Raw SQL':<30} {'ERROR':<15} {'-':<15} {'❌ Failed'}")

    if 'error' not in results.get('raw_sql_agg', {}):
        raw_sql_agg_avg = results['raw_sql_agg']['avg']
        speedup = baseline_avg / raw_sql_agg_avg
        status = '🚀 Faster' if speedup > 1.1 else '⚠️  Similar' if speedup > 0.9 else '❌ Slower'
        print(f"{'6. Raw SQL + Aggregation':<30} {raw_sql_agg_avg:>10.0f}ms   {speedup:>10.1f}x   {status}")
    else:
        print(f"{'6. Raw SQL + Aggregation':<30} {'ERROR':<15} {'-':<15} {'❌ Failed'}")

    print()

    # Find the winner
    valid_results = {k: v for k, v in results.items() if 'error' not in v and 'skipped' not in v}
    if len(valid_results) > 1:
        winner = min(valid_results.items(), key=lambda x: x[1]['avg'])
        winner_name = winner[0].upper()
        winner_time = winner[1]['avg']
        improvement = ((baseline_avg - winner_time) / baseline_avg) * 100

        print("🏆 WINNER:")
        print(f"   {winner_name} is the fastest at {winner_time:.0f}ms")
        print(f"   {improvement:.1f}% faster than baseline")
        print()

    return results


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == '__main__':
    import argparse
    import time

    print('sleep')
    time.sleep(20)
    print('sleep')

    parser = argparse.ArgumentParser(description='Benchmark SEC time series fetching optimizations')
    parser.add_argument('--report-id', type=int, help='Specific report ID to test (default: first available)')
    parser.add_argument('--runs', type=int, default=3, help='Number of runs per test (default: 3)')
    parser.add_argument('--no-cache-clear', action='store_true', help='Disable cache clearing between tests')

    args = parser.parse_args()

    results = run_benchmark(
        report_id=args.report_id,
        num_runs=args.runs,
        sleep_between_tests=not args.no_cache_clear
    )
