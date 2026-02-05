from datetime import datetime
import os
import re
import sqlite3
import csv
import pandas as pd
import shutil
import config
from tqdm import tqdm
from django.db import connection, transaction
from analytical.models import (
    EmpowerSampleMetadata,
    EmpowerPeakResults,
    EmpowerColumnLogbook,
    generate_unified_key
)

# ✅ Database Settings
USE_ORM = True  # Change to False for raw SQL


def convert_runlog_timestamp(timestamp_str):
    """
    Converts 'M/D/YYYY h:mm:ss AM/PM PST' → 'YYYY-MM-DD HH:MM:SS' (MySQL-compatible).
    Strips timezone and assumes UTC.
    """

    if not timestamp_str or not isinstance(timestamp_str, str):
        print(f"⚠️ Invalid timestamp: {timestamp_str}. Using current time.")
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')  # ✅ Default to current timestamp

    # ✅ Remove timezone part (last word)
    timestamp_parts = timestamp_str.strip().rsplit(" ", 1)

    if len(timestamp_parts) > 1:
        timestamp_str = timestamp_parts[0]  # ✅ Removes last part (timezone)

    try:
        # ✅ Parse the date assuming "M/D/YYYY h:mm:ss AM/PM" format
        dt = datetime.strptime(timestamp_str, "%m/%d/%Y %I:%M:%S %p")
        formatted_timestamp = dt.strftime('%Y-%m-%d %H:%M:%S')  # ✅ Convert to MySQL format
        print(f"✅ Converted Timestamp: {timestamp_str} → {formatted_timestamp}")
        return formatted_timestamp
    except ValueError:
        print(f"⚠️ Invalid timestamp format: {timestamp_str}. Using current time.")
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def clean_run_time(run_time):
    """
    Cleans '18.00 Minutes' → 18.00 (float).
    Assumes the format is always 'XX.XX Minutes'.
    """
    if not run_time or run_time == '':
        return None  # ✅ Handle empty values

    if isinstance(run_time, (int, float)):
        return float(run_time)  # ✅ Already a number

    if isinstance(run_time, str) and " Minutes" in run_time:
        try:
            return float(run_time.replace(" Minutes", "").strip())  # ✅ Remove ' Minutes' and convert to float
        except ValueError:
            print(f"⚠️ Error converting run_time: {run_time}")
            return None

    print(f"⚠️ Unexpected format for run_time: {run_time}. Returning None.")
    return None  # ✅ Fallback if format is unexpected


def clean_injection_volume(injection_volume):
    """
    Cleans '30.00 uL' → 30.00 (float).
    Assumes the format is always 'XX.XX uL'.
    """
    if not injection_volume or injection_volume == '':
        return None  # ✅ Handle empty values

    if isinstance(injection_volume, (int, float)):
        return float(injection_volume)  # ✅ Already a number

    if isinstance(injection_volume, str) and " uL" in injection_volume:
        try:
            return float(injection_volume.replace(" uL", "").strip())  # ✅ Remove ' uL' and convert to float
        except ValueError:
            print(f"⚠️ Error converting injection_volume: {injection_volume}")
            return None

    print(f"⚠️ Unexpected format for injection_volume: {injection_volume}. Returning None.")
    return None  # ✅ Fallback if format is unexpected

def determine_sample_type(instrument_method_name):
    """
    Determines the sample type based on the instrument method name.
    """
    if instrument_method_name and "sec" in instrument_method_name.lower():
        return 1
    elif instrument_method_name and "proa" in instrument_method_name.lower():
        return 2
    return "unknown"

def convert_dict_to_df(metadata_dict):
    if metadata_dict is None:
        return None  # Return None if there's no metadata

    # Convert the dictionary into a DataFrame
    metadata_df = pd.DataFrame([metadata_dict])

    # Optionally, you can set column order or do further validation here
    return metadata_df

def is_data_start_row(row):
    """
    Determines if the given row is the start of the data.
    Applies normalization and uses regex for robust matching.
    """

    # Normalize row values (strip extra spaces and join into a single string for comparison)
    normalized_row = [cell.strip() for cell in row]
    joined_row = ' '.join(normalized_row)

    # Define regex pattern to match variations of the target row
    pattern = r"#\s*,\s*Inj Summary Report CAD Final 2\s*"

    # Match using regex
    return re.match(pattern, joined_row, re.IGNORECASE)


def extract_metadata(file_path):
    with open(file_path) as file_obj:
        reader = csv.reader(file_obj, delimiter='\t')
        data = [row for row in reader]

    # Extract metadata
    start_found = False
    metadata = []
    for i, row in enumerate(data):
        print(row)
        # Handle both formats:
        # Format 1: ['#', 'Inj Summary Report CAD Final 2  '] (tab-separated on one line)
        # Format 2: ['#'] on one line, ['Inj Summary Report CAD Final 2  '] on next line
        if row == ['#', 'Inj Summary Report CAD Final 2  ']:
            start_found = True
            print('START FOUND (Format 1: tab-separated)')
            continue
        elif row == ['#'] and i + 1 < len(data) and data[i + 1] == ['Inj Summary Report CAD Final 2  ']:
            start_found = True
            print('START FOUND (Format 2: newline-separated)')
            continue
        elif start_found and row == ['Inj Summary Report CAD Final 2  ']:
            # Skip the second part of the header in Format 2
            continue
        if start_found and ("Project Name:" in row and "Reported by User:" in row):
            break
        if start_found:
            metadata.append(row[0])
    # Process metadata into a dictionary
    metadata_dict = {
        key.strip(): value.strip()
        for row in metadata if ":" in row
        for key, value in [row.split(":", 1)]
    }
    # print(metadata_dict['Dilution'])
    # Extract `result_id` from "Result Id" field in metadata
    # Handle cases where multiple Result IDs are comma-separated
    result_id_str = metadata_dict.get("Result Id", "0")
    result_ids_in_content = [int(x.strip()) for x in result_id_str.split(",")]

    # ✅ Use the LARGEST Result ID from the list (most recent)
    result_id = max(result_ids_in_content)

    if len(result_ids_in_content) > 1:
        print(f"✅ Multiple Result IDs found: {result_ids_in_content}, using largest: {result_id}")
    else:
        print(f"✅ Single Result ID: {result_id}")

    # Update metadata_dict with the parsed result_id
    metadata_dict["Result Id"] = result_id

    # Check if the result_id is valid
    if result_id == 0:
        return None, None  # Return None to skip further processing
    # print(metadata_dict)
    print(metadata_dict)

    return metadata_dict, result_id


def insert_metadata(metadata_dict, use_orm=True):
    """
    Inserts metadata into the database using either Django ORM or raw SQL.
    Ensures all required fields are handled and generates unified keys.
    """
    # ✅ Apply cleaning before inserting into the database
    metadata_dict["Run Time"] = clean_run_time(metadata_dict.get("Run Time"))
    metadata_dict["Injection Volume"] = clean_injection_volume(metadata_dict.get("Injection Volume"))
    metadata_dict["Date Acquired"] = convert_runlog_timestamp(metadata_dict.get("Date Acquired"))

    # ✅ Ensure numeric fields are converted properly
    metadata_dict["Sample Number"] = int(metadata_dict.get("Sample Number", 0) or 0)
    metadata_dict["Injection Id"] = int(metadata_dict.get("Injection Id", 0) or 0)
    metadata_dict["Instrument Method Id"] = int(metadata_dict.get("Instrument Method Id", 0) or 0)
    metadata_dict["Sample Set Id"] = int(metadata_dict.get("Sample Set Id", 0) or 0)
    metadata_dict["Column Id"] = int(metadata_dict.get("Column Id", 0) or 0)

    print(metadata_dict)
    # ✅ Determine sample type based on the instrument method name
    instrument_method_name = metadata_dict.get("Instrument Method Name", "")
    metadata_dict["Sample Type"] = determine_sample_type(instrument_method_name)

    # ✅ Generate unified keys
    result_id = metadata_dict["Result Id"]
    system_name = metadata_dict.get("System Name")
    injection_id = metadata_dict.get("Injection Id")

    unified_key_metadata = generate_unified_key(system_name, result_id)
    unified_key_timeseries = generate_unified_key(system_name, injection_id) if injection_id else None

    if use_orm:
        # ✅ Insert using Django ORM with new EmpowerSampleMetadata model
        EmpowerSampleMetadata.objects.update_or_create(
            unified_key_metadata=unified_key_metadata,
            defaults={
                "result_id": result_id,
                "system_name": system_name,
                "injection_id": injection_id,
                "unified_key_timeseries": unified_key_timeseries,
                "project_name": metadata_dict.get("Project Name"),
                "sample_type": metadata_dict.get("Sample Type"),
                "sample_name": metadata_dict.get("Sample Name"),
                "sample_set_id": metadata_dict.get("Sample Set Id"),
                "sample_set_name": metadata_dict.get("Sample Set Name"),
                "date_acquired": metadata_dict["Date Acquired"],
                "acquired_by": metadata_dict.get("Acquired By"),
                "run_time": metadata_dict.get("Run Time"),
                "processing_method": metadata_dict.get("Processing Method"),
                "processed_channel_description": metadata_dict.get("Processed Channel Description"),
                "injection_volume": metadata_dict.get("Injection Volume"),
                "column_id": metadata_dict.get("Column Id"),
                "column_name": metadata_dict.get("Column Name"),
                "column_serial_number": metadata_dict.get("Column Serial Number"),
                "instrument_method_id": metadata_dict.get("Instrument Method Id"),
                "instrument_method_name": metadata_dict.get("Instrument Method Name"),
                "dilution": metadata_dict.get("Dilution"),
            }
        )
        print(f"✅ Metadata inserted via ORM for result_id {result_id} (unified_key: {unified_key_metadata})")
    else:
        # ✅ Insert using Raw SQL with new table structure
        sql = """
            REPLACE INTO empower_sample_metadata (
                unified_key_metadata, unified_key_timeseries, result_id, system_name, injection_id,
                project_name, sample_type, sample_name, sample_set_id, sample_set_name,
                date_acquired, acquired_by, run_time, processing_method,
                processed_channel_description, injection_volume, column_id,
                column_name, column_serial_number, instrument_method_id, instrument_method_name, dilution
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            );
            """

        values = (
            unified_key_metadata, unified_key_timeseries, result_id, system_name, injection_id,
            metadata_dict.get("Project Name"), metadata_dict.get("Sample Type"),
            metadata_dict.get("Sample Name"), metadata_dict.get("Sample Set Id"),
            metadata_dict.get("Sample Set Name"), metadata_dict["Date Acquired"],
            metadata_dict.get("Acquired By"), metadata_dict.get("Run Time"),
            metadata_dict.get("Processing Method"), metadata_dict.get("Processed Channel Description"),
            metadata_dict.get("Injection Volume"), metadata_dict.get("Column Id"),
            metadata_dict.get("Column Name"), metadata_dict.get("Column Serial Number"),
            metadata_dict.get("Instrument Method Id"), metadata_dict.get("Instrument Method Name"),
            metadata_dict.get("Dilution"),
        )

        with connection.cursor() as cursor:
            cursor.execute(sql, values)

        print(f"✅ Metadata inserted via Raw SQL for result_id {result_id} (unified_key: {unified_key_metadata})")


def update_column_logbook(column_serial_number, column_name, date_acquired):
    """
    Updates the column logbook with injection count and last use date.

    Args:
        column_serial_number: Unique column serial number
        column_name: Column name/type
        date_acquired: Date of the injection (datetime or string)
    """
    if not column_serial_number:
        return  # Skip if no column serial number

    try:
        # Convert datetime to date if necessary
        if isinstance(date_acquired, str):
            date_acquired = datetime.strptime(date_acquired, '%Y-%m-%d %H:%M:%S').date()
        elif hasattr(date_acquired, 'date'):
            date_acquired = date_acquired.date()

        # Get or create column logbook entry
        column_log, created = EmpowerColumnLogbook.objects.get_or_create(
            column_serial_number=column_serial_number,
            defaults={
                'column_name': column_name or 'Unknown',
                'total_injections': 0,
                'most_recent_injection_date': date_acquired
            }
        )

        if not created:
            # Update existing entry
            column_log.total_injections += 1

            # Update most recent date if this injection is newer
            if not column_log.most_recent_injection_date or date_acquired > column_log.most_recent_injection_date:
                column_log.most_recent_injection_date = date_acquired

            # Update column name if it was previously unknown
            if column_log.column_name == 'Unknown' and column_name:
                column_log.column_name = column_name

            column_log.save()
            print(f"📊 Updated column logbook: {column_serial_number} - Total injections: {column_log.total_injections}")
        else:
            # New column entry created
            column_log.total_injections = 1
            column_log.save()
            print(f"📊 Created column logbook entry: {column_serial_number}")

    except Exception as e:
        print(f"⚠️ Failed to update column logbook: {e}")


def normalize_sample_names(metadata_dict):
    sample_name = metadata_dict.get("Sample Name", "").strip()
    sample_prefix = ""
    sample_suffix = ""

    # List of terms to check for in sample name (prefix or suffix)
    prefix_suffix_check = ["FB", "UP", "PD","FD", "STD"]

    # Check for prefix dynamically (case insensitive)
    for term in prefix_suffix_check:
        if term in sample_name:  # Case-insensitive prefix check
            sample_prefix = term
            break  # Only one prefix is applied

    # Extract the sample number (digits in the middle of the name)
    sample_number = ''.join([c for c in sample_name if c.isdigit()])

    # Check if "n", "neut", or "neutralized" is present after the sample number
    for term in ["neutralized", "neut", "n"]:
        if term in sample_name.lower():
            sample_suffix = "N"
            break  # Once found, no need to check further for suffixes

    # Extract any remaining suffix (non-alphanumeric characters)
    remaining_suffix = ''.join([c for c in sample_name if not c.isalnum()]).strip()

    # Update the metadata dictionary with the extracted values
    metadata_dict["Sample Prefix"] = sample_prefix
    # metadata_dict["Sample Number"] = sample_number
    metadata_dict["Sample Suffix"] = sample_suffix or remaining_suffix

    return metadata_dict


def extract_peak_results(file_path, result_id, system_name):
    with open(file_path) as file_obj:
        reader = csv.reader(file_obj, delimiter='\t')
        data = [row for row in reader]

    # Define expected column headers
    expected_columns = [
        "Channel Name", "Name", "RT", "Area", "% Area", "Height",
        "Asym@10", "Plate Count", "Res (HH)", "Start Time", "End Time"
    ]

    report = []
    report.append(expected_columns)  # Force correct column order
    check = False  # Flag to start reading after the header
    for row in data:
        row = [col.strip() for col in row]  # Remove extra spaces

        # Detect the column header row (start of peak results)
        if "% Area" in row:
            check = True
            continue  # Skip the header row

        elif "(min)" in row:
            check = True
            continue  # Skip the header row

        # ✅ NEW: Skip separator rows (rows with just '#' or '#' followed by empty cells)
        if check and (row == ['#'] or (len(row) > 0 and row[0] == '#' and all(x == '' or x == ' ' for x in row[1:]))):
            print(f"Skipping separator row: {row[:3]}")
            continue

        # Start collecting peak data
        elif check and any(keyword in row for keyword in ["ACQUITY TUV ChA", "ACQUITY TUV ChB", "2998 Ch1 280nm@6.0nm","DAD.0.0", "PDA Ch"]):
            # print(row)
            # Ensure correct header row exists before adding data
            if not report:
                report.append(expected_columns)
                # print('not')

            # Align data properly
            while len(row) > len(expected_columns):
                row = row[1:]  # Shift left to match expected length
                # print(row)

            report.append(row)
    # print(report)
    # Convert collected peak data into a DataFrame
    if report:
        df = pd.DataFrame(data=report)
        # print(df)

        if not df.empty:
            # Assign the first row as column headers
            df.columns = df.iloc[0]
            df = df[1:].reset_index(drop=True)

            # Ensure valid column mappings
            column_mapping = {
                'Channel Name': 'channel_name',
                'Name': 'peak_name',
                'RT': 'peak_retention_time',
                'Area': 'area',
                '% Area': 'percent_area',
                'Height': 'height',
                'Asym@10': 'asym_at_10',
                'Plate Count': 'plate_count',
                'Res (HH)': 'res_hh',
                'Start Time': 'peak_start_time',
                'End Time': 'peak_end_time'
            }

            expected_columns = [
                'result_id', 'system_name','channel_name', 'peak_name', 'peak_retention_time', 'area',
                'percent_area', 'height', 'asym_at_10', 'plate_count',
                'res_hh', 'peak_start_time', 'peak_end_time'
            ]

            # Keep only necessary columns and rename them
            df = df.rename(columns=column_mapping)
            # print(df)
            # df = df[[col for col in df.columns if col in column_mapping]]

            # Add result_id column
            df["result_id"] = result_id

            #Add System Name
            df['system_name'] = system_name


            print(df)
            df = df[expected_columns]
            # Ensure all expected columns exist, filling missing ones with NaN
            for col in expected_columns:
                if col not in df:
                    df[col] = None
            df = df.drop_duplicates(subset=["peak_retention_time"], keep="first")
            # ✅ Remove rows where `peak_retention_time` is empty
            df = df[df["peak_retention_time"] != ""]
            print(df)
            print(df.head)
            return df

    return None


def string_to_float(value):
    """ Convert 'asym_at_10' field to float, allowing None values """
    try:
        return float(value) if value not in [None, ""] else None
    except ValueError:
        return None


def insert_peak_results(peak_results_df, use_orm=True):
    """
    Inserts peak results into MySQL using Django ORM or raw SQL.
    Deletes existing peak results for the same unified_key_metadata before inserting new ones.
    """
    if peak_results_df is None or peak_results_df.empty:
        print("⚠️ No peak results to insert.")
        return

    if use_orm:
        # ✅ Insert using Django ORM with bulk_create (faster insertions)
        with transaction.atomic():
            # Get result_id and system_name from the first row
            result_id = peak_results_df.iloc[0]["result_id"]
            system_name = peak_results_df.iloc[0]["system_name"]

            # ✅ Generate unified_key_metadata for this result
            unified_key_metadata = generate_unified_key(system_name, result_id)

            # Delete existing peak results for this unified_key_metadata
            deleted_count = EmpowerPeakResults.objects.filter(
                unified_key_metadata=unified_key_metadata
            ).delete()[0]

            if deleted_count > 0:
                print(f"🗑️ Deleted {deleted_count} existing peak results for unified_key={unified_key_metadata}")

            peak_objects = [
                EmpowerPeakResults(
                    unified_key_metadata=unified_key_metadata,
                    result_id=row["result_id"],
                    system_name=row["system_name"],
                    channel_name=row["channel_name"],
                    peak_name=row["peak_name"],
                    peak_retention_time=string_to_float(row["peak_retention_time"]),
                    peak_start_time=string_to_float(row["peak_start_time"]),
                    peak_end_time=string_to_float(row["peak_end_time"]),
                    area=string_to_float(row["area"]),
                    percent_area=string_to_float(row["percent_area"]),
                    height=string_to_float(row["height"]),
                    asym_at_10=string_to_float(row["asym_at_10"]),
                    plate_count=string_to_float(row["plate_count"]),
                    res_hh=string_to_float(row["res_hh"]),
                )
                for _, row in peak_results_df.iterrows()
            ]
            EmpowerPeakResults.objects.bulk_create(peak_objects)
        print(f"✅ Inserted {len(peak_objects)} peak results via ORM (unified_key: {unified_key_metadata}).")

    else:
        # ✅ Insert using Raw SQL with REPLACE INTO (Best for MySQL)
        result_id = peak_results_df.iloc[0]["result_id"]
        system_name = peak_results_df.iloc[0]["system_name"]
        unified_key_metadata = generate_unified_key(system_name, result_id)

        sql = """
        REPLACE INTO empower_peak_results (
            unified_key_metadata, result_id, system_name, channel_name, peak_name, peak_retention_time,
            peak_start_time, peak_end_time, area, percent_area, height,
            asym_at_10, plate_count, res_hh
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
        """

        values = [
            (
                unified_key_metadata, row["result_id"], row["system_name"], row["channel_name"], row["peak_name"],
                string_to_float(row["peak_retention_time"]), string_to_float(row["peak_start_time"]),
                string_to_float(row["peak_end_time"]), string_to_float(row["area"]),
                string_to_float(row["percent_area"]), string_to_float(row["height"]),
                string_to_float(row["asym_at_10"]), string_to_float(row["plate_count"]),
                string_to_float(row["res_hh"])
            )
            for _, row in peak_results_df.iterrows()
        ]

        with connection.cursor() as cursor:
            cursor.executemany(sql, values)  # ✅ Faster batch insert

        print(f"✅ Inserted {len(values)} peak results via Raw SQL (unified_key: {unified_key_metadata}).")


def process_file(file_path):
    """
    Process a single .ars file.

    Returns:
        tuple: (success: bool, error_message: str or None)
    """
    try:
        # Step 1: Extract metadata into a dictionary
        metadata_dict, result_id = extract_metadata(file_path)

        if metadata_dict is None:
            return False, "Invalid metadata - Result ID is 0 or missing"

        # Step 2: Normalize sample names (prefix, suffix, etc.)
        metadata_dict = normalize_sample_names(metadata_dict)

        # Step 3: Convert the dictionary to a DataFrame
        metadata_df = convert_dict_to_df(metadata_dict)

        if metadata_df is not None:
            # Step 4: Insert the metadata DataFrame into the DB
            insert_metadata(metadata_dict, use_orm=True)

            # Step 5: Update column logbook if column info is present
            column_serial = metadata_dict.get("Column Serial Number")
            column_name = metadata_dict.get("Column Name")
            date_acquired = metadata_dict.get("Date Acquired")
            if column_serial and date_acquired:
                update_column_logbook(column_serial, column_name, date_acquired)

            return True, None
        else:
            return False, "Failed to convert metadata to DataFrame"

    except KeyError as e:
        return False, f"Missing required field: {e}"
    except ValueError as e:
        return False, f"Invalid data format: {e}"
    except Exception as e:
        return False, f"Unexpected error: {type(e).__name__}: {e}"


def process_files(directory, reported_folder, error_folder=None):
    """
    Process all .ars files in directory.

    Args:
        directory: Directory containing files to process
        reported_folder: Folder to move successfully processed files
        error_folder: Folder to move files that failed to process (optional)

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

    # Get the list of .ars files
    files = [f for f in os.listdir(directory) if f.endswith(".ars")]

    if len(files) == 0:
        print("No .ars files found to process")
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

    print(f"Found {len(files)} .ars files to process")

    # Wrap the files in a tqdm progress bar
    for filename in tqdm(files, desc="Processing Files", unit="file"):
        file_path = os.path.join(directory, filename)

        try:
            # Step 1: Process the file (metadata extraction and insertion)
            success, error_msg = process_file(file_path)

            if not success:
                raise Exception(f"Metadata processing failed: {error_msg}")

            # Step 2: Extract and insert peak results
            metadata_dict, result_id = extract_metadata(file_path)

            if metadata_dict is None or result_id == 0:
                raise Exception("Invalid metadata or result_id after processing")

            system_name = metadata_dict.get('System Name')
            if not system_name:
                raise Exception("Missing System Name in metadata")

            peak_results_df = extract_peak_results(file_path, result_id, system_name)

            if peak_results_df is not None and len(peak_results_df) > 0:
                insert_peak_results(peak_results_df, use_orm=True)
                print(f"✅ {filename}: Successfully processed ({len(peak_results_df)} peaks)")
            else:
                print(f"✅ {filename}: Successfully processed (no peak results)")

            successful_files.append(filename)

            # Move to reported folder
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
        error_log_path = os.path.join(error_folder, f"import_errors_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
        try:
            with open(error_log_path, 'w') as f:
                f.write(f"SEC Import Error Log - {datetime.now().isoformat()}\n")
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
    print("IMPORT SUMMARY")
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
