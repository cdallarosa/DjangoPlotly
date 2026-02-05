"""
SEC Report Creation Views
Additional views for creating reports with group configuration
"""

from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.utils import timezone
import json
import time
import logging

from plotly_integration.models import Report, SampleMetadata
from analytical.models import EmpowerReport

logger = logging.getLogger(__name__)


@require_GET
def list_samples(request):
    """
    JSON API: List available SEC samples for report creation
    Returns JSON with sample data for Tabulator table
    """
    try:
        start_time = time.time()
        logger.info(f"📥 list_samples() started - prefix={request.GET.get('prefix', 'ALL')}, limit={request.GET.get('limit', '500')}")

        # Get optional prefix filter from query params
        prefix_filter = request.GET.get('prefix', None)

        # Get optional limit parameter (default 500)
        limit_param = request.GET.get('limit', '500')

        # Query samples using EmpowerSampleMetadata for unified_key_metadata
        query_start = time.time()
        from analytical.models import EmpowerSampleMetadata

        # Build same filter on new model
        queryset_empower = EmpowerSampleMetadata.objects.filter(sample_type=1).all()

        # Apply prefix filter if provided
        if prefix_filter and prefix_filter != 'ALL':
            if prefix_filter == 'UPFB':
                queryset_empower = queryset_empower.filter(sample_name__istartswith='UPFB')
            else:
                # Filter by sample_name prefix since sample_prefix may not exist
                queryset_empower = queryset_empower.filter(sample_name__istartswith=prefix_filter)

        # Order by date (most recent first)
        queryset_empower = queryset_empower.order_by("-date_acquired")

        # Apply limit
        if limit_param.lower() != 'all':
            try:
                limit = int(limit_param)
                queryset_empower = queryset_empower[:limit]
                logger.info(f"Applying limit: {limit} samples")
            except ValueError:
                logger.warning(f"Invalid limit parameter: {limit_param}, defaulting to 500")
                queryset_empower = queryset_empower[:500]
        else:
            logger.info("Loading ALL samples (no limit)")

        # Execute query and measure time
        samples = queryset_empower.values(
            "unified_key_metadata",
            "unified_key_timeseries",
            "result_id",
            "sample_name",
            "system_name",
            "sample_set_name",
            "date_acquired"
        )

        query_end = time.time()
        sample_count = len(samples)
        query_time_ms = int((query_end - query_start) * 1000)

        logger.info(f"✅ DB query completed: {sample_count} samples in {query_time_ms}ms")

        # Performance warning for slow queries
        if query_time_ms > 2000:
            logger.warning(f"⚠️  SLOW QUERY: {query_time_ms}ms for {sample_count} samples - consider indexing or optimization")

        # Validation check
        if sample_count == 0:
            logger.warning(f"⚠️  No samples found with prefix={prefix_filter}, limit={limit_param}")

        # Format for Tabulator
        format_start = time.time()
        samples_list = []
        for sample in samples:
            date_str = None
            if sample["date_acquired"]:
                try:
                    date_str = sample["date_acquired"].isoformat()
                except:
                    date_str = str(sample["date_acquired"])

            # Extract prefix from sample_name (first letters before numbers)
            import re
            sample_name = sample["sample_name"] or f"Sample {sample['result_id']}"
            match = re.match(r'([A-Za-z]+)', sample_name)
            sample_prefix = match.group(1) if match else "N/A"

            samples_list.append({
                "unified_key_metadata": str(sample["unified_key_metadata"]),  # MUST be string for JS precision
                "unified_key_timeseries": str(sample["unified_key_timeseries"]),  # MUST be string for JS precision
                "result_id": sample["result_id"],
                "sample_name": sample_name,
                "sample_prefix": sample_prefix,
                "system_name": sample["system_name"] or "N/A",
                "sample_set_name": sample["sample_set_name"] or "N/A",
                "date_acquired": date_str
            })
        format_end = time.time()
        logger.info(f"Formatting completed ({int((format_end - format_start) * 1000)}ms, {len(samples_list)} samples)")

        total_time = (time.time() - start_time) * 1000
        logger.info(f"list_samples() TOTAL: {int(total_time)}ms")

        return JsonResponse({
            "samples": samples_list,
            "count": len(samples_list)
        })

    except ValueError as e:
        logger.error(f"❌ ValueError in list_samples: {str(e)}", exc_info=True)
        return JsonResponse({
            "error": "Invalid parameters provided",
            "details": str(e),
            "suggestion": "Check that all parameters are valid"
        }, status=400)
    except Exception as e:
        logger.error(f"❌ Unexpected error in list_samples: {str(e)}", exc_info=True)
        return JsonResponse({
            "error": "Failed to load samples",
            "details": str(e),
            "suggestion": "Please try again or contact support if the problem persists"
        }, status=500)


@require_POST
def create_report_api(request):
    """
    JSON API: Create a new SEC report using EmpowerReport model
    Expects: report_name, project_id, user_initials, sample_data
    sample_data format: [{"result_id": 123, "sample_name": "FB1429", "group": "Control"}]
    """
    try:
        start_time = time.time()
        logger.info("📝 create_report_api() started")

        # Parse request data with error handling
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError as e:
            logger.error(f"❌ Invalid JSON in request body: {str(e)}")
            return JsonResponse({
                "error": "Invalid JSON format",
                "details": str(e),
                "suggestion": "Check that the request body contains valid JSON"
            }, status=400)

        report_name = data.get("report_name", "").strip()
        project_id = data.get("project_id", "").strip()
        user_initials = data.get("user_initials", "").strip()
        sample_data = data.get("sample_data", [])

        # Detailed validation with specific error messages
        validation_errors = []

        if not report_name:
            validation_errors.append("Report name is required")
        elif len(report_name) > 200:
            validation_errors.append("Report name too long (max 200 characters)")

        if not project_id:
            validation_errors.append("Project ID is required")

        if not user_initials:
            validation_errors.append("User initials are required")
        elif len(user_initials) > 10:
            validation_errors.append("User initials too long (max 10 characters)")

        if not sample_data or len(sample_data) == 0:
            validation_errors.append("At least one sample must be selected")

        if validation_errors:
            logger.warning(f"⚠️  Validation failed: {', '.join(validation_errors)}")
            return JsonResponse({
                "error": "Validation failed",
                "details": validation_errors,
                "suggestion": "Please fix the errors and try again"
            }, status=400)

        # Validate that all samples have both unified keys
        missing_metadata_keys = []
        missing_timeseries_keys = []
        for idx, sample in enumerate(sample_data):
            sample_name = sample.get('sample_name', f'sample at index {idx}')

            if 'unified_key_metadata' not in sample or sample['unified_key_metadata'] is None:
                missing_metadata_keys.append(sample_name)

            if 'unified_key_timeseries' not in sample or sample['unified_key_timeseries'] is None:
                missing_timeseries_keys.append(sample_name)

        if missing_metadata_keys or missing_timeseries_keys:
            errors = []
            if missing_metadata_keys:
                errors.append(f"{len(missing_metadata_keys)} sample(s) missing unified_key_metadata")
            if missing_timeseries_keys:
                errors.append(f"{len(missing_timeseries_keys)} sample(s) missing unified_key_timeseries")

            logger.error(f"❌ Missing keys: {', '.join(errors)}")
            return JsonResponse({
                "error": "Missing required unified keys",
                "details": {
                    "missing_metadata": missing_metadata_keys[:5] if missing_metadata_keys else [],
                    "missing_timeseries": missing_timeseries_keys[:5] if missing_timeseries_keys else []
                },
                "suggestion": "Please reload the sample list and try again"
            }, status=400)

        logger.info(f"✅ Validation passed: Creating report '{report_name}' with {len(sample_data)} samples")

        # Create EmpowerReport with error handling
        try:
            db_start = time.time()
            report = EmpowerReport.objects.create(
                report_name=report_name,
                project_id=project_id,
                user_initials=user_initials,
                report_type='SEC',
                sample_data=sample_data  # Format: [{"unified_key_metadata": 123, "sample_name": "FB001", "group": "Control"}, ...]
            )
            db_time = int((time.time() - db_start) * 1000)
            logger.info(f"✅ Report created in database ({db_time}ms)")
        except Exception as db_error:
            logger.error(f"❌ Database error creating report: {str(db_error)}", exc_info=True)
            return JsonResponse({
                "error": "Failed to save report to database",
                "details": str(db_error),
                "suggestion": "Please try again or contact support"
            }, status=500)

        total_time = (time.time() - start_time) * 1000
        logger.info(f"✅ create_report_api() TOTAL: {int(total_time)}ms, report_id={report.report_id}")

        return JsonResponse({
            "status": "success",
            "report_id": report.report_id,
            "message": f"Report '{report_name}' created successfully with {len(sample_data)} samples"
        })

    except json.JSONDecodeError:
        # Already handled above
        pass
    except Exception as e:
        logger.error(f"❌ Unexpected error in create_report_api: {str(e)}", exc_info=True)
        return JsonResponse({
            "error": "Failed to create report",
            "details": str(e),
            "suggestion": "Please try again or contact support if the problem persists"
        }, status=500)


@require_GET
def get_report(request, report_id):
    """
    JSON API: Get report details including sample data
    Returns report metadata and sample list
    """
    try:
        report = EmpowerReport.objects.get(report_id=report_id)

        # Ensure sample_data is a list
        sample_data = report.sample_data if report.sample_data is not None else []
        if not isinstance(sample_data, list):
            sample_data = []

        # Convert unified_key_metadata to strings for JavaScript (prevents precision loss)
        sample_data_str = [
            {**sample, 'unified_key_metadata': str(sample.get('unified_key_metadata'))}
            for sample in sample_data
        ]

        return JsonResponse({
            "report_id": report.report_id,
            "report_name": report.report_name,
            "project_id": report.project_id,
            "user_initials": report.user_initials,
            "report_type": report.report_type,
            "date_created": report.created_at.isoformat() if report.created_at else None,
            "samples": sample_data_str
        })
    except EmpowerReport.DoesNotExist:
        return JsonResponse({"error": "Report not found"}, status=404)
    except AttributeError as e:
        logger.error(f"AttributeError fetching report {report_id}: {str(e)}", exc_info=True)
        return JsonResponse({"error": f"Report data structure error: {str(e)}"}, status=500)
    except Exception as e:
        logger.error(f"Error fetching report {report_id}: {str(e)}", exc_info=True)
        return JsonResponse({"error": str(e)}, status=500)


@require_POST
def update_report_api(request, report_id):
    """
    JSON API: Update an existing SEC report
    Expects: report_name, project_id, user_initials, sample_data
    sample_data format: [{"result_id": 123, "sample_name": "FB1429", "group": "Control"}]
    """
    try:
        start_time = time.time()
        logger.info(f"update_report_api() started for report_id={report_id}")

        # Parse request data
        data = json.loads(request.body)

        report_name = data.get("report_name")
        project_id = data.get("project_id")
        user_initials = data.get("user_initials")
        sample_data = data.get("sample_data", [])

        # Validation
        if not report_name or not project_id or not user_initials:
            return JsonResponse({"error": "Missing required fields"}, status=400)

        if not sample_data or len(sample_data) == 0:
            return JsonResponse({"error": "No samples selected"}, status=400)

        # Validate that all samples have unified_key_metadata
        for sample in sample_data:
            if 'unified_key_metadata' not in sample or sample['unified_key_metadata'] is None:
                return JsonResponse({
                    "error": f"Sample '{sample.get('sample_name', 'unknown')}' missing unified_key_metadata"
                }, status=400)

        logger.info(f"Updating report {report_id} with {len(sample_data)} samples")

        # Get existing report
        try:
            report = EmpowerReport.objects.get(report_id=report_id)
        except EmpowerReport.DoesNotExist:
            return JsonResponse({"error": "Report not found"}, status=404)

        # Update report
        report.report_name = report_name
        report.project_id = project_id
        report.user_initials = user_initials
        report.sample_data = sample_data  # Format: [{"unified_key_metadata": 123, "sample_name": "FB001", "group": "Control"}, ...]
        report.save()

        total_time = (time.time() - start_time) * 1000
        logger.info(f"update_report_api() TOTAL: {int(total_time)}ms, report_id={report.report_id}")

        return JsonResponse({
            "status": "success",
            "report_id": report.report_id,
            "message": "Report updated successfully"
        })

    except Exception as e:
        logger.error(f"Error updating report {report_id}: {str(e)}", exc_info=True)
        return JsonResponse({"error": str(e)}, status=500)


def create_report_page(request):
    """
    Render the report creation page
    """
    from dashboard.models import NavigationSection

    context = {
        "app_title": "Create SEC Report",
    }

    # Check if request is from HTMX (sidebar navigation)
    if request.headers.get("HX-Request"):
        # Return just the content (for dashboard navigation)
        return render(request, "analytical/sec/create_report_v2.html", context)
    else:
        # Return full page with sidebar (for direct access or bookmarks)
        context["navigation_sections"] = NavigationSection.objects.filter(is_active=True).prefetch_related("items")
        return render(request, "analytical/sec/create_report_v2.html", context)
