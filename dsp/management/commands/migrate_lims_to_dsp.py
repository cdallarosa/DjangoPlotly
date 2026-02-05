"""
Management command to migrate data from LIMS tables to DSP tables
Copies data from lims_dn_assignment to dsp_dn_assignment and
from lims_source_material to dsp_source_material
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from plotly_integration.models import LimsDnAssignment, LimsSourceMaterial, LimsSourceMaterialStep
from dsp.models import DspDnAssignment, DspSourceMaterial, DspSourceMaterialStep


class Command(BaseCommand):
    help = 'Migrate data from LIMS tables to DSP tables'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview the migration without making changes',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']

        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be made'))

        # Count existing records
        lims_dn_count = LimsDnAssignment.objects.count()
        lims_sm_count = LimsSourceMaterial.objects.count()
        lims_sm_step_count = LimsSourceMaterialStep.objects.count()

        dsp_dn_count = DspDnAssignment.objects.count()
        dsp_sm_count = DspSourceMaterial.objects.count()
        dsp_sm_step_count = DspSourceMaterialStep.objects.count()

        self.stdout.write(f'\nCurrent record counts:')
        self.stdout.write(f'  LIMS DN Assignments: {lims_dn_count}')
        self.stdout.write(f'  LIMS Source Materials: {lims_sm_count}')
        self.stdout.write(f'  LIMS Source Material Steps: {lims_sm_step_count}')
        self.stdout.write(f'  DSP DN Assignments: {dsp_dn_count}')
        self.stdout.write(f'  DSP Source Materials: {dsp_sm_count}')
        self.stdout.write(f'  DSP Source Material Steps: {dsp_sm_step_count}')

        if not dry_run:
            with transaction.atomic():
                # Migrate Source Materials first (DN assignments may reference them)
                self.migrate_source_materials()
                self.migrate_source_material_steps()

                # Then migrate DN Assignments
                self.migrate_dn_assignments()

            # Show final counts
            self.stdout.write(f'\n{self.style.SUCCESS("Migration completed successfully!")}')
            self.stdout.write(f'\nFinal record counts:')
            self.stdout.write(f'  DSP DN Assignments: {DspDnAssignment.objects.count()}')
            self.stdout.write(f'  DSP Source Materials: {DspSourceMaterial.objects.count()}')
            self.stdout.write(f'  DSP Source Material Steps: {DspSourceMaterialStep.objects.count()}')

    def migrate_source_materials(self):
        """Copy source materials from LIMS to DSP"""
        self.stdout.write(f'\nMigrating Source Materials...')

        lims_sms = LimsSourceMaterial.objects.all()
        migrated = 0
        skipped = 0

        for lims_sm in lims_sms:
            # Check if already exists
            if DspSourceMaterial.objects.filter(sm_id=lims_sm.sm_id).exists():
                skipped += 1
                continue

            # Create new DSP source material
            dsp_sm = DspSourceMaterial.objects.create(
                sm_id=lims_sm.sm_id,
                project_id=lims_sm.project_id,
                name=lims_sm.name,
                resulting_sample=lims_sm.resulting_sample,
                source_description=lims_sm.source_description,
                source_volume=lims_sm.source_volume,
                final_conductivity=lims_sm.final_conductivity,
                final_pH=lims_sm.final_pH,
                final_concentration=lims_sm.final_concentration,
                final_total_volume=lims_sm.final_total_volume,
                created_by=lims_sm.created_by,
                updated_by=lims_sm.updated_by,
                notes=lims_sm.notes,
            )

            # Copy M2M relationships
            dsp_sm.input_samples.set(lims_sm.samples.all())

            migrated += 1

        self.stdout.write(self.style.SUCCESS(f'  Migrated {migrated} source materials'))
        if skipped > 0:
            self.stdout.write(self.style.WARNING(f'  Skipped {skipped} existing records'))

    def migrate_source_material_steps(self):
        """Copy source material steps from LIMS to DSP"""
        self.stdout.write(f'\nMigrating Source Material Steps...')

        lims_steps = LimsSourceMaterialStep.objects.all()
        migrated = 0
        skipped = 0

        for lims_step in lims_steps:
            # Get corresponding DSP source material
            try:
                dsp_sm = DspSourceMaterial.objects.get(sm_id=lims_step.source_material.sm_id)
            except DspSourceMaterial.DoesNotExist:
                self.stdout.write(
                    self.style.WARNING(f'  Warning: Source material SM-{lims_step.source_material.sm_id} not found in DSP tables')
                )
                skipped += 1
                continue

            # Check if already exists
            if DspSourceMaterialStep.objects.filter(
                source_material=dsp_sm,
                step_number=lims_step.step_number
            ).exists():
                skipped += 1
                continue

            # Create new DSP step
            DspSourceMaterialStep.objects.create(
                source_material=dsp_sm,
                step_number=lims_step.step_number,
                process=lims_step.process,
                notes=lims_step.notes,
            )

            migrated += 1

        self.stdout.write(self.style.SUCCESS(f'  Migrated {migrated} source material steps'))
        if skipped > 0:
            self.stdout.write(self.style.WARNING(f'  Skipped {skipped} existing records'))

    def migrate_dn_assignments(self):
        """Copy DN assignments from LIMS to DSP"""
        self.stdout.write(f'\nMigrating DN Assignments...')

        lims_dns = LimsDnAssignment.objects.all()
        migrated = 0
        skipped = 0

        for lims_dn in lims_dns:
            # Check if already exists
            if DspDnAssignment.objects.filter(dn=lims_dn.dn).exists():
                skipped += 1
                continue

            # Get corresponding DSP source material if it exists
            source_material = None
            if lims_dn.source_material:
                try:
                    source_material = DspSourceMaterial.objects.get(sm_id=lims_dn.source_material.sm_id)
                except DspSourceMaterial.DoesNotExist:
                    pass

            # Create new DSP DN assignment
            DspDnAssignment.objects.create(
                dn=lims_dn.dn,
                project_id=lims_dn.project_id,
                unit_operation=lims_dn.unit_operation,
                study_name=lims_dn.study_name,
                experiment_purpose=lims_dn.experiment_purpose,
                scouting_details=lims_dn.scouting_details,
                notes=lims_dn.notes,
                status=lims_dn.status,
                created_by=lims_dn.created_by,
                assigned_to=lims_dn.assigned_to,
                input_pd_sample=lims_dn.input_pd_sample,
                output_pd_sample=lims_dn.output_pd_sample,
                input_volume=lims_dn.input_volume,
                input_concentration=lims_dn.input_concentration,
                output_volume=lims_dn.output_volume,
                output_concentration=lims_dn.output_concentration,
                load_volume=lims_dn.load_volume,
                source_material=source_material,
            )

            migrated += 1

        self.stdout.write(self.style.SUCCESS(f'  Migrated {migrated} DN assignments'))
        if skipped > 0:
            self.stdout.write(self.style.WARNING(f'  Skipped {skipped} existing records'))
