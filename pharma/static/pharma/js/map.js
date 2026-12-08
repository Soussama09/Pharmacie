(() => {
  const mapElement = document.getElementById("map");
  const statusElement = document.getElementById("map-status");
  const resultsElement = document.getElementById("pharmacy-results");
  const resultCount = document.getElementById("result-count");
  const listCount = document.getElementById("list-count");
  const searchForm = document.getElementById("location-search");
  const searchInput = document.getElementById("place-query");
  const locateButton = document.getElementById("locate-me");
  const openOnlyFilter = document.getElementById("open-only");
  const pharmacyNameField = document.getElementById("id_pharmacy_name");
  const pharmacyAddressField = document.getElementById("id_pharmacy_address");
  const pharmacyIdField = document.getElementById("id_pharmacy");
  const selectedPharmacyLabel = document.getElementById("selected-pharmacy");
  const savedPharmaciesList = document.getElementById("saved-pharmacies-list");

  const language = document.documentElement.lang;
  const arabic = language === "ar";
  const english = language === "en";

  const text = arabic ? {
    mapUnavailable: "تعذر تحميل الخريطة. تحقق من اتصالك ثم أعد تحميل الصفحة.",
    hoursUnknown: "ساعات العمل غير متوفرة",
    openNow: "مفتوحة الآن",
    closedNow: "مغلقة الآن",
    onCall: "صيدلية حراسة شريكة موثّقة",
    hoursToConfirm: "Horaires à confirmer",
    pharmacy: "صيدلية",
    pharmacies: "صيدليات",
    nearby: "بالقرب منك",
    noOpenPharmacies: "لا توجد صيدلية مدرجة على أنها مفتوحة أو في الحراسة الآن",
    noOpenHours: "لا توجد صيدلية بساعات عمل مؤكدة. أوقف التصفية أو اتصل بالصيدلية.",
    noPharmacyNearby: "لم يتم العثور على صيدليات. جرّب منطقة أخرى.",
    addressUnknown: "العنوان غير متوفر",
    phone: "الهاتف",
    phoneUnknown: "الهاتف غير متوفر",
    fromSelectedPoint: "من الموقع المحدد",
    choosePharmacy: "Choisir cette pharmacie",
    selectedPharmacy: "الصيدلية المختارة",
    searchPharmacies: "جارٍ البحث عن الصيدليات القريبة…",
    searching: "جارٍ البحث…",
    searchingAround: "جارٍ البحث عن صيدليات حول هذا الموقع…",
    mapUpdated: "تم تحديث الخريطة. الحراسة تخص الصيدليات الشريكة الموثّقة؛ تحقق من ساعات العمل بالاتصال.",
    noneInArea: "لا توجد صيدليات مسجلة في هذه المنطقة. جرّب عنواناً آخر.",
    mapConnectionFailed: "تعذر الاتصال بالخريطة. تحقق من اتصالك ثم حاول مجدداً.",
    searchingAddress: "جارٍ البحث عن العنوان…",
    placeNotFound: "لم يتم العثور على الموقع. جرّب مدينة أو عنواناً آخر.",
    placeSearchFailed: "تعذر البحث عن الموقع. تحقق من اتصالك ثم حاول مجدداً.",
    enterPlace: "أدخل مدينة أو عنواناً في المغرب.",
    geolocationUnavailable: "تحديد الموقع غير متاح في هذا المتصفح.",
    locationPermission: "اسمح بالوصول إلى موقعك أو ابحث عن مدينة.",
    locationFailed: "تعذر تحديد موقعك. ابحث عن مدينة أو حاول مجدداً.",
    waitingForLocation: "في انتظار إذن تحديد الموقع…",
    googleMapsFallback: "عرض الصيدليات القريبة على خرائط Google",
    quickCities: "مدن سريعة",
    savedPharmacies: "الصيدليات المفضلة المحفوظة على هذا الجهاز",
    noSavedPharmacies: "لم تحفظ أي صيدلية بعد.",
    saveFavorite: "حفظ في المفضلة",
    removeFavorite: "إزالة من المفضلة",
    favoriteSaveFailed: "تعذر حفظ المفضلة على هذا الجهاز.",
    reviewCount: "تقييم",
  } : english ? {
    mapUnavailable: "The map could not be loaded. Check your connection and refresh the page.",
    hoursUnknown: "Hours not provided",
    openNow: "Open now",
    closedNow: "Closed now",
    onCall: "On-call (verified partner pharmacy)",
    hoursToConfirm: "Horaires à confirmer",
    pharmacy: "Pharmacy",
    pharmacies: "pharmacies",
    nearby: "nearby",
    noOpenPharmacies: "No pharmacy is listed as open or on-call right now",
    noOpenHours: "No pharmacy with confirmed opening hours. Turn off the filter or call a pharmacy.",
    noPharmacyNearby: "No pharmacies found. Try another area or broaden your search.",
    addressUnknown: "Address not provided",
    phone: "Phone",
    phoneUnknown: "Phone not provided",
    fromSelectedPoint: "from selected location",
    choosePharmacy: "Choisir cette pharmacie",
    selectedPharmacy: "Selected pharmacy",
    searchPharmacies: "Searching for nearby pharmacies…",
    searching: "Search in progress…",
    searchingAround: "Searching for pharmacies around this location…",
    mapUpdated: "Map updated. On-call status is shown only for verified partner pharmacies; confirm opening hours by phone.",
    noneInArea: "No pharmacies mapped in this area. Try another address.",
    mapConnectionFailed: "Map connection unavailable. Check your connection and try again.",
    searchingAddress: "Searching for the address…",
    placeNotFound: "Location not found. Try another city or address.",
    placeSearchFailed: "Location search failed. Check your connection and try again.",
    enterPlace: "Enter a city or address in Morocco.",
    geolocationUnavailable: "Location is not available in this browser.",
    locationPermission: "Allow location access in your browser or search for a city.",
    locationFailed: "Could not get your location. Search for a city or try again.",
    waitingForLocation: "Waiting for location permission…",
    googleMapsFallback: "Open nearby pharmacies in Google Maps",
    quickCities: "Quick Cities",
    savedPharmacies: "Saved pharmacies on this device",
    noSavedPharmacies: "You have not saved any pharmacies yet.",
    saveFavorite: "Save favorite",
    removeFavorite: "Remove favorite",
    favoriteSaveFailed: "Favorites could not be saved on this device.",
    reviewCount: "reviews",
  } : {
    mapUnavailable: "La carte n’a pas pu être chargée. Vérifiez votre connexion puis actualisez la page.",
    hoursUnknown: "Horaires non renseignés",
    openNow: "Ouverte maintenant",
    closedNow: "Fermée maintenant",
    onCall: "De garde (pharmacie partenaire vérifiée)",
    hoursToConfirm: "Horaires à confirmer",
    pharmacy: "Pharmacie",
    pharmacies: "pharmacies",
    nearby: "dans les environs",
    noOpenPharmacies: "Aucune pharmacie indiquée ouverte ou de garde maintenant",
    noOpenHours: "Aucune pharmacie avec des horaires confirmés comme ouvertes. Désactivez le filtre ou appelez une pharmacie.",
    noPharmacyNearby: "Aucune pharmacie trouvée. Essayez un autre quartier ou élargissez la recherche.",
    addressUnknown: "Adresse non renseignée",
    phone: "Tél.",
    phoneUnknown: "Tél. non renseigné",
    fromSelectedPoint: "du point choisi",
    choosePharmacy: "Choisir cette pharmacie",
    selectedPharmacy: "Pharmacie choisie",
    searchPharmacies: "Recherche des pharmacies proches…",
    searching: "Recherche en cours…",
    searchingAround: "Recherche des pharmacies autour de ce lieu…",
    mapUpdated: "Carte mise à jour. La garde concerne uniquement les pharmacies partenaires vérifiées; confirmez les horaires par téléphone.",
    noneInArea: "Aucune pharmacie cartographiée dans ce secteur. Essayez une autre adresse.",
    mapConnectionFailed: "Connexion cartographique indisponible. Vérifiez votre connexion puis réessayez.",
    searchingAddress: "Recherche de l’adresse…",
    placeNotFound: "Lieu introuvable. Essayez une autre ville ou adresse.",
    placeSearchFailed: "La recherche du lieu a échoué. Vérifiez votre connexion puis réessayez.",
    enterPlace: "Saisissez une ville ou une adresse au Maroc.",
    geolocationUnavailable: "La géolocalisation n’est pas disponible dans ce navigateur.",
    locationPermission: "Autorisez la localisation dans votre navigateur ou recherchez une ville.",
    locationFailed: "Impossible d’obtenir votre position. Recherchez une ville ou réessayez.",
    waitingForLocation: "En attente de l’autorisation de localisation…",
    googleMapsFallback: "Voir les pharmacies proches sur Google Maps",
    quickCities: "Villes rapides",
    savedPharmacies: "Pharmacies favorites enregistrées sur cet appareil",
    noSavedPharmacies: "Aucune pharmacie enregistrée pour le moment.",
    saveFavorite: "Ajouter aux favoris",
    removeFavorite: "Retirer des favoris",
    favoriteSaveFailed: "Impossible d’enregistrer les favoris sur cet appareil.",
    reviewCount: "avis",
  };

  if (!mapElement || !statusElement) return;
  if (!window.L) {
    statusElement.textContent = text.mapUnavailable;
    return;
  }

  // Inject enhanced CSS styles for neon markers, city chips, and popup cards
  if (!document.getElementById("pharmacy-map-enhanced-styles")) {
    const styleEl = document.createElement("style");
    styleEl.id = "pharmacy-map-enhanced-styles";
    styleEl.textContent = `
      /* City chips toolbar */
      .city-chips-bar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        margin: 12px 0 16px 0;
        width: 100%;
      }
      .city-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 7px 16px;
        min-height: 38px;
        background: #ffffff;
        color: #334155;
        border: 1px solid #e2e8f0;
        border-radius: 9999px;
        font-size: 13px;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
        user-select: none;
      }
      .city-chip:hover {
        background: #f0fdf4;
        color: #065f46;
        border-color: #10b981;
        transform: translateY(-2px);
        box-shadow: 0 4px 8px -1px rgba(16, 185, 129, 0.2);
      }
      .city-chip.active {
        background: linear-gradient(135deg, #0d9488 0%, #0f766e 100%);
        color: #ffffff;
        border-color: #0f766e;
        box-shadow: 0 4px 12px rgba(13, 148, 136, 0.35);
        transform: translateY(-1px);
      }
      .city-chip:focus-visible {
        outline: 2px solid #0d9488;
        outline-offset: 2px;
      }

      /* Custom Neon Cross Leaflet Markers */
      .custom-neon-marker-container {
        background: transparent !important;
        border: none !important;
      }
      .neon-marker {
        position: relative;
        width: 36px;
        height: 36px;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
      }
      .neon-pin {
        width: 32px;
        height: 32px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 2;
        position: relative;
        transition: transform 0.25s cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 0.25s ease;
      }
      .neon-pulse-ring {
        position: absolute;
        top: 50%;
        left: 50%;
        width: 32px;
        height: 32px;
        margin-top: -16px;
        margin-left: -16px;
        border-radius: 50%;
        pointer-events: none;
        z-index: 1;
      }

      /* Open pharmacy neon pulse & glow */
      .neon-marker.is-open .neon-pin {
        background: linear-gradient(135deg, #059669 0%, #10b981 100%);
        border: 2px solid #34d399;
        color: #ffffff;
        box-shadow: 0 0 14px rgba(16, 185, 129, 0.85), 0 2px 6px rgba(0, 0, 0, 0.25);
      }
      .neon-marker.is-open .neon-cross-svg {
        filter: drop-shadow(0 0 3px rgba(255, 255, 255, 0.95));
      }
      .neon-marker.is-open .neon-pulse-ring {
        border: 2.5px solid #10b981;
        box-shadow: 0 0 12px rgba(16, 185, 129, 0.85);
        animation: neon-cross-pulse 2s infinite cubic-bezier(0.215, 0.61, 0.355, 1);
      }
      .neon-marker.is-open:hover .neon-pin,
      .neon-marker.is-open.is-active .neon-pin {
        transform: scale(1.22);
        box-shadow: 0 0 22px rgba(16, 185, 129, 1), 0 0 35px rgba(52, 211, 153, 0.85);
        border-color: #a7f3d0;
      }

      /* Hours to confirm neon style */
      .neon-marker.is-unknown .neon-pin {
        background: linear-gradient(135deg, #0d9488 0%, #14b8a6 100%);
        border: 2px solid #5eead4;
        color: #ffffff;
        box-shadow: 0 0 10px rgba(20, 184, 166, 0.7), 0 2px 5px rgba(0, 0, 0, 0.2);
      }
      .neon-marker.is-unknown .neon-pulse-ring {
        border: 2px solid #14b8a6;
        box-shadow: 0 0 8px rgba(20, 184, 166, 0.6);
        animation: neon-cross-pulse 3s infinite cubic-bezier(0.215, 0.61, 0.355, 1);
      }
      .neon-marker.is-unknown:hover .neon-pin,
      .neon-marker.is-unknown.is-active .neon-pin {
        transform: scale(1.22);
        box-shadow: 0 0 18px rgba(20, 184, 166, 0.95), 0 0 30px rgba(94, 234, 212, 0.8);
        border-color: #ccfbf1;
      }

      /* Closed style */
      .neon-marker.is-closed .neon-pin {
        background: linear-gradient(135deg, #475569 0%, #64748b 100%);
        border: 2px solid #94a3b8;
        color: #e2e8f0;
        box-shadow: 0 2px 5px rgba(0, 0, 0, 0.25);
      }
      .neon-marker.is-closed .neon-pulse-ring {
        display: none;
      }
      .neon-marker.is-closed:hover .neon-pin,
      .neon-marker.is-closed.is-active .neon-pin {
        transform: scale(1.18);
        box-shadow: 0 0 12px rgba(100, 116, 139, 0.8);
      }

      @keyframes neon-cross-pulse {
        0% { transform: scale(0.7); opacity: 0.95; }
        60% { transform: scale(1.85); opacity: 0.35; }
        100% { transform: scale(2.6); opacity: 0; }
      }

      /* Enhanced Leaflet Popup Card */
      .leaflet-popup-content-wrapper {
        background: rgba(255, 255, 255, 0.96) !important;
        backdrop-filter: blur(16px) !important;
        border-radius: 16px !important;
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.12), 0 8px 10px -6px rgba(0, 0, 0, 0.08) !important;
        border: 1px solid rgba(226, 232, 240, 0.8) !important;
        padding: 0 !important;
      }
      .leaflet-popup-content {
        margin: 16px 18px !important;
        font-family: 'Plus Jakarta Sans', 'Inter', system-ui, -apple-system, sans-serif !important;
        line-height: 1.5 !important;
      }
      .leaflet-container a.leaflet-popup-close-button {
        top: 12px !important;
        right: 12px !important;
        color: #64748b !important;
        padding: 4px !important;
        font-size: 18px !important;
        border-radius: 8px !important;
        transition: all 0.2s ease !important;
      }
      html[dir="rtl"] .leaflet-container a.leaflet-popup-close-button {
        right: auto !important;
        left: 12px !important;
      }
      .leaflet-container a.leaflet-popup-close-button:hover {
        color: #0f172a !important;
        background: #f1f5f9 !important;
      }

      .map-popup-card {
        min-width: 230px;
        max-width: 290px;
      }
      .map-popup-header {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        margin-bottom: 8px;
      }
      .map-popup-cross {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 26px;
        height: 26px;
        border-radius: 8px;
        background: #ecfdf5;
        color: #059669;
        font-size: 14px;
        font-weight: 700;
        flex-shrink: 0;
        box-shadow: 0 1px 3px rgba(16, 185, 129, 0.15);
      }
      .map-popup-title {
        margin: 0;
        font-size: 15px;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.35;
      }
      .map-popup-status {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 11px;
        font-weight: 600;
        margin-bottom: 10px;
      }
      .map-popup-status.is-open {
        background: #ecfdf5;
        color: #065f46;
        border: 1px solid #a7f3d0;
      }
      .map-popup-status.is-closed {
        background: #fef2f2;
        color: #991b1b;
        border: 1px solid #fecaca;
      }
      .map-popup-status.is-unknown {
        background: #fffbeb;
        color: #92400e;
        border: 1px solid #fde68a;
      }
      .map-popup-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: currentColor;
      }
      .map-popup-status.is-open .map-popup-dot {
        box-shadow: 0 0 6px #10b981;
        animation: mapStatusBlink 1.8s infinite;
      }
      @keyframes mapStatusBlink {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.5; transform: scale(0.85); }
      }

      .map-popup-address,
      .map-popup-phone {
        display: flex;
        align-items: flex-start;
        gap: 8px;
        font-size: 12px;
        color: #475569;
        margin-bottom: 6px;
        line-height: 1.45;
      }
      .map-popup-icon {
        flex-shrink: 0;
        color: #64748b;
        margin-top: 1px;
      }
      .map-popup-phone-link {
        color: #0d9488;
        font-weight: 600;
        text-decoration: none;
        transition: color 0.15s ease;
      }
      .map-popup-phone-link:hover {
        color: #0f766e;
        text-decoration: underline;
      }
      .map-popup-select-btn {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        width: 100%;
        margin-top: 12px;
        padding: 10px 16px;
        background: linear-gradient(135deg, #0d9488 0%, #0f766e 100%);
        color: #ffffff !important;
        border: none;
        border-radius: 12px;
        font-size: 13px;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 0 4px 10px rgba(13, 148, 136, 0.3);
        text-decoration: none;
      }
      .map-popup-select-btn:hover {
        background: linear-gradient(135deg, #0f766e 0%, #115e59 100%);
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(13, 148, 136, 0.4);
      }
      .map-popup-select-btn:focus-visible {
        outline: 2px solid #0d9488;
        outline-offset: 2px;
      }

      /* Selected pharmacy pulse highlight in form */
      @keyframes pharmacySelectionGlow {
        0% {
          background-color: #d1fae5;
          box-shadow: 0 0 0 4px rgba(16, 185, 129, 0.3);
        }
        50% {
          background-color: #a7f3d0;
          box-shadow: 0 0 0 8px rgba(16, 185, 129, 0.4);
        }
        100% {
          background-color: transparent;
          box-shadow: none;
        }
      }
      .pharmacy-selected-highlight {
        animation: pharmacySelectionGlow 2.5s ease-out;
        border-radius: 8px;
        padding: 6px 10px;
        transition: all 0.3s ease;
      }

      @media (prefers-reduced-motion: reduce) {
        .neon-pulse-ring,
        .map-popup-status.is-open .map-popup-dot,
        .pharmacy-selected-highlight {
          animation: none !important;
        }
        .city-chip,
        .neon-pin,
        .map-popup-select-btn {
          transition: none !important;
        }
      }
    `;
    document.head.appendChild(styleEl);
  }

  const map = L.map(mapElement, {
    scrollWheelZoom: false,
    zoomControl: true,
  }).setView([31.6295, -7.9811], 13);

  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}", {
    maxZoom: 19,
    attribution: 'Tiles &copy; <a href="https://www.esri.com/" target="_blank" rel="noreferrer">Esri</a> &mdash; Sources: Esri, HERE, Garmin, USGS, Intermap, INCREMENT P, NRCan, Esri Japan, METI, Esri China (Hong Kong), Esri Korea, Esri (Thailand), NGCC, &copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a>, and the GIS User Community',
  }).addTo(map);

  const pharmacyLayer = L.layerGroup().addTo(map);
  let searchCenter = map.getCenter();
  let activeRequest = 0;
  let currentPharmacies = [];
  let pharmacyMarkers = [];

  const escapeHtml = (str) => String(str).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;",
  })[character]);
  const favoritesStorageKey = "pharmacare-favorite-pharmacies-v1";

  function readFavorites() {
    try {
      const favorites = JSON.parse(localStorage.getItem(favoritesStorageKey) || "{}");
      return favorites && typeof favorites === "object" && !Array.isArray(favorites) ? favorites : {};
    } catch (error) {
      console.warn("Saved pharmacies could not be read from this device.", error);
      return {};
    }
  }

  function updateFavoriteButtons() {
    const favorites = readFavorites();
    document.querySelectorAll(".pharmacy-favorite").forEach((button) => {
      const saved = Boolean(favorites[button.dataset.favoriteKey]);
      button.textContent = saved ? text.removeFavorite : text.saveFavorite;
      button.setAttribute("aria-pressed", String(saved));
    });
  }

  function renderSavedPharmacies() {
    if (!savedPharmaciesList) return;
    const favorites = Object.entries(readFavorites()).filter(([, favorite]) => (
      favorite && typeof favorite.name === "string"
      && Number.isFinite(Number(favorite.lat))
      && Number.isFinite(Number(favorite.lon))
    ));
    savedPharmaciesList.innerHTML = favorites.length
      ? favorites.map(([key, favorite]) => {
        const mapUrl = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${favorite.lat},${favorite.lon}`)}`;
        return `<li>
          <span><strong>${escapeHtml(favorite.name)}</strong><small>${escapeHtml(favorite.address || text.addressUnknown)}</small></span>
          <a class="text-link" href="${mapUrl}" target="_blank" rel="noopener noreferrer">${text.googleMapsFallback}</a>
          <button class="text-link pharmacy-favorite" type="button" data-favorite-key="${escapeHtml(key)}" aria-pressed="true">${text.removeFavorite}</button>
        </li>`;
      }).join("")
      : `<li>${text.noSavedPharmacies}</li>`;
    updateFavoriteButtons();
  }

  function toggleFavorite(button) {
    const favorites = readFavorites();
    const key = button.dataset.favoriteKey;
    if (!key) return;
    if (favorites[key]) {
      delete favorites[key];
    } else {
      favorites[key] = {
        name: button.dataset.name || text.pharmacy,
        address: button.dataset.address || "",
        lat: Number(button.dataset.lat),
        lon: Number(button.dataset.lon),
      };
    }
    try {
      localStorage.setItem(favoritesStorageKey, JSON.stringify(favorites));
      renderSavedPharmacies();
    } catch (error) {
      console.error("Saved pharmacies could not be stored on this device.", error);
      statusElement.textContent = text.favoriteSaveFailed;
    }
  }

  // 2. Moroccan Quick-Jump Cities
  const MOROCCAN_CITIES = [
    { id: "casablanca", name: "Casablanca", nameAr: "الدار البيضاء", nameEn: "Casablanca", lat: 33.5731, lng: -7.5898 },
    { id: "marrakech", name: "Marrakech", nameAr: "مراكش", nameEn: "Marrakech", lat: 31.6295, lng: -7.9811 },
    { id: "rabat", name: "Rabat", nameAr: "الرباط", nameEn: "Rabat", lat: 34.0209, lng: -6.8416 },
    { id: "tanger", name: "Tanger", nameAr: "طنجة", nameEn: "Tangier", lat: 35.7595, lng: -5.8340 },
    { id: "fes", name: "Fès", nameAr: "فاس", nameEn: "Fez", lat: 34.0331, lng: -5.0003 },
    { id: "agadir", name: "Agadir", nameAr: "أكادير", nameEn: "Agadir", lat: 30.4278, lng: -9.5981 },
  ];

  function setupCityChips() {
    let chipsContainer = document.getElementById("city-chips");
    if (!chipsContainer) {
      chipsContainer = document.createElement("div");
      chipsContainer.id = "city-chips";
      chipsContainer.className = "city-chips-bar";
      chipsContainer.setAttribute("aria-label", text.quickCities || "Villes rapides");

      const toolbar = document.querySelector(".map-toolbar");
      if (toolbar && toolbar.parentNode) {
        toolbar.parentNode.insertBefore(chipsContainer, toolbar.nextSibling);
      } else if (mapElement.parentNode) {
        mapElement.parentNode.insertBefore(chipsContainer, mapElement);
      }
    }

    chipsContainer.innerHTML = MOROCCAN_CITIES.map((city) => {
      const cityName = arabic ? city.nameAr : (english ? city.nameEn : city.name);
      const isActive = city.id === "marrakech";
      return `
        <button type="button" class="city-chip ${isActive ? 'active' : ''}" data-city="${city.id}" data-lat="${city.lat}" data-lng="${city.lng}" title="${escapeHtml(cityName)}" aria-pressed="${isActive}">
          <span class="city-chip-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg></span>
          <span>${escapeHtml(cityName)}</span>
        </button>
      `;
    }).join("");

    chipsContainer.querySelectorAll(".city-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        chipsContainer.querySelectorAll(".city-chip").forEach((b) => {
          b.classList.remove("active");
          b.setAttribute("aria-pressed", "false");
        });
        btn.classList.add("active");
        btn.setAttribute("aria-pressed", "true");
        const lat = parseFloat(btn.dataset.lat);
        const lng = parseFloat(btn.dataset.lng);
        const cityObj = MOROCCAN_CITIES.find((c) => c.id === btn.dataset.city);
        if (searchInput && cityObj) {
          searchInput.value = arabic ? cityObj.nameAr : (english ? cityObj.nameEn : cityObj.name);
        }
        map.flyTo([lat, lng], 13, { duration: 1.2, easeLinearity: 0.25 });
        findPharmacies(lat, lng);
      });
    });
  }

  setupCityChips();

  // 3. Custom SVG Pulsing Green Neon Cross Markers
  function createNeonCrossIcon(statusState) {
    const stateClass = statusState === "open"
      ? "is-open"
      : (statusState === "closed" ? "is-closed" : "is-unknown");
    return L.divIcon({
      className: "custom-neon-marker-container",
      html: `
        <div class="neon-marker ${stateClass}">
          <div class="neon-pulse-ring"></div>
          <div class="neon-pin">
            <svg class="neon-cross-svg" viewBox="0 0 24 24" width="16" height="16">
              <path d="M9 2h6v7h7v6h-7v7H9v-7H2V9h7V2z" fill="currentColor"/>
            </svg>
          </div>
        </div>
      `,
      iconSize: [36, 36],
      iconAnchor: [18, 18],
      popupAnchor: [0, -20],
    });
  }

  function openingState(hours) {
    if (!hours || !window.opening_hours) return { text: text.hoursToConfirm, state: "unknown" };
    try {
      const schedule = new window.opening_hours(hours);
      return schedule.getState()
        ? { text: text.openNow, state: "open" }
        : { text: text.closedNow, state: "closed" };
    } catch (error) {
      return { text: text.hoursToConfirm, state: "unknown" };
    }
  }

  function pharmacyLabel(tags) {
    return tags.name || tags["name:fr"] || tags["name:ar"] || text.pharmacy;
  }

  function pharmacyCoordinates(pharmacy) {
    return pharmacy.lat !== undefined
      ? [pharmacy.lat, pharmacy.lon]
      : [pharmacy.center.lat, pharmacy.center.lon];
  }

  function distanceInKm(pointA, pointB) {
    const radians = (degrees) => degrees * Math.PI / 180;
    const latitudeDelta = radians(pointB[0] - pointA[0]);
    const longitudeDelta = radians(pointB[1] - pointA[1]);
    const haversine = Math.sin(latitudeDelta / 2) ** 2
      + Math.cos(radians(pointA[0])) * Math.cos(radians(pointB[0]))
      * Math.sin(longitudeDelta / 2) ** 2;
    return 6371 * 2 * Math.atan2(Math.sqrt(haversine), Math.sqrt(1 - haversine));
  }

  function googleMapsFallback() {
    const query = encodeURIComponent(`pharmacies near ${searchCenter.lat}, ${searchCenter.lng}`);
    return `<a class="map-fallback-link" href="https://www.google.com/maps/search/?api=1&query=${query}" target="_blank" rel="noopener noreferrer">${text.googleMapsFallback}</a>`;
  }

  // 4. Pharmacy Selection: Fills form fields and smoothly scrolls to order section
  function selectPharmacy(name, address, pharmacyId) {
    if (pharmacyNameField) {
      pharmacyNameField.value = name || "";
      pharmacyNameField.dispatchEvent(new Event("input", { bubbles: true }));
      pharmacyNameField.dispatchEvent(new Event("change", { bubbles: true }));
    }
    if (pharmacyAddressField) {
      pharmacyAddressField.value = address || "";
      pharmacyAddressField.dispatchEvent(new Event("input", { bubbles: true }));
      pharmacyAddressField.dispatchEvent(new Event("change", { bubbles: true }));
    }
    if (pharmacyIdField) {
      pharmacyIdField.value = pharmacyId || "";
      pharmacyIdField.dispatchEvent(new Event("change", { bubbles: true }));
    }
    if (selectedPharmacyLabel) {
      selectedPharmacyLabel.textContent = address
        ? `${text.selectedPharmacy}: ${name} — ${address}`
        : `${text.selectedPharmacy}: ${name}`;
      selectedPharmacyLabel.classList.remove("pharmacy-selected-highlight");
      void selectedPharmacyLabel.offsetWidth;
      selectedPharmacyLabel.classList.add("pharmacy-selected-highlight");
    }
    const orderSection = document.getElementById("commande");
    if (orderSection) {
      orderSection.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  // 5. Display Pharmacies with Custom Neon Markers, Popups, and FlyTo Interactions
  function displayPharmacies(pharmacies) {
    pharmacyLayer.clearLayers();
    pharmacyMarkers = [];

    const nearbyPharmacies = pharmacies.map((pharmacy) => ({
      pharmacy,
      coordinates: pharmacyCoordinates(pharmacy),
      hours: openingState((pharmacy.tags || {}).opening_hours),
      onCall: (pharmacy.tags || {}).pharmacare_on_call === "yes",
    })).map((entry) => ({
      ...entry,
      distance: distanceInKm([searchCenter.lat, searchCenter.lng], entry.coordinates),
    })).sort((a, b) => {
      const onCallFirst = Number(b.onCall) - Number(a.onCall);
      if (onCallFirst) return onCallFirst;
      const openFirst = Number(b.hours.state === "open") - Number(a.hours.state === "open");
      return openFirst || a.distance - b.distance;
    });

    const visiblePharmacies = openOnlyFilter && openOnlyFilter.checked
      ? nearbyPharmacies.filter((entry) => entry.onCall || entry.hours.state === "open")
      : nearbyPharmacies;

    listCount.textContent = String(visiblePharmacies.length);
    resultCount.textContent = visiblePharmacies.length
      ? `${visiblePharmacies.length} ${visiblePharmacies.length === 1 ? text.pharmacy.toLowerCase() : text.pharmacies} ${text.nearby}`
      : pharmacies.length && openOnlyFilter && openOnlyFilter.checked
        ? text.noOpenPharmacies
        : (english ? "No pharmacies found nearby" : "Aucune pharmacie trouvée dans les environs");

    if (!visiblePharmacies.length) {
      const message = pharmacies.length
        ? text.noOpenHours
        : text.noPharmacyNearby;
      resultsElement.innerHTML = `<div class="empty-result"><span class="map-empty-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg></span><p>${message}</p>${googleMapsFallback()}</div>`;
      return;
    }

    resultsElement.innerHTML = visiblePharmacies.map(({ pharmacy, coordinates, hours, onCall, distance }, index) => {
      const tags = pharmacy.tags || {};
      const name = pharmacyLabel(tags);
      const address = [tags["addr:street"], tags["addr:suburb"] || tags["addr:city"]].filter(Boolean).join(", ");
      const phone = tags.phone || tags["contact:phone"];

      const statusState = onCall ? "open" : hours.state;
      const statusText = onCall
        ? text.onCall
        : (statusState === "open" ? text.openNow : (statusState === "closed" ? text.closedNow : text.hoursToConfirm));
      const statusBadgeClass = onCall
        ? "is-on-call"
        : (statusState === "open" ? "is-open" : (statusState === "closed" ? "is-closed" : "is-unknown"));
      const pharmacyId = tags.pharmacare_id || "";

      const displayAddress = address || (phone ? `${text.phone} ${phone}` : text.addressUnknown);
      const cleanPhone = phone ? phone.replace(/[^\d+]/g, "") : "";
      const favoriteKey = tags.pharmacare_id
        ? `partner:${tags.pharmacare_id}`
        : `${pharmacy.type || "osm"}:${pharmacy.id ?? `${coordinates[0].toFixed(5)},${coordinates[1].toFixed(5)}`}`;
      const isFavorite = Boolean(readFavorites()[favoriteKey]);
      const reviewCount = Number(tags.pharmacare_review_count || 0);
      const ratingHtml = reviewCount > 0
        ? `<span class="pharmacy-rating">★ ${escapeHtml(tags.pharmacare_rating)} / 5 · ${reviewCount} ${text.reviewCount}</span>`
        : "";

      // Popup Content Card
      const popupHtml = `
        <div class="map-popup-card">
          <div class="map-popup-header">
            <span class="map-popup-cross" aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M9 2h6v7h7v6h-7v7H9v-7H2V9h7V2z"/></svg></span>
            <h4 class="map-popup-title">${escapeHtml(name)}</h4>
          </div>
          <div class="map-popup-status ${statusBadgeClass}">
            <span class="map-popup-dot"></span>
            <span>${escapeHtml(statusText)}</span>
          </div>
          ${ratingHtml}
          <div class="map-popup-address">
            <svg class="map-popup-icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path>
              <circle cx="12" cy="10" r="3"></circle>
            </svg>
            <span>${escapeHtml(displayAddress)}</span>
          </div>
          ${phone ? `
            <div class="map-popup-phone">
              <svg class="map-popup-icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path>
              </svg>
              <a class="map-popup-phone-link" href="tel:${escapeHtml(cleanPhone)}">${escapeHtml(phone)}</a>
            </div>
          ` : `
            <div class="map-popup-phone">
              <svg class="map-popup-icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path>
              </svg>
              <span>${escapeHtml(text.phoneUnknown)}</span>
            </div>
          `}
          <button type="button" class="pharmacy-favorite" data-favorite-key="${escapeHtml(favoriteKey)}" data-name="${escapeHtml(name)}" data-address="${escapeHtml(address || displayAddress)}" data-lat="${coordinates[0]}" data-lon="${coordinates[1]}" aria-pressed="${isFavorite}">${isFavorite ? text.removeFavorite : text.saveFavorite}</button>
          <button type="button" class="map-popup-select-btn" data-name="${escapeHtml(name)}" data-address="${escapeHtml(address || displayAddress)}" data-pharmacy-id="${escapeHtml(pharmacyId)}">
            <span>${text.choosePharmacy}</span>
            <span aria-hidden="true">${arabic ? '←' : '→'}</span>
          </button>
        </div>
      `;

      const marker = L.marker(coordinates, {
        icon: createNeonCrossIcon(statusState)
      }).bindPopup(popupHtml, {
        maxWidth: 320,
        className: "custom-leaflet-popup"
      });

      marker.addTo(pharmacyLayer);
      pharmacyMarkers.push(marker);

      marker.on("click", () => {
        resultsElement.querySelectorAll(".pharmacy-item").forEach((entry) => entry.classList.remove("active"));
        const targetItem = resultsElement.querySelector(`.pharmacy-item[data-index="${index}"]`);
        if (targetItem) {
          targetItem.classList.add("active");
          targetItem.scrollIntoView({ behavior: "smooth", block: "nearest" });
        }
      });

      const distanceLabel = distance < 1
        ? `${Math.round(distance * 1000)} m`
        : `${distance.toFixed(1)} km`;
      const phoneLink = phone
        ? `<a class="pharmacy-phone" href="tel:${escapeHtml(cleanPhone)}">${escapeHtml(phone)}</a>`
        : "";

      return `<article class="pharmacy-item" data-index="${index}" tabindex="0">
        <h3>${escapeHtml(name)}</h3>
        <p>${escapeHtml(address || (phone ? `${text.phone} ${phone}` : text.addressUnknown))}</p>
        <small class="pharmacy-distance">${distanceLabel} ${text.fromSelectedPoint}</small>
        ${ratingHtml}
        <span class="pharmacy-state ${statusBadgeClass}">${escapeHtml(statusText)}</span>
        ${phoneLink}
        <button class="pharmacy-favorite" type="button" data-favorite-key="${escapeHtml(favoriteKey)}" data-name="${escapeHtml(name)}" data-address="${escapeHtml(address || displayAddress)}" data-lat="${coordinates[0]}" data-lon="${coordinates[1]}" aria-pressed="${isFavorite}">${isFavorite ? text.removeFavorite : text.saveFavorite}</button>
        <button class="select-pharmacy" type="button" data-name="${escapeHtml(name)}" data-address="${escapeHtml(address || displayAddress)}" data-pharmacy-id="${escapeHtml(pharmacyId)}">${text.choosePharmacy}</button>
      </article>`;
    }).join("");

    // 5. Smooth flyTo animation when user clicks a pharmacy card in the list
    resultsElement.querySelectorAll(".pharmacy-item").forEach((item) => {
      const showMarker = () => {
        const marker = pharmacyMarkers[Number(item.dataset.index)];
        if (marker) {
          resultsElement.querySelectorAll(".pharmacy-item").forEach((entry) => entry.classList.remove("active"));
          item.classList.add("active");
          map.flyTo(marker.getLatLng(), Math.max(map.getZoom(), 16), {
            duration: 1.2,
            easeLinearity: 0.25,
          });
          marker.openPopup();
        }
      };
      item.addEventListener("click", showMarker);
      item.addEventListener("keydown", (event) => {
        if ((event.key === "Enter" || event.key === " ") && event.target === item) {
          event.preventDefault();
          showMarker();
        }
      });
    });
    updateFavoriteButtons();

    if (pharmacyMarkers.length > 0) {
      map.fitBounds(L.featureGroup(pharmacyMarkers).getBounds(), { padding: [32, 32], maxZoom: 15 });
    }
  }

  // Delegated click listeners for 'Choisir cette pharmacie' buttons (in popups and list)
  document.addEventListener("click", (event) => {
    const favoriteBtn = event.target.closest(".pharmacy-favorite");
    if (favoriteBtn) {
      event.preventDefault();
      event.stopPropagation();
      toggleFavorite(favoriteBtn);
      return;
    }
    const popupBtn = event.target.closest(".map-popup-select-btn");
    if (popupBtn) {
      event.preventDefault();
      event.stopPropagation();
      selectPharmacy(popupBtn.dataset.name, popupBtn.dataset.address, popupBtn.dataset.pharmacyId);
      return;
    }
    const listBtn = event.target.closest(".select-pharmacy");
    if (listBtn) {
      event.preventDefault();
      event.stopPropagation();
      selectPharmacy(listBtn.dataset.name, listBtn.dataset.address, listBtn.dataset.pharmacyId);
      return;
    }
  });

  async function findPharmacies(lat, lon) {
    const requestId = ++activeRequest;
    searchCenter = L.latLng(lat, lon);
    statusElement.textContent = text.searchPharmacies;
    resultCount.textContent = text.searching;
    listCount.textContent = "…";
    resultsElement.innerHTML = `<div class="empty-result"><span class="map-empty-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg></span><p>${text.searchingAround}</p></div>`;
    try {
      const url = new URL("/pharmacies/", window.location.origin);
      url.searchParams.set("lat", String(lat));
      url.searchParams.set("lon", String(lon));
      const response = await fetch(url);
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || `Pharmacy search HTTP ${response.status}`);
      if (requestId !== activeRequest) return;
      const pharmacies = (data.elements || []).filter((item) => (
        (item.lat !== undefined && item.lon !== undefined) ||
        (item.center && item.center.lat !== undefined && item.center.lon !== undefined)
      ));
      currentPharmacies = pharmacies;
      displayPharmacies(currentPharmacies);
      statusElement.textContent = pharmacies.length
        ? text.mapUpdated
        : text.noneInArea;
    } catch (error) {
      if (requestId !== activeRequest) return;
      console.error("Impossible de charger les pharmacies depuis OpenStreetMap.", error);
      currentPharmacies = [];
      displayPharmacies(currentPharmacies);
      statusElement.textContent = text.mapConnectionFailed;
    }
  }

  async function searchPlace(place) {
    statusElement.textContent = text.searchingAddress;
    try {
      const url = new URL("https://photon.komoot.io/api/");
      url.searchParams.set("q", `${place}, ${english ? "Morocco" : "Maroc"}`);
      url.searchParams.set("limit", "1");
      const response = await fetch(url);
      if (!response.ok) throw new Error(`Geocoder HTTP ${response.status}`);
      const data = await response.json();
      const result = data.features && data.features[0];
      if (!result) {
        statusElement.textContent = text.placeNotFound;
        return;
      }
      const [lon, lat] = result.geometry.coordinates;
      searchInput.value = result.properties.name || place;

      // Update active city chip if matches
      const chips = document.querySelectorAll("#city-chips .city-chip");
      chips.forEach((c) => {
        const cLat = parseFloat(c.dataset.lat);
        const cLng = parseFloat(c.dataset.lng);
        const isActive = Math.abs(cLat - lat) < 0.1 && Math.abs(cLng - lon) < 0.1;
        if (isActive) {
          c.classList.add("active");
        } else {
          c.classList.remove("active");
        }
        c.setAttribute("aria-pressed", String(isActive));
      });

      map.flyTo([lat, lon], 13, { duration: 1.2, easeLinearity: 0.25 });
      await findPharmacies(lat, lon);
    } catch (error) {
      console.error("Impossible de rechercher cette adresse.", error);
      statusElement.textContent = text.placeSearchFailed;
    }
  }

  searchForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const place = searchInput.value.trim();
    if (!place) {
      searchInput.focus();
      statusElement.textContent = text.enterPlace;
      return;
    }
    searchPlace(place);
  });

  locateButton.addEventListener("click", () => {
    if (!navigator.geolocation) {
      statusElement.textContent = text.geolocationUnavailable;
      return;
    }
    statusElement.textContent = text.waitingForLocation;
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        // Deselect city chips on geolocation
        const chips = document.querySelectorAll("#city-chips .city-chip");
        chips.forEach((c) => {
          c.classList.remove("active");
          c.setAttribute("aria-pressed", "false");
        });
        map.flyTo([coords.latitude, coords.longitude], 14, { duration: 1.2, easeLinearity: 0.25 });
        findPharmacies(coords.latitude, coords.longitude);
      },
      (error) => {
        const reason = error.code === error.PERMISSION_DENIED
          ? text.locationPermission
          : text.locationFailed;
        statusElement.textContent = reason;
      },
      { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 },
    );
  });

  if (openOnlyFilter) {
    openOnlyFilter.addEventListener("change", () => displayPharmacies(currentPharmacies));
  }

  renderSavedPharmacies();
  findPharmacies(searchCenter.lat, searchCenter.lng);
})();
