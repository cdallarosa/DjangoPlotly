import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import Report, SampleMetadata, PeakResults, LimsProjectInformation, SystemInformation

# Check report 815
print("=" * 80)
print("REPORT 815 INVESTIGATION")
print("=" * 80)

report = Report.objects.filter(report_id='815').first()
if report:
    print(f"\nReport ID: {report.report_id}")
    print(f"Report Name: {report.report_name}")
    print(f"Selected Result IDs: {report.selected_result_ids}")
else:
    print("Report 815 not found!")

# Check result_id 115173
print("\n" + "=" * 80)
print("RESULT ID 115173 INVESTIGATION")
print("=" * 80)

sample = SampleMetadata.objects.filter(result_id=115173).first()
if sample:
    print(f"\nSample Name: {sample.sample_name}")
    print(f"Result ID: {sample.result_id}")
    print(f"System Name: {sample.system_name}")
    print(f"Injection Volume: {sample.injection_volume}")

    # Get system information
    system = SystemInformation.objects.filter(system_name=sample.system_name).first()
    if system:
        print(f"Channel Name: {system.channel_1}")

        # Get peak results
        print("\n" + "-" * 80)
        print("PEAK RESULTS:")
        print("-" * 80)

        peak_results = PeakResults.objects.filter(
            result_id=115173,
            channel_name=system.channel_1,
            system_name=sample.system_name
        )

        print(f"Total Peak Results: {peak_results.count()}")

        for i, peak in enumerate(peak_results, 1):
            print(f"\nPeak {i}:")
            print(f"  Peak Name: {peak.peak_name}")
            print(f"  Retention Time: {peak.peak_retention_time}")
            print(f"  Area: {peak.area}")
            print(f"  Height: {peak.height}")
            print(f"  Peak Start: {peak.peak_start_time}")
            print(f"  Peak End: {peak.peak_end_time}")
            print(f"  Channel: {peak.channel_name}")
            print(f"  System: {peak.system_name}")
else:
    print("Sample with result_id 115173 not found!")

# Check if there are peak results without channel/system filters
print("\n" + "=" * 80)
print("ALL PEAK RESULTS FOR 115173 (NO FILTERS)")
print("=" * 80)

all_peaks = PeakResults.objects.filter(result_id=115173)
print(f"Total: {all_peaks.count()}")
for peak in all_peaks:
    print(f"  Peak: {peak.peak_name}, Area: {peak.area}, Channel: {peak.channel_name}, System: {peak.system_name}")
