#
#
# @require_POST
# def load_channel_data(request, report_id, channel):
#     """
#     JSON API: Load specific channel data
#     Returns JSON with traces for the requested channel
#     OPTIMIZED: Only fetches time series data, doesn't re-run analysis
#     """
#     try:
#         start_time = time.time()
#         print(f"\n{'='*80}")
#         print(f"⏱️ [0ms] load_channel_data({report_id}, {channel}) started")
#
#         # Validate channel
#         if channel not in ['uv260', 'pressure']:
#             return JsonResponse({'error': 'Invalid channel'}, status=400)
#
#         # Load report
#         db_start = time.time()
#         report = EmpowerReport.objects.filter(report_id=report_id, report_type='SEC').first()
#         if not report:
#             return JsonResponse({'error': f'Report {report_id} not found'}, status=404)
#
#         # Extract unified keys from sample_data
#         sample_data = report.sample_data or []
#         unified_keys = [sample.get('unified_key_metadata') for sample in sample_data if sample.get('unified_key_metadata')]
#
#         if not unified_keys:
#             return JsonResponse({'error': 'No samples found in report'}, status=404)
#
#         # No longer limiting - load all samples for background channels
#         db_end = time.time()
#         print(f"⏱️ [{int((db_end - start_time) * 1000)}ms] Report loaded ({int((db_end - db_start) * 1000)}ms, {len(unified_keys)} samples)")
#
#         # OPTIMIZED: Only fetch what we need (time series + metadata), no analysis
#         from ..utils.sec_plotting import (
#             fetch_time_series_data, fetch_sample_metadata, create_channel_traces
#         )
#
#         ts_start = time.time()
#         time_series_data = fetch_time_series_data(unified_keys)
#         ts_end = time.time()
#         print(f"⏱️ [{int((ts_end - start_time) * 1000)}ms] fetch_time_series_data() took {int((ts_end - ts_start) * 1000)}ms")
#
#         meta_start = time.time()
#         metadata_data = fetch_sample_metadata(unified_keys)
#         meta_end = time.time()
#         print(f"⏱️ [{int((meta_end - start_time) * 1000)}ms] fetch_sample_metadata() took {int((meta_end - meta_start) * 1000)}ms")
#
#         # Extract result_id-keyed dicts for JS compatibility
#         time_series_dict = time_series_data['by_result_id']
#         metadata_dict = metadata_data['by_result_id']
#
#         # Create channel traces (no analysis_results needed for UV260/pressure)
#         traces_start = time.time()
#         traces = create_channel_traces(
#             time_series_dict=time_series_dict,
#             metadata_dict=metadata_dict,
#             channel=channel,
#             analysis_results=None  # Not needed for background channels
#         )
#         traces_end = time.time()
#         print(f"⏱️ [{int((traces_end - start_time) * 1000)}ms] create_channel_traces() took {int((traces_end - traces_start) * 1000)}ms, {len(traces)} traces")
#
#         total_time = (time.time() - start_time) * 1000
#         print(f"✅ load_channel_data() TOTAL: {int(total_time)}ms (OPTIMIZED - no analysis re-run)")
#         print(f"{'='*80}\n")
#
#         return JsonResponse({
#             'traces': traces,
#             'channel': channel
#         })
#
#     except Exception as e:
#         logger.error(f"Error loading channel data: {str(e)}", exc_info=True)
#         return JsonResponse({'error': str(e)}, status=500)