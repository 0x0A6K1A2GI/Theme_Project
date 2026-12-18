/* Shared registry/settings helpers for background, content scripts and popup. */
(() => {
  const registry = globalThis.CLAUDE_PAPER_THEMES;
  if (!registry || !Array.isArray(registry.themes)) {
    throw new Error("ClaudePaper: generated themes.js is missing");
  }

  const STYLE_PREFIX = "claude-paper-theme-";
  const regexCache = new Map();

  function compileMatch(theme) {
    let re = regexCache.get(theme.id);
    if (!re) {
      re = new RegExp(theme.match);
      regexCache.set(theme.id, re);
    }
    return re;
  }

  function matchTheme(theme, url) {
    try {
      return compileMatch(theme).test(url);
    } catch {
      return false;
    }
  }

  function hostFromUrl(url) {
    try {
      return new URL(url).hostname || "";
    } catch {
      return "";
    }
  }

  function defaultSettings() {
    const themes = {};
    for (const theme of registry.themes) {
      themes[theme.id] = theme.defaultEnabled !== false;
    }
    return {
      version: 1,
      enabled: true,
      themes,
      disabledSites: {},
      newtabTheme: "lumen",
    };
  }

  function normalizeSettings(raw) {
    const defaults = defaultSettings();
    const source = raw && typeof raw === "object" ? raw : {};
    const rawThemes =
      source.themes && typeof source.themes === "object" ? source.themes : {};
    const rawSites =
      source.disabledSites && typeof source.disabledSites === "object"
        ? source.disabledSites
        : {};
    const themes = { ...defaults.themes };
    for (const theme of registry.themes) {
      if (typeof rawThemes[theme.id] === "boolean") {
        themes[theme.id] = rawThemes[theme.id];
      }
    }
    return {
      version: 1,
      enabled: source.enabled !== false,
      themes,
      disabledSites: { ...rawSites },
      newtabTheme: source.newtabTheme === "folio" ? "folio" : "lumen",
    };
  }

  async function loadSettings() {
    if (typeof browser === "undefined" || !browser.storage) {
      return defaultSettings();
    }
    const stored = await browser.storage.local.get("settings");
    return normalizeSettings(stored.settings);
  }

  function isThemeEnabled(theme, settings, url) {
    if (!settings || settings.enabled === false) {
      return false;
    }
    if (settings.themes && settings.themes[theme.id] === false) {
      return false;
    }
    const host = hostFromUrl(url);
    if (host && settings.disabledSites && settings.disabledSites[host]) {
      return false;
    }
    return matchTheme(theme, url);
  }

  function activeThemes(settings, url) {
    return registry.themes.filter((theme) => isThemeEnabled(theme, settings, url));
  }

  globalThis.ClaudePaper = {
    registry,
    STYLE_PREFIX,
    compileMatch,
    matchTheme,
    hostFromUrl,
    defaultSettings,
    normalizeSettings,
    loadSettings,
    isThemeEnabled,
    activeThemes,
  };
})();
