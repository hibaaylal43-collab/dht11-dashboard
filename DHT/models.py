from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    niveau_hierarchie = models.PositiveSmallIntegerField(default=1)
    poste = models.CharField(max_length=100, default="Opérateur")

    def __str__(self):
        return f"{self.user.username} - {self.poste}"


class ThresholdConfig(models.Model):
    """Single-row config for incident thresholds."""
    min_temp = models.FloatField(default=2.0)
    max_temp = models.FloatField(default=8.0)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"Thresholds: {self.min_temp}–{self.max_temp} °C"

    @staticmethod
    def get_solo():
        obj = ThresholdConfig.objects.first()
        if not obj:
            obj = ThresholdConfig.objects.create(min_temp=2.0, max_temp=8.0)
        return obj


class Dht11(models.Model):
    temp = models.FloatField(null=True, blank=True)
    hum = models.FloatField(null=True, blank=True)
    dt = models.DateTimeField(auto_now_add=True, null=True, blank=True)  # keep nullable for old rows

    class Meta:
        ordering = ["-dt"]

    def __str__(self):
        return f"{self.dt} -> T={self.temp}°C, H={self.hum}%"


class Incident(models.Model):
    date_debut = models.DateTimeField(auto_now_add=True)
    date_fin = models.DateTimeField(null=True, blank=True)

    compteur = models.IntegerField(default=0)
    last_increment = models.DateTimeField(null=True, blank=True)
    actif = models.BooleanField(default=True)

    # Ops fields (optional)
    nom_op1 = models.CharField(max_length=200, blank=True, default="")
    op1_checked = models.BooleanField(default=False)
    op1_comment = models.TextField(blank=True, default="")

    nom_op2 = models.CharField(max_length=200, blank=True, default="")
    op2_checked = models.BooleanField(default=False)
    op2_comment = models.TextField(blank=True, default="")

    nom_op3 = models.CharField(max_length=200, blank=True, default="")
    op3_checked = models.BooleanField(default=False)
    op3_comment = models.TextField(blank=True, default="")

    # Comments stored as JSON string
    user_comments = models.TextField(blank=True, default="")

    # Alerts state (UI alerts)
    alerte_vu = models.BooleanField(default=False)
    alerte_op1_count = models.IntegerField(default=0)
    alerte_op2_count = models.IntegerField(default=0)
    alerte_op3_count = models.IntegerField(default=0)
    alerte_op2_active = models.BooleanField(default=False)
    alerte_op3_active = models.BooleanField(default=False)

    # ✅ used to throttle ALERTS (every 10s) in /api/alerts/check/
    derniere_alerte = models.DateTimeField(null=True, blank=True)

    # ✅ used to throttle EMAILS (anti-spam)
    last_email_sent = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-date_debut"]

    def __str__(self):
        return f"Incident {self.id} - Compteur: {self.compteur}"


class ArchiveIncident(models.Model):
    date_debut = models.DateTimeField(default=timezone.now)
    date_fin = models.DateTimeField(default=timezone.now)
    compteur = models.IntegerField(default=0)

    nom_op1 = models.CharField(max_length=200, blank=True, default="")
    op1_checked = models.BooleanField(default=False)
    op1_comment = models.TextField(blank=True, default="")

    nom_op2 = models.CharField(max_length=200, blank=True, default="")
    op2_checked = models.BooleanField(default=False)
    op2_comment = models.TextField(blank=True, default="")

    nom_op3 = models.CharField(max_length=200, blank=True, default="")
    op3_checked = models.BooleanField(default=False)
    op3_comment = models.TextField(blank=True, default="")

    user_comments = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-date_debut"]

    def __str__(self):
        return f"Archive Incident {self.id} - Compteur: {self.compteur}"


class Alert(models.Model):
    TYPE_CHOICES = [("TEMP", "Température"), ("HUM", "Humidité")]
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    value = models.FloatField()
    message = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.type} - {self.message}"
