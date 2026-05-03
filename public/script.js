const paths = {
  companies: '/data/clean/dim_company.csv',
  scores: '/data/clean/fact_ml_scores.csv',
  analysis: '/data/clean/fact_analysis.csv'
};

const state = {
  rows: [],
  filtered: []
};

const $ = (id) => document.getElementById(id);
const fmt = (value, suffix = '') => {
  const number = Number(value);
  return Number.isFinite(number) ? `${number.toLocaleString('en-IN', { maximumFractionDigits: 1 })}${suffix}` : '-';
};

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
      if (cell || row.length) {
        row.push(cell);
        rows.push(row);
        row = [];
        cell = '';
      }
      if (char === '\r' && next === '\n') index += 1;
    } else {
      cell += char;
    }
  }

  if (cell || row.length) {
    row.push(cell);
    rows.push(row);
  }

  const headers = rows.shift() || [];
  return rows.map((cells) =>
    Object.fromEntries(headers.map((header, index) => [header, cells[index] || '']))
  );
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

function renderFilters() {
  const sectors = [...new Set(state.rows.map((row) => row.sector_name).filter(Boolean))].sort();
  const labels = [...new Set(state.rows.map((row) => row.health_label).filter(Boolean))].sort();

  $('sectorFilter').innerHTML = `<option value="">All sectors</option>${sectors
    .map((sector) => `<option value="${sector}">${sector}</option>`)
    .join('')}`;
  $('healthFilter').innerHTML = `<option value="">All health labels</option>${labels
    .map((label) => `<option value="${label}">${label}</option>`)
    .join('')}`;
}

function applyFilters() {
  const search = $('search').value.trim().toLowerCase();
  const sector = $('sectorFilter').value;
  const health = $('healthFilter').value;

  state.filtered = state.rows
    .filter((row) => !sector || row.sector_name === sector)
    .filter((row) => !health || row.health_label === health)
    .filter((row) => {
      if (!search) return true;
      return `${row.symbol} ${row.company_name}`.toLowerCase().includes(search);
    })
    .sort((left, right) => Number(right.overall_score || 0) - Number(left.overall_score || 0));

  render();
}

function renderMetrics() {
  const rows = state.filtered;
  const avg = rows.reduce((sum, row) => sum + Number(row.overall_score || 0), 0) / (rows.length || 1);
  const weak = rows.filter((row) => row.health_label === 'WEAK').length;
  const sectorScores = [...groupBy(rows, 'sector_name')].map(([sector, items]) => ({
    sector,
    score: items.reduce((sum, row) => sum + Number(row.overall_score || 0), 0) / items.length
  }));
  sectorScores.sort((left, right) => right.score - left.score);

  $('companyCount').textContent = rows.length.toLocaleString('en-IN');
  $('avgScore').textContent = fmt(avg);
  $('bestSector').textContent = sectorScores[0]?.sector || '-';
  $('weakCount').textContent = weak.toLocaleString('en-IN');
  $('resultCount').textContent = `${rows.length.toLocaleString('en-IN')} results`;
}

function healthClass(label) {
  if (label === 'WEAK') return 'weak';
  if (label === 'AVERAGE') return 'average';
  return '';
}

function renderRows() {
  $('companyRows').innerHTML = state.filtered
    .slice(0, 40)
    .map(
      (row) => `<tr data-symbol="${row.symbol}">
        <td><strong>${row.symbol}</strong></td>
        <td>${row.company_name}</td>
        <td>${row.sector_name}</td>
        <td>${fmt(row.overall_score)}</td>
        <td><span class="pill ${healthClass(row.health_label)}">${row.health_label || '-'}</span></td>
        <td>${fmt(row.roe_percentage, '%')}</td>
      </tr>`
    )
    .join('');

  [...document.querySelectorAll('tbody tr')].forEach((row) => {
    row.addEventListener('click', () => showDetail(row.dataset.symbol));
  });
}

function renderBars(target, data, labelKey, valueKey, suffix = '') {
  const max = Math.max(...data.map((item) => Number(item[valueKey] || 0)), 1);
  $(target).innerHTML = data
    .slice(0, 10)
    .map((item) => {
      const value = Number(item[valueKey] || 0);
      return `<div class="barRow">
        <span>${item[labelKey]}</span>
        <div class="track"><div class="fill" style="width:${Math.max((value / max) * 100, 2)}%"></div></div>
        <strong>${fmt(value, suffix)}</strong>
      </div>`;
    })
    .join('');
}

function renderCharts() {
  const sectorData = [...groupBy(state.filtered, 'sector_name')]
    .map(([sector, rows]) => ({
      sector,
      score: rows.reduce((sum, row) => sum + Number(row.overall_score || 0), 0) / rows.length
    }))
    .sort((left, right) => right.score - left.score);

  const healthData = [...groupBy(state.filtered, 'health_label')]
    .map(([label, rows]) => ({ label, count: rows.length }))
    .sort((left, right) => right.count - left.count);

  renderBars('sectorBars', sectorData, 'sector', 'score');
  renderBars('healthBars', healthData, 'label', 'count');
}

function showDetail(symbol) {
  const row = state.rows.find((item) => item.symbol === symbol);
  if (!row) return;

  $('detailTitle').textContent = `${row.company_name} (${row.symbol})`;
  $('detail').className = 'detail';
  $('detail').innerHTML = `
    <div class="detailGrid">
      <div><span>Overall score</span><strong>${fmt(row.overall_score)}</strong></div>
      <div><span>Health</span><strong>${row.health_label || '-'}</strong></div>
      <div><span>ROCE</span><strong>${fmt(row.roce_percentage, '%')}</strong></div>
      <div><span>ROE</span><strong>${fmt(row.roe_percentage, '%')}</strong></div>
      <div><span>Growth</span><strong>${fmt(row.growth_score)}</strong></div>
      <div><span>Cash flow</span><strong>${fmt(row.cashflow_score)}</strong></div>
    </div>
    <p>${row.about_company || 'No company summary available.'}</p>
    <p class="muted">Sub-sector: ${row.sub_sector || '-'} | Book value: ${fmt(row.book_value)}</p>
  `;
}

function render() {
  renderMetrics();
  renderRows();
  renderCharts();
  if (state.filtered[0]) showDetail(state.filtered[0].symbol);
}

async function init() {
  const [companies, scores, analysis] = await Promise.all([
    loadCsv(paths.companies),
    loadCsv(paths.scores),
    loadCsv(paths.analysis)
  ]);

  const scoreBySymbol = new Map(scores.map((row) => [row.symbol, row]));
  const analysisBySymbol = new Map();
  analysis.forEach((row) => {
    if (!analysisBySymbol.has(row.symbol) || row.period_label === 'TTM') {
      analysisBySymbol.set(row.symbol, row);
    }
  });

  state.rows = companies.map((company) => ({
    ...company,
    ...(scoreBySymbol.get(company.symbol) || {}),
    ...(analysisBySymbol.get(company.symbol) || {})
  }));

  renderFilters();
  applyFilters();
}

['search', 'sectorFilter', 'healthFilter'].forEach((id) => {
  $(id).addEventListener('input', applyFilters);
});

init().catch((error) => {
  document.body.innerHTML = `<main><article class="panel"><h1>Dashboard failed to load</h1><p>${error.message}</p></article></main>`;
});
