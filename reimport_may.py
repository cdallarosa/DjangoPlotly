"""One-off: re-run the empower importer over T:\Shared\DjangoRawData\Empower\MayReimport.

Moves successful files to ReImported and failures to Error Files. Already-imported
rows are no-ops via ON DUPLICATE KEY UPDATE / update_or_create.
"""
import os
import sys
import io
import django
from datetime import datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

import plotly_integration.process_development.downstream_processing.empower.database.process_arw as process_arw
import plotly_integration.process_development.downstream_processing.empower.database.process_ars as process_ars
from plotly_integration.process_development.downstream_processing.empower.database.column_logbook import (
    populate_column_logbook,
    transfer_column_names,
    update_total_injections,
    assign_column_ids_to_samples,
    update_most_recent_injections,
    backfill_missing_pressure_data,
)

SOURCE = r"T:\Shared\DjangoRawData\Empower\MayReimport"
REPORTED = r"T:\Shared\DjangoRawData\Empower\ReImported"
ERRORS = r"T:\Shared\DjangoRawData\Empower\Error Files"


def stamp(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def main():
    stamp(f"Source:   {SOURCE}")
    stamp(f"Reported: {REPORTED}")
    stamp(f"Errors:   {ERRORS}")

    stamp("=== Processing .arw files ===")
    arw_result = process_arw.process_files(
        directory=SOURCE,
        reported_folder=REPORTED,
        error_folder=ERRORS,
        use_orm=False,  # raw SQL ON DUPLICATE KEY UPDATE (idempotent for re-runs)
    )
    stamp(f".arw result: {arw_result['successful']}/{arw_result['total_files']} ok, {arw_result['failed']} failed")

    stamp("=== Processing .ars files ===")
    ars_result = process_ars.process_files(
        directory=SOURCE,
        reported_folder=REPORTED,
        error_folder=ERRORS,
    )
    stamp(f".ars result: {ars_result['successful']}/{ars_result['total_files']} ok, {ars_result['failed']} failed")

    stamp("=== Column logbook post-processing ===")
    populate_column_logbook()
    transfer_column_names()
    update_total_injections()
    assign_column_ids_to_samples()
    update_most_recent_injections()
    backfill_missing_pressure_data()
    stamp("Done.")


if __name__ == "__main__":
    main()
