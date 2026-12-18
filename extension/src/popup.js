(() => {
  const CP = globalThis.ClaudePaper;
  const els = {
    master: document.getElementById("master"),
    sitePanel: document.getElementById("sitePanel"),
    siteHost: document.getElementById("siteHost"),
    siteEnabled: document.getElementById("siteEnabled"),
    themeList: document.getElementById("themeList"),
    reset: document.getElementById("reset"),
    version: document.getElementById("version"),
  };

  let settings = CP.defaultSettings();
  let currentUrl = "";

  function isWebUrl(url) {
    return /^(https?|file):/i.test(url || "");
  }

  function currentHost() {
    return isWebUrl(currentUrl) ? CP.hostFromUrl(currentUrl) : "";
  }

  function save() {
    settings = CP.normalizeSettings(settings);
    browser.storage.local.set({ settings });
  }

  function render() {
    document.body.classList.toggle("master-off", !settings.enabled);
    els.master.checked = settings.enabled;

    const host = currentHost();
    els.sitePanel.hidden = !host;
    if (host) {
      els.siteHost.textContent = host;
      els.siteEnabled.checked = !settings.disabledSites[host];
    }

    const fragments = document.createDocumentFragment();
    for (const theme of CP.registry.themes) {
      const row = document.createElement("label");
      row.className = "theme-row";
      row.dataset.themeId = theme.id;

      const matched = isWebUrl(currentUrl) && CP.matchTheme(theme, currentUrl);
      if (matched) {
        row.classList.add("is-here");
      }

      const info = document.createElement("div");
      info.className = "theme-info";

      const title = document.createElement("div");
      title.className = "theme-title";

      const name = document.createElement("span");
      name.textContent = theme.shortName;
      title.appendChild(name);

      const kind = document.createElement("span");
      kind.className = "badge" + (theme.kind === "color" ? " color" : "");
      kind.textContent = theme.kind === "color" ? "颜色" : "字体";
      title.appendChild(kind);

      if (matched) {
        const here = document.createElement("span");
        here.className = "badge here";
        here.textContent = "本页";
        title.appendChild(here);
      }

      const desc = document.createElement("div");
      desc.className = "theme-desc";
      desc.title = theme.description || "";
      desc.textContent = theme.description || "";

      info.append(title, desc);

      const sw = document.createElement("span");
      sw.className = "switch small";
      const input = document.createElement("input");
      input.type = "checkbox";
      input.dataset.theme = theme.id;
      input.checked = settings.themes[theme.id] !== false;
      input.disabled = !settings.enabled;
      const slider = document.createElement("span");
      slider.className = "slider";
      sw.append(input, slider);

      row.append(info, sw);
      fragments.appendChild(row);
    }

    els.themeList.replaceChildren(fragments);
    els.version.textContent = "v" + CP.registry.version;
  }

  function bind() {
    els.master.addEventListener("change", () => {
      settings.enabled = els.master.checked;
      save();
      render();
    });

    els.siteEnabled.addEventListener("change", () => {
      const host = currentHost();
      if (!host) {
        return;
      }
      if (els.siteEnabled.checked) {
        delete settings.disabledSites[host];
      } else {
        settings.disabledSites[host] = true;
      }
      save();
      render();
    });

    els.themeList.addEventListener("change", (event) => {
      const input = event.target;
      if (!(input instanceof HTMLInputElement) || !input.dataset.theme) {
        return;
      }
      settings.themes[input.dataset.theme] = input.checked;
      save();
    });

    els.reset.addEventListener("click", () => {
      settings = CP.defaultSettings();
      save();
      render();
    });

    browser.storage.onChanged.addListener((changes, area) => {
      if (area !== "local" || !changes.settings) {
        return;
      }
      settings = CP.normalizeSettings(changes.settings.newValue);
      render();
    });
  }

  async function init() {
    settings = await CP.loadSettings();
    try {
      const tabs = await browser.tabs.query({ active: true, currentWindow: true });
      currentUrl = (tabs && tabs[0] && tabs[0].url) || "";
    } catch {
      currentUrl = "";
    }
    bind();
    render();
  }

  init();
})();
