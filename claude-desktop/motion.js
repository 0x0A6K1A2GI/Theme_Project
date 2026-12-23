/* New-message entrance marker for the Claude Desktop warm-paper theme.
   Loaded by the patched app.asar hook on dom-ready. Only transcript rows
   added after startup are tagged, so history loading and virtualized rows
   do not replay the CSS entrance. */
(() => {
  if (window.__claudeDesktopThemeMotion) return;
  window.__claudeDesktopThemeMotion = true;

  const ENTER_ATTR = "data-claude-enter";
  const BATCH_MS = 120;
  const ARM_SETTLE_MS = 700;
  const ARM_MAX_MS = 2400;

  let armed = false;
  let pending = new Set();
  let flushTimer = 0;
  let lastText = "";
  let lastAt = 0;

  const motionDisabled = () =>
    window.matchMedia("(prefers-reduced-motion: reduce)").matches ||
    document.documentElement.hasAttribute("data-motion-rest") ||
    document.documentElement.getAttribute("data-reduce-motion") === "true" ||
    document.querySelector('[data-reduce-motion="true"]') !== null;

  const markUserBubble = (host) => {
    const bubble = host.querySelector(".cds-message-bubble");
    if (!bubble || bubble.hasAttribute(ENTER_ATTR)) return;
    const text = (bubble.textContent || "").trim();
    const now = Date.now();
    if (text && text === lastText && now - lastAt < 1500) return;
    lastText = text;
    lastAt = now;
    bubble.setAttribute(ENTER_ATTR, "user");
    const done = () => {
      bubble.removeAttribute(ENTER_ATTR);
      bubble.removeEventListener("animationend", onEnd);
    };
    const onEnd = (event) => {
      if (event.target === bubble && event.animationName === "claude-ink-settle") done();
    };
    bubble.addEventListener("animationend", onEnd);
    setTimeout(done, 900);
  };

  const isFreshBottomMessage = (host) => {
    const rect = host.getBoundingClientRect();
    if (rect.height <= 0) return false;
    if (rect.bottom <= 0 || rect.top >= window.innerHeight) return false;
    const scroller = host.closest("[data-autoscroll-container]");
    if (scroller) {
      const view = scroller.getBoundingClientRect();
      if (view.height > 0 && rect.top < view.top + view.height * 0.35) return false;
    }
    return true;
  };

  const flush = () => {
    flushTimer = 0;
    const batch = pending;
    pending = new Set();
    if (!armed || batch.size !== 1) return;
    const host = batch.values().next().value;
    if (!host.isConnected || !host.closest("[data-transcript-row]")) return;
    if (!isFreshBottomMessage(host) || motionDisabled()) return;
    markUserBubble(host);
  };

  const collect = (node) => {
    if (!(node instanceof Element)) return;
    const hosts = [];
    if (node.matches('[data-cds="UserMessage"]')) hosts.push(node);
    hosts.push(...node.querySelectorAll('[data-cds="UserMessage"]'));
    if (hosts.length) {
      for (const host of hosts) pending.add(host);
      return;
    }
    const bubble = node.matches(".cds-message-bubble") ? node : node.querySelector(".cds-message-bubble");
    const host = bubble && bubble.closest('[data-cds="UserMessage"]');
    if (host) pending.add(host);
  };

  const staggerPanel = (panel) => {
    if (!panel || !panel.hasAttribute("data-open")) {
      if (panel) panel.removeAttribute("data-claude-open");
      return;
    }
    panel.setAttribute("data-claude-open", "");
    let index = 0;
    for (const row of panel.querySelectorAll(".cds-row-line")) {
      row.style.setProperty("--claude-stagger", String(Math.min(index, 6)));
      index += 1;
    }
  };

  const markPanels = (node) => {
    if (!(node instanceof Element)) return;
    if (node.matches("[data-cds-row-panel][data-open]")) staggerPanel(node);
    for (const panel of node.querySelectorAll("[data-cds-row-panel][data-open]")) staggerPanel(panel);
  };

  const observer = new MutationObserver((records) => {
    if (!armed) return;
    for (const record of records) {
      if (record.type === "attributes") {
        if (record.target instanceof Element && record.target.matches("[data-cds-row-panel]")) {
          staggerPanel(record.target);
        }
        continue;
      }
      for (const node of record.addedNodes) {
        collect(node);
        markPanels(node);
      }
    }
    if (pending.size && !flushTimer) flushTimer = setTimeout(flush, BATCH_MS);
  });

  const observe = () => {
    if (!document.documentElement) return;
    observer.observe(document.documentElement, {
      childList: true,
      subtree: true,
      attributes: true,
      attributeFilter: ["data-open"],
    });
    let waited = 0;
    const arm = () => {
      if (document.querySelector("[data-transcript-row]")) {
        setTimeout(() => {
          armed = true;
          pending = new Set();
        }, ARM_SETTLE_MS);
        return;
      }
      if (waited >= ARM_MAX_MS) {
        armed = true;
        return;
      }
      waited += 250;
      setTimeout(arm, 250);
    };
    arm();
  };

  if (document.documentElement) observe();
  else window.addEventListener("DOMContentLoaded", observe, { once: true });
})();
