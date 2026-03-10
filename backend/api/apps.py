#apps.py
from django.apps import AppConfig

class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'
    def ready(self):
        # import signals here to avoid app registry issues
        try:
            import api.signals  # noqa
        except Exception:
            pass




    

