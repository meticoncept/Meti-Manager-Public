from django.urls import path
from . import views

urlpatterns = [
    # 1. LISTE & CHOIX
    path('', views.client_list, name='client_list'),
    path('nouveau/', views.client_create_choice, name='client_create'), 
    
    # 2. CRÉATION (Formulaires)
    path('add/pp/', views.add_personne_physique, name='add_pp'),
    path('add/pm/', views.add_personne_morale, name='add_pm'),

    # 3. API & UTILITAIRES (Avant les URLs avec ID pour éviter les confusions)
    path('api/company-info/', views.api_company_info, name='api_company_info'),
    path('fetch-data/', views.fetch_company_data, name='fetch_company_data'),

    # 4. GESTION DU DOSSIER CLIENT (Basé sur l'UUID)
    # C'est ici que la magie opère : une seule route pour tout le monde.
    path('<uuid:client_id>/', views.client_detail, name='client_detail'),
    
    # Actions sur le dossier
    path('<uuid:client_id>/edit/', views.edit_client, name='edit_client'),
    path('<uuid:client_id>/upload/', views.upload_document, name='upload_document'),
    path('<uuid:client_id>/add-mandataire/', views.add_mandataire, name='add_mandataire'),
    path('mandataire/edit/<int:mandataire_id>/', views.edit_mandataire, name='edit_mandataire'),
    path('mandataire/delete/<int:mandataire_id>/', views.delete_mandataire, name='delete_mandataire'),

    path('task/toggle/<int:task_id>/', views.toggle_task, name='toggle_task'),

]