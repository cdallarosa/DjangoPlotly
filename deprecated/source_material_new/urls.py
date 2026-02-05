from django.urls import path
from .views import index
from .views import get_limssourcematerial_data
from .views import get_limsdnassignment_data
from .views import get_limssampleanalysis_data
from .views import get_limssourcematerialstep_data
from .views import save_bulk_entries
from .views import save_source_material
from .views import save_edited_sm

app_name = "source_material_new"

urlpatterns = [
    path('', index.index, name='index'),
    path('api/limssourcematerial/', get_limssourcematerial_data.get_limssourcematerial_data, name='get_limssourcematerial_data'),
    path('api/limsdnassignment/', get_limsdnassignment_data.get_limsdnassignment_data, name='get_limsdnassignment_data'),
    path('api/limssampleanalysis/', get_limssampleanalysis_data.get_limssampleanalysis_data, name='get_limssampleanalysis_data'),
    path('api/limssourcematerialstep/', get_limssourcematerialstep_data.get_limssourcematerialstep_data, name='get_limssourcematerialstep_data'),
    path('api/save_bulk_entries/', save_bulk_entries.save_bulk_entries, name='save_bulk_entries'),
    path('api/save_source_material/', save_source_material.save_source_material, name='save_source_material'),
    path('api/save_edited_sm/', save_edited_sm.save_edited_sm, name='save_edited_sm'),
]
