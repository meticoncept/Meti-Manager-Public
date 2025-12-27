from django.urls import path
from . import views

urlpatterns = [
    # Analyse de Risque
    path('risk/edit/<uuid:client_id>/', views.edit_risk, name='edit_risk'),
    
    # Gestion des Bénéficiaires (UBO)
    path('ubo/add/<uuid:client_id>/', views.add_ubo, name='add_ubo'),
    path('ubo/edit/<int:ubo_id>/', views.edit_ubo, name='edit_ubo'),
    path('ubo/delete/<int:ubo_id>/', views.delete_ubo, name='delete_ubo'),

    # PDF
    path('pdf/kyc/<uuid:client_id>/', views.generate_kyc_pdf, name='generate_kyc_pdf'),
]