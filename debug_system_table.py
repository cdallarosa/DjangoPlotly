"""
Debug why SystemInformation model isn't finding HermesConrad PDA
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from django.db import connection
from plotly_integration.models import SystemInformation

print("=" * 80)
print("1. Checking SystemInformation model configuration")
print("=" * 80)
print(f"Model: {SystemInformation}")
print(f"DB Table: {SystemInformation._meta.db_table}")
print(f"Database: {SystemInformation.objects.db}")
print()

print("=" * 80)
print("2. Direct SQL query to system_information table")
print("=" * 80)
with connection.cursor() as cursor:
    cursor.execute("SELECT * FROM system_information")
    columns = [col[0] for col in cursor.description]
    print(f"Columns: {columns}")
    print()

    rows = cursor.fetchall()
    print(f"Total rows: {len(rows)}")
    for row in rows:
        print(f"  {row}")
print()

print("=" * 80)
print("3. Checking for HermesConrad specifically")
print("=" * 80)
with connection.cursor() as cursor:
    cursor.execute("SELECT * FROM system_information WHERE system_name LIKE '%Hermes%'")
    rows = cursor.fetchall()
    print(f"Found {len(rows)} rows with 'Hermes':")
    for row in rows:
        print(f"  {row}")
print()

print("=" * 80)
print("4. ORM query results")
print("=" * 80)
all_systems = SystemInformation.objects.all()
print(f"Total systems via ORM: {all_systems.count()}")
for sys in all_systems:
    print(f"  {sys.system_name}")
print()

print("=" * 80)
print("5. Check if analytical app has a different model")
print("=" * 80)
try:
    from analytical.models import EmpowerSystemInformation
    print("Found analytical.models.EmpowerSystemInformation")
    print(f"DB Table: {EmpowerSystemInformation._meta.db_table}")

    hermes_analytical = EmpowerSystemInformation.objects.filter(system_name__icontains='hermes')
    print(f"Hermes systems via analytical model: {hermes_analytical.count()}")
    for sys in hermes_analytical:
        print(f"  {sys.system_name}: {sys.channel_1}")
except ImportError as e:
    print(f"No analytical.models.EmpowerSystemInformation: {e}")
