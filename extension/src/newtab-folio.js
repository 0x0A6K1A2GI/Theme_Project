(() => {
  "use strict";

  const STORAGE_THEME = "folio.theme";
  const STORAGE_ENGINE = "folio.engine";

  const LINKS = [
    { name: "GitHub", domain: "github.com", url: "https://github.com", glyph: "GH" },
    { name: "Bilibili", domain: "bilibili.com", url: "https://www.bilibili.com", glyph: "哔" },
    { name: "Wikipedia", domain: "wikipedia.org", url: "https://zh.wikipedia.org", glyph: "W" },
    { name: "Google", domain: "google.com", url: "https://www.google.com", glyph: "G" },
    { name: "YouTube", domain: "youtube.com", url: "https://www.youtube.com", glyph: "YT" },
    { name: "知乎", domain: "zhihu.com", url: "https://www.zhihu.com", glyph: "知" },
    { name: "百度", domain: "baidu.com", url: "https://www.baidu.com", glyph: "百" },
    { name: "网易云音乐", domain: "music.163.com", url: "https://music.163.com", glyph: "云" },
  ];

  const ENGINES = [
    { id: "google", name: "Google", mark: "G", template: "https://www.google.com/search?q=" },
    { id: "bing", name: "Bing", mark: "B", template: "https://www.bing.com/search?q=" },
    { id: "baidu", name: "百度", mark: "百", template: "https://www.baidu.com/s?wd=" },
    { id: "ddg", name: "DuckDuckGo", mark: "D", template: "https://duckduckgo.com/?q=" },
  ];

  const QUOTES = [
    {
      text: "There is no friend as loyal as a book.",
      author: "Ernest Hemingway",
    },
    {
      text: "We read to know we are not alone.",
      author: "C. S. Lewis",
    },
    {
      text: "A room without books is like a body without a soul.",
      author: "Cicero",
    },
    {
      text: "Books are a uniquely portable magic.",
      author: "Stephen King",
    },
    {
      text: "The only thing that you absolutely have to know is the location of the library.",
      author: "Albert Einstein",
    },
    {
      text: "Pile up enough todays and pretty soon you have a tomorrow.",
      author: "Audrey Hepburn",
    },
  ];

  const LEDES = [
    "A quiet page, a warm lamp, and the whole web one keystroke away.",
    "Open the window, let the morning in, and take your time.",
    "Good paper, good company — everything else can wait a moment.",
    "One small page to begin the day, one warm cup to see it through.",
  ];

  const MONTHS_SHORT = [
    "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
  ];
  const WEEKDAYS = [
    "SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY",
  ];

  const store = {
    get(key, fallback) {
      try {
        return localStorage.getItem(key) ?? fallback;
      } catch {
        return fallback;
      }
    },
    set(key, value) {
      try {
        localStorage.setItem(key, value);
      } catch {
        // Ignore storage failures.
      }
    },
  };

  const el = {
    clockHM: document.getElementById("clockHM"),
    clockSec: document.getElementById("clockSec"),
    stampDay: document.getElementById("stampDay"),
    stampMonth: document.getElementById("stampMonth"),
    stampWeekday: document.getElementById("stampWeekday"),
    issueChip: document.getElementById("issueChip"),
    greeting: document.getElementById("greeting"),
    editionLabel: document.getElementById("editionLabel"),
    lede: document.getElementById("lede"),
    themeToggle: document.getElementById("themeToggle"),
    themeLabel: document.getElementById("themeLabel"),
    searchForm: document.getElementById("searchForm"),
    searchInput: document.getElementById("searchInput"),
    engineButton: document.getElementById("engineButton"),
    engineMark: document.getElementById("engineMark"),
    quickLinks: document.getElementById("quickLinks"),
    quote: document.querySelector(".folio-quote"),
    quoteText: document.getElementById("quoteText"),
    quoteAuthor: document.getElementById("quoteAuthor"),
    plate: document.querySelector(".folio-plate"),
  };

  function pad(n) {
    return String(n).padStart(2, "0");
  }

  function dayOfYear(date) {
    const start = new Date(date.getFullYear(), 0, 0);
    return Math.floor((date - start) / 86400000);
  }

  function greetingFor(hour) {
    if (hour < 5) return "STILL UP";
    if (hour < 11) return "GOOD MORNING";
    if (hour < 17) return "GOOD AFTERNOON";
    if (hour < 22) return "GOOD EVENING";
    return "GOOD NIGHT";
  }

  function updateClock() {
    const now = new Date();
    el.clockHM.textContent = `${pad(now.getHours())}:${pad(now.getMinutes())}`;
    el.clockSec.textContent = pad(now.getSeconds());
    el.stampDay.textContent = String(now.getDate());
    el.stampMonth.textContent = MONTHS_SHORT[now.getMonth()];
    el.stampWeekday.textContent = WEEKDAYS[now.getDay()];
    el.issueChip.textContent = `NO. ${String(dayOfYear(now)).padStart(3, "0")}`;
    el.greeting.textContent = greetingFor(now.getHours());
  }

  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    const lamp = theme === "lamp";
    el.themeLabel.textContent = lamp ? "LAMP" : "DAY";
    el.editionLabel.textContent = lamp ? "LAMP EDITION" : "DAY EDITION";
    store.set(STORAGE_THEME, theme);
  }

  function initTheme() {
    const saved = store.get(STORAGE_THEME, "day");
    applyTheme(saved === "lamp" ? "lamp" : "day");
    el.themeToggle.addEventListener("click", () => {
      const next = document.documentElement.dataset.theme === "lamp" ? "day" : "lamp";
      applyTheme(next);
    });
  }

  let quoteIndex = Math.floor(Date.now() / 86400000) % QUOTES.length;

  function renderQuote(index) {
    const quote = QUOTES[index];
    el.quoteText.textContent = quote.text;
    el.quoteAuthor.textContent = quote.author;
  }

  function initQuotes() {
    renderQuote(quoteIndex);
    setInterval(() => {
      el.quote.classList.add("is-fading");
      setTimeout(() => {
        quoteIndex = (quoteIndex + 1) % QUOTES.length;
        renderQuote(quoteIndex);
        el.quote.classList.remove("is-fading");
      }, 400);
    }, 15000);
  }

  function initLede() {
    const index = (new Date().getDate() + new Date().getMonth()) % LEDES.length;
    el.lede.textContent = LEDES[index];
  }

  function initLinks() {
    const fragment = document.createDocumentFragment();
    LINKS.forEach((link, index) => {
      const anchor = document.createElement("a");
      anchor.className = "link-card";
      anchor.href = link.url;
      anchor.title = `${link.name} · ${link.domain}`;

      const indexLabel = document.createElement("span");
      indexLabel.className = "link-index";
      indexLabel.setAttribute("aria-hidden", "true");
      indexLabel.textContent = pad(index + 1);

      const icon = document.createElement("span");
      icon.className = "link-icon";
      icon.setAttribute("aria-hidden", "true");

      const monogram = document.createElement("span");
      monogram.textContent = link.glyph;
      icon.appendChild(monogram);

      const img = document.createElement("img");
      img.alt = "";
      img.loading = "lazy";
      img.referrerPolicy = "no-referrer";
      img.src = `https://www.google.com/s2/favicons?domain=${encodeURIComponent(link.domain)}&sz=64`;
      img.addEventListener("load", () => {
        if (img.naturalWidth > 1) {
          img.classList.add("loaded");
        }
      });
      img.addEventListener("error", () => img.remove());
      icon.appendChild(img);

      const text = document.createElement("span");
      text.className = "link-text";

      const name = document.createElement("span");
      name.className = "link-name";
      name.textContent = link.name;

      const domain = document.createElement("span");
      domain.className = "link-domain";
      domain.textContent = link.domain;

      text.append(name, domain);
      anchor.append(indexLabel, icon, text);
      fragment.appendChild(anchor);
    });
    el.quickLinks.replaceChildren(fragment);
  }

  let engineIndex = 0;

  function currentEngine() {
    return ENGINES[engineIndex];
  }

  function renderEngine() {
    const engine = currentEngine();
    el.engineMark.textContent = engine.mark;
    el.engineButton.title = `当前：${engine.name}（点击切换）`;
    el.engineButton.setAttribute("aria-label", `当前搜索引擎 ${engine.name}，点击切换`);
  }

  function initSearch() {
    const savedEngine = store.get(STORAGE_ENGINE, "google");
    const found = ENGINES.findIndex((engine) => engine.id === savedEngine);
    engineIndex = found >= 0 ? found : 0;
    renderEngine();

    el.engineButton.addEventListener("click", () => {
      engineIndex = (engineIndex + 1) % ENGINES.length;
      store.set(STORAGE_ENGINE, currentEngine().id);
      renderEngine();
      el.searchInput.focus();
    });

    el.searchForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const raw = el.searchInput.value.trim();
      if (!raw) {
        el.searchInput.focus();
        return;
      }

      const explicitScheme = /^(https?|file|about):/i.test(raw);
      const hasSpace = /\s/.test(raw);
      const looksLikeHost = !hasSpace && /^[^\s/]+(\.[^\s/]+)+([/:?#].*)?$/.test(raw);

      if (explicitScheme || looksLikeHost) {
        window.location.href = explicitScheme ? raw : `https://${raw}`;
        return;
      }

      window.location.href = currentEngine().template + encodeURIComponent(raw);
    });
  }

  function isTypingTarget(target) {
    if (!(target instanceof Element)) {
      return false;
    }
    return Boolean(target.closest("input, textarea, select, [contenteditable='true']"));
  }

  function initKeyboard() {
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && document.activeElement === el.searchInput) {
        el.searchInput.blur();
        return;
      }
      if (isTypingTarget(event.target) || event.ctrlKey || event.metaKey || event.altKey) {
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
          event.preventDefault();
          el.searchInput.focus();
          el.searchInput.select();
        }
        return;
      }
      if (event.key === "/" || ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k")) {
        event.preventDefault();
        el.searchInput.focus();
        el.searchInput.select();
      }
    });
  }

  function initPlateParallax() {
    if (!el.plate || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      return;
    }
    let targetX = 0;
    let targetY = 0;
    let curX = 0;
    let curY = 0;

    window.addEventListener("pointermove", (event) => {
      targetX = (event.clientX / Math.max(1, window.innerWidth)) * 2 - 1;
      targetY = (event.clientY / Math.max(1, window.innerHeight)) * 2 - 1;
    });

    function tick() {
      curX += (targetX - curX) * 0.06;
      curY += (targetY - curY) * 0.06;
      el.plate.style.setProperty("--px", (curX * -9).toFixed(2));
      el.plate.style.setProperty("--py", (curY * -7).toFixed(2));
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  updateClock();
  setInterval(updateClock, 500);
  initTheme();
  initQuotes();
  initLede();
  initLinks();
  initSearch();
  initKeyboard();
  initPlateParallax();
})();
