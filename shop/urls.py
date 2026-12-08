"""A katalógus oldalai: lista (főoldal) és termékoldal."""
from django.urls import path

from . import views

urlpatterns = [
    path("", views.termek_lista, name="termek_lista"),
    path("termek/<slug:slug>/", views.termek_reszletek, name="termek_reszletek"),
]
