(() => {
  "use strict";

  const API = {
    items: "/api/items",
    transactionsIn: "/api/transactions/in",
    transactionsOut: "/api/transactions/out",
    transactions: "/api/transactions",
    dashboard: "/api/dashboard",
  };

  const VIEW_TITLES = {
    dashboard: "Dashboard",
    inventaris: "Inventaris",
    transaksi: "Transaksi",
    riwayat: "Riwayat",
  };

  const ICONS = {
    eye: '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 4c4.2 0 7.2 3.3 8.4 6-1.2 2.7-4.2 6-8.4 6S2.8 12.7 1.6 10C2.8 7.3 5.8 4 10 4m0 2a4 4 0 1 0 0 8 4 4 0 0 0 0-8m0 2a2 2 0 1 1 0 4 2 2 0 0 1 0-4"/></svg>',
    pencil: '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="m13.6 2.6 3.8 3.8L7.8 16H4v-3.8zm-.1 2.8-8 8v.7h.7l8-8zM3 18h14v1H3z"/></svg>',
    trash: '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M7 2h6v2h4v2H3V4h4zm-2 6h10l-1 10H6zM8 9v7h1V9zm3 0v7h1V9z"/></svg>',
  };

  const numberFormatter = new Intl.NumberFormat("id-ID");
  const shortDate = new Intl.DateTimeFormat("id-ID", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
  const shortTime = new Intl.DateTimeFormat("id-ID", {
    hour: "2-digit",
    minute: "2-digit",
  });

  const state = {
    items: [],
    dashboard: null,
    transactions: [],
    query: "",
    historyFilter: "ALL",
    view: "dashboard",
    editingId: null,
    detailId: null,
    deleteId: null,
    deleteName: "",
    loaded: false,
    pending: 0,
    error: null,
  };

  let loadSequence = 0;

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

  const els = {};

  class ApiError extends Error {
    constructor(message, errors = {}, status = 0) {
      super(message);
      this.name = "ApiError";
      this.errors = errors;
      this.status = status;
    }
  }

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (character) => {
      const entities = {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      };
      return entities[character];
    });
  }

  function formatNumber(value) {
    const number = Number(value);
    return numberFormatter.format(Number.isFinite(number) ? number : 0);
  }

  function formatRupiah(value) {
    const raw = String(value ?? "").replace(/[^\d-]/g, "");
    if (!raw || raw === "-") return "Rp 0";
    const negative = raw.startsWith("-");
    const digits = negative ? raw.slice(1) : raw;
    const grouped = digits.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    return `${negative ? "-" : ""}Rp ${grouped}`;
  }

  function formatDateTime(iso) {
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "—";
    return `${shortDate.format(date)} · ${shortTime.format(date)}`;
  }

  function todayLabel() {
    return new Intl.DateTimeFormat("id-ID", {
      weekday: "long",
      day: "numeric",
      month: "long",
      year: "numeric",
    }).format(new Date());
  }

  function parseIntegerField(raw) {
    const text = String(raw ?? "").trim();
    if (text === "") return NaN;
    const value = Number(text);
    return Number.isInteger(value) ? value : NaN;
  }

  function statusBadge(item) {
    return item.is_low_stock
      ? '<span class="badge badge-low">Stok rendah</span>'
      : '<span class="badge badge-ok">Aman</span>';
  }

  function typeBadge(type) {
    return type === "IN"
      ? '<span class="badge badge-in">Masuk</span>'
      : '<span class="badge badge-out">Keluar</span>';
  }

  function emptyRow(colspan, title, text) {
    return `<tr><td colspan="${colspan}" class="empty-state"><strong>${escapeHtml(
      title,
    )}</strong><p>${escapeHtml(text)}</p></td></tr>`;
  }

  function actionButton(action, label, id, icon) {
    const danger = action === "delete" ? " danger" : "";
    return `<button type="button" class="icon-action${danger}" data-action="${action}" data-id="${id}" aria-label="${escapeHtml(
      label,
    )}">${icon}</button>`;
  }

  function cacheElements() {
    els.today = $("#today-label");
    els.progress = $("#global-progress");
    els.errorBanner = $("#error-banner");
    els.errorMessage = $("#error-message");
    els.retryButton = $("#retry-button");
    els.metricStock = $("#metric-stock");
    els.metricItems = $("#metric-items");
    els.metricLow = $("#metric-low");
    els.metricValue = $("#metric-value");
    els.heroItems = $("#hero-items");
    els.heroLow = $("#hero-low");
    els.lowCount = $("#low-count");
    els.recentBody = $("#recent-body");
    els.lowList = $("#low-list");
    els.searchInput = $("#search-input");
    els.inventoryCount = $("#inventory-count");
    els.inventoryBody = $("#inventory-body");
    els.historyCount = $("#history-count");
    els.historyBody = $("#history-body");
    els.toastRegion = $("#toast-region");
    els.itemDialog = $("#item-dialog");
    els.itemForm = $("#item-form");
    els.itemDialogTitle = $("#item-dialog-title");
    els.itemDialogKicker = $("#item-dialog-kicker");
    els.stockField = $("#stock-field");
    els.itemFormError = $("#item-form-error");
    els.itemSubmit = $("#item-submit");
    els.detailDialog = $("#detail-dialog");
    els.detailTitle = $("#detail-title");
    els.detailContent = $("#detail-content");
    els.detailEdit = $("#detail-edit");
    els.confirmDialog = $("#confirm-dialog");
    els.confirmName = $("#confirm-name");
    els.confirmDelete = $("#confirm-delete");
  }

  async function request(path, options = {}) {
    const headers = { Accept: "application/json", ...(options.headers || {}) };
    if (options.body !== undefined) headers["Content-Type"] = "application/json";
    beginRequest();
    let response;
    try {
      response = await fetch(path, {
        method: options.method || "GET",
        headers,
        body: options.body,
      });
    } catch (error) {
      endRequest();
      throw new ApiError(
        "Tidak dapat terhubung ke server. Periksa apakah aplikasi masih berjalan.",
        {},
        0,
      );
    }

    let body;
    try {
      body = await response.json();
    } catch (error) {
      endRequest();
      throw new ApiError(
        "Respons server tidak valid.",
        {},
        response.status,
      );
    }
    endRequest();

    if (!response.ok || !body || body.success !== true) {
      throw new ApiError(
        (body && body.message) || "Permintaan gagal.",
        (body && body.errors) || {},
        response.status,
      );
    }
    return body;
  }

  function beginRequest() {
    state.pending += 1;
    els.progress.hidden = false;
  }

  function endRequest() {
    state.pending = Math.max(0, state.pending - 1);
    if (state.pending === 0) els.progress.hidden = true;
  }

  async function loadAll() {
    const sequence = ++loadSequence;
    try {
      const [dashboard, items, transactions] = await Promise.all([
        request(API.dashboard),
        request(API.items),
        request(API.transactions),
      ]);
      if (sequence !== loadSequence) return;
      state.dashboard = dashboard.data;
      state.items = Array.isArray(items.data) ? items.data : [];
      state.transactions = Array.isArray(transactions.data)
        ? transactions.data
        : [];
      state.loaded = true;
      state.error = null;
      els.errorBanner.hidden = true;
      renderAll();
    } catch (error) {
      if (sequence !== loadSequence) return;
      state.error = error;
      els.errorMessage.textContent =
        error.message || "Periksa koneksi ke server lalu coba lagi.";
      els.errorBanner.hidden = false;
      if (!state.loaded) {
        state.dashboard = null;
        state.items = [];
        state.transactions = [];
        renderAll();
      }
    }
  }

  function renderAll() {
    renderDashboard();
    renderInventory();
    renderHistory();
    renderItemOptions();
  }

  function renderDashboard() {
    const data = state.dashboard || {
      total_items: 0,
      total_stock: 0,
      low_stock_count: 0,
      low_stock_items: [],
      recent_transactions: [],
      inventory_value: "0",
    };

    els.metricStock.textContent = formatNumber(data.total_stock);
    els.metricItems.textContent = formatNumber(data.total_items);
    els.metricLow.textContent = formatNumber(data.low_stock_count);
    els.metricValue.textContent = formatRupiah(data.inventory_value);
    els.heroItems.textContent = `${formatNumber(data.total_items)} jenis barang`;
    els.heroLow.textContent = `${formatNumber(data.low_stock_count)} perlu restock`;
    els.lowCount.textContent = formatNumber(data.low_stock_count);

    const recent = Array.isArray(data.recent_transactions)
      ? data.recent_transactions
      : [];
    els.recentBody.innerHTML = recent.length
      ? recent
          .map(
            (entry) => `
          <tr>
            <td data-label="Waktu"><span class="item-meta">${formatDateTime(entry.created_at)}</span></td>
            <td data-label="Barang"><span class="item-name">${escapeHtml(entry.item_name)}</span></td>
            <td data-label="Jenis">${typeBadge(entry.transaction_type)}</td>
            <td data-label="Jumlah" class="align-right"><span class="qty-number">${formatNumber(entry.quantity)}</span></td>
          </tr>`,
          )
          .join("")
      : emptyRow(4, "Belum ada transaksi", "Stok masuk atau keluar akan muncul di sini.");

    const lowItems = Array.isArray(data.low_stock_items)
      ? data.low_stock_items
      : [];
    els.lowList.innerHTML = lowItems.length
      ? lowItems
          .map((item) => {
            const ratio =
              item.minimum_stock > 0
                ? Math.min(
                    100,
                    Math.round((item.stock / item.minimum_stock) * 100),
                  )
                : 0;
            return `
              <li class="low-item">
                <div class="low-item-top">
                  <span class="low-name">${escapeHtml(item.name)}</span>
                  <span class="low-stock">${formatNumber(item.stock)} / min ${formatNumber(item.minimum_stock)}</span>
                </div>
                <div class="low-bar"><span style="width: ${ratio}%"></span></div>
                <div class="item-meta">${escapeHtml(item.category || "Tanpa kategori")}</div>
              </li>`;
          })
          .join("")
      : '<li class="empty-state"><strong>Semua aman</strong><p>Tidak ada barang yang menyentuh batas minimum.</p></li>';
  }

  function renderInventory() {
    const query = state.query.trim().toLowerCase();
    const filtered = query
      ? state.items.filter((item) =>
          `${item.name} ${item.category}`.toLowerCase().includes(query),
        )
      : state.items;

    els.inventoryCount.textContent = `${formatNumber(
      filtered.length,
    )} / ${formatNumber(state.items.length)} barang`;

    if (!filtered.length) {
      els.inventoryBody.innerHTML = state.items.length
        ? emptyRow(
            6,
            "Tidak ada hasil",
            `Tidak ada barang yang cocok dengan “${state.query.trim()}”.`,
          )
        : emptyRow(
            6,
            "Inventaris kosong",
            "Tambahkan barang pertama untuk mulai mencatat stok.",
          );
      return;
    }

    els.inventoryBody.innerHTML = filtered
      .map(
        (item) => `
        <tr class="${item.is_low_stock ? "row-low" : ""}">
          <td data-label="Barang">
            <div class="item-name">${escapeHtml(item.name)}</div>
            <div class="item-meta">${escapeHtml(item.category || "Tanpa kategori")}</div>
          </td>
          <td data-label="Harga"><span class="money">${formatRupiah(item.price)}</span></td>
          <td data-label="Stok" class="align-right"><span class="stock-number">${formatNumber(item.stock)}</span></td>
          <td data-label="Min." class="align-right"><span class="money">${formatNumber(item.minimum_stock)}</span></td>
          <td data-label="Status">${statusBadge(item)}</td>
          <td data-label="Aksi" class="align-right">
            <div class="row-actions">
              ${actionButton("detail", `Lihat detail ${item.name}`, item.id, ICONS.eye)}
              ${actionButton("edit", `Edit ${item.name}`, item.id, ICONS.pencil)}
              ${actionButton("delete", `Hapus ${item.name}`, item.id, ICONS.trash)}
            </div>
          </td>
        </tr>`,
      )
      .join("");
  }

  function renderHistory() {
    const filtered =
      state.historyFilter === "ALL"
        ? state.transactions
        : state.transactions.filter(
            (entry) => entry.transaction_type === state.historyFilter,
          );

    els.historyCount.textContent = `${formatNumber(
      filtered.length,
    )} transaksi`;

    $$("[data-history-filter]").forEach((button) => {
      const active = button.dataset.historyFilter === state.historyFilter;
      button.classList.toggle("is-active", active);
      button.setAttribute("aria-pressed", String(active));
    });

    if (!filtered.length) {
      const label =
        state.historyFilter === "IN"
          ? "Belum ada transaksi masuk."
          : state.historyFilter === "OUT"
            ? "Belum ada transaksi keluar."
            : "Riwayat masih kosong.";
      els.historyBody.innerHTML = emptyRow(5, "Tidak ada catatan", label);
      return;
    }

    els.historyBody.innerHTML = filtered
      .map(
        (entry) => `
        <tr>
          <td data-label="Waktu"><span class="item-meta">${formatDateTime(entry.created_at)}</span></td>
          <td data-label="Jenis">${typeBadge(entry.transaction_type)}</td>
          <td data-label="Barang"><span class="item-name">${escapeHtml(entry.item_name)}</span></td>
          <td data-label="Jumlah" class="align-right"><span class="qty-number">${formatNumber(entry.quantity)}</span></td>
          <td data-label="Catatan"><span class="item-meta">${escapeHtml(entry.notes || "—")}</span></td>
        </tr>`,
      )
      .join("");
  }

  function renderItemOptions() {
    $$(".item-select").forEach((select) => {
      const previous = select.value;
      const options = state.items
        .map(
          (item) =>
            `<option value="${item.id}">${escapeHtml(item.name)} — stok ${formatNumber(item.stock)}</option>`,
        )
        .join("");
      select.innerHTML = state.items.length
        ? `<option value="">Pilih barang...</option>${options}`
        : '<option value="">Belum ada barang</option>';
      if (state.items.some((item) => String(item.id) === previous)) {
        select.value = previous;
      }

      const form = select.closest("form");
      const submit = form.querySelector('button[type="submit"]');
      const empty = state.items.length === 0;
      form.classList.toggle("is-empty", empty);
      select.disabled = empty;
      if (form.dataset.busy !== "true") submit.disabled = empty;
    });
  }

  function switchView(view, options = {}) {
    const next = Object.prototype.hasOwnProperty.call(VIEW_TITLES, view)
      ? view
      : "dashboard";
    const syncHash = options.syncHash !== false;
    state.view = next;

    $$(".view").forEach((panel) => {
      panel.classList.toggle("is-active", panel.id === `view-${next}`);
    });
    $$(".nav-link").forEach((link) => {
      const active = link.dataset.view === next;
      link.classList.toggle("is-active", active);
      if (active) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    });
    document.title = `${VIEW_TITLES[next]} — Gudang Ledger`;

    if (syncHash && location.hash !== `#${next}`) {
      history.replaceState(null, "", `#${next}`);
    }

    const reducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;
    window.scrollTo({ top: 0, behavior: reducedMotion ? "auto" : "smooth" });
  }

  function viewFromHash() {
    const candidate = location.hash.replace(/^#/, "");
    return Object.prototype.hasOwnProperty.call(VIEW_TITLES, candidate)
      ? candidate
      : "dashboard";
  }

  function showToast(message, type = "success") {
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    els.toastRegion.append(toast);
    window.setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateY(6px)";
      window.setTimeout(() => toast.remove(), 180);
    }, 4200);
  }

  function clearFieldErrors(form) {
    form.querySelectorAll(".field-error").forEach((element) => element.remove());
    form.querySelectorAll(".field.has-error").forEach((element) => {
      element.classList.remove("has-error");
    });
    form
      .querySelectorAll("[data-form-error], #item-form-error")
      .forEach((element) => {
        element.textContent = "";
      });
  }

  function setFieldErrors(form, errors) {
    clearFieldErrors(form);
    const summary = form.querySelector("[data-form-error], #item-form-error");
    let firstInput = null;

    Object.entries(errors || {}).forEach(([field, message]) => {
      const input = form.elements.namedItem(field);
      const wrapper =
        input && input.closest ? input.closest(".field") : null;
      if (!wrapper) {
        if (summary) summary.textContent = message;
        return;
      }
      wrapper.classList.add("has-error");
      const error = document.createElement("p");
      error.className = "field-error";
      error.textContent = message;
      wrapper.append(error);
      if (!firstInput) firstInput = input;
    });

    if (firstInput) firstInput.focus();
  }

  function setFormBusy(form, busy, label = "Menyimpan...") {
    const submit = form.querySelector('button[type="submit"]');
    if (!submit) return;
    form.dataset.busy = busy ? "true" : "false";
    if (busy) {
      if (!submit.dataset.label) submit.dataset.label = submit.textContent;
      submit.textContent = label;
      submit.disabled = true;
    } else {
      if (submit.dataset.label) {
        submit.textContent = submit.dataset.label;
        delete submit.dataset.label;
      }
      submit.disabled =
        form.classList.contains("ticket") && state.items.length === 0;
    }
  }

  function validateItem(payload) {
    const errors = {};
    if (!payload.name) {
      errors.name = "Nama barang wajib diisi.";
    } else if (payload.name.length > 100) {
      errors.name = "Nama maksimal 100 karakter.";
    }
    if (!Number.isInteger(payload.price) || payload.price < 0) {
      errors.price = "Harga harus bilangan bulat 0 atau lebih.";
    } else if (payload.price > 1_000_000_000) {
      errors.price = "Harga maksimal Rp 1.000.000.000.";
    }
    if (
      !Number.isInteger(payload.minimum_stock) ||
      payload.minimum_stock < 0
    ) {
      errors.minimum_stock = "Minimum stok harus bilangan bulat 0 atau lebih.";
    } else if (payload.minimum_stock > 1_000_000) {
      errors.minimum_stock = "Minimum stok maksimal 1.000.000.";
    }
    if (payload.stock !== undefined) {
      if (!Number.isInteger(payload.stock) || payload.stock < 0) {
        errors.stock = "Stok awal harus bilangan bulat 0 atau lebih.";
      } else if (payload.stock > 1_000_000) {
        errors.stock = "Stok awal maksimal 1.000.000.";
      }
    }
    if (payload.category.length > 50) {
      errors.category = "Kategori maksimal 50 karakter.";
    }
    if (payload.description.length > 1000) {
      errors.description = "Deskripsi maksimal 1.000 karakter.";
    }
    return errors;
  }

  function openItemDialog(item = null) {
    state.editingId = item ? item.id : null;
    els.itemForm.reset();
    clearFieldErrors(els.itemForm);
    els.itemFormError.textContent = "";

    if (item) {
      els.itemDialogTitle.textContent = "Edit barang";
      els.itemDialogKicker.textContent = "Form / 02";
      els.stockField.hidden = true;
      els.itemForm.elements.name.value = item.name;
      els.itemForm.elements.category.value = item.category || "";
      els.itemForm.elements.price.value = String(item.price);
      els.itemForm.elements.minimum_stock.value = String(item.minimum_stock);
      els.itemForm.elements.description.value = item.description || "";
      els.itemSubmit.textContent = "Simpan perubahan";
    } else {
      els.itemDialogTitle.textContent = "Tambah barang";
      els.itemDialogKicker.textContent = "Form / 01";
      els.stockField.hidden = false;
      els.itemForm.elements.stock.value = "0";
      els.itemForm.elements.minimum_stock.value = "0";
      els.itemSubmit.textContent = "Simpan barang";
    }

    if (!els.itemDialog.open) els.itemDialog.showModal();
    window.setTimeout(() => els.itemForm.elements.name.focus(), 40);
  }

  async function saveItem(event) {
    event.preventDefault();
    const form = event.currentTarget;
    clearFieldErrors(form);
    const data = new FormData(form);
    const rawStock = String(data.get("stock") ?? "").trim();
    const rawMinimum = String(data.get("minimum_stock") ?? "").trim();
    const payload = {
      name: String(data.get("name") ?? "").trim(),
      description: String(data.get("description") ?? ""),
      category: String(data.get("category") ?? "").trim(),
      price: parseIntegerField(data.get("price")),
      minimum_stock: rawMinimum === "" ? 0 : parseIntegerField(rawMinimum),
    };
    if (state.editingId === null) {
      payload.stock = rawStock === "" ? 0 : parseIntegerField(rawStock);
    }

    const errors = validateItem(payload);
    if (Object.keys(errors).length) {
      setFieldErrors(form, errors);
      return;
    }

    const creating = state.editingId === null;
    setFormBusy(form, true, creating ? "Menyimpan..." : "Memperbarui...");
    try {
      if (creating) {
        await request(API.items, {
          method: "POST",
          body: JSON.stringify(payload),
        });
        showToast("Barang baru berhasil ditambahkan.");
      } else {
        await request(`${API.items}/${state.editingId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        showToast("Perubahan barang berhasil disimpan.");
      }
      els.itemDialog.close();
      state.editingId = null;
      await loadAll();
    } catch (error) {
      if (error instanceof ApiError) {
        setFieldErrors(form, error.errors || {});
        els.itemFormError.textContent =
          error.message || "Barang gagal disimpan.";
      }
      showToast(error.message || "Barang gagal disimpan.", "error");
    } finally {
      setFormBusy(form, false);
    }
  }

  function openDetail(item) {
    state.detailId = item.id;
    els.detailTitle.textContent = item.name;
    els.detailContent.innerHTML = `
      <dl class="detail-grid">
        <div class="detail-block">
          <dt>Kategori</dt>
          <dd>${escapeHtml(item.category || "—")}</dd>
        </div>
        <div class="detail-block">
          <dt>Status</dt>
          <dd>${statusBadge(item)}</dd>
        </div>
        <div class="detail-block">
          <dt>Harga</dt>
          <dd><span class="money">${formatRupiah(item.price)}</span></dd>
        </div>
        <div class="detail-block">
          <dt>Stok / minimum</dt>
          <dd><span class="stock-number">${formatNumber(item.stock)}</span> / ${formatNumber(item.minimum_stock)}</dd>
        </div>
        <div class="detail-block">
          <dt>Dibuat</dt>
          <dd>${formatDateTime(item.created_at)}</dd>
        </div>
        <div class="detail-block">
          <dt>Diperbarui</dt>
          <dd>${formatDateTime(item.updated_at)}</dd>
        </div>
        <div class="detail-block detail-description">
          <dt>Deskripsi</dt>
          <dd>${escapeHtml(item.description || "Belum ada deskripsi.")}</dd>
        </div>
      </dl>`;
    if (!els.detailDialog.open) els.detailDialog.showModal();
  }

  function openDelete(item) {
    state.deleteId = item.id;
    state.deleteName = item.name;
    els.confirmName.textContent = item.name;
    els.confirmDelete.disabled = false;
    els.confirmDelete.textContent = "Hapus barang";
    if (!els.confirmDialog.open) els.confirmDialog.showModal();
  }

  async function deleteSelectedItem() {
    if (state.deleteId === null) return;
    const id = state.deleteId;
    const name = state.deleteName;
    els.confirmDelete.disabled = true;
    els.confirmDelete.textContent = "Menghapus...";
    try {
      await request(`${API.items}/${id}`, { method: "DELETE" });
      els.confirmDialog.close();
      state.deleteId = null;
      state.deleteName = "";
      showToast(`"${name}" berhasil dihapus.`);
      await loadAll();
    } catch (error) {
      els.confirmDialog.close();
      showToast(error.message || "Barang gagal dihapus.", "error");
    } finally {
      els.confirmDelete.disabled = false;
      els.confirmDelete.textContent = "Hapus barang";
    }
  }

  async function submitTransaction(event) {
    event.preventDefault();
    const form = event.currentTarget;
    clearFieldErrors(form);
    const type = form.dataset.type;
    const data = new FormData(form);
    const itemId = parseIntegerField(data.get("item_id"));
    const quantity = parseIntegerField(data.get("quantity"));
    const notes = String(data.get("notes") ?? "");
    const errors = {};

    if (!Number.isInteger(itemId) || itemId <= 0) {
      errors.item_id = "Pilih barang terlebih dahulu.";
    }
    if (!Number.isInteger(quantity) || quantity < 1) {
      errors.quantity = "Jumlah harus bilangan bulat minimal 1.";
    } else if (quantity > 1_000_000) {
      errors.quantity = "Jumlah maksimal 1.000.000.";
    }
    if (Object.keys(errors).length) {
      setFieldErrors(form, errors);
      return;
    }

    setFormBusy(form, true, "Mencatat...");
    try {
      const result = await request(
        type === "in" ? API.transactionsIn : API.transactionsOut,
        {
          method: "POST",
          body: JSON.stringify({ item_id: itemId, quantity, notes }),
        },
      );
      const itemName = result.data.item.name;
      showToast(
        `${type === "in" ? "Stok masuk" : "Stok keluar"} ${formatNumber(
          quantity,
        )} unit untuk ${itemName} tercatat.`,
      );
      form.reset();
      await loadAll();
    } catch (error) {
      if (error instanceof ApiError) {
        setFieldErrors(form, error.errors || {});
        const formError = form.querySelector("[data-form-error]");
        if (formError) {
          formError.textContent = error.message || "Transaksi gagal dicatat.";
        }
      }
      showToast(error.message || "Transaksi gagal dicatat.", "error");
    } finally {
      setFormBusy(form, false);
    }
  }

  function onInventoryAction(event) {
    const button = event.target.closest("[data-action]");
    if (!button) return;
    const item = state.items.find(
      (candidate) => candidate.id === Number(button.dataset.id),
    );
    if (!item) {
      showToast("Barang tidak ditemukan. Muat ulang data.", "error");
      return;
    }
    if (button.dataset.action === "detail") openDetail(item);
    if (button.dataset.action === "edit") openItemDialog(item);
    if (button.dataset.action === "delete") openDelete(item);
  }

  function onDetailEdit() {
    const item = state.items.find(
      (candidate) => candidate.id === state.detailId,
    );
    if (!item) {
      els.detailDialog.close();
      showToast("Barang tidak ditemukan. Muat ulang data.", "error");
      return;
    }
    els.detailDialog.close();
    openItemDialog(item);
  }

  function bindEvents() {
    $$("a[data-view]").forEach((link) => {
      link.addEventListener("click", (event) => {
        event.preventDefault();
        const view = link.dataset.view;
        switchView(view, { syncHash: false });
        if (location.hash !== `#${view}`) {
          history.pushState(null, "", `#${view}`);
        }
      });
    });

    window.addEventListener("hashchange", () => {
      switchView(viewFromHash(), { syncHash: false });
    });

    $$("[data-open-create]").forEach((button) => {
      button.addEventListener("click", () => openItemDialog());
    });

    els.retryButton.addEventListener("click", () => {
      els.errorBanner.hidden = true;
      loadAll();
    });

    els.searchInput.addEventListener("input", () => {
      state.query = els.searchInput.value;
      renderInventory();
    });

    $$("[data-history-filter]").forEach((button) => {
      button.addEventListener("click", () => {
        state.historyFilter = button.dataset.historyFilter;
        renderHistory();
      });
    });

    $("#inventory-body").addEventListener("click", onInventoryAction);
    els.itemForm.addEventListener("submit", saveItem);
    $("#form-in").addEventListener("submit", submitTransaction);
    $("#form-out").addEventListener("submit", submitTransaction);
    els.detailEdit.addEventListener("click", onDetailEdit);
    els.confirmDelete.addEventListener("click", deleteSelectedItem);

    $$("[data-close-dialog]").forEach((button) => {
      button.addEventListener("click", () => {
        const dialog = button.closest("dialog");
        if (dialog) dialog.close();
      });
    });

    $$("dialog.sheet").forEach((dialog) => {
      dialog.addEventListener("click", (event) => {
        if (event.target === dialog) dialog.close();
      });
    });
  }

  function init() {
    cacheElements();
    els.today.textContent = todayLabel();
    bindEvents();
    switchView(viewFromHash());
    if (!location.hash) history.replaceState(null, "", "#dashboard");
    loadAll();
  }

  init();
})();