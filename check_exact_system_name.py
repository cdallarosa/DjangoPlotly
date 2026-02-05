"""
Check exact system names in database
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import SystemInformation

print("All systems in system_information table:")
print("=" * 80)

systems = SystemInformation.objects.all()
for sys in systems:
    print(f"System: '{sys.system_name}'")
    print(f"  Repr: {repr(sys.system_name)}")
    print(f"  Length: {len(sys.system_name)}")
    print(f"  Channel 1: '{sys.channel_1}'")
    print(f"  Channel 2: '{sys.channel_2}'")
    print(f"  Channel 3: '{sys.channel_3}'")
    print()

# Try different variations
print("Testing lookups:")
print("=" * 80)

test_names = [
    "HermesConrad PDA",
    "HermesConrad  PDA",  # Double space
    " HermesConrad PDA",  # Leading space
    "HermesConrad PDA ",  # Trailing space
]

for name in test_names:
    result = SystemInformation.objects.filter(system_name=name).first()
    print(f"'{name}' (len={len(name)}): {'FOUND' if result else 'NOT FOUND'}")
