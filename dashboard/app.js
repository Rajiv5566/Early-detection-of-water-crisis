/**
 * app.js — Greater Noida Water Crisis Dashboard
 * Polls Flask API every 5 seconds, renders all charts and panels
 */

const API_BASE = 'http://localhost:5000';
const POLL_INTERVAL = 5000; // 5 seconds

// Chart.js instances
let forecastChart = null;
let historyChart  = null;
let rainfallChart = null;

// State
let currentTab     = 'immediate';
let currentData    = null;
let pollTimer      = null;
let isFirstLoad    = true;

// ─────────────────────────────────────────────
// INIT
// ─────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  initCharts();
  fetchAndRender();
  pollTimer = setInterval(fetchAndRender, POLL_INTERVAL);
});

async function fetchAndRender() {
  try {
    const [status, indicators, detection, forecast, interventions, history] = await Promise.all([
      fetchJSON('/api/status'),
      fetchJSON('/api/indicators'),
      fetchJSON('/api/detection'),
      fetchJSON('/api/forecast'),
      fetchJSON('/api/interventions'),
      fetchJSON('/api/history'),
    ]);

    currentData = { status, indicators, detection, forecast, interventions, history };

    renderHeader(status);
    renderBanner(detection);
    renderMetrics(indicators, detection);
    renderGauge(detection);
    renderLakes(indicators);
    renderAlerts(detection);
    renderForecastChart(forecast, indicators);
    renderHistoryChart(history);
    renderRainfallChart(forecast);
    renderBreakdown(detection);
    renderInterventions(interventions);
    renderReasoning(status, detection, forecast);

    if (isFirstLoad) {
      isFirstLoad = false;
      console.log('%c✅ Greater Noida Water Crisis Agent Dashboard Loaded', 'color: #22c55e; font-weight: bold; font-size: 14px');
    }
  } catch (err) {
    console.error('[Dashboard] Error:', err);
    showConnectionError();
  }
}

async function fetchJSON(path) {
  const resp = await fetch(API_BASE + path);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  return resp.json();
}

async function triggerCycle() {
  const btn = document.getElementById('btnRefresh');
  btn.disabled = true;
  btn.innerHTML = '<span class="refresh-icon" style="animation:spin 0.5s linear infinite">↻</span> Refreshing...';
  try {
    await fetch(API_BASE + '/api/trigger-cycle', { method: 'POST' });
    await fetchAndRender();
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<span class="refresh-icon">↻</span> Refresh';
  }
}

async function triggerSimulation(scenario) {
  const selector = document.getElementById('scenarioSelect');
  selector.disabled = true;
  try {
    await fetch(API_BASE + '/api/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenario: scenario })
    });
    await fetchAndRender();
  } catch (err) {
    console.error('[Dashboard] Simulation failed:', err);
  } finally {
    selector.disabled = false;
  }
}

// ─────────────────────────────────────────────
// HEADER
// ─────────────────────────────────────────────
function renderHeader(status) {
  const agentStatus = status?.agent_status || 'UNKNOWN';
  document.getElementById('agentStatusText').textContent = `Agent ${agentStatus} — Cycle #${status?.cycle_count || 0}`;
  document.getElementById('cycleCount').textContent = `Cycle #${status?.cycle_count || 0}`;

  if (status?.last_update) {
    const t = new Date(status.last_update);
    document.getElementById('lastUpdateTime').textContent = t.toLocaleTimeString('en-IN');
  }
}

// ─────────────────────────────────────────────
// CRISIS BANNER
// ─────────────────────────────────────────────
function renderBanner(detection) {
  if (!detection) return;
  const level = detection.alert_level || {};
  const score = detection.crisis_score || 0;

  const banner = document.getElementById('crisisBanner');
  banner.className = 'crisis-banner ' + (level.name || 'NORMAL').toLowerCase();

  document.getElementById('bannerEmoji').textContent = level.emoji || '🟢';
  document.getElementById('bannerLevel').textContent = level.name || 'NORMAL';
  document.getElementById('bannerLevel').style.color = level.color || '#22c55e';

  const summaryMap = {
    NORMAL: 'All Greater Noida water supply & groundwater indicators normal. Continuous monitoring active.',
    WATCH: 'Groundwater drop or localized tubewell strain detected. Demand mitigation advised.',
    WARNING: 'Significant groundwater depletion detected. Sector supply rationing required.',
    CRITICAL: '⚠️ CRITICAL WATER EMERGENCY — Severe groundwater depletion. Seal illegal wells.',
  };
  document.getElementById('bannerMsg').textContent = summaryMap[level.name] || '';

  const scoreEl = document.getElementById('bannerScore');
  animateNumber(scoreEl, parseFloat(scoreEl.textContent) || 0, score);
  scoreEl.style.color = level.color || '#22c55e';

  document.getElementById('bannerScore').parentElement.querySelector('.score-max').style.color = level.color;
}

// ─────────────────────────────────────────────
// METRICS ROW
// ─────────────────────────────────────────────
function renderMetrics(indicators, detection) {
  if (!indicators || !detection) return;

  const gw     = indicators.groundwater || {};
  const wx     = indicators.weather   || {};
  const supply = indicators.supply    || {};

  // Groundwater Depth
  const depth = gw.avg_depth_m || 0;
  animateNumberEl('mvReservoir', depth, 1);
  document.getElementById('msTotalMCM').textContent = `Average: ${depth.toFixed(1)} meters`;
  // Visual fill pct of aquifer (nominal 0m = 100% full, critical 30m = 0% full)
  const pctFull = Math.max(0, Math.min(100, ((30 - depth) / 30) * 100));
  setBarWidth('mbarReservoir', pctFull);

  // Rainfall
  const rain = wx.avg_30d_rainfall_mm || 0;
  animateNumberEl('mvRainfall', rain, 1);
  setBarWidth('mbarRain', Math.min(100, rain / 20 * 100));

  // Deficit
  const deficit = supply.supply_deficit_mld || 0;
  animateNumberEl('mvDeficit', deficit, 0);
  document.getElementById('msDeficit').textContent = `Demand: ${(supply.demand_mld||0).toFixed(0)} MLD`;
  setBarWidth('mbarDeficit', Math.min(100, deficit / 120 * 100));

  // Hours
  const hours = supply.supply_hours_per_day || 0;
  animateNumberEl('mvHours', hours, 1);
  setBarWidth('mbarHours', (hours / 24) * 100);

  // Tanker
  const tanker = supply.tanker_trips_per_day || 0;
  animateNumberEl('mvTanker', tanker, 0);
  setBarWidth('mbarTanker', Math.min(100, tanker / 800 * 100));

  // Color cards by severity
  colorMetricCard('metricReservoir', depth > 25 ? 'critical' : depth > 18 ? 'warning' : '');
  colorMetricCard('metricDeficit', deficit > 60 ? 'critical' : deficit > 30 ? 'warning' : '');
  colorMetricCard('metricSupplyHours', hours < 4 ? 'critical' : hours < 8 ? 'warning' : '');
}

function colorMetricCard(id, level) {
  const el = document.getElementById(id);
  if (!el) return;
  el.style.borderColor = level === 'critical' ? 'rgba(239,68,68,0.4)'
                       : level === 'warning'  ? 'rgba(249,115,22,0.35)'
                       : '';
}

// ─────────────────────────────────────────────
// GAUGE
// ─────────────────────────────────────────────
function renderGauge(detection) {
  if (!detection) return;
  const score = detection.crisis_score || 0;
  const level = detection.alert_level  || {};
  const iso   = detection.isolation_forest || {};

  drawGauge(score, level.color || '#22c55e');

  const scoreEl = document.getElementById('gaugeScore');
  animateNumber(scoreEl, parseFloat(scoreEl.textContent) || 0, score, 1);
  scoreEl.style.color = level.color || '#22c55e';
  document.getElementById('gaugeLabel').textContent = level.name || 'NORMAL';

  // Isolation Forest
  const isoEl = document.getElementById('isoForestVal');
  if (iso.model_trained === false) {
    isoEl.textContent = 'Collecting training data...';
  } else if (iso.is_anomaly) {
    isoEl.textContent = `⚠️ ANOMALY DETECTED (conf: ${(iso.confidence * 100).toFixed(0)}%)`;
    isoEl.style.color = '#f87171';
  } else {
    isoEl.textContent = `Normal pattern (conf: ${(iso.confidence * 100).toFixed(0)}%)`;
    isoEl.style.color = '#4ade80';
  }
}

function drawGauge(score, color) {
  const canvas = document.getElementById('gaugeCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H);

  const cx = W / 2, cy = H - 20;
  const r = 110;
  const startAngle = Math.PI;
  const endAngle   = 2 * Math.PI;

  // Background arc
  ctx.beginPath();
  ctx.arc(cx, cy, r, startAngle, endAngle);
  ctx.lineWidth = 22;
  ctx.strokeStyle = 'rgba(255,255,255,0.07)';
  ctx.lineCap = 'round';
  ctx.stroke();

  // Gradient fill based on score
  const gradient = ctx.createLinearGradient(cx - r, cy, cx + r, cy);
  gradient.addColorStop(0,   '#22c55e');
  gradient.addColorStop(0.35,'#eab308');
  gradient.addColorStop(0.6, '#f97316');
  gradient.addColorStop(1.0, '#ef4444');

  // Score arc
  const progress = score / 100;
  const scoreEnd = startAngle + (progress * Math.PI);
  ctx.beginPath();
  ctx.arc(cx, cy, r, startAngle, scoreEnd);
  ctx.lineWidth = 22;
  ctx.strokeStyle = gradient;
  ctx.lineCap = 'round';
  ctx.stroke();

  // Glow effect
  ctx.beginPath();
  ctx.arc(cx, cy, r, startAngle, scoreEnd);
  ctx.lineWidth = 30;
  ctx.strokeStyle = color + '30';
  ctx.stroke();

  // Zone labels
  ctx.font = '11px Inter';
  ctx.fillStyle = 'rgba(255,255,255,0.4)';
  ctx.textAlign = 'center';
  ctx.fillText('0', cx - r - 8, cy + 4);
  ctx.fillText('100', cx + r + 12, cy + 4);
}

// ─────────────────────────────────────────────
// GROUND WATER ZONES PANEL
// ─────────────────────────────────────────────
function renderLakes(indicators) {
  const zones = indicators?.groundwater?.zones || {};
  const container = document.getElementById('lakesList');
  if (!Object.keys(zones).length) return;

  container.innerHTML = Object.entries(zones).map(([name, data]) => {
    const depth = data.groundwater_depth_m || 0;
    // Scale depth to fill percentage (e.g. 0m = 100% full, 30m = 0% full)
    const pct = Math.max(0, Math.min(100, Math.round((30 - depth) / 30 * 100)));
    const color = depth < 12 ? '#22c55e' : depth < 16 ? '#06b6d4' : depth < 18 ? '#eab308' : depth < 25 ? '#f97316' : '#ef4444';
    return `
      <div class="lake-item">
        <div class="lake-header">
          <span class="lake-name">${name}</span>
          <span class="lake-pct" style="color:${color}">${depth} m</span>
        </div>
        <div class="lake-bar-track">
          <div class="lake-bar-fill" style="width:${pct}%;background:${color}" data-target="${pct}"></div>
        </div>
        <div class="lake-sub">Source: ${data.supply_source} · Status: ${data.status}</div>
      </div>`;
  }).join('');

  const totalPop = indicators?.supply?.population_served || 588000;
  document.getElementById('lakesTotalCapacity').textContent = totalPop.toLocaleString('en-IN');
}

// ─────────────────────────────────────────────
// ALERTS FEED
// ─────────────────────────────────────────────
function renderAlerts(detection) {
  const alerts = detection?.alerts || [];
  const feed = document.getElementById('alertsFeed');
  const countEl = document.getElementById('alertCount');

  const active = alerts.filter(a => a.severity !== 'NORMAL');
  countEl.textContent = `${active.length} Active`;

  feed.innerHTML = alerts.map(a => `
    <div class="alert-item alert-${a.severity}">
      <span class="alert-icon">${severityIcon(a.severity)}</span>
      <div class="alert-text">
        <div class="alert-msg">${a.message}</div>
        <div class="alert-time">${a.time}</div>
      </div>
    </div>`).join('');
}

function severityIcon(sev) {
  return { CRITICAL: '🔴', WARNING: '🟠', WATCH: '🟡', NORMAL: '🟢' }[sev] || '⚪';
}

// ─────────────────────────────────────────────
// CHARTS
// ─────────────────────────────────────────────
function initCharts() {
  Chart.defaults.color = '#8ba3c4';
  Chart.defaults.borderColor = 'rgba(255,255,255,0.06)';
  Chart.defaults.font.family = 'Inter';

  // Forecast Chart (Groundwater Depth)
  forecastChart = new Chart(document.getElementById('forecastChart'), {
    type: 'line',
    data: { labels: [], datasets: [] },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: {
        legend: { position: 'bottom', labels: { boxWidth: 12, padding: 16 } },
        tooltip: { mode: 'index', intersect: false }
      },
      scales: {
        x: { grid: { color: 'rgba(255,255,255,0.04)' } },
        y: {
          min: 0, max: 35,
          grid: { color: 'rgba(255,255,255,0.04)' },
          ticks: { callback: v => v + ' m' }
        }
      },
      interaction: { mode: 'nearest', axis: 'x', intersect: false }
    }
  });

  // History Chart
  historyChart = new Chart(document.getElementById('historyChart'), {
    type: 'line',
    data: { labels: [], datasets: [] },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { display: false },
        y: {
          min: 0, max: 100,
          grid: { color: 'rgba(255,255,255,0.04)' },
          ticks: { callback: v => v }
        }
      },
      elements: { point: { radius: 2 } }
    }
  });

  // Rainfall Chart
  rainfallChart = new Chart(document.getElementById('rainfallChart'), {
    type: 'bar',
    data: { labels: [], datasets: [] },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { position: 'bottom', labels: { boxWidth: 12, padding: 14 } } },
      scales: {
        x: { grid: { display: false } },
        y: {
          grid: { color: 'rgba(255,255,255,0.04)' },
          ticks: { callback: v => v + ' mm' }
        }
      }
    }
  });
}

function renderForecastChart(forecast, indicators) {
  if (!forecast?.groundwater_forecast || !forecastChart) return;
  const gf = forecast.groundwater_forecast;
  const current = gf.current_depth_m || 0;

  const allLabels  = ['Today', ...gf.forecast_dates.map(d => d.slice(5))];
  const allDepth   = [current, ...gf.forecast_depth_m];
  const allLower   = [current, ...gf.lower_bound];
  const allUpper   = [current, ...gf.upper_bound];

  forecastChart.data.labels = allLabels;
  forecastChart.data.datasets = [
    {
      label: 'Groundwater Depth (m)',
      data: allDepth,
      borderColor: '#3b82f6',
      backgroundColor: 'rgba(59,130,246,0.15)',
      borderWidth: 2.5,
      tension: 0.4, fill: false,
    },
    {
      label: 'Upper Bound',
      data: allUpper,
      borderColor: 'rgba(59,130,246,0.25)',
      borderWidth: 1, borderDash: [4, 4],
      tension: 0.4, fill: false, pointRadius: 0,
    },
    {
      label: 'Lower Bound',
      data: allLower,
      borderColor: 'rgba(59,130,246,0.25)',
      backgroundColor: 'rgba(59,130,246,0.06)',
      borderWidth: 1, borderDash: [4, 4],
      tension: 0.4, fill: '-1', pointRadius: 0,
    },
    {
      label: '18m Warning Threshold',
      data: Array(allLabels.length).fill(18),
      borderColor: 'rgba(249,115,22,0.5)',
      borderWidth: 1.5, borderDash: [6, 3],
      pointRadius: 0, fill: false,
    },
    {
      label: '25m Critical Threshold',
      data: Array(allLabels.length).fill(25),
      borderColor: 'rgba(239,68,68,0.5)',
      borderWidth: 1.5, borderDash: [6, 3],
      pointRadius: 0, fill: false,
    }
  ];
  forecastChart.update('active');

  // Critical estimate text
  const est = gf.critical_date_estimate || {};
  const ceEl = document.getElementById('ceText');
  const fmEl = document.getElementById('forecastMethod');
  fmEl.textContent = gf.method || 'ARIMA';

  if (est.status === 'ALREADY_CRITICAL') {
    ceEl.textContent = '🚨 Groundwater depth has breached 25m threshold — emergency actions needed';
    ceEl.style.color = '#f87171';
  } else if (est.status === 'IMMINENT' || est.status === 'PROJECTED') {
    ceEl.textContent = `📅 Critical threshold (25m) projected in ${est.days_until} days (${est.date}) at current depletion rate`;
    ceEl.style.color = '#fb923c';
  } else {
    ceEl.textContent = `✅ ${gf.trend?.direction || 'Stable'} trend — no critical groundwater breach projected`;
    ceEl.style.color = '#4ade80';
  }
}

function renderHistoryChart(history) {
  if (!historyChart) return;
  const entries = history?.history || [];
  document.getElementById('historyCycles').textContent = `${entries.length} cycles`;

  if (entries.length < 2) return;

  const labels = entries.map((_, i) => `#${i + 1}`);
  const scores = entries.map(e => e.crisis_score || 0);

  const getColor = s => s >= 75 ? '#ef4444' : s >= 55 ? '#f97316' : s >= 30 ? '#eab308' : '#22c55e';
  const gradColors = scores.map(getColor);

  historyChart.data.labels = labels;
  historyChart.data.datasets = [{
    label: 'Crisis Score',
    data: scores,
    borderColor: '#3b82f6',
    backgroundColor: (ctx) => {
      const chart = ctx.chart;
      const { ctx: c, chartArea } = chart;
      if (!chartArea) return '#3b82f6';
      const gradient = c.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
      gradient.addColorStop(0, 'rgba(239,68,68,0.4)');
      gradient.addColorStop(0.4, 'rgba(249,115,22,0.3)');
      gradient.addColorStop(0.8, 'rgba(59,130,246,0.2)');
      gradient.addColorStop(1, 'rgba(34,197,94,0.1)');
      return gradient;
    },
    fill: true,
    tension: 0.4,
    borderWidth: 2,
    pointBackgroundColor: gradColors,
    pointBorderColor: gradColors,
    pointRadius: 3,
  }];
  historyChart.update('active');
}

function renderRainfallChart(forecast) {
  if (!rainfallChart || !forecast?.forecast_rainfall) return;
  const rf = forecast.forecast_rainfall;
  const labels = (rf.dates || []).map(d => d.slice(5));
  const rain   = rf.rainfall_mm   || [];
  const prob   = rf.probability_pct || [];

  rainfallChart.data.labels = labels;
  rainfallChart.data.datasets = [
    {
      label: 'Rainfall (mm)',
      data: rain,
      backgroundColor: rain.map(v => v > 20 ? 'rgba(6,182,212,0.7)' : v > 5 ? 'rgba(59,130,246,0.6)' : 'rgba(59,130,246,0.3)'),
      borderColor: '#06b6d4',
      borderWidth: 1,
      borderRadius: 4,
      yAxisID: 'y',
    },
    {
      label: 'Rain Probability (%)',
      data: prob,
      type: 'line',
      borderColor: 'rgba(234,179,8,0.8)',
      backgroundColor: 'transparent',
      tension: 0.4,
      pointRadius: 4,
      yAxisID: 'y2',
    }
  ];

  if (!rainfallChart.options.scales.y2) {
    rainfallChart.options.scales.y2 = {
      position: 'right',
      min: 0, max: 100,
      grid: { display: false },
      ticks: { callback: v => v + '%', color: '#eab308' }
    };
  }

  rainfallChart.update('active');
}

// ─────────────────────────────────────────────
// INDICATOR BREAKDOWN
// ─────────────────────────────────────────────
function renderBreakdown(detection) {
  const contributions = detection?.indicator_contributions || {};
  const container = document.getElementById('breakdownList');
  if (!Object.keys(contributions).length) return;

  const nameMap = {
    groundwater_depth_m:       '🌊 Groundwater Depth (m)',
    avg_30d_rainfall_mm:       '🌧️ 30-Day Avg Rainfall',
    supply_deficit_mld:        '📉 Piped Deficit (MLD)',
    supply_hours_per_day:      '⏱️ Supply Hours/Day',
    tanker_trips_per_day:      '🚚 Tanker Trips Demand',
    industrial_draw_mld:       '🏭 Industrial GW Extraction',
    water_tds_ppm:             '🧪 Tap Water TDS (ppm)'
  };

  container.innerHTML = Object.entries(contributions).map(([key, data]) => {
    const score = data.anomaly_score || 0;
    const color = score >= 75 ? '#ef4444' : score >= 55 ? '#f97316' : score >= 35 ? '#eab308' : '#22c55e';
    const z = data.zscore || 0;
    const wt = ((data.weight || 0) * 100).toFixed(0);
    return `
      <div class="breakdown-item">
        <div class="breakdown-header">
          <span class="breakdown-name">${nameMap[key] || key}</span>
          <span class="breakdown-score" style="color:${color}">${score.toFixed(0)}</span>
        </div>
        <div class="breakdown-bar-track">
          <div class="breakdown-bar-fill" style="width:${score}%;background:${color}"></div>
        </div>
        <div class="breakdown-sub">
          <span>Z-score: ${z > 0 ? '+' : ''}${z}</span>
          <span>Weight: ${wt}% · Value: ${(data.value||0).toFixed(1)}</span>
        </div>
      </div>`;
  }).join('');
}

// ─────────────────────────────────────────────
// INTERVENTIONS
// ─────────────────────────────────────────────
function switchTab(tab) {
  currentTab = tab;
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(`tab${tab.charAt(0).toUpperCase() + tab.slice(1)}`).classList.add('active');
  if (currentData?.interventions) renderInterventions(currentData.interventions);
}

function renderInterventions(data) {
  if (!data) return;

  const mapKey = { immediate: 'immediate_actions', short: 'short_term_actions', long: 'long_term_actions' };
  const items  = data[mapKey[currentTab]] || [];

  document.getElementById('interventionCount').textContent =
    `${data.total_interventions || 0} interventions recommended for ${data.crisis_level || 'NORMAL'} level`;

  document.getElementById('tabCountImmediate').textContent = (data.immediate_actions || []).length;
  document.getElementById('tabCountShort').textContent     = (data.short_term_actions || []).length;
  document.getElementById('tabCountLong').textContent      = (data.long_term_actions  || []).length;

  const grid = document.getElementById('interventionsGrid');

  if (!items.length) {
    grid.innerHTML = `<div class="loading-card"><p style="color:var(--text-muted)">No ${currentTab} interventions for current crisis level.</p></div>`;
    return;
  }

  const tabClass = { immediate: 'iv-immediate', short: 'iv-short', long: 'iv-long' }[currentTab];
  const relevanceColor = score => score >= 75 ? '#f87171' : score >= 50 ? '#fb923c' : '#60a5fa';

  grid.innerHTML = items.map(iv => {
    const relScore = iv.relevance_score || 50;
    const prioClass = iv.priority === 'CRITICAL' ? 'IMMEDIATE' : iv.priority;
    return `
      <div class="intervention-card ${tabClass}">
        <div class="iv-relevance" style="color:${relevanceColor(relScore)};border-color:${relevanceColor(relScore)}40">
          ${relScore}
        </div>
        <div class="iv-header">
          <div class="iv-title">${iv.title}</div>
          <span class="iv-priority ${prioClass}">${iv.priority?.replace('_', ' ')}</span>
        </div>
        <div class="iv-desc">${iv.description}</div>
        <div class="iv-stats">
          <div class="iv-stat">
            <div class="iv-stat-label">💥 Impact</div>
            <div class="iv-stat-val">${iv.estimated_impact}</div>
          </div>
          <div class="iv-stat">
            <div class="iv-stat-label">⏰ Timeline</div>
            <div class="iv-stat-val">${iv.implementation_time}</div>
          </div>
          <div class="iv-stat">
            <div class="iv-stat-label">💰 Cost</div>
            <div class="iv-stat-val">${iv.cost_estimate}</div>
          </div>
          <div class="iv-stat">
            <div class="iv-stat-label">📂 Category</div>
            <div class="iv-stat-val">${iv.category}</div>
          </div>
        </div>
        <div class="iv-source">
          📚 ${iv.source}
          <span class="iv-evidence">${iv.evidence_level} Evidence</span>
        </div>
      </div>`;
  }).join('');
}

// ─────────────────────────────────────────────
// AI REASONING LOG
// ─────────────────────────────────────────────
function renderReasoning(status, detection, forecast) {
  if (!detection) return;
  const container = document.getElementById('reasoningContent');
  const score  = detection.crisis_score || 0;
  const level  = detection.alert_level?.name || 'NORMAL';
  const feat   = detection.features || {};
  const iso    = detection.isolation_forest || {};
  const gf     = forecast?.groundwater_forecast || {};
  const model  = detection.model_info || {};

  const steps = [
    { icon: '📡', text: `<span class="step-highlight">Data Ingestion</span> — Fetched from Open-Meteo API + CGWB statistical model + GNIDA Supply Logs` },
    { icon: '🔬', text: `<span class="step-highlight">Z-Score Analysis</span> — GW depth: ${feat.groundwater_depth_m?.toFixed(1)}m | Deficit: ${feat.supply_deficit_mld?.toFixed(1)} MLD | Tap TDS: ${feat.water_tds_ppm?.toFixed(0)} ppm` },
    { icon: '🤖', text: `<span class="step-highlight">Isolation Forest</span> — ${iso.model_trained ? `Trained on ${model.history_samples || 0} samples` : 'Accumulating training data...'} | Anomaly: ${iso.is_anomaly ? '⚠️ YES' : '✅ NO'} (confidence: ${((iso.confidence||0)*100).toFixed(0)}%)` },
    { icon: '⚖️', text: `<span class="step-highlight">Composite Score</span> — Weighted sum of ${Object.keys(detection.indicator_contributions||{}).length} indicators → Score: <span class="step-highlight">${score.toFixed(1)}/100</span>` },
    { icon: '🎯', text: `<span class="step-highlight">Alert Classification</span> — Crisis level: <span class="step-highlight" style="color:${detection.alert_level?.color}">${level}</span>` },
    { icon: '📈', text: `<span class="step-highlight">ARIMA Forecast</span> — Method: ${gf.method || 'linear'} | Trend: ${gf.trend?.direction || 'stable'} | Critical ETA: ${gf.critical_date_estimate?.date || 'Not projected'}` },
    { icon: '💡', text: `<span class="step-highlight">Interventions</span> — ${status?.cycle_count > 0 ? `${(detection.alerts||[]).length} alerts generated, recommendations served` : 'Generating...'} ` },
    { icon: '✅', text: `<span class="step-highlight">Cycle #${status?.cycle_count || 0} Complete</span> — Next refresh in ${Math.round(POLL_INTERVAL/1000)}s | Agent status: ACTIVE` },
  ];

  container.innerHTML = steps.map(s =>
    `<div class="reasoning-step"><span class="step-icon">${s.icon}</span><span class="step-text">${s.text}</span></div>`
  ).join('');
}

// ─────────────────────────────────────────────
// UTILITY
// ─────────────────────────────────────────────
function animateNumber(el, from, to, decimals = 0) {
  const duration = 800;
  const start = performance.now();
  const step = (time) => {
    const progress = Math.min(1, (time - start) / duration);
    const eased = 1 - Math.pow(1 - progress, 3);
    const val = from + (to - from) * eased;
    el.textContent = val.toFixed(decimals);
    if (progress < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

function animateNumberEl(id, to, decimals = 0) {
  const el = document.getElementById(id);
  if (!el) return;
  const from = parseFloat(el.textContent) || 0;
  animateNumber(el, from, to, decimals);
}

function setBarWidth(id, pct) {
  const el = document.getElementById(id);
  if (el) el.style.width = Math.max(0, Math.min(100, pct)) + '%';
}

function showConnectionError() {
  document.getElementById('agentStatusText').textContent = 'Connection Error — Retrying...';
  document.querySelector('.pulse-dot').style.background = '#ef4444';
}

// ─────────────────────────────────────────────
// FLOATING AI CHAT WIDGET
// ─────────────────────────────────────────────
function toggleChat() {
  const container = document.getElementById('chatWidgetContainer');
  container.classList.toggle('open');
  if (container.classList.contains('open')) {
    document.getElementById('chatInput').focus();
    scrollToBottom();
  }
}

function handleChatKey(event) {
  if (event.key === 'Enter') {
    sendChatMessage();
  }
}

function sendQuickHint(text) {
  document.getElementById('chatInput').value = text;
  sendChatMessage();
}

async function sendChatMessage() {
  const input = document.getElementById('chatInput');
  const query = input.value.trim();
  if (!query) return;

  // Clear input
  input.value = '';

  // Append user message
  appendMessage(query, 'user-msg');
  scrollToBottom();

  // Show typing indicator
  const chatBody = document.getElementById('chatBody');
  const typingDiv = document.createElement('div');
  typingDiv.className = 'typing-indicator';
  typingDiv.id = 'chatTypingIndicator';
  typingDiv.innerHTML = '<span></span><span></span><span></span>';
  chatBody.appendChild(typingDiv);
  scrollToBottom();

  try {
    const resp = await fetch(API_BASE + '/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: query })
    });
    
    // Remove typing indicator
    document.getElementById('chatTypingIndicator')?.remove();

    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const data = await resp.json();
    
    // Append agent reply
    appendMessage(data.reply, 'agent-msg');
    scrollToBottom();
  } catch (err) {
    document.getElementById('chatTypingIndicator')?.remove();
    console.error('[Chat] Error:', err);
    appendMessage('Sorry, I am having trouble connecting to my knowledge base right now. Please try again.', 'agent-msg');
    scrollToBottom();
  }
}

function appendMessage(text, className) {
  const chatBody = document.getElementById('chatBody');
  const msgDiv = document.createElement('div');
  msgDiv.className = `chat-msg ${className}`;
  
  // Format basic markdown styling for chat response
  let formattedText = text
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/\n/g, '<br/>');
    
  msgDiv.innerHTML = formattedText;
  chatBody.appendChild(msgDiv);
}

function scrollToBottom() {
  const chatBody = document.getElementById('chatBody');
  chatBody.scrollTop = chatBody.scrollHeight;
}

// ─────────────────────────────────────────────
// AUTOMATED PRESENTATION TOUR
// ─────────────────────────────────────────────
let isTourRunning = false;

async function startTour() {
  if (isTourRunning) return;
  isTourRunning = true;

  const btnTour = document.getElementById('btnTour');
  const overlay = document.getElementById('tourOverlay');
  const badge = document.getElementById('tourStepBadge');
  const text = document.getElementById('tourStepText');
  
  btnTour.disabled = true;
  btnTour.textContent = '⏹️ Tour Playing';
  overlay.classList.add('active');

  const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
  let currentHighlight = null;

  function setHighlight(elIdOrClass) {
    if (currentHighlight) {
      currentHighlight.classList.remove('tour-highlight');
    }
    const el = typeof elIdOrClass === 'string' 
      ? (elIdOrClass.startsWith('.') ? document.querySelector(elIdOrClass) : document.getElementById(elIdOrClass))
      : elIdOrClass;
      
    if (el) {
      el.classList.add('tour-highlight');
      currentHighlight = el;
    } else {
      currentHighlight = null;
    }
  }

  function clearHighlight() {
    if (currentHighlight) {
      currentHighlight.classList.remove('tour-highlight');
      currentHighlight = null;
    }
  }

  try {
    // --- Step 1: Normal Baseline ---
    window.scrollTo({ top: 0, behavior: 'smooth' });
    badge.textContent = 'Step 1/7: Normal Baseline';
    text.textContent = 'Initializing the presentation. First, we load the Normal Baseline scenario where groundwater tables and supply levels are healthy.';
    setHighlight('scenarioSelect');
    document.getElementById('scenarioSelect').value = 'normal';
    await triggerSimulation('normal');
    await sleep(4000);

    // --- Step 2: Key Metrics ---
    badge.textContent = 'Step 2/7: Key Water Metrics';
    text.textContent = 'Here are the primary indicators: groundwater depth averages 11.5 meters, piped supply deficit is 0 MLD, and residents receive 16+ hours of supply.';
    setHighlight('metricsRow');
    const rowEl = document.getElementById('metricsRow');
    rowEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
    await sleep(4500);

    // --- Step 3: Trigger Warning Watch ---
    window.scrollTo({ top: 0, behavior: 'smooth' });
    badge.textContent = 'Step 3/7: Simulating Dry Spell';
    text.textContent = 'Let\'s simulate groundwater stress. Toggling to Warning Watch Mode...';
    setHighlight('scenarioSelect');
    document.getElementById('scenarioSelect').value = 'watch';
    await triggerSimulation('watch');
    await sleep(3500);
    
    // Highlight metrics again to show changes
    setHighlight('metricsRow');
    text.textContent = 'Notice the average groundwater depth drops to 16.5 meters and a minor piped deficit begins to register on the gauges.';
    await sleep(4500);

    // --- Step 4: ML Anomaly Detector ---
    badge.textContent = 'Step 4/7: Crisis Gauge & ML';
    text.textContent = 'The Z-score composite score climbs into the WATCH zone. Concurrently, the Isolation Forest ML model evaluates multivariate anomalies.';
    setHighlight('.gauge-panel');
    document.querySelector('.gauge-panel').scrollIntoView({ behavior: 'smooth', block: 'center' });
    await sleep(4500);

    // --- Step 5: Critical Crisis & Alerts ---
    window.scrollTo({ top: 0, behavior: 'smooth' });
    badge.textContent = 'Step 5/7: Critical Aquifer Crisis';
    text.textContent = 'Now triggering a Critical Aquifer Crisis. Aquifer levels breach the warning threshold.';
    setHighlight('scenarioSelect');
    document.getElementById('scenarioSelect').value = 'critical';
    await triggerSimulation('critical');
    await sleep(3000);

    // Highlight Alerts Panel
    setHighlight('.alerts-panel');
    document.querySelector('.alerts-panel').scrollIntoView({ behavior: 'smooth', block: 'center' });
    text.textContent = 'The system fires red Critical Alerts. The live feed advises GNIDA to seal unauthorized borewells and schedule water rationing.';
    await sleep(5000);

    // --- Step 6: Time Series Forecasting ---
    badge.textContent = 'Step 6/7: ARIMA Projections';
    text.textContent = 'Scroll to the forecast charts. The ARIMA model evaluates historical drawdowns to estimate when the 25m threshold will be breached.';
    setHighlight('.row3');
    document.querySelector('.row3').scrollIntoView({ behavior: 'smooth', block: 'center' });
    await sleep(5000);

    // --- Step 7: Chat with Gemini ---
    badge.textContent = 'Step 7/7: AI Chat Assistant';
    text.textContent = 'Let\'s open the AI Assistant Chat widget in the bottom corner.';
    clearHighlight();
    document.querySelector('.footer').scrollIntoView({ behavior: 'smooth' });
    
    // Open chat if not open
    const chatContainer = document.getElementById('chatWidgetContainer');
    if (!chatContainer.classList.contains('open')) {
      toggleChat();
    }
    setHighlight('chatWindow');
    await sleep(2500);

    // Simulate typing
    text.textContent = 'Asking the AI Agent: "What is the status of Sector Beta?"';
    const query = 'What is the status of Sector Beta?';
    const input = document.getElementById('chatInput');
    input.value = '';
    for (let char of query) {
      input.value += char;
      await sleep(60); // typing speed
    }
    await sleep(500);
    await sendChatMessage();
    
    text.textContent = 'The Gemini 2.5 Flash LLM connects directly to the live state and answers queries with real-time accuracy!';
    await sleep(6500);

    // --- Wrap up ---
    if (chatContainer.classList.contains('open')) {
      toggleChat();
    }
    clearHighlight();
    window.scrollTo({ top: 0, behavior: 'smooth' });
    badge.textContent = 'Tour Complete';
    text.textContent = 'Demo complete! You can run this live demo anytime. Use Win + Alt + R (Windows Game Bar) or OBS Studio to record it.';
    await sleep(4000);

  } catch (err) {
    console.error('Tour failed:', err);
  } finally {
    clearHighlight();
    overlay.classList.remove('active');
    btnTour.disabled = false;
    btnTour.textContent = '▶️ Run Demo';
    isTourRunning = false;
  }
}
