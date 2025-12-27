from django.urls import path
from . import views

urlpatterns = [
    # Tableau de bord principal
    path('moniteur/', views.moniteur_dashboard, name='moniteur_dashboard'),
    
    # Page de configuration (Mots de passe BCE / Companyweb)
    path('settings/', views.companyweb_settings, name='companyweb_settings'),
    
    # Actions techniques (Boutons d'import et synchro)
    # CORRECTION IMPORTANTE : On utilise <uuid:client_id> car vos IDs sont des UUIDs
    path('import-finance/<uuid:client_id>/', views.import_financial_data, name='import_financial_data'),
    path('import-global/<uuid:client_id>/', views.import_data, name='import_data'),
    path('sync-bce/<uuid:client_id>/', views.sync_bce_data, name='sync_bce_data'),
    path('generate-ldm/<uuid:client_id>/', views.generate_ldm, name='generate_ldm'),
    path('ldm/delete/<int:ldm_id>/', views.delete_ldm, name='delete_ldm'),
    path('ldm/send/<int:ldm_id>/', views.send_ldm_email, name='send_ldm_email'),
    path('sign/<uuid:token>/', views.sign_ldm_page, name='sign_ldm_page'),
    path('download-proof/<uuid:token>/', views.download_proof, name='download_proof'),
]