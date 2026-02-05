"""
Check if Hermes time series data exists for the missing samples
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import SampleMetadata, TimeSeriesData

# Get a sample of Hermes samples from the template
hermes_result_ids = [29058, 29062, 29070, 29078, 29083, 29085]  # From the logs

print("Checking Hermes samples from template:")
print("=" * 80)

for result_id in hermes_result_ids:
    sample = SampleMetadata.objects.filter(result_id=result_id).first()
    if sample:
        print(f"\nResult ID: {result_id}")
        print(f"  System: {sample.system_name}")
        print(f"  Injection ID: {sample.injection_id}")
        print(f"  Sample Name: {sample.sample_name}")

        # Check if time series data exists
        ts_count = TimeSeriesData.objects.filter(result_id=sample.injection_id).count()
        print(f"  Time series records: {ts_count}")

        if ts_count == 0:
            print(f"  ❌ NO TIME SERIES DATA FOUND for injection_id {sample.injection_id}")
    else:
        print(f"\nResult ID: {result_id} - NOT FOUND in SampleMetadata")

# Check what injection IDs DO have time series data for Hermes
print("\n" + "=" * 80)
print("Hermes samples WITH time series data:")
print("=" * 80)

hermes_samples = SampleMetadata.objects.filter(system_name__icontains='HermesConrad')[:10]
for sample in hermes_samples:
    ts_count = TimeSeriesData.objects.filter(result_id=sample.injection_id).count()
    if ts_count > 0:
        print(f"Result ID: {sample.result_id}, Injection ID: {sample.injection_id}, "
              f"Sample: {sample.sample_name}, TS records: {ts_count}")
