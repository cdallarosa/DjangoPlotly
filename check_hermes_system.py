import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import SystemInformation, SampleMetadata

# Check system information
print("Checking SystemInformation table...")
hermes_systems = SystemInformation.objects.filter(system_name__icontains='hermes')
print(f"Found {hermes_systems.count()} Hermes systems:")
for sys in hermes_systems:
    print(f"  System: {sys.system_name}")
    print(f"  Channel 1: {sys.channel_1}")
    print(f"  Channel 2: {sys.channel_2}")
    print(f"  Channel 3: {sys.channel_3}")
    print()

# Check for all systems with "Conrad" or "Hermes"
all_systems = SystemInformation.objects.all()
print(f"\nAll systems in table ({all_systems.count()}):")
for sys in all_systems:
    print(f"  - {sys.system_name}")

# Check if there are any Hermes samples
print("\nChecking for Hermes samples in SampleMetadata...")
hermes_samples = SampleMetadata.objects.filter(system_name__icontains='hermes')[:5]
print(f"Found {hermes_samples.count()} samples with 'Hermes' in system name")
for sample in hermes_samples:
    print(f"  Result ID: {sample.result_id}, System: {sample.system_name}")
