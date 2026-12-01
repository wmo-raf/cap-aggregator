from django.urls import path

from capaggregator.alerts import views

urlpatterns = [
    path("<int:chain_id>/", views.alert_detail, name="alert_detail"),
    path("<int:chain_id>/xml/", views.alert_xml, name="alert_xml"),
    path("<int:chain_id>/source/", views.alert_source, name="alert_source"),
    path("<int:chain_id>/messages/<int:alert_id>/", views.alert_version, name="alert_version"),
    path("<int:chain_id>/messages/<int:alert_id>/xml/", views.alert_version_xml, name="alert_version_xml"),
    path("<int:chain_id>/messages/<int:alert_id>/source/", views.alert_version_source, name="alert_version_source"),
]
