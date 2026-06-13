from django.urls import path

from . import views

urlpatterns = [
    path("license/exists/", views.license_exists, name="license_exists"),
    path("takken/update/", views.start_update, name="start_update"),
]
