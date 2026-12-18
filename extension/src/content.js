/* Injects matching theme CSS into the page at document_start and reacts to
   settings changes (master/per-theme/site toggles from the popup). */
(() => {
  // Never theme extension pages themselves (popup, new tab override, etc.).
  if (location.protocol === "moz-extension:") {
    return;
  }
  const CP = globalThis.ClaudePaper;
  let settings = null;

  function ensureRoot(callback) {
    if (document.documentElement) {
      callback(document.documentElement);
      return;
    }
    const observer = new MutationObserver(() => {
      if (document.documentElement) {
        observer.disconnect();
        callback(document.documentElement);
      }
    });
    observer.observe(document, { childList: true });
  }

  function removeAllStyles() {
    for (const theme of CP.registry.themes) {
      document.getElementById(CP.STYLE_PREFIX + theme.id)?.remove();
    }
  }

  function syncStyles() {
    if (!settings) {
      return;
    }
    ensureRoot((root) => {
      const url = location.href;
      for (const theme of CP.registry.themes) {
        const id = CP.STYLE_PREFIX + theme.id;
        const existing = document.getElementById(id);
        const shouldApply = CP.isThemeEnabled(theme, settings, url);
        if (shouldApply && !existing) {
          const style = document.createElement("style");
          style.id = id;
          style.setAttribute("data-claude-paper", theme.id);
          style.textContent = theme.css;
          (document.head || root).appendChild(style);
        } else if (!shouldApply && existing) {
          existing.remove();
        }
      }
    });
  }

  async function init() {
    try {
      settings = await CP.loadSettings();
      syncStyles();
      if (browser.storage && browser.storage.onChanged) {
        browser.storage.onChanged.addListener((changes, area) => {
          if (area !== "local" || !changes.settings) {
            return;
          }
          settings = CP.normalizeSettings(changes.settings.newValue);
          syncStyles();
        });
      }
      window.addEventListener("popstate", syncStyles);
    } catch (error) {
      console.warn("ClaudePaper theme content script failed:", error);
    }
  }

  init();
})();
