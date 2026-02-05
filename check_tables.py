"""
Check which table has Hermes time series data
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from django.db import connection

print("=" * 80)
print("CHECKING TIME SERIES TABLES")
print("=" * 80)

# Check old table: time_series_data
print("\n1. OLD TABLE: time_series_data")
print("-" * 80)
with connection.cursor() as cursor:
    cursor.execute("""
        SELECT COUNT(*)
        FROM time_series_data
        WHERE system_name = 'HermesConrad PDA'
    """)
    count = cursor.fetchone()[0]
    print(f"   Hermes time series rows: {count}")

    if count > 0:
        cursor.execute("""
            SELECT DISTINCT result_id
            FROM time_series_data
            WHERE system_name = 'HermesConrad PDA'
            LIMIT 10
        """)
        result_ids = [row[0] for row in cursor.fetchall()]
        print(f"   Sample result_ids: {result_ids}")

# Check new table: empower_time_series_data
print("\n2. NEW TABLE: empower_time_series_data")
print("-" * 80)
with connection.cursor() as cursor:
    cursor.execute("""
        SELECT COUNT(*)
        FROM empower_time_series_data
        WHERE system_name = 'HermesConrad PDA'
    """)
    count = cursor.fetchone()[0]
    print(f"   Hermes time series rows: {count}")

    if count > 0:
        cursor.execute("""
            SELECT DISTINCT unified_key_timeseries
            FROM empower_time_series_data
            WHERE system_name = 'HermesConrad PDA'
            LIMIT 10
        """)
        result_ids = [row[0] for row in cursor.fetchall()]
        print(f"   Sample unified_key_timeseries: {result_ids}")

# Check template samples
print("\n3. CHECKING TEMPLATE SAMPLES (Result IDs: 29058, 29062, 29070, 29078, 29083)")
print("-" * 80)
from plotly_integration.models import SampleMetadata
from analytical.models import EmpowerSampleMetadata

template_ids = [29058, 29062, 29070, 29078, 29083]
for rid in template_ids:
    print(f"\n   Result ID {rid}:")

    # Check old metadata
    old_meta = SampleMetadata.objects.filter(result_id=rid).first()
    if old_meta:
        print(f"     [OLD] Found in sample_metadata, injection_id={old_meta.injection_id}")
        # Check old time series
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(*)
                FROM time_series_data
                WHERE result_id = %s
            """, [old_meta.injection_id])
            count = cursor.fetchone()[0]
            print(f"     [OLD] time_series_data rows: {count}")
    else:
        print(f"     [OLD] NOT in sample_metadata")

    # Check new metadata
    new_meta = EmpowerSampleMetadata.objects.filter(result_id=rid).first()
    if new_meta:
        print(f"     [NEW] Found in empower_sample_metadata, unified_key_timeseries={new_meta.unified_key_timeseries}")
        # Check new time series
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(*)
                FROM empower_time_series_data
                WHERE unified_key_timeseries = %s
            """, [new_meta.unified_key_timeseries])
            count = cursor.fetchone()[0]
            print(f"     [NEW] empower_time_series_data rows: {count}")
    else:
        print(f"     [NEW] NOT in empower_sample_metadata")

print("\n" + "=" * 80)
print("DIAGNOSIS")
print("=" * 80)
print("If data is in time_series_data but NOT in empower_time_series_data:")
print("  -> Import script is using OLD table")
print("  -> SEC app is using NEW table")
print("  -> THIS IS WHY HERMES DATA ISN'T VISIBLE!")
print("=" * 80)
