(() => {
  const ROUTES = {
    lumen: "newtab-lumen.html",
    folio: "newtab-folio.html",
  };
  let choice = "lumen";
  try {
    const saved = localStorage.getItem("lumen.newtabTheme");
    if (saved && ROUTES[saved]) {
      choice = saved;
    }
  } catch {
    // Ignore localStorage errors and fall back to Lumen.
  }
  window.location.replace(new URL(ROUTES[choice], window.location.href).href);
})();
