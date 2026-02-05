"""
Check if analytical app has the correct system_information table
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from analytical.models import EmpowerSystemInformation

print("Checking analytical.models.EmpowerSystemInformation")
print("=" * 80)
print(f"Table: {EmpowerSystemInformation._meta.db_table}")
print()

hermes = EmpowerSystemInformation.objects.filter(system_name__icontains='hermes')
print(f"Found {hermes.count()} Hermes systems:")
for s in hermes:
    print(f"  System: {s.system_name}")
    print(f"  Channel 1: {s.channel_1}")
    print(f"  Channel 2: {s.channel_2}")
    print(f"  Channel 3: {s.channel_3}")
    print()

print("\nAll systems:")
all_sys = EmpowerSystemInformation.objects.all()
for s in all_sys:
    print(f"  - {s.system_name}")
