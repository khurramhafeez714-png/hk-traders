/* HK Traders — All Business Modules UI & Interactions */

// ===========================================================================
// 1. DASHBOARD
// ===========================================================================
async function renderDashboard() {
  setHeader(
    "Dashboard",
    `
      <button class="btn btn-gold" onclick="openDealModal()">+ New Sale &amp; Purchase Deal</button>
      <button class="btn btn-outline" onclick="openExpenseModal()">+ Daily Expense</button>
      <button class="btn btn-outline" onclick="openPaymentModal()">+ Payment / Receipt</button>
    `
  );

  const data = await api("/api/dashboard");
  const k = data.kpis;
  const ds = data.deal_stats;

  let welcomeHtml = "";
  if (!data.has_any_data) {
    welcomeHtml = `
      <div class="welcome-banner">
        <div>
          <h2>Welcome to HK Traders — Grey Fabrics Trading System</h2>
          <p>Your database is fresh and ready. You can start adding your Suppliers, Buyers, and Deals right away, or load realistic Grey Fabrics sample data to explore all reports, ledgers, Mend/Unmend lots, P&amp;L, and Balance Sheet.</p>
        </div>
        <div style="display:flex;gap:10px;">
          <button class="btn btn-gold" onclick="loadDemoData()">Load Sample Grey Fabrics Data</button>
          <button class="btn btn-outline" style="background:transparent;color:#fff;border-color:rgba(255,255,255,0.4);" onclick="openDealModal()">Create First Deal</button>
        </div>
      </div>
    `;
  }

  const content = document.getElementById("pageContent");
  content.innerHTML = `
    ${welcomeHtml}
    <div class="kpi-grid">
      <div class="kpi-card green">
        <div class="kpi-label">Total Sales</div>
        <div class="kpi-value">${fmtMoney(k.total_sales)}</div>
        <div class="kpi-sub">Deals + Direct Sales</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Total Purchases</div>
        <div class="kpi-value">${fmtMoney(k.total_purchases)}</div>
        <div class="kpi-sub">Deals + Direct Purchases</div>
      </div>
      <div class="kpi-card ${k.net_profit >= 0 ? "green" : "red"}">
        <div class="kpi-label">Net Profit / (Loss)</div>
        <div class="kpi-value ${k.net_profit >= 0 ? "text-green" : "text-red"}">${fmtMoney(k.net_profit)}</div>
        <div class="kpi-sub">Gross: ${fmtMoney(k.gross_profit)}</div>
      </div>
      <div class="kpi-card blue">
        <div class="kpi-label">Cash &amp; Bank Balance</div>
        <div class="kpi-value">${fmtMoney(k.total_liquid)}</div>
        <div class="kpi-sub">Cash: ${fmtMoney(k.cash_in_hand)} | Bank: ${fmtMoney(k.bank_balance)}</div>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi-card gold">
        <div class="kpi-label">Inventory (Available)</div>
        <div class="kpi-value">${fmtNum(k.inventory_safi)} m</div>
        <div class="kpi-sub">Value: ${fmtMoney(k.inventory_value)}</div>
      </div>
      <div class="kpi-card green">
        <div class="kpi-label">Buyers Receivable</div>
        <div class="kpi-value text-green">${fmtMoney(k.accounts_receivable)}</div>
        <div class="kpi-sub">Dasti Rec: ${fmtMoney(k.dasti_receivable)}</div>
      </div>
      <div class="kpi-card amber">
        <div class="kpi-label">Suppliers Payable</div>
        <div class="kpi-value text-amber">${fmtMoney(k.accounts_payable)}</div>
        <div class="kpi-sub">Dasti Pay: ${fmtMoney(k.dasti_payable)}</div>
      </div>
      <div class="kpi-card red">
        <div class="kpi-label">Total Expenses</div>
        <div class="kpi-value">${fmtMoney(k.total_expenses)}</div>
        <div class="kpi-sub">Today: ${fmtMoney(k.today_expense)}</div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <span class="card-title">Monthly Sales vs Purchases</span>
        </div>
        <div class="card-body">
          <div class="chart-canvas-wrap"><canvas id="dashBarChart"></canvas></div>
        </div>
      </div>
      <div class="card">
        <div class="card-header">
          <span class="card-title">Grey Fabrics Lot Status (Mend vs Unmend)</span>
          <button class="btn btn-outline btn-sm" onclick="navigate('deals')">View All Deals</button>
        </div>
        <div class="card-body">
          <div class="chart-canvas-wrap"><canvas id="dashDonutChart"></canvas></div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <span class="card-title">Recent Sale &amp; Purchase Deals</span>
        <button class="btn btn-primary btn-sm" onclick="navigate('deals')">Open Deal Register</button>
      </div>
      <div class="card-body" style="padding:0;">
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Deal #</th>
                <th>Date</th>
                <th>Supplier</th>
                <th>Customer</th>
                <th>Send To</th>
                <th>Quality / Width</th>
                <th class="num">Amad (m)</th>
                <th class="num">Safi (m)</th>
                <th class="num">Purchase Bill</th>
                <th class="num">Sale Bill</th>
                <th class="center">Status</th>
              </tr>
            </thead>
            <tbody>
              ${
                data.recent_deals.length
                  ? data.recent_deals
                      .map(
                        (d) => `
                  <tr>
                    <td class="fw-bold">${esc(d.deal_no)}</td>
                    <td>${esc(d.purchase_date)}</td>
                    <td>${esc(d.supplier_name)}</td>
                    <td>${d.customer_name ? esc(d.customer_name) : '<span class="badge badge-gray">In Godown</span>'}</td>
                    <td>${esc(d.send_to || "-")}</td>
                    <td>${esc(d.quality)} <span class="text-muted">(${esc(d.width || "-")})</span></td>
                    <td class="num">${fmtNum(d.amad_ghazana)}</td>
                    <td class="num fw-bold">${fmtNum(d.safi_ghazana)}</td>
                    <td class="num">${fmtMoney(d.purchase_bill)}</td>
                    <td class="num">${d.customer_id ? fmtMoney(d.sale_bill) : "-"}</td>
                    <td class="center">${statusBadge(d.status)}</td>
                  </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="11" class="empty-state">No deals recorded yet. Click "+ New Sale & Purchase Deal" to create one.</td></tr>`
              }
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;

  drawBarChart("dashBarChart", data.monthly_series);
  drawDonutChart(
    "dashDonutChart",
    [
      {
        label: `Mend Lots (${ds.mend_count})`,
        value: ds.mend_safi,
        color: "#059669",
        display: `${fmtNum(ds.mend_safi)} Safi (m)`,
      },
      {
        label: `Unmend Lots (${ds.unmend_count})`,
        value: ds.unmend_safi,
        color: "#d97706",
        display: `${fmtNum(ds.unmend_safi)} Safi (m)`,
      },
    ],
    `${fmtNum(ds.total_safi, 0)}`,
    "Total Safi (m)"
  );
}

async function loadDemoData() {
  await api("/api/demo/load", { method: "POST" });
  await refreshPartiesCache();
  showToast("Sample Grey Fabrics Trading data loaded!");
  navigate(App.currentPage);
}

// ===========================================================================
// 2. SALE & PURCHASE DEAL (13 Columns + Automatic Mend / Unmend Rule)
// ===========================================================================
const DealsState = { status: "ALL", search: "", start_date: "", end_date: "", rows: [] };

async function renderDealsPage() {
  setHeader(
    "Sale & Purchase Deal",
    `
      <button class="btn btn-gold" onclick="openDealModal()">+ New Deal</button>
      <button class="btn btn-outline" onclick="openExcelImportModal('deals', 'Sale & Purchase Deals')">&#8679; Import Excel</button>
      <a class="btn btn-outline" href="/api/export/excel/deals" target="_blank">&#8681; Export Excel</a>
      <button class="btn btn-outline" onclick="printReport('Sale & Purchase Deals Register')">Print</button>
    `
  );

  const params = new URLSearchParams();
  if (DealsState.status !== "ALL") params.set("status", DealsState.status);
  if (DealsState.search) params.set("search", DealsState.search);
  if (DealsState.start_date) params.set("start_date", DealsState.start_date);
  if (DealsState.end_date) params.set("end_date", DealsState.end_date);

  const data = await api(`/api/deals?${params.toString()}`);
  DealsState.rows = data.deals || [];
  const s = data.summary;

  document.getElementById("pageContent").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Total Deals</div>
        <div class="kpi-value">${s.count}</div>
        <div class="kpi-sub">Amad: ${fmtNum(s.total_amad)} m</div>
      </div>
      <div class="kpi-card green">
        <div class="kpi-label">Mend Lots</div>
        <div class="kpi-value text-green">${s.mend_count} Lots</div>
        <div class="kpi-sub">Safi: ${fmtNum(s.mend_safi)} m</div>
      </div>
      <div class="kpi-card amber">
        <div class="kpi-label">Unmend Lots</div>
        <div class="kpi-value text-amber">${s.unmend_count} Lots</div>
        <div class="kpi-sub">Safi: ${fmtNum(s.unmend_safi)} m</div>
      </div>
      <div class="kpi-card blue">
        <div class="kpi-label">Net Purchase Cost / Sale</div>
        <div class="kpi-value">${fmtMoney(s.total_purchase_cost)}</div>
        <div class="kpi-sub">Gross: ${fmtMoney(s.total_purchase_bill)} &minus; Checker: ${fmtMoney(s.total_checker_bill)} | Sale: ${fmtMoney(s.total_sale_bill)}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-body">
        <div class="filter-bar no-print">
          <div class="tabs">
            <button class="tab-btn ${DealsState.status === "ALL" ? "active" : ""}" onclick="setDealsFilter('ALL')">All Lots</button>
            <button class="tab-btn ${DealsState.status === "Mend" ? "active" : ""}" onclick="setDealsFilter('Mend')">Mend (Kami/Rej Included)</button>
            <button class="tab-btn ${DealsState.status === "Unmend" ? "active" : ""}" onclick="setDealsFilter('Unmend')">Unmend (No Kami/Rej)</button>
          </div>
          <input type="text" id="dealSearch" placeholder="Search supplier, customer, quality, send to..." value="${esc(DealsState.search)}" style="min-width:240px;" />
          <input type="date" id="dealStart" value="${esc(DealsState.start_date)}" title="From Date" />
          <input type="date" id="dealEnd" value="${esc(DealsState.end_date)}" title="To Date" />
          <button class="btn btn-primary btn-sm" onclick="applyDealsFilters()">Filter</button>
          <button class="btn btn-outline btn-sm" onclick="resetDealsFilters()">Reset</button>
        </div>

        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Deal #</th>
                <th>1. Date</th>
                <th>2. Supplier</th>
                <th>3. Customer</th>
                <th>Checker (Contractor)</th>
                <th>4. Send To</th>
                <th>5. Quality / Width</th>
                <th class="num">7. Amad (m)</th>
                <th class="num">8. Than</th>
                <th class="num">9-11. Kami / Rej</th>
                <th class="num">12. Safi (m)</th>
                <th class="num">13. Rate/m (P / S)</th>
                <th class="num">Checker Bill</th>
                <th class="num">14. Total Cost / Sale</th>
                <th class="center">15. Status</th>
                <th class="center no-print">Actions</th>
              </tr>
            </thead>
            <tbody>
              ${
                DealsState.rows.length
                  ? DealsState.rows
                      .map(
                        (d, i) => `
                <tr>
                  <td class="fw-bold">${esc(d.deal_no)}</td>
                  <td style="white-space:nowrap;">${esc(d.purchase_date)}</td>
                  <td>${esc(d.supplier_name)}</td>
                  <td>${d.customer_name ? esc(d.customer_name) : '<span class="badge badge-gray">In Godown</span>'}</td>
                  <td>${d.checker_name ? esc(d.checker_name) : '<span class="text-muted">-</span>'}</td>
                  <td>${esc(d.send_to || "-")}</td>
                  <td>${esc(d.quality)} <span class="text-muted">(${esc(d.width || "-")})</span></td>
                  <td class="num">${fmtNum(d.amad_ghazana)}</td>
                  <td class="num">${d.number_of_than || 0}</td>
                  <td class="num" style="font-size:11.5px;">El:${fmtNum(d.el_kami,0)} Gk:${fmtNum(d.ghazana_kami,0)} R:${fmtNum(d.rejection,0)}</td>
                  <td class="num fw-bold">${fmtNum(d.safi_ghazana)}</td>
                  <td class="num">${fmtNum(d.purchase_rate)}${d.customer_id ? `<br><span class="text-green">${fmtNum(d.sale_rate)}</span>` : ""}</td>
                  <td class="num">${d.checker_bill ? `<span class="text-red">-${fmtMoney(d.checker_bill)}</span><br><span class="text-muted" style="font-size:11px;">@${fmtNum(d.checker_rate)}/m</span>` : "-"}</td>
                  <td class="num">${fmtMoney(d.purchase_bill - (d.checker_bill || 0))}${d.customer_id ? `<br><span class="text-green fw-bold">${fmtMoney(d.sale_bill)}</span>` : ""}</td>
                  <td class="center">
                    <button type="button" onclick="toggleDealStatus(${d.id})" title="Click to manually switch Mend / Unmend" style="background:none;border:none;cursor:pointer;padding:0;">
                      ${statusBadge(d.status)}
                    </button>
                  </td>
                  <td class="center no-print" style="white-space:nowrap;">
                    <button class="btn-icon" title="Print Deal Slip" onclick="printDealSlipByIdx(${i})">&#128424;</button>
                    <button class="btn-icon" title="Edit Deal" onclick="openDealModalByIdx(${i})">&#9998;</button>
                    <button class="btn-icon del" title="Delete Deal" onclick="deleteDeal(${d.id})">&#10005;</button>
                  </td>
                </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="16" class="empty-state">No deals found matching your criteria.</td></tr>`
              }
            </tbody>
            ${
              DealsState.rows.length
                ? `<tfoot>
                <tr>
                  <td colspan="7">TOTAL (${s.count} Deals)</td>
                  <td class="num">${fmtNum(s.total_amad)}</td>
                  <td class="num">${s.total_than || 0}</td>
                  <td class="num">El:${fmtNum(s.total_el_kami,0)} Gk:${fmtNum(s.total_ghazana_kami,0)} R:${fmtNum(s.total_rejection,0)}</td>
                  <td class="num">${fmtNum(s.total_safi)}</td>
                  <td></td>
                  <td class="num">${fmtMoney(s.total_checker_bill)}</td>
                  <td class="num">Cost: ${fmtMoney(s.total_purchase_cost)}<br>Sale: ${fmtMoney(s.total_sale_bill)}</td>
                  <td colspan="2"></td>
                </tr>
              </tfoot>`
                : ""
            }
          </table>
        </div>
      </div>
    </div>
  `;

  document.getElementById("dealSearch").addEventListener("keydown", (e) => {
    if (e.key === "Enter") applyDealsFilters();
  });
}

function setDealsFilter(st) {
  DealsState.status = st;
  renderDealsPage();
}
function applyDealsFilters() {
  DealsState.search = document.getElementById("dealSearch").value.trim();
  DealsState.start_date = document.getElementById("dealStart").value;
  DealsState.end_date = document.getElementById("dealEnd").value;
  renderDealsPage();
}
function resetDealsFilters() {
  DealsState.status = "ALL";
  DealsState.search = "";
  DealsState.start_date = "";
  DealsState.end_date = "";
  renderDealsPage();
}
function printDealSlipByIdx(i) {
  printDealSlip(DealsState.rows[i]);
}
function openDealModalByIdx(i) {
  openDealModal(DealsState.rows[i]);
}

async function openDealModal(existing = null) {
  await refreshPartiesCache();
  const suppliers = App.parties.filter((p) => p.party_type === "SUPPLIER" || p.party_type === "BOTH");
  const buyers = App.parties.filter((p) => p.party_type === "BUYER" || p.party_type === "BOTH");
  const contractors = App.parties.filter((p) => p.party_type === "CONTRACTOR" || p.party_type === "BOTH");

  const d = existing || {
    purchase_date: todayISO(),
    supplier_id: suppliers[0]?.id || "",
    customer_id: "",
    checker_id: "",
    send_to: "",
    quality: "",
    width: "",
    amad_ghazana: 0,
    number_of_than: 0,
    el_kami: 0,
    ghazana_kami: 0,
    rejection: 0,
    purchase_rate: 0,
    sale_rate: 0,
    checker_rate: 0,
    notes: "",
  };

  openModal(
    existing ? `Edit Deal — ${existing.deal_no}` : "New Sale & Purchase Deal",
    `
    <form id="dealForm" onsubmit="saveDealForm(event, ${existing ? existing.id : "null"})">
      <div class="form-grid-3">
        <div class="form-group">
          <label>1. Date of Purchase *</label>
          <input type="date" id="dfDate" value="${esc(d.purchase_date)}" required />
        </div>
        <div class="form-group">
          <label>2. Supplier * <a href="javascript:void(0)" onclick="quickAddPartyFromModal('SUPPLIER')" style="font-weight:600;color:#2563eb;">(+ Quick Add)</a></label>
          <select id="dfSupplier" required>
            <option value="">-- Select Supplier --</option>
            ${suppliers.map((p) => `<option value="${p.id}" ${p.id == d.supplier_id ? "selected" : ""}>${esc(p.name)}</option>`).join("")}
          </select>
        </div>
        <div class="form-group">
          <label>3. Customer (Leave blank = Godown Stock) <a href="javascript:void(0)" onclick="quickAddPartyFromModal('BUYER')" style="font-weight:600;color:#2563eb;">(+ Quick Add)</a></label>
          <select id="dfCustomer" onchange="recalcDealPreview()">
            <option value="">-- In Godown / Inventory Stock --</option>
            ${buyers.map((p) => `<option value="${p.id}" ${p.id == d.customer_id ? "selected" : ""}>${esc(p.name)}</option>`).join("")}
          </select>
        </div>
      </div>

      <div class="form-grid-3" style="margin-top:10px;">
        <div class="form-group">
          <label>4. Send To (Factory or Godown Name) *</label>
          <input type="text" id="dfSendTo" value="${esc(d.send_to)}" placeholder="e.g. Sitara Dyeing / HK Godown" required />
        </div>
        <div class="form-group">
          <label>5. Quality *</label>
          <input type="text" id="dfQuality" value="${esc(d.quality)}" placeholder="e.g. 76x68 / 30x30 Cotton" required />
        </div>
        <div class="form-group">
          <label>6. Width</label>
          <input type="text" id="dfWidth" value="${esc(d.width)}" placeholder='e.g. 63", 98", 105"' />
        </div>
      </div>

      <div class="form-grid-4" style="margin-top:10px;">
        <div class="form-group">
          <label>7. Amad Ghazana (Meters) *</label>
          <input type="number" step="0.01" min="0" id="dfAmad" value="${d.amad_ghazana}" oninput="recalcDealPreview()" required />
        </div>
        <div class="form-group">
          <label>8. Number Of Than</label>
          <input type="number" step="1" min="0" id="dfThan" value="${d.number_of_than || 0}" oninput="recalcDealPreview()" />
        </div>
        <div class="form-group">
          <label>9. El Kami</label>
          <input type="number" step="0.01" min="0" id="dfEl" value="${d.el_kami}" oninput="recalcDealPreview()" />
        </div>
        <div class="form-group">
          <label>10. Ghazana Kami</label>
          <input type="number" step="0.01" min="0" id="dfGk" value="${d.ghazana_kami}" oninput="recalcDealPreview()" />
        </div>
      </div>

      <div class="form-grid-4" style="margin-top:10px;">
        <div class="form-group">
          <label>11. Rejection</label>
          <input type="number" step="0.01" min="0" id="dfRej" value="${d.rejection}" oninput="recalcDealPreview()" />
        </div>
        <div class="form-group">
          <label>13a. Purchase Rate (per Meter) *</label>
          <input type="number" step="0.01" min="0" id="dfPRate" value="${d.purchase_rate}" oninput="recalcDealPreview()" required />
        </div>
        <div class="form-group">
          <label>13b. Sale Rate (per Meter)</label>
          <input type="number" step="0.01" min="0" id="dfSRate" value="${d.sale_rate}" oninput="recalcDealPreview()" />
        </div>
        <div class="form-group">
          <label>Notes / Remarks</label>
          <input type="text" id="dfNotes" value="${esc(d.notes)}" placeholder="Optional remarks" />
        </div>
      </div>

      <div class="form-grid-3" style="margin-top:10px;background:#f8fafc;padding:10px;border-radius:8px;border:1px solid var(--border);">
        <div class="form-group">
          <label>Checker / Contractor Name <a href="javascript:void(0)" onclick="quickAddPartyFromModal('CONTRACTOR')" style="font-weight:600;color:#2563eb;">(+ Quick Add)</a></label>
          <select id="dfChecker" onchange="recalcDealPreview()">
            <option value="">-- No Checker / Contractor --</option>
            ${contractors.map((p) => `<option value="${p.id}" ${p.id == d.checker_id ? "selected" : ""}>${esc(p.name)}</option>`).join("")}
          </select>
        </div>
        <div class="form-group">
          <label>Checker Rate / Meter (Minus from Purchase)</label>
          <input type="number" step="0.01" min="0" id="dfCRate" value="${d.checker_rate || 0}" oninput="recalcDealPreview()" placeholder="e.g. 2.50" />
        </div>
        <div class="form-group">
          <label>15. Status (Manual / Auto)</label>
          <select id="dfStatus" onchange="recalcDealPreview()">
            <option value="AUTO" ${!existing ? "selected" : ""}>Auto (Kami/Rej = Mend)</option>
            <option value="Mend" ${existing && d.status === "Mend" ? "selected" : ""}>Manual: Mend</option>
            <option value="Unmend" ${existing && d.status === "Unmend" ? "selected" : ""}>Manual: Unmend</option>
          </select>
        </div>
      </div>

      <div class="calc-preview">
        <div>
          <div class="calc-item-label">12. Safi Ghazana</div>
          <div class="calc-item-val" id="pvSafi">0.00</div>
        </div>
        <div>
          <div class="calc-item-label">Less: Checker Bill</div>
          <div class="calc-item-val" id="pvCBill">Rs. 0.00</div>
        </div>
        <div>
          <div class="calc-item-label">14a. Net Purchase Cost</div>
          <div class="calc-item-val" id="pvPBill">Rs. 0.00</div>
        </div>
        <div>
          <div class="calc-item-label">14b. Sale Bill</div>
          <div class="calc-item-val" id="pvSBill">Rs. 0.00</div>
        </div>
        <div>
          <div class="calc-item-label">15. Status</div>
          <div class="calc-item-val" id="pvStatus">Unmend</div>
        </div>
      </div>

      <div class="calc-rule-note">
        <b>Auto Status Rule:</b> If <b>El Kami</b>, <b>Ghazana Kami</b>, or <b>Rejection</b> is greater than 0, Safi lot is automatically marked <b>Mend</b>; otherwise it is marked <b>Unmend</b>.
      </div>

      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">${existing ? "Update Deal" : "Save Deal"}</button>
      </div>
    </form>
  `,
    "860px"
  );
  recalcDealPreview();
}

function recalcDealPreview() {
  const amad = Math.max(0, parseFloat(document.getElementById("dfAmad")?.value || 0));
  const el = Math.max(0, parseFloat(document.getElementById("dfEl")?.value || 0));
  const gk = Math.max(0, parseFloat(document.getElementById("dfGk")?.value || 0));
  const rej = Math.max(0, parseFloat(document.getElementById("dfRej")?.value || 0));
  const pr = Math.max(0, parseFloat(document.getElementById("dfPRate")?.value || 0));
  const sr = Math.max(0, parseFloat(document.getElementById("dfSRate")?.value || 0));
  const cr = Math.max(0, parseFloat(document.getElementById("dfCRate")?.value || 0));
  const hasCust = Boolean(document.getElementById("dfCustomer")?.value);
  const hasChk = Boolean(document.getElementById("dfChecker")?.value);

  const safi = Math.max(0, amad - el - gk - rej);
  const pBill = safi * pr;
  const cBill = hasChk ? amad * cr : 0;
  const netPurchase = pBill - cBill;
  const manStatus = document.getElementById("dfStatus")?.value || "AUTO";
  const autoStatus = el > 0 || gk > 0 || rej > 0 ? "Mend" : "Unmend";
  const status = manStatus === "Mend" || manStatus === "Unmend" ? manStatus : autoStatus;

  document.getElementById("pvSafi").textContent = `${fmtNum(safi)} m`;
  document.getElementById("pvCBill").textContent = hasChk ? `-${fmtMoney(cBill)}` : "None";
  document.getElementById("pvPBill").textContent = fmtMoney(netPurchase);
  document.getElementById("pvSBill").textContent = hasCust ? fmtMoney(safi * sr) : "In Godown";
  document.getElementById("pvStatus").innerHTML = statusBadge(status);
}

async function saveDealForm(e, dealId) {
  e.preventDefault();
  const manStatus = document.getElementById("dfStatus").value;
  const payload = {
    purchase_date: document.getElementById("dfDate").value,
    supplier_id: document.getElementById("dfSupplier").value,
    customer_id: document.getElementById("dfCustomer").value || null,
    checker_id: document.getElementById("dfChecker").value || null,
    send_to: document.getElementById("dfSendTo").value,
    quality: document.getElementById("dfQuality").value,
    width: document.getElementById("dfWidth").value,
    amad_ghazana: document.getElementById("dfAmad").value,
    number_of_than: document.getElementById("dfThan").value,
    el_kami: document.getElementById("dfEl").value,
    ghazana_kami: document.getElementById("dfGk").value,
    rejection: document.getElementById("dfRej").value,
    purchase_rate: document.getElementById("dfPRate").value,
    sale_rate: document.getElementById("dfSRate").value,
    checker_rate: document.getElementById("dfCRate").value,
    status: manStatus === "AUTO" ? null : manStatus,
    notes: document.getElementById("dfNotes").value,
  };
  if (dealId) {
    await api(`/api/deals/${dealId}`, { method: "PUT", body: payload });
    showToast("Deal updated successfully");
  } else {
    const res = await api("/api/deals", { method: "POST", body: payload });
    showToast(`Deal ${res.deal_no} saved (${res.status})`);
  }
  closeModal();
  navigate(App.currentPage);
}

async function toggleDealStatus(id) {
  const res = await api(`/api/deals/${id}/status`, { method: "PATCH", body: {} });
  showToast(`Lot status changed to ${res.status}`);
  renderDealsPage();
}

async function deleteDeal(id) {
  if (!confirm("Delete this Sale & Purchase Deal?")) return;
  await api(`/api/deals/${id}`, { method: "DELETE" });
  showToast("Deal deleted");
  renderDealsPage();
}

async function quickAddPartyFromModal(defaultType) {
  const name = prompt(`Enter new ${defaultType} Name:`);
  if (!name || !name.trim()) return;
  const phone = prompt("Phone (optional):") || "";
  await api("/api/parties", {
    method: "POST",
    body: { name: name.trim(), party_type: defaultType, phone: phone.trim() },
  });
  await refreshPartiesCache();
  showToast(`${name.trim()} added!`);
  openDealModal();
}

// ===========================================================================
// 3. SALE & PURCHASE (Direct Invoices + Unified Register)
// ===========================================================================
const SPState = { tab: "ALL", start_date: "", end_date: "" };

async function renderSalePurchasePage() {
  setHeader(
    "Sale & Purchase",
    `
      <button class="btn btn-primary" onclick="openDirectTxModal('PURCHASE')">+ Direct Purchase (To Godown)</button>
      <button class="btn btn-success" onclick="openDirectTxModal('SALE')">+ Direct Sale (From Stock)</button>
      <a class="btn btn-outline" href="/api/export/excel/sale_purchase" target="_blank">&#8681; Export Excel</a>
      <button class="btn btn-outline" onclick="printReport('Sale & Purchase Register')">Print</button>
    `
  );

  const params = new URLSearchParams();
  if (SPState.tab !== "ALL") params.set("tx_type", SPState.tab);
  if (SPState.start_date) params.set("start_date", SPState.start_date);
  if (SPState.end_date) params.set("end_date", SPState.end_date);

  const data = await api(`/api/direct?${params.toString()}`);
  const rows = data.combined_register || [];
  const s = data.summary;

  document.getElementById("pageContent").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card green">
        <div class="kpi-label">Total Sales (${s.sale_count})</div>
        <div class="kpi-value text-green">${fmtMoney(s.total_sales)}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Total Purchases (${s.purchase_count})</div>
        <div class="kpi-value">${fmtMoney(s.total_purchases)}</div>
      </div>
      <div class="kpi-card blue">
        <div class="kpi-label">Direct Invoices</div>
        <div class="kpi-value">${data.direct_transactions.length}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-body">
        <div class="filter-bar no-print">
          <div class="tabs">
            <button class="tab-btn ${SPState.tab === "ALL" ? "active" : ""}" onclick="SPState.tab='ALL';renderSalePurchasePage()">All (Sales &amp; Purchases)</button>
            <button class="tab-btn ${SPState.tab === "SALE" ? "active" : ""}" onclick="SPState.tab='SALE';renderSalePurchasePage()">Sales Only</button>
            <button class="tab-btn ${SPState.tab === "PURCHASE" ? "active" : ""}" onclick="SPState.tab='PURCHASE';renderSalePurchasePage()">Purchases Only</button>
          </div>
          <input type="date" id="spStart" value="${esc(SPState.start_date)}" />
          <input type="date" id="spEnd" value="${esc(SPState.end_date)}" />
          <button class="btn btn-primary btn-sm" onclick="SPState.start_date=document.getElementById('spStart').value;SPState.end_date=document.getElementById('spEnd').value;renderSalePurchasePage()">Filter</button>
          <button class="btn btn-outline btn-sm" onclick="SPState.start_date='';SPState.end_date='';renderSalePurchasePage()">Reset</button>
        </div>

        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Ref #</th>
                <th>Source</th>
                <th>Date</th>
                <th>Type</th>
                <th>Party (Supplier / Buyer)</th>
                <th>Send To / Godown</th>
                <th>Quality / Width</th>
                <th class="num">Safi Ghazana</th>
                <th class="num">Rate</th>
                <th class="num">Bill Amount</th>
                <th class="center">Status</th>
                <th class="center no-print">Del</th>
              </tr>
            </thead>
            <tbody>
              ${
                rows.length
                  ? rows
                      .map(
                        (r) => `
                <tr>
                  <td class="fw-bold">${esc(r.ref_no)}</td>
                  <td><span class="badge badge-gray">${esc(r.source)}</span></td>
                  <td>${esc(r.date)}</td>
                  <td>${r.tx_type === "SALE" ? '<span class="badge badge-mend">SALE</span>' : '<span class="badge badge-blue">PURCHASE</span>'}</td>
                  <td>${esc(r.party_name)}</td>
                  <td>${esc(r.send_to)}</td>
                  <td>${esc(r.quality)} <span class="text-muted">(${esc(r.width || "-")})</span></td>
                  <td class="num fw-bold">${fmtNum(r.safi_ghazana)}</td>
                  <td class="num">${fmtNum(r.rate)}</td>
                  <td class="num fw-bold">${fmtMoney(r.bill_amount)}</td>
                  <td class="center">${statusBadge(r.status)}</td>
                  <td class="center no-print">
                    ${
                      r.source === "DIRECT"
                        ? `<button class="btn-icon del" onclick="deleteDirectTx(${r.id})">&#10005;</button>`
                        : `<span class="text-muted" title="Manage from Sale & Purchase Deal">Deal</span>`
                    }
                  </td>
                </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="12" class="empty-state">No sales or purchases found.</td></tr>`
              }
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

async function openDirectTxModal(txType) {
  await refreshPartiesCache();
  const isSale = txType === "SALE";
  const parties = App.parties.filter((p) =>
    isSale ? p.party_type === "BUYER" || p.party_type === "BOTH" : p.party_type === "SUPPLIER" || p.party_type === "BOTH"
  );

  let lots = [];
  if (isSale) {
    const inv = await api("/api/inventory?only_available=1");
    lots = inv.lots || [];
  }

  openModal(
    isSale ? "New Direct Sale (From Inventory)" : "New Direct Purchase (Into Godown)",
    `
    <form onsubmit="saveDirectTx(event, '${txType}')">
      ${
        isSale
          ? `<div class="form-group" style="margin-bottom:12px;">
              <label>Select Stock Lot (Optional — auto-deducts from Inventory)</label>
              <select id="dtLot" onchange="fillFromSelectedLot()">
                <option value="">-- Manual / Non-lot Sale --</option>
                ${lots
                  .map(
                    (l) =>
                      `<option value="${l.lot_type}:${l.lot_id}" data-quality="${esc(l.quality)}" data-width="${esc(l.width)}" data-avail="${l.available_ghazana}" data-status="${l.status}">
                        ${esc(l.ref_no)} | ${esc(l.quality)} (${esc(l.width)}) | Avail: ${fmtNum(l.available_ghazana)} m | [${l.status}]
                      </option>`
                  )
                  .join("")}
              </select>
            </div>`
          : ""
      }
      <div class="form-grid-3">
        <div class="form-group">
          <label>Date *</label>
          <input type="date" id="dtDate" value="${todayISO()}" required />
        </div>
        <div class="form-group">
          <label>${isSale ? "Buyer / Customer *" : "Supplier *"}</label>
          <select id="dtParty" required>
            <option value="">-- Select --</option>
            ${parties.map((p) => `<option value="${p.id}">${esc(p.name)}</option>`).join("")}
          </select>
        </div>
        <div class="form-group">
          <label>${isSale ? "Send To (Factory/Buyer)" : "Godown Name"}</label>
          <input type="text" id="dtSendTo" value="${isSale ? "" : "HK Main Godown"}" placeholder="Factory / Godown" />
        </div>
      </div>

      <div class="form-grid-3" style="margin-top:10px;">
        <div class="form-group">
          <label>Quality *</label>
          <input type="text" id="dtQuality" required placeholder="e.g. 76x68 / 30x30 Cotton" />
        </div>
        <div class="form-group">
          <label>Width</label>
          <input type="text" id="dtWidth" placeholder='e.g. 63"' />
        </div>
        <div class="form-group">
          <label>Number Of Than</label>
          <input type="number" step="1" min="0" id="dtThan" value="0" />
        </div>
      </div>

      <div class="form-grid-4" style="margin-top:10px;">
        <div class="form-group"><label>Amad (Meters) *</label><input type="number" step="0.01" min="0" id="dtAmad" value="0" oninput="calcDirectPreview()" required /></div>
        <div class="form-group"><label>El Kami</label><input type="number" step="0.01" min="0" id="dtEl" value="0" oninput="calcDirectPreview()" /></div>
        <div class="form-group"><label>Ghazana Kami</label><input type="number" step="0.01" min="0" id="dtGk" value="0" oninput="calcDirectPreview()" /></div>
        <div class="form-group"><label>Rejection</label><input type="number" step="0.01" min="0" id="dtRej" value="0" oninput="calcDirectPreview()" /></div>
      </div>

      <div class="form-grid" style="margin-top:10px;">
        <div class="form-group"><label>Rate (per Meter) *</label><input type="number" step="0.01" min="0" id="dtRate" value="0" oninput="calcDirectPreview()" required /></div>
        <div class="form-group"><label>Notes</label><input type="text" id="dtNotes" /></div>
      </div>

      <div class="calc-preview">
        <div><div class="calc-item-label">Safi Ghazana</div><div class="calc-item-val" id="dtPvSafi">0.00</div></div>
        <div><div class="calc-item-label">Total Bill</div><div class="calc-item-val" id="dtPvBill">Rs. 0.00</div></div>
        <div><div class="calc-item-label">Status</div><div class="calc-item-val" id="dtPvStatus">Unmend</div></div>
      </div>

      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Save ${isSale ? "Sale" : "Purchase"}</button>
      </div>
    </form>
  `,
    "760px"
  );
  calcDirectPreview();
}

function fillFromSelectedLot() {
  const sel = document.getElementById("dtLot");
  const opt = sel.options[sel.selectedIndex];
  if (!opt || !opt.value) return;
  document.getElementById("dtQuality").value = opt.dataset.quality || "";
  document.getElementById("dtWidth").value = opt.dataset.width || "";
  document.getElementById("dtAmad").value = opt.dataset.avail || 0;
  calcDirectPreview();
}

function calcDirectPreview() {
  const amad = Math.max(0, parseFloat(document.getElementById("dtAmad")?.value || 0));
  const el = Math.max(0, parseFloat(document.getElementById("dtEl")?.value || 0));
  const gk = Math.max(0, parseFloat(document.getElementById("dtGk")?.value || 0));
  const rej = Math.max(0, parseFloat(document.getElementById("dtRej")?.value || 0));
  const rate = Math.max(0, parseFloat(document.getElementById("dtRate")?.value || 0));
  const safi = Math.max(0, amad - el - gk - rej);
  const st = el > 0 || gk > 0 || rej > 0 ? "Mend" : "Unmend";
  document.getElementById("dtPvSafi").textContent = `${fmtNum(safi)} m`;
  document.getElementById("dtPvBill").textContent = fmtMoney(safi * rate);
  document.getElementById("dtPvStatus").innerHTML = statusBadge(st);
}

async function saveDirectTx(e, txType) {
  e.preventDefault();
  const lotVal = document.getElementById("dtLot")?.value || "";
  const [lotType, lotId] = lotVal ? lotVal.split(":") : [null, null];
  await api("/api/direct", {
    method: "POST",
    body: {
      tx_type: txType,
      tx_date: document.getElementById("dtDate").value,
      party_id: document.getElementById("dtParty").value,
      send_to: document.getElementById("dtSendTo").value,
      quality: document.getElementById("dtQuality").value,
      width: document.getElementById("dtWidth").value,
      amad_ghazana: document.getElementById("dtAmad").value,
      number_of_than: document.getElementById("dtThan").value,
      el_kami: document.getElementById("dtEl").value,
      ghazana_kami: document.getElementById("dtGk").value,
      rejection: document.getElementById("dtRej").value,
      rate: document.getElementById("dtRate").value,
      notes: document.getElementById("dtNotes").value,
      source_lot_type: lotType,
      source_lot_id: lotId,
    },
  });
  showToast(`${txType === "SALE" ? "Direct Sale" : "Direct Purchase"} saved`);
  closeModal();
  renderSalePurchasePage();
}

async function deleteDirectTx(id) {
  if (!confirm("Delete this transaction?")) return;
  await api(`/api/direct/${id}`, { method: "DELETE" });
  showToast("Transaction deleted");
  renderSalePurchasePage();
}

// ===========================================================================
// 4. INVENTORY (Mend / Unmend Godown Stock)
// ===========================================================================
const InvState = { status: "ALL" };

async function renderInventoryPage() {
  setHeader(
    "Grey Fabrics Inventory",
    `
      <button class="btn btn-gold" onclick="openOpeningStockModal()">+ Add Opening Stock Lot</button>
      <button class="btn btn-success" onclick="openDirectTxModal('SALE')">+ Sell From Stock</button>
      <button class="btn btn-outline" onclick="openExcelImportModal('inventory', 'Opening Stock / Inventory')">&#8679; Import Excel</button>
      <a class="btn btn-outline" href="/api/export/excel/inventory" target="_blank">&#8681; Export Excel</a>
      <button class="btn btn-outline" onclick="printReport('Grey Fabrics Inventory')">Print</button>
    `
  );

  const q = InvState.status !== "ALL" ? `?status=${InvState.status}` : "";
  const data = await api(`/api/inventory${q}`);
  const s = data.summary;
  const lots = data.lots || [];

  document.getElementById("pageContent").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Available Stock Lots</div>
        <div class="kpi-value">${s.total_lots} Lots</div>
        <div class="kpi-sub">Total: ${fmtNum(s.total_available_ghazana)} Meters</div>
      </div>
      <div class="kpi-card green">
        <div class="kpi-label">Mend Stock</div>
        <div class="kpi-value text-green">${fmtNum(s.mend_available_ghazana)} m</div>
        <div class="kpi-sub">Value: ${fmtMoney(s.mend_stock_value)}</div>
      </div>
      <div class="kpi-card amber">
        <div class="kpi-label">Unmend Stock</div>
        <div class="kpi-value text-amber">${fmtNum(s.unmend_available_ghazana)} m</div>
        <div class="kpi-sub">Value: ${fmtMoney(s.unmend_stock_value)}</div>
      </div>
      <div class="kpi-card blue">
        <div class="kpi-label">Total Stock Value</div>
        <div class="kpi-value">${fmtMoney(s.total_stock_value)}</div>
        <div class="kpi-sub">At Cost Rate</div>
      </div>
    </div>

    <div class="card">
      <div class="card-body">
        <div class="filter-bar no-print">
          <div class="tabs">
            <button class="tab-btn ${InvState.status === "ALL" ? "active" : ""}" onclick="InvState.status='ALL';renderInventoryPage()">All Stock</button>
            <button class="tab-btn ${InvState.status === "Mend" ? "active" : ""}" onclick="InvState.status='Mend';renderInventoryPage()">Mend Stock</button>
            <button class="tab-btn ${InvState.status === "Unmend" ? "active" : ""}" onclick="InvState.status='Unmend';renderInventoryPage()">Unmend Stock</button>
          </div>
        </div>

        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Ref #</th>
                <th>Source</th>
                <th>Date</th>
                <th>Supplier</th>
                <th>Godown / Location</th>
                <th>Quality / Width</th>
                <th class="num">Than</th>
                <th class="num">Safi (m)</th>
                <th class="num">Sold (m)</th>
                <th class="num">Available (m)</th>
                <th class="num">Rate/m</th>
                <th class="num">Stock Value</th>
                <th class="center">Status</th>
                <th class="center no-print">Del</th>
              </tr>
            </thead>
            <tbody>
              ${
                lots.length
                  ? lots
                      .map(
                        (l) => `
                <tr>
                  <td class="fw-bold">${esc(l.ref_no)}</td>
                  <td><span class="badge badge-gray">${esc(l.lot_type)}</span></td>
                  <td>${esc(l.date)}</td>
                  <td>${esc(l.supplier_name)}</td>
                  <td>${esc(l.godown)}</td>
                  <td>${esc(l.quality)} <span class="text-muted">(${esc(l.width || "-")})</span></td>
                  <td class="num">${l.number_of_than || 0}</td>
                  <td class="num">${fmtNum(l.safi_ghazana)}</td>
                  <td class="num text-muted">${fmtNum(l.sold_ghazana)}</td>
                  <td class="num fw-bold">${fmtNum(l.available_ghazana)}</td>
                  <td class="num">${fmtNum(l.cost_rate)}</td>
                  <td class="num fw-bold">${fmtMoney(l.stock_value)}</td>
                  <td class="center">${statusBadge(l.status)}</td>
                  <td class="center no-print">
                    ${
                      l.lot_type === "OPENING"
                        ? `<button class="btn-icon del" onclick="deleteOpeningStock(${l.lot_id})">&#10005;</button>`
                        : `<span class="text-muted">-</span>`
                    }
                  </td>
                </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="13" class="empty-state">No inventory lots found. Unsold Deals, Direct Purchases, and Opening Stock appear here automatically.</td></tr>`
              }
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

function openOpeningStockModal() {
  openModal(
    "Add Opening Grey Fabrics Stock Lot",
    `
    <form onsubmit="saveOpeningStock(event)">
      <div class="form-grid-3">
        <div class="form-group"><label>Date *</label><input type="date" id="opDate" value="${todayISO()}" required /></div>
        <div class="form-group"><label>Godown Name</label><input type="text" id="opGodown" value="HK Main Godown" /></div>
        <div class="form-group"><label>Width</label><input type="text" id="opWidth" placeholder='e.g. 63"' /></div>
      </div>
      <div class="form-grid-3" style="margin-top:10px;">
        <div class="form-group"><label>Quality *</label><input type="text" id="opQual" required placeholder="e.g. 76x68 / 30x30 Cotton" /></div>
        <div class="form-group"><label>Number Of Than</label><input type="number" step="1" min="0" id="opThan" value="0" /></div>
        <div class="form-group"><label>Cost Rate (per Meter) *</label><input type="number" step="0.01" min="0" id="opRate" required /></div>
      </div>
      <div class="form-grid-4" style="margin-top:10px;">
        <div class="form-group"><label>Amad Ghazana *</label><input type="number" step="0.01" min="0" id="opAmad" value="0" required /></div>
        <div class="form-group"><label>El Kami</label><input type="number" step="0.01" min="0" id="opEl" value="0" /></div>
        <div class="form-group"><label>Ghazana Kami</label><input type="number" step="0.01" min="0" id="opGk" value="0" /></div>
        <div class="form-group"><label>Rejection</label><input type="number" step="0.01" min="0" id="opRej" value="0" /></div>
      </div>
      <div class="form-group" style="margin-top:10px;"><label>Notes</label><input type="text" id="opNotes" /></div>
      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Save Opening Stock</button>
      </div>
    </form>
  `
  );
}

async function saveOpeningStock(e) {
  e.preventDefault();
  await api("/api/opening-stock", {
    method: "POST",
    body: {
      stock_date: document.getElementById("opDate").value,
      godown_name: document.getElementById("opGodown").value,
      width: document.getElementById("opWidth").value,
      quality: document.getElementById("opQual").value,
      rate: document.getElementById("opRate").value,
      amad_ghazana: document.getElementById("opAmad").value,
      number_of_than: document.getElementById("opThan").value,
      el_kami: document.getElementById("opEl").value,
      ghazana_kami: document.getElementById("opGk").value,
      rejection: document.getElementById("opRej").value,
      notes: document.getElementById("opNotes").value,
    },
  });
  showToast("Opening Stock Lot added");
  closeModal();
  renderInventoryPage();
}

async function deleteOpeningStock(id) {
  if (!confirm("Delete this Opening Stock lot?")) return;
  await api(`/api/opening-stock/${id}`, { method: "DELETE" });
  showToast("Opening stock deleted");
  renderInventoryPage();
}

// ===========================================================================
// 5. SUPPLIER & BUYER LEDGERS + PAYMENTS
// ===========================================================================
const LedgerState = { filter: "ALL", selectedPartyId: null };

async function renderLedgersPage() {
  setHeader(
    "Supplier, Buyer & Contractor Ledgers",
    `
      <button class="btn btn-gold" onclick="openPartyModal()">+ Add Supplier / Buyer / Contractor</button>
      <button class="btn btn-primary" onclick="openPaymentModal()">+ Record Payment / Receipt</button>
      <button class="btn btn-outline" onclick="openExcelImportModal('parties', 'Suppliers, Buyers & Contractors')">&#8679; Import Excel</button>
      <a class="btn btn-outline" href="/api/export/excel/parties" target="_blank">&#8681; Export Excel</a>
      <button class="btn btn-outline" onclick="printReport('Supplier, Buyer & Contractor Balances')">Print</button>
    `
  );

  const q = LedgerState.filter !== "ALL" ? `?type=${LedgerState.filter}` : "";
  const data = await api(`/api/parties${q}`);
  const parties = data.parties || [];
  App.parties = parties;

  document.getElementById("pageContent").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card green">
        <div class="kpi-label">Total Buyers Receivable</div>
        <div class="kpi-value text-green">${fmtMoney(data.totals.total_receivable)}</div>
      </div>
      <div class="kpi-card amber">
        <div class="kpi-label">Total Suppliers Payable</div>
        <div class="kpi-value text-amber">${fmtMoney(data.totals.total_payable)}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Total Parties</div>
        <div class="kpi-value">${parties.length}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-body">
        <div class="filter-bar no-print">
          <div class="tabs">
            <button class="tab-btn ${LedgerState.filter === "ALL" ? "active" : ""}" onclick="LedgerState.filter='ALL';renderLedgersPage()">All Parties</button>
            <button class="tab-btn ${LedgerState.filter === "SUPPLIER" ? "active" : ""}" onclick="LedgerState.filter='SUPPLIER';renderLedgersPage()">Suppliers</button>
            <button class="tab-btn ${LedgerState.filter === "BUYER" ? "active" : ""}" onclick="LedgerState.filter='BUYER';renderLedgersPage()">Buyers / Customers</button>
            <button class="tab-btn ${LedgerState.filter === "CONTRACTOR" ? "active" : ""}" onclick="LedgerState.filter='CONTRACTOR';renderLedgersPage()">Contractors / Checkers</button>
          </div>
        </div>

        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Party Name</th>
                <th>Type</th>
                <th>Phone / City</th>
                <th class="num">Total Purchases</th>
                <th class="num">Total Paid</th>
                <th class="num">Total Sales</th>
                <th class="num">Total Received</th>
                <th class="num">Net Balance</th>
                <th class="center no-print">Actions</th>
              </tr>
            </thead>
            <tbody>
              ${
                parties.length
                  ? parties
                      .map(
                        (p) => `
                <tr>
                  <td class="fw-bold"><a href="javascript:void(0)" onclick="viewPartyLedger(${p.id})" style="color:#0f2744;text-decoration:underline;">${esc(p.name)}</a></td>
                  <td><span class="badge ${p.party_type === "SUPPLIER" ? "badge-blue" : p.party_type === "BUYER" ? "badge-mend" : "badge-gray"}">${esc(p.party_type)}</span></td>
                  <td>${esc(p.phone || "-")}${p.city ? " / " + esc(p.city) : ""}</td>
                  <td class="num">${fmtMoney(p.total_purchases)}</td>
                  <td class="num">${fmtMoney(p.total_paid)}</td>
                  <td class="num">${fmtMoney(p.total_sales)}</td>
                  <td class="num">${fmtMoney(p.total_received)}</td>
                  <td class="num fw-bold ${p.net_balance > 0 ? "text-green" : p.net_balance < 0 ? "text-amber" : ""}">
                    ${fmtMoney(Math.abs(p.net_balance))}
                    <span style="font-size:11px;">${p.net_balance > 0 ? "(Rec)" : p.net_balance < 0 ? "(Pay)" : "(Settled)"}</span>
                  </td>
                  <td class="center no-print" style="white-space:nowrap;">
                    <button class="btn btn-primary btn-sm" onclick="viewPartyLedger(${p.id})">Ledger</button>
                    <button class="btn-icon" onclick="openPaymentModal(${p.id})">Pay/Rec</button>
                    <button class="btn-icon" onclick='openPartyModal(${JSON.stringify(p).replace(/'/g, "&#39;")})'>&#9998;</button>
                    <button class="btn-icon del" onclick="deleteParty(${p.id})">&#10005;</button>
                  </td>
                </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="9" class="empty-state">No parties added yet. Click "+ Add Supplier / Buyer" to start.</td></tr>`
              }
            </tbody>
          </table>
        </div>
      </div>
    </div>
    <div id="singleLedgerArea"></div>
  `;

  if (LedgerState.selectedPartyId) {
    await viewPartyLedger(LedgerState.selectedPartyId);
  }
}

async function viewPartyLedger(partyId) {
  LedgerState.selectedPartyId = partyId;
  const start = document.getElementById("lgStart")?.value || "";
  const end = document.getElementById("lgEnd")?.value || "";
  const params = new URLSearchParams();
  if (start) params.set("start_date", start);
  if (end) params.set("end_date", end);

  const data = await api(`/api/parties/${partyId}/ledger?${params.toString()}`);
  const p = data.party;
  const area = document.getElementById("singleLedgerArea");
  if (!area) return;

  area.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <span class="card-title">Detailed Ledger: ${esc(p.name)} (${esc(p.party_type)})</span>
          <div class="text-muted" style="font-size:12px;">${esc(p.phone || "")} ${esc(p.city || "")}</div>
        </div>
        <div class="no-print" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          <input type="date" id="lgStart" value="${esc(start)}" />
          <input type="date" id="lgEnd" value="${esc(end)}" />
          <button class="btn btn-primary btn-sm" onclick="viewPartyLedger(${partyId})">Filter</button>
          <a class="btn btn-outline btn-sm" href="/api/export/excel/ledger_${partyId}" target="_blank">Export Excel</a>
          <button class="btn btn-outline btn-sm" onclick="printReport('Ledger: ${esc(p.name)}')">Print Ledger</button>
        </div>
      </div>
      <div class="card-body">
        <div class="filter-bar" style="justify-content:space-between;background:#f8fafc;padding:10px 14px;border-radius:8px;">
          <div><b>Opening Balance:</b> ${fmtMoney(Math.abs(data.opening_balance_signed))} ${data.opening_balance_signed >= 0 ? "(Dr/Rec)" : "(Cr/Pay)"}</div>
          <div><b>Total Debit:</b> ${fmtMoney(data.total_debit)}</div>
          <div><b>Total Credit:</b> ${fmtMoney(data.total_credit)}</div>
          <div><b>Closing Balance:</b> <span class="fw-bold ${data.closing_balance_signed >= 0 ? "text-green" : "text-amber"}">${fmtMoney(Math.abs(data.closing_balance_signed))} ${data.closing_balance_signed > 0 ? "(Receivable)" : data.closing_balance_signed < 0 ? "(Payable)" : "(Settled)"}</span></div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Ref #</th>
                <th>Type</th>
                <th>Description</th>
                <th class="num">Debit (Dr)</th>
                <th class="num">Credit (Cr)</th>
                <th class="num">Running Balance</th>
              </tr>
            </thead>
            <tbody>
              ${
                data.entries.length
                  ? data.entries
                      .map(
                        (e) => `
                <tr>
                  <td>${esc(e.date)}</td>
                  <td class="fw-bold">${esc(e.ref_no)}</td>
                  <td>${esc(e.type)}</td>
                  <td>${esc(e.description)}</td>
                  <td class="num">${e.debit ? fmtMoney(e.debit) : "-"}</td>
                  <td class="num">${e.credit ? fmtMoney(e.credit) : "-"}</td>
                  <td class="num fw-bold">${esc(e.balance_label)}</td>
                </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="7" class="empty-state">No ledger entries in this date range.</td></tr>`
              }
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
  area.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function openPartyModal(existing = null) {
  const p = existing || { name: "", party_type: "SUPPLIER", phone: "", city: "", address: "", opening_balance: 0, opening_type: "PAYABLE", notes: "" };
  openModal(
    existing ? `Edit Party — ${p.name}` : "Add Supplier / Buyer",
    `
    <form onsubmit="savePartyForm(event, ${existing ? p.id : "null"})">
      <div class="form-grid">
        <div class="form-group"><label>Party Name *</label><input type="text" id="ptName" value="${esc(p.name)}" required /></div>
        <div class="form-group">
          <label>Party Type *</label>
          <select id="ptType">
            <option value="SUPPLIER" ${p.party_type === "SUPPLIER" ? "selected" : ""}>Supplier (Mill / Looms)</option>
            <option value="BUYER" ${p.party_type === "BUYER" ? "selected" : ""}>Buyer (Customer / Dyeing)</option>
            <option value="CONTRACTOR" ${p.party_type === "CONTRACTOR" ? "selected" : ""}>Contractor / Checker</option>
            <option value="BOTH" ${p.party_type === "BOTH" ? "selected" : ""}>Both (Supplier &amp; Buyer)</option>
          </select>
        </div>
        <div class="form-group"><label>Phone</label><input type="text" id="ptPhone" value="${esc(p.phone)}" /></div>
        <div class="form-group"><label>City</label><input type="text" id="ptCity" value="${esc(p.city)}" placeholder="Faisalabad" /></div>
        <div class="form-group"><label>Opening Balance</label><input type="number" step="0.01" min="0" id="ptOpBal" value="${p.opening_balance}" /></div>
        <div class="form-group">
          <label>Opening Balance Type</label>
          <select id="ptOpType">
            <option value="PAYABLE" ${p.opening_type === "PAYABLE" ? "selected" : ""}>Payable (Credit - We Owe)</option>
            <option value="RECEIVABLE" ${p.opening_type === "RECEIVABLE" ? "selected" : ""}>Receivable (Debit - Party Owes Us)</option>
          </select>
        </div>
        <div class="form-group span-2"><label>Address</label><input type="text" id="ptAddr" value="${esc(p.address)}" /></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">${existing ? "Update Party" : "Save Party"}</button>
      </div>
    </form>
  `
  );
}

async function savePartyForm(e, id) {
  e.preventDefault();
  const payload = {
    name: document.getElementById("ptName").value,
    party_type: document.getElementById("ptType").value,
    phone: document.getElementById("ptPhone").value,
    city: document.getElementById("ptCity").value,
    opening_balance: document.getElementById("ptOpBal").value,
    opening_type: document.getElementById("ptOpType").value,
    address: document.getElementById("ptAddr").value,
  };
  if (id) await api(`/api/parties/${id}`, { method: "PUT", body: payload });
  else await api("/api/parties", { method: "POST", body: payload });
  await refreshPartiesCache();
  showToast("Party saved");
  closeModal();
  renderLedgersPage();
}

async function deleteParty(id) {
  if (!confirm("Delete this party?")) return;
  await api(`/api/parties/${id}`, { method: "DELETE" });
  showToast("Party deleted");
  renderLedgersPage();
}

async function openPaymentModal(prePartyId = null) {
  const [, cbRes] = await Promise.all([refreshPartiesCache(), api("/api/cash-bank")]);
  const cbAccs = cbRes.accounts || [];
  openModal(
    "Record Party Payment / Receipt Voucher",
    `
    <form onsubmit="savePaymentForm(event)">
      <div class="form-grid">
        <div class="form-group"><label>Date *</label><input type="date" id="pmDate" value="${todayISO()}" required /></div>
        <div class="form-group">
          <label>Party *</label>
          <select id="pmParty" required>
            <option value="">-- Select Party --</option>
            ${App.parties.map((p) => `<option value="${p.id}" ${p.id == prePartyId ? "selected" : ""}>${esc(p.name)} (${p.party_type})</option>`).join("")}
          </select>
        </div>
        <div class="form-group">
          <label>Transaction Direction *</label>
          <select id="pmDir" required>
            <option value="PAID_TO_SUPPLIER">Paid to Supplier / Contractor (Cash/Bank Out)</option>
            <option value="RECEIVED_FROM_BUYER">Received from Buyer (Cash/Bank In)</option>
          </select>
        </div>
        <div class="form-group"><label>Amount *</label><input type="number" step="0.01" min="1" id="pmAmt" required /></div>
        <div class="form-group">
          <label>Payment Mode</label>
          <select id="pmMode">
            <option value="Cash">Cash</option>
            <option value="Bank">Bank</option>
            <option value="Cheque">Cheque</option>
            <option value="Online">Online / IBFT</option>
          </select>
        </div>
        <div class="form-group">
          <label>Cash / Bank Account</label>
          <select id="pmBankAcc">
            ${cbAccs.map((a) => `<option value="${a.id}">${esc(a.name)} (${fmtMoney(a.current_balance)})</option>`).join("")}
          </select>
        </div>
        <div class="form-group"><label>Cheque / IBFT Ref #</label><input type="text" id="pmRef" placeholder="Optional" /></div>
        <div class="form-group"><label>Notes</label><input type="text" id="pmNotes" /></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Save Voucher</button>
      </div>
    </form>
  `
  );
}

async function savePaymentForm(e) {
  e.preventDefault();
  const res = await api("/api/payments", {
    method: "POST",
    body: {
      payment_date: document.getElementById("pmDate").value,
      party_id: document.getElementById("pmParty").value,
      direction: document.getElementById("pmDir").value,
      amount: document.getElementById("pmAmt").value,
      payment_mode: document.getElementById("pmMode").value,
      bank_account_id: document.getElementById("pmBankAcc").value || null,
      reference: document.getElementById("pmRef").value,
      notes: document.getElementById("pmNotes").value,
    },
  });
  showToast(`Voucher ${res.voucher_no} saved`);
  closeModal();
  navigate(App.currentPage);
}

// ===========================================================================
// 6. DASTI ACCOUNT
// ===========================================================================
async function renderDastiPage() {
  setHeader(
    "Dasti Account",
    `
      <button class="btn btn-gold" onclick="openDastiPartyModal()">+ Add Dasti Person</button>
      <button class="btn btn-primary" onclick="openDastiTxModal()">+ New Dasti Entry</button>
      <button class="btn btn-outline" onclick="openExcelImportModal('dasti', 'Dasti Account')">&#8679; Import Excel</button>
      <a class="btn btn-outline" href="/api/export/excel/dasti" target="_blank">&#8681; Export Excel</a>
      <button class="btn btn-outline" onclick="printReport('Dasti Account Summary')">Print</button>
    `
  );

  const data = await api("/api/dasti");
  const parties = data.parties || [];
  const txs = data.transactions || [];

  document.getElementById("pageContent").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card green">
        <div class="kpi-label">Dasti Receivable (Lena Hai)</div>
        <div class="kpi-value text-green">${fmtMoney(data.total_receivable)}</div>
      </div>
      <div class="kpi-card amber">
        <div class="kpi-label">Dasti Payable (Dena Hai)</div>
        <div class="kpi-value text-amber">${fmtMoney(data.total_payable)}</div>
      </div>
      <div class="kpi-card blue">
        <div class="kpi-label">Net Dasti Position</div>
        <div class="kpi-value">${fmtMoney(data.net_dasti)}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-header"><span class="card-title">Dasti Party Balances</span></div>
      <div class="card-body" style="padding:0;">
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Person / Party</th>
                <th>Phone</th>
                <th class="num">Dasti Given</th>
                <th class="num">Returned Back</th>
                <th class="num">Dasti Taken</th>
                <th class="num">Repaid</th>
                <th class="num">Net Balance</th>
                <th class="center no-print">Action</th>
              </tr>
            </thead>
            <tbody>
              ${
                parties.length
                  ? parties
                      .map(
                        (p) => `
                <tr>
                  <td class="fw-bold">${esc(p.name)}</td>
                  <td>${esc(p.phone || "-")}</td>
                  <td class="num">${fmtMoney(p.total_given)}</td>
                  <td class="num">${fmtMoney(p.total_returned)}</td>
                  <td class="num">${fmtMoney(p.total_taken)}</td>
                  <td class="num">${fmtMoney(p.total_repaid)}</td>
                  <td class="num fw-bold ${p.net_balance > 0 ? "text-green" : p.net_balance < 0 ? "text-amber" : ""}">
                    ${fmtMoney(Math.abs(p.net_balance))} ${p.net_balance > 0 ? "(Rec)" : p.net_balance < 0 ? "(Pay)" : "(Settled)"}
                  </td>
                  <td class="center no-print">
                    <button class="btn-icon" onclick="openDastiTxModal(${p.id})">+ Entry</button>
                    <button class="btn-icon del" onclick="deleteDastiParty(${p.id})">&#10005;</button>
                  </td>
                </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="8" class="empty-state">No Dasti persons added yet.</td></tr>`
              }
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-header"><span class="card-title">Dasti Transaction History</span></div>
      <div class="card-body" style="padding:0;">
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Person</th>
                <th>Transaction Type</th>
                <th>Mode</th>
                <th class="num">Amount</th>
                <th>Notes</th>
                <th class="center no-print">Del</th>
              </tr>
            </thead>
            <tbody>
              ${
                txs.length
                  ? txs
                      .map(
                        (t) => `
                <tr>
                  <td>${esc(t.tx_date)}</td>
                  <td class="fw-bold">${esc(t.party_name)}</td>
                  <td>${esc(t.tx_type.replace(/_/g, " "))}</td>
                  <td>${esc(t.payment_mode)}</td>
                  <td class="num fw-bold">${fmtMoney(t.amount)}</td>
                  <td>${esc(t.notes || "-")}</td>
                  <td class="center no-print"><button class="btn-icon del" onclick="deleteDastiTx(${t.id})">&#10005;</button></td>
                </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="7" class="empty-state">No Dasti transactions yet.</td></tr>`
              }
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

function openDastiPartyModal() {
  openModal(
    "Add Dasti Person",
    `
    <form onsubmit="saveDastiParty(event)">
      <div class="form-grid">
        <div class="form-group"><label>Person / Broker Name *</label><input type="text" id="dpName" required /></div>
        <div class="form-group"><label>Phone</label><input type="text" id="dpPhone" /></div>
        <div class="form-group span-2"><label>Notes</label><input type="text" id="dpNotes" /></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Save</button>
      </div>
    </form>
  `,
    "540px"
  );
}

async function saveDastiParty(e) {
  e.preventDefault();
  await api("/api/dasti/parties", {
    method: "POST",
    body: {
      name: document.getElementById("dpName").value,
      phone: document.getElementById("dpPhone").value,
      notes: document.getElementById("dpNotes").value,
    },
  });
  showToast("Dasti person added");
  closeModal();
  renderDastiPage();
}

async function openDastiTxModal(preId = null) {
  const data = await api("/api/dasti");
  const parties = data.parties || [];
  openModal(
    "New Dasti Entry",
    `
    <form onsubmit="saveDastiTx(event)">
      <div class="form-grid">
        <div class="form-group"><label>Date *</label><input type="date" id="dtxDate" value="${todayISO()}" required /></div>
        <div class="form-group">
          <label>Person *</label>
          <select id="dtxParty" required>
            <option value="">-- Select --</option>
            ${parties.map((p) => `<option value="${p.id}" ${p.id == preId ? "selected" : ""}>${esc(p.name)}</option>`).join("")}
          </select>
        </div>
        <div class="form-group">
          <label>Dasti Type *</label>
          <select id="dtxType" required>
            <option value="GIVEN">Dasti Given (We Lent Cash)</option>
            <option value="RETURNED_FROM_PARTY">Returned From Party (They Repaid Us)</option>
            <option value="TAKEN">Dasti Taken (We Borrowed Cash)</option>
            <option value="REPAID_TO_PARTY">Repaid To Party (We Returned)</option>
          </select>
        </div>
        <div class="form-group"><label>Amount *</label><input type="number" step="0.01" min="1" id="dtxAmt" required /></div>
        <div class="form-group">
          <label>Mode</label>
          <select id="dtxMode"><option value="Cash">Cash</option><option value="Bank">Bank</option></select>
        </div>
        <div class="form-group"><label>Notes</label><input type="text" id="dtxNotes" /></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Save Entry</button>
      </div>
    </form>
  `,
    "600px"
  );
}

async function saveDastiTx(e) {
  e.preventDefault();
  await api("/api/dasti/transactions", {
    method: "POST",
    body: {
      tx_date: document.getElementById("dtxDate").value,
      dasti_party_id: document.getElementById("dtxParty").value,
      tx_type: document.getElementById("dtxType").value,
      amount: document.getElementById("dtxAmt").value,
      payment_mode: document.getElementById("dtxMode").value,
      notes: document.getElementById("dtxNotes").value,
    },
  });
  showToast("Dasti entry saved");
  closeModal();
  renderDastiPage();
}

async function deleteDastiParty(id) {
  if (!confirm("Delete this Dasti person?")) return;
  await api(`/api/dasti/parties/${id}`, { method: "DELETE" });
  renderDastiPage();
}
async function deleteDastiTx(id) {
  if (!confirm("Delete this Dasti entry?")) return;
  await api(`/api/dasti/transactions/${id}`, { method: "DELETE" });
  renderDastiPage();
}

// ===========================================================================
// 7. DAILY EXPENSE SHEET
// ===========================================================================
const ExpState = { start_date: "", end_date: "", category: "" };
const EXPENSE_CATEGORIES = [
  "Transport / Kiraya",
  "Loading / Mazdoori",
  "Office Rent",
  "Electricity / Utilities",
  "Chai / Refreshment",
  "Staff Salary",
  "Commission / Brokerage",
  "Mending / Repair",
  "Miscellaneous",
];

async function renderExpensesPage() {
  setHeader(
    "Daily Expense Sheet",
    `
      <button class="btn btn-gold" onclick="openExpenseModal()">+ Add Daily Expense</button>
      <button class="btn btn-outline" onclick="openExcelImportModal('expenses', 'Daily Expense Sheet')">&#8679; Import Excel</button>
      <a class="btn btn-outline" href="/api/export/excel/expenses" target="_blank">&#8681; Export Excel</a>
      <button class="btn btn-outline" onclick="printReport('Daily Expense Sheet')">Print</button>
    `
  );

  const params = new URLSearchParams();
  if (ExpState.start_date) params.set("start_date", ExpState.start_date);
  if (ExpState.end_date) params.set("end_date", ExpState.end_date);
  if (ExpState.category) params.set("category", ExpState.category);

  const data = await api(`/api/expenses?${params.toString()}`);
  const s = data.summary;
  const rows = data.expenses || [];

  document.getElementById("pageContent").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card red">
        <div class="kpi-label">Today's Expenses</div>
        <div class="kpi-value">${fmtMoney(s.today)}</div>
      </div>
      <div class="kpi-card amber">
        <div class="kpi-label">This Month</div>
        <div class="kpi-value">${fmtMoney(s.this_month)}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Filtered Total (${rows.length} Entries)</div>
        <div class="kpi-value">${fmtMoney(s.filtered_total)}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-body">
        <div class="filter-bar no-print">
          <input type="date" id="exStart" value="${esc(ExpState.start_date)}" />
          <input type="date" id="exEnd" value="${esc(ExpState.end_date)}" />
          <select id="exCat">
            <option value="">All Categories</option>
            ${EXPENSE_CATEGORIES.map((c) => `<option value="${esc(c)}" ${ExpState.category === c ? "selected" : ""}>${esc(c)}</option>`).join("")}
          </select>
          <button class="btn btn-primary btn-sm" onclick="ExpState.start_date=document.getElementById('exStart').value;ExpState.end_date=document.getElementById('exEnd').value;ExpState.category=document.getElementById('exCat').value;renderExpensesPage()">Filter</button>
          <button class="btn btn-outline btn-sm" onclick="ExpState.start_date='';ExpState.end_date='';ExpState.category='';renderExpensesPage()">Reset</button>
        </div>

        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Category</th>
                <th>Description</th>
                <th>Paid To</th>
                <th>Mode</th>
                <th class="num">Amount</th>
                <th class="center no-print">Del</th>
              </tr>
            </thead>
            <tbody>
              ${
                rows.length
                  ? rows
                      .map(
                        (r) => `
                <tr>
                  <td>${esc(r.expense_date)}</td>
                  <td><span class="badge badge-gray">${esc(r.category)}</span></td>
                  <td>${esc(r.description || "-")}</td>
                  <td>${esc(r.paid_to || "-")}</td>
                  <td>${esc(r.payment_mode)}</td>
                  <td class="num fw-bold">${fmtMoney(r.amount)}</td>
                  <td class="center no-print"><button class="btn-icon del" onclick="deleteExpense(${r.id})">&#10005;</button></td>
                </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="7" class="empty-state">No expenses recorded yet.</td></tr>`
              }
            </tbody>
            <tfoot>
              <tr>
                <td colspan="5">TOTAL</td>
                <td class="num">${fmtMoney(s.filtered_total)}</td>
                <td class="no-print"></td>
              </tr>
            </tfoot>
          </table>
        </div>
      </div>
    </div>
  `;
}

async function openExpenseModal() {
  const cbRes = await api("/api/cash-bank");
  const cbAccs = cbRes.accounts || [];
  openModal(
    "Add Daily Expense",
    `
    <form onsubmit="saveExpenseForm(event)">
      <div class="form-grid">
        <div class="form-group"><label>Date *</label><input type="date" id="exfDate" value="${todayISO()}" required /></div>
        <div class="form-group">
          <label>Category *</label>
          <select id="exfCat" required>
            ${EXPENSE_CATEGORIES.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("")}
          </select>
        </div>
        <div class="form-group"><label>Amount *</label><input type="number" step="0.01" min="1" id="exfAmt" required /></div>
        <div class="form-group">
          <label>Cash / Bank Account</label>
          <select id="exfBankAcc">
            ${cbAccs.map((a) => `<option value="${a.id}">${esc(a.name)}</option>`).join("")}
          </select>
        </div>
        <div class="form-group"><label>Paid To</label><input type="text" id="exfPaidTo" placeholder="Person / Vendor" /></div>
        <div class="form-group"><label>Description</label><input type="text" id="exfDesc" placeholder="Details" /></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Save Expense</button>
      </div>
    </form>
  `,
    "600px"
  );
}

async function saveExpenseForm(e) {
  e.preventDefault();
  const sel = document.getElementById("exfBankAcc");
  const accText = sel.options[sel.selectedIndex]?.text || "";
  await api("/api/expenses", {
    method: "POST",
    body: {
      expense_date: document.getElementById("exfDate").value,
      category: document.getElementById("exfCat").value,
      amount: document.getElementById("exfAmt").value,
      payment_mode: accText === "Cash in Hand" ? "Cash" : "Bank",
      bank_account_id: sel.value || null,
      paid_to: document.getElementById("exfPaidTo").value,
      description: document.getElementById("exfDesc").value,
    },
  });
  showToast("Expense saved");
  closeModal();
  navigate(App.currentPage);
}

async function deleteExpense(id) {
  if (!confirm("Delete this expense?")) return;
  await api(`/api/expenses/${id}`, { method: "DELETE" });
  renderExpensesPage();
}

// ===========================================================================
// 8. CAPITAL ACCOUNT
// ===========================================================================
async function renderCapitalPage() {
  setHeader(
    "Capital Account",
    `
      <button class="btn btn-gold" onclick="openCapitalModal('INVESTMENT')">+ Add Capital Investment</button>
      <button class="btn btn-outline" onclick="openCapitalModal('DRAWING')">+ Record Drawing</button>
      <button class="btn btn-outline" onclick="openExcelImportModal('capital', 'Capital Account')">&#8679; Import Excel</button>
      <a class="btn btn-outline" href="/api/export/excel/capital" target="_blank">&#8681; Export Excel</a>
      <button class="btn btn-outline" onclick="printReport('Capital Account Statement')">Print</button>
    `
  );

  const data = await api("/api/capital");
  const s = data.summary;
  const rows = data.transactions || [];

  document.getElementById("pageContent").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card green">
        <div class="kpi-label">Total Capital Invested</div>
        <div class="kpi-value text-green">${fmtMoney(s.capital_invested)}</div>
      </div>
      <div class="kpi-card amber">
        <div class="kpi-label">Less: Drawings</div>
        <div class="kpi-value text-amber">${fmtMoney(s.drawings)}</div>
      </div>
      <div class="kpi-card blue">
        <div class="kpi-label">Retained Net Profit</div>
        <div class="kpi-value">${fmtMoney(s.retained_net_profit)}</div>
      </div>
      <div class="kpi-card gold">
        <div class="kpi-label">Total Owner's Equity</div>
        <div class="kpi-value">${fmtMoney(s.total_equity)}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-header"><span class="card-title">Capital &amp; Drawings Ledger</span></div>
      <div class="card-body" style="padding:0;">
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Type</th>
                <th>Partner / Owner</th>
                <th>Mode</th>
                <th class="num">Amount</th>
                <th>Notes</th>
                <th class="center no-print">Del</th>
              </tr>
            </thead>
            <tbody>
              ${
                rows.length
                  ? rows
                      .map(
                        (r) => `
                <tr>
                  <td>${esc(r.tx_date)}</td>
                  <td>${r.tx_type === "INVESTMENT" ? '<span class="badge badge-mend">INVESTMENT</span>' : '<span class="badge badge-unmend">DRAWING</span>'}</td>
                  <td class="fw-bold">${esc(r.partner_name)}</td>
                  <td>${esc(r.payment_mode)}</td>
                  <td class="num fw-bold">${fmtMoney(r.amount)}</td>
                  <td>${esc(r.notes || "-")}</td>
                  <td class="center no-print"><button class="btn-icon del" onclick="deleteCapital(${r.id})">&#10005;</button></td>
                </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="7" class="empty-state">No capital entries recorded yet.</td></tr>`
              }
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

function openCapitalModal(defaultType = "INVESTMENT") {
  openModal(
    defaultType === "INVESTMENT" ? "Add Capital Investment" : "Record Owner Drawing",
    `
    <form onsubmit="saveCapitalForm(event)">
      <div class="form-grid">
        <div class="form-group"><label>Date *</label><input type="date" id="cpDate" value="${todayISO()}" required /></div>
        <div class="form-group">
          <label>Transaction Type *</label>
          <select id="cpType">
            <option value="INVESTMENT" ${defaultType === "INVESTMENT" ? "selected" : ""}>Capital Investment (Cash/Bank In)</option>
            <option value="DRAWING" ${defaultType === "DRAWING" ? "selected" : ""}>Owner Drawing (Cash/Bank Out)</option>
          </select>
        </div>
        <div class="form-group"><label>Partner / Owner Name *</label><input type="text" id="cpPartner" value="${esc(App.settings.owner_name || "HK Traders Proprietor")}" required /></div>
        <div class="form-group"><label>Amount *</label><input type="number" step="0.01" min="1" id="cpAmt" required /></div>
        <div class="form-group">
          <label>Payment Mode</label>
          <select id="cpMode"><option value="Cash">Cash</option><option value="Bank">Bank</option></select>
        </div>
        <div class="form-group"><label>Notes</label><input type="text" id="cpNotes" /></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Save</button>
      </div>
    </form>
  `,
    "580px"
  );
}

async function saveCapitalForm(e) {
  e.preventDefault();
  await api("/api/capital", {
    method: "POST",
    body: {
      tx_date: document.getElementById("cpDate").value,
      tx_type: document.getElementById("cpType").value,
      partner_name: document.getElementById("cpPartner").value,
      amount: document.getElementById("cpAmt").value,
      payment_mode: document.getElementById("cpMode").value,
      notes: document.getElementById("cpNotes").value,
    },
  });
  showToast("Capital entry saved");
  closeModal();
  renderCapitalPage();
}

async function deleteCapital(id) {
  if (!confirm("Delete this capital entry?")) return;
  await api(`/api/capital/${id}`, { method: "DELETE" });
  renderCapitalPage();
}

// ===========================================================================
// 9. PROFIT & LOSS STATEMENT
// ===========================================================================
const PnlState = { start_date: "", end_date: "" };

async function renderPnlPage() {
  const params = new URLSearchParams();
  if (PnlState.start_date) params.set("start_date", PnlState.start_date);
  if (PnlState.end_date) params.set("end_date", PnlState.end_date);

  setHeader(
    "Profit & Loss Statement",
    `
      <a class="btn btn-outline" href="/api/export/excel/pnl?${params.toString()}" target="_blank">Export Excel</a>
      <button class="btn btn-primary" onclick="printReport('Trading & Profit and Loss Statement')">Print Report</button>
    `
  );

  const p = await api(`/api/reports/pnl?${params.toString()}`);

  document.getElementById("pageContent").innerHTML = `
    <div class="card no-print">
      <div class="card-body">
        <div class="filter-bar" style="margin-bottom:0;">
          <label><b>From:</b></label>
          <input type="date" id="pnlStart" value="${esc(PnlState.start_date)}" />
          <label><b>To:</b></label>
          <input type="date" id="pnlEnd" value="${esc(PnlState.end_date)}" />
          <button class="btn btn-primary btn-sm" onclick="PnlState.start_date=document.getElementById('pnlStart').value;PnlState.end_date=document.getElementById('pnlEnd').value;renderPnlPage()">Generate</button>
          <button class="btn btn-outline btn-sm" onclick="PnlState.start_date='';PnlState.end_date='';renderPnlPage()">All Time</button>
        </div>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi-card green"><div class="kpi-label">Total Sales</div><div class="kpi-value">${fmtMoney(p.total_sales)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Cost of Goods Sold</div><div class="kpi-value">${fmtMoney(p.cogs)}</div></div>
      <div class="kpi-card blue"><div class="kpi-label">Gross Profit (${p.gross_margin_pct}%)</div><div class="kpi-value">${fmtMoney(p.gross_profit)}</div></div>
      <div class="kpi-card ${p.net_profit >= 0 ? "green" : "red"}">
        <div class="kpi-label">Net Profit (${p.net_margin_pct}%)</div>
        <div class="kpi-value ${p.net_profit >= 0 ? "text-green" : "text-red"}">${fmtMoney(p.net_profit)}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <span class="card-title">Trading &amp; Profit and Loss Account (${esc(p.start_date)} to ${esc(p.end_date)})</span>
      </div>
      <div class="card-body" style="padding:0;">
        <table class="stmt-table">
          <tbody>
            <tr class="stmt-section-row"><td colspan="2">1. Trading Revenue (Sales)</td></tr>
            <tr><td>Sale &amp; Purchase Deals (Sales)</td><td class="num">${fmtMoney(p.deal_sales)}</td></tr>
            <tr><td>Direct Sales Invoices</td><td class="num">${fmtMoney(p.direct_sales)}</td></tr>
            <tr class="stmt-subtotal-row"><td>Total Sales Revenue</td><td class="num">${fmtMoney(p.total_sales)}</td></tr>

            <tr class="stmt-section-row"><td colspan="2">2. Cost of Goods Sold (COGS)</td></tr>
            <tr><td>Opening Grey Fabrics Stock</td><td class="num">${fmtMoney(p.opening_stock)}</td></tr>
            <tr><td>Add: Purchases (Deals: ${fmtMoney(p.deal_purchases)} + Direct: ${fmtMoney(p.direct_purchases)})</td><td class="num">${fmtMoney(p.total_purchases)}</td></tr>
            <tr><td>Less: Closing Grey Fabrics Inventory</td><td class="num text-green">(${fmtMoney(p.closing_stock)})</td></tr>
            <tr class="stmt-subtotal-row"><td>Cost of Goods Sold (COGS)</td><td class="num">${fmtMoney(p.cogs)}</td></tr>

            <tr class="stmt-subtotal-row"><td>GROSS PROFIT (${p.gross_margin_pct}%)</td><td class="num ${p.gross_profit >= 0 ? "text-green" : "text-red"}">${fmtMoney(p.gross_profit)}</td></tr>

            <tr class="stmt-section-row"><td colspan="2">3. Operating Expenses</td></tr>
            ${
              p.expense_breakdown.length
                ? p.expense_breakdown.map((e) => `<tr><td>${esc(e.category)}</td><td class="num">${fmtMoney(e.amount)}</td></tr>`).join("")
                : `<tr><td class="text-muted">No operating expenses recorded in this period</td><td class="num">0.00</td></tr>`
            }
            <tr class="stmt-subtotal-row"><td>Total Operating Expenses</td><td class="num text-red">${fmtMoney(p.total_expenses)}</td></tr>

            <tr class="stmt-total-row">
              <td>NET PROFIT / (LOSS)</td>
              <td class="num">${fmtMoney(p.net_profit)}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  `;
}

// ===========================================================================
// 10. BALANCE SHEET
// ===========================================================================
const BsState = { as_of_date: "" };

async function renderBalanceSheetPage() {
  const params = new URLSearchParams();
  if (BsState.as_of_date) params.set("as_of_date", BsState.as_of_date);

  setHeader(
    "Balance Sheet",
    `
      <a class="btn btn-outline" href="/api/export/excel/balance_sheet?${params.toString()}" target="_blank">Export Excel</a>
      <button class="btn btn-primary" onclick="printReport('Statement of Financial Position (Balance Sheet)')">Print Report</button>
    `
  );

  const bs = await api(`/api/reports/balance-sheet?${params.toString()}`);
  const a = bs.assets;
  const l = bs.liabilities;
  const eq = bs.equity;
  const det = bs.details || {
    cash_bank_accounts: [],
    receivables: [],
    payables: [],
    dasti_receivables: [],
    dasti_payables: [],
    inventory_lots: [],
    capital_transactions: [],
    opening_breakdown: {},
    pnl_summary: {},
  };

  const activeCashBanks = (det.cash_bank_accounts || []).filter(
    (x) => Math.abs(x.current_balance) > 0.001 || x.account_type === "CASH"
  );
  const ob = det.opening_breakdown || {};
  const pnlSum = det.pnl_summary || {};

  document.getElementById("pageContent").innerHTML = `
    <div class="card no-print">
      <div class="card-body">
        <div class="filter-bar" style="margin-bottom:0;justify-content:space-between;">
          <div style="display:flex;align-items:center;gap:10px;">
            <label><b>As of Date:</b></label>
            <input type="date" id="bsDate" value="${esc(BsState.as_of_date || bs.as_of_date)}" />
            <button class="btn btn-primary btn-sm" onclick="BsState.as_of_date=document.getElementById('bsDate').value;renderBalanceSheetPage()">Update</button>
            <button class="btn btn-outline btn-sm" onclick="BsState.as_of_date='';renderBalanceSheetPage()">Today</button>
          </div>
          <div>
            ${
              bs.is_balanced
                ? `<span class="badge badge-mend">&#10003; BALANCED (Assets = Liabilities + Equity)</span>`
                : `<span class="badge badge-red">Difference: ${fmtMoney(bs.difference)}</span>`
            }
          </div>
        </div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-header"><span class="card-title">ASSETS SUMMARY (As of ${esc(bs.as_of_date)})</span></div>
        <div class="card-body" style="padding:0;">
          <table class="stmt-table">
            <tbody>
              <tr class="stmt-section-row"><td colspan="2">Current Assets</td></tr>
              <tr><td>Cash in Hand</td><td class="num">${fmtMoney(a.cash_in_hand)}</td></tr>
              <tr><td>Bank Balance (${det.cash_bank_accounts.filter((x) => x.account_type === "BANK" && Math.abs(x.current_balance) > 0.001).length} Active Banks)</td><td class="num">${fmtMoney(a.bank_balance)}</td></tr>
              <tr><td>Accounts Receivable (${det.receivables.length} Buyers)</td><td class="num">${fmtMoney(a.accounts_receivable)}</td></tr>
              <tr><td>Dasti Receivable (${det.dasti_receivables.length} Persons)</td><td class="num">${fmtMoney(a.dasti_receivable)}</td></tr>
              <tr>
                <td>Closing Grey Fabrics Inventory (${det.inventory_lots.length} Lots)<br><span class="text-muted" style="font-size:11.5px;">Mend: ${fmtMoney(a.mend_stock_value)} | Unmend: ${fmtMoney(a.unmend_stock_value)}</span></td>
                <td class="num">${fmtMoney(a.closing_inventory)}</td>
              </tr>
              <tr class="stmt-total-row"><td>TOTAL ASSETS</td><td class="num">${fmtMoney(a.total_assets)}</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><span class="card-title">LIABILITIES &amp; OWNER'S EQUITY SUMMARY</span></div>
        <div class="card-body" style="padding:0;">
          <table class="stmt-table">
            <tbody>
              <tr class="stmt-section-row"><td colspan="2">Liabilities</td></tr>
              <tr><td>Accounts Payable (${det.payables.length} Suppliers / Contractors)</td><td class="num">${fmtMoney(l.accounts_payable)}</td></tr>
              <tr><td>Dasti Payable (${det.dasti_payables.length} Persons)</td><td class="num">${fmtMoney(l.dasti_payable)}</td></tr>
              <tr class="stmt-subtotal-row"><td>Total Liabilities</td><td class="num">${fmtMoney(l.total_liabilities)}</td></tr>

              <tr class="stmt-section-row"><td colspan="2">Owner's Equity</td></tr>
              <tr><td>Capital Invested</td><td class="num">${fmtMoney(eq.capital_invested)}</td></tr>
              <tr><td>Less: Drawings</td><td class="num text-red">(${fmtMoney(eq.drawings)})</td></tr>
              <tr><td>Opening Balance Equity</td><td class="num">${fmtMoney(eq.opening_balance_equity)}</td></tr>
              <tr><td>Retained Net Profit / (Loss)</td><td class="num ${eq.retained_net_profit >= 0 ? "text-green" : "text-red"}">${fmtMoney(eq.retained_net_profit)}</td></tr>
              <tr class="stmt-subtotal-row"><td>Total Owner's Equity</td><td class="num">${fmtMoney(eq.total_equity)}</td></tr>

              <tr class="stmt-total-row"><td>TOTAL LIABILITIES + EQUITY</td><td class="num">${fmtMoney(bs.total_liabilities_and_equity)}</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- DETAILED SCHEDULES (MULTI-PAGE PRINTABLE BREAKDOWN) -->
    <div style="margin-top:8px;">
      <div class="card">
        <div class="card-header">
          <span class="card-title">Schedule A — Cash in Hand &amp; Bank Accounts Detail</span>
          <span class="fw-bold">${fmtMoney(a.cash_in_hand + a.bank_balance)}</span>
        </div>
        <div class="card-body" style="padding:0;">
          <table>
            <thead>
              <tr><th>Account Name</th><th>Type</th><th>Account # / Branch</th><th class="num">Opening</th><th class="num">Total In</th><th class="num">Total Out</th><th class="num">Balance</th></tr>
            </thead>
            <tbody>
              ${
                activeCashBanks.length
                  ? activeCashBanks
                      .map(
                        (x) => `
                  <tr>
                    <td class="fw-bold">${esc(x.name)}</td>
                    <td><span class="badge ${x.account_type === "CASH" ? "badge-mend" : "badge-blue"}">${esc(x.account_type)}</span></td>
                    <td>${esc(x.account_no || "-")}${x.branch ? " / " + esc(x.branch) : ""}</td>
                    <td class="num">${fmtMoney(x.opening_balance)}</td>
                    <td class="num text-green">${fmtMoney(x.total_in)}</td>
                    <td class="num text-red">${fmtMoney(x.total_out)}</td>
                    <td class="num fw-bold">${fmtMoney(x.current_balance)}</td>
                  </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="7" class="empty-state">No active Cash/Bank balances.</td></tr>`
              }
            </tbody>
            <tfoot>
              <tr><td colspan="6">TOTAL CASH &amp; BANK BALANCE</td><td class="num">${fmtMoney(a.cash_in_hand + a.bank_balance)}</td></tr>
            </tfoot>
          </table>
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="card-header">
            <span class="card-title">Schedule B — Buyers Receivable (Lena Hai)</span>
            <span class="fw-bold text-green">${fmtMoney(a.accounts_receivable + a.dasti_receivable)}</span>
          </div>
          <div class="card-body" style="padding:0;">
            <table>
              <thead><tr><th>Party / Person</th><th>Type / Phone</th><th class="num">Receivable</th></tr></thead>
              <tbody>
                ${
                  det.receivables.length || det.dasti_receivables.length
                    ? [
                        ...det.receivables.map(
                          (p) => `<tr><td class="fw-bold">${esc(p.name)}</td><td>${esc(p.party_type)} ${p.phone ? "| " + esc(p.phone) : ""}</td><td class="num text-green fw-bold">${fmtMoney(p.receivable)}</td></tr>`
                        ),
                        ...det.dasti_receivables.map(
                          (d) => `<tr><td class="fw-bold">${esc(d.name)}</td><td>Dasti ${d.phone ? "| " + esc(d.phone) : ""}</td><td class="num text-green fw-bold">${fmtMoney(d.receivable)}</td></tr>`
                        ),
                      ].join("")
                    : `<tr><td colspan="3" class="empty-state">No receivables outstanding.</td></tr>`
                }
              </tbody>
              <tfoot>
                <tr><td colspan="2">TOTAL RECEIVABLES (Buyers + Dasti)</td><td class="num">${fmtMoney(a.accounts_receivable + a.dasti_receivable)}</td></tr>
              </tfoot>
            </table>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <span class="card-title">Schedule C — Suppliers &amp; Contractors Payable (Dena Hai)</span>
            <span class="fw-bold text-amber">${fmtMoney(l.accounts_payable + l.dasti_payable)}</span>
          </div>
          <div class="card-body" style="padding:0;">
            <table>
              <thead><tr><th>Party / Person</th><th>Type / Phone</th><th class="num">Payable</th></tr></thead>
              <tbody>
                ${
                  det.payables.length || det.dasti_payables.length
                    ? [
                        ...det.payables.map(
                          (p) => `<tr><td class="fw-bold">${esc(p.name)}</td><td>${esc(p.party_type)} ${p.phone ? "| " + esc(p.phone) : ""}</td><td class="num text-amber fw-bold">${fmtMoney(p.payable)}</td></tr>`
                        ),
                        ...det.dasti_payables.map(
                          (d) => `<tr><td class="fw-bold">${esc(d.name)}</td><td>Dasti ${d.phone ? "| " + esc(d.phone) : ""}</td><td class="num text-amber fw-bold">${fmtMoney(d.payable)}</td></tr>`
                        ),
                      ].join("")
                    : `<tr><td colspan="3" class="empty-state">No payables outstanding.</td></tr>`
                }
              </tbody>
              <tfoot>
                <tr><td colspan="2">TOTAL PAYABLES (Suppliers/Checkers + Dasti)</td><td class="num">${fmtMoney(l.accounts_payable + l.dasti_payable)}</td></tr>
              </tfoot>
            </table>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <span class="card-title">Schedule D — Closing Grey Fabrics Inventory Detail</span>
          <span class="fw-bold">${fmtMoney(a.closing_inventory)}</span>
        </div>
        <div class="card-body" style="padding:0;">
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Ref #</th><th>Date</th><th>Supplier</th><th>Godown</th><th>Quality / Width</th>
                  <th class="num">Available (m)</th><th class="num">Rate/m</th><th class="center">Status</th><th class="num">Stock Value</th>
                </tr>
              </thead>
              <tbody>
                ${
                  det.inventory_lots.length
                    ? det.inventory_lots
                        .map(
                          (lot) => `
                    <tr>
                      <td class="fw-bold">${esc(lot.ref_no)}</td>
                      <td>${esc(lot.date)}</td>
                      <td>${esc(lot.supplier_name)}</td>
                      <td>${esc(lot.godown)}</td>
                      <td>${esc(lot.quality)} (${esc(lot.width || "-")})</td>
                      <td class="num">${fmtNum(lot.available_ghazana)}</td>
                      <td class="num">${fmtNum(lot.cost_rate)}</td>
                      <td class="center">${statusBadge(lot.status)}</td>
                      <td class="num fw-bold">${fmtMoney(lot.stock_value)}</td>
                    </tr>`
                        )
                        .join("")
                    : `<tr><td colspan="9" class="empty-state">No closing inventory lots.</td></tr>`
                }
              </tbody>
              <tfoot>
                <tr>
                  <td colspan="5">TOTAL INVENTORY (${det.inventory_lots.length} Lots)</td>
                  <td class="num">${fmtNum(det.inventory_lots.reduce((s, x) => s + Number(x.available_ghazana || 0), 0))}</td>
                  <td></td><td></td>
                  <td class="num">${fmtMoney(a.closing_inventory)}</td>
                </tr>
              </tfoot>
            </table>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <span class="card-title">Schedule E — Owner's Equity, Capital &amp; Retained Profit Detail</span>
          <span class="fw-bold">${fmtMoney(eq.total_equity)}</span>
        </div>
        <div class="card-body" style="padding:0;">
          <table class="stmt-table">
            <tbody>
              <tr class="stmt-section-row"><td colspan="2">Capital &amp; Drawings</td></tr>
              <tr><td>Total Capital Invested (Cash/Bank + Journal)</td><td class="num text-green">${fmtMoney(eq.capital_invested)}</td></tr>
              <tr><td>Less: Owner Drawings</td><td class="num text-red">(${fmtMoney(eq.drawings)})</td></tr>
              <tr class="stmt-section-row"><td colspan="2">Opening Balance Equity Breakdown</td></tr>
              <tr><td>Opening Grey Fabrics Stock</td><td class="num">${fmtMoney(ob.opening_stock || 0)}</td></tr>
              <tr><td>Opening Party Receivables</td><td class="num">${fmtMoney(ob.opening_receivables || 0)}</td></tr>
              <tr><td>Opening Cash &amp; Bank Balances</td><td class="num">${fmtMoney(ob.opening_cash_bank || 0)}</td></tr>
              <tr><td>Less: Opening Party Payables</td><td class="num text-red">(${fmtMoney(ob.opening_payables || 0)})</td></tr>
              <tr class="stmt-section-row"><td colspan="2">Retained Earnings (Profit &amp; Loss Summary)</td></tr>
              <tr><td>Total Sales (${fmtMoney(pnlSum.total_sales || 0)}) &minus; COGS (${fmtMoney(pnlSum.cogs || 0)}) = Gross Profit</td><td class="num">${fmtMoney(pnlSum.gross_profit || 0)}</td></tr>
              <tr><td>Less: Total Operating Expenses</td><td class="num text-red">(${fmtMoney(pnlSum.total_expenses || 0)})</td></tr>
              <tr class="stmt-total-row"><td>TOTAL OWNER'S EQUITY</td><td class="num">${fmtMoney(eq.total_equity)}</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

// ===========================================================================
// 11. BACKUP, TRANSFERABLE DATA & SETTINGS
// ===========================================================================
async function renderSettingsPage() {
  setHeader("Backup & Settings", "");
  const s = await api("/api/settings");
  App.settings = s;

  document.getElementById("pageContent").innerHTML = `
    <div class="grid-2">
      <div class="card">
        <div class="card-header"><span class="card-title">Company Profile &amp; Letterhead</span></div>
        <div class="card-body">
          <form onsubmit="saveSettingsForm(event)">
            <div class="form-group" style="margin-bottom:10px;"><label>Company Name</label><input type="text" id="stName" value="${esc(s.company_name)}" required /></div>
            <div class="form-group" style="margin-bottom:10px;"><label>Subtitle / Tagline</label><input type="text" id="stSub" value="${esc(s.company_subtitle)}" /></div>
            <div class="form-grid">
              <div class="form-group"><label>Phone</label><input type="text" id="stPhone" value="${esc(s.company_phone)}" /></div>
              <div class="form-group"><label>Currency Symbol</label><input type="text" id="stCurr" value="${esc(s.currency)}" /></div>
            </div>
            <div class="form-group" style="margin-top:10px;"><label>Market / Office Address</label><input type="text" id="stAddr" value="${esc(s.company_address)}" /></div>
            <div class="form-group" style="margin-top:10px;"><label>Proprietor / Owner Name</label><input type="text" id="stOwner" value="${esc(s.owner_name)}" /></div>
            <div class="form-actions">
              <button type="submit" class="btn btn-primary">Save Settings</button>
            </div>
          </form>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><span class="card-title">Portable Transfer, Backup &amp; Restore</span></div>
        <div class="card-body">
          <p style="margin-bottom:12px;">HK Traders stores all your accounts, deals, ledgers, and inventory in a single portable database file right beside the application:</p>
          <div style="background:#f1f5f9;padding:10px 12px;border-radius:8px;font-family:Consolas,monospace;font-size:12px;word-break:break-all;margin-bottom:14px;">
            ${esc(s.db_path)}
          </div>
          <p class="text-muted" style="font-size:12.5px;margin-bottom:14px;">
            To transfer this software to another computer, simply copy the entire <b>HK_Traders_Portable</b> folder (including <b>HK_Traders.exe</b> and <b>HK_Traders_Data.db</b>) via USB or Cloud.
          </p>

          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:18px;">
            <a class="btn btn-success" href="/api/backup/download">&#8681; Download Backup (.db)</a>
            <label class="btn btn-outline" style="cursor:pointer;">
              &#8679; Restore From Backup (.db)
              <input type="file" accept=".db" style="display:none;" onchange="restoreBackupFile(this)" />
            </label>
          </div>

          <hr style="border:none;border-top:1px solid var(--border);margin:16px 0;" />
          <div style="display:flex;gap:10px;flex-wrap:wrap;">
            <button class="btn btn-gold btn-sm" onclick="loadDemoData()">Load Sample Demo Data</button>
            <button class="btn btn-danger btn-sm" onclick="clearDatabase()">Reset / Clear All Transactions</button>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><span class="card-title">&#128274; Opening Password &amp; Security</span></div>
        <div class="card-body">
          <form onsubmit="savePasswordSettings(event)">
            <div class="form-group" style="margin-bottom:10px;">
              <label style="display:flex;align-items:center;gap:8px;cursor:pointer;">
                <input type="checkbox" id="secEnabled" ${s.password_enabled !== "0" ? "checked" : ""} style="width:16px;height:16px;" />
                <span>Require Password when opening HK Traders</span>
              </label>
            </div>
            <div class="form-group" style="margin-bottom:12px;">
              <label>New Opening Password (leave blank to keep current)</label>
              <input type="password" id="secNewPwd" placeholder="Default is 1234" />
            </div>
            <div style="display:flex;gap:10px;">
              <button type="submit" class="btn btn-primary">Save Password Settings</button>
              <button type="button" class="btn btn-outline" onclick="lockApplication()">&#128274; Lock Now</button>
            </div>
          </form>
        </div>
      </div>
    </div>
  `;
}

async function savePasswordSettings(e) {
  e.preventDefault();
  const enabled = document.getElementById("secEnabled").checked;
  const newPwd = document.getElementById("secNewPwd").value;
  await api("/api/auth/change-password", {
    method: "POST",
    body: { password_enabled: enabled, new_password: newPwd },
  });
  document.getElementById("secNewPwd").value = "";
  showToast("Password settings updated");
}

async function saveSettingsForm(e) {
  e.preventDefault();
  const payload = {
    company_name: document.getElementById("stName").value,
    company_subtitle: document.getElementById("stSub").value,
    company_phone: document.getElementById("stPhone").value,
    currency: document.getElementById("stCurr").value,
    company_address: document.getElementById("stAddr").value,
    owner_name: document.getElementById("stOwner").value,
  };
  await api("/api/settings", { method: "PUT", body: payload });
  App.settings = { ...App.settings, ...payload };
  applyCompanyBranding();
  showToast("Company settings saved");
}

async function restoreBackupFile(input) {
  if (!input.files || !input.files[0]) return;
  if (!confirm("Restoring a backup will replace all current data. Continue?")) {
    input.value = "";
    return;
  }
  const fd = new FormData();
  fd.append("file", input.files[0]);
  await api("/api/backup/restore", { method: "POST", body: fd });
  await refreshPartiesCache();
  showToast("Database backup restored successfully!");
  navigate("dashboard");
}

async function clearDatabase() {
  if (!confirm("WARNING: This will permanently delete all deals, ledgers, expenses, capital, and dasti records. Download a backup first if needed. Continue?")) return;
  await api("/api/demo/clear", { method: "POST" });
  await refreshPartiesCache();
  showToast("All transactions cleared");
  navigate("dashboard");
}


// ===========================================================================
// 12. CASH IN HAND & BANK ACCOUNTS
// ===========================================================================
const CashBankState = { selectedId: null, accounts: [] };

async function renderCashBankPage() {
  setHeader(
    "Cash in Hand & Bank Accounts",
    `
      <button class="btn btn-gold" onclick="openBankAccountModal()">+ Add Bank Account</button>
      <button class="btn btn-primary" onclick="openTransferModal()">&#8644; Cash / Bank Transfer</button>
      <button class="btn btn-outline" onclick="openExcelImportModal('cash_bank', 'Cash & Bank Accounts')">&#8679; Import Excel</button>
      <a class="btn btn-outline" href="/api/export/excel/cash_bank" target="_blank">&#8681; Export Excel</a>
      <button class="btn btn-outline" onclick="printReport('Cash & Bank Accounts Summary')">Print</button>
    `
  );

  const data = await api("/api/cash-bank");
  CashBankState.accounts = data.accounts || [];

  document.getElementById("pageContent").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card green">
        <div class="kpi-label">Cash in Hand</div>
        <div class="kpi-value text-green">${fmtMoney(data.cash)}</div>
      </div>
      <div class="kpi-card blue">
        <div class="kpi-label">Total Bank Balance</div>
        <div class="kpi-value">${fmtMoney(data.bank)}</div>
      </div>
      <div class="kpi-card gold">
        <div class="kpi-label">Total Liquid (Cash + Bank)</div>
        <div class="kpi-value">${fmtMoney(data.total_liquid)}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-header"><span class="card-title">All Cash &amp; Bank Accounts</span></div>
      <div class="card-body" style="padding:0;">
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Account Name</th>
                <th>Type</th>
                <th>Account # / Branch</th>
                <th class="num">Opening Balance</th>
                <th class="num">Total In (Dr)</th>
                <th class="num">Total Out (Cr)</th>
                <th class="num">Current Balance</th>
                <th class="center no-print">Actions</th>
              </tr>
            </thead>
            <tbody>
              ${CashBankState.accounts
                .map(
                  (a) => `
                <tr>
                  <td class="fw-bold"><a href="javascript:void(0)" onclick="viewCashBankLedger(${a.id})" style="color:#0f2744;text-decoration:underline;">${esc(a.name)}</a></td>
                  <td><span class="badge ${a.account_type === "CASH" ? "badge-mend" : "badge-blue"}">${esc(a.account_type)}</span></td>
                  <td>${esc(a.account_no || "-")}${a.branch ? " / " + esc(a.branch) : ""}</td>
                  <td class="num">${fmtMoney(a.opening_balance)}</td>
                  <td class="num text-green">${fmtMoney(a.total_in)}</td>
                  <td class="num text-red">${fmtMoney(a.total_out)}</td>
                  <td class="num fw-bold ${a.current_balance >= 0 ? "text-green" : "text-red"}">${fmtMoney(a.current_balance)}</td>
                  <td class="center no-print" style="white-space:nowrap;">
                    <button class="btn btn-primary btn-sm" onclick="viewCashBankLedger(${a.id})">Statement</button>
                    <button class="btn-icon" onclick='openBankAccountModal(${JSON.stringify(a).replace(/'/g, "&#39;")})'>&#9998;</button>
                    ${a.account_type !== "CASH" ? `<button class="btn-icon del" onclick="deleteBankAccount(${a.id})">&#10005;</button>` : ""}
                  </td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    </div>
    <div id="cashBankStatementArea"></div>
  `;

  if (CashBankState.selectedId) {
    await viewCashBankLedger(CashBankState.selectedId);
  }
}

async function viewCashBankLedger(accId) {
  CashBankState.selectedId = accId;
  const start = document.getElementById("cbStart")?.value || "";
  const end = document.getElementById("cbEnd")?.value || "";
  const params = new URLSearchParams();
  if (start) params.set("start_date", start);
  if (end) params.set("end_date", end);

  const data = await api(`/api/cash-bank/${accId}/ledger?${params.toString()}`);
  const area = document.getElementById("cashBankStatementArea");
  if (!area) return;

  area.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <span class="card-title">Account Statement: ${esc(data.account.name)}</span>
          <div class="text-muted" style="font-size:12px;">${esc(data.account.account_no || "")} ${esc(data.account.branch || "")}</div>
        </div>
        <div class="no-print" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          <input type="date" id="cbStart" value="${esc(start)}" />
          <input type="date" id="cbEnd" value="${esc(end)}" />
          <button class="btn btn-primary btn-sm" onclick="viewCashBankLedger(${accId})">Filter</button>
          <a class="btn btn-outline btn-sm" href="/api/export/excel/cashbank_${accId}" target="_blank">Export Excel</a>
          <button class="btn btn-outline btn-sm" onclick="printReport('Statement: ${esc(data.account.name)}')">Print</button>
        </div>
      </div>
      <div class="card-body">
        <div class="filter-bar" style="justify-content:space-between;background:#f8fafc;padding:10px 14px;border-radius:8px;">
          <div><b>Opening:</b> ${fmtMoney(data.opening_balance)}</div>
          <div><b>Total In (Dr):</b> <span class="text-green">${fmtMoney(data.total_debit)}</span></div>
          <div><b>Total Out (Cr):</b> <span class="text-red">${fmtMoney(data.total_credit)}</span></div>
          <div><b>Closing Balance:</b> <span class="fw-bold">${fmtMoney(data.closing_balance)}</span></div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Ref #</th>
                <th>Type</th>
                <th>Description</th>
                <th class="num">In (Dr)</th>
                <th class="num">Out (Cr)</th>
                <th class="num">Balance</th>
              </tr>
            </thead>
            <tbody>
              ${
                data.entries.length
                  ? data.entries
                      .map(
                        (e) => `
                <tr>
                  <td>${esc(e.date)}</td>
                  <td class="fw-bold">${esc(e.ref_no)}</td>
                  <td>${esc(e.type)}</td>
                  <td>${esc(e.description || "-")}</td>
                  <td class="num text-green">${e.debit ? fmtMoney(e.debit) : "-"}</td>
                  <td class="num text-red">${e.credit ? fmtMoney(e.credit) : "-"}</td>
                  <td class="num fw-bold">${fmtMoney(e.running_balance)}</td>
                </tr>`
                      )
                      .join("")
                  : `<tr><td colspan="7" class="empty-state">No transactions in this account yet.</td></tr>`
              }
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

function openBankAccountModal(existing = null) {
  const a = existing || { name: "", account_type: "BANK", account_no: "", branch: "", opening_balance: 0, notes: "" };
  const isCash = a.account_type === "CASH";
  openModal(
    existing ? `Edit Account — ${a.name}` : "Add Bank Account",
    `
    <form onsubmit="saveBankAccountForm(event, ${existing ? a.id : "null"})">
      <div class="form-grid">
        <div class="form-group">
          <label>Account Name *</label>
          <input type="text" id="cbName" value="${esc(a.name)}" ${isCash ? "readonly" : ""} required placeholder="e.g. Meezan Bank / HBL / JazzCash" />
        </div>
        <div class="form-group">
          <label>Opening Balance *</label>
          <input type="number" step="0.01" id="cbOpBal" value="${a.opening_balance}" required />
        </div>
        <div class="form-group"><label>Account Number</label><input type="text" id="cbAccNo" value="${esc(a.account_no)}" ${isCash ? "disabled" : ""} /></div>
        <div class="form-group"><label>Branch / City</label><input type="text" id="cbBranch" value="${esc(a.branch)}" ${isCash ? "disabled" : ""} /></div>
        <div class="form-group span-2"><label>Notes</label><input type="text" id="cbNotes" value="${esc(a.notes)}" /></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">${existing ? "Update Account" : "Save Bank Account"}</button>
      </div>
    </form>
  `,
    "600px"
  );
}

async function saveBankAccountForm(e, id) {
  e.preventDefault();
  const payload = {
    name: document.getElementById("cbName").value,
    account_type: "BANK",
    opening_balance: document.getElementById("cbOpBal").value,
    account_no: document.getElementById("cbAccNo").value,
    branch: document.getElementById("cbBranch").value,
    notes: document.getElementById("cbNotes").value,
  };
  if (id) await api(`/api/cash-bank/${id}`, { method: "PUT", body: payload });
  else await api("/api/cash-bank", { method: "POST", body: payload });
  showToast("Account saved");
  closeModal();
  renderCashBankPage();
}

async function deleteBankAccount(id) {
  if (!confirm("Delete this Bank Account?")) return;
  await api(`/api/cash-bank/${id}`, { method: "DELETE" });
  showToast("Bank account deleted");
  if (CashBankState.selectedId === id) CashBankState.selectedId = null;
  renderCashBankPage();
}

async function openTransferModal() {
  const data = await api("/api/cash-bank");
  const accs = data.accounts || [];
  openModal(
    "Cash / Bank Account Transfer",
    `
    <form onsubmit="saveTransferForm(event)">
      <div class="form-grid">
        <div class="form-group"><label>Date *</label><input type="date" id="trDate" value="${todayISO()}" required /></div>
        <div class="form-group"><label>Amount *</label><input type="number" step="0.01" min="1" id="trAmt" required /></div>
        <div class="form-group">
          <label>From Account (Credit / Out) *</label>
          <select id="trFrom" required>
            ${accs.map((a) => `<option value="${a.id}">${esc(a.name)} (${fmtMoney(a.current_balance)})</option>`).join("")}
          </select>
        </div>
        <div class="form-group">
          <label>To Account (Debit / In) *</label>
          <select id="trTo" required>
            ${accs.map((a, idx) => `<option value="${a.id}" ${idx === 1 ? "selected" : ""}>${esc(a.name)} (${fmtMoney(a.current_balance)})</option>`).join("")}
          </select>
        </div>
        <div class="form-group span-2"><label>Notes / Slip #</label><input type="text" id="trNotes" placeholder="e.g. Cash deposited into Meezan Bank" /></div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Record Transfer</button>
      </div>
    </form>
  `,
    "600px"
  );
}

async function saveTransferForm(e) {
  e.preventDefault();
  const res = await api("/api/cash-bank/transfer", {
    method: "POST",
    body: {
      tx_date: document.getElementById("trDate").value,
      amount: document.getElementById("trAmt").value,
      from_account_id: document.getElementById("trFrom").value,
      to_account_id: document.getElementById("trTo").value,
      notes: document.getElementById("trNotes").value,
    },
  });
  showToast(`Transfer recorded (${res.voucher_no})`);
  closeModal();
  renderCashBankPage();
}

// ===========================================================================
// 13. JOURNAL ENTRY (ROZNAMCHA / MANUAL ROKAD)
// ===========================================================================
const JournalState = { start_date: "", end_date: "", search: "", cashBank: [], dasti: [] };

async function renderJournalPage() {
  setHeader(
    "Journal Entry (Roznamcha / Rokad)",
    `
      <button class="btn btn-gold" onclick="openJournalModal()">+ New Journal Entry</button>
      <button class="btn btn-outline" onclick="openExcelImportModal('journal', 'Journal Entries')">&#8679; Import Excel</button>
      <a class="btn btn-outline" href="/api/export/excel/journal" target="_blank">&#8681; Export Excel</a>
      <button class="btn btn-outline" onclick="printReport('Journal Entries (Roznamcha)')">Print</button>
    `
  );

  const params = new URLSearchParams();
  if (JournalState.start_date) params.set("start_date", JournalState.start_date);
  if (JournalState.end_date) params.set("end_date", JournalState.end_date);
  if (JournalState.search) params.set("search", JournalState.search);

  const data = await api(`/api/journal?${params.toString()}`);
  const entries = data.entries || [];
  const s = data.summary;

  document.getElementById("pageContent").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Total Journal Vouchers</div>
        <div class="kpi-value">${s.count}</div>
      </div>
      <div class="kpi-card green">
        <div class="kpi-label">Total Debit (Dr)</div>
        <div class="kpi-value">${fmtMoney(s.total_debit)}</div>
      </div>
      <div class="kpi-card blue">
        <div class="kpi-label">Total Credit (Cr)</div>
        <div class="kpi-value">${fmtMoney(s.total_credit)}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-body">
        <div class="filter-bar no-print">
          <input type="text" id="jvSearch" placeholder="Search voucher, party, bank, expense..." value="${esc(JournalState.search)}" style="min-width:240px;" />
          <input type="date" id="jvStart" value="${esc(JournalState.start_date)}" />
          <input type="date" id="jvEnd" value="${esc(JournalState.end_date)}" />
          <button class="btn btn-primary btn-sm" onclick="JournalState.search=document.getElementById('jvSearch').value.trim();JournalState.start_date=document.getElementById('jvStart').value;JournalState.end_date=document.getElementById('jvEnd').value;renderJournalPage()">Filter</button>
          <button class="btn btn-outline btn-sm" onclick="JournalState.search='';JournalState.start_date='';JournalState.end_date='';renderJournalPage()">Reset</button>
        </div>

        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Voucher #</th>
                <th>Date</th>
                <th>Category</th>
                <th>Account / Party</th>
                <th>Description / Narration</th>
                <th class="num">Debit (Dr)</th>
                <th class="num">Credit (Cr)</th>
                <th class="center no-print">Del</th>
              </tr>
            </thead>
            <tbody>
              ${
                entries.length
                  ? entries
                      .map((e) =>
                        e.lines
                          .map(
                            (l, idx) => `
                  <tr style="${idx === 0 ? "border-top:2px solid #cbd5e1;" : ""}">
                    <td class="fw-bold">${idx === 0 ? esc(e.voucher_no) : ""}</td>
                    <td>${idx === 0 ? esc(e.entry_date) : ""}</td>
                    <td><span class="badge badge-gray">${esc(l.account_category)}</span></td>
                    <td class="fw-bold">${esc(l.account_name)}</td>
                    <td>${esc(l.description || (idx === 0 ? e.narration : "") || "-")}</td>
                    <td class="num text-green">${l.debit ? fmtMoney(l.debit) : "-"}</td>
                    <td class="num text-amber">${l.credit ? fmtMoney(l.credit) : "-"}</td>
                    <td class="center no-print">
                      ${idx === 0 ? `<button class="btn-icon del" onclick="deleteJournalEntry(${e.id})">&#10005;</button>` : ""}
                    </td>
                  </tr>`
                          )
                          .join("")
                      )
                      .join("")
                  : `<tr><td colspan="8" class="empty-state">No Journal Entries yet. Click "+ New Journal Entry" to record your daily Roznamcha / Rokad.</td></tr>`
              }
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

let JvModalLines = [];

async function openJournalModal() {
  const [cbRes, dastiRes] = await Promise.all([api("/api/cash-bank"), api("/api/dasti"), refreshPartiesCache()]);
  JournalState.cashBank = cbRes.accounts || [];
  JournalState.dasti = dastiRes.parties || [];

  const cashAcc = JournalState.cashBank.find((a) => a.account_type === "CASH") || JournalState.cashBank[0];
  const firstParty = App.parties[0];

  JvModalLines = [
    {
      account_category: "PARTY",
      account_id: firstParty ? firstParty.id : null,
      account_name: firstParty ? firstParty.name : "",
      description: "",
      debit: 0,
      credit: 0,
    },
    {
      account_category: "CASH_BANK",
      account_id: cashAcc ? cashAcc.id : null,
      account_name: cashAcc ? cashAcc.name : "Cash in Hand",
      description: "",
      debit: 0,
      credit: 0,
    },
  ];

  openModal(
    "New Journal Entry (Manual Rokad / Roznamcha)",
    `
    <form onsubmit="saveJournalEntry(event)">
      <div class="form-grid" style="margin-bottom:12px;">
        <div class="form-group"><label>Date *</label><input type="date" id="jvfDate" value="${todayISO()}" required /></div>
        <div class="form-group"><label>Voucher Narration / Remarks</label><input type="text" id="jvfNarr" placeholder="e.g. Daily Rokad / Payments & Receipts" /></div>
      </div>

      <div class="table-wrap" style="border:1px solid var(--border);border-radius:8px;">
        <table>
          <thead>
            <tr>
              <th style="width:170px;">Account Type</th>
              <th style="width:220px;">Account / Party Name</th>
              <th>Line Note</th>
              <th style="width:120px;">Debit (Dr)</th>
              <th style="width:120px;">Credit (Cr)</th>
              <th style="width:40px;"></th>
            </tr>
          </thead>
          <tbody id="jvLinesBody"></tbody>
        </table>
      </div>

      <div style="display:flex;align-items:center;justify-content:space-between;margin-top:12px;flex-wrap:wrap;gap:10px;">
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <button type="button" class="btn btn-outline btn-sm" onclick="addJvLine()">+ Add Row</button>
          <button type="button" class="btn btn-outline btn-sm" onclick="addMultipleJvLines(5)">+ Add 5 Rows</button>
          <button type="button" class="btn btn-gold btn-sm" onclick="autoBalanceJvWithCash()">&#9889; Auto-Balance with Cash in Hand</button>
        </div>
        <div id="jvTotalsBox" style="font-size:13.5px;font-weight:700;"></div>
      </div>

      <div class="calc-rule-note">
        <b>Tip:</b> Select <b>Supplier / Buyer / Contractor</b> to post directly to their Ledger (Debit = Paid/Receivable, Credit = Received/Payable), <b>Expense</b> for Daily Expenses, or <b>Cash / Bank</b> for Cash in Hand &amp; Bank Accounts.
      </div>

      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">Save Journal Entry</button>
      </div>
    </form>
  `,
    "940px"
  );

  renderJvLinesTable();
}

function getAccountOptionsForCategory(cat, selectedId, selectedName) {
  if (cat === "CASH_BANK") {
    return JournalState.cashBank
      .map((a) => {
        const detail = [a.account_no, a.branch].filter(Boolean).join(" / ");
        const label = detail
          ? `${a.name} [${detail}] (${fmtMoney(a.current_balance)})`
          : `${a.name} (${a.account_type} | ${fmtMoney(a.current_balance)})`;
        return `<option value="${a.id}" data-name="${esc(a.name)}" ${a.id == selectedId ? "selected" : ""}>${esc(label)}</option>`;
      })
      .join("");
  }
  if (cat === "PARTY") {
    return App.parties
      .map((p) => `<option value="${p.id}" data-name="${esc(p.name)}" ${p.id == selectedId ? "selected" : ""}>${esc(p.name)} (${p.party_type})</option>`)
      .join("");
  }
  if (cat === "DASTI") {
    return JournalState.dasti
      .map((d) => `<option value="${d.id}" data-name="${esc(d.name)}" ${d.id == selectedId ? "selected" : ""}>${esc(d.name)}</option>`)
      .join("");
  }
  if (cat === "EXPENSE") {
    return EXPENSE_CATEGORIES.map(
      (c) => `<option value="" data-name="${esc(c)}" ${c === selectedName ? "selected" : ""}>${esc(c)}</option>`
    ).join("");
  }
  return `<option value="" data-name="Owner Capital Account" selected>Owner Capital Account</option>`;
}

function renderJvLinesTable() {
  const tbody = document.getElementById("jvLinesBody");
  if (!tbody) return;
  tbody.innerHTML = JvModalLines.map(
    (l, i) => `
    <tr>
      <td>
        <select onchange="onJvCatChange(${i}, this.value)" style="width:100%;">
          <option value="PARTY" ${l.account_category === "PARTY" ? "selected" : ""}>Supplier / Buyer / Contractor</option>
          <option value="CASH_BANK" ${l.account_category === "CASH_BANK" ? "selected" : ""}>Cash / Bank Account</option>
          <option value="EXPENSE" ${l.account_category === "EXPENSE" ? "selected" : ""}>Expense Account</option>
          <option value="DASTI" ${l.account_category === "DASTI" ? "selected" : ""}>Dasti Person</option>
          <option value="CAPITAL" ${l.account_category === "CAPITAL" ? "selected" : ""}>Capital Account</option>
        </select>
      </td>
      <td>
        <select id="jvAccSel_${i}" onchange="onJvAccChange(${i}, this)" style="width:100%;">
          ${getAccountOptionsForCategory(l.account_category, l.account_id, l.account_name)}
        </select>
      </td>
      <td><input type="text" value="${esc(l.description)}" oninput="JvModalLines[${i}].description=this.value" placeholder="Note" style="width:100%;" /></td>
      <td><input type="number" step="0.01" min="0" value="${l.debit || ""}" placeholder="0.00" oninput="JvModalLines[${i}].debit=parseFloat(this.value||0);updateJvTotals()" style="width:100%;text-align:right;" /></td>
      <td><input type="number" step="0.01" min="0" value="${l.credit || ""}" placeholder="0.00" oninput="JvModalLines[${i}].credit=parseFloat(this.value||0);updateJvTotals()" style="width:100%;text-align:right;" /></td>
      <td class="center"><button type="button" class="btn-icon del" onclick="removeJvLine(${i})">&#10005;</button></td>
    </tr>
  `
  ).join("");

  // Sync initial selected option name
  JvModalLines.forEach((l, i) => {
    const sel = document.getElementById(`jvAccSel_${i}`);
    if (sel && sel.options[sel.selectedIndex]) {
      l.account_id = sel.value ? parseInt(sel.value, 10) : null;
      l.account_name = sel.options[sel.selectedIndex].dataset.name || sel.options[sel.selectedIndex].text;
    }
  });
  updateJvTotals();
}

function onJvCatChange(idx, newCat) {
  JvModalLines[idx].account_category = newCat;
  JvModalLines[idx].account_id = null;
  JvModalLines[idx].account_name = "";
  renderJvLinesTable();
}

function onJvAccChange(idx, sel) {
  const opt = sel.options[sel.selectedIndex];
  JvModalLines[idx].account_id = sel.value ? parseInt(sel.value, 10) : null;
  JvModalLines[idx].account_name = opt ? opt.dataset.name || opt.text : "";
}

function addJvLine() {
  const cashAcc = JournalState.cashBank.find((a) => a.account_type === "CASH") || JournalState.cashBank[0];
  JvModalLines.push({
    account_category: "CASH_BANK",
    account_id: cashAcc ? cashAcc.id : null,
    account_name: cashAcc ? cashAcc.name : "Cash in Hand",
    description: "",
    debit: 0,
    credit: 0,
  });
  renderJvLinesTable();
}

function addMultipleJvLines(count) {
  const banks = JournalState.cashBank.filter((a) => a.account_type === "BANK");
  for (let i = 0; i < count; i++) {
    const acc = banks[i % Math.max(1, banks.length)] || JournalState.cashBank[0];
    JvModalLines.push({
      account_category: "CASH_BANK",
      account_id: acc ? acc.id : null,
      account_name: acc ? acc.name : "Cash in Hand",
      description: "",
      debit: 0,
      credit: 0,
    });
  }
  renderJvLinesTable();
}

function removeJvLine(idx) {
  if (JvModalLines.length <= 2) {
    showToast("At least 2 lines are required", "error");
    return;
  }
  JvModalLines.splice(idx, 1);
  renderJvLinesTable();
}

function autoBalanceJvWithCash() {
  const dr = JvModalLines.reduce((a, b) => a + Number(b.debit || 0), 0);
  const cr = JvModalLines.reduce((a, b) => a + Number(b.credit || 0), 0);
  const diff = Math.round((dr - cr) * 100) / 100;
  if (Math.abs(diff) < 0.01) {
    showToast("Already balanced!");
    return;
  }
  const cashAcc = JournalState.cashBank.find((a) => a.account_type === "CASH") || JournalState.cashBank[0];
  JvModalLines.push({
    account_category: "CASH_BANK",
    account_id: cashAcc ? cashAcc.id : null,
    account_name: cashAcc ? cashAcc.name : "Cash in Hand",
    description: "Auto-balanced Cash",
    debit: diff < 0 ? Math.abs(diff) : 0,
    credit: diff > 0 ? diff : 0,
  });
  renderJvLinesTable();
}

function updateJvTotals() {
  const dr = JvModalLines.reduce((a, b) => a + Number(b.debit || 0), 0);
  const cr = JvModalLines.reduce((a, b) => a + Number(b.credit || 0), 0);
  const diff = Math.round((dr - cr) * 100) / 100;
  const box = document.getElementById("jvTotalsBox");
  if (!box) return;
  const balanced = dr > 0 && Math.abs(diff) < 0.01;
  box.innerHTML = `
    Dr: <span class="text-green">${fmtMoney(dr)}</span> &nbsp;|&nbsp;
    Cr: <span class="text-amber">${fmtMoney(cr)}</span> &nbsp;|&nbsp;
    ${balanced ? `<span class="badge badge-mend">&#10003; Balanced</span>` : `<span class="badge badge-red">Diff: ${fmtMoney(Math.abs(diff))}</span>`}
  `;
}

async function saveJournalEntry(e) {
  e.preventDefault();
  const res = await api("/api/journal", {
    method: "POST",
    body: {
      entry_date: document.getElementById("jvfDate").value,
      narration: document.getElementById("jvfNarr").value,
      lines: JvModalLines,
    },
  });
  showToast(`Journal Entry ${res.voucher_no} saved!`);
  closeModal();
  renderJournalPage();
}

async function deleteJournalEntry(id) {
  if (!confirm("Delete this Journal Entry?")) return;
  await api(`/api/journal/${id}`, { method: "DELETE" });
  showToast("Journal Entry deleted");
  renderJournalPage();
}


// ===========================================================================
// 14. EXCEL IMPORT MODAL (FOR ALL RELEVANT HEADS)
// ===========================================================================
function openExcelImportModal(head, title) {
  openModal(
    `Import Excel — ${title}`,
    `
    <form onsubmit="submitExcelImport(event, '${head}')">
      <p style="margin-bottom:12px;color:#334155;">
        Upload an Excel (<b>.xlsx</b>) file to import records directly into <b>${esc(title)}</b>. You can also export an existing sheet, edit it in Excel, and re-import it.
      </p>
      <div style="margin-bottom:16px;">
        <a class="btn btn-outline btn-sm" href="/api/export/excel/template_${head}" target="_blank">
          &#8681; Download Sample Excel Template (.xlsx)
        </a>
      </div>
      <div class="form-group" style="margin-bottom:14px;">
        <label>Select Excel File (.xlsx) *</label>
        <input type="file" id="impExcelFile" accept=".xlsx" required />
      </div>
      <div id="impExcelResult" style="font-size:13px;margin-bottom:10px;"></div>
      <div class="form-actions">
        <button type="button" class="btn btn-outline" onclick="closeModal()">Cancel</button>
        <button type="submit" class="btn btn-primary">&#8679; Upload &amp; Import</button>
      </div>
    </form>
  `,
    "560px"
  );
}

async function submitExcelImport(e, head) {
  e.preventDefault();
  const inp = document.getElementById("impExcelFile");
  if (!inp.files || !inp.files[0]) return;
  const fd = new FormData();
  fd.append("file", inp.files[0]);
  const res = await api(`/api/import/excel/${head}`, { method: "POST", body: fd });
  await refreshPartiesCache();
  showToast(`Imported ${res.imported} record(s) into ${head}!`);
  if (res.errors && res.errors.length) {
    document.getElementById("impExcelResult").innerHTML = `<div class="text-amber">Imported: ${res.imported}. Warnings: ${esc(res.errors.join("; "))}</div>`;
  } else {
    closeModal();
    navigate(App.currentPage);
  }
}
