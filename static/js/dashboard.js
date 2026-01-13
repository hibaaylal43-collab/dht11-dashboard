function $(id) { return document.getElementById(id); }

// ================= CSRF =================
function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== "") {
    const cookies = document.cookie.split(";");
    for (let c of cookies) {
      c = c.trim();
      if (c.substring(0, name.length + 1) === (name + "=")) {
        cookieValue = decodeURIComponent(c.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}
const csrftoken = getCookie("csrftoken");

// ================= APIs =================
const API_LATEST = "/api/latest/";
const API_STATS = "/api/stats/";
const API_INCIDENT_STATUS = "/api/incidents/status/";
const API_GET_COMMENTS = "/api/incident/comments/";
const API_ADD_COMMENT = "/api/incident/add-comment/";
const API_ALERTS_CHECK = "/api/alerts/check/";
const API_MARK_SEEN = "/api/alerts/mark-seen/";
const API_MANUAL = "/manual_data_entry/";
const API_THRESHOLDS_GET = "/api/thresholds/";
const API_THRESHOLDS_UPDATE = "/api/thresholds/update/";

// Thresholds (loaded from backend)
let THR_MIN = 2.0;
let THR_MAX = 8.0;

// ================= SOUND (BEEP) =================
let audioCtx = null;

function playBeep() {
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const ctx = audioCtx;

    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "square";
    osc.frequency.value = 880;
    gain.gain.value = 0.12;

    osc.connect(gain);
    gain.connect(ctx.destination);

    osc.start();
    osc.stop(ctx.currentTime + 0.18);
  } catch (e) {
    // audio blocked until user interacts
  }
}

// Unlock audio after first user click (Chrome policy)
document.addEventListener("click", async () => {
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === "suspended") await audioCtx.resume();
  } catch (e) {}
}, { once: true });


// ================= TOAST (RED ALERTS) =================
function showToast(msg) {
  let box = document.getElementById("toast-box");
  if (!box) {
    box = document.createElement("div");
    box.id = "toast-box";
    box.style.position = "fixed";
    box.style.right = "20px";
    box.style.bottom = "20px";
    box.style.zIndex = "99999";
    document.body.appendChild(box);
  }

  const t = document.createElement("div");
  t.textContent = msg;

  t.style.background = "linear-gradient(135deg, #ff1e1e, #b30000)";
  t.style.color = "#fff";
  t.style.padding = "12px 14px";
  t.style.marginTop = "10px";
  t.style.borderRadius = "12px";
  t.style.maxWidth = "420px";
  t.style.fontWeight = "800";
  t.style.border = "1px solid rgba(255,255,255,0.35)";
  t.style.boxShadow = "0 12px 30px rgba(255,0,0,.35)";

  box.appendChild(t);
  setTimeout(() => t.remove(), 9000);
}


// ================= ONLINE/OFFLINE =================
function setOnline() {
  const el = $("status");
  if (!el) return;
  el.textContent = "● En ligne";
  el.classList.add("status-online");
  el.classList.remove("status-offline");
}

function setOffline() {
  const el = $("status");
  if (!el) return;
  el.textContent = "● Hors ligne";
  el.classList.add("status-offline");
  el.classList.remove("status-online");
}


// ================= THRESHOLDS =================
async function loadThresholds() {
  try {
    const res = await fetch(API_THRESHOLDS_GET);
    if (!res.ok) return;
    const data = await res.json();

    THR_MIN = parseFloat(data.min_temp);
    THR_MAX = parseFloat(data.max_temp);

    // Optional admin UI inputs (if you added them)
    if ($("thr-min")) $("thr-min").value = THR_MIN;
    if ($("thr-max")) $("thr-max").value = THR_MAX;
    if ($("thr-status") && data.updated_at) {
      $("thr-status").textContent =
        `Dernière mise à jour: ${new Date(data.updated_at).toLocaleString("fr-FR")} (${data.updated_by || "?"})`;
    }
  } catch (e) {
    console.error("loadThresholds error", e);
  }
}

async function saveThresholds() {
  const minEl = $("thr-min");
  const maxEl = $("thr-max");
  if (!minEl || !maxEl) return;

  const min_temp = parseFloat(minEl.value);
  const max_temp = parseFloat(maxEl.value);

  if (isNaN(min_temp) || isNaN(max_temp)) return alert("Valeurs invalides.");
  if (min_temp >= max_temp) return alert("Min doit être inférieur à Max.");

  try {
    const res = await fetch(API_THRESHOLDS_UPDATE, {
      method: "POST",
      headers: {"Content-Type":"application/json", "X-CSRFToken": csrftoken},
      body: JSON.stringify({ min_temp, max_temp })
    });
    const data = await res.json();
    if (!res.ok || !data.success) throw new Error(data.error || `HTTP ${res.status}`);

    THR_MIN = data.min_temp;
    THR_MAX = data.max_temp;

    alert(`✅ Seuils mis à jour: ${THR_MIN} – ${THR_MAX} °C`);
    await loadThresholds();
  } catch (e) {
    alert("Erreur: " + e.message);
  }
}
window.saveThresholds = saveThresholds;


// ================= STATS =================
async function refreshStats() {
  try {
    const res = await fetch(API_STATS);
    if (!res.ok) return;
    const data = await res.json();

    if ($("total-records")) $("total-records").textContent = data.total ?? 0;
    if ($("avg-temp")) $("avg-temp").textContent = data.temp_moy !== "--" ? `${data.temp_moy} °C` : "--";
    if ($("avg-hum")) $("avg-hum").textContent = data.hum_moy !== "--" ? `${data.hum_moy} %` : "--";
  } catch (e) {
    console.error("refreshStats error", e);
  }
}


// ================= LATEST VALUES =================
async function refreshLatest() {
  try {
    const res = await fetch(API_LATEST);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();

    const temp = parseFloat(data.temperature);
    const hum = parseFloat(data.humidity);

    let time = "--";
    if (data.date) {
      try { time = new Date(data.date.replace(" ", "T")).toLocaleString("fr-FR"); }
      catch { time = data.date; }
    }

    if ($("current-temp")) $("current-temp").textContent = !isNaN(temp) ? temp.toFixed(1) + " °C" : "--";
    if ($("current-hum")) $("current-hum").textContent = !isNaN(hum) ? hum.toFixed(1) + " %" : "--";
    if ($("last-update")) $("last-update").textContent = time;
    if ($("last-update-hum")) $("last-update-hum").textContent = time;

    if ($("temp-alert")) {
      const ok = !isNaN(temp) && temp >= THR_MIN && temp <= THR_MAX;
      $("temp-alert").textContent = ok
        ? "✅ Température normale"
        : `🚨 Température hors plage (${THR_MIN}–${THR_MAX} °C)`;
      $("temp-alert").style.color = ok ? "green" : "red";
    }

    if ($("hum-alert")) {
      const ok = !isNaN(hum) && hum >= 30 && hum <= 70;
      $("hum-alert").textContent = ok ? "✅ Humidité normale" : "⚠️ Humidité hors plage";
      $("hum-alert").style.color = ok ? "green" : "orange";
    }

    setOnline();
  } catch (e) {
    console.error("refreshLatest error", e);
    setOffline();
  }
}


// ================= INCIDENT DISPLAY (RED/GREEN + VU BUTTON) =================
async function updateIncidentDisplay() {
  const statusDiv = $("incident-status");
  const detailsDiv = $("incident-details");
  const commentsSection = $("comments-section");

  try {
    const res = await fetch(API_INCIDENT_STATUS);
    if (!res.ok) return;
    const data = await res.json();

    if (data.incident_actif) {
      const debut = new Date(data.date_debut);
      const now = new Date();
      const duree = Math.max(0, Math.round((now - debut) / 60000));

      // 🔴 RED banner
      if (statusDiv) {
        statusDiv.innerHTML = `🚨 <strong>INCIDENT EN COURS</strong><br>
Détecté il y a ${duree} minute(s) | Compteur: ${data.compteur}`;

        statusDiv.style.background = "linear-gradient(135deg, #ff1e1e, #b30000)";
        statusDiv.style.color = "white";
        statusDiv.style.padding = "15px";
        statusDiv.style.borderRadius = "10px";
        statusDiv.style.fontWeight = "bold";
        statusDiv.style.textAlign = "center";
        statusDiv.style.boxShadow = "0 10px 25px rgba(255,0,0,0.35)";
        statusDiv.style.border = "2px solid rgba(255,255,255,0.35)";
      }

      // Details + ✅ VU button
      if (detailsDiv) {
        detailsDiv.innerHTML = `
          <div style="background:#fff3cd;padding:15px;border-radius:10px;margin-top:12px;border-left:5px solid #ffc107;">
            <strong>📊 Détails de l'incident :</strong><br>
            🕐 Début : ${debut.toLocaleString('fr-FR')}<br>
            📊 Mesures hors plage : <strong>${data.compteur}</strong><br>
            🌡️ Plage autorisée : <strong>${THR_MIN}–${THR_MAX} °C</strong>
          </div>

          <div style="margin-top:16px;padding:18px;border-radius:12px;background:#ffe5e5;border-left:5px solid #ff1e1e;text-align:center;">
            <p style="margin:0 0 12px;font-weight:900;color:#b30000;">
              🚨 ALERTES ACTIVES (toutes les 10s) : Op1 → Op2 après 30s → Op3 après 60s
            </p>

            <button id="btn-vu" onclick="markAlertSeen()"
              style="background:linear-gradient(135deg,#28a745,#1e7e34);
              color:white;padding:14px 38px;border:none;border-radius:12px;
              font-size:18px;font-weight:900;cursor:pointer;
              box-shadow:0 10px 25px rgba(40,167,69,0.35);">
              ✅ VU - Arrêter les alertes
            </button>

            <p style="margin:10px 0 0;font-size:12px;color:#444;">
              Cliquez si un opérateur a pris connaissance de l'incident.
            </p>
          </div>
        `;
        detailsDiv.style.display = "block";
      }

      // Comments visible
      if (commentsSection) {
        commentsSection.style.display = "block";
        loadComments();
      }
      return;
    }

    // 🟢 GREEN no incident
    if (statusDiv) {
      statusDiv.innerHTML = "✅ <strong>Pas d'incident</strong>";
      statusDiv.style.background = "linear-gradient(135deg, #00b894, #009432)";
      statusDiv.style.color = "white";
      statusDiv.style.padding = "15px";
      statusDiv.style.borderRadius = "10px";
      statusDiv.style.fontWeight = "bold";
      statusDiv.style.textAlign = "center";
      statusDiv.style.boxShadow = "0 10px 25px rgba(0,184,148,0.35)";
      statusDiv.style.border = "2px solid rgba(255,255,255,0.35)";
    }

    if (detailsDiv) detailsDiv.style.display = "none";
    if (commentsSection) commentsSection.style.display = "none";

  } catch (e) {
    console.error("updateIncidentDisplay error", e);
  }
}


// ================= COMMENTS =================
async function loadComments() {
  const list = $("comments-list");
  if (!list) return;

  try {
    const res = await fetch(API_GET_COMMENTS);
    if (!res.ok) return;
    const data = await res.json();

    const comments = data.comments || [];
    if (comments.length === 0) {
      list.innerHTML = `<div style="color:#666;font-style:italic;">Aucun commentaire.</div>`;
      return;
    }

    list.innerHTML = comments.map(c => {
      const t = c.timestamp ? new Date(c.timestamp).toLocaleString("fr-FR") : "";
      return `
        <div style="background:#fff;border:1px solid #eee;padding:12px;border-radius:10px;margin-bottom:10px;">
          <div style="font-weight:800;color:#333;">${c.author || "Anonyme"}
            <span style="font-weight:400;color:#999;">— ${t}</span>
          </div>
          <div style="margin-top:6px;color:#444;">${c.comment || ""}</div>
        </div>
      `;
    }).join("");
  } catch (e) {
    console.error("loadComments error", e);
  }
}

async function addComment() {
  const textarea = $("comment-text");
  if (!textarea) return;

  const comment = textarea.value.trim();
  if (!comment) return alert("Commentaire vide.");

  try {
    const res = await fetch(API_ADD_COMMENT, {
      method: "POST",
      headers: {"Content-Type":"application/json", "X-CSRFToken": csrftoken},
      body: JSON.stringify({ comment, timestamp: new Date().toISOString() })
    });

    const data = await res.json();
    if (!res.ok || !data.success) throw new Error(data.error || "Erreur");

    textarea.value = "";
    loadComments();
  } catch (e) {
    alert("Erreur commentaire: " + e.message);
  }
}
window.addComment = addComment;


// ================= VU BUTTON =================
async function markAlertSeen() {
  try {
    const res = await fetch(API_MARK_SEEN, {
      method: "POST",
      headers: {"Content-Type":"application/json", "X-CSRFToken": csrftoken},
      body: JSON.stringify({ operateur: "dashboard" })
    });

    const data = await res.json();
    if (!res.ok || !data.success) throw new Error(data.error || "Erreur");

    // disable button if exists
    const btn = $("btn-vu");
    if (btn) {
      btn.disabled = true;
      btn.textContent = "✅ Vu (alertes arrêtées)";
      btn.style.background = "gray";
      btn.style.cursor = "not-allowed";
      btn.style.boxShadow = "none";
    }
  } catch (e) {
    alert("Erreur VU: " + e.message);
  }
}
window.markAlertSeen = markAlertSeen;


// ================= ALERT POLL (RED + SOUND) =================
async function pollAlerts() {
  try {
    const res = await fetch(API_ALERTS_CHECK);
    if (!res.ok) return;
    const data = await res.json();

    if (!data.has_incident) return;
    if (data.alerte_vu) return;
    if (!data.alerts || data.alerts.length === 0) return;

    data.alerts.forEach(a => {
      showToast(a.message + ` | compteur=${a.compteur} | t=${a.temps_ecoule}s`);
    });
    playBeep(); // one beep per batch
  } catch (e) {
    console.error("pollAlerts error", e);
  }
}


// ================= MANUAL SIMULATION =================
async function submitManualData() {
  const t = $("manual-temp")?.value;
  const h = $("manual-hum")?.value;
  if (!t || !h) return alert("Entrez temp et hum.");

  try {
    const res = await fetch(API_MANUAL, {
      method: "POST",
      headers: {"Content-Type":"application/json", "X-CSRFToken": csrftoken},
      body: JSON.stringify({ temp: t, hum: h })
    });
    const data = await res.json();
    if (!res.ok || !data.success) throw new Error(data.error || "Erreur");

    await refreshLatest();
    await refreshStats();
    await updateIncidentDisplay();
  } catch (e) {
    alert("Erreur saisie manuelle: " + e.message);
  }
}
window.submitManualData = submitManualData;


// ================= BOOT =================
async function boot() {
  await loadThresholds();
  await refreshLatest();
  await refreshStats();
  await updateIncidentDisplay();

  setInterval(loadThresholds, 15000);
  setInterval(refreshLatest, 2000);
  setInterval(refreshStats, 5000);
  setInterval(updateIncidentDisplay, 3000);
  setInterval(pollAlerts, 3000); // backend emits every 10s
}

document.addEventListener("DOMContentLoaded", boot);
