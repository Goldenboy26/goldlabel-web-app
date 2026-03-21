/**
 * realtime.js — paste this in your layout.html <script> block
 * or include as a static file.
 *
 * Handles:
 *   - new_sales_order
 *   - new_delivery
 *   - new_invoice
 *   - heartbeat / reconnect
 */

(function () {
  const STREAM_URL = "/stream/sales-orders";
  let es = null;
  let reconnectDelay = 3000;

  // ── Toast notification container ──────────────────────────
  function ensureToastContainer() {
    if (document.getElementById("rt-toast-container")) return;
    const div = document.createElement("div");
    div.id = "rt-toast-container";
    div.style.cssText = `
      position: fixed; bottom: 24px; right: 24px;
      z-index: 9999; display: flex; flex-direction: column;
      gap: 10px; max-width: 380px;
    `;
    document.body.appendChild(div);
  }

  function showToast({ title, body, type = "info", href = null }) {
    ensureToastContainer();
    const colors = {
      info:    { bg: "#1e3a5f", border: "#1a56db", icon: "🔵" },
      success: { bg: "#14532d", border: "#16a34a", icon: "🟢" },
      warning: { bg: "#78350f", border: "#d97706", icon: "🟡" },
    };
    const c = colors[type] || colors.info;

    const toast = document.createElement("div");
    toast.style.cssText = `
      background: ${c.bg}; border-left: 4px solid ${c.border};
      color: white; padding: 14px 18px; border-radius: 8px;
      box-shadow: 0 4px 20px rgba(0,0,0,0.4);
      font-family: system-ui, sans-serif; font-size: 13px;
      cursor: ${href ? "pointer" : "default"};
      animation: slideIn 0.3s ease; position: relative;
    `;

    toast.innerHTML = `
      <div style="font-weight:700; font-size:14px; margin-bottom:4px;">
        ${c.icon} ${title}
      </div>
      <div style="opacity:0.85; line-height:1.5;">${body}</div>
      <div style="
        position:absolute; top:8px; right:10px; cursor:pointer;
        opacity:0.6; font-size:16px; line-height:1;
      " onclick="this.parentElement.remove()">×</div>
    `;

    if (href) {
      toast.addEventListener("click", () => window.open(href, "_blank"));
    }

    document.getElementById("rt-toast-container").appendChild(toast);

    // Auto-dismiss after 8 seconds
    setTimeout(() => {
      toast.style.transition = "opacity 0.5s";
      toast.style.opacity = "0";
      setTimeout(() => toast.remove(), 500);
    }, 8000);
  }

  // ── Status indicator in the navbar ────────────────────────
  function setStatus(connected) {
    let dot = document.getElementById("rt-status-dot");
    if (!dot) {
      dot = document.createElement("span");
      dot.id = "rt-status-dot";
      dot.title = "Real-time connection status";
      dot.style.cssText = `
        display: inline-block; width: 9px; height: 9px;
        border-radius: 50%; margin-left: 8px;
        vertical-align: middle; transition: background 0.3s;
      `;
      // Try to append to .navbar-nav or just body
      const nav = document.querySelector(".navbar-nav") || document.querySelector(".navbar");
      if (nav) nav.appendChild(dot);
    }
    dot.style.background = connected ? "#22c55e" : "#ef4444";
    dot.title = connected ? "Live updates: connected" : "Live updates: reconnecting...";
  }

  // ── Table row injection ────────────────────────────────────
  function prependTableRow(tableId, cells) {
    const tbody = document.querySelector(`#${tableId} tbody`);
    if (!tbody) return;

    const tr = document.createElement("tr");
    tr.style.cssText = "background: #fffbeb; animation: highlight 2s ease forwards;";
    tr.innerHTML = cells.map(c => `<td>${c}</td>`).join("");
    tbody.insertBefore(tr, tbody.firstChild);

    // If DataTable is active, redraw
    if (window.$ && $.fn.DataTable && $(`#${tableId}`).DataTable) {
      try { $(`#${tableId}`).DataTable().row.add($(tr)).draw(false); } catch (_) {}
    }

    // Fade the highlight after 3s
    setTimeout(() => { tr.style.background = ""; }, 3000);
  }

  function formatCurrency(val) {
    return val != null
      ? "₱ " + parseFloat(val).toLocaleString("en-PH", { minimumFractionDigits: 2 })
      : "—";
  }

  function formatDate(val) {
    if (!val) return "—";
    const d = new Date(val);
    return d.toLocaleDateString("en-PH", { year: "numeric", month: "short", day: "2-digit" });
  }

  // ── Event Handlers ─────────────────────────────────────────
  const handlers = {
    new_sales_order(data) {
      showToast({
        title: "New Sales Order",
        body: `<b>SO#${data.DocNum}</b> — ${data.CardName}<br>
               ${formatDate(data.DocDate)} · ${formatCurrency(data.DocTotal)}`,
        type: "success",
        href: `/orders/${data.DocEntry}`
      });

      prependTableRow("deliveriesTable", [
        `<a href="/orders/${data.DocEntry}" target="_blank">${data.DocNum}</a>`,
        formatDate(data.DocDate),
        data.CardCode,
        data.CardName,
        formatCurrency(data.DocTotal),
        `<span class="badge badge-success">Open</span>`
      ]);
    },

    new_delivery(data) {
      showToast({
        title: "New Delivery Note",
        body: `<b>DN#${data.DocNum}</b> — ${data.CardName}<br>
               ${formatDate(data.DocDate)} · ${formatCurrency(data.DocTotal)}`,
        type: "info",
        href: `/deliveries/${data.DocEntry}`
      });

      prependTableRow("deliveriesTable", [
        `<a href="/deliveries/${data.DocEntry}" target="_blank">${data.DocNum}</a>`,
        formatDate(data.DocDate),
        data.CardCode,
        data.CardName,
        formatCurrency(data.DocTotal),
      ]);
    },

    new_invoice(data) {
      showToast({
        title: "New A/R Invoice",
        body: `<b>INV#${data.DocNum}</b> — ${data.CardName}<br>
               ${formatDate(data.DocDate)} · ${formatCurrency(data.DocTotal)}`,
        type: "warning",
        href: `/invoices/${data.DocEntry}`
      });
    },

    heartbeat() {
      // silently keep connection alive
    },

    connected(data) {
      setStatus(true);
      console.log("[RT] Connected. Poll interval:", data.poll_interval + "s");
    },
  };

  // ── SSE Connection ─────────────────────────────────────────
  function connect() {
    if (es) { es.close(); }

    es = new EventSource(STREAM_URL);
    setStatus(false);

    es.onopen = () => {
      setStatus(true);
      reconnectDelay = 3000; // reset backoff
    };

    es.onerror = () => {
      setStatus(false);
      es.close();
      // Exponential backoff reconnect (max 30s)
      setTimeout(() => {
        reconnectDelay = Math.min(reconnectDelay * 1.5, 30000);
        connect();
      }, reconnectDelay);
    };

    // Listen for all named events
    ["new_sales_order", "new_delivery", "new_invoice", "heartbeat", "connected", "test"].forEach(evt => {
      es.addEventListener(evt, (e) => {
        try {
          const data = JSON.parse(e.data);
          if (handlers[evt]) handlers[evt](data);
          else console.log("[RT]", evt, data);
        } catch (err) {
          console.warn("[RT] Parse error:", err);
        }
      });
    });
  }

  // ── CSS for animations ─────────────────────────────────────
  const style = document.createElement("style");
  style.textContent = `
    @keyframes slideIn {
      from { transform: translateX(110%); opacity: 0; }
      to   { transform: translateX(0);    opacity: 1; }
    }
    @keyframes highlight {
      0%   { background: #fffbeb; }
      100% { background: transparent; }
    }
  `;
  document.head.appendChild(style);

  // Start on DOM ready
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", connect);
  } else {
    connect();
  }
})();
