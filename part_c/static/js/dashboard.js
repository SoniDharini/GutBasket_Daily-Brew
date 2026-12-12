(() => {
  const $ = (id) => document.getElementById(id);
  let ticketsPage = 1;
  let flagsPage = 1;

  function text(el, value) {
    el.textContent = value == null ? "" : String(value);
  }

  function badge(status) {
    const span = document.createElement("span");
    span.className = `badge ${String(status || "").toLowerCase()}`;
    span.textContent = status || "unknown";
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

  async function fetchJson(url) {
    const res = await fetch(url);
    const data = await res.json().catch(() => ({}));
    return { res, data };
  }

  async function loadStats() {
    const { res, data } = await fetchJson("/api/stats");
    if (!res.ok || !data.ok) {
      text($("stat-orders"), "err");
      return;
    }
    text($("stat-orders"), data.stats.total_orders);
    text($("stat-tickets"), data.stats.open_tickets);
    text($("stat-delays"), data.stats.delayed_shipments);
    text($("stat-multi"), data.stats.multiple_open_ticket_customers);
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
        if (idx === 5) td.appendChild(badge(o.status));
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
    text(status, "Searching…");
    status.classList.remove("error");

    const { res, data } = await fetchJson(`/api/search?q=${encodeURIComponent(q)}`);
    if (!data.ok) {
      status.classList.add("error");
      text(status, data.error || `Search failed (${res.status})`);
      return;
    }
    text(status, `Matched via ${data.match_type}. Showing ${data.orders.length} order(s).`);
    customerBox.classList.remove("hidden");
    customerBox.replaceChildren();
    const title = document.createElement("strong");
    title.textContent = data.customer.customer_name;
    const phone = document.createElement("div");
    phone.textContent = data.customer.customer_phone;
    customerBox.appendChild(title);
    customerBox.appendChild(phone);
    renderOrders(data.orders);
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

      const meta = document.createElement("div");
      meta.className = "ticket-meta";
      [
        t.ticket_id,
        t.customer_name,
        t.customer_phone,
        t.channel,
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
        lo.appendChild(badge(t.latest_order.status));
        if (t.latest_order.total_amount_display) {
          lo.appendChild(document.createTextNode(` · ${t.latest_order.total_amount_display}`));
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
        } catch {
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
    const perPage = Number($("tickets-per-page").value || 10);
    text($("tickets-status"), "Loading tickets…");
    const { res, data } = await fetchJson(
      `/api/tickets?page=${ticketsPage}&per_page=${perPage}`
    );
    if (!res.ok || !data.ok) {
      $("tickets-status").classList.add("error");
      text($("tickets-status"), "Failed to load tickets.");
      return;
    }
    $("tickets-status").classList.remove("error");
    text(
      $("tickets-status"),
      `${data.count} open ticket(s) · showing page ${data.page}`
    );
    renderTickets(data.tickets || []);
    renderPager($("tickets-pager"), data.page, data.total_pages, loadTickets);
  }

  async function loadFlags(page = flagsPage) {
    flagsPage = page;
    const perPage = Number($("flags-per-page").value || 10);
    text($("flags-status"), "Loading flags…");
    const { res, data } = await fetchJson(
      `/api/flags?page=${flagsPage}&per_page=${perPage}`
    );
    if (!res.ok || !data.ok) {
      $("flags-status").classList.add("error");
      text($("flags-status"), "Failed to load flags.");
      return;
    }
    $("flags-status").classList.remove("error");
    text(
      $("flags-status"),
      `Reference: ${data.reference_datetime || "now"} · ${data.limitation || ""}`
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
        a.textContent = `${o.order_id} · ${o.customer_name} · ${o.customer_phone} · ${o.created_at_display || o.created_at} · ${o.courier_display || o.courier || "—"} / ${o.awb_display || o.awb || "—"}`;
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
  }

  $("search-form").addEventListener("submit", runSearch);
  $("tickets-per-page").addEventListener("change", () => loadTickets(1));
  $("flags-per-page").addEventListener("change", () => loadFlags(1));

  Promise.all([loadStats(), loadTickets(1), loadFlags(1)]).catch((err) => {
    console.error(err);
  });
})();
