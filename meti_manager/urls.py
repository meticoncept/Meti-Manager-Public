from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from apps.core import views as core_views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # ACCUEIL -> Tableau de Bord
    path('', core_views.dashboard, name='dashboard'),

    path('settings/cabinet/', core_views.edit_fiduciary, name='fiduciary_edit'),
    
    # CLIENTS -> AJOUTEZ 'clients/' DEVANT le include !
    # Si vous avez path('', include('apps.entities.urls')), C'EST L'ERREUR.
    path('clients/', include('apps.entities.urls')),
    
    path('fiscal/', include('apps.fiscal.urls')),
    path('legal/', include('apps.legal.urls')),
    path('automation/', include('apps.automation.urls')),
    path("__reload__/", include("django_browser_reload.urls")),
    path('compliance/', include('apps.aml.urls')),
    path('inbox/', include('apps.inbox.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)