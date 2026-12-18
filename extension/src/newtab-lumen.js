(() => {
  "use strict";

  const STORAGE_THEME = "lumen.theme";
  const STORAGE_ENGINE = "lumen.engine";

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
      text: "We are all in the gutter, but some of us are looking at the stars.",
      author: "Oscar Wilde",
    },
    {
      text: "The details are not the details. They make the design.",
      author: "Charles Eames",
    },
    {
      text: "Simplicity is the ultimate sophistication.",
      author: "Leonardo da Vinci",
    },
    {
      text: "The best way to predict the future is to invent it.",
      author: "Alan Kay",
    },
    {
      text: "Design is not just what it looks like and feels like. Design is how it works.",
      author: "Steve Jobs",
    },
    {
      text: "Make it work, make it right, make it fast.",
      author: "Kent Beck",
    },
  ];

  const MONTHS = [
    "JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE",
    "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER",
  ];
  const MONTHS_SHORT = [
    "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
  ];
  const WEEKDAYS = [
    "SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY",
  ];
  const WEEKDAYS_SHORT = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"];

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
        // Ignore storage errors (private mode etc.).
      }
    },
  };

  /* ------------------------------------------------------------------------
     Clock / date / greeting
     ------------------------------------------------------------------------ */

  const el = {
    clockHM: document.getElementById("clockHM"),
    clockSec: document.getElementById("clockSec"),
    dateline: document.getElementById("dateline"),
    dateChip: document.getElementById("dateChip"),
    greeting: document.getElementById("greeting"),
    sessionLabel: document.getElementById("sessionLabel"),
    quoteText: document.getElementById("quoteText"),
    quoteAuthor: document.getElementById("quoteAuthor"),
    quote: document.querySelector(".quote"),
    searchForm: document.getElementById("searchForm"),
    searchInput: document.getElementById("searchInput"),
    engineButton: document.getElementById("engineButton"),
    engineMark: document.getElementById("engineMark"),
    links: document.getElementById("quickLinks"),
    instrument: document.querySelector(".instrument"),
    labelAz: document.getElementById("labelAz"),
    labelDec: document.getElementById("labelDec"),
    themeToggle: document.getElementById("themeToggle"),
  };

  function pad(n) {
    return String(n).padStart(2, "0");
  }

  function greetingFor(hour) {
    if (hour < 5) return "GOOD NIGHT";
    if (hour < 11) return "GOOD MORNING";
    if (hour < 17) return "GOOD AFTERNOON";
    if (hour < 22) return "GOOD EVENING";
    return "GOOD NIGHT";
  }

  function updateClock() {
    const now = new Date();
    el.clockHM.textContent = `${pad(now.getHours())}:${pad(now.getMinutes())}`;
    el.clockSec.textContent = pad(now.getSeconds());
    el.dateline.textContent = `${WEEKDAYS[now.getDay()]} · ${now.getDate()} ${MONTHS[now.getMonth()]} ${now.getFullYear()}`;
    el.dateChip.textContent = `${WEEKDAYS_SHORT[now.getDay()]} · ${now.getDate()} ${MONTHS_SHORT[now.getMonth()]}`;
    el.greeting.textContent = greetingFor(now.getHours());
  }

  /* ------------------------------------------------------------------------
     Theme
     ------------------------------------------------------------------------ */

  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    el.sessionLabel.textContent = theme === "dark" ? "NOCTURNE" : "GALLERY";
    store.set(STORAGE_THEME, theme);
  }

  function initTheme() {
    const saved = store.get(STORAGE_THEME, null);
    applyTheme(saved === "light" || saved === "dark" ? saved : "dark");
    el.themeToggle.addEventListener("click", () => {
      const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      applyTheme(next);
    });
  }

  /* ------------------------------------------------------------------------
     Quotes
     ------------------------------------------------------------------------ */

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
      }, 440);
    }, 14000);
  }

  /* ------------------------------------------------------------------------
     Quick links
     ------------------------------------------------------------------------ */

  function initLinks() {
    const fragment = document.createDocumentFragment();
    for (const link of LINKS) {
      const anchor = document.createElement("a");
      anchor.className = "link-card";
      anchor.href = link.url;
      anchor.title = `${link.name} · ${link.domain}`;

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
      anchor.append(icon, text);
      fragment.appendChild(anchor);
    }
    el.links.replaceChildren(fragment);
  }

  /* ------------------------------------------------------------------------
     Search
     ------------------------------------------------------------------------ */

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
        let target = raw;
        if (!explicitScheme) {
          target = `https://${raw}`;
        }
        window.location.href = target;
        return;
      }

      window.location.href = currentEngine().template + encodeURIComponent(raw);
    });
  }

  /* ------------------------------------------------------------------------
     Keyboard
     ------------------------------------------------------------------------ */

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

  /* ------------------------------------------------------------------------
     Starfield + subtle instrument parallax
     ------------------------------------------------------------------------ */

  function initAtmosphere() {
    const canvas = document.getElementById("starfield");
    const ctx = canvas.getContext("2d");
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let width = 0;
    let height = 0;
    let dpr = 1;
    let stars = [];
    let rafId = 0;

    const pointer = { x: 0, y: 0, tx: 0, ty: 0 };

    function resize() {
      width = window.innerWidth;
      height = window.innerHeight;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const count = Math.max(60, Math.min(170, Math.round((width * height) / 13000)));
      stars = Array.from({ length: count }, () => ({
        x: Math.random() * width,
        y: Math.random() * height,
        z: 0.35 + Math.random() * 0.9,
        r: 0.4 + Math.random() * 1.25,
        phase: Math.random() * Math.PI * 2,
        speed: 0.3 + Math.random() * 0.9,
      }));
    }

    function draw(time = 0) {
      ctx.clearRect(0, 0, width, height);
      const theme = document.documentElement.dataset.theme;
      const base = theme === "light" ? "18, 21, 30" : "245, 241, 233";

      pointer.x += (pointer.tx - pointer.x) * 0.035;
      pointer.y += (pointer.ty - pointer.y) * 0.035;

      for (let i = 0; i < stars.length; i++) {
        const star = stars[i];
        const parallaxX = pointer.x * star.z * 11;
        const parallaxY = pointer.y * star.z * 11;
        const twinkle = reduceMotion ? 0.55 : 0.32 + 0.38 * (0.5 + 0.5 * Math.sin(time * 0.0009 * star.speed + star.phase));

        let x = (star.x + parallaxX) % width;
        let y = (star.y + parallaxY) % height;
        if (x < 0) x += width;
        if (y < 0) y += height;

        ctx.beginPath();
        ctx.arc(x, y, star.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${base}, ${twinkle * (theme === "light" ? 0.55 : 0.75)})`;
        ctx.fill();

        if (i < 34) {
          for (let j = i + 1; j < 34; j++) {
            const other = stars[j];
            const ox = (other.x + pointer.x * other.z * 11) % width;
            const oy = (other.y + pointer.y * other.z * 11) % height;
            const dx = x - ox;
            const dy = y - oy;
            const dist = dx * dx + dy * dy;
            if (dist < 15000) {
              ctx.beginPath();
              ctx.moveTo(x, y);
              ctx.lineTo(ox, oy);
              ctx.strokeStyle = `rgba(${base}, ${(1 - dist / 15000) * (theme === "light" ? 0.08 : 0.12)})`;
              ctx.lineWidth = 0.6;
              ctx.stroke();
            }
          }
        }
      }
    }

    function loop(time) {
      draw(time);
      rafId = requestAnimationFrame(loop);
    }

    resize();
    window.addEventListener("resize", () => {
      resize();
      if (reduceMotion) draw();
    });

    if (reduceMotion) {
      draw();
    } else {
      rafId = requestAnimationFrame(loop);
    }

    window.addEventListener("pointermove", (event) => {
      pointer.tx = (event.clientX / Math.max(1, width)) * 2 - 1;
      pointer.ty = (event.clientY / Math.max(1, height)) * 2 - 1;

      if (el.instrument) {
        el.instrument.style.translate = `${pointer.tx * -10}px ${pointer.ty * -10}px`;
      }
      if (el.labelAz) {
        el.labelAz.textContent = `AZ ${(274.6 + pointer.tx * 1.8).toFixed(1)}°`;
      }
      if (el.labelDec) {
        el.labelDec.textContent = `DEC ${(23.4 + pointer.ty * 0.9).toFixed(1)}°`;
      }
    });

    document.addEventListener("visibilitychange", () => {
      if (document.hidden) {
        cancelAnimationFrame(rafId);
      } else if (!reduceMotion) {
        rafId = requestAnimationFrame(loop);
      }
    });
  }

  /* ------------------------------------------------------------------------
     Boot
     ------------------------------------------------------------------------ */

  updateClock();
  setInterval(updateClock, 500);
  initTheme();
  initQuotes();
  initLinks();
  initSearch();
  initKeyboard();
  initAtmosphere();
})();
