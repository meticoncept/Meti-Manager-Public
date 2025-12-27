from django.urls import path
from . import views

app_name = 'inbox'

urlpatterns = [
    # Dashboard & Détail
    path('', views.inbox_dashboard, name='dashboard'),
    path('email/<int:pk>/', views.email_detail, name='email_detail'),
    
    # --- LES LIGNES MANQUANTES QUI CAUSAIENT L'ERREUR ---
    path('settings/', views.inbox_settings, name='settings'),
    path('sync/', views.sync_emails, name='sync_emails'),
    path('flush/', views.flush_inbox, name='flush_inbox'),
    # ----------------------------------------------------

    # Templates (Modèles de réponse)
    path('templates/', views.template_list, name='template_list'),
    path('templates/add/', views.template_create, name='template_create'),
    path('templates/edit/<int:pk>/', views.template_edit, name='template_edit'),
    
    # Facturation
    path('billing/', views.billable_list, name='billable_list'),
]