import os
import sqlite3
import shutil
from tqdm import tqdm
import pandas as pd
from django.db import connection, transaction
from analytical.models import (
    EmpowerChromMetadata,
    EmpowerTimeSeriesData,
    EmpowerSystemInformation,
    generate_unified_key
)

# ✅ Choose Database Mode
USE_ORM = True  # Set to False for raw SQL

def query_channels_by_system(system_name, use_orm=True):
    """ Retrieves channel mapping for a given system name. """
    if use_orm:
        try:
            system_info = EmpowerSystemInformation.objects.get(system_name=system_name)
            return [system_info.channel_1, system_info.channel_2, system_info.channel_3]
        except EmpowerSystemInformation.DoesNotExist:
            return None
    else:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT channel_1, channel_2, channel_3
                FROM empower_system_information
                WHERE system_name = %s;
            """, [system_name])
            return cursor.fetchone()

def downsample_data(data_points, interval=0.0166667):
    """
    Downsample the time-series data to the specified interval using pandas.
    :param data_points: List of (time, measurement) tuples.
    :param interval: Desired sampling interval in minutes.
    :return: Downsampled pandas DataFrame.
    """
    # Convert the data to a pandas DataFrame
    df = pd.DataFrame(data_points, columns=["time", "measurement"])

    # Round the time to the nearest interval
    df['time_rounded'] = (df['time'] // interval) * interval

    # Group by the rounded time and compute the mean for each group
    downsampled = df.groupby('time_rounded')['measurement'].mean().reset_index()

    return downsampled  # Return the DataFrame without converting to a list


def parse_arw_file(file_path):
    
    chrom_metadata = {}
    data_points = []

    with open(file_path, "r") as file:
        lines = file.readlines()

        # Normalize headers
        header = [col.strip('"').strip().lower().replace(" ", "_") for col in lines[0].strip().split("\t")]
        data_row = [value.strip('"').strip() for value in lines[1].strip().split("\t")]

        # Populate chrom_metadata dictionary
        chrom_metadata = dict(zip(header, data_row))

        # Extract additional metadata
        chrom_metadata["system_name"] = chrom_metadata.get("system_name", "")
        sample_set_id_raw = chrom_metadata.get("sample_set_id", "0")
        try:
            chrom_metadata["sample_set_id"] = int(sample_set_id_raw) if sample_set_id_raw.strip() else 0
        except (ValueError, AttributeError):
            chrom_metadata["sample_set_id"] = 0

        # Parse data points (remaining lines)
        for line in lines[2:]:
            if line.strip():
                time, measurement = map(float, line.strip().split("\t"))
                data_points.append((time, measurement))

    # Downsample the data points
    data_points = downsample_data(data_points, interval=0.0166667)  # Adjust interval as needed
    # print(data_points)
    # print(chrom_metadata)
    return chrom_metadata, data_points


def update_channel_data(injection_id, system_name, data_points, target_column, use_orm=True):
    """
    Efficiently updates only the specific channel in time-series data without affecting other channels.
    Uses batch inserts/updates instead of row-by-row operations.
    Now uses injection_id and unified_key_timeseries.
    """
    # ✅ Generate unified key for this injection
    unified_key_timeseries = generate_unified_key(system_name, injection_id)

    if use_orm:
        # ✅ **Batch Update with ORM**
        time_series_objects = [
            EmpowerTimeSeriesData(
                unified_key_timeseries=unified_key_timeseries,
                injection_id=injection_id,
                system_name=system_name,
                time=row['time_rounded'],
                **{target_column: row['measurement']}
            )
            for _, row in data_points.iterrows()
        ]
        EmpowerTimeSeriesData.objects.bulk_create(time_series_objects, ignore_conflicts=True)  # 🚀 Bulk insert

        print(f"✅ Bulk inserted/updated {len(time_series_objects)} rows for {target_column} (ORM, unified_key: {unified_key_timeseries})")

    else:
        # ✅ **Batch Update with Raw SQL**
        time_series_data = [
            (unified_key_timeseries, injection_id, system_name, row['time_rounded'], row['measurement'])
            for _, row in data_points.iterrows()
        ]

        with connection.cursor() as cursor:
            cursor.executemany(
                f"""
                INSERT INTO empower_time_series_data (unified_key_timeseries, injection_id, system_name, time, {target_column})
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE {target_column} = VALUES({target_column});
                """,
                time_series_data
            )

        print(f"✅ Bulk inserted/updated {len(time_series_data)} rows for {target_column} (Raw SQL, unified_key: {unified_key_timeseries})")

    # ✅ Calculate statistics after channel_3 (pressure) is inserted
    if target_column == 'channel_3':
        calculate_chrom_statistics(injection_id, system_name, unified_key_timeseries)


def calculate_chrom_statistics(injection_id, system_name, unified_key_timeseries):
    """
    Calculates pressure statistics from time series data and updates EmpowerChromMetadata.

    Args:
        injection_id: Injection ID
        system_name: System name
        unified_key_timeseries: Pre-calculated unified key
    """
    try:
        with connection.cursor() as cursor:
            # Calculate statistics from time series data
            cursor.execute("""
                SELECT
                    AVG(channel_1),
                    MAX(channel_1),
                    MIN(channel_1),
                    VARIANCE(channel_1),
                    STDDEV(channel_1),
                    MAX(time) - MIN(time)
                FROM empower_time_series_data
                WHERE unified_key_timeseries = %s;
            """, [unified_key_timeseries])

            result = cursor.fetchone()
            if result and result[0] is not None:
                avg_pressure, max_pressure, min_pressure, pressure_variance, pressure_stddev, retention_time_range = result

                # Find time when max pressure occurred
                cursor.execute("""
                    SELECT time FROM empower_time_series_data
                    WHERE unified_key_timeseries = %s
                    ORDER BY channel_1 DESC LIMIT 1;
                """, [unified_key_timeseries])
                peak_pressure_time_result = cursor.fetchone()
                peak_pressure_time = peak_pressure_time_result[0] if peak_pressure_time_result else None

                # Update or create chrom_metadata entry
                cursor.execute("""
                    INSERT INTO empower_chrom_metadata
                    (unified_key_timeseries, injection_id, system_name,
                     average_pressure, max_pressure, min_pressure,
                     pressure_variance, pressure_stddev,
                     retention_time_range, peak_pressure_time)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        average_pressure = VALUES(average_pressure),
                        max_pressure = VALUES(max_pressure),
                        min_pressure = VALUES(min_pressure),
                        pressure_variance = VALUES(pressure_variance),
                        pressure_stddev = VALUES(pressure_stddev),
                        retention_time_range = VALUES(retention_time_range),
                        peak_pressure_time = VALUES(peak_pressure_time);
                """, [
                    unified_key_timeseries, injection_id, system_name,
                    avg_pressure, max_pressure, min_pressure,
                    pressure_variance, pressure_stddev,
                    retention_time_range, peak_pressure_time
                ])

                print(f"📊 Updated chrom statistics for injection_id {injection_id} (unified_key: {unified_key_timeseries})")
            else:
                print(f"⚠️ No time series data found for unified_key: {unified_key_timeseries}")

    except Exception as e:
        print(f"⚠️ Failed to calculate chrom statistics: {e}")


# ✅ Legacy function removed - replaced by updated update_channel_data() and calculate_chrom_statistics()



def insert_into_database(chrom_metadata, data_points, use_orm=True):
    """
    Inserts or updates metadata and time-series data into the database using ORM or raw SQL.
    Now uses injection_id and unified_key_timeseries with EmpowerChromMetadata.
    """

    # ✅ Retrieve channel mappings from empower_system_information
    channel_names = query_channels_by_system(chrom_metadata["system_name"], use_orm)
    if not channel_names:
        print(f"⚠️ System '{chrom_metadata['system_name']}' not found in empower_system_information.")
        return

    # ✅ Map file channel name to database column
    file_channel_name = chrom_metadata.get('channel', '').strip().lower()
    channel_to_column = {
        f"{channel_names[0]}": "channel_1",
        f"{channel_names[1]}": "channel_2",
        f"{channel_names[2]}": "channel_3"
    }
    target_column = channel_to_column.get(file_channel_name)

    if not target_column:
        print(f"⚠️ Channel '{file_channel_name}' not recognized. Skipping insert.")
        return

    injection_id = chrom_metadata["injection_id"]
    system_name = chrom_metadata["system_name"]
    unified_key_timeseries = generate_unified_key(system_name, injection_id)

    print(f"🔹 Processing injection_id {injection_id}, system: {system_name}, channel: {file_channel_name}")

    if use_orm:
        # ✅ **Insert/Update EmpowerChromMetadata using ORM**
        EmpowerChromMetadata.objects.update_or_create(
            unified_key_timeseries=unified_key_timeseries,
            defaults={
                "injection_id": injection_id,
                "system_name": system_name,
                "sample_name": chrom_metadata.get("samplename"),
                "sample_set_name": chrom_metadata.get("sample_set_name"),
                "sample_set_id": chrom_metadata.get("sample_set_id"),
                target_column: file_channel_name  # ✅ Only updates this column
            }
        )

    else:
        with connection.cursor() as cursor:
            # ✅ **Insert/Update EmpowerChromMetadata using Raw SQL**
            cursor.execute(
                f"""
                INSERT INTO empower_chrom_metadata (unified_key_timeseries, injection_id, system_name, sample_name, sample_set_name, sample_set_id, {target_column})
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE {target_column} = VALUES({target_column});
                """,
                (unified_key_timeseries, injection_id, system_name, chrom_metadata.get("samplename"),
                 chrom_metadata.get("sample_set_name"), chrom_metadata.get("sample_set_id"), file_channel_name)
            )

    # ✅ **Batch Insert Time-Series Data**
    update_channel_data(injection_id, system_name, data_points, target_column, use_orm)

    print(f"✅ Inserted/Updated data for injection_id {injection_id} using {'ORM' if use_orm else 'Raw SQL'}")


def process_files(directory, reported_folder, error_folder=None, use_orm=False):
    """
    Processes all ARW files and inserts data into MySQL using ORM or raw SQL.

    Args:
        directory: Directory containing files to process
        reported_folder: Folder to move successfully processed files
        error_folder: Folder to move files that failed to process (optional)
        use_orm: Use Django ORM vs raw SQL

    Returns:
        dict: Summary of processing results
    """
    from datetime import datetime

    # Default error folder to a subdirectory if not specified
    if error_folder is None:
        error_folder = os.path.join(os.path.dirname(directory), "Error Files")

    # Ensure folders exist
    os.makedirs(reported_folder, exist_ok=True)
    os.makedirs(error_folder, exist_ok=True)

    # Get the list of .arw files
    files = [f for f in os.listdir(directory) if f.endswith(".arw")]

    if not files:
        print("⚠️ No .arw files found.")
        return {
            'total_files': 0,
            'successful': 0,
            'failed': 0,
            'errors': []
        }

    # Results tracking
    successful_files = []
    failed_files = []
    error_details = []

    print(f"Found {len(files)} .arw files to process")

    # Process each file
    for filename in tqdm(files, desc="Processing Files", unit="file"):
        file_path = os.path.join(directory, filename)

        try:
            # Parse the file
            chrom_metadata, data_points = parse_arw_file(file_path)

            if not chrom_metadata or data_points is None or data_points.empty:
                raise Exception("Empty or invalid file content")

            # Insert into the database
            insert_into_database(chrom_metadata, data_points, use_orm)

            print(f"✅ {filename}: Successfully processed")
            successful_files.append(filename)

            # Move file to the reported folder
            reported_path = os.path.join(reported_folder, filename)
            if os.path.exists(reported_path):
                os.remove(reported_path)  # Remove existing file first
            shutil.move(file_path, reported_path)

        except Exception as e:
            # Log the error
            error_msg = str(e)
            print(f"❌ {filename}: {error_msg}")

            failed_files.append(filename)
            error_details.append({
                'file': filename,
                'error': error_msg,
                'timestamp': datetime.now().isoformat()
            })

            # Move to error folder
            try:
                error_path = os.path.join(error_folder, filename)
                if os.path.exists(error_path):
                    os.remove(error_path)  # Remove existing file first
                shutil.move(file_path, error_path)
                print(f"   Moved to Error Files folder for manual review")
            except Exception as move_error:
                print(f"   ⚠️ Failed to move to error folder: {move_error}")

    # Write error log if there were failures
    if error_details:
        error_log_path = os.path.join(error_folder, f"import_errors_arw_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
        try:
            with open(error_log_path, 'w') as f:
                f.write(f"SEC ARW Import Error Log - {datetime.now().isoformat()}\n")
                f.write("=" * 80 + "\n\n")
                for err in error_details:
                    f.write(f"File: {err['file']}\n")
                    f.write(f"Time: {err['timestamp']}\n")
                    f.write(f"Error: {err['error']}\n")
                    f.write("-" * 80 + "\n\n")
            print(f"\n📝 Error log written to: {error_log_path}")
        except Exception as log_error:
            print(f"⚠️ Failed to write error log: {log_error}")

    # Print summary
    print("\n" + "=" * 80)
    print("ARW IMPORT SUMMARY")
    print("=" * 80)
    print(f"Total files: {len(files)}")
    print(f"✅ Successful: {len(successful_files)}")
    print(f"❌ Failed: {len(failed_files)}")
    if failed_files:
        print(f"\nFailed files moved to: {error_folder}")
        print("Please review manually to determine the issue.")
    print("=" * 80)

    return {
        'total_files': len(files),
        'successful': len(successful_files),
        'failed': len(failed_files),
        'successful_files': successful_files,
        'failed_files': failed_files,
        'errors': error_details
    }



# def insert_time_series_data(result_id, system_name, time, channel_1, channel_2=None, channel_3=None):
#     """
#     Inserts time-series data and updates the average pressure in chrom_metadata.
#     """
#     with connection.cursor() as cursor:
#         # Insert new time-series data
#         cursor.execute("""
#             INSERT INTO time_series_data (result_id, system_name, time, channel_1, channel_2, channel_3)
#             VALUES (%s, %s, %s, %s, %s, %s);
#         """, [result_id, system_name, time, channel_1, channel_2, channel_3])
#
#         # Calculate average pressure for this result_id
#         cursor.execute("""
#             SELECT AVG(channel_1) FROM time_series_data WHERE result_id = %s;
#         """, [result_id])
#         avg_pressure = cursor.fetchone()[0]
#
#         if avg_pressure is not None:
#             # Update chrom_metadata with the calculated average pressure
#             cursor.execute("""
#                 UPDATE chrom_metadata SET average_pressure = %s WHERE result_id = %s;
#             """, [avg_pressure, result_id])
#
#             print(f"Updated average_pressure {avg_pressure} for result_id {result_id} in chrom_metadata.")



