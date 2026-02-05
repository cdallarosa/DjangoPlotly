"""
Comprehensive diagnostic for Hermes data import issues - Part 2
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from django.db import connection
from plotly_integration.models import SampleMetadata, TimeSeriesData

print("=" * 80)
print("HERMES TIME SERIES DIAGNOSTIC")
print("=" * 80)

# Get Hermes samples from template (the ones we know are missing)
test_result_ids = [29058, 29062, 29070, 29078, 29083]

print("\n1. Checking specific samples from template...")
print("-" * 80)

for result_id in test_result_ids:
    sample = SampleMetadata.objects.filter(result_id=result_id).first()
    if sample:
        print(f"\nResult ID {result_id}:")
        print(f"  Injection ID: {sample.injection_id}")
        print(f"  Sample: {sample.sample_name}")
        print(f"  System: {sample.system_name}")

        # Check time series
        ts_count = TimeSeriesData.objects.filter(result_id=sample.injection_id).count()
        print(f"  Time series records: {ts_count}")

        if ts_count == 0:
            print(f"  STATUS: MISSING TIME SERIES DATA")
        else:
            print(f"  STATUS: HAS TIME SERIES DATA")
    else:
        print(f"\nResult ID {result_id}: NOT FOUND in sample_metadata")

# Check if ANY time series exists for HermesConrad system
print("\n2. Checking if ANY time series data exists for HermesConrad...")
print("-" * 80)
with connection.cursor() as cursor:
    cursor.execute("""
        SELECT COUNT(*)
        FROM time_series_data
        WHERE system_name = 'HermesConrad PDA'
    """)
    count = cursor.fetchone()[0]
    print(f"Total time_series_data records for 'HermesConrad PDA': {count}")

# Check chrom_metadata table
print("\n3. Checking chrom_metadata table...")
print("-" * 80)
with connection.cursor() as cursor:
    cursor.execute("""
        SELECT COUNT(*)
        FROM chrom_metadata
        WHERE system_name = 'HermesConrad PDA'
    """)
    count = cursor.fetchone()[0]
    print(f"Total chrom_metadata records for 'HermesConrad PDA': {count}")

# Check if ARW files still need to be processed
print("\n4. Checking ARW file locations...")
print("-" * 80)
dirs_to_check = {
    'Import': r"S:\Shared\DjangoRawData\Empower\Imported",
    'Reported': r"S:\Shared\DjangoRawData\Empower\Reported",
    'Error': r"S:\Shared\DjangoRawData\Empower\Error Files"
}

for name, dir_path in dirs_to_check.items():
    if os.path.exists(dir_path):
        arw_files = [f for f in os.listdir(dir_path) if f.endswith('.arw')]
        hermes_files = [f for f in arw_files if 'CAD_export' in f or '2' in f[:5]]
        print(f"\n{name} folder ({dir_path}):")
        print(f"  Total ARW files: {len(arw_files)}")
        print(f"  Potential Hermes files: {len(hermes_files)}")
        if len(hermes_files) > 0 and len(hermes_files) < 10:
            for f in hermes_files[:5]:
                print(f"    - {f}")
    else:
        print(f"\n{name} folder: NOT FOUND")

# Check one specific file we know should exist
print("\n5. Checking if specific test file exists...")
print("-" * 80)
test_file = r"S:\Shared\DjangoRawData\Empower\Imported\CAD_export28333.arw"
if os.path.exists(test_file):
    print(f"Test file EXISTS: {test_file}")
    print(f"  File size: {os.path.getsize(test_file)} bytes")
else:
    print(f"Test file NOT FOUND: {test_file}")
    # Check if it was moved to Reported
    reported_file = r"S:\Shared\DjangoRawData\Empower\Reported\CAD_export28333.arw"
    if os.path.exists(reported_file):
        print(f"  File was MOVED to Reported folder")
    else:
        error_file = r"S:\Shared\DjangoRawData\Empower\Error Files\CAD_export28333.arw"
        if os.path.exists(error_file):
            print(f"  File was MOVED to Error Files folder - IMPORT FAILED")

print("\n" + "=" * 80)
print("NEXT STEPS")
print("=" * 80)
print("If time_series_data count is 0:")
print("  -> ARW files were NOT successfully imported")
print("  -> Need to check import script errors or case sensitivity bug")
print("\nIf files are in Error Files folder:")
print("  -> Check import log for error messages")
print("\nIf files are still in Imported folder:")
print("  -> Run the import script again")
print("=" * 80)
