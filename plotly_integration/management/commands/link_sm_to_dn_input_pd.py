"""
Django management command to auto-link Source Material resulting PD samples to DN input PD samples.

This script will:
1. Find all DNs that have a source_material with a resulting_sample
2. Set the DN's input_pd_sample to the source_material's resulting_sample
3. Report how many DNs were updated

Usage:
    python manage.py link_sm_to_dn_input_pd
    python manage.py link_sm_to_dn_input_pd --dry-run  # Preview changes without saving
"""
from django.core.management.base import BaseCommand
from plotly_integration.models import LimsDnAssignment


class Command(BaseCommand):
    help = 'Auto-link Source Material resulting PD samples to DN input PD samples'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview changes without saving to database',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']

        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be saved'))

        # Get all DNs that have a source_material with a resulting_sample
        dns_with_sm = LimsDnAssignment.objects.select_related(
            'source_material',
            'source_material__resulting_sample',
            'input_pd_sample'
        ).filter(
            source_material__isnull=False,
            source_material__resulting_sample__isnull=False
        )

        total_dns = dns_with_sm.count()
        self.stdout.write(f'\nFound {total_dns} DN(s) with Source Material that has a resulting PD sample')

        if total_dns == 0:
            self.stdout.write(self.style.WARNING('No DNs to update'))
            return

        updated_count = 0
        skipped_count = 0
        already_linked_count = 0

        for dn in dns_with_sm:
            sm_resulting_pd = dn.source_material.resulting_sample
            current_input_pd = dn.input_pd_sample

            # Check if already correctly linked
            if current_input_pd and current_input_pd.sample_id == sm_resulting_pd.sample_id:
                already_linked_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'  DN{dn.dn}: Already linked to {sm_resulting_pd.sample_id}')
                )
                continue

            # Check if DN already has a different input_pd_sample
            if current_input_pd:
                self.stdout.write(
                    self.style.WARNING(
                        f'  DN{dn.dn}: Has existing input {current_input_pd.sample_id}, '
                        f'will update to {sm_resulting_pd.sample_id}'
                    )
                )
            else:
                self.stdout.write(
                    f'  DN{dn.dn}: No input PD set, linking to {sm_resulting_pd.sample_id}'
                )

            if not dry_run:
                dn.input_pd_sample = sm_resulting_pd
                dn.save()
                updated_count += 1
            else:
                updated_count += 1

        # Summary
        self.stdout.write('\n' + '='*60)
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN SUMMARY:'))
            self.stdout.write(f'  Would update: {updated_count} DN(s)')
            self.stdout.write(f'  Already linked: {already_linked_count} DN(s)')
            self.stdout.write(f'  Total processed: {total_dns} DN(s)')
            self.stdout.write('\nRun without --dry-run to apply changes')
        else:
            self.stdout.write(self.style.SUCCESS('UPDATE COMPLETE:'))
            self.stdout.write(self.style.SUCCESS(f'  Updated: {updated_count} DN(s)'))
            self.stdout.write(f'  Already linked: {already_linked_count} DN(s)')
            self.stdout.write(f'  Total processed: {total_dns} DN(s)')
