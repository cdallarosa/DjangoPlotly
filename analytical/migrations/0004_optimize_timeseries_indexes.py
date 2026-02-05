# Generated migration for optimizing time series query performance
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('analytical', '0003_add_plot_settings_to_empower_report'),
    ]

    operations = [
        # Ensure standalone index on unified_key_timeseries for faster IN queries
        # This complements the existing composite index (unified_key_timeseries, time)
        migrations.AddIndex(
            model_name='empowertimeseriesdata',
            index=models.Index(
                fields=['unified_key_timeseries'],
                name='ets_unified_key_idx'
            ),
        ),

        # Optional: Add index on unified_key_metadata for EmpowerPeakResults
        # This speeds up the peak fetching query
        migrations.AddIndex(
            model_name='empowerpeakresults',
            index=models.Index(
                fields=['unified_key_metadata'],
                name='epr_unified_key_idx'
            ),
        ),
    ]
