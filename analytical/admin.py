from django.contrib import admin
from .models import (
    AnalyticalSampleAnalysis,
    AnalyticalTiterResult,
    AnalyticalSecResult,
    AnalyticalHcpResult,
    AnalyticalCiefResult,
    AnalyticalCeSdsResult,
    AnalyticalProaResult,
    EmpowerReport,
    EmpowerSampleMetadata,
    EmpowerTimeSeriesData,
    EmpowerPeakResults,
    EmpowerManualPeakResults,
    EmpowerChromMetadata,
    EmpowerColumnLogbook,
    EmpowerSystemInformation,
)


# =============================================================================
# INLINE ADMINS FOR ANALYTICAL RESULTS
# =============================================================================

class AnalyticalTiterResultInline(admin.StackedInline):
    model = AnalyticalTiterResult
    extra = 0
    can_delete = False
    fields = ('titer', 'qc_pass', 'status', 'created_at', 'updated_at')
    readonly_fields = ('created_at', 'updated_at')


class AnalyticalSecResultInline(admin.StackedInline):
    model = AnalyticalSecResult
    extra = 0
    can_delete = False
    fields = ('main_peak', 'hmw', 'lmw', 'peak_data', 'qc_pass', 'status', 'created_at', 'updated_at')
    readonly_fields = ('created_at', 'updated_at')


class AnalyticalHcpResultInline(admin.StackedInline):
    model = AnalyticalHcpResult
    extra = 0
    can_delete = False
    fields = ('hcp_level', 'unit', 'notes', 'status', 'created_at', 'updated_at')
    readonly_fields = ('created_at', 'updated_at')


class AnalyticalCiefResultInline(admin.StackedInline):
    model = AnalyticalCiefResult
    extra = 0
    can_delete = False
    fields = ('main_peak', 'acidic_variants', 'basic_variants', 'band_pattern', 'notes', 'status', 'created_at', 'updated_at')
    readonly_fields = ('created_at', 'updated_at')


class AnalyticalCeSdsResultInline(admin.StackedInline):
    model = AnalyticalCeSdsResult
    extra = 0
    can_delete = False
    fields = ('purity', 'band_pattern', 'notes', 'status', 'created_at', 'updated_at')
    readonly_fields = ('created_at', 'updated_at')


class AnalyticalProaResultInline(admin.StackedInline):
    model = AnalyticalProaResult
    extra = 0
    can_delete = False
    fields = ('proa_level', 'unit', 'notes', 'status', 'created_at', 'updated_at')
    readonly_fields = ('created_at', 'updated_at')


# =============================================================================
# MAIN MODEL ADMINS
# =============================================================================

@admin.register(AnalyticalSampleAnalysis)
class AnalyticalSampleAnalysisAdmin(admin.ModelAdmin):
    list_display = ('sample_id', 'project_id', 'analyst', 'sample_date', 'status', 'created_at')
    list_filter = ('status', 'project_id', 'analyst', 'sample_date')
    search_fields = ('sample_id', 'project_id', 'description', 'analyst')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Sample Information', {
            'fields': ('sample_id', 'sample_date', 'project_id', 'description', 'analyst')
        }),
        ('Upstream Link', {
            'fields': ('vessel',),
            'description': 'Link to upstream vessel (UPFB#) this sample came from'
        }),
        ('Analytical Data', {
            'fields': ('a280_result',)
        }),
        ('Status & Notes', {
            'fields': ('status', 'notes')
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    inlines = [
        AnalyticalTiterResultInline,
        AnalyticalSecResultInline,
        AnalyticalHcpResultInline,
        AnalyticalCiefResultInline,
        AnalyticalCeSdsResultInline,
        AnalyticalProaResultInline,
    ]


@admin.register(AnalyticalTiterResult)
class AnalyticalTiterResultAdmin(admin.ModelAdmin):
    list_display = ('sample_id', 'titer', 'qc_pass', 'status', 'updated_at')
    list_filter = ('qc_pass', 'status')
    search_fields = ('sample_id__sample_id', 'sample_id__project_id')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(AnalyticalSecResult)
class AnalyticalSecResultAdmin(admin.ModelAdmin):
    list_display = ('sample_id', 'main_peak', 'hmw', 'lmw', 'qc_pass', 'status', 'updated_at')
    list_filter = ('qc_pass', 'status')
    search_fields = ('sample_id__sample_id', 'sample_id__project_id')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(AnalyticalHcpResult)
class AnalyticalHcpResultAdmin(admin.ModelAdmin):
    list_display = ('sample_id', 'hcp_level', 'unit', 'status', 'updated_at')
    list_filter = ('status', 'unit')
    search_fields = ('sample_id__sample_id', 'sample_id__project_id')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(AnalyticalCiefResult)
class AnalyticalCiefResultAdmin(admin.ModelAdmin):
    list_display = ('sample_id', 'main_peak', 'acidic_variants', 'basic_variants', 'status', 'updated_at')
    list_filter = ('status',)
    search_fields = ('sample_id__sample_id', 'sample_id__project_id')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(AnalyticalCeSdsResult)
class AnalyticalCeSdsResultAdmin(admin.ModelAdmin):
    list_display = ('sample_id', 'purity', 'status', 'updated_at')
    list_filter = ('status',)
    search_fields = ('sample_id__sample_id', 'sample_id__project_id')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(AnalyticalProaResult)
class AnalyticalProaResultAdmin(admin.ModelAdmin):
    list_display = ('sample_id', 'proa_level', 'unit', 'status', 'updated_at')
    list_filter = ('status', 'unit')
    search_fields = ('sample_id__sample_id', 'sample_id__project_id')
    readonly_fields = ('created_at', 'updated_at')


# =============================================================================
# EMPOWER DATA MODEL ADMINS
# =============================================================================

@admin.register(EmpowerReport)
class EmpowerReportAdmin(admin.ModelAdmin):
    list_display = ('report_id', 'report_name', 'project_id', 'report_type', 'user_initials', 'created_at')
    list_filter = ('report_type', 'project_id', 'created_at')
    search_fields = ('report_name', 'project_id', 'user_initials')
    readonly_fields = ('report_id', 'created_at', 'updated_at')


@admin.register(EmpowerSampleMetadata)
class EmpowerSampleMetadataAdmin(admin.ModelAdmin):
    list_display = ('unified_key_metadata', 'sample_name', 'result_id', 'system_name', 'date_acquired')
    list_filter = ('system_name', 'date_acquired', 'sample_type')
    search_fields = ('sample_name', 'result_id', 'project_name')
    readonly_fields = ('unified_key_metadata', 'unified_key_timeseries')


@admin.register(EmpowerTimeSeriesData)
class EmpowerTimeSeriesDataAdmin(admin.ModelAdmin):
    list_display = ('unified_key_timeseries', 'injection_id', 'system_name', 'time', 'channel_1', 'channel_2')
    list_filter = ('system_name',)
    search_fields = ('injection_id', 'system_name')


@admin.register(EmpowerPeakResults)
class EmpowerPeakResultsAdmin(admin.ModelAdmin):
    list_display = ('id', 'result_id', 'peak_name', 'peak_retention_time', 'percent_area', 'channel_name')
    list_filter = ('channel_name', 'system_name')
    search_fields = ('result_id', 'peak_name')


@admin.register(EmpowerManualPeakResults)
class EmpowerManualPeakResultsAdmin(admin.ModelAdmin):
    list_display = ('id', 'result_id', 'peak_name', 'integration_method', 'peak_retention_time', 'percent_area')
    list_filter = ('integration_method', 'channel_name', 'baseline_method')
    search_fields = ('result_id', 'peak_name')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(EmpowerChromMetadata)
class EmpowerChromMetadataAdmin(admin.ModelAdmin):
    list_display = ('unified_key_timeseries', 'sample_name', 'injection_id', 'average_pressure', 'max_pressure')
    list_filter = ('system_name',)
    search_fields = ('sample_name', 'injection_id')


@admin.register(EmpowerColumnLogbook)
class EmpowerColumnLogbookAdmin(admin.ModelAdmin):
    list_display = ('column_serial_number', 'column_name', 'total_injections', 'most_recent_injection_date')
    search_fields = ('column_serial_number', 'column_name')
    readonly_fields = ('id',)


@admin.register(EmpowerSystemInformation)
class EmpowerSystemInformationAdmin(admin.ModelAdmin):
    list_display = ('system_name', 'channel_1', 'channel_2', 'channel_3')
    search_fields = ('system_name',)
