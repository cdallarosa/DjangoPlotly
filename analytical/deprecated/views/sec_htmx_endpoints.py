"""
DEPRECATED HTMX Endpoints for SEC App
Moved to deprecated folder on 2025-11-15

These functions were used for server-side rendering with HTMX
but have been replaced by JSON API endpoints with client-side rendering.

DO NOT USE - Kept for reference only
"""

from django.shortcuts import render
from django.views.decorators.http import require_POST
import logging

from analytical.utils.sec_plotting import (
    analyze_samples,
    create_sec_plot,
    fetch_sample_metadata,
)
from analytical.models import EmpowerReport


logger = logging.getLogger(__name__)


@require_POST
def update_plot(request):
    """
    DEPRECATED - HTMX endpoint: Update SEC plot based on user settings
    Returns HTML fragment with Plotly.js chart

    REPLACED BY: Client-side rendering with sec_loader.js
    """
    try:
        # Get form data
        report_id = request.POST.get('report_id')

        if not report_id:
            return render(request, 'analytical/sec/partials/error.html', {
                'error_message': 'No report ID provided'
            })

        # Get plot settings
        show_uv280 = request.POST.get('channel_uv280') == '1'
        show_uv260 = request.POST.get('channel_uv260') == '1'
        show_pressure = request.POST.get('channel_pressure') == '1'

        # Peak detection settings
        peak_mode = request.POST.get('peak_mode', 'height')
        main_peak_rt = float(request.POST.get('main_peak_rt', 10.5))
        low_mw_cutoff = float(request.POST.get('low_mw_cutoff', 12))
        use_std_curve = request.POST.get('use_std_curve') == '1'

        # Load report
        report = EmpowerReport.objects.filter(report_id=report_id, report_type='SEC').first()
        if not report:
            return render(request, 'analytical/sec/partials/error.html', {
                'error_message': f'Report {report_id} not found'
            })

        # Extract unified keys from sample_data
        sample_data = report.sample_data or []
        unified_keys = [sample.get('unified_key_metadata') for sample in sample_data if sample.get('unified_key_metadata')]

        if not unified_keys:
            return render(request, 'analytical/sec/partials/error.html', {
                'error_message': 'No samples found in report'
            })

        # Limit to first 10 samples for performance
        unified_keys = unified_keys[:10]

        # Analyze samples
        logger.info(f"Analyzing {len(unified_keys)} samples with unified keys")
        analysis_data = analyze_samples(
            unified_keys=unified_keys,
            peak_mode=peak_mode,
            main_peak_rt=main_peak_rt,
            low_mw_cutoff=low_mw_cutoff,
            use_std_curve=use_std_curve
        )

        # Log data fetching results
        logger.info(f"Time series fetched: {len(analysis_data['time_series'])} samples")
        for rid, df in analysis_data['time_series'].items():
            logger.info(f"  Sample {rid}: {len(df)} data points")
        logger.info(f"Metadata fetched: {len(analysis_data['metadata'])} samples")
        logger.info(f"Analysis results: {len(analysis_data['analysis_results'])} samples")

        # Create plot
        plot_json = create_sec_plot(
            time_series_dict=analysis_data['time_series'],
            metadata_dict=analysis_data['metadata'],
            analysis_results=analysis_data['analysis_results'],
            show_uv280=show_uv280,
            show_uv260=show_uv260,
            show_pressure=show_pressure
        )

        # Render template
        context = {
            'plot_json': plot_json,
            'analysis_results': analysis_data['analysis_results'],
            'sample_count': len(unified_keys)
        }

        return render(request, 'analytical/sec/partials/plot_area.html', context)

    except Exception as e:
        logger.error(f"Error updating plot: {str(e)}", exc_info=True)
        return render(request, 'analytical/sec/partials/error.html', {
            'error_message': f'Error: {str(e)}'
        })


@require_POST
def load_report(request):
    """
    DEPRECATED - HTMX endpoint: Load report and display samples
    Returns HTML fragment with report info

    REPLACED BY: JSON API endpoint list_reports() + sec_report_modal.js
    """
    try:
        report_id = request.POST.get('report_id')

        if not report_id:
            return render(request, 'analytical/sec/partials/report_info.html', {
                'error': 'Please enter a report ID'
            })

        # Load report
        report = EmpowerReport.objects.filter(report_id=report_id, report_type='SEC').first()

        if not report:
            return render(request, 'analytical/sec/partials/report_info.html', {
                'error': f'Report {report_id} not found in database'
            })

        # Extract unified keys from sample_data
        sample_data = report.sample_data or []
        unified_keys = [sample.get('unified_key_metadata') for sample in sample_data if sample.get('unified_key_metadata')]

        if not unified_keys:
            return render(request, 'analytical/sec/partials/report_info.html', {
                'error': 'No samples found in this report'
            })

        # Fetch sample metadata
        metadata_result = fetch_sample_metadata(unified_keys[:10])  # Limit to 10 for display
        metadata_dict = metadata_result['by_result_id']

        # Convert to list for template
        samples = [
            {'sample_name': meta.get('sample_name', f'Sample {meta.get("result_id")}')}
            for _, meta in metadata_dict.items()
        ]

        context = {
            'report': report,
            'sample_count': len(unified_keys),
            'samples': samples
        }

        return render(request, 'analytical/sec/partials/report_info.html', context)

    except Exception as e:
        logger.error(f"Error loading report: {str(e)}", exc_info=True)
        return render(request, 'analytical/sec/partials/report_info.html', {
            'error': f'Error: {str(e)}'
        })
