from django.apps import AppConfig

class InboxConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.inbox'

    def ready(self):
        # C'est ici qu'on charge les signaux au démarrage
        import apps.inbox.signals