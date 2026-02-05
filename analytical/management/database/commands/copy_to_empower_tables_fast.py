"""
Fast data migration script using raw SQL
Copies data from old tables to new Empower tables
Run with: python manage.py shell < analytical/scripts/copy_to_empower_tables_fast.py
"""

from django.db import connection
import hashlib

def generate_unified_key_sql(system_name, identifier):
    """Generate SQL expression for unified key"""
    combined = f"{system_name}:{identifier}"
    hash_obj = hashlib.sha256(combined.encode())
    return int.from_bytes(hash_obj.digest()[:8], 'big', signed=False)


print("=" * 80)
print("FAST DATA MIGRATION: Old tables -> New Empower tables")
print("=" * 80)

with connection.cursor() as cursor:
    # STEP 1: Copy Sample Metadata (using Python to generate keys, then bulk insert)
    print("\n[1/3] Copying Sample Metadata...")
    print("  Fetching old records...")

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
    print(f"  Fetched {len(rows):,} records")
    print(f"  Generating unified keys and preparing bulk insert...")

    # Prepare batch insert
    values = []
    for row in rows:
        result_id, system_name = row[0], row[1]
        injection_id = row[2]

        unified_key_metadata = generate_unified_key_sql(system_name, result_id)
        unified_key_timeseries = generate_unified_key_sql(system_name, injection_id)

        # Build value tuple
        values.append((
            unified_key_metadata,
            unified_key_timeseries,
            *row  # All the other fields
        ))

    print(f"  Inserting {len(values):,} records...")

    # Bulk insert with executemany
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

    print(f"  [OK] Copied {len(values):,} sample metadata records\n")


    # STEP 2: Copy Time Series Data (pure SQL - FAST!)
    print("[2/3] Copying Time Series Data...")
    print("  This is the BIG table (10+ million records) - using pure SQL for speed...")

    # First, create a temp mapping table for injection_id -> result_id
    print("  Creating temp mapping table...")
    cursor.execute("""
        CREATE TEMPORARY TABLE IF NOT EXISTS temp_injection_result_map AS
        SELECT injection_id, system_name, result_id
        FROM sample_metadata
    """)

    cursor.execute("SELECT COUNT(*) FROM temp_injection_result_map")
    map_count = cursor.fetchone()[0]
    print(f"  Created mapping table with {map_count:,} entries")

    # Now copy time series data (this is the slow part - 10M+ records)
    print("  Copying time series data (this may take several minutes)...")
    print("  NOTE: We cannot generate unified_key in SQL, so we'll do this in batches via Python")

    # Get count first
    cursor.execute("SELECT COUNT(*) FROM time_series_data")
    total_count = cursor.fetchone()[0]
    print(f"  Total records to copy: {total_count:,}")

    # Process in large batches
    batch_size = 100000
    offset = 0

    while offset < total_count:
        print(f"  Processing batch {offset:,} to {min(offset + batch_size, total_count):,}...")

        # Fetch batch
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

        # Generate unified keys for this batch
        insert_values = []
        for row in batch_rows:
            injection_id, system_name, time_val, ch1, ch2, ch3, result_id = row
            unified_key = generate_unified_key_sql(system_name, injection_id)
            insert_values.append((unified_key, result_id, system_name, time_val, ch1, ch2, ch3))

        # Bulk insert
        cursor.executemany("""
            INSERT INTO empower_time_series_data
            (unified_key_timeseries, result_id, system_name, time, channel_1, channel_2, channel_3)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, insert_values)

        offset += batch_size
        print(f"    Inserted {len(insert_values):,} records")

    print(f"  [OK] Copied {total_count:,} time series records\n")


    # STEP 3: Copy Peak Results
    print("[3/3] Copying Peak Results...")

    cursor.execute("""
        SELECT
            result_id, system_name, channel_name, peak_name, peak_retention_time,
            peak_start_time, peak_end_time, area, percent_area, height,
            asym_at_10, plate_count, res_hh
        FROM peak_results
    """)

    rows = cursor.fetchall()
    print(f"  Fetched {len(rows):,} records")
    print(f"  Generating unified keys and inserting...")

    values = []
    for row in rows:
        result_id, system_name = row[0], row[1]
        unified_key_metadata = generate_unified_key_sql(system_name, result_id)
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

    print(f"  [OK] Copied {len(values):,} peak results records\n")


print("=" * 80)
print("MIGRATION COMPLETE!")
print("=" * 80)
print("\nVerify record counts:")
with connection.cursor() as cursor:
    cursor.execute("SELECT COUNT(*) FROM empower_sample_metadata")
    print(f"  empower_sample_metadata: {cursor.fetchone()[0]:,}")

    cursor.execute("SELECT COUNT(*) FROM empower_time_series_data")
    print(f"  empower_time_series_data: {cursor.fetchone()[0]:,}")

    cursor.execute("SELECT COUNT(*) FROM empower_peak_results")
    print(f"  empower_peak_results: {cursor.fetchone()[0]:,}")
