"""
Import Hermes ARW files to populate missing time series data

This script will process ARW files from the Empower import directory
to populate the time_series_data table for Hermes samples.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.process_development.downstream_processing.empower.database.process_arw import process_files

# Define directories
source_directory = r"S:\Shared\DjangoRawData\Empower\Imported"
reported_folder = r"S:\Shared\DjangoRawData\Empower\Reported"
error_folder = r"S:\Shared\DjangoRawData\Empower\Error Files"

print("=" * 80)
print("IMPORTING HERMES ARW FILES")
print("=" * 80)
print(f"Source: {source_directory}")
print(f"Reported: {reported_folder}")
print(f"Error: {error_folder}")
print("=" * 80)

# Process the files
results = process_files(
    directory=source_directory,
    reported_folder=reported_folder,
    error_folder=error_folder,
    use_orm=True  # Use Django ORM for better compatibility
)

print("\n" + "=" * 80)
print("IMPORT COMPLETE")
print("=" * 80)
print(f"Total files processed: {results['total_files']}")
print(f"Successful: {results['successful']}")
print(f"Failed: {results['failed']}")
if results['failed'] > 0:
    print(f"\nFailed files: {results['failed_files']}")
print("=" * 80)
