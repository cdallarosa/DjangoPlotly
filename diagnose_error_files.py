"""
Diagnostic script to understand why Hermes files are in Error Files folder
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import SampleMetadata, TimeSeriesData, ChromMetadata
from analytical.models import EmpowerSystemInformation
from django.db import connection

print("=" * 80)
print("ERROR FILES DIAGNOSTIC")
print("=" * 80)

# 1. Check how many files are in Error Files
error_dir = r"S:\Shared\DjangoRawData\Empower\Error Files"
arw_files = [f for f in os.listdir(error_dir) if f.endswith('.arw')]
ars_files = [f for f in os.listdir(error_dir) if f.endswith('.ars')]

print(f"\n1. Files in Error Files folder:")
print(f"   ARW files (time series): {len(arw_files)}")
print(f"   ARS files (metadata): {len(ars_files)}")

# 2. Check if metadata exists for some of these result IDs
print(f"\n2. Checking if metadata exists for error files...")
# Extract result IDs from filenames
result_ids = []
for filename in arw_files[:20]:  # Check first 20
    # Format: CAD_export28333.arw -> 28333
    result_id = filename.replace('CAD_export', '').replace('.arw', '')
    if result_id.isdigit():
        result_ids.append(int(result_id))

print(f"   Checking result IDs: {result_ids[:10]}...")
metadata_found = 0
for rid in result_ids[:10]:
    sample = SampleMetadata.objects.filter(result_id=rid).first()
    if sample:
        metadata_found += 1
        print(f"   [OK] Result ID {rid}: Metadata EXISTS (system: {sample.system_name})")
    else:
        print(f"   [NO] Result ID {rid}: NO METADATA")

# 3. Check if HermesConrad PDA system info is correct
print(f"\n3. Checking HermesConrad PDA system configuration...")
hermes = EmpowerSystemInformation.objects.filter(system_name='HermesConrad PDA').first()
if hermes:
    print(f"   [OK] System found: {hermes.system_name}")
    print(f"     Channel 1: {hermes.channel_1}")
    print(f"     Channel 2: {hermes.channel_2}")
    print(f"     Channel 3: {hermes.channel_3}")
else:
    print(f"   [NO] HermesConrad PDA NOT FOUND in empower_system_information")

# 4. Check if any of the error files have chrom_metadata
print(f"\n4. Checking if chrom_metadata exists for error files...")
chrom_found = 0
for rid in result_ids[:10]:
    chrom = ChromMetadata.objects.filter(result_id=rid).first()
    if chrom:
        chrom_found += 1
        print(f"   [OK] Result ID {rid}: chrom_metadata EXISTS (channel_1: {chrom.channel_1})")

# 5. Check the successfully imported files from Celery
print(f"\n5. Checking successfully imported Hermes data...")
successful_ids = [27795, 28456, 28496, 28501, 28506, 28511]
for rid in successful_ids:
    sample = SampleMetadata.objects.filter(injection_id=rid).first()
    if sample:
        ts_count = TimeSeriesData.objects.filter(result_id=rid).count()
        print(f"   Result ID {rid}:")
        print(f"     Sample: {sample.sample_name}")
        print(f"     System: {sample.system_name}")
        print(f"     Time series rows: {ts_count}")

        # Check if chrom_metadata exists
        chrom = ChromMetadata.objects.filter(result_id=rid).first()
        if chrom:
            print(f"     [OK] chrom_metadata exists (channel_1: {chrom.channel_1})")
        else:
            print(f"     [NO] NO chrom_metadata")

# 6. Check template result IDs
print(f"\n6. Checking template result IDs (from FD-017_analysis.xlsx)...")
template_ids = [29058, 29062, 29070, 29078, 29083]
for rid in template_ids:
    sample = SampleMetadata.objects.filter(result_id=rid).first()
    if sample:
        print(f"   Result ID {rid}:")
        print(f"     Injection ID: {sample.injection_id}")
        print(f"     Sample: {sample.sample_name}")

        # Check time series
        ts_count = TimeSeriesData.objects.filter(result_id=sample.injection_id).count()
        print(f"     Time series rows: {ts_count}")

        # Check if ARW file is in error folder
        arw_filename = f"CAD_export{sample.injection_id}.arw"
        if arw_filename in arw_files:
            print(f"     [WARN] ARW file IS in Error Files folder!")
        else:
            print(f"     [OK] ARW file NOT in Error Files")
    else:
        print(f"   Result ID {rid}: NO METADATA")

print("\n" + "=" * 80)
print("DIAGNOSIS SUMMARY")
print("=" * 80)
print(f"Based on the checks above:")
print(f"  - If metadata exists but ARW files are in Error Files:")
print(f"    -> The ARW import failed (likely the case sensitivity bug)")
print(f"  - If NO metadata exists:")
print(f"    -> The ARS import also failed")
print(f"  - Successfully imported files show what SHOULD happen")
print("=" * 80)
