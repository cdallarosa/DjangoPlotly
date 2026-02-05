"""
Comprehensive diagnostic for Hermes data import issues
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from django.db import connection
from plotly_integration.models import SampleMetadata, TimeSeriesData
from analytical.models import EmpowerSystemInformation

print("=" * 80)
print("HERMES DATA IMPORT DIAGNOSTIC")
print("=" * 80)

# 1. Check if HermesConrad PDA is in the correct table
print("\n1. Checking empower_system_information table...")
print("-" * 80)
with connection.cursor() as cursor:
    cursor.execute("SELECT system_name, channel_1 FROM empower_system_information WHERE system_name LIKE '%Hermes%'")
    rows = cursor.fetchall()
    if rows:
        print(f"Found {len(rows)} Hermes entries:")
        for row in rows:
            print(f"  System: {row[0]}, Channel 1: {row[1]}")
    else:
        print("*** NO HERMES ENTRY FOUND IN empower_system_information ***")
        print("This is why the import is failing!")

# 2. Check sample metadata
print("\n2. Checking sample_metadata for Hermes samples...")
print("-" * 80)
hermes_samples = SampleMetadata.objects.filter(system_name__icontains='HermesConrad')[:5]
print(f"Found {hermes_samples.count()} Hermes samples in sample_metadata")
for sample in hermes_samples:
    print(f"  Result ID: {sample.result_id}, Injection ID: {sample.injection_id}, Sample: {sample.sample_name}")

# 3. Check if ANY time series data exists for Hermes
print("\n3. Checking time_series_data for Hermes samples...")
print("-" * 80)
if hermes_samples.exists():
    sample = hermes_samples.first()
    print(f"Checking time series for injection_id: {sample.injection_id}")

    ts_count = TimeSeriesData.objects.filter(result_id=sample.injection_id).count()
    print(f"  Time series records: {ts_count}")

    if ts_count > 0:
        ts_sample = TimeSeriesData.objects.filter(result_id=sample.injection_id).first()
        print(f"  Sample record found:")
        print(f"    Time: {ts_sample.time}")
        print(f"    Channel 1: {ts_sample.channel_1}")
    else:
        print("  *** NO TIME SERIES DATA - IMPORT FAILED ***")

# 4. Check ARW files in import directory
print("\n4. Checking for ARW files in import directory...")
print("-" * 80)
import_dir = r"S:\Shared\DjangoRawData\Empower\Imported"
if os.path.exists(import_dir):
    arw_files = [f for f in os.listdir(import_dir) if f.endswith('.arw')]
    print(f"Found {len(arw_files)} ARW files in {import_dir}")
    if len(arw_files) > 0:
        print(f"  First 5 files: {arw_files[:5]}")
else:
    print(f"  Directory not found: {import_dir}")

# 5. Check reported folder
print("\n5. Checking reported folder for processed files...")
print("-" * 80)
reported_dir = r"S:\Shared\DjangoRawData\Empower\Reported"
if os.path.exists(reported_dir):
    reported_files = [f for f in os.listdir(reported_dir) if f.endswith('.arw')]
    print(f"Found {len(reported_files)} processed ARW files in Reported folder")

    # Check if any are Hermes files (CAD_export*)
    hermes_files = [f for f in reported_files if 'CAD_export' in f or 'export' in f.lower()]
    print(f"  Hermes-related files (with 'export'): {len(hermes_files)}")
    if len(hermes_files) > 0:
        print(f"    First 5: {hermes_files[:5]}")
else:
    print(f"  Directory not found: {reported_dir}")

# 6. Direct SQL check for time series data
print("\n6. Direct SQL check for time series with HermesConrad system...")
print("-" * 80)
with connection.cursor() as cursor:
    cursor.execute("""
        SELECT COUNT(*)
        FROM time_series_data
        WHERE system_name LIKE '%Hermes%'
    """)
    count = cursor.fetchone()[0]
    print(f"Time series records with Hermes in system_name: {count}")

print("\n" + "=" * 80)
print("DIAGNOSTIC SUMMARY")
print("=" * 80)
print("If you see:")
print("  - 'NO HERMES ENTRY' in step 1: Need to add to empower_system_information")
print("  - 'NO TIME SERIES DATA' in step 3: Import didn't work")
print("  - '0 ARW files' in step 4: Files already processed or wrong directory")
print("  - 'Hermes files in Reported': Check if time series was actually inserted")
print("=" * 80)
