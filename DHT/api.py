from rest_framework import generics
from django.utils import timezone
from django.conf import settings
from django.core.mail import send_mail

from .models import Dht11, Incident, ArchiveIncident, ThresholdConfig
from .serializers import DHT11serialize


EMAIL_TO = ["hiba.aylal.23@ump.ac.ma"]   # <-- change to your email
EMAIL_COOLDOWN_SECONDS = 60             # <-- send max 1 email/min while abnormal



class Dhtviews(generics.CreateAPIView):

    queryset = Dht11.objects.all()
    serializer_class = DHT11serialize

    def perform_create(self, serializer):
        instance = serializer.save()
        temp = instance.temp
        hum = instance.hum
        now = timezone.now()

        # ✅ dynamic thresholds from DB (admin editable)
        cfg = ThresholdConfig.get_solo()
        low_min = cfg.min_temp
        high_max = cfg.max_temp

        incident = Incident.objects.filter(actif=True).order_by("-date_debut").first()
        abnormal = (temp is not None) and (temp < low_min or temp > high_max)

        if abnormal:
            # create or update incident
            if not incident:
                incident = Incident.objects.create(
                    compteur=1,
                    last_increment=now,
                    actif=True,
                    derniere_alerte=None,   # we will reuse this as "last email sent time"
                    alerte_vu=False
                )
                should_email = True  # always email on incident start
            else:
                incident.compteur += 1
                incident.last_increment = now

                # anti-spam: send at most once per cooldown while abnormal
                if incident.derniere_alerte is None:
                    should_email = True
                else:
                    dt = (now - incident.derniere_alerte).total_seconds()
                    should_email = dt >= EMAIL_COOLDOWN_SECONDS

            # send email if needed
            if should_email:
                subject = "🚨 Alerte IoT : Température hors marge"
                message = (
                    f"Température: {temp} °C\n"
                    f"Humidité: {hum} %\n"
                    f"Marge autorisée: {low_min} – {high_max} °C\n"
                    f"Date: {now.strftime('%Y-%m-%d %H:%M:%S')}\n"
                    f"Compteur incident: {incident.compteur}\n"
                )

                try:
                    send_mail(
                        subject,
                        message,
                        settings.EMAIL_HOST_USER,
                        EMAIL_TO,
                        fail_silently=False,
                    )
                    incident.derniere_alerte = now  # store last email time
                except Exception as e:
                    # don't crash the API if mail fails
                    print("EMAIL ERROR:", e)

            incident.save()

        else:
            # back to normal => close + archive
            if incident:
                incident.actif = False
                incident.date_fin = now
                incident.save()

                ArchiveIncident.objects.create(
                    date_debut=incident.date_debut,
                    date_fin=incident.date_fin,
                    compteur=incident.compteur,
                    user_comments=incident.user_comments or "",
                    nom_op1=incident.nom_op1,
                    op1_checked=incident.op1_checked,
                    op1_comment=incident.op1_comment or "",
                    nom_op2=incident.nom_op2,
                    op2_checked=incident.op2_checked,
                    op2_comment=incident.op2_comment or "",
                    nom_op3=incident.nom_op3,
                    op3_checked=incident.op3_checked,
                    op3_comment=incident.op3_comment or "",
                )
