"""
Test parsing of a Hermes ARW file to identify potential issues
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import SystemInformation

# Simulate what the import script will do
print("Testing Hermes ARW import logic")
print("=" * 80)

# 1. What the file contains (from your sample)
file_channel_name_raw = "PDA Ch2 280nm@8.4nm"
file_system_name = "HermesConrad PDA"

print(f"From ARW file:")
print(f"  System: {file_system_name}")
print(f"  Channel (raw): {file_channel_name_raw}")

# 2. What the parse function does (line 254 in process_arw.py)
file_channel_name = file_channel_name_raw.strip().lower()
print(f"  Channel (after .lower()): {file_channel_name}")

# 3. What's in the database
system_info = SystemInformation.objects.filter(system_name=file_system_name).first()
if system_info:
    print(f"\nFrom system_information table:")
    print(f"  System: {system_info.system_name}")
    print(f"  Channel 1: {system_info.channel_1}")
    print(f"  Channel 2: {system_info.channel_2}")
    print(f"  Channel 3: {system_info.channel_3}")

    # 4. What the mapping will be
    channel_names = [system_info.channel_1, system_info.channel_2, system_info.channel_3]
    channel_to_column = {
        f"{channel_names[0]}": "channel_1",
        f"{channel_names[1]}": "channel_2",
        f"{channel_names[2]}": "channel_3"
    }

    print(f"\nChannel mapping created:")
    for key, val in channel_to_column.items():
        print(f"  '{key}' -> {val}")

    # 5. Try to get the target column
    target_column = channel_to_column.get(file_channel_name)

    print(f"\nLooking up: '{file_channel_name}'")
    print(f"Result: {target_column}")

    if not target_column:
        print("\n*** ISSUE DETECTED ***")
        print("The channel lookup will FAIL because:")
        print(f"  - File has (lowercase): '{file_channel_name}'")
        print(f"  - DB has (original case): '{channel_names[0]}'")
        print("  - Dictionary keys are case-sensitive!")
        print("\nThe import will skip this file with message:")
        print(f"  'Channel '{file_channel_name}' not recognized. Skipping insert.'")
else:
    print(f"\nERROR: System '{file_system_name}' not found in system_information table!")
