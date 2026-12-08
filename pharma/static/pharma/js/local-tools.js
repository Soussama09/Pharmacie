(() => {
  const historyKey = "pharmacare-search-history-v1";
  const remindersKey = "pharmacare-local-reminders-v1";
  const searchForm = document.querySelector(".catalog-search");
  const searchInput = document.getElementById("catalog-query");
  const searchHistory = document.getElementById("catalog-search-history");
  const reminderList = document.getElementById("local-reminder-list");
  const reminderStatus = document.getElementById("local-reminder-status");

  function readList(key) {
    try {
      const value = JSON.parse(localStorage.getItem(key) || "[]");
      return Array.isArray(value) ? value : [];
    } catch (error) {
      console.warn("Local PharmaCare data could not be read.", error);
      return [];
    }
  }

  function writeList(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch (error) {
      console.error("Local PharmaCare data could not be saved.", error);
      return false;
    }
  }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (character) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#039;",
    })[character]);
  }

  function updateSearchHistory() {
    if (!searchHistory) return;
    searchHistory.replaceChildren(...readList(historyKey)
      .filter((entry) => typeof entry === "string")
      .map((entry) => {
        const option = document.createElement("option");
        option.value = entry;
        return option;
      }));
  }

  if (searchForm && searchInput) {
    updateSearchHistory();
    searchForm.addEventListener("submit", () => {
      const query = searchInput.value.trim();
      if (!query) return;
      const history = readList(historyKey)
        .filter((entry) => typeof entry === "string" && entry.toLocaleLowerCase() !== query.toLocaleLowerCase());
      history.unshift(query);
      if (writeList(historyKey, history.slice(0, 8))) updateSearchHistory();
    });
  }

  function renderReminders() {
    if (!reminderList) return;
    const reminders = readList(remindersKey).filter((entry) => (
      entry && typeof entry.id === "string" && typeof entry.name === "string" && /^\d{2}:\d{2}$/.test(entry.time)
    ));
    reminderList.innerHTML = reminders.length
      ? reminders.map((entry) => `<li>
          <span><strong>${escapeHtml(entry.name)}</strong> · ${escapeHtml(entry.time)}</span>
          <button type="button" class="text-link remove-local-reminder" data-reminder-id="${escapeHtml(entry.id)}">${document.documentElement.lang === "en" ? "Remove" : document.documentElement.lang === "ar" ? "حذف" : "Supprimer"}</button>
        </li>`).join("")
      : `<li>${document.documentElement.lang === "en" ? "No reminders saved on this device." : document.documentElement.lang === "ar" ? "لا توجد تذكيرات محفوظة على هذا الجهاز." : "Aucun rappel enregistré sur cet appareil."}</li>`;
  }

  document.querySelectorAll(".local-reminder-form").forEach((form) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const time = new FormData(form).get("time");
      const name = form.dataset.productName || "";
      if (typeof time !== "string" || !/^\d{2}:\d{2}$/.test(time) || !name) return;

      const reminders = readList(remindersKey).filter((entry) => (
        !(entry && entry.name === name && entry.time === time)
      ));
      reminders.push({
        id: `${Date.now()}-${Math.random().toString(36).slice(2)}`,
        name,
        time,
        lastSent: "",
      });
      if (!writeList(remindersKey, reminders)) {
        if (reminderStatus) reminderStatus.textContent = "Local storage is unavailable; this reminder was not saved.";
        return;
      }
      renderReminders();
      if ("Notification" in window && Notification.permission === "default") {
        try {
          await Notification.requestPermission();
        } catch (error) {
          console.warn("Browser notification permission could not be requested.", error);
        }
      }
      if (reminderStatus) {
        reminderStatus.textContent = document.documentElement.lang === "en"
          ? "Saved on this device. Keep PharmaCare open at the reminder time."
          : document.documentElement.lang === "ar"
            ? "تم الحفظ على هذا الجهاز. اترك PharmaCare مفتوحاً وقت التذكير."
            : "Enregistré sur cet appareil. Gardez PharmaCare ouvert à l’heure du rappel.";
      }
    });
  });

  renderReminders();
  if (reminderList) {
    reminderList.addEventListener("click", (event) => {
      const button = event.target.closest(".remove-local-reminder");
      if (!button) return;
      const reminders = readList(remindersKey).filter((entry) => entry.id !== button.dataset.reminderId);
      if (writeList(remindersKey, reminders)) renderReminders();
    });

  }

  const checkReminders = () => {
    const now = new Date();
    const date = `${now.getFullYear()}-${now.getMonth() + 1}-${now.getDate()}`;
    const time = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
    const reminders = readList(remindersKey);
    let changed = false;
    reminders.forEach((entry) => {
      if (!entry || entry.time !== time || entry.lastSent === date) return;
      if ("Notification" in window && Notification.permission === "granted") {
        try {
          new Notification(entry.name, {
            body: document.documentElement.lang === "en"
              ? "Your local reminder is due. Follow your own care plan or ask a pharmacist."
              : document.documentElement.lang === "ar"
                ? "حان وقت التذكير المحلي. اتبع خطتك أو استشر الصيدلي."
                : "Votre rappel local est arrivé. Suivez votre propre plan ou demandez conseil à un pharmacien.",
          });
        } catch (error) {
          console.warn("A local reminder notification could not be displayed.", error);
        }
      }
      entry.lastSent = date;
      changed = true;
      if (reminderStatus) {
        reminderStatus.textContent = document.documentElement.lang === "en"
          ? `Reminder: ${entry.name}`
          : document.documentElement.lang === "ar"
            ? `تذكير: ${entry.name}`
            : `Rappel : ${entry.name}`;
      }
    });
    if (changed) writeList(remindersKey, reminders);
  };
  window.setInterval(checkReminders, 30000);
})();
