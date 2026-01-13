"""
Alert notification system for DHT11 sensor alerts
Place this file in your DHT app directory: DHT/alerts.py
"""

from twilio.rest import Client
from django.core.mail import send_mail
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def send_phone_alert(message):
    """
    Make a phone call using Twilio when alert is triggered
    """
    try:
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)

        # Use the phone number from settings
        your_phone_number = settings.TWILIO_WHATSAPP_TO  # "+212694846424"
        twilio_phone_number = settings.TWILIO_WHATSAPP_FROM  # "+17077302758"

        call = client.calls.create(
            twiml=f'<Response><Say voice="alice" language="en-US">{message}</Say></Response>',
            to=your_phone_number,
            from_=twilio_phone_number
        )

        logger.info(f"Phone call initiated: {call.sid}")
        return True

    except Exception as e:
        logger.error(f"Error making phone call: {str(e)}")
        return False


def send_email_alert(subject, message):
    """
    Send email alert using Django's email backend
    """
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[settings.EMAIL_HOST_USER],  # Sending to yourself
            fail_silently=False,
        )
        logger.info(f"Email sent successfully: {subject}")
        return True

    except Exception as e:
        logger.error(f"Error sending email: {str(e)}")
        return False


def send_whatsapp_alert(message):
    """
    Send WhatsApp message using Twilio
    Note: For WhatsApp, you need to use the whatsapp: prefix
    """
    try:
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)

        # For WhatsApp, add the whatsapp: prefix
        whatsapp_from = f"whatsapp:{settings.TWILIO_WHATSAPP_FROM}"
        whatsapp_to = f"whatsapp:{settings.TWILIO_WHATSAPP_TO}"

        whatsapp_message = client.messages.create(
            body=message,
            from_=whatsapp_from,
            to=whatsapp_to
        )

        logger.info(f"WhatsApp message sent: {whatsapp_message.sid}")
        return True

    except Exception as e:
        logger.error(f"Error sending WhatsApp: {str(e)}")
        return False


def trigger_all_alerts(temperature, humidity, alert_type="THRESHOLD_EXCEEDED"):
    """
    Trigger all alert methods when sensor threshold is exceeded

    Args:
        temperature: Current temperature reading
        humidity: Current humidity reading
        alert_type: Type of alert (THRESHOLD_EXCEEDED, SENSOR_ERROR, etc.)
    """

    # Prepare messages
    email_subject = f"🚨 DHT11 Sensor Alert: {alert_type}"

    detailed_message = f"""
    Alert Type: {alert_type}
    
    Current Readings:
    - Temperature: {temperature}°C
    - Humidity: {humidity}%
    
    Please check your sensor system immediately.
    
    Time: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    """

    # For phone call, keep it short
    phone_message = f"Alert! Temperature is {temperature} degrees Celsius and humidity is {humidity} percent. Please check your sensor system."

    # For WhatsApp, medium length
    whatsapp_message = f"🚨 Sensor Alert!\n\nTemp: {temperature}°C\nHumidity: {humidity}%\n\nType: {alert_type}"

    # Send all alerts
    results = {
        'email': send_email_alert(email_subject, detailed_message),
        'phone': send_phone_alert(phone_message),
        'whatsapp': send_whatsapp_alert(whatsapp_message)
    }

    return results