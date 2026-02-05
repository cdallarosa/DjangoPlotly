"""
Simple test script to verify SEC app data is available
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import Report, SampleMetadata, TimeSeriesData, PeakResults

print("=" * 60)
print("SEC App Data Check")
print("=" * 60)

# Find SEC reports
print("\n1. Finding SEC Reports...")
reports = Report.objects.filter(analysis_type=1, department=1).order_by('-report_id')[:5]

if reports.exists():
    print(f"   Found {reports.count()} recent SEC reports:")
    for report in reports:
        num_samples = len([x for x in report.selected_result_ids.split(',') if x.strip()])
        print(f"   - Report {report.report_id}: {report.report_name or 'N/A'} ({num_samples} samples)")

    # Test first report
    test_report = reports.first()
    print(f"\n2. Testing Report {test_report.report_id}...")

    result_ids = [x.strip() for x in test_report.selected_result_ids.split(',') if x.strip()][:3]
    print(f"   First 3 result IDs: {result_ids}")

    # Check sample metadata
    print("\n3. Checking Sample Metadata...")
    for rid in result_ids:
        sample = SampleMetadata.objects.filter(result_id=rid).first()
        if sample:
            print(f"   [OK] {rid}: {sample.sample_name}")
        else:
            print(f"   [X] {rid}: No metadata found")

    # Check time series data
    print("\n4. Checking Time Series Data...")
    for rid in result_ids:
        ts_count = TimeSeriesData.objects.filter(result_id=rid).count()
        if ts_count > 0:
            print(f"   [OK] {rid}: {ts_count} data points (direct)")
        else:
            # Try with injection_id
            sample = SampleMetadata.objects.filter(result_id=rid).first()
            if sample and sample.injection_id:
                ts_count = TimeSeriesData.objects.filter(result_id=sample.injection_id).count()
                if ts_count > 0:
                    print(f"   [OK] {rid}: {ts_count} data points (via injection_id {sample.injection_id})")
                else:
                    print(f"   [X] {rid}: No time series data (tried injection_id {sample.injection_id})")
            else:
                print(f"   [X] {rid}: No time series data and no injection_id")

    # Check peak results
    print("\n5. Checking Peak Results...")
    for rid in result_ids:
        peak_count = PeakResults.objects.filter(result_id=rid).count()
        if peak_count > 0:
            print(f"   [OK] {rid}: {peak_count} peaks detected")
        else:
            print(f"   [X] {rid}: No peaks found")

    print("\n" + "=" * 60)
    print(f"TEST REPORT ID: {test_report.report_id}")
    print(f"URL: http://localhost:8000/analytical/sec/?report_id={test_report.report_id}")
    print("=" * 60)

else:
    print("   No SEC reports found in database")
    print("\n   Note: You may need to create a report first using the old SEC app")
