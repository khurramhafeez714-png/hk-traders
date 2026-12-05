/* HK Traders — Core App Engine, Router, API Client, Charts & Utilities */

const App = {
  currentPage: "dashboard",
  settings: {
    company_name: "HK Traders",
    company_subtitle: "Grey Fabrics Trading & Commission Agents",
    company_phone: "",
    company_address: "",
    currency: "Rs.",
    owner_name: "HK Traders Proprietor",
  },
  parties: [],
};

function todayISO() {
  const d = new Date();
  const tzOffset = d.getTimezoneOffset() * 60000;
  return new Date(d.getTime() - tzOffset).toISOString().slice(0, 10);
}

function fmtNum(val, decimals = 2) {
  const n = Number(val || 0);
  return n.toLocaleString("en-PK", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

function fmtMoney(val) {
  const cur = App.settings.currency || "Rs.";
  const n = Number(val || 0);
  const sign = n < 0 ? "-" : "";
  return `${sign}${cur} ${fmtNum(Math.abs(n), 2)}`;
}

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function statusBadge(status) {
  if (status === "Mend") {
    return `<span class="badge badge-mend">&#10003; Mend</span>`;
  }
  return `<span class="badge badge-unmend">&#9679; Unmend</span>`;
}

function showToast(msg, type = "success") {
  const c = document.getElementById("toastContainer");
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = msg;
  c.appendChild(el);
  setTimeout(() => el.remove(), 3400);
}

async function api(url, opts = {}) {
  const cfg = { headers: { "Content-Type": "application/json" }, ...opts };
  if (cfg.body && typeof cfg.body === "object" && !(cfg.body instanceof FormData)) {
    cfg.body = JSON.stringify(cfg.body);
  }
  if (cfg.body instanceof FormData) {
    delete cfg.headers["Content-Type"];
  }
  const res = await fetch(url, cfg);
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && data.locked) {
    showLockScreen();
    throw new Error("Software is locked. Please enter password.");
  }
  if (!res.ok) {
    const errMsg = data.error || `Request failed (${res.status})`;
    showToast(errMsg, "error");
    throw new Error(errMsg);
  }
  return data;
}

function openModal(title, html, maxWidth = "780px") {
  document.getElementById("modalTitle").textContent = title;
  document.getElementById("modalBody").innerHTML = html;
  document.getElementById("modalDialog").style.maxWidth = maxWidth;
  document.getElementById("modalBackdrop").classList.remove("hidden");
}

function closeModal() {
  document.getElementById("modalBackdrop").classList.add("hidden");
  document.getElementById("modalBody").innerHTML = "";
}

function setHeader(title, actionsHtml = "") {
  document.getElementById("pageTitle").textContent = title;
  document.getElementById("topbarActions").innerHTML = actionsHtml;
  document.getElementById("printReportTitle").textContent = title;
}

function applyCompanyBranding() {
  const s = App.settings;
  document.title = `${s.company_name || "HK Traders"} — Grey Fabrics Trading`;
  document.getElementById("sidebarCompanyName").textContent = s.company_name || "HK Traders";
  document.getElementById("sidebarCompanySub").textContent = s.company_subtitle || "Grey Fabrics Trading";
  document.getElementById("printCompanyName").textContent = s.company_name || "HK Traders";
  const metaParts = [s.company_subtitle, s.company_address, s.company_phone].filter(Boolean);
  document.getElementById("printCompanyMeta").textContent = metaParts.join("  |  ");
}

function printReport(customTitle) {
  if (customTitle) {
    document.getElementById("printReportTitle").textContent = customTitle;
  }
  window.print();
}

function printDealSlip(deal) {
  const s = App.settings;
  const win = window.open("", "_blank", "width=880,height=720");
  const netSupplierBill = (deal.purchase_bill || 0) - (deal.checker_bill || 0);
  const profit = deal.customer_id ? deal.sale_bill - (deal.purchase_bill || 0) : 0;
  win.document.write(`
    <!DOCTYPE html>
    <html>
    <head>
      <title>Deal Slip ${esc(deal.deal_no)} - ${esc(s.company_name)}</title>
      <style>
        body { font-family: Segoe UI, Arial, sans-serif; padding: 28px; color: #0f172a; }
        .head { text-align: center; border-bottom: 2px solid #0f2744; padding-bottom: 10px; margin-bottom: 18px; }
        .co { font-size: 24px; font-weight: 800; color: #0f2744; }
        .sub { font-size: 12px; color: #475569; margin-top: 3px; }
        .title { margin-top: 8px; font-size: 15px; font-weight: 700; letter-spacing: 0.5px; }
        .meta { display: grid; grid-template-columns: 1fr 1fr; gap: 8px 24px; margin-bottom: 18px; font-size: 13.5px; }
        .meta div b { color: #334155; display: inline-block; min-width: 140px; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13.5px; }
        th, td { border: 1px solid #cbd5e1; padding: 9px 10px; text-align: left; }
        th { background: #f1f5f9; color: #0f2744; font-weight: 700; }
        .num { text-align: right; }
        .badge { display: inline-block; padding: 3px 10px; border-radius: 99px; font-weight: 700; font-size: 12px; }
        .mend { background: #d1fae5; color: #065f46; }
        .unmend { background: #fef3c7; color: #92400e; }
        .footer { margin-top: 42px; display: flex; justify-content: space-between; font-size: 13px; }
        .sig { border-top: 1px solid #334155; padding-top: 6px; width: 180px; text-align: center; }
        @media print { .no-print { display: none; } }
      </style>
    </head>
    <body>
      <div class="head">
        <div class="co">${esc(s.company_name)}</div>
        <div class="sub">${esc(s.company_subtitle)} ${s.company_address ? "| " + esc(s.company_address) : ""} ${s.company_phone ? "| " + esc(s.company_phone) : ""}</div>
        <div class="title">GREY FABRICS SALE &amp; PURCHASE DEAL SLIP — ${esc(deal.deal_no)}</div>
      </div>
      <div class="meta">
        <div><b>Date of Purchase:</b> ${esc(deal.purchase_date)}</div>
        <div><b>Lot Status:</b> <span class="badge ${deal.status === "Mend" ? "mend" : "unmend"}">${esc(deal.status)}</span></div>
        <div><b>Supplier:</b> ${esc(deal.supplier_name)}</div>
        <div><b>Customer:</b> ${esc(deal.customer_name || "In Godown / Stock")}</div>
        <div><b>Checker / Contractor:</b> ${esc(deal.checker_name || "-")} ${deal.checker_bill ? `(@ ${fmtNum(deal.checker_rate)}/m = ${fmtMoney(deal.checker_bill)})` : ""}</div>
        <div><b>Send To (Factory/Godown):</b> ${esc(deal.send_to || "-")}</div>
        <div><b>Quality &amp; Width:</b> ${esc(deal.quality)} (${esc(deal.width || "-")})</div>
      </div>
      <table>
        <thead>
          <tr>
            <th>Amad (Meters)</th>
            <th>Number Of Than</th>
            <th>El Kami</th>
            <th>Ghazana Kami (m)</th>
            <th>Rejection (m)</th>
            <th>Safi (Meters)</th>
            <th class="num">Purchase Rate/m</th>
            <th class="num">Purchase Bill</th>
            <th class="num">Sale Rate/m</th>
            <th class="num">Sale Bill</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td class="num">${fmtNum(deal.amad_ghazana)}</td>
            <td class="num">${deal.number_of_than || 0}</td>
            <td class="num">${fmtNum(deal.el_kami)}</td>
            <td class="num">${fmtNum(deal.ghazana_kami)}</td>
            <td class="num">${fmtNum(deal.rejection)}</td>
            <td class="num"><b>${fmtNum(deal.safi_ghazana)}</b></td>
            <td class="num">${fmtNum(deal.purchase_rate)}</td>
            <td class="num"><b>${fmtMoney(deal.purchase_bill)}</b></td>
            <td class="num">${deal.customer_id ? fmtNum(deal.sale_rate) : "-"}</td>
            <td class="num"><b>${deal.customer_id ? fmtMoney(deal.sale_bill) : "-"}</b></td>
          </tr>
        </tbody>
      </table>
      ${deal.checker_bill ? `<p style="margin-top:10px;font-size:13.5px;"><b>Gross Cloth Bill:</b> ${fmtMoney(deal.purchase_bill)} &minus; <b>Checker Bill:</b> ${fmtMoney(deal.checker_bill)} = <b>Net Supplier Bill:</b> ${fmtMoney(netSupplierBill)}</p>` : ""}
      ${deal.customer_id ? `<p style="margin-top:8px;text-align:right;font-size:14px;"><b>Net Deal Margin:</b> ${fmtMoney(profit)}</p>` : ""}
      ${deal.notes ? `<p style="margin-top:10px;font-size:13px;"><b>Notes:</b> ${esc(deal.notes)}</p>` : ""}
      <div class="footer">
        <div class="sig">Supplier / Mill Signature</div>
        <div class="sig">Receiver / Godown</div>
        <div class="sig">For ${esc(s.company_name)}</div>
      </div>
      <div class="no-print" style="margin-top:24px;text-align:center;">
        <button onclick="window.print()" style="padding:9px 22px;background:#0f2744;color:#fff;border:none;border-radius:6px;font-weight:700;cursor:pointer;">Print / Save as PDF</button>
      </div>
    </body>
    </html>
  `);
  win.document.close();
}

function drawBarChart(canvasId, series) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  ctx.scale(dpr, dpr);

  const w = rect.width;
  const h = rect.height;
  ctx.clearRect(0, 0, w, h);

  if (!series || !series.length) {
    ctx.fillStyle = "#94a3b8";
    ctx.font = "13px Segoe UI";
    ctx.textAlign = "center";
    ctx.fillText("No trading data yet", w / 2, h / 2);
    return;
  }

  const pad = { top: 28, right: 16, bottom: 32, left: 64 };
  const plotW = w - pad.left - pad.right;
  const plotH = h - pad.top - pad.bottom;
  const maxVal = Math.max(1, ...series.flatMap((s) => [s.sales, s.purchases]));

  ctx.strokeStyle = "#e2e8f0";
  ctx.fillStyle = "#64748b";
  ctx.font = "11px Segoe UI";
  ctx.textAlign = "right";
  for (let i = 0; i <= 4; i++) {
    const y = pad.top + (plotH * i) / 4;
    const val = maxVal * (1 - i / 4);
    ctx.beginPath();
    ctx.moveTo(pad.left, y);
    ctx.lineTo(w - pad.right, y);
    ctx.stroke();
    const label = val >= 1000000 ? (val / 1000000).toFixed(1) + "M" : val >= 1000 ? (val / 1000).toFixed(0) + "K" : val.toFixed(0);
    ctx.fillText(label, pad.left - 8, y + 4);
  }

  const groupW = plotW / series.length;
  const barW = Math.min(26, groupW * 0.32);

  series.forEach((item, idx) => {
    const cx = pad.left + groupW * idx + groupW / 2;
    const hSales = (item.sales / maxVal) * plotH;
    const hPurch = (item.purchases / maxVal) * plotH;

    ctx.fillStyle = "#059669";
    ctx.fillRect(cx - barW - 3, pad.top + plotH - hSales, barW, hSales);

    ctx.fillStyle = "#0f2744";
    ctx.fillRect(cx + 3, pad.top + plotH - hPurch, barW, hPurch);

    ctx.fillStyle = "#334155";
    ctx.font = "11.5px Segoe UI";
    ctx.textAlign = "center";
    ctx.fillText(item.month, cx, h - 10);
  });

  ctx.font = "11.5px Segoe UI";
  ctx.textAlign = "left";
  ctx.fillStyle = "#059669";
  ctx.fillRect(pad.left, 6, 12, 10);
  ctx.fillStyle = "#334155";
  ctx.fillText("Sales", pad.left + 17, 15);

  ctx.fillStyle = "#0f2744";
  ctx.fillRect(pad.left + 72, 6, 12, 10);
  ctx.fillStyle = "#334155";
  ctx.fillText("Purchases", pad.left + 89, 15);
}

function drawDonutChart(canvasId, segments, centerText, centerSub) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  ctx.scale(dpr, dpr);

  const w = rect.width;
  const h = rect.height;
  ctx.clearRect(0, 0, w, h);

  const total = segments.reduce((a, b) => a + (b.value || 0), 0);
  const cx = w * 0.34;
  const cy = h * 0.5;
  const r = Math.min(cx - 14, cy - 14, 78);

  if (total <= 0) {
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.strokeStyle = "#e2e8f0";
    ctx.lineWidth = 22;
    ctx.stroke();
    ctx.fillStyle = "#94a3b8";
    ctx.font = "12px Segoe UI";
    ctx.textAlign = "center";
    ctx.fillText("No Data", cx, cy + 4);
    return;
  }

  let angle = -Math.PI / 2;
  segments.forEach((seg) => {
    const slice = (seg.value / total) * Math.PI * 2;
    ctx.beginPath();
    ctx.arc(cx, cy, r, angle, angle + slice);
    ctx.strokeStyle = seg.color;
    ctx.lineWidth = 24;
    ctx.stroke();
    angle += slice;
  });

  ctx.fillStyle = "#0f172a";
  ctx.font = "bold 15px Segoe UI";
  ctx.textAlign = "center";
  ctx.fillText(centerText, cx, cy - 2);
  ctx.fillStyle = "#64748b";
  ctx.font = "11px Segoe UI";
  ctx.fillText(centerSub, cx, cy + 14);

  let ly = Math.max(24, cy - (segments.length * 26) / 2);
  const lx = cx + r + 28;
  ctx.textAlign = "left";
  segments.forEach((seg) => {
    ctx.fillStyle = seg.color;
    ctx.fillRect(lx, ly, 12, 12);
    ctx.fillStyle = "#0f172a";
    ctx.font = "600 12.5px Segoe UI";
    ctx.fillText(seg.label, lx + 18, ly + 10);
    ctx.fillStyle = "#64748b";
    ctx.font = "11.5px Segoe UI";
    ctx.fillText(seg.display || fmtNum(seg.value), lx + 18, ly + 25);
    ly += 38;
  });
}

async function refreshPartiesCache() {
  const res = await api("/api/parties");
  App.parties = res.parties || [];
  return App.parties;
}

async function navigate(page) {
  App.currentPage = page;
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.page === page);
  });
  const content = document.getElementById("pageContent");
  content.innerHTML = `<div class="loading-box">Loading...</div>`;

  try {
    if (page === "dashboard") await renderDashboard();
    else if (page === "deals") await renderDealsPage();
    else if (page === "sale_purchase") await renderSalePurchasePage();
    else if (page === "inventory") await renderInventoryPage();
    else if (page === "journal") await renderJournalPage();
    else if (page === "cash_bank") await renderCashBankPage();
    else if (page === "ledgers") await renderLedgersPage();
    else if (page === "dasti") await renderDastiPage();
    else if (page === "expenses") await renderExpensesPage();
    else if (page === "capital") await renderCapitalPage();
    else if (page === "pnl") await renderPnlPage();
    else if (page === "balance_sheet") await renderBalanceSheetPage();
    else if (page === "settings") await renderSettingsPage();
  } catch (err) {
    content.innerHTML = `<div class="card"><div class="card-body text-red">Error loading page: ${esc(err.message)}</div></div>`;
  }
}

async function quickRestoreBackupFile(input) {
  if (!input.files || !input.files[0]) return;
  if (!confirm("Restoring a backup will replace all current data with the selected .db file. Continue?")) {
    input.value = "";
    return;
  }
  const fd = new FormData();
  fd.append("file", input.files[0]);
  await api("/api/backup/restore", { method: "POST", body: fd });
  input.value = "";
  await refreshPartiesCache();
  showToast("Database backup restored successfully!");
  navigate(App.currentPage);
}

async function exitApplication() {
  if (!confirm("Close HK Traders application?")) return;
  try {
    await fetch("/api/shutdown", { method: "POST" });
  } catch (_) {}
  window.close();
  document.body.innerHTML = `<div style="display:flex;align-items:center;justify-content:center;height:100vh;font-family:Segoe UI;color:#0f2744;"><h2>HK Traders has been closed safely. You may close this window.</h2></div>`;
}

function showLockScreen(companyName) {
  if (companyName) {
    document.getElementById("lockCompanyTitle").textContent = companyName;
  }
  document.getElementById("lockErrorMsg").textContent = "";
  document.getElementById("lockPasswordInput").value = "";
  document.getElementById("lockOverlay").classList.remove("hidden");
  setTimeout(() => document.getElementById("lockPasswordInput")?.focus(), 50);
}

async function submitUnlockForm(e) {
  e.preventDefault();
  const pwd = document.getElementById("lockPasswordInput").value;
  const errEl = document.getElementById("lockErrorMsg");
  errEl.textContent = "";
  try {
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password: pwd }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      errEl.textContent = data.error || "Incorrect password";
      document.getElementById("lockPasswordInput").select();
      return;
    }
    document.getElementById("lockOverlay").classList.add("hidden");
    App.settings = await api("/api/settings");
    applyCompanyBranding();
    await refreshPartiesCache();
    navigate(App.currentPage || "dashboard");
  } catch (ex) {
    errEl.textContent = ex.message || "Unlock failed";
  }
}

async function lockApplication() {
  await fetch("/api/auth/logout", { method: "POST" });
  showLockScreen(App.settings.company_name);
}

document.addEventListener("DOMContentLoaded", async () => {
  document.getElementById("todayBadge").textContent = new Date().toLocaleDateString("en-PK", {
    weekday: "short",
    year: "numeric",
    month: "short",
    day: "numeric",
  });

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => navigate(btn.dataset.page));
  });

  document.getElementById("modalBackdrop").addEventListener("click", (e) => {
    if (e.target.id === "modalBackdrop") closeModal();
  });

  try {
    const auth = await fetch("/api/auth/status").then((r) => r.json());
    if (!auth.authenticated) {
      showLockScreen(auth.company_name);
      return;
    }
    App.settings = await api("/api/settings");
    applyCompanyBranding();
    await refreshPartiesCache();
  } catch (_) {}

  navigate("dashboard");
});
