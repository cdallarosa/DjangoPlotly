"""
SEC (Size Exclusion Chromatography) Views
Django views for SEC visualization app (HTMX + Plotly.js)
"""

from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST, require_GET, require_http_methods
from django.views.decorators.csrf import csrf_exempt
import json
import logging
import time

from ..utils.sec_plotting import (
    format_results_for_table,
    fetch_sample_metadata,
    fetch_time_series_data,
    fetch_peak_results
)
from plotly_integration.models import Report, SampleMetadata
from analytical.models import EmpowerReport

logger = logging.getLogger(__name__)


def index(request):
    """Main SEC app page"""
    from dashboard.models import NavigationSection

    # Get report_id from query parameter
    report_id = request.GET.get('report_id', None)

    context = {
        'app_title': 'SEC Chromatography Visualization',
        'initial_report_id': report_id  # Pass report_id to template
    }

    # Check if request is from HTMX (sidebar navigation)
    if request.headers.get('HX-Request'):
        # Return just the content (for dashboard navigation)
        return render(request, 'analytical/sec/content.html', context)
    else:
        # Return dashboard wrapper with sidebar (for direct access or bookmarks)
        # Add navigation data for sidebar
        context['navigation_sections'] = NavigationSection.objects.filter(is_active=True).prefetch_related('items')
        return render(request, 'analytical/sec/wrapper.html', context)


# ============================================================================
# NEW: Fast JSON API Endpoints (Client-Side Analysis Architecture)
# ============================================================================


@require_POST
def save_settings(request):
    """
    JSON API: Save current settings to session
    """
    try:
        data = json.loads(request.body)

        # Save to session
        request.session['sec_settings'] = {
            'peakMode': data.get('peakMode', 'height'),
            'mainPeakRt': data.get('mainPeakRt', 10.5),
            'lowMwCutoff': data.get('lowMwCutoff', 12),
            'useStdCurve': data.get('useStdCurve', False),
            'showShading': data.get('showShading', True)
        }

        return JsonResponse({'status': 'success', 'message': 'Settings saved'})

    except Exception as e:
        logger.error(f"Error saving settings: {str(e)}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)


@require_POST
def export_excel(request, report_id):
    """
    JSON API: Export results to Excel
    """
    try:
        import io
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill

        # Parse settings
        data = json.loads(request.body)
        peak_mode = data.get('peakMode', 'height')
        main_peak_rt = float(data.get('mainPeakRt', 10.5))
        low_mw_cutoff = float(data.get('lowMwCutoff', 12))

        # Load and analyze data
        report = EmpowerReport.objects.filter(report_id=report_id, report_type='SEC').first()
        if not report:
            return JsonResponse({'error': 'Report not found'}, status=404)

        # Extract unified keys
        sample_data = report.sample_data or []
        unified_keys = [sample.get('unified_key_metadata') for sample in sample_data if
                        sample.get('unified_key_metadata')][:10]

        from ..utils.sec_plotting import analyze_samples, format_results_for_table

        analysis_data = analyze_samples(
            unified_keys=unified_keys,
            peak_mode=peak_mode,
            main_peak_rt=main_peak_rt,
            low_mw_cutoff=low_mw_cutoff
        )

        table_data = format_results_for_table(
            analysis_results=analysis_data['analysis_results'],
            metadata_dict=analysis_data['metadata']
        )

        # Create Excel workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "SEC Results"

        # Header row
        headers = ['Sample Name', 'Sample Set', 'HMW (%)', 'Main (%)', 'LMW (%)', 'Main Peak RT (min)']
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="0056B3", end_color="0056B3", fill_type="solid")

        # Data rows
        for row_idx, result in enumerate(table_data['results'], start=2):
            ws.cell(row=row_idx, column=1, value=result['sample_name'])
            ws.cell(row=row_idx, column=2, value=result['sample_set_name'])
            ws.cell(row=row_idx, column=3, value=result['hmw_percent'])
            ws.cell(row=row_idx, column=4, value=result['main_percent'])
            ws.cell(row=row_idx, column=5, value=result['lmw_percent'])
            ws.cell(row=row_idx, column=6, value=result['main_peak_rt'])

        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(cell.value)
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

        # Save to bytes
        excel_file = io.BytesIO()
        wb.save(excel_file)
        excel_file.seek(0)

        # Return as file download
        response = HttpResponse(
            excel_file.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename=sec_results_{report_id}.xlsx'
        return response

    except Exception as e:
        logger.error(f"Error exporting to Excel: {str(e)}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)


@require_POST
def export_ppt(request, report_id):
    """
    JSON API: Export results to PowerPoint
    """
    try:
        # Placeholder - PPT export can be implemented later
        return JsonResponse({
            'error': 'PowerPoint export not implemented yet'
        }, status=501)

    except Exception as e:
        logger.error(f"Error exporting to PPT: {str(e)}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)


@require_GET
def list_reports(request):
    """
    JSON API: List all SEC reports for selection
    Returns JSON with report data for Tabulator table
    """
    try:
        start_time = time.time()
        logger.info("⏱️ [0ms] list_reports() started")

        # Query reports from EmpowerReport (SEC type only)
        query_start = time.time()
        reports = EmpowerReport.objects.filter(
            report_type='SEC'
        ).order_by('-created_at').values(
            'report_id',
            'report_name',
            'project_id',
            'user_initials',
            'created_at'
        )[:100]  # Limit to 100 most recent
        query_end = time.time()
        logger.info(
            f"⏱️ [{int((query_end - start_time) * 1000)}ms] DB query completed ({int((query_end - query_start) * 1000)}ms)")

        # Format for Tabulator
        format_start = time.time()
        reports_list = []
        for report in reports:
            date_str = None
            if report['created_at']:
                try:
                    date_str = report['created_at'].isoformat()
                except:
                    date_str = str(report['created_at'])

            reports_list.append({
                'report_id': report['report_id'],
                'report_name': report['report_name'],
                'project_id': report['project_id'],
                'user_id': report['user_initials'] or 'N/A',
                'date_created': date_str
            })
        format_end = time.time()
        logger.info(
            f"⏱️ [{int((format_end - start_time) * 1000)}ms] Formatting completed ({int((format_end - format_start) * 1000)}ms, {len(reports_list)} reports)")

        json_start = time.time()
        response = JsonResponse({
            'reports': reports_list,
            'count': len(reports_list)
        })
        json_end = time.time()

        total_time = (json_end - start_time) * 1000
        logger.info(
            f"✅ list_reports() TOTAL: {int(total_time)}ms (query: {int((query_end - query_start) * 1000)}ms, format: {int((format_end - format_start) * 1000)}ms, json: {int((json_end - json_start) * 1000)}ms)")

        return response

    except Exception as e:
        logger.error(f"Error listing reports: {str(e)}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)


@require_POST
def get_chromatograms(request):
    """
    JSON API: Fetch UV280 chromatogram data for preview modal

    Accepts:
        POST body: {"unified_keys_timeseries": [123456789, 987654321, ...]}

    Returns:
        JSON: {
            "traces": [
                {
                    "x": [time values],
                    "y": [UV280 values],
                    "name": "Sample Name",
                    "type": "scatter",
                    "mode": "lines"
                }
            ]
        }
    """
    try:
        import numpy as np
        import pandas as pd

        # Parse request body
        body = json.loads(request.body)
        unified_keys_timeseries = body.get('unified_keys_timeseries', [])

        if not unified_keys_timeseries:
            return JsonResponse({'error': 'No unified_keys_timeseries provided'}, status=400)

        logger.info(f"Fetching chromatograms for {len(unified_keys_timeseries)} samples")

        # Fetch time series data directly (UV280 is channel_1)
        time_series_dict = fetch_time_series_data(unified_keys_timeseries, channel=1)

        # We need sample names - fetch metadata by looking up the timeseries keys
        from analytical.models import EmpowerSampleMetadata
        metadata_qs = EmpowerSampleMetadata.objects.filter(
            unified_key_timeseries__in=unified_keys_timeseries
        ).values('unified_key_timeseries', 'sample_name')

        # Build name lookup
        name_by_timeseries = {
            int(m['unified_key_timeseries']): m['sample_name']
            for m in metadata_qs
        }

        # Build Plotly traces
        traces = []
        for timeseries_key, df in time_series_dict.items():
            # Get time series dataframe
            if df is None or df.empty:
                logger.warning(f"No time series data found for timeseries_key {timeseries_key}")
                continue

            # Get sample name
            sample_name = name_by_timeseries.get(timeseries_key, f'Sample {timeseries_key}')

            # Create trace for UV280 (channel_1)
            # Replace NaN/inf values with None for valid JSON serialization
            # Replace inf with NaN first, then convert NaN to None
            x_series = df['time'].replace([np.inf, -np.inf], np.nan)
            y_series = df['channel_1'].replace([np.inf, -np.inf], np.nan)

            # Convert to list, replacing NaN with None
            x_values = [None if pd.isna(val) else val for val in x_series]
            y_values = [None if pd.isna(val) else val for val in y_series]

            trace = {
                'x': x_values,
                'y': y_values,  # UV280 is channel_1
                'name': sample_name,
                'type': 'scatter',
                'mode': 'lines',
                'hovertemplate': f'<b>{sample_name}</b><br>Time: %{{x:.2f}} min<br>UV280: %{{y:.2f}} mAU<extra></extra>'
            }
            traces.append(trace)

        logger.info(f"Successfully created {len(traces)} chromatogram traces")

        return JsonResponse({
            'traces': traces,
            'count': len(traces)
        })

    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in request body: {str(e)}")
        return JsonResponse({'error': 'Invalid JSON in request body'}, status=400)

    except Exception as e:
        logger.error(f"Error fetching chromatograms: {str(e)}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET"])
def get_uv280_data(request, report_id):
    """
    Fast endpoint: Returns raw UV280 time series data + metadata for client-side trace building

    Returns:
        {
            "time_series": {result_id: {time: [], channel_1: []}},
            "metadata": {
                "report_id": int,
                "report_name": str,
                "samples": [{result_id, unified_key, sample_name}, ...],
                "groups": {group_name: [{unified_key, sample_name, result_id}]},
                "group_colors": {group_name: color},
                "plot_settings": {...}
            }
        }
    """
    try:
        start_time = time.time()

        # Fetch report
        report = EmpowerReport.objects.get(report_id=report_id)

        # Get sample data (already parsed by Django JSONField)
        sample_data = report.sample_data if report.sample_data else []

        # Extract unified_key_timeseries directly (no metadata lookup needed!)
        unified_keys_timeseries = [int(sample.get('unified_key_timeseries')) for sample in sample_data
                                   if sample.get('unified_key_timeseries')]

        logger.info(f"Fetching UV280 data for report {report_id}: {len(unified_keys_timeseries)} samples")

        # Fetch time series data directly using timeseries keys, only UV280 channel
        time_series_dict = fetch_time_series_data(unified_keys_timeseries, channel=1)

        # Fetch sample metadata for group info
        unified_keys_metadata = [int(sample.get('unified_key_metadata')) for sample in sample_data
                                 if sample.get('unified_key_metadata')]
        metadata_result = fetch_sample_metadata(unified_keys_metadata)
        metadata_dict = metadata_result['by_unified_key']

        # Build samples array with BOTH keys
        samples = []
        for sample in sample_data:
            samples.append({
                'result_id': sample.get('result_id'),
                'unified_key_metadata': str(sample.get('unified_key_metadata')),
                'unified_key_timeseries': str(sample.get('unified_key_timeseries')),
                'sample_name': sample.get('sample_name')
            })

        # Convert DataFrames to JSON-serializable format (already keyed by unified_key_timeseries!)
        time_series_json = {}
        for timeseries_key, df in time_series_dict.items():
            if df is not None and not df.empty and 'channel_1' in df.columns:
                time_series_json[str(timeseries_key)] = {
                    'time': df['time'].tolist(),
                    'channel_1': df['channel_1'].tolist()
                }

        # Parse group configuration
        groups = {}
        group_colors = {}
        for sample in sample_data:
            group_name = sample.get('group', 'Default')
            if group_name not in groups:
                groups[group_name] = []
                # Assign group color
                if 'std' in group_name.lower() or 'standard' in group_name.lower():
                    group_colors[group_name] = '#FFA500'  # Orange
                elif 'blank' in group_name.lower():
                    group_colors[group_name] = '#808080'  # Gray
                else:
                    group_colors[group_name] = '#2ca02c'  # Green (default)

            groups[group_name].append({
                'unified_key': str(sample.get('unified_key_metadata')),
                'sample_name': sample.get('sample_name'),
                'result_id': sample.get('result_id')
            })

        # Get plot settings from report
        plot_settings = report.plot_settings if report.plot_settings else {}

        elapsed_time = (time.time() - start_time) * 1000
        logger.info(f"UV280 data fetched in {elapsed_time:.0f}ms: {len(time_series_json)} time series")

        return JsonResponse({
            'time_series': time_series_json,
            'metadata': {
                'report_id': report_id,
                'report_name': report.report_name,
                'samples': samples,
                'groups': groups,
                'group_colors': group_colors,
                'plot_settings': plot_settings
            }
        })

    except EmpowerReport.DoesNotExist:
        logger.error(f"Report {report_id} not found")
        return JsonResponse({'error': f'Report {report_id} not found'}, status=404)

    except Exception as e:
        logger.error(f"Error fetching UV280 data for report {report_id}: {str(e)}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET"])
def get_uv260_data(request, report_id):
    """
    Fast endpoint: Returns raw UV260 time series data for client-side trace building

    Returns:
        {
            "time_series": {unified_key_timeseries: {time: [], channel_2: []}}
        }
    """
    try:
        start_time = time.time()

        # Fetch report
        report = EmpowerReport.objects.get(report_id=report_id)

        # Get sample data (already parsed by Django JSONField)
        sample_data = report.sample_data if report.sample_data else []

        # Extract unified_key_timeseries directly (no metadata lookup needed!)
        unified_keys_timeseries = [int(sample.get('unified_key_timeseries')) for sample in sample_data
                                   if sample.get('unified_key_timeseries')]

        logger.info(f"Fetching UV260 data for report {report_id}: {len(unified_keys_timeseries)} samples")

        # Fetch time series data directly using timeseries keys, only UV260 channel
        time_series_dict = fetch_time_series_data(unified_keys_timeseries, channel=2)

        # Convert DataFrames to JSON-serializable format (already keyed by unified_key_timeseries!)
        time_series_json = {}
        for timeseries_key, df in time_series_dict.items():
            if df is not None and not df.empty and 'channel_2' in df.columns:
                time_series_json[str(timeseries_key)] = {
                    'time': df['time'].tolist(),
                    'channel_2': df['channel_2'].tolist()
                }

        elapsed_time = (time.time() - start_time) * 1000
        logger.info(f"UV260 data fetched in {elapsed_time:.0f}ms: {len(time_series_json)} time series")

        return JsonResponse({
            'time_series': time_series_json
        })

    except EmpowerReport.DoesNotExist:
        logger.error(f"Report {report_id} not found")
        return JsonResponse({'error': f'Report {report_id} not found'}, status=404)

    except Exception as e:
        logger.error(f"Error fetching UV260 data for report {report_id}: {str(e)}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET"])
def get_pressure_data(request, report_id):
    """
    Fast endpoint: Returns raw Pressure time series data for client-side trace building

    Returns:
        {
            "time_series": {unified_key_timeseries: {time: [], channel_3: []}}
        }
    """
    try:
        start_time = time.time()

        # Fetch report
        report = EmpowerReport.objects.get(report_id=report_id)

        # Get sample data (already parsed by Django JSONField)
        sample_data = report.sample_data if report.sample_data else []

        # Extract unified_key_timeseries directly (no metadata lookup needed!)
        unified_keys_timeseries = [int(sample.get('unified_key_timeseries')) for sample in sample_data
                                   if sample.get('unified_key_timeseries')]

        logger.info(f"Fetching Pressure data for report {report_id}: {len(unified_keys_timeseries)} samples")

        # Fetch time series data directly using timeseries keys, only Pressure channel
        time_series_dict = fetch_time_series_data(unified_keys_timeseries, channel=3)

        # Convert DataFrames to JSON-serializable format (already keyed by unified_key_timeseries!)
        time_series_json = {}
        for timeseries_key, df in time_series_dict.items():
            if df is not None and not df.empty and 'channel_3' in df.columns:
                time_series_json[str(timeseries_key)] = {
                    'time': df['time'].tolist(),
                    'channel_3': df['channel_3'].tolist()
                }

        elapsed_time = (time.time() - start_time) * 1000
        logger.info(f"Pressure data fetched in {elapsed_time:.0f}ms: {len(time_series_json)} time series")

        return JsonResponse({
            'time_series': time_series_json
        })

    except EmpowerReport.DoesNotExist:
        logger.error(f"Report {report_id} not found")
        return JsonResponse({'error': f'Report {report_id} not found'}, status=404)

    except Exception as e:
        logger.error(f"Error fetching Pressure data for report {report_id}: {str(e)}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET"])
def get_peak_data(request, report_id):
    """
    Fast endpoint: Returns raw peak data for client-side analysis

    Returns:
        {
            "peaks": {unified_key_metadata: [{peak data}...], ...}
        }
    """
    try:
        start_time = time.time()

        # Fetch report
        report = EmpowerReport.objects.get(report_id=report_id)

        # Get sample data (already parsed by Django JSONField)
        sample_data = report.sample_data if report.sample_data else []
        unified_keys_metadata = [int(sample.get('unified_key_metadata')) for sample in sample_data
                                 if sample.get('unified_key_metadata')]

        logger.info(f"Fetching peak data for report {report_id}: {len(unified_keys_metadata)} samples")

        # Fetch peak data (returns dict keyed by unified_key_metadata)
        peak_dict = fetch_peak_results(unified_keys_metadata)

        # Convert DataFrames to JSON-serializable format, keyed by unified_key_metadata (as strings)
        # Client will map unified_key_metadata -> result_id and handle HMW/Main/LMW classification
        peak_json = {}
        for unified_key_metadata, df in peak_dict.items():
            if df is not None and not df.empty:
                # Convert to string to prevent JavaScript precision loss with large integers
                peak_json[str(unified_key_metadata)] = df.to_dict('records')

        elapsed_time = (time.time() - start_time) * 1000
        logger.info(
            f"Peak data fetched in {elapsed_time:.0f}ms: {len(peak_json)} peak datasets (keyed by unified_key_metadata)")

        return JsonResponse({
            'peaks': peak_json
        })

    except EmpowerReport.DoesNotExist:
        logger.error(f"Report {report_id} not found")
        return JsonResponse({'error': f'Report {report_id} not found'}, status=404)

    except Exception as e:
        logger.error(f"Error fetching peak data for report {report_id}: {str(e)}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)


# ============================================================================
# Per-Sample Settings Management
# ============================================================================

@csrf_exempt
@require_http_methods(["POST"])
def save_sample_settings(request, report_id):
    """
    Save per-sample integration settings to report's plot_settings JSONField

    POST /analytical/sec/save-sample-settings/<report_id>/

    Request JSON:
    {
        "unified_key_metadata": 123456789,  // Sample ID (null for global mode)
        "settings": {
            "integration_method": "trapezoid",
            "baseline_method": "linear",
            "baseline_window_size": 10,
            "baseline_correction": true
        },
        "mode": "sample"  // or "global"
    }

    Response JSON:
    {
        "success": true,
        "message": "Settings saved successfully"
    }
    """
    try:
        # Parse request body
        data = json.loads(request.body)
        unified_key_metadata = data.get('unified_key_metadata')
        settings = data.get('settings', {})
        mode = data.get('mode', 'sample')

        # Get report
        report = EmpowerReport.objects.get(id=report_id)

        # Initialize plot_settings if needed
        if not report.plot_settings:
            report.plot_settings = {
                'version': '2.0',
                'global_settings': {},
                'per_sample_overrides': {}
            }

        # Ensure structure exists
        if 'per_sample_overrides' not in report.plot_settings:
            report.plot_settings['per_sample_overrides'] = {}
        if 'global_settings' not in report.plot_settings:
            report.plot_settings['global_settings'] = {}

        if mode == 'global':
            # Save as global settings and clear all per-sample overrides
            report.plot_settings['global_settings'] = settings
            report.plot_settings['per_sample_overrides'] = {}
            logger.info(f"Saved global settings for report {report_id}: {settings}")
        else:
            # Save per-sample override
            if not unified_key_metadata:
                return JsonResponse({
                    'success': False,
                    'error': 'unified_key_metadata required for sample mode'
                }, status=400)

            report.plot_settings['per_sample_overrides'][str(unified_key_metadata)] = settings
            logger.info(f"Saved per-sample settings for report {report_id}, sample {unified_key_metadata}: {settings}")

        # Save to database
        report.save()

        return JsonResponse({
            'success': True,
            'message': f'Settings saved successfully in {mode} mode',
            'plot_settings': report.plot_settings
        })

    except EmpowerReport.DoesNotExist:
        logger.error(f"Report {report_id} not found")
        return JsonResponse({
            'success': False,
            'error': f'Report {report_id} not found'
        }, status=404)

    except json.JSONDecodeError:
        logger.error("Invalid JSON in request body")
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON in request body'
        }, status=400)

    except Exception as e:
        logger.error(f"Error saving sample settings: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@csrf_exempt
@require_http_methods(["DELETE"])
def delete_sample_settings(request, report_id, unified_key_metadata):
    """
    Delete per-sample settings override, reverting sample to global settings

    DELETE /analytical/sec/delete-sample-settings/<report_id>/<unified_key_metadata>/

    Response JSON:
    {
        "success": true,
        "message": "Per-sample settings deleted"
    }
    """
    try:
        # Get report
        report = EmpowerReport.objects.get(id=report_id)

        # Check if per-sample overrides exist
        if not report.plot_settings or 'per_sample_overrides' not in report.plot_settings:
            return JsonResponse({
                'success': True,
                'message': 'No per-sample settings to delete'
            })

        # Delete the override
        unified_key_str = str(unified_key_metadata)
        if unified_key_str in report.plot_settings['per_sample_overrides']:
            del report.plot_settings['per_sample_overrides'][unified_key_str]
            report.save()
            logger.info(f"Deleted per-sample settings for report {report_id}, sample {unified_key_metadata}")

        return JsonResponse({
            'success': True,
            'message': 'Per-sample settings deleted successfully'
        })

    except EmpowerReport.DoesNotExist:
        logger.error(f"Report {report_id} not found")
        return JsonResponse({
            'success': False,
            'error': f'Report {report_id} not found'
        }, status=404)

    except Exception as e:
        logger.error(f"Error deleting sample settings: {str(e)}", exc_info=True)
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
