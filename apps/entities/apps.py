from django.apps import AppConfig

class EntitiesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.entities'

    def ready(self):
        # C'est ici que l'on active l'écoute des signaux
        import apps.entities.signals