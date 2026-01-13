// ============================
// value.js (VERSION CORRIGÉE COMPLÈTE)
// ============================

console.log("✅ value.js chargé");

// Helper pour obtenir le CSRF token (nécessaire pour Django)
function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

// ============================
// Charger les dernières valeurs
// ============================
function loadLatestValues() {
  console.log("🔄 Chargement des valeurs...");

  fetch("/api/latest/")
    .then(response => {
      console.log("📡 Réponse reçue, status:", response.status);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      return response.json();
    })
    .then(data => {
      console.log("📥 Données reçues:", data);

      // Extraction sécurisée des valeurs
      const temp = (data.temperature !== undefined && data.temperature !== null)
        ? data.temperature
        : "--";
      const hum = (data.humidity !== undefined && data.humidity !== null)
        ? data.humidity
        : "--";
      const date = data.date || data.timestamp || new Date().toLocaleString();

      console.log("📊 Valeurs extraites - Temp:", temp, "Hum:", hum, "Date:", date);

      // Mise à jour des éléments HTML
      const tEl = document.getElementById("current-temp");
      const hEl = document.getElementById("current-hum");
      const lu1 = document.getElementById("last-update");
      const lu2 = document.getElementById("last-update-hum");

      if (tEl) {
        tEl.innerText = temp + " °C";
        console.log("✅ Température mise à jour");
      } else {
        console.error("❌ Élément #current-temp introuvable");
      }

      if (hEl) {
        hEl.innerText = hum + " %";
        console.log("✅ Humidité mise à jour");
      } else {
        console.error("❌ Élément #current-hum introuvable");
      }

      if (lu1) {
        lu1.innerText = "Mis à jour : " + date;
        console.log("✅ Date 1 mise à jour");
      }

      if (lu2) {
        lu2.innerText = "Mis à jour : " + date;
        console.log("✅ Date 2 mise à jour");
      }
    })
    .catch(err => {
      console.error("❌ Erreur lors du chargement:", err);

      // Afficher l'erreur à l'utilisateur
      const tEl = document.getElementById("current-temp");
      const hEl = document.getElementById("current-hum");

      if (tEl) tEl.innerText = "Erreur";
      if (hEl) hEl.innerText = "Erreur";
    });
}

// ============================
// Soumettre des données manuelles
// ============================
function submitManualData() {
  console.log("📤 Soumission manuelle démarrée");

  const tempInput = document.getElementById("manual-temp");
  const humInput = document.getElementById("manual-hum");

  if (!tempInput || !humInput) {
    console.error("❌ Champs de saisie introuvables");
    alert("Erreur : champs de saisie introuvables dans le HTML");
    return;
  }

  const temp = tempInput.value;
  const hum = humInput.value;

  console.log("📊 Valeurs saisies - Temp:", temp, "Hum:", hum);

  if (!temp || !hum) {
    alert("⚠️ Veuillez saisir les deux valeurs !");
    return;
  }

  // Validation des valeurs
  const tempNum = parseFloat(temp);
  const humNum = parseFloat(hum);

  if (isNaN(tempNum) || isNaN(humNum)) {
    alert("❌ Veuillez entrer des nombres valides");
    return;
  }

  if (tempNum < -50 || tempNum > 100) {
    alert("❌ Température invalide (doit être entre -50 et 100°C)");
    return;
  }

  if (humNum < 0 || humNum > 100) {
    alert("❌ Humidité invalide (doit être entre 0 et 100%)");
    return;
  }

  // Préparation de la requête
  const csrfToken = getCookie('csrftoken');
  console.log("🔐 CSRF Token:", csrfToken ? "Présent" : "Absent");

  const body = `temperature=${encodeURIComponent(temp)}&humidity=${encodeURIComponent(hum)}`;
  console.log("📡 Body à envoyer:", body);

  // Envoi de la requête
  fetch("/manual_data_entry/", {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
      "X-CSRFToken": csrfToken
    },
    body: body
  })
    .then(response => {
      console.log("📡 Réponse reçue, status:", response.status);
      return response.json();
    })
    .then(data => {
      console.log("📥 Réponse du serveur:", data);

      if (data.status === "success" || data.success === true) {
        console.log("✅ Enregistrement réussi");

        // Mise à jour immédiate de l'affichage
        const tEl = document.getElementById("current-temp");
        const hEl = document.getElementById("current-hum");
        const now = new Date().toLocaleString();

        if (tEl) tEl.innerText = tempNum.toFixed(1) + " °C";
        if (hEl) hEl.innerText = humNum.toFixed(1) + " %";

        const lu1 = document.getElementById("last-update");
        const lu2 = document.getElementById("last-update-hum");
        if (lu1) lu1.innerText = "Mis à jour : " + now;
        if (lu2) lu2.innerText = "Mis à jour : " + now;

        // Recharger depuis l'API pour confirmer
        setTimeout(loadLatestValues, 500);

        // Réinitialiser les champs
        tempInput.value = "";
        humInput.value = "";

        alert("✅ Données enregistrées avec succès !");
      } else {
        console.error("❌ Erreur serveur:", data.error || "Erreur inconnue");
        alert("❌ Erreur lors de l'enregistrement: " + (data.error || "Erreur inconnue"));
      }
    })
    .catch(err => {
      console.error("❌ Erreur lors de la soumission:", err);
      alert("❌ Erreur réseau: " + err.message);
    });
}

// ============================
// Initialisation
// ============================
console.log("🚀 Initialisation de value.js");

// Attendre que le DOM soit complètement chargé
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', function() {
    console.log("📄 DOM chargé, démarrage...");
    loadLatestValues();
  });
} else {
  console.log("📄 DOM déjà chargé, démarrage immédiat...");
  loadLatestValues();
}

// Mise à jour automatique toutes les 5 secondes
setInterval(loadLatestValues, 5000);
console.log("⏰ Mise à jour automatique configurée (5s)");
