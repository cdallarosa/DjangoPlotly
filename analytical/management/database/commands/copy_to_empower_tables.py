"""
Management command to copy data from old tables to new Empower tables
Run with: python manage.py copy_to_empower_tables
"""

from django.core.management.base import BaseCommand
from django.db import connection, transaction
import hashlib


def generate_unified_key(system_name, identifier):
    """Generate deterministic integer hash for (system_name, identifier)"""
    combined = f"{system_name}:{identifier}"
    hash_obj = hashlib.sha256(combined.encode())
    hash_val = int.from_bytes(hash_obj.digest()[:8], 'big', signed=False)
    # Mask to 63 bits to fit in MySQL signed BIGINT
    return hash_val & 0x7FFFFFFFFFFFFFFF


class Command(BaseCommand):
    help = 'Copy data from old tables to new Empower tables using optimized SQL'

    def handle(self, *args, **options):
        self.stdout.write("=" * 80)
        self.stdout.write("FAST DATA MIGRATION: Old tables -> New Empower tables")
        self.stdout.write("=" * 80)

        with transaction.atomic():
            with connection.cursor() as cursor:
                # STEP 1: Copy Sample Metadata
                self.stdout.write("\n[1/3] Copying Sample Metadata...")
                self.copy_sample_metadata(cursor)

                # STEP 2: Copy Time Series Data
                self.stdout.write("\n[2/3] Copying Time Series Data...")
                self.copy_time_series_data(cursor)

                # STEP 3: Copy Peak Results
                self.stdout.write("\n[3/3] Copying Peak Results...")
                self.copy_peak_results(cursor)

        # Verify
        self.stdout.write("\n" + "=" * 80)
        self.stdout.write("MIGRATION COMPLETE!")
        self.stdout.write("=" * 80)
        self.verify_counts()

    def copy_sample_metadata(self, cursor):
        """Copy sample metadata with unified keys"""
        self.stdout.write("  Fetching old records...")

        cursor.execute("""
            SELECT
                result_id, system_name, injection_id, sample_name, dilution, sample_type,
                column_id, column_name, column_serial_number, instrument_method_name,
                instrument_method_id, processing_method, processed_channel_description,
                injection_volume, run_time, date_acquired, acquired_by, project_name,
                sample_set_name, sample_set_id
            FROM sample_metadata
            WHERE result_id IS NOT NULL AND system_name IS NOT NULL
        """)

        rows = cursor.fetchall()
        self.stdout.write(f"  Fetched {len(rows):,} records")
        self.stdout.write(f"  Generating unified keys...")

        values = []
        for row in rows:
            result_id, system_name, injection_id = row[0], row[1], row[2]

            unified_key_metadata = generate_unified_key(system_name, result_id)
            unified_key_timeseries = generate_unified_key(system_name, injection_id)

            values.append((unified_key_metadata, unified_key_timeseries, *row))

        self.stdout.write(f"  Inserting {len(values):,} records...")

        cursor.executemany("""
            INSERT INTO empower_sample_metadata (
                unified_key_metadata, unified_key_timeseries,
                result_id, system_name, injection_id, sample_name, dilution, sample_type,
                column_id, column_name, column_serial_number, instrument_method_name,
                instrument_method_id, processing_method, processed_channel_description,
                injection_volume, run_time, date_acquired, acquired_by, project_name,
                sample_set_name, sample_set_id
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
        """, values)

        self.stdout.write(self.style.SUCCESS(f"  [OK] Copied {len(values):,} sample metadata records"))

    def copy_time_series_data(self, cursor):
        """Copy time series data in batches"""
        # Get total count
        cursor.execute("SELECT COUNT(*) FROM time_series_data")
        total_count = cursor.fetchone()[0]
        self.stdout.write(f"  Total records to copy: {total_count:,}")

        # Create temp mapping table
        self.stdout.write("  Creating temp mapping table...")
        cursor.execute("""
            CREATE TEMPORARY TABLE IF NOT EXISTS temp_injection_result_map AS
            SELECT injection_id, system_name, result_id
            FROM sample_metadata
        """)

        # Process in batches
        batch_size = 100000
        offset = 0

        while offset < total_count:
            self.stdout.write(f"  Processing batch {offset:,} to {min(offset + batch_size, total_count):,}...")

            cursor.execute(f"""
                SELECT ts.result_id as injection_id, ts.system_name, ts.time,
                       ts.channel_1, ts.channel_2, ts.channel_3,
                       COALESCE(m.result_id, ts.result_id) as result_id
                FROM time_series_data ts
                LEFT JOIN temp_injection_result_map m
                    ON ts.result_id = m.injection_id AND ts.system_name = m.system_name
                LIMIT {batch_size} OFFSET {offset}
            """)

            batch_rows = cursor.fetchall()
            if not batch_rows:
                break

            # Generate unified keys
            insert_values = []
            for row in batch_rows:
                injection_id, system_name, time_val, ch1, ch2, ch3, result_id = row
                unified_key = generate_unified_key(system_name, injection_id)
                insert_values.append((unified_key, result_id, system_name, time_val, ch1, ch2, ch3))

            # Bulk insert
            cursor.executemany("""
                INSERT INTO empower_time_series_data
                (unified_key_timeseries, result_id, system_name, time, channel_1, channel_2, channel_3)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, insert_values)

            offset += batch_size

        self.stdout.write(self.style.SUCCESS(f"  [OK] Copied {total_count:,} time series records"))

    def copy_peak_results(self, cursor):
        """Copy peak results"""
        cursor.execute("""
            SELECT
                result_id, system_name, channel_name, peak_name, peak_retention_time,
                peak_start_time, peak_end_time, area, percent_area, height,
                asym_at_10, plate_count, res_hh
            FROM peak_results
        """)

        rows = cursor.fetchall()
        self.stdout.write(f"  Fetched {len(rows):,} records")

        values = []
        for row in rows:
            result_id, system_name = row[0], row[1]
            unified_key_metadata = generate_unified_key(system_name, result_id)
            values.append((unified_key_metadata, *row))

        cursor.executemany("""
            INSERT INTO empower_peak_results (
                unified_key_metadata, result_id, system_name, channel_name, peak_name,
                peak_retention_time, peak_start_time, peak_end_time, area, percent_area,
                height, asym_at_10, plate_count, res_hh
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
        """, values)

        self.stdout.write(self.style.SUCCESS(f"  [OK] Copied {len(values):,} peak results records"))

    def verify_counts(self):
        """Verify record counts"""
        self.stdout.write("\nVerify record counts:")
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM empower_sample_metadata")
            self.stdout.write(f"  empower_sample_metadata: {cursor.fetchone()[0]:,}")

            cursor.execute("SELECT COUNT(*) FROM empower_time_series_data")
            self.stdout.write(f"  empower_time_series_data: {cursor.fetchone()[0]:,}")

            cursor.execute("SELECT COUNT(*) FROM empower_peak_results")
            self.stdout.write(f"  empower_peak_results: {cursor.fetchone()[0]:,}")
