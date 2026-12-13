(() => {
  const $ = (id) => document.getElementById(id);
  let ticketsPage = 1;
  let flagsPage = 1;

  function text(el, value) {
    if (!el) return;
    el.textContent = value == null ? "" : String(value);
  }

  function setStatus(el, message, isError) {
    if (!el) return;
    el.classList.toggle("error", Boolean(isError));
    text(el, message);
  }

  function capitalizeStatus(status) {
    const raw = String(status || "").trim();
    if (!raw) return "Unknown";
    return raw.charAt(0).toUpperCase() + raw.slice(1).toLowerCase();
  }

  function formatCount(value) {
    const n = Number(value);
    if (!Number.isFinite(n)) return value == null ? "" : String(value);
    return n.toLocaleString("en-IN");
  }

  function badge(status) {
    const span = document.createElement("span");
    const normalized = String(status || "").toLowerCase();
    span.className = `badge ${normalized}`;
    span.textContent = capitalizeStatus(status);
    return span;
  }

  function flagNodes(flags) {
    const frag = document.createDocumentFragment();
    (flags || []).forEach((f) => {
      const span = document.createElement("span");
      span.className = "flag";
      span.textContent = f.label || f.code || "flag";
      span.title = f.detail || "";
      frag.appendChild(span);
    });
    return frag;
  }

  function renderPager(container, page, totalPages, onChange) {
    if (!container) return;
    container.replaceChildren();
    const prev = document.createElement("button");
    prev.type = "button";
    prev.textContent = "Prev";
    prev.disabled = page <= 1;
    prev.addEventListener("click", () => onChange(page - 1));
    const label = document.createElement("span");
    label.className = "page-label";
    label.textContent = `Page ${page} / ${totalPages}`;
    const next = document.createElement("button");
    next.type = "button";
    next.textContent = "Next";
    next.disabled = page >= totalPages;
    next.addEventListener("click", () => onChange(page + 1));
    container.appendChild(prev);
    container.appendChild(label);
    container.appendChild(next);
  }

  function retryButton(label, onClick) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "secondary";
    btn.textContent = label;
    btn.addEventListener("click", onClick);
    return btn;
  }

  async function fetchJson(url) {
    const res = await fetch(url);
    let data = {};
    try {
      data = await res.json();
    } catch (err) {
      console.error("Invalid JSON from", url, err);
      data = {};
    }
    return { res, data };
  }

  async function loadStats() {
    const statusEl = $("stats-status");
    setStatus(statusEl, "Refreshing summary…", false);
    try {
      const { res, data } = await fetchJson("/api/stats");
      if (!res.ok || !data.ok || !data.stats) {
        const msg = (data && data.error) || `Stats failed (${res.status})`;
        console.error("loadStats failed", res.status, data);
        setStatus(statusEl, msg, true);
        statusEl.appendChild(document.createTextNode(" "));
        statusEl.appendChild(retryButton("Retry", () => loadStats()));
        return;
      }
      text(
        $("stat-orders"),
        data.stats.total_orders_display || formatCount(data.stats.total_orders)
      );
      text(
        $("stat-tickets"),
        data.stats.open_tickets_display || formatCount(data.stats.open_tickets)
      );
      text(
        $("stat-delays"),
        data.stats.delayed_shipments_display ||
          formatCount(data.stats.delayed_shipments)
      );
      text(
        $("stat-multi"),
        data.stats.multiple_open_ticket_customers_display ||
          formatCount(data.stats.multiple_open_ticket_customers)
      );
      setStatus(statusEl, "", false);
    } catch (err) {
      console.error("loadStats error", err);
      setStatus(statusEl, "Could not refresh summary counts.", true);
      statusEl.appendChild(document.createTextNode(" "));
      statusEl.appendChild(retryButton("Retry", () => loadStats()));
    }
  }

  function renderOrders(orders) {
    const box = $("orders-box");
    box.replaceChildren();
    if (!orders.length) {
      const p = document.createElement("p");
      p.className = "empty";
      p.textContent = "No orders to display.";
      box.appendChild(p);
      return;
    }
    const wrap = document.createElement("div");
    wrap.className = "table-wrap";
    const table = document.createElement("table");
    const thead = document.createElement("thead");
    const hr = document.createElement("tr");
    [
      "Order ID",
      "Date",
      "Product",
      "Qty",
      "Total",
      "Status",
      "Courier",
      "AWB",
      "Flags",
    ].forEach((h) => {
      const th = document.createElement("th");
      th.textContent = h;
      hr.appendChild(th);
    });
    thead.appendChild(hr);
    table.appendChild(thead);
    const tbody = document.createElement("tbody");
    orders.forEach((o) => {
      const tr = document.createElement("tr");
      const cells = [
        o.order_id,
        o.created_at_display || o.created_at,
        o.product,
        o.quantity,
        o.total_amount_display || o.total_amount,
        null,
        o.courier_display || o.courier || "—",
        o.awb_display || o.awb || "—",
        null,
      ];
      cells.forEach((val, idx) => {
        const td = document.createElement("td");
        if (idx === 5) td.appendChild(badge(o.status_display || o.status));
        else if (idx === 8) td.appendChild(flagNodes(o.flags));
        else td.textContent = val == null || val === "" ? "—" : String(val);
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    box.appendChild(wrap);
  }

  async function runSearch(ev) {
    ev.preventDefault();
    const q = $("search-q").value.trim();
    const status = $("search-status");
    const customerBox = $("customer-box");
    customerBox.classList.add("hidden");
    $("orders-box").replaceChildren();
    setStatus(status, "Searching…", false);

    try {
      const { res, data } = await fetchJson(`/api/search?q=${encodeURIComponent(q)}`);
      if (!data.ok) {
        setStatus(status, data.error || `Search failed (${res.status})`, true);
        return;
      }
      setStatus(
        status,
        `Matched via ${data.match_type}. Showing ${data.orders.length} order(s).`,
        false
      );
      customerBox.classList.remove("hidden");
      customerBox.replaceChildren();
      const title = document.createElement("strong");
      title.textContent = data.customer.customer_name;
      const phone = document.createElement("div");
      phone.textContent = data.customer.customer_phone;
      customerBox.appendChild(title);
      customerBox.appendChild(phone);
      renderOrders(data.orders);
    } catch (err) {
      console.error("runSearch error", err);
      setStatus(status, "Search request failed. Check the console for details.", true);
    }
  }

  function renderTickets(tickets) {
    const box = $("tickets-box");
    box.replaceChildren();
    if (!tickets.length) {
      const p = document.createElement("p");
      p.className = "empty";
      p.textContent = "No open tickets.";
      box.appendChild(p);
      return;
    }
    tickets.forEach((t) => {
      const card = document.createElement("article");
      card.className = "ticket";
      card.dataset.ticketId = t.ticket_id;

      const meta = document.createElement("div");
      meta.className = "ticket-meta";
      [
        t.ticket_id,
        t.customer_name,
        t.customer_phone,
        t.channel_display || capitalizeStatus(t.channel),
        t.created_at_display || t.created_at,
      ].forEach((v) => {
        const span = document.createElement("span");
        span.textContent = v;
        meta.appendChild(span);
      });
      card.appendChild(meta);

      const msgLabel = document.createElement("div");
      msgLabel.textContent = "Customer message";
      const msg = document.createElement("div");
      msg.className = "message";
      msg.textContent = t.message;
      card.appendChild(msgLabel);
      card.appendChild(msg);

      if (t.latest_order) {
        const lo = document.createElement("div");
        lo.appendChild(document.createTextNode("Latest order: "));
        const strong = document.createElement("strong");
        strong.textContent = t.latest_order.order_id;
        lo.appendChild(strong);
        lo.appendChild(document.createTextNode(" "));
        lo.appendChild(
          badge(t.latest_order.status_display || t.latest_order.status)
        );
        if (t.latest_order.total_amount_display) {
          lo.appendChild(
            document.createTextNode(` · ${t.latest_order.total_amount_display}`)
          );
        }
        card.appendChild(lo);
      } else {
        const lo = document.createElement("p");
        lo.className = "empty";
        lo.textContent = "No matching customer order found.";
        card.appendChild(lo);
      }

      (t.warnings || []).forEach((w) => {
        const warn = document.createElement("div");
        warn.className = "warn";
        warn.textContent = w.detail || w.label;
        card.appendChild(warn);
      });
      card.appendChild(flagNodes(t.flags));

      const replyLabel = document.createElement("div");
      replyLabel.textContent = "Suggested reply";
      const ta = document.createElement("textarea");
      ta.rows = 5;
      ta.value = t.suggested_reply || "";
      const actions = document.createElement("div");
      actions.className = "reply-actions";
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "secondary";
      btn.textContent = "Copy Reply";
      const ok = document.createElement("span");
      ok.className = "copy-ok";
      btn.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(ta.value);
          ok.textContent = "Copied";
          setTimeout(() => {
            ok.textContent = "";
          }, 1500);
        } catch (err) {
          console.error("clipboard copy failed", err);
          ok.textContent = "Copy failed";
        }
      });
      actions.appendChild(btn);
      actions.appendChild(ok);
      card.appendChild(replyLabel);
      card.appendChild(ta);
      card.appendChild(actions);
      box.appendChild(card);
    });
  }

  async function loadTickets(page = ticketsPage) {
    ticketsPage = page;
    const statusEl = $("tickets-status");
    const perPage = Number(($("tickets-per-page") || {}).value || 20);
    setStatus(statusEl, "Loading tickets…", false);
    try {
      const { res, data } = await fetchJson(
        `/api/tickets?page=${ticketsPage}&per_page=${perPage}`
      );
      if (!res.ok || !data.ok || !Array.isArray(data.tickets)) {
        console.error("loadTickets failed", res.status, data);
        setStatus(
          statusEl,
          (data && data.error) || `Failed to load tickets (${res.status}).`,
          true
        );
        statusEl.appendChild(document.createTextNode(" "));
        statusEl.appendChild(retryButton("Retry", () => loadTickets(ticketsPage)));
        $("tickets-box").replaceChildren();
        return;
      }
      setStatus(
        statusEl,
        `${formatCount(data.count)} open ticket(s) · showing page ${data.page}`,
        false
      );
      renderTickets(data.tickets);
      renderPager($("tickets-pager"), data.page, data.total_pages, loadTickets);
    } catch (err) {
      console.error("loadTickets error", err);
      setStatus(statusEl, "Tickets request failed. Check the console for details.", true);
      statusEl.appendChild(document.createTextNode(" "));
      statusEl.appendChild(retryButton("Retry", () => loadTickets(ticketsPage)));
    }
  }

  async function loadFlags(page = flagsPage) {
    flagsPage = page;
    const statusEl = $("flags-status");
    const perPage = Number(($("flags-per-page") || {}).value || 10);
    setStatus(statusEl, "Loading flags…", false);
    try {
      const { res, data } = await fetchJson(
        `/api/flags?page=${flagsPage}&per_page=${perPage}`
      );
      if (!res.ok || !data.ok) {
        console.error("loadFlags failed", res.status, data);
        setStatus(
          statusEl,
          (data && data.error) || `Failed to load flags (${res.status}).`,
          true
        );
        statusEl.appendChild(document.createTextNode(" "));
        statusEl.appendChild(retryButton("Retry", () => loadFlags(flagsPage)));
        return;
      }
      setStatus(
        statusEl,
        `Reference: ${
          data.reference_datetime_display || data.reference_datetime || "now"
        } · ${data.limitation || ""}`,
        false
      );

      const delayBox = $("delay-box");
      delayBox.replaceChildren();
      const delays = data.delayed_shipments || [];
      if (!delays.length) {
        const p = document.createElement("p");
        p.className = "empty";
        p.textContent = "No delayed shipped orders on this page.";
        delayBox.appendChild(p);
      } else {
        const list = document.createElement("div");
        list.className = "card-list";
        delays.forEach((o) => {
          const a = document.createElement("article");
          const flagDetail =
            (o.flags || []).map((f) => f.detail).filter(Boolean)[0] || "";
          a.innerHTML = "";
          a.appendChild(
            document.createTextNode(
              `${o.order_id} · ${o.customer_name} · ${o.customer_phone} · ${
                o.created_at_display || o.created_at
              } · ${o.courier_display || o.courier || "—"} / ${
                o.awb_display || o.awb || "—"
              }`
            )
          );
          if (flagDetail) {
            const detail = document.createElement("div");
            detail.className = "warn";
            detail.textContent = flagDetail;
            a.appendChild(detail);
          }
          list.appendChild(a);
        });
        delayBox.appendChild(list);
      }

      const multiBox = $("multi-box");
      multiBox.replaceChildren();
      const multi = data.multiple_open_ticket_customers || [];
      if (!multi.length) {
        const p = document.createElement("p");
        p.className = "empty";
        p.textContent = "No multi-ticket customers on this page.";
        multiBox.appendChild(p);
      } else {
        const list = document.createElement("div");
        list.className = "card-list";
        multi.forEach((c) => {
          const a = document.createElement("article");
          a.textContent = `${c.customer_name} · ${c.customer_phone} · ${c.open_ticket_count} open tickets`;
          list.appendChild(a);
        });
        multiBox.appendChild(list);
      }

      const totalPages = Math.max(
        data.delayed_total_pages || 1,
        data.multi_total_pages || 1
      );
      renderPager($("flags-pager"), data.page, totalPages, loadFlags);
    } catch (err) {
      console.error("loadFlags error", err);
      setStatus(statusEl, "Flags request failed. Check the console for details.", true);
      statusEl.appendChild(document.createTextNode(" "));
      statusEl.appendChild(retryButton("Retry", () => loadFlags(flagsPage)));
    }
  }

  function wireUi() {
    const form = $("search-form");
    if (form) form.addEventListener("submit", runSearch);
    const ticketsSelect = $("tickets-per-page");
    if (ticketsSelect) {
      ticketsSelect.addEventListener("change", () => loadTickets(1));
    }
    const flagsSelect = $("flags-per-page");
    if (flagsSelect) {
      flagsSelect.addEventListener("change", () => loadFlags(1));
    }
  }

  // Load each section independently so one failure cannot blank the others.
  wireUi();
  loadStats();
  loadTickets(1);
  loadFlags(1);
})();
