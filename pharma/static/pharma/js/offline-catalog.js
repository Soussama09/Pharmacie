(() => {
  const status = document.getElementById("offline-catalog-status");
  const list = document.getElementById("offline-products");
  const language = document.documentElement.lang;
  const text = language === "en"
    ? { loading: "Loading the saved catalogue…", empty: "No saved product data is available. Reconnect and open this page once.", stock: "in stock", unavailable: "Ask a pharmacy", price: "Price to confirm" }
    : language === "ar"
      ? { loading: "جارٍ تحميل الكتالوج المحفوظ…", empty: "لا توجد بيانات محفوظة. اتصل بالإنترنت وافتح الصفحة مرة واحدة.", stock: "في المخزون", unavailable: "اسأل الصيدلية", price: "السعر يحتاج إلى تأكيد" }
      : { loading: "Chargement du catalogue enregistré…", empty: "Aucune donnée enregistrée. Reconnectez-vous et ouvrez cette page une fois.", stock: "en stock", unavailable: "Demander à la pharmacie", price: "Prix à confirmer" };

  function addText(parent, tag, value) {
    const element = document.createElement(tag);
    element.textContent = value;
    parent.appendChild(element);
  }

  async function loadProducts() {
    status.textContent = text.loading;
    try {
      const response = await fetch("/catalogue/offline-data/");
      const data = await response.json();
      if (!response.ok || !Array.isArray(data.products)) {
        throw new Error(data.error || `Offline catalogue HTTP ${response.status}`);
      }
      list.replaceChildren();
      data.products.forEach((product) => {
        const item = document.createElement("li");
        const name = language === "en" && product.name_en
          ? product.name_en
          : language === "ar" && product.name_ar
            ? product.name_ar
            : product.name;
        addText(item, "strong", name);
        addText(item, "span", product.price ? `${product.price} MAD` : text.price);
        addText(item, "small", product.stock ? `${product.stock} ${text.stock}` : text.unavailable);
        list.appendChild(item);
      });
      status.textContent = "";
    } catch (error) {
      console.warn("Offline catalogue is not available.", error);
      status.textContent = text.empty;
    }
  }

  loadProducts();
})();
