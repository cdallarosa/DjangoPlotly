from django.urls import path
from index import index
from deprecated.demo_app.views.samples_page import samples_page
from deprecated.demo_app.views.experiments_page import experiments_page
from deprecated.demo_app.views.get_samples_data_data import get_samples_data_data
from deprecated.demo_app.views import list_sampless
from deprecated.demo_app.views.create_samples import create_samples
from deprecated.demo_app.views import get_samples
from deprecated.demo_app.views.update_samples import update_samples
from deprecated.demo_app.views.delete_samples import delete_samples
from deprecated.demo_app.views.get_experiments_data_data import get_experiments_data_data
from deprecated.demo_app.views.list_experimentss import list_experimentss
from deprecated.demo_app.views.create_experiments import create_experiments
from deprecated.demo_app.views.get_experiments import get_experiments
from deprecated.demo_app.views import update_experiments
from deprecated.demo_app.views.delete_experiments import delete_experiments

app_name = "demo_app"

urlpatterns = [
    path("api/experiments/<int:id>/", delete_experiments, name="delete_experiments"),
    path("api/experiments/<int:id>/", update_experiments, name="update_experiments"),
    path("api/experiments/<int:id>/", get_experiments, name="get_experiments"),
    path("api/experiments/", create_experiments, name="create_experiments"),
    path("api/experiments/", list_experimentss, name="list_experimentss"),
    path("api/experiments_data/", get_experiments_data_data, name="get_experiments_data_data"),
    path("api/samples/<int:id>/", delete_samples, name="delete_samples"),
    path("api/samples/<int:id>/", update_samples, name="update_samples"),
    path("api/samples/<int:id>/", get_samples, name="get_samples"),
    path("api/samples/", create_samples, name="create_samples"),
    path("api/samples/", list_sampless, name="list_sampless"),
    path("api/samples_data/", get_samples_data_data, name="get_samples_data_data"),
    path("experiments/", experiments_page, name="experiments_page"),
    path("samples/", samples_page, name="samples_page"),
    path("", index.index, name="index"),
]