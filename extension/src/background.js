/* Keeps storage defaults initialized; theme matching/injection lives in the
   content script so pages update live through storage.onChanged. */
(() => {
  const CP = globalThis.ClaudePaper;

  async function ensureDefaults() {
    const stored = await browser.storage.local.get("settings");
    if (!stored.settings) {
      await browser.storage.local.set({ settings: CP.defaultSettings() });
      return;
    }
    const normalized = CP.normalizeSettings(stored.settings);
    await browser.storage.local.set({ settings: normalized });
  }

  browser.runtime.onInstalled.addListener(ensureDefaults);
  browser.runtime.onStartup.addListener(ensureDefaults);
})();
