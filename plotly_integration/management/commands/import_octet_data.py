"""
Django Management Command for Octet Data Import

Usage:
    python manage.py import_octet_data <excel_file> [--user USERNAME] [--group GROUP] [--assay-type TYPE]

Example:
    python manage.py import_octet_data "path/to/experiment_CONSOLIDATED.xlsx" --user admin --auto-detect
    python manage.py import_octet_data "path/to/experiment_CONSOLIDATED.xlsx" --user admin --group PD --assay-type "Binding Kinetics"
    python manage.py import_octet_data "path/to/experiment_CONSOLIDATED.xlsx" --user admin --auto-detect --move-to-imported
"""

from django.core.management.base import BaseCommand, CommandError
from pathlib import Path
import pandas as pd
import shutil
from datetime import datetime

from plotly_integration.models import (
    OctetExperiment,
    OctetSensorData,
    OctetStepData,
    OctetTimeSeriesData,
    OctetSensorLayout,
    OctetSampleLayout,
    OctetStepSequence,
)


class Command(BaseCommand):
    help = 'Import Octet consolidated Excel file into database'

    def add_arguments(self, parser):
        parser.add_argument(
            'excel_file',
            type=str,
            help='Path to consolidated Excel file'
        )
        parser.add_argument(
            '--user',
            type=str,
            default='system',
            help='Username of person importing data'
        )
        parser.add_argument(
            '--overwrite',
            action='store_true',
            help='Automatically overwrite existing experiment without prompting'
        )
        parser.add_argument(
            '--group',
            type=str,
            choices=['PD', 'PE', 'CLD', 'IO'],
            help='Manually specify group (overrides auto-detect)'
        )
        parser.add_argument(
            '--assay-type',
            type=str,
            choices=['Asymmetric', 'Binding Kinetics', 'HCP', 'Octet Titer'],
            help='Manually specify assay type (overrides auto-detect)'
        )
        parser.add_argument(
            '--auto-detect',
            action='store_true',
            help='Auto-detect group and assay type from Excel metadata (default behavior)'
        )
        parser.add_argument(
            '--move-to-imported',
            action='store_true',
            help='Move source folder from Imports to Imported after successful import'
        )

    def handle(self, *args, **options):
        excel_path = Path(options['excel_file'])
        user_name = options['user']
        auto_overwrite = options['overwrite']
        manual_group = options.get('group')
        manual_assay_type = options.get('assay_type')
        auto_detect = options.get('auto_detect', True)  # Default to auto-detect
        move_to_imported = options.get('move_to_imported', False)

        if not excel_path.exists():
            raise CommandError(f"File not found: {excel_path}")

        self.stdout.write(f"\n{'='*70}")
        self.stdout.write(self.style.SUCCESS('OCTET DATA IMPORTER'))
        self.stdout.write(f"{'='*70}")
        self.stdout.write(f"File: {excel_path.name}")
        self.stdout.write(f"User: {user_name}")
        if manual_group:
            self.stdout.write(f"Group (manual): {manual_group}")
        if manual_assay_type:
            self.stdout.write(f"Assay Type (manual): {manual_assay_type}")
        if auto_detect and not manual_group and not manual_assay_type:
            self.stdout.write("Mode: Auto-detect from Excel metadata")
        if move_to_imported:
            self.stdout.write("Post-import: Move folder to Imported directory")
        self.stdout.write(f"{'='*70}\n")

        try:
            # Import experiment metadata first
            self.stdout.write("Step 1: Importing Experiment Metadata...")
            experiment = self.import_experiment_metadata(
                excel_path, user_name, auto_overwrite, manual_group, manual_assay_type
            )
            self.stdout.write(self.style.SUCCESS(f"   [OK] Created experiment: {experiment.experiment_name}"))

            # Import sensor layout
            self.stdout.write("Step 2: Importing Sensor Layout...")
            sensor_count = self.import_sensor_layout(excel_path, experiment)
            self.stdout.write(self.style.SUCCESS(f"   [OK] Imported {sensor_count} sensor layout entries\n"))

            # Import sample layout
            self.stdout.write("Step 3: Importing Sample Layout...")
            sample_count = self.import_sample_layout(excel_path, experiment)
            self.stdout.write(self.style.SUCCESS(f"   [OK] Imported {sample_count} sample layout entries\n"))

            # Import step sequence
            self.stdout.write("Step 4: Importing Step Sequence...")
            step_seq_count = self.import_step_sequence(excel_path, experiment)
            self.stdout.write(self.style.SUCCESS(f"   [OK] Imported {step_seq_count} step sequence entries\n"))

            # Import sensor data
            self.stdout.write("Step 5: Importing Sensor Data (Results Table)...")
            sensor_data_count, sensor_map = self.import_sensor_data(excel_path, experiment)
            self.stdout.write(self.style.SUCCESS(f"   [OK] Imported {sensor_data_count} sensors\n"))

            # Import step data
            self.stdout.write("Step 6: Importing Step Data...")
            step_data_count, step_map = self.import_step_data(excel_path, sensor_map)
            self.stdout.write(self.style.SUCCESS(f"   [OK] Imported {step_data_count} step records\n"))

            # Import time series
            self.stdout.write("Step 7: Importing Time Series Data (this may take a minute)...")
            time_series_count = self.import_time_series_data(excel_path, experiment, step_map)
            self.stdout.write(self.style.SUCCESS(f"   [OK] Imported {time_series_count:,} time series data points\n"))

            # Success summary
            self.stdout.write(f"\n{'='*70}")
            self.stdout.write(self.style.SUCCESS('[SUCCESS] IMPORT COMPLETE'))
            self.stdout.write(f"{'='*70}")
            self.stdout.write(f"Experiment ID: {experiment.id}")
            self.stdout.write(f"Run ID: {experiment.run_id}")
            self.stdout.write(f"Group: {experiment.group}")
            self.stdout.write(f"Assay Type: {experiment.assay_type}")
            self.stdout.write(f"Sensors: {sensor_data_count}")
            self.stdout.write(f"Steps: {step_data_count}")
            self.stdout.write(f"Time Series Points: {time_series_count:,}")
            self.stdout.write(f"{'='*70}\n")

            # Move folder if requested
            if move_to_imported and experiment.source_folder:
                self.stdout.write("\nStep 8: Moving folder to Imported directory...")
                new_path = self.move_folder_to_imported(experiment)
                if new_path:
                    self.stdout.write(self.style.SUCCESS(f"   [OK] Moved to: {new_path}\n"))
                else:
                    self.stdout.write(self.style.WARNING("   [SKIP] Could not move folder\n"))

            self.stdout.write(self.style.SUCCESS(f"\nExperiment successfully imported with ID: {experiment.id}"))
            self.stdout.write(f"View in admin: http://localhost:8000/admin/plotly_integration/octetexperiment/{experiment.id}/\n")

        except Exception as e:
            raise CommandError(f"Import failed: {e}")

    def import_experiment_metadata(self, excel_path, user_name, auto_overwrite, manual_group=None, manual_assay_type=None):
        """Import from 'Experiment Metadata' sheet"""
        df = pd.read_excel(excel_path, sheet_name='Experiment Metadata')

        if len(df) == 0:
            raise CommandError("Experiment Metadata sheet is empty")

        row = df.iloc[0]

        # Parse datetime
        start_datetime = None
        if pd.notna(row.get('start_datetime')):
            try:
                start_datetime = pd.to_datetime(row['start_datetime'])
            except:
                pass

        # Determine group and assay_type
        # Priority: manual override > Excel metadata > defaults
        group = manual_group if manual_group else str(row.get('group', 'Unknown'))
        assay_type = manual_assay_type if manual_assay_type else str(row.get('assay_type', 'Unknown'))
        source_folder = str(row.get('source_folder', ''))

        self.stdout.write(f"   Group: {group} {'(manual)' if manual_group else '(from Excel)'}")
        self.stdout.write(f"   Assay Type: {assay_type} {'(manual)' if manual_assay_type else '(from Excel)'}")
        if source_folder:
            self.stdout.write(f"   Source Folder: {source_folder}")

        # Check for existing experiment
        run_id = str(row['run_id'])
        existing = OctetExperiment.objects.filter(run_id=run_id).first()

        if existing:
            if not auto_overwrite:
                self.stdout.write(self.style.WARNING(
                    f"\n   WARNING: Experiment with run_id '{run_id}' already exists (ID: {existing.id})."
                ))
                response = input("   Overwrite? (y/n): ")
                if response.lower() != 'y':
                    raise CommandError("Import cancelled by user.")

            self.stdout.write(f"   Deleting existing experiment {existing.id}...")
            existing.delete()
            self.stdout.write(self.style.SUCCESS("   [OK] Deleted existing experiment"))

        # Create experiment
        experiment = OctetExperiment.objects.create(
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
            consolidated_file_path=str(excel_path),
            imported_by=user_name,
            # New fields
            group=group,
            assay_type=assay_type,
            import_status='imported',
            source_folder=source_folder,
            imported_folder='',  # Will be set if folder is moved
        )

        return experiment

    def import_sensor_layout(self, excel_path, experiment):
        """Import from 'Sensor Layout' sheet"""
        df = pd.read_excel(excel_path, sheet_name='Sensor Layout')

        layouts = [
            OctetSensorLayout(
                experiment=experiment,
                sensor_location=str(row['sensor_location']),
                sensor_state=int(row.get('sensor_state', 0)),
                sensor_type=str(row.get('sensor_type', '')),
                sensor_lot=str(row.get('sensor_lot', '')),
                sensor_info=str(row.get('sensor_info', '')),
            )
            for _, row in df.iterrows()
        ]

        OctetSensorLayout.objects.bulk_create(layouts, batch_size=100)
        return len(layouts)

    def import_sample_layout(self, excel_path, experiment):
        """Import from 'Sample Layout' sheet"""
        df = pd.read_excel(excel_path, sheet_name='Sample Layout')

        layouts = [
            OctetSampleLayout(
                experiment=experiment,
                sample_location=str(row['sample_location']),
                sample_type=str(row.get('sample_type', '')),
                sample_state=int(row.get('sample_state', 0)),
                sample_id=str(row.get('sample_id', '')),
                sample_group=str(row.get('sample_group', '')),
                sample_conc=float(row['sample_conc']) if pd.notna(row.get('sample_conc')) else None,
                sample_info=str(row.get('sample_info', '')),
            )
            for _, row in df.iterrows()
        ]

        OctetSampleLayout.objects.bulk_create(layouts, batch_size=100)
        return len(layouts)

    def import_step_sequence(self, excel_path, experiment):
        """Import from 'Step Sequence' sheet"""
        df = pd.read_excel(excel_path, sheet_name='Step Sequence')

        sequences = [
            OctetStepSequence(
                experiment=experiment,
                step_name=str(row['step_name']),
                step_order=idx + 1,
                assay_time=float(row.get('assay_time', 0)),
                flow_rate=int(row.get('flow_rate', 0)),
                step_type=int(row.get('step_type', 0)),
            )
            for idx, row in df.iterrows()
        ]

        OctetStepSequence.objects.bulk_create(sequences, batch_size=100)
        return len(sequences)

    def import_sensor_data(self, excel_path, experiment):
        """Import from 'Results Table' sheet"""
        df = pd.read_excel(excel_path, sheet_name='Results Table')

        sensors = [
            OctetSensorData(
                experiment=experiment,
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
            for _, row in df.iterrows()
        ]

        OctetSensorData.objects.bulk_create(sensors, batch_size=100)

        # Build sensor map
        sensor_map = {
            sensor.sensor_location: sensor
            for sensor in OctetSensorData.objects.filter(experiment=experiment)
        }

        return len(sensors), sensor_map

    def import_step_data(self, excel_path, sensor_map):
        """Import from 'Step Summary' sheet"""
        df = pd.read_excel(excel_path, sheet_name='Step Summary')

        steps = []
        for _, row in df.iterrows():
            sensor_location = str(row['sensor_location'])
            sensor = sensor_map.get(sensor_location)

            if not sensor:
                self.stdout.write(self.style.WARNING(
                    f"   WARNING: Sensor {sensor_location} not found, skipping step"
                ))
                continue

            steps.append(OctetStepData(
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
            ))

        OctetStepData.objects.bulk_create(steps, batch_size=1000)

        # Build step map
        experiment = list(sensor_map.values())[0].experiment
        step_map = {
            (step.sensor.sensor_location, step.step_number): step
            for step in OctetStepData.objects.filter(sensor__experiment=experiment)
        }

        return len(steps), step_map

    def import_time_series_data(self, excel_path, experiment, step_map):
        """Import from 'Time Series Data' sheet with denormalized fields"""
        df = pd.read_excel(excel_path, sheet_name='Time Series Data')

        time_series = []
        batch_size = 5000
        total_created = 0

        # Get run_id from experiment for denormalization
        run_id = experiment.run_id

        self.stdout.write(f"   Processing {len(df):,} time series points in batches of {batch_size}...")

        for idx, row in df.iterrows():
            sensor_location = str(row['sensor_location'])
            step_number = int(row['step_number'])

            key = (sensor_location, step_number)
            step = step_map.get(key)

            if not step:
                continue

            time_series.append(OctetTimeSeriesData(
                step=step,
                # New denormalized fields
                run_id=run_id,
                sensor_location=sensor_location,
                step_number=step_number,
                # Time series data
                time=float(row['time']),
                response=float(row['response']),
            ))

            if len(time_series) >= batch_size:
                OctetTimeSeriesData.objects.bulk_create(time_series, batch_size=batch_size)
                total_created += len(time_series)
                self.stdout.write(f"   ... {total_created:,} points imported", ending='\r')
                time_series = []

        if time_series:
            OctetTimeSeriesData.objects.bulk_create(time_series, batch_size=batch_size)
            total_created += len(time_series)

        self.stdout.write(f"   ... {total_created:,} points imported [COMPLETE]")
        return total_created

    def move_folder_to_imported(self, experiment):
        """
        Move experiment folder from Imports to Imported directory

        Expects structure: S:/Shared/DjangoRawData/Octet/{Group}/Imports/{Assay Type}/{Folder}
        Moves to: S:/Shared/DjangoRawData/Octet/{Group}/Imported/{Assay Type}/{Folder}

        Returns new path if successful, None otherwise
        """
        try:
            source_path = Path(experiment.source_folder)

            if not source_path.exists():
                self.stdout.write(f"   Source folder not found: {source_path}")
                return None

            # Parse the folder structure
            # Expected: .../Octet/{Group}/Imports/{Assay Type}/{Folder}
            parts = source_path.parts

            # Find "Imports" in the path
            if 'Imports' not in parts:
                self.stdout.write("   Source folder not in 'Imports' directory")
                return None

            imports_idx = parts.index('Imports')

            # Build new path with "Imported" instead of "Imports"
            new_parts = list(parts)
            new_parts[imports_idx] = 'Imported'
            new_path = Path(*new_parts)

            # Create parent directory if it doesn't exist
            new_path.parent.mkdir(parents=True, exist_ok=True)

            # Move the folder
            self.stdout.write(f"   Moving: {source_path.name}")
            self.stdout.write(f"      From: {source_path.parent}")
            self.stdout.write(f"        To: {new_path.parent}")

            shutil.move(str(source_path), str(new_path))

            # Update experiment record
            experiment.imported_folder = str(new_path)
            experiment.import_status = 'imported'
            experiment.save(update_fields=['imported_folder', 'import_status'])

            return str(new_path)

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"   Error moving folder: {e}"))
            return None
