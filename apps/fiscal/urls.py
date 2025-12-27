from django.urls import path
from . import views

urlpatterns = [
    path('', views.fiscal_dashboard, name='fiscal_dashboard'),
    path('update/<int:task_id>/<str:new_status>/', views.update_task_status, name='update_task_status'),
    path('summary/', views.fiscal_summary, name='fiscal_summary'),
    path('matrix/', views.fiscal_matrix, name='fiscal_matrix'),
]