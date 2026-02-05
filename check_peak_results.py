"""
Check if peak results exist for Hermes samples in old vs new tables
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from django.db import connection

print("=" * 80)
print("CHECKING PEAK RESULTS TABLES")
print("=" * 80)

# Check template samples
template_ids = [29058, 29062, 29070, 29078, 29083]

for rid in template_ids:
    print(f"\nResult ID {rid}:")

    # Check old peak_results table
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*)
            FROM peak_results
            WHERE result_id = %s
        """, [rid])
        count = cursor.fetchone()[0]
        print(f"  [OLD] peak_results rows: {count}")

        if count > 0:
            cursor.execute("""
                SELECT peak_name, peak_retention_time, area, height
                FROM peak_results
                WHERE result_id = %s
                LIMIT 5
            """, [rid])
            peaks = cursor.fetchall()
            print(f"  Sample peaks:")
            for peak in peaks:
                print(f"    - {peak[0]}: RT={peak[1]}, Area={peak[2]}, Height={peak[3]}")

    # Check new empower_peak_results table
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*)
            FROM empower_peak_results
            WHERE result_id = %s
        """, [rid])
        count = cursor.fetchone()[0]
        print(f"  [NEW] empower_peak_results rows: {count}")

        if count > 0:
            cursor.execute("""
                SELECT peak_name, peak_retention_time, area, height
                FROM empower_peak_results
                WHERE result_id = %s
                LIMIT 5
            """, [rid])
            peaks = cursor.fetchall()
            print(f"  Sample peaks:")
            for peak in peaks:
                print(f"    - {peak[0]}: RT={peak[1]}, Area={peak[2]}, Height={peak[3]}")

# Check overall counts
print("\n" + "=" * 80)
print("OVERALL PEAK COUNTS")
print("=" * 80)

with connection.cursor() as cursor:
    # Old table - Hermes peaks
    cursor.execute("""
        SELECT COUNT(*)
        FROM peak_results pr
        JOIN sample_metadata sm ON pr.result_id = sm.result_id
        WHERE sm.system_name = 'HermesConrad PDA'
    """)
    count = cursor.fetchone()[0]
    print(f"[OLD] peak_results for HermesConrad PDA: {count}")

    # New table - Hermes peaks
    cursor.execute("""
        SELECT COUNT(*)
        FROM empower_peak_results epr
        JOIN empower_sample_metadata esm ON epr.result_id = esm.result_id
        WHERE esm.system_name = 'HermesConrad PDA'
    """)
    count = cursor.fetchone()[0]
    print(f"[NEW] empower_peak_results for HermesConrad PDA: {count}")

print("\n" + "=" * 80)
print("DIAGNOSIS")
print("=" * 80)
print("If peaks are in old table but NOT in new table:")
print("  -> Peak import is also affected by old vs new table issue")
print("  -> Plasma stability app likely queries NEW table")
print("=" * 80)
