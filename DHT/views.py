import csv
import json
import datetime

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Avg

from openpyxl import Workbook

from django.conf import settings
from django.core.mail import send_mail

from .models import Dht11, Incident, ArchiveIncident, Alert, ThresholdConfig


# ========================= EMAIL ALERTS =========================
EMAIL_TO = ["hiba.aylal.23@ump.ac.ma"]
EMAIL_COOLDOWN_SECONDS = 60  # send max 1 email/min while abnormal


def send_alert_email_if_needed(temp, hum, now):
    """
    Sends email when temperature is outside thresholds.
    Anti-spam: max 1 email per EMAIL_COOLDOWN_SECONDS while incident is active.
    Uses Incident.derniere_alerte as "last email sent time".
    """
    cfg = ThresholdConfig.get_solo()
    low_min, high_max = cfg.min_temp, cfg.max_temp

    abnormal = temp is not None and (temp < low_min or temp > high_max)
    if not abnormal:
        return

    incident = Incident.objects.filter(actif=True).order_by("-date_debut").first()

    # if no incident yet, we still want to email immediately (incident will be created by handle_temp_incident)
    should_send = incident is None

    if incident is not None:
        if incident.derniere_alerte is None:
            should_send = True
        else:
            should_send = (now - incident.derniere_alerte).total_seconds() >= EMAIL_COOLDOWN_SECONDS

    if not should_send:
        return

    subject = "🚨 Alerte IoT : Température hors marge"
    message = (
        f"Température: {temp} °C\n"
        f"Humidité: {hum} %\n"
        f"Marge autorisée: {low_min}–{high_max} °C\n"
        f"Date: {now.strftime('%Y-%m-%d %H:%M:%S')}\n"
    )

    send_mail(subject, message, settings.EMAIL_HOST_USER, EMAIL_TO, fail_silently=False)

    # update last email time (if incident exists already)
    inc = Incident.objects.filter(actif=True).order_by("-date_debut").first()
    if inc:
        inc.derniere_alerte = now
        inc.save(update_fields=["derniere_alerte"])


# ========================= INCIDENT ENGINE (DYNAMIC THRESHOLDS) =========================
def handle_temp_incident(temp: float):
    """
    Uses DB thresholds (ThresholdConfig).
    If temp out of [min..max] => create/increment active incident.
    If back normal => close + archive.
    """
    cfg = ThresholdConfig.get_solo()
    low_min = cfg.min_temp
    high_max = cfg.max_temp

    incident = Incident.objects.filter(actif=True).order_by("-date_debut").first()
    abnormal = (temp is not None) and (temp < low_min or temp > high_max)

    if abnormal:
        if incident:
            incident.compteur += 1
            incident.last_increment = timezone.now()
            incident.save()
        else:
            Incident.objects.create(compteur=1, last_increment=timezone.now(), actif=True)
    else:
        if incident:
            incident.actif = False
            incident.date_fin = timezone.now()
            incident.save()

            ArchiveIncident.objects.create(
                date_debut=incident.date_debut,
                date_fin=incident.date_fin,
                compteur=incident.compteur,

                nom_op1=incident.nom_op1,
                op1_checked=incident.op1_checked,
                op1_comment=incident.op1_comment or "",

                nom_op2=incident.nom_op2,
                op2_checked=incident.op2_checked,
                op2_comment=incident.op2_comment or "",

                nom_op3=incident.nom_op3,
                op3_checked=incident.op3_checked,
                op3_comment=incident.op3_comment or "",

                user_comments=incident.user_comments or "",
            )


# ========================= AUTH =========================
def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            next_url = request.GET.get("next", "/")
            return redirect(next_url)

        return render(request, "login.html", {"error": "Nom d'utilisateur ou mot de passe incorrect"})

    return render(request, "login.html")


def logout_view(request):
    logout(request)
    return redirect("login")


@login_required(login_url="/login/")
def profile_view(request):
    return render(request, "profile.html", {"user": request.user})


# ========================= PAGES =========================
@login_required(login_url="/login/")
def index(request):
    return render(request, "dashboard.html")


@login_required(login_url="/login/")
def index_view(request):
    return render(request, "dashboard.html")


@login_required(login_url="/login/")
def dashboard(request):
    return render(request, "dashboard.html")


@login_required(login_url="/login/")
def history(request):
    mesures = Dht11.objects.all().order_by("-dt")[:50]
    return render(request, "history.html", {"mesures": mesures})


@login_required(login_url="/login/")
def incidents_history(request):
    return render(request, "incidents-history.html")


@login_required(login_url="/login/")
def archive_incidents(request):
    archives = ArchiveIncident.objects.all().order_by("-date_debut")
    return render(request, "archives_incidents.html", {"archives": archives})


@login_required(login_url="/login/")
def graph_temp(request):
    return render(request, "graph_temp.html")


@login_required(login_url="/login/")
def graph_hum(request):
    return render(request, "graph_hum.html")


@login_required(login_url="/login/")
def value_view(request):
    last = Dht11.objects.order_by("-dt").first()
    valeurs = None
    if last:
        valeurs = {
            "temp": last.temp,
            "hum": last.hum,
            "date": last.dt.strftime("%Y-%m-%d %H:%M:%S") if last.dt else "--",
        }
    return render(request, "value.html", {"valeurs": valeurs})


# ========================= GRAPH APIs =========================
@login_required(login_url="/login/")
def api_temp(request):
    data = Dht11.objects.all().order_by("dt")
    return JsonResponse({
        "labels": [m.dt.strftime("%Y-%m-%d %H:%M") if m.dt else "" for m in data],
        "values": [m.temp for m in data],
    })


@login_required(login_url="/login/")
def api_hum(request):
    data = Dht11.objects.all().order_by("dt")
    return JsonResponse({
        "labels": [m.dt.strftime("%Y-%m-%d %H:%M") if m.dt else "" for m in data],
        "values": [m.hum for m in data],
    })


# ========================= THRESHOLDS APIs =========================
@login_required(login_url="/login/")
def api_thresholds_get(request):
    cfg = ThresholdConfig.get_solo()
    return JsonResponse({
        "min_temp": cfg.min_temp,
        "max_temp": cfg.max_temp,
        "updated_at": cfg.updated_at.isoformat() if getattr(cfg, "updated_at", None) else None,
        "updated_by": cfg.updated_by.username if getattr(cfg, "updated_by", None) else None,
    })


@csrf_exempt
@require_http_methods(["POST"])
@login_required(login_url="/login/")
def api_thresholds_update(request):
    if not request.user.is_staff:
        return JsonResponse({"success": False, "error": "Forbidden"}, status=403)

    try:
        data = json.loads(request.body.decode("utf-8"))
        min_temp = float(data.get("min_temp"))
        max_temp = float(data.get("max_temp"))

        if min_temp >= max_temp:
            return JsonResponse({"success": False, "error": "min_temp must be < max_temp"}, status=400)

        cfg = ThresholdConfig.get_solo()
        cfg.min_temp = min_temp
        cfg.max_temp = max_temp
        cfg.updated_by = request.user
        cfg.save()

        # ✅ Re-evaluate incident immediately using the latest measurement
        last = Dht11.objects.order_by("-dt").first()
        if last and last.temp is not None:
            handle_temp_incident(float(last.temp))

        return JsonResponse({"success": True, "min_temp": cfg.min_temp, "max_temp": cfg.max_temp})
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=400)


# ========================= DASHBOARD APIs =========================
@login_required(login_url="/login/")
def api_latest(request):
    last = Dht11.objects.order_by("-dt").first()
    if not last:
        return JsonResponse({"temperature": "--", "humidity": "--", "date": "--"})
    return JsonResponse({
        "temperature": last.temp,
        "humidity": last.hum,
        "date": last.dt.strftime("%Y-%m-%d %H:%M:%S") if last.dt else "--",
    })


@login_required(login_url="/login/")
def api_stats(request):
    total = Dht11.objects.count()
    aggr = Dht11.objects.aggregate(temp_moy=Avg("temp"), hum_moy=Avg("hum"))
    incident = Incident.objects.filter(actif=True).order_by("-date_debut").first()
    cfg = ThresholdConfig.get_solo()

    return JsonResponse({
        "total": total,
        "temp_moy": round(aggr["temp_moy"], 2) if aggr["temp_moy"] is not None else "--",
        "hum_moy": round(aggr["hum_moy"], 2) if aggr["hum_moy"] is not None else "--",
        "incident_actif": bool(incident),
        "incident_compteur": incident.compteur if incident else 0,
        "incident_date_debut": incident.date_debut.isoformat() if incident else None,
        "thr_min": cfg.min_temp,
        "thr_max": cfg.max_temp,
    })


# ========================= IOT POST (NO LOGIN) =========================
@csrf_exempt
@require_http_methods(["POST"])
def api_post(request):
    """
    Endpoint for ESP / external device. No login required.
    Saves DHT data, updates incident, sends email if needed.
    """
    try:
        data = json.loads(request.body.decode("utf-8"))
        temp = float(data.get("temp"))
        hum = float(data.get("hum"))

        dht = Dht11.objects.create(temp=temp, hum=hum)

        # incident logic
        handle_temp_incident(temp)

        # ✅ email alert logic (dynamic thresholds)
        send_alert_email_if_needed(temp, hum, timezone.now())

        return JsonResponse({"success": True, "id": dht.id})
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# ========================= MANUAL ENTRY (LOGIN) =========================
@csrf_exempt
@require_http_methods(["POST"])
def manual_data_entry(request):
    """
    Endpoint used by dashboard manual simulation.
    Requires authentication.
    """
    if not request.user.is_authenticated:
        return JsonResponse({"success": False, "error": "Non authentifié"}, status=401)

    try:
        if request.content_type and "application/json" in request.content_type:
            data = json.loads(request.body.decode("utf-8"))
            temp = data.get("temp")
            hum = data.get("hum")
        else:
            temp = request.POST.get("temperature")
            hum = request.POST.get("humidity")

        if temp is None or hum is None:
            return JsonResponse({"success": False, "error": "Valeurs manquantes"}, status=400)

        dht = Dht11.objects.create(temp=float(temp), hum=float(hum))

        # incident logic
        handle_temp_incident(dht.temp)

        # ✅ email alert logic
        send_alert_email_if_needed(dht.temp, dht.hum, timezone.now())

        return JsonResponse({
            "success": True,
            "id": dht.id,
            "temperature": dht.temp,
            "humidity": dht.hum,
            "date": dht.dt.strftime("%Y-%m-%d %H:%M:%S") if dht.dt else "--",
        })
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=500)


# ========================= INCIDENT STATUS =========================
@login_required(login_url="/login/")
def incident_status(request):
    incident = Incident.objects.filter(actif=True).order_by("-date_debut").first()
    if incident:
        return JsonResponse({
            "incident_actif": True,
            "incident_id": incident.id,
            "compteur": incident.compteur,
            "date_debut": incident.date_debut.isoformat(),
        })
    return JsonResponse({"incident_actif": False, "compteur": 0})


@login_required(login_url="/login/")
def api_incidents_active(request):
    incidents = Incident.objects.filter(actif=True).order_by("-date_debut")
    return JsonResponse({
        "incidents": [{
            "id": inc.id,
            "date_debut": inc.date_debut.isoformat(),
            "date_fin": inc.date_fin.isoformat() if inc.date_fin else None,
            "compteur": inc.compteur,
            "actif": inc.actif,
            "user_comments": inc.user_comments or "",
        } for inc in incidents]
    })


@login_required(login_url="/login/")
def api_incidents_archived(request):
    archives = ArchiveIncident.objects.all().order_by("-date_debut")
    return JsonResponse({
        "incidents": [{
            "id": inc.id,
            "date_debut": inc.date_debut.isoformat(),
            "date_fin": inc.date_fin.isoformat() if inc.date_fin else None,
            "compteur": inc.compteur,
            "actif": False,
            "user_comments": inc.user_comments or "",
        } for inc in archives]
    })


# ========================= COMMENTS =========================
@csrf_exempt
@require_http_methods(["POST"])
def add_incident_comment(request):
    if not request.user.is_authenticated:
        return JsonResponse({"success": False, "error": "Non authentifié"}, status=401)

    try:
        data = json.loads(request.body.decode("utf-8"))
        author = (data.get("author") or request.user.username).strip()
        comment_text = (data.get("comment") or "").strip()
        timestamp = data.get("timestamp") or timezone.now().isoformat()

        if not comment_text:
            return JsonResponse({"success": False, "error": "Commentaire vide"}, status=400)

        incident = Incident.objects.filter(actif=True).order_by("-date_debut").first()
        if not incident:
            return JsonResponse({"success": False, "error": "Aucun incident actif"}, status=404)

        new_comment = {"author": author, "comment": comment_text, "timestamp": timestamp}

        comments = []
        if incident.user_comments:
            try:
                comments = json.loads(incident.user_comments)
            except Exception:
                comments = []

        comments.append(new_comment)
        incident.user_comments = json.dumps(comments, ensure_ascii=False)
        incident.save()

        return JsonResponse({"success": True, "comment": new_comment})
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=500)


@login_required(login_url="/login/")
def get_incident_comments(request):
    incident = Incident.objects.filter(actif=True).order_by("-date_debut").first()
    if not incident:
        return JsonResponse({"comments": []})

    comments = []
    if incident.user_comments:
        try:
            comments = json.loads(incident.user_comments)
        except Exception:
            comments = []

    return JsonResponse({"comments": comments})


# ========================= ALERTS (EVERY 10s UNTIL NORMAL OR VU) =========================
@login_required(login_url="/login/")
def check_and_send_alerts(request):
    """
    Every 10s while incident active and not VU:
    - Op1 always alerts
    - Op2 starts after 30s (Op1 continues)
    - Op3 starts after 60s (Op1+Op2 continue)
    Continues until temp back normal (incident closed) OR VU pressed.
    """
    try:
        incident = Incident.objects.filter(actif=True).order_by("-date_debut").first()
        if not incident:
            return JsonResponse({"has_incident": False, "alerts": []})

        if incident.alerte_vu:
            return JsonResponse({"has_incident": True, "alerte_vu": True, "alerts": []})

        now = timezone.now()
        elapsed = (now - incident.date_debut).total_seconds()

        # throttle to 10s
        if incident.derniere_alerte:
            if (now - incident.derniere_alerte).total_seconds() < 10:
                return JsonResponse({"has_incident": True, "alerte_vu": False, "alerts": []})

        if elapsed >= 30:
            incident.alerte_op2_active = True
        if elapsed >= 60:
            incident.alerte_op3_active = True

        def cycle_1_to_3(count):
            return (count % 3) + 1

        alerts = []

        alerts.append({
            "operateur": 1,
            "message": f"🚨 INCIDENT - Op1 alerte {cycle_1_to_3(incident.alerte_op1_count)}/3 (toutes les 10s)",
            "compteur": incident.compteur,
            "temps_ecoule": int(elapsed),
        })
        incident.alerte_op1_count += 1

        if incident.alerte_op2_active:
            alerts.append({
                "operateur": 2,
                "message": f"🚨 ESCALADE - Op2 alerte {cycle_1_to_3(incident.alerte_op2_count)}/3 (toutes les 10s)",
                "compteur": incident.compteur,
                "temps_ecoule": int(elapsed),
            })
            incident.alerte_op2_count += 1

        if incident.alerte_op3_active:
            alerts.append({
                "operateur": 3,
                "message": f"🚨 ESCALADE - Op3 alerte {cycle_1_to_3(incident.alerte_op3_count)}/3 (toutes les 10s)",
                "compteur": incident.compteur,
                "temps_ecoule": int(elapsed),
            })
            incident.alerte_op3_count += 1

        incident.derniere_alerte = now
        incident.save()

        return JsonResponse({
            "has_incident": True,
            "alerte_vu": False,
            "temps_ecoule": int(elapsed),
            "alerts": alerts,
        })
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def mark_alert_seen(request):
    if not request.user.is_authenticated:
        return JsonResponse({"success": False, "error": "Non authentifié"}, status=401)

    try:
        incident = Incident.objects.filter(actif=True).order_by("-date_debut").first()
        if not incident:
            return JsonResponse({"success": False, "error": "Aucun incident actif"}, status=404)

        incident.alerte_vu = True
        incident.save(update_fields=["alerte_vu"])
        return JsonResponse({"success": True})
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=500)


# ========================= EXPORTS =========================
@login_required(login_url="/login/")
def download_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="dht11_data.csv"'
    writer = csv.writer(response)
    writer.writerow(["ID", "Température", "Humidité", "Date"])

    for d in Dht11.objects.all():
        writer.writerow([d.id, d.temp, d.hum, d.dt])

    return response


@login_required(login_url="/login/")
def download_incidents_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Incidents"

    ws.append(["ID", "Date Début", "Date Fin", "Compteur"])

    for inc in list(Incident.objects.all()) + list(ArchiveIncident.objects.all()):
        ws.append([inc.id, inc.date_debut, getattr(inc, "date_fin", ""), inc.compteur])

    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = 'attachment; filename="incidents.xlsx"'
    wb.save(response)
    return response
