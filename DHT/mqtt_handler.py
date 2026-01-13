"""
MQTT Handler with integrated alert system
Place this in your DHT app directory: DHT/mqtt_handler.py
"""

import paho.mqtt.client as mqtt
from django.conf import settings
import json
import logging
from .alerts import trigger_all_alerts  # Import the alert system

logger = logging.getLogger(__name__)

# Define your threshold values
TEMPERATURE_THRESHOLD_HIGH = 30  # °C
TEMPERATURE_THRESHOLD_LOW = 15  # °C
HUMIDITY_THRESHOLD_HIGH = 80  # %
HUMIDITY_THRESHOLD_LOW = 30  # %


def check_thresholds(temperature, humidity):
    """
    Check if sensor readings exceed thresholds
    Returns tuple: (alert_triggered, alert_message)
    """
    alerts = []

    if temperature > TEMPERATURE_THRESHOLD_HIGH:
        alerts.append(f"High temperature: {temperature}°C (threshold: {TEMPERATURE_THRESHOLD_HIGH}°C)")
    elif temperature < TEMPERATURE_THRESHOLD_LOW:
        alerts.append(f"Low temperature: {temperature}°C (threshold: {TEMPERATURE_THRESHOLD_LOW}°C)")

    if humidity > HUMIDITY_THRESHOLD_HIGH:
        alerts.append(f"High humidity: {humidity}% (threshold: {HUMIDITY_THRESHOLD_HIGH}%)")
    elif humidity < HUMIDITY_THRESHOLD_LOW:
        alerts.append(f"Low humidity: {humidity}% (threshold: {HUMIDITY_THRESHOLD_LOW}%)")

    if alerts:
        return True, " | ".join(alerts)
    return False, None


def on_connect(client, userdata, flags, rc):
    """Callback when connected to MQTT broker"""
    if rc == 0:
        logger.info("Connected to MQTT Broker!")
        client.subscribe(settings.MQTT_TOPIC_SUBSCRIBE)
        logger.info(f"Subscribed to topic: {settings.MQTT_TOPIC_SUBSCRIBE}")
    else:
        logger.error(f"Failed to connect, return code {rc}")


def on_message(client, userdata, msg):
    """
    Callback when message is received from MQTT broker
    This is where you handle incoming sensor data and trigger alerts
    """
    try:
        # Parse the incoming message
        payload = json.loads(msg.payload.decode())
        temperature = float(payload.get('temperature', 0))
        humidity = float(payload.get('humidity', 0))

        logger.info(f"Received - Temp: {temperature}°C, Humidity: {humidity}%")

        # Check if thresholds are exceeded
        alert_triggered, alert_message = check_thresholds(temperature, humidity)

        if alert_triggered:
            logger.warning(f"ALERT TRIGGERED: {alert_message}")

            # Trigger all alert methods (email, phone call, WhatsApp)
            results = trigger_all_alerts(
                temperature=temperature,
                humidity=humidity,
                alert_type="THRESHOLD_EXCEEDED"
            )

            logger.info(f"Alert results: {results}")

            # Optionally publish alert to MQTT topic
            alert_payload = {
                'alert': True,
                'message': alert_message,
                'temperature': temperature,
                'humidity': humidity,
                'notifications_sent': results
            }
            client.publish(
                settings.MQTT_TOPIC_PUBLISH,
                json.dumps(alert_payload)
            )

        # Save to database (if you have a model)
        # from .models import SensorReading
        # SensorReading.objects.create(
        #     temperature=temperature,
        #     humidity=humidity,
        #     alert_triggered=alert_triggered
        # )

    except json.JSONDecodeError as e:
        logger.error(f"Error decoding JSON: {e}")
    except Exception as e:
        logger.error(f"Error processing message: {e}")


def start_mqtt_client():
    """
    Start the MQTT client
    Call this function when Django starts (e.g., in AppConfig.ready())
    """
    client = mqtt.Client(settings.MQTT_CLIENT_ID)

    # Assign callbacks
    client.on_connect = on_connect
    client.on_message = on_message

    # Optional: Set authentication if needed
    # if hasattr(settings, 'MQTT_USERNAME'):
    #     client.username_pw_set(settings.MQTT_USERNAME, settings.MQTT_PASSWORD)

    try:
        client.connect(settings.MQTT_BROKER, settings.MQTT_PORT, 60)
        client.loop_start()  # Start the loop in a separate thread
        logger.info("MQTT client started successfully")
        return client
    except Exception as e:
        logger.error(f"Failed to start MQTT client: {e}")
        return None