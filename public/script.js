const paths = {
  companies: '/data/clean/dim_company.csv',
  scores: '/data/clean/fact_ml_scores.csv',
  analysis: '/data/clean/fact_analysis.csv',
  profitLoss: '/data/clean/fact_profit_loss.csv',
  balanceSheet: '/data/clean/fact_balance_sheet.csv',
  cashFlow: '/data/clean/fact_cash_flow.csv',
  prosCons: '/data/clean/fact_pros_cons.csv',
  documents: '/data/clean/fact_documents.csv'
};

const state = {
  rows: [],
  filtered: [],
  selectedSymbol: ''
};

const $ = (id) => document.getElementById(id);
const numeric = (value) => {
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
};
const fmt = (value, suffix = '') => {
  const number = numeric(value);
  return number === null ? '-' : `${number.toLocaleString('en-IN', { maximumFractionDigits: 1 })}${suffix}`;
};
const fmtMoney = (value) => {
  const number = numeric(value);
  if (number === null) return '-';
  if (Math.abs(number) >= 100000) return `${(number / 100000).toLocaleString('en-IN', { maximumFractionDigits: 1 })}L Cr`;
  if (Math.abs(number) >= 1000) return `${(number / 1000).toLocaleString('en-IN', { maximumFractionDigits: 1 })}K Cr`;
  return `${number.toLocaleString('en-IN', { maximumFractionDigits: 0 })} Cr`;
};
const escapeHtml = (value = '') =>
  String(value).replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' }[char]));

function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = '';
  let quoted = false;

  for (let index = 0; index < text.length; index += 1) {
    const char = text[index];
    const next = text[index + 1];
    if (char === '"' && quoted && next === '"') {
      cell += '"';
      index += 1;
    } else if (char === '"') {
      quoted = !quoted;
    } else if (char === ',' && !quoted) {
      row.push(cell);
      cell = '';
    } else if ((char === '\n' || char === '\r') && !quoted) {
      if (cell || row.length) rows.push([...row, cell]);
      row = [];
      cell = '';
      if (char === '\r' && next === '\n') index += 1;
    } else {
      cell += char;
    }
  }
  if (cell || row.length) rows.push([...row, cell]);
  const headers = rows.shift() || [];
  return rows.map((cells) => Object.fromEntries(headers.map((header, index) => [header, cells[index] || ''])));
}

async function loadCsv(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`Failed to load ${path}`);
  return parseCsv(await response.text());
}

function groupBy(rows, key) {
  return rows.reduce((map, row) => {
    const value = row[key] || 'Unknown';
    map.set(value, [...(map.get(value) || []), row]);
    return map;
  }, new Map());
}

function latestBySymbol(rows) {
  const map = new Map();
  rows.forEach((row) => {
    const existing = map.get(row.symbol);
    if (!existing || Number(row.year_id || 0) > Number(existing.year_id || 0)) map.set(row.symbol, row);
  });
  return map;
}

function rowsBySymbol(rows) {
  const map = new Map();
  rows.forEach((row) => {
    map.set(row.symbol, [...(map.get(row.symbol) || []), row]);
  });
  return map;
}

function renderFilters() {
  const sectors = [...new Set(state.rows.map((row) => row.sector_name).filter(Boolean))].sort();
  const labels = ['EXCELLENT', 'GOOD', 'AVERAGE', 'WEAK', 'POOR'].filter((label) => state.rows.some((row) => row.health_label === label));
  $('sectorFilter').innerHTML = `<option value="">All sectors</option>${sectors.map((sector) => `<option value="${escapeHtml(sector)}">${escapeHtml(sector)}</option>`).join('')}`;
  $('healthFilter').innerHTML = `<option value="">All health labels</option>${labels.map((label) => `<option value="${label}">${label}</option>`).join('')}`;
}

function applyFilters() {
  const search = $('search').value.trim().toLowerCase();
  const sector = $('sectorFilter').value;
  const health = $('healthFilter').value;
  const sortBy = $('sortBy').value;
  const direction = sortBy === 'debt_to_equity' ? 1 : -1;

  state.filtered = state.rows
    .filter((row) => !sector || row.sector_name === sector)
    .filter((row) => !health || row.health_label === health)
    .filter((row) => !search || `${row.symbol} ${row.company_name}`.toLowerCase().includes(search))
    .sort((left, right) => (Number(left[sortBy] || 0) - Number(right[sortBy] || 0)) * direction);

  render();
}

function median(values) {
  const clean = values.map(numeric).filter((value) => value !== null).sort((a, b) => a - b);
  if (!clean.length) return null;
  const mid = Math.floor(clean.length / 2);
  return clean.length % 2 ? clean[mid] : (clean[mid - 1] + clean[mid]) / 2;
}

function renderMetrics() {
  const rows = state.filtered;
  const avg = rows.reduce((sum, row) => sum + Number(row.overall_score || 0), 0) / (rows.length || 1);
  const sales = rows.reduce((sum, row) => sum + Number(row.sales || 0), 0);
  const sectorScores = [...groupBy(rows, 'sector_name')]
    .map(([sector, items]) => ({ sector, score: items.reduce((sum, row) => sum + Number(row.overall_score || 0), 0) / items.length }))
    .sort((left, right) => right.score - left.score);

  $('companyCount').textContent = rows.length.toLocaleString('en-IN');
  $('avgScore').textContent = fmt(avg);
  $('totalSales').textContent = fmtMoney(sales);
  $('medianDebt').textContent = fmt(median(rows.map((row) => row.debt_to_equity)));
  $('bestSector').textContent = sectorScores[0]?.sector || '-';
  $('resultCount').textContent = `${rows.length.toLocaleString('en-IN')} companies`;
}

function healthClass(label) {
  return String(label || '').toLowerCase();
}

function renderRows() {
  $('companyRows').innerHTML = state.filtered
    .slice(0, 60)
    .map(
      (row) => `<tr data-symbol="${escapeHtml(row.symbol)}" class="${row.symbol === state.selectedSymbol ? 'selected' : ''}">
        <td><strong>${escapeHtml(row.symbol)}</strong></td>
        <td>${escapeHtml(row.company_name)}</td>
        <td>${escapeHtml(row.sector_name)}</td>
        <td>${fmt(row.overall_score)}</td>
        <td><span class="pill ${healthClass(row.health_label)}">${escapeHtml(row.health_label || '-')}</span></td>
        <td>${fmtMoney(row.sales)}</td>
        <td>${fmtMoney(row.net_profit)}</td>
        <td>${fmt(row.net_profit_margin_pct, '%')}</td>
      </tr>`
    )
    .join('');

  [...document.querySelectorAll('tbody tr')].forEach((row) => {
    row.addEventListener('click', () => showDetail(row.dataset.symbol));
  });
}

function renderBars(target, data, labelKey, valueKey, suffix = '') {
  const max = Math.max(...data.map((item) => Number(item[valueKey] || 0)), 1);
  $(target).innerHTML = data.length
    ? data
        .slice(0, 12)
        .map((item) => {
          const value = Number(item[valueKey] || 0);
          return `<div class="barRow">
            <span>${escapeHtml(item[labelKey])}</span>
            <div class="track"><div class="fill" style="width:${Math.max((value / max) * 100, 2)}%"></div></div>
            <strong>${fmt(value, suffix)}</strong>
          </div>`;
        })
        .join('')
    : '<p class="muted">No records match the current filters.</p>';
}

function renderCharts() {
  const sectorData = [...groupBy(state.filtered, 'sector_name')]
    .map(([sector, rows]) => ({ sector, score: rows.reduce((sum, row) => sum + Number(row.overall_score || 0), 0) / rows.length }))
    .sort((left, right) => right.score - left.score);
  const healthData = [...groupBy(state.filtered, 'health_label')]
    .map(([label, rows]) => ({ label, count: rows.length }))
    .sort((left, right) => right.count - left.count);

  renderBars('sectorBars', sectorData, 'sector', 'score');
  renderBars('healthBars', healthData, 'label', 'count');
}

function renderTrend(row) {
  const history = (row.plHistory || []).slice(-8);
  if (!history.length) {
    $('trend').innerHTML = '<p class="muted">No profit and loss history available.</p>';
    return;
  }
  const maxSales = Math.max(...history.map((item) => Math.abs(Number(item.sales || 0))), 1);
  $('trend').innerHTML = history
    .map((item) => {
      const width = Math.max((Math.abs(Number(item.sales || 0)) / maxSales) * 100, 2);
      return `<div class="trendRow">
        <span>${String(Math.trunc(Number(item.year_id || 0) / 10))}</span>
        <div class="track"><div class="fill sales" style="width:${width}%"></div></div>
        <strong>${fmtMoney(item.sales)}</strong>
        <em>${fmtMoney(item.net_profit)}</em>
      </div>`;
    })
    .join('');
}

function renderInsightList(items, isPro) {
  const filtered = items.filter((item) => String(item.is_pro).toLowerCase() === String(isPro));
  if (!filtered.length) return '<li>No curated insight available.</li>';
  return filtered.slice(0, 3).map((item) => `<li>${escapeHtml(item.text)}</li>`).join('');
}

function showDetail(symbol) {
  const row = state.rows.find((item) => item.symbol === symbol);
  if (!row) return;
  state.selectedSymbol = symbol;

  $('detailTitle').textContent = `${row.company_name} (${row.symbol})`;
  $('detailSubhead').textContent = `${row.sector_name || '-'} | ${row.sub_sector || '-'}`;
  $('detail').className = 'detail';
  $('detail').innerHTML = `
    <div class="detailGrid">
      <div><span>Overall score</span><strong>${fmt(row.overall_score)}</strong></div>
      <div><span>Health</span><strong>${escapeHtml(row.health_label || '-')}</strong></div>
      <div><span>Sales</span><strong>${fmtMoney(row.sales)}</strong></div>
      <div><span>Net profit</span><strong>${fmtMoney(row.net_profit)}</strong></div>
      <div><span>Profit margin</span><strong>${fmt(row.net_profit_margin_pct, '%')}</strong></div>
      <div><span>Debt/equity</span><strong>${fmt(row.debt_to_equity)}</strong></div>
      <div><span>Cash conversion</span><strong>${fmt(row.cash_conversion_ratio)}</strong></div>
      <div><span>ROCE / ROE</span><strong>${fmt(row.roce_percentage, '%')} / ${fmt(row.roe_percentage, '%')}</strong></div>
    </div>
    <p>${escapeHtml(row.about_company || 'No company summary available.')}</p>
    <div class="insights">
      <section><h3>Pros</h3><ul>${renderInsightList(row.insights || [], true)}</ul></section>
      <section><h3>Cons</h3><ul>${renderInsightList(row.insights || [], false)}</ul></section>
    </div>
    <div class="links">
      ${row.website ? `<a href="${escapeHtml(row.website)}" target="_blank" rel="noreferrer">Website</a>` : ''}
      ${row.nse_url ? `<a href="${escapeHtml(row.nse_url)}" target="_blank" rel="noreferrer">NSE</a>` : ''}
      ${row.bse_url ? `<a href="${escapeHtml(row.bse_url)}" target="_blank" rel="noreferrer">BSE</a>` : ''}
      ${row.latestReport ? `<a href="${escapeHtml(row.latestReport.annual_report_url)}" target="_blank" rel="noreferrer">Annual Report</a>` : ''}
    </div>
  `;
  renderTrend(row);
  renderRows();
}

function render() {
  renderMetrics();
  renderRows();
  renderCharts();
  const selectedVisible = state.filtered.some((row) => row.symbol === state.selectedSymbol);
  if (state.filtered[0] && !selectedVisible) showDetail(state.filtered[0].symbol);
  if (!state.filtered.length) $('detail').innerHTML = '<p class="muted">No companies match the current filters.</p>';
}

async function init() {
  const [companies, scores, analysis, profitLoss, balanceSheet, cashFlow, prosCons, documents] = await Promise.all([
    loadCsv(paths.companies),
    loadCsv(paths.scores),
    loadCsv(paths.analysis),
    loadCsv(paths.profitLoss),
    loadCsv(paths.balanceSheet),
    loadCsv(paths.cashFlow),
    loadCsv(paths.prosCons),
    loadCsv(paths.documents)
  ]);

  const scoreBySymbol = latestBySymbol(scores);
  const latestPl = latestBySymbol(profitLoss);
  const latestBs = latestBySymbol(balanceSheet);
  const latestCf = latestBySymbol(cashFlow);
  const latestDoc = latestBySymbol(documents);
  const plHistory = rowsBySymbol(profitLoss);
  const insights = rowsBySymbol(prosCons);
  const analysisBySymbol = new Map();
  analysis.forEach((row) => {
    if (!analysisBySymbol.has(row.symbol) || row.period_label === 'TTM') analysisBySymbol.set(row.symbol, row);
  });

  state.rows = companies.map((company) => ({
    ...company,
    ...(scoreBySymbol.get(company.symbol) || {}),
    ...(analysisBySymbol.get(company.symbol) || {}),
    ...(latestPl.get(company.symbol) || {}),
    ...(latestBs.get(company.symbol) || {}),
    ...(latestCf.get(company.symbol) || {}),
    insights: insights.get(company.symbol) || [],
    latestReport: latestDoc.get(company.symbol),
    plHistory: (plHistory.get(company.symbol) || []).sort((left, right) => Number(left.year_id || 0) - Number(right.year_id || 0))
  }));

  renderFilters();
  applyFilters();
}

['search', 'sectorFilter', 'healthFilter', 'sortBy'].forEach((id) => {
  $(id).addEventListener('input', applyFilters);
});

init().catch((error) => {
  document.body.innerHTML = `<main><article class="panel"><h1>Dashboard failed to load</h1><p>${escapeHtml(error.message)}</p></article></main>`;
});
