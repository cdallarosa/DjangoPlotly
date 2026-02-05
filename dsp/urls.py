"""
Main URL configuration for DSP
Consolidates all DN Assignment and PD Samples Management URLs
"""
from django.urls import path
from dsp.views import common_api, index, dn_assignment, pd_samples_management

app_name = "dsp"

urlpatterns = [
    # Landing page
    path('', index.index, name='index'),

    # Common API endpoints
    path('api/projects/', common_api.get_projects, name='api_projects'),
    path('api/samples/autocomplete/', common_api.samples_autocomplete, name='api_samples_autocomplete'),

    # DN Assignment URLs
    path('dn/', dn_assignment.index, name='dn_assignment_index'),
    path('dn/<int:dn_id>/edit/', dn_assignment.edit, name='dn_assignment_edit'),
    path('dn/<int:dn_id>/lineage/', dn_assignment.lineage, name='dn_assignment_lineage'),
    path('dn/mass-balance/', dn_assignment.mass_balance, name='dn_assignment_mass_balance'),

    # DN Assignment API
    path('dn/api/list/', dn_assignment.api_list_dns, name='dn_assignment_api_list'),
    path('dn/api/get/<int:dn_id>/', dn_assignment.api_get_dn, name='dn_assignment_api_get'),
    path('dn/api/create/', dn_assignment.api_create_dns, name='dn_assignment_api_create'),
    path('dn/api/update/<int:dn_id>/', dn_assignment.api_update_dn, name='dn_assignment_api_update'),
    path('dn/api/update-field/<int:dn_id>/', dn_assignment.api_update_dn_field, name='dn_assignment_api_update_field'),
    path('dn/api/unit-operations/', dn_assignment.api_unit_operations, name='dn_assignment_api_unit_operations'),
    path('dn/api/pd-samples/', dn_assignment.api_pd_samples, name='dn_assignment_api_pd_samples'),
    path('dn/api/lineage/<int:dn_id>/', dn_assignment.api_dn_lineage, name='dn_assignment_api_lineage'),
    path('dn/api/mass-balance/list/', dn_assignment.api_mass_balance_list, name='dn_assignment_api_mass_balance_list'),
    path('dn/api/mass-balance/update/', dn_assignment.api_mass_balance_update, name='dn_assignment_api_mass_balance_update'),

    # PD Samples Management URLs
    path('samples/', pd_samples_management.index, name='pd_samples_index'),
    path('samples/<str:sample_id>/edit/', pd_samples_management.edit, name='pd_samples_edit'),
    path('samples/<str:sample_id>/lineage/', pd_samples_management.lineage, name='pd_samples_lineage'),

    # PD Samples API
    path('samples/api/list/', pd_samples_management.api_list_samples, name='pd_samples_api_list'),
    path('samples/api/get/<str:sample_id>/', pd_samples_management.api_get_sample, name='pd_samples_api_get'),
    path('samples/api/create/', pd_samples_management.api_create_samples, name='pd_samples_api_create'),
    path('samples/api/update/<str:sample_id>/', pd_samples_management.api_update_sample, name='pd_samples_api_update'),
    path('samples/api/update-field/<str:sample_id>/', pd_samples_management.api_update_sample_field, name='pd_samples_api_update_field'),
    path('samples/api/lineage/<str:sample_id>/', pd_samples_management.api_sample_lineage, name='pd_samples_api_lineage'),
]
