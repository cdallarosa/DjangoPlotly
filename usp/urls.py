"""
URL configuration for USP app.
"""
from django.urls import path
from . import views

app_name = 'usp'

urlpatterns = [
    # Main page
    path('', views.index, name='index'),

    # Harvest management
    path('harvest/', views.harvest_index, name='harvest_index'),

    # API endpoints
    path('harvest/api/list-unharvested/', views.harvest_api.list_unharvested_vessels, name='api_list_unharvested'),
    path('harvest/api/list-harvested/', views.harvest_api.list_harvested_vessels, name='api_list_harvested'),
    path('harvest/api/record-harvest/', views.harvest_api.record_harvest, name='api_record_harvest'),
    path('harvest/api/vessel-details/<str:vessel_id>/', views.harvest_api.vessel_details, name='api_vessel_details'),
]
