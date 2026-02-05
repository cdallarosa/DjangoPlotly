import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

print("Testing imports from plotly_integration.models...")
try:
    from plotly_integration.models import Report, SampleMetadata, PeakResults
    print("SUCCESS: Imported from plotly_integration.models")
    print(f"Report: {Report}")
    print(f"SampleMetadata: {SampleMetadata}")
    print(f"PeakResults: {PeakResults}")
except Exception as e:
    print(f"FAILED: {e}")

print("\n" + "="*80)
print("Testing imports from apps.analytical.empower.models...")
try:
    from apps.analytical.empower.models import EmpowerReport, EmpowerSampleMetadata, EmpowerPeakResults
    print("SUCCESS: Imported from apps.analytical.empower.models")
    print(f"EmpowerReport: {EmpowerReport}")
    print(f"EmpowerSampleMetadata: {EmpowerSampleMetadata}")
    print(f"EmpowerPeakResults: {EmpowerPeakResults}")
except Exception as e:
    print(f"FAILED: {e}")
