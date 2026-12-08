(() => {
  if (!("serviceWorker" in navigator)) return;
  navigator.serviceWorker.register("/service-worker.js")
    .then(() => navigator.serviceWorker.ready)
    .then(() => fetch("/catalogue/offline-data/", { credentials: "omit" }))
    .catch((error) => console.warn("PharmaCare offline support could not be initialized.", error));
})();
