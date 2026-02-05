"""
Octet Database Importer

Imports consolidated Excel file into Django database
Populates all Octet models in correct order

Usage:
    python import_to_database.py <consolidated_excel_file.xlsx>

Or as Django management command:
    python manage.py import_octet_data <consolidated_excel_file.xlsx>
"""

import os
import sys
import django
import pandas as pd
from pathlib import Path
from datetime import datetime

# Setup Django environment
# Adjust this path based on where you run the script from
project_path = Path(__file__).resolve().parent.parent.parent.parent
sys.path.append(str(project_path))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

# Import models after Django setup
from plotly_integration.models import (
    OctetExperiment,
    OctetSensorData,
    OctetStepData,
    OctetTimeSeriesData,
    OctetSensorLayout,
    OctetSampleLayout,
    OctetStepSequence,
)


class OctetDataImporter:
    """
    Imports consolidated Octet Excel file into database
    """

    def __init__(self, excel_path, user_name='system'):
        self.excel_path = Path(excel_path)
        self.user_name = user_name
        self.experiment = None
        self.sensor_map = {}  # Maps sensor_location -> OctetSensorData object
        self.step_map = {}    # Maps (sensor_location, step_number) -> OctetStepData object

        if not self.excel_path.exists():
            raise FileNotFoundError(f"Excel file not found: {excel_path}")

        print(f"\n{'='*70}")
        print(f"OCTET DATA IMPORTER")
        print(f"{'='*70}")
        print(f"File: {self.excel_path.name}")
        print(f"User: {self.user_name}")
        print(f"{'='*70}\n")

    def import_all(self):
        """
        Main import function - imports all sheets in order
        """
        try:
            # Step 1: Import experiment metadata
            print("Step 1: Importing Experiment Metadata...")
            self.import_experiment_metadata()
            print(f"   [OK] Created experiment: {self.experiment.experiment_name}\n")

            # Step 2: Import sensor layout
            print("Step 2: Importing Sensor Layout...")
            sensor_count = self.import_sensor_layout()
            print(f"   [OK] Imported {sensor_count} sensor layout entries\n")

            # Step 3: Import sample layout
            print("Step 3: Importing Sample Layout...")
            sample_count = self.import_sample_layout()
            print(f"   [OK] Imported {sample_count} sample layout entries\n")

            # Step 4: Import step sequence
            print("Step 4: Importing Step Sequence...")
            step_seq_count = self.import_step_sequence()
            print(f"   [OK] Imported {step_seq_count} step sequence entries\n")

            # Step 5: Import sensor data (results table)
            print("Step 5: Importing Sensor Data (Results Table)...")
            sensor_data_count = self.import_sensor_data()
            print(f"   [OK] Imported {sensor_data_count} sensors\n")

            # Step 6: Import step data
            print("Step 6: Importing Step Data...")
            step_data_count = self.import_step_data()
            print(f"   [OK] Imported {step_data_count} step records\n")

            # Step 7: Import time series (this will take longest)
            print("Step 7: Importing Time Series Data (this may take a minute)...")
            time_series_count = self.import_time_series_data()
            print(f"   [OK] Imported {time_series_count:,} time series data points\n")

            # Success summary
            print(f"\n{'='*70}")
            print(f"[SUCCESS] IMPORT COMPLETE")
            print(f"{'='*70}")
            print(f"Experiment ID: {self.experiment.id}")
            print(f"Run ID: {self.experiment.run_id}")
            print(f"Sensors: {sensor_data_count}")
            print(f"Steps: {step_data_count}")
            print(f"Time Series Points: {time_series_count:,}")
            print(f"{'='*70}\n")

            return self.experiment

        except Exception as e:
            print(f"\n[ERROR] Import failed: {e}")
            import traceback
            traceback.print_exc()

            # Cleanup: delete experiment if import failed
            if self.experiment:
                print(f"\nCleaning up: Deleting experiment {self.experiment.id}...")
                self.experiment.delete()
                print("   [OK] Cleanup complete")

            raise

    def import_experiment_metadata(self):
        """
        Import from 'Experiment Metadata' sheet
        Creates OctetExperiment record
        """
        df = pd.read_excel(self.excel_path, sheet_name='Experiment Metadata')

        if len(df) == 0:
            raise ValueError("Experiment Metadata sheet is empty")

        # Get first row (should only be one row)
        row = df.iloc[0]

        # Parse datetime if present
        start_datetime = None
        if pd.notna(row.get('start_datetime')):
            try:
                start_datetime = pd.to_datetime(row['start_datetime'])
            except:
                pass

        # Check if experiment already exists
        run_id = str(row['run_id'])
        existing = OctetExperiment.objects.filter(run_id=run_id).first()

        if existing:
            response = input(f"\n   WARNING: Experiment with run_id '{run_id}' already exists (ID: {existing.id}).\n   Overwrite? (y/n): ")
            if response.lower() != 'y':
                print("   Import cancelled by user.")
                sys.exit(0)
            print(f"   Deleting existing experiment {existing.id}...")
            existing.delete()
            print("   [OK] Deleted existing experiment")

        # Create experiment
        self.experiment = OctetExperiment.objects.create(
            run_id=run_id,
            experiment_name=str(row['experiment_name']),
            experiment_type=str(row.get('experiment_type', '')),
            experiment_subtype=str(row.get('experiment_subtype', '')),
            description=str(row.get('description', '')),
            experiment_datetime=str(row.get('experiment_datetime', '')),
            start_datetime=start_datetime,
            machine_name=str(row.get('machine_name', '')),
            instrument_type=str(row.get('instrument_type', '')),
            instrument_serial=str(row.get('instrument_serial', '')),
            temperature=float(row['temperature']) if pd.notna(row.get('temperature')) else None,
            cycle_time_ms=int(row['cycle_time_ms']) if pd.notna(row.get('cycle_time_ms')) else None,
            flow_rate_units=str(row.get('flow_rate_units', 'RPM')),
            concentration_units=str(row.get('concentration_units', 'µg/ml')),
            molar_conc_units=str(row.get('molar_conc_units', 'nM')),
            user_name=str(row.get('user_name', '')),
            method_template=str(row.get('method_template', '')),
            consolidated_file_path=str(self.excel_path),
            imported_by=self.user_name,
        )

    def import_sensor_layout(self):
        """
        Import from 'Sensor Layout' sheet
        Creates OctetSensorLayout records
        """
        df = pd.read_excel(self.excel_path, sheet_name='Sensor Layout')

        layouts = []
        for _, row in df.iterrows():
            layouts.append(OctetSensorLayout(
                experiment=self.experiment,
                sensor_location=str(row['sensor_location']),
                sensor_state=int(row.get('sensor_state', 0)),
                sensor_type=str(row.get('sensor_type', '')),
                sensor_lot=str(row.get('sensor_lot', '')),
                sensor_info=str(row.get('sensor_info', '')),
            ))

        # Bulk create for performance
        OctetSensorLayout.objects.bulk_create(layouts, batch_size=100)
        return len(layouts)

    def import_sample_layout(self):
        """
        Import from 'Sample Layout' sheet
        Creates OctetSampleLayout records
        """
        df = pd.read_excel(self.excel_path, sheet_name='Sample Layout')

        layouts = []
        for _, row in df.iterrows():
            layouts.append(OctetSampleLayout(
                experiment=self.experiment,
                sample_location=str(row['sample_location']),
                sample_type=str(row.get('sample_type', '')),
                sample_state=int(row.get('sample_state', 0)),
                sample_id=str(row.get('sample_id', '')),
                sample_group=str(row.get('sample_group', '')),
                sample_conc=float(row['sample_conc']) if pd.notna(row.get('sample_conc')) else None,
                sample_info=str(row.get('sample_info', '')),
            ))

        OctetSampleLayout.objects.bulk_create(layouts, batch_size=100)
        return len(layouts)

    def import_step_sequence(self):
        """
        Import from 'Step Sequence' sheet
        Creates OctetStepSequence records
        """
        df = pd.read_excel(self.excel_path, sheet_name='Step Sequence')

        sequences = []
        for idx, row in df.iterrows():
            sequences.append(OctetStepSequence(
                experiment=self.experiment,
                step_name=str(row['step_name']),
                step_order=idx + 1,  # Use DataFrame index as order
                assay_time=float(row.get('assay_time', 0)),
                flow_rate=int(row.get('flow_rate', 0)),
                step_type=int(row.get('step_type', 0)),
            ))

        OctetStepSequence.objects.bulk_create(sequences, batch_size=100)
        return len(sequences)

    def import_sensor_data(self):
        """
        Import from 'Results Table' sheet
        Creates OctetSensorData records
        """
        df = pd.read_excel(self.excel_path, sheet_name='Results Table')

        sensors = []
        for _, row in df.iterrows():
            sensor = OctetSensorData(
                experiment=self.experiment,
                sensor_location=str(row['sensor_location']),
                sensor_type=str(row.get('sensor_type', '')),
                sample_id=str(row.get('sample_id', '')),
                loading_sample_id=str(row.get('loading_sample_id', '')),
                baseline_location=str(row.get('baseline_location', '')),
                loading_location=str(row.get('loading_location', '')),
                association_location=str(row.get('association_location', '')),
                concentration=float(row['concentration']) if pd.notna(row.get('concentration')) else None,
                concentration_units=str(row.get('concentration_units', '')),
                response=float(row['response']) if pd.notna(row.get('response')) else None,
                selected=str(row.get('selected', 'x')),
                include=str(row.get('include', 'x')),
                cycle=int(row.get('cycle', 1)),
            )
            sensors.append(sensor)

        # Bulk create sensors
        OctetSensorData.objects.bulk_create(sensors, batch_size=100)

        # Build sensor map for later use
        for sensor in OctetSensorData.objects.filter(experiment=self.experiment):
            self.sensor_map[sensor.sensor_location] = sensor

        return len(sensors)

    def import_step_data(self):
        """
        Import from 'Step Summary' sheet
        Creates OctetStepData records
        """
        df = pd.read_excel(self.excel_path, sheet_name='Step Summary')

        steps = []
        for _, row in df.iterrows():
            sensor_location = str(row['sensor_location'])
            sensor = self.sensor_map.get(sensor_location)

            if not sensor:
                print(f"   WARNING: Sensor {sensor_location} not found, skipping step")
                continue

            step = OctetStepData(
                sensor=sensor,
                step_number=int(row['step_number']),
                step_name=str(row.get('step_name', '')),
                step_type=str(row.get('step_type', '')),
                step_status=str(row.get('step_status', 'OK')),
                sample_location=str(row.get('sample_location', '')),
                sample_id=str(row.get('sample_id', '')),
                sample_group=str(row.get('sample_group', '')),
                sample_row=str(row.get('sample_row', '')),
                well_type=str(row.get('well_type', '')),
                concentration=str(row.get('concentration', '')),
                concentration_units=str(row.get('concentration_units', '')),
                start_time=float(row['start_time']) if pd.notna(row.get('start_time')) else None,
                assay_time=float(row['assay_time']) if pd.notna(row.get('assay_time')) else None,
                actual_time=float(row['actual_time']) if pd.notna(row.get('actual_time')) else None,
                temperature=float(row['temperature']) if pd.notna(row.get('temperature')) else None,
                flow_rate=int(row['flow_rate']) if pd.notna(row.get('flow_rate')) else None,
                data_points=int(row['data_points']) if pd.notna(row.get('data_points')) else None,
                mean_response=float(row['mean_response']) if pd.notna(row.get('mean_response')) else None,
                final_response=float(row['final_response']) if pd.notna(row.get('final_response')) else None,
            )
            steps.append(step)

        # Bulk create steps
        OctetStepData.objects.bulk_create(steps, batch_size=1000)

        # Build step map for later use
        for step in OctetStepData.objects.filter(sensor__experiment=self.experiment):
            key = (step.sensor.sensor_location, step.step_number)
            self.step_map[key] = step

        return len(steps)

    def import_time_series_data(self):
        """
        Import from 'Time Series Data' sheet
        Creates OctetTimeSeriesData records

        This is the largest import (51,200 rows in your example)
        Uses bulk_create with batching for performance
        """
        df = pd.read_excel(self.excel_path, sheet_name='Time Series Data')

        time_series = []
        batch_size = 5000
        total_created = 0

        print(f"   Processing {len(df):,} time series points in batches of {batch_size}...")

        for idx, row in df.iterrows():
            sensor_location = str(row['sensor_location'])
            step_number = int(row['step_number'])

            key = (sensor_location, step_number)
            step = self.step_map.get(key)

            if not step:
                # Silently skip - don't spam warnings for each point
                continue

            time_series.append(OctetTimeSeriesData(
                step=step,
                time=float(row['time']),
                response=float(row['response']),
            ))

            # Bulk create in batches
            if len(time_series) >= batch_size:
                OctetTimeSeriesData.objects.bulk_create(time_series, batch_size=batch_size)
                total_created += len(time_series)
                print(f"   ... {total_created:,} points imported", end='\r')
                time_series = []

        # Create remaining
        if time_series:
            OctetTimeSeriesData.objects.bulk_create(time_series, batch_size=batch_size)
            total_created += len(time_series)

        print(f"   ... {total_created:,} points imported [COMPLETE]")
        return total_created


def main():
    """
    Command-line interface
    """
    if len(sys.argv) < 2:
        print("Usage: python import_to_database.py <consolidated_excel_file.xlsx>")
        print("\nExample:")
        print("  python import_to_database.py 'data/20250917_PE_P5216_CONSOLIDATED.xlsx'")
        sys.exit(1)

    excel_path = sys.argv[1]
    user_name = sys.argv[2] if len(sys.argv) > 2 else 'system'

    try:
        importer = OctetDataImporter(excel_path, user_name=user_name)
        experiment = importer.import_all()

        print(f"\nTo view this experiment in Django admin:")
        print(f"  http://localhost:8000/admin/plotly_integration/octetexperiment/{experiment.id}/")
        print()

    except Exception as e:
        print(f"\n[FATAL ERROR] {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
