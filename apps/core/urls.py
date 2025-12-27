from django.urls import path
from . import views

urlpatterns = [
    # Route pour les paramètres cabinet
    path('settings/', views.settings_view, name='settings'),
    
    # (Optionnel) Dashboard global si on veut une page d'accueil différente de la liste client
    path('dashboard/', views.dashboard, name='dashboard'),
    
]