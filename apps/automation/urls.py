from django.urls import path
from . import views

urlpatterns = [
    # L'adresse sera : /automation/import/
    path('import/', views.import_dashboard, name='import_dashboard'),
]