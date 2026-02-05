from django.urls import path
from .views import sec, sec_report_creation, sec_peak_integration

app_name = "analytical"

urlpatterns = [
    # SEC App - Main pages
    path("sec/", sec.index, name="sec_index"),
    path("sec/create-report/", sec_report_creation.create_report_page, name="sec_create_report_page"),

    # Report Creator API endpoints
    path("sec/api/list-reports/", sec.list_reports, name="sec_list_reports"),
    path("sec/api/list-samples/", sec_report_creation.list_samples, name="sec_list_samples"),
    path("sec/api/create-report/", sec_report_creation.create_report_api, name="sec_create_report"),
    path("sec/api/get-report/<int:report_id>/", sec_report_creation.get_report, name="sec_get_report"),
    path("sec/api/update-report/<int:report_id>/", sec_report_creation.update_report_api, name="sec_update_report"),

    # Client-Side Analysis Architecture (Returns Raw Data Only)
    path("sec/api/reports/<int:report_id>/uv280/", sec.get_uv280_data, name="sec_get_uv280"),
    path("sec/api/reports/<int:report_id>/uv260/", sec.get_uv260_data, name="sec_get_uv260"),
    path("sec/api/reports/<int:report_id>/pressure/", sec.get_pressure_data, name="sec_get_pressure"),
    path("sec/api/reports/<int:report_id>/peaks/", sec.get_peak_data, name="sec_get_peaks"),

    # Manual Peak Integration endpoints
    path("sec/api/integrate-peaks/", sec_peak_integration.integrate_peaks_view, name="sec_integrate_peaks"),
    path("sec/api/integrate-peaks-bulk/", sec_peak_integration.integrate_peaks_bulk_view, name="sec_integrate_peaks_bulk"),
    path("sec/api/manual-peaks/<int:unified_key_metadata>/", sec_peak_integration.get_manual_peaks_view, name="sec_get_manual_peaks"),
    path("sec/api/detect-shoulders/", sec_peak_integration.detect_shoulders_view, name="sec_detect_shoulders"),

    # Per-Sample Settings Management
    path("sec/save-sample-settings/<int:report_id>/", sec.save_sample_settings, name="sec_save_sample_settings"),
    path("sec/delete-sample-settings/<int:report_id>/<int:unified_key_metadata>/", sec.delete_sample_settings, name="sec_delete_sample_settings"),

    # Shared endpoint (used by report creator preview modal)
    path("sec/api/get-chromatograms/", sec.get_chromatograms, name="sec_get_chromatograms"),
]
