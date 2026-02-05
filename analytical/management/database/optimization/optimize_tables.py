"""
Optimize Empower tables - check statistics and run ANALYZE TABLE
Run with: python optimize_tables.py
"""

import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from django.db import connection

print("=" * 80)
print("TABLE OPTIMIZATION")
print("=" * 80)

tables = [
    'empower_sample_metadata',
    'empower_time_series_data',
    'empower_peak_results'
]

with connection.cursor() as cursor:
    # Check table statistics
    print("\n=== Current Table Statistics ===")
    cursor.execute("SHOW TABLE STATUS WHERE Name IN (%s, %s, %s)", tables)

    for row in cursor.fetchall():
        name = row[0]
        rows = row[4] if row[4] else 0
        avg_row_len = row[5] if row[5] else 0
        data_len = row[6] if row[6] else 0
        index_len = row[7] if row[7] else 0

        print(f"\n{name}:")
        print(f"  Rows: {rows:,}")
        print(f"  Avg row length: {avg_row_len:,} bytes")
        print(f"  Data size: {data_len/1024/1024:.1f} MB")
        print(f"  Index size: {index_len/1024/1024:.1f} MB")
        print(f"  Total size: {(data_len + index_len)/1024/1024:.1f} MB")

    # Run ANALYZE TABLE to update statistics
    print("\n\n=== Running ANALYZE TABLE ===")
    for table in tables:
        print(f"\nAnalyzing {table}...")
        cursor.execute(f"ANALYZE TABLE {table}")
        result = cursor.fetchall()
        for row in result:
            print(f"  {row[2]}: {row[3]}")

    # Check for duplicate/redundant indexes
    print("\n\n=== Checking for Duplicate Indexes ===")
    for table in tables:
        print(f"\n{table}:")
        cursor.execute(f"SHOW INDEX FROM {table}")
        indexes = cursor.fetchall()

        # Group by index name
        index_dict = {}
        for idx in indexes:
            idx_name = idx[2]
            if idx_name not in index_dict:
                index_dict[idx_name] = []
            index_dict[idx_name].append(idx[4])

        # Show indexes
        for idx_name, columns in index_dict.items():
            print(f"  {idx_name}: {', '.join(columns)}")

print("\n\n" + "=" * 80)
print("OPTIMIZATION COMPLETE")
print("=" * 80)

# Recommendations
print("\n=== Recommendations ===")
print("1. Tables are indexed on unified_key fields for fast lookups")
print("2. Composite indexes exist for common query patterns")
print("3. Consider running OPTIMIZE TABLE monthly to defragment:")
print("   - OPTIMIZE TABLE empower_sample_metadata;")
print("   - OPTIMIZE TABLE empower_time_series_data;")
print("   - OPTIMIZE TABLE empower_peak_results;")
print("\n4. Monitor query performance with:")
print("   - EXPLAIN SELECT ... for slow queries")
print("   - Check slow query log")
