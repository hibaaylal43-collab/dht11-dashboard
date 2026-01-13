from django.apps import AppConfig


class DhtConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'DHT'


"""
DHT App Configuration
Place this in: DHT/apps.py
This will auto-start the MQTT client when Django starts
"""

from django.apps import AppConfig


class DhtConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'DHT'

    def ready(self):
        """
        This method is called when Django starts
        Use it to start the MQTT client
        """
        import sys

        # Only start MQTT client when running the server, not during migrations
        if 'runserver' in sys.argv or 'gunicorn' in sys.argv[0]:
            try:
                from .mqtt_handler import start_mqtt_client
                start_mqtt_client()
                print("✓ MQTT client started successfully")
            except Exception as e:
                print(f"✗ Error starting MQTT client: {e}")