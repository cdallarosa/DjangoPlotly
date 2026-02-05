from django.core.management.base import BaseCommand
from dashboard.models import NavigationSection, NavigationItem


class Command(BaseCommand):
    help = 'Populate navigation sections and items for the dashboard'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Populating navigation data...'))

        # Clear existing data (optional - comment out if you want to preserve existing data)
        NavigationItem.objects.all().delete()
        NavigationSection.objects.all().delete()

        # ==========================================
        # ANALYTICAL SECTION
        # ==========================================
        analytical = NavigationSection.objects.create(
            title='Analytical',
            icon='fa-microscope',
            order=1,
            is_collapsible=True,
            is_active=True
        )

        NavigationItem.objects.create(
            section=analytical,
            name='SEC Analysis',
            url='/analytical/sec/',
            icon='fa-chart-line',
            order=1,
            is_active=True,
            description='Size Exclusion Chromatography analysis tool'
        )

        # You can add more analytical items here as they become available
        # NavigationItem.objects.create(
        #     section=analytical,
        #     name='CE-SDS',
        #     url='/analytical/ce-sds/',
        #     icon='fa-chart-area',
        #     order=2,
        #     is_active=True,
        #     description='Capillary Electrophoresis SDS analysis'
        # )

        # ==========================================
        # DEVELOPMENT SECTION
        # ==========================================
        development = NavigationSection.objects.create(
            title='Development',
            icon='fa-flask',
            order=2,
            is_collapsible=True,
            is_active=True
        )

        NavigationItem.objects.create(
            section=development,
            name='Image Arrangement',
            url='/development/image-arrangement/',
            icon='fa-images',
            order=1,
            is_active=True,
            description='Create and arrange image layouts'
        )

        NavigationItem.objects.create(
            section=development,
            name='Table Comparison',
            url='/development/table-comparison/',
            icon='fa-table',
            order=2,
            is_active=True,
            description='Compare data in table format'
        )

        # ==========================================
        # USP (UPSTREAM PROCESSING) SECTION
        # ==========================================
        usp_section = NavigationSection.objects.create(
            title='USP',
            icon='fa-flask',
            order=3,
            is_collapsible=False,
            url='/usp/',
            is_active=True
        )

        # ==========================================
        # PROCESS DEVELOPMENT SECTION
        # ==========================================
        pd_section = NavigationSection.objects.create(
            title='Process Development',
            icon='fa-chart-line',
            order=4,
            is_collapsible=False,
            url='/pd-dashboard/',
            is_active=True
        )

        # No items for PD section since it's a direct link

        # ==========================================
        # ADMIN SECTION (Direct link)
        # ==========================================
        admin_section = NavigationSection.objects.create(
            title='Admin',
            icon='fa-cog',
            order=5,
            is_collapsible=False,
            url='/admin/',
            is_active=True
        )

        self.stdout.write(self.style.SUCCESS('Successfully populated navigation data!'))
        self.stdout.write(self.style.SUCCESS(f'Created {NavigationSection.objects.count()} sections'))
        self.stdout.write(self.style.SUCCESS(f'Created {NavigationItem.objects.count()} items'))
