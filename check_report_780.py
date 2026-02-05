"""
Check if report_id=780 is in old vs new tables and which models it queries
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import Report
from analytical.models import EmpowerReport

print("=" * 80)
print("CHECKING REPORT_ID=780")
print("=" * 80)

# Check old table
report = Report.objects.filter(report_id=780).first()
if report:
    print("\n[OLD] Report 780 found in 'reports' table:")
    print(f"  Report name: {report.report_name}")
    print(f"  Analysis type: {report.analysis_type}")
    print(f"  Selected samples: {len(report.selected_samples) if report.selected_samples else 0}")
else:
    print("\n[OLD] Report 780 NOT in 'reports' table")

# Check new table
emp_report = EmpowerReport.objects.filter(report_id=780).first()
if emp_report:
    print("\n[NEW] Report 780 found in 'empower_reports' table:")
    print(f"  Report name: {emp_report.report_name}")
    print(f"  Report type: {emp_report.report_type}")
    print(f"  Sample data count: {len(emp_report.sample_data) if emp_report.sample_data else 0}")

    # Show first few samples
    if emp_report.sample_data:
        print(f"\n  First 3 samples:")
        for i, sample in enumerate(emp_report.sample_data[:3]):
            print(f"    {i+1}. unified_key_metadata: {sample.get('unified_key_metadata')}")
            print(f"       result_id: {sample.get('result_id')}")
            print(f"       sample_name: {sample.get('sample_name')}")
else:
    print("\n[NEW] Report 780 NOT in 'empower_reports' table")

print("\n" + "=" * 80)
print("CONCLUSION")
print("=" * 80)
if report and not emp_report:
    print("Report is in OLD table only")
    print("  -> PDDashboardApp likely queries OLD models")
    print("  -> Peak results should come from 'peak_results' table")
elif emp_report and not report:
    print("Report is in NEW table only")
    print("  -> PDDashboardApp likely queries NEW models")
    print("  -> Peak results should come from 'empower_peak_results' table")
elif report and emp_report:
    print("Report is in BOTH tables")
    print("  -> Need to check which table PDDashboardApp queries")
else:
    print("Report 780 doesn't exist in either table!")
print("=" * 80)
