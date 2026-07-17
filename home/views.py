from django.http import HttpResponse


def index(request):
    """Examiner Dashboard — autocomplete search + key stats from TIP API."""
    html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Examiner Dashboard — TriangleIP</title>
<link rel='stylesheet' href='/static/tip_design.css'>
<style>
  /* ---- layout helpers ---- */
  .tip-page { max-width: 1100px; margin: 0 auto; padding: 32px 24px 60px; }
  .tip-stats-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 24px 0; }
  .tip-card-value { font-size: 2rem; font-weight: 700; color: var(--tip-primary); }
  .tip-card-label { font-size: .85rem; color: var(--tip-text-secondary); margin-top: 4px; }

  /* ---- search area ---- */
  .search-wrap { position: relative; max-width: 520px; margin: 0 auto 32px; }
  .search-wrap input {
    width: 100%; padding: 12px 16px; font-size: 1rem; border: 2px solid var(--tip-border, #d0d5dd);
    border-radius: 8px; outline: none; box-sizing: border-box; font-family: inherit;
    transition: border-color .2s;
  }
  .search-wrap input:focus { border-color: var(--tip-primary); }
  .suggestions {
    position: absolute; top: 100%; left: 0; right: 0; z-index: 50;
    background: #fff; border: 1px solid var(--tip-border, #d0d5dd);
    border-radius: 0 0 8px 8px; max-height: 260px; overflow-y: auto; display: none;
  }
  .suggestions.open { display: block; }
  .suggestion-item {
    padding: 10px 16px; cursor: pointer; font-size: .95rem;
    border-bottom: 1px solid var(--tip-border, #e4e7ec);
  }
  .suggestion-item:last-child { border-bottom: none; }
  .suggestion-item:hover, .suggestion-item.active { background: var(--tip-primary); color: #fff; }

  /* ---- detail grid ---- */
  .detail-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top: 24px; }
  @media (max-width: 700px) { .detail-grid { grid-template-columns: 1fr; } }

  /* ---- table tweaks ---- */
  .tip-table td, .tip-table th { padding: 10px 14px; text-align: left; }

  /* ---- error card ---- */
  .error-card { border-left: 4px solid var(--tip-error, #d92d20); }

  /* ---- diagnostics ---- */
  .diag-table { font-size: .82rem; width: 100%; border-collapse: collapse; }
  .diag-table td, .diag-table th { padding: 6px 10px; border: 1px solid var(--tip-border, #e4e7ec); text-align: left; vertical-align: top; }
  .diag-table th { background: var(--tip-bg-secondary, #f9fafb); white-space: nowrap; }
  .diag-table code { font-size: .78rem; background: var(--tip-bg-secondary, #f9fafb); padding: 1px 4px; border-radius: 3px; }

  /* ---- loading ---- */
  .loading-overlay {
    display: none; position: fixed; inset: 0; background: rgba(255,255,255,.6);
    z-index: 100; align-items: center; justify-content: center;
  }
  .loading-overlay.active { display: flex; }
  .spinner {
    width: 40px; height: 40px; border: 4px solid var(--tip-border, #d0d5dd);
    border-top-color: var(--tip-primary); border-radius: 50%;
    animation: spin .7s linear infinite;
  }
  @keyframes spin { to { transform: rotate(360deg); } }

  /* ---- tag row ---- */
  .tag-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
</style>
</head>
<body>

<div class="loading-overlay" id="loadingOverlay"><div class="spinner"></div></div>

<div class="tip-page">
  <h1 class="tip-page-title">Examiner Dashboard</h1>
  <p style="color:var(--tip-text-secondary); margin-top:-8px; margin-bottom:24px;">
    Search for a USPTO examiner by name, then view their key prosecution statistics.
  </p>

  <!-- Search -->
  <div class="search-wrap">
    <input type="text" id="searchInput" placeholder="Type an examiner name (e.g. Smith)" autocomplete="off">
    <div class="suggestions" id="suggestionsBox"></div>
  </div>

  <!-- Placeholder before search -->
  <div id="placeholder" class="tip-card" style="text-align:center; padding:48px 24px; color:var(--tip-text-secondary);">
    <p style="font-size:1.1rem;">Start typing above to search for an examiner.</p>
  </div>

  <!-- Error container -->
  <div id="errorCard" class="tip-card error-card" style="display:none; padding:20px 24px;"></div>

  <!-- Results container -->
  <div id="results" style="display:none;">

    <!-- Profile header -->
    <div class="tip-card" style="padding:24px;">
      <h2 id="exName" style="margin:0 0 4px;"></h2>
      <div class="tag-row" id="exTags"></div>
    </div>

    <!-- Stats row -->
    <div class="tip-stats-row">
      <div class="tip-card" style="text-align:center; padding:20px;">
        <div class="tip-card-value" id="statTotal">—</div>
        <div class="tip-card-label">Total Applications</div>
      </div>
      <div class="tip-card" style="text-align:center; padding:20px;">
        <div class="tip-card-value" id="statGranted">—</div>
        <div class="tip-card-label">Granted</div>
      </div>
      <div class="tip-card" style="text-align:center; padding:20px;">
        <div class="tip-card-value" id="statGrantRate">—</div>
        <div class="tip-card-label">Grant Rate</div>
      </div>
      <div class="tip-card" style="text-align:center; padding:20px;">
        <div class="tip-card-value" id="statAvgOA">—</div>
        <div class="tip-card-label">Avg Office Actions</div>
      </div>
      <div class="tip-card" style="text-align:center; padding:20px;">
        <div class="tip-card-value" id="statPendency">—</div>
        <div class="tip-card-label">Avg Pendency</div>
      </div>
    </div>

    <!-- Detail grid -->
    <div class="detail-grid">

      <!-- Office Actions -->
      <div class="tip-card" style="padding:20px;">
        <h3 style="margin:0 0 12px;">Office Actions</h3>
        <div class="tip-table-wrap">
          <table class="tip-table">
            <thead><tr><th>Metric</th><th>Value</th></tr></thead>
            <tbody>
              <tr><td>Least OA</td><td id="oaLeast">—</td></tr>
              <tr><td>Average OA</td><td id="oaAvg">—</td></tr>
              <tr><td>Most OA</td><td id="oaMost">—</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Pendency -->
      <div class="tip-card" style="padding:20px;">
        <h3 style="margin:0 0 12px;">Pendency</h3>
        <div class="tip-table-wrap">
          <table class="tip-table">
            <thead><tr><th>Metric</th><th>Value</th></tr></thead>
            <tbody>
              <tr><td>Shortest</td><td id="pendShort">—</td></tr>
              <tr><td>Average</td><td id="pendAvg">—</td></tr>
              <tr><td>Longest</td><td id="pendLong">—</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Allowance by Category -->
      <div class="tip-card" style="padding:20px;">
        <h3 style="margin:0 0 12px;">Allowance by Category</h3>
        <div class="tip-table-wrap">
          <table class="tip-table">
            <thead><tr><th>Category</th><th>Allowed</th><th>Rejected</th></tr></thead>
            <tbody id="allowanceBody"></tbody>
          </table>
        </div>
      </div>

      <!-- Top Applicants -->
      <div class="tip-card" style="padding:20px;">
        <h3 style="margin:0 0 12px;">Top Applicants</h3>
        <div class="tip-table-wrap">
          <table class="tip-table">
            <thead><tr><th>Applicant</th><th>Count</th><th>Allowance %</th></tr></thead>
            <tbody id="topEntitiesBody"></tbody>
          </table>
        </div>
      </div>

    </div><!-- /detail-grid -->

    <!-- Historical Allowance Trend -->
    <div class="tip-card" style="padding:20px; margin-top:20px;">
      <h3 style="margin:0 0 12px;">Historical Allowance Trend</h3>
      <div class="tip-table-wrap">
        <table class="tip-table">
          <thead><tr><th>Year</th><th>Granted</th><th>Abandoned</th></tr></thead>
          <tbody id="trendBody"></tbody>
        </table>
      </div>
    </div>

  </div><!-- /results -->

  <!-- Diagnostics -->
  <details class="tip-card" style="margin-top:40px; padding:16px 20px;">
    <summary style="cursor:pointer; font-weight:600;">Diagnostics</summary>
    <div style="margin-top:12px; overflow-x:auto;">
      <table class="diag-table" id="diagTable">
        <thead>
          <tr><th>Item</th><th>Details</th></tr>
        </thead>
        <tbody id="diagBody">
          <tr><td>Request</td><td id="diagRequest">—</td></tr>
          <tr><td>API Calls</td><td id="diagCalls">—</td></tr>
          <tr><td>Input Parameters</td><td id="diagInput">—</td></tr>
          <tr><td>Output Parameters</td><td id="diagOutput">—</td></tr>
          <tr><td>Field Mapping</td><td id="diagMapping">—</td></tr>
        </tbody>
      </table>
    </div>
  </details>

</div><!-- /tip-page -->

<script>
const USER_REQUEST = "Examiner dashboard with autocomplete search for examiners, showing key prosecution statistics when an examiner is selected.";

// ---- DOM refs ----
const searchInput    = document.getElementById('searchInput');
const suggestionsBox = document.getElementById('suggestionsBox');
const placeholder    = document.getElementById('placeholder');
const errorCard      = document.getElementById('errorCard');
const resultsDiv     = document.getElementById('results');
const loadingOverlay = document.getElementById('loadingOverlay');

let activeSuggestion = -1;
let debounceTimer = null;

// ---- Helpers ----
function showLoading()  { loadingOverlay.classList.add('active'); }
function hideLoading()  { loadingOverlay.classList.remove('active'); }

function showError(msg) {
  errorCard.style.display = 'block';
  errorCard.innerHTML = '<strong style="color:var(--tip-error);">Error</strong><br>' + msg;
  resultsDiv.style.display = 'none';
  placeholder.style.display = 'none';
}

function hideError() { errorCard.style.display = 'none'; }

function esc(str) {
  const d = document.createElement('div');
  d.textContent = str;
  return d.innerHTML;
}

// ---- Autocomplete ----
searchInput.addEventListener('input', function () {
  const q = this.value.trim();
  if (q.length < 2) { suggestionsBox.innerHTML = ''; suggestionsBox.classList.remove('open'); return; }
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(() => fetchSuggestions(q), 250);
});

searchInput.addEventListener('keydown', function (e) {
  const items = suggestionsBox.querySelectorAll('.suggestion-item');
  if (!items.length) return;
  if (e.key === 'ArrowDown')  { e.preventDefault(); activeSuggestion = Math.min(activeSuggestion + 1, items.length - 1); highlightItem(items); }
  if (e.key === 'ArrowUp')    { e.preventDefault(); activeSuggestion = Math.max(activeSuggestion - 1, 0); highlightItem(items); }
  if (e.key === 'Enter' && activeSuggestion >= 0) { e.preventDefault(); items[activeSuggestion].click(); }
  if (e.key === 'Escape')     { suggestionsBox.classList.remove('open'); }
});

function highlightItem(items) {
  items.forEach((el, i) => el.classList.toggle('active', i === activeSuggestion));
}

async function fetchSuggestions(q) {
  try {
    const res = await fetch('/tip-api/v1/examiner/suggest?q=' + encodeURIComponent(q));
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const json = await res.json();
    if (!json.status || !json.data || !json.data.length) { suggestionsBox.innerHTML = ''; suggestionsBox.classList.remove('open'); return; }
    suggestionsBox.innerHTML = json.data.map(s =>
      '<div class="suggestion-item" data-name="' + esc(s.id) + '">' + esc(s.text) + '</div>'
    ).join('');
    suggestionsBox.classList.add('open');
    activeSuggestion = -1;
    suggestionsBox.querySelectorAll('.suggestion-item').forEach(el => {
      el.addEventListener('click', () => selectExaminer(el.dataset.name));
    });
  } catch (err) {
    console.error('Suggest error:', err);
  }
}

// Close suggestions on outside click
document.addEventListener('click', e => {
  if (!e.target.closest('.search-wrap')) suggestionsBox.classList.remove('open');
});

// ---- Select examiner & fetch all data ----
async function selectExaminer(name) {
  searchInput.value = name;
  suggestionsBox.classList.remove('open');
  placeholder.style.display = 'none';
  hideError();
  resultsDiv.style.display = 'none';
  showLoading();

  const diagCalls = [];
  const diagInput = { examiner_name: name };
  const diagOutput = {};
  const diagMapping = {};

  try {
    // 1) Overview
    const overviewRes = await fetch('/tip-api/v1/examiner/overview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ examiner_name: name })
    });
    if (!overviewRes.ok) throw new Error('Overview API returned HTTP ' + overviewRes.status);
    const overviewJson = await overviewRes.json();
    if (!overviewJson.status) throw new Error(overviewJson.message || 'Overview returned status=false');
    const ov = overviewJson.data.ex_rule;
    diagCalls.push('POST /tip-api/v1/examiner/overview');
    diagOutput['overview.profile'] = JSON.stringify(ov.profile);
    diagOutput['overview.oa'] = JSON.stringify(ov.oa);
    diagOutput['overview.pendency'] = JSON.stringify(ov.pendency);

    // 2) Allowance Rate
    let allowanceData = null;
    try {
      const arRes = await fetch('/tip-api/v1/examiner/allowance-rate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ examiner_name: name })
      });
      if (arRes.ok) {
        const arJson = await arRes.json();
        if (arJson.status) {
          allowanceData = arJson.data.ex_rule.allowance;
          diagCalls.push('POST /tip-api/v1/examiner/allowance-rate');
          diagOutput['allowance'] = JSON.stringify(allowanceData);
        }
      }
    } catch (_) {}

    // 3) Top Entities
    let topEntities = null;
    try {
      const teRes = await fetch('/tip-api/v1/examiner/top-entities', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ examiner_name: name })
      });
      if (teRes.ok) {
        const teJson = await teRes.json();
        if (teJson.status) {
          topEntities = teJson.data.ex_rule.attornies;
          diagCalls.push('POST /tip-api/v1/examiner/top-entities');
          diagOutput['topEntities'] = JSON.stringify(topEntities);
        }
      }
    } catch (_) {}

    // 4) Allowance Trend
    let trendData = null;
    try {
      const trRes = await fetch('/tip-api/v1/examiner/allowance-trend', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ examiner_name: name })
      });
      if (trRes.ok) {
        const trJson = await trRes.json();
        if (trJson.status) {
          trendData = trJson.data.ex_rule;
          diagCalls.push('POST /tip-api/v1/examiner/allowance-trend');
          diagOutput['trend'] = JSON.stringify(trendData);
        }
      }
    } catch (_) {}

    // ---- Render ----
    renderResults(ov, allowanceData, topEntities, trendData);

    // ---- Diagnostics ----
    diagMapping['data.ex_rule.profile.name'] = 'Profile heading';
    diagMapping['data.ex_rule.profile.experience'] = 'Experience tag';
    diagMapping['data.ex_rule.profile.gau'] = 'GAU tag';
    diagMapping['data.ex_rule.profile.total'] = 'Total Applications card';
    diagMapping['data.ex_rule.profile.granted'] = 'Granted card';
    diagMapping['data.ex_rule.profile.grant_rate_text'] = 'Grant Rate card';
    diagMapping['data.ex_rule.profile.app_range'] = 'App Range tag';
    diagMapping['data.ex_rule.oa.least_oa'] = 'Least OA table row';
    diagMapping['data.ex_rule.oa.average_oa'] = 'Avg OA table row + card';
    diagMapping['data.ex_rule.oa.most_oa'] = 'Most OA table row';
    diagMapping['data.ex_rule.pendency.shortest'] = 'Shortest Pendency row';
    diagMapping['data.ex_rule.pendency.average'] = 'Avg Pendency card + row';
    diagMapping['data.ex_rule.pendency.longest'] = 'Longest Pendency row';
    if (allowanceData) {
      diagMapping['data.ex_rule.allowance.allowance.categories'] = 'Allowance table category column';
      diagMapping['data.ex_rule.allowance.allowance.series'] = 'Allowance table allowed column';
      diagMapping['data.ex_rule.allowance.allowance_rej.series'] = 'Allowance table rejected column';
    }
    if (topEntities) {
      diagMapping['data.ex_rule.attornies.attornee_names'] = 'Top Applicants name column';
      diagMapping['data.ex_rule.attornies.attornee_count'] = 'Top Applicants count column';
      diagMapping['data.ex_rule.attornies.allowances'] = 'Top Applicants allowance % column';
    }
    if (trendData && trendData.historical_allowance) {
      diagMapping['data.ex_rule.historical_allowance.categories'] = 'Trend table year column';
      diagMapping['data.ex_rule.historical_allowance.granted'] = 'Trend table granted column';
      diagMapping['data.ex_rule.historical_allowance.abandon'] = 'Trend table abandoned column';
    }

    document.getElementById('diagRequest').textContent = USER_REQUEST;
    document.getElementById('diagCalls').innerHTML = diagCalls.map(c => '<code>' + esc(c) + '</code>').join('<br>');
    document.getElementById('diagInput').innerHTML = '<code>' + esc(JSON.stringify(diagInput)) + '</code>';
    document.getElementById('diagOutput').innerHTML = Object.entries(diagOutput).map(([k,v]) =>
      '<code>' + esc(k) + '</code>: ' + esc(v)
    ).join('<br>');
    document.getElementById('diagMapping').innerHTML = Object.entries(diagMapping).map(([k,v]) =>
      '<code>' + esc(k) + '</code> &rarr; ' + esc(v)
    ).join('<br>');

  } catch (err) {
    showError(err.message);
    document.getElementById('diagRequest').textContent = USER_REQUEST;
    document.getElementById('diagCalls').textContent = diagCalls.length ? diagCalls.join(', ') : 'none completed';
    document.getElementById('diagInput').innerHTML = '<code>' + esc(JSON.stringify(diagInput)) + '</code>';
    document.getElementById('diagOutput').textContent = err.message;
    document.getElementById('diagMapping').textContent = '—';
  } finally {
    hideLoading();
  }
}

// ---- Render all data into the page ----
function renderResults(ov, allowanceData, topEntities, trendData) {
  const p = ov.profile;
  const oa = ov.oa;
  const pend = ov.pendency;

  // Profile header
  document.getElementById('exName').textContent = p.name;
  const tagsHtml = [
    { label: 'Experience', value: p.experience + ' yrs', cls: 'tip-tag-primary' },
    { label: 'GAU', value: p.gau, cls: 'tip-tag-default' },
    { label: 'App Range', value: p.app_range, cls: 'tip-tag-default' }
  ].map(t => '<span class="tip-tag ' + t.cls + '">' + esc(t.label) + ': ' + esc(t.value) + '</span>').join('');
  document.getElementById('exTags').innerHTML = tagsHtml;

  // Stats cards
  document.getElementById('statTotal').textContent = Number(p.total).toLocaleString();
  document.getElementById('statGranted').textContent = Number(p.granted).toLocaleString();
  document.getElementById('statGrantRate').textContent = p.grant_rate_text + '%';
  document.getElementById('statAvgOA').textContent = oa.average_oa;
  document.getElementById('statPendency').textContent = pend.average;

  // OA table
  document.getElementById('oaLeast').textContent = oa.least_oa;
  document.getElementById('oaAvg').textContent = oa.average_oa;
  document.getElementById('oaMost').textContent = oa.most_oa;

  // Pendency table
  document.getElementById('pendShort').textContent = pend.shortest;
  document.getElementById('pendAvg').textContent = pend.average;
  document.getElementById('pendLong').textContent = pend.longest;

  // Allowance by category
  const allowBody = document.getElementById('allowanceBody');
  if (allowanceData) {
    const cats = allowanceData.allowance.categories;
    const allowed = allowanceData.allowance.series;
    const rejected = allowanceData.allowance_rej ? allowanceData.allowance_rej.series : [];
    allowBody.innerHTML = cats.map((c, i) =>
      '<tr><td>' + esc(c) + '</td><td>' + (allowed[i] != null ? allowed[i] : '—') + '</td><td>' + (rejected[i] != null ? rejected[i] : '—') + '</td></tr>'
    ).join('');
  } else {
    allowBody.innerHTML = '<tr><td colspan="3" style="color:var(--tip-text-secondary);">Not available</td></tr>';
  }

  // Top entities
  const teBody = document.getElementById('topEntitiesBody');
  if (topEntities) {
    teBody.innerHTML = topEntities.attornee_names.map((n, i) =>
      '<tr><td>' + esc(n) + '</td><td>' + (topEntities.attornee_count[i] != null ? topEntities.attornee_count[i] : '—') + '</td><td>' + (topEntities.allowances[i] != null ? topEntities.allowances[i] + '%' : '—') + '</td></tr>'
    ).join('');
  } else {
    teBody.innerHTML = '<tr><td colspan="3" style="color:var(--tip-text-secondary);">Not available</td></tr>';
  }

  // Historical trend
  const trendBody = document.getElementById('trendBody');
  if (trendData && trendData.historical_allowance) {
    const ha = trendData.historical_allowance;
    trendBody.innerHTML = ha.categories.map((yr, i) =>
      '<tr><td>' + esc(yr) + '</td><td>' + (ha.granted[i] != null ? ha.granted[i] : '—') + '</td><td>' + (ha.abandon[i] != null ? ha.abandon[i] : '—') + '</td></tr>'
    ).join('');
  } else {
    trendBody.innerHTML = '<tr><td colspan="3" style="color:var(--tip-text-secondary);">Not available</td></tr>';
  }

  resultsDiv.style.display = 'block';
}
</script>
</body>
</html>"""
    return HttpResponse(html, content_type='text/html')
