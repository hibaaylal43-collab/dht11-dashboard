from django.urls import path
from . import views

urlpatterns = [
    # ================= AUTH =================
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile_view, name="profile"),

    # ================= PAGES =================
    path("", views.index, name="dashboard"),
    path("index/", views.index_view, name="index"),
    path("dashboard/", views.dashboard, name="dashboard_alt"),
    path("value/", views.value_view, name="value"),
    path("history/", views.history, name="history"),
    path("incidents-history/", views.incidents_history, name="incidents_history"),
    path("archive-incidents/", views.archive_incidents, name="archive_incidents"),

    # Graph pages
    path("graph_temp/", views.graph_temp, name="graph_temp"),
    path("graph_hum/", views.graph_hum, name="graph_hum"),

    # ================= DASHBOARD APIs =================
    path("api/latest/", views.api_latest, name="api_latest"),
    path("api/stats/", views.api_stats, name="api_stats"),

    # Graph APIs
    path("api/temp/", views.api_temp, name="api_temp"),
    path("api/hum/", views.api_hum, name="api_hum"),

    # ================= IOT INPUT =================
    path("api/post/", views.api_post, name="api_post"),
    path("manual_data_entry/", views.manual_data_entry, name="manual_data_entry"),

    # ================= INCIDENTS + COMMENTS =================
    path("api/incidents/status/", views.incident_status, name="incident_status"),
    path("api/incidents/active/", views.api_incidents_active, name="api_incidents_active"),
    path("api/incidents/archived/", views.api_incidents_archived, name="api_incidents_archived"),
    path("api/incident/add-comment/", views.add_incident_comment, name="add_incident_comment"),
    path("api/incident/comments/", views.get_incident_comments, name="get_incident_comments"),

    # ================= ALERTS =================
    path("api/alerts/check/", views.check_and_send_alerts, name="check_alerts"),
    path("api/alerts/mark-seen/", views.mark_alert_seen, name="mark_alert_seen"),
    # (optional but recommended if your JS calls it)
    # path("api/alerts/status/", views.get_alert_status, name="alert_status"),

    # ================= THRESHOLDS =================
    path("api/thresholds/", views.api_thresholds_get, name="api_thresholds_get"),
    path("api/thresholds/update/", views.api_thresholds_update, name="api_thresholds_update"),

    # ================= EXPORTS =================
    path("download_csv/", views.download_csv, name="download_csv"),
    path("download_incidents_excel/", views.download_incidents_excel, name="download_incidents_excel"),
]
