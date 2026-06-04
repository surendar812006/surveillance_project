"""
dashboard/html_page.py  -  Self-contained dashboard HTML (no external deps)
"""

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Smart Surveillance Dashboard</title>
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg: #0d1117; --surface: #161b22; --border: #30363d;
    --accent: #00e5ff; --warn: #ff9800; --danger: #f44336;
    --success: #4caf50; --text: #e6edf3; --muted: #8b949e;
    --font: 'Segoe UI', system-ui, sans-serif;
  }
  body { background: var(--bg); color: var(--text); font-family: var(--font); min-height: 100vh; }

  header {
    display: flex; align-items: center; gap: 12px;
    padding: 14px 24px; background: var(--surface);
    border-bottom: 1px solid var(--border);
  }
  header h1 { font-size: 1.1rem; font-weight: 600; color: var(--accent); letter-spacing: .5px; }
  .badge {
    font-size: .7rem; padding: 2px 8px; border-radius: 20px;
    background: #003d50; color: var(--accent); border: 1px solid var(--accent);
    letter-spacing: .5px;
  }
  #system-time { margin-left: auto; font-size: .85rem; color: var(--muted); }

  .main { display: grid; grid-template-columns: 1fr 340px; gap: 0; height: calc(100vh - 57px); }

  /* ── video grid ── */
  .video-area { padding: 16px; overflow-y: auto; }
  .video-grid { display: grid; gap: 12px; }
  .cam-card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 8px; overflow: hidden;
  }
  .cam-header {
    display: flex; align-items: center; gap: 8px; padding: 8px 12px;
    background: #0d1117; border-bottom: 1px solid var(--border);
  }
  .cam-header span { font-size: .8rem; font-weight: 600; text-transform: uppercase; letter-spacing: .5px; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--success); animation: pulse 2s infinite; }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.4} }
  .cam-controls { display: flex; gap: 6px; margin-left: auto; }
  .ctrl-btn {
    font-size: .7rem; padding: 3px 10px; border-radius: 4px; cursor: pointer;
    border: 1px solid var(--border); background: transparent; color: var(--muted);
    transition: all .15s;
  }
  .ctrl-btn:hover { border-color: var(--accent); color: var(--accent); }
  .ctrl-btn.active { background: var(--accent); color: #000; border-color: var(--accent); }
  .cam-feed { width: 100%; display: block; background: #000; }
  .cam-stats {
    display: flex; gap: 16px; padding: 8px 12px; flex-wrap: wrap;
    border-top: 1px solid var(--border); font-size: .75rem; color: var(--muted);
  }
  .stat { display: flex; flex-direction: column; gap: 2px; }
  .stat-val { font-size: .9rem; font-weight: 600; color: var(--text); }

  /* ── side panel ── */
  .side { display: flex; flex-direction: column; border-left: 1px solid var(--border); }

  .panel { padding: 14px 16px; border-bottom: 1px solid var(--border); }
  .panel-title { font-size: .7rem; font-weight: 600; text-transform: uppercase;
                 letter-spacing: .8px; color: var(--muted); margin-bottom: 10px; }

  /* stats summary cards */
  .stat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .stat-card {
    background: var(--bg); border: 1px solid var(--border); border-radius: 6px;
    padding: 10px; display: flex; flex-direction: column; gap: 4px;
  }
  .stat-card .label { font-size: .65rem; color: var(--muted); text-transform: uppercase; letter-spacing: .5px; }
  .stat-card .value { font-size: 1.4rem; font-weight: 700; color: var(--accent); }
  .stat-card.warn .value { color: var(--warn); }
  .stat-card.danger .value { color: var(--danger); }

  /* alert feed */
  .alerts-panel { flex: 1; overflow: hidden; display: flex; flex-direction: column; }
  #alert-list { flex: 1; overflow-y: auto; padding: 6px 0; }
  .alert-item {
    display: flex; align-items: flex-start; gap: 8px;
    padding: 8px 16px; border-bottom: 1px solid var(--border);
    animation: fadeIn .3s ease;
    font-size: .8rem;
  }
  @keyframes fadeIn { from { opacity:0; transform: translateY(-4px); } to { opacity:1; transform: none; } }
  .alert-icon { font-size: 1rem; flex-shrink: 0; margin-top: 1px; }
  .alert-body { display: flex; flex-direction: column; gap: 2px; }
  .alert-type { font-weight: 600; font-size: .75rem; text-transform: uppercase; letter-spacing: .4px; }
  .alert-msg  { color: var(--muted); line-height: 1.4; }
  .alert-time { color: var(--border); font-size: .7rem; }
  .LOITERING    { color: var(--warn); }
  .ZONE_INTRUDE { color: var(--danger); }
  .CROWD_DENSE  { color: #ce93d8; }

  #no-alerts { text-align: center; color: var(--muted); font-size: .85rem; padding: 24px 0; }
</style>
</head>
<body>
<header>
  <div class="dot"></div>
  <h1>⬡ Smart Surveillance System</h1>
  <span class="badge">LIVE</span>
  <span id="system-time"></span>
</header>

<div class="main">
  <!-- video area -->
  <div class="video-area">
    <div class="video-grid" id="video-grid"></div>
  </div>

  <!-- side panel -->
  <div class="side">
    <div class="panel">
      <div class="panel-title">System Overview</div>
      <div class="stat-grid">
        <div class="stat-card"><span class="label">People</span><span class="value" id="tot-people">0</span></div>
        <div class="stat-card"><span class="label">Vehicles</span><span class="value" id="tot-vehicles">0</span></div>
        <div class="stat-card warn"><span class="label">Objects</span><span class="value" id="tot-objects">0</span></div>
        <div class="stat-card danger"><span class="label">Alerts</span><span class="value" id="tot-alerts">0</span></div>
      </div>
    </div>

    <div class="panel alerts-panel">
      <div class="panel-title" style="padding: 14px 16px 0;">Live Alerts</div>
      <div id="alert-list">
        <div id="no-alerts">No alerts yet — system is monitoring…</div>
      </div>
    </div>
  </div>
</div>

<script>
const CAM_IDS = __CAM_IDS__;
const heatmapState = {}, bgState = {};

function buildGrid() {
  const grid = document.getElementById('video-grid');
  const cols = CAM_IDS.length === 1 ? '1fr' : CAM_IDS.length <= 4 ? '1fr 1fr' : '1fr 1fr 1fr';
  grid.style.gridTemplateColumns = cols;

  CAM_IDS.forEach(id => {
    heatmapState[id] = false;
    bgState[id] = false;
    grid.innerHTML += `
      <div class="cam-card" id="card-${id}">
        <div class="cam-header">
          <div class="dot"></div>
          <span>${id}</span>
          <div class="cam-controls">
            <button class="ctrl-btn" id="hm-${id}" onclick="toggleHeatmap('${id}')">Heatmap</button>
            <button class="ctrl-btn" id="bg-${id}" onclick="toggleBG('${id}')">BG Mask</button>
          </div>
        </div>
        <img class="cam-feed" src="/stream/${id}" alt="${id} feed">
        <div class="cam-stats">
          <div class="stat"><span class="label">FPS</span><span class="stat-val" id="fps-${id}">–</span></div>
          <div class="stat"><span class="label">People</span><span class="stat-val" id="ppl-${id}">–</span></div>
          <div class="stat"><span class="label">Vehicles</span><span class="stat-val" id="veh-${id}">–</span></div>
          <div class="stat"><span class="label">GPU</span><span class="stat-val" id="gpu-${id}">–</span></div>
          <div class="stat"><span class="label">Status</span><span class="stat-val" id="sts-${id}">–</span></div>
        </div>
      </div>`;
  });
}

async function toggleHeatmap(id) {
  await fetch(`/api/toggle/heatmap/${id}`, {method:'POST'});
  heatmapState[id] = !heatmapState[id];
  document.getElementById(`hm-${id}`).classList.toggle('active', heatmapState[id]);
}

async function toggleBG(id) {
  await fetch(`/api/toggle/bgmask/${id}`, {method:'POST'});
  bgState[id] = !bgState[id];
  document.getElementById(`bg-${id}`).classList.toggle('active', bgState[id]);
}

async function pollStats() {
  try {
    const r = await fetch('/api/stats');
    const data = await r.json();
    let totP = 0, totV = 0, totO = 0, totA = 0;
    for (const [id, s] of Object.entries(data)) {
      totP += s.people || 0;
      totV += s.vehicles || 0;
      totO += s.total_objects || 0;
      totA += s.alerts_today || 0;
      const set = (sfx, val) => { const el = document.getElementById(sfx+'-'+id); if(el) el.textContent = val; };
      set('fps',  s.fps);
      set('ppl',  s.people);
      set('veh',  s.vehicles);
      set('gpu',  s.gpu);
      set('sts',  s.status);
    }
    document.getElementById('tot-people').textContent   = totP;
    document.getElementById('tot-vehicles').textContent = totV;
    document.getElementById('tot-objects').textContent  = totO;
    document.getElementById('tot-alerts').textContent   = totA;
  } catch(e) {}
}

function addAlert(evt) {
  const list = document.getElementById('alert-list');
  document.getElementById('no-alerts')?.remove();
  const icons = { LOITERING:'⏳', ZONE_INTRUDE:'🚨', CROWD_DENSE:'👥' };
  const div = document.createElement('div');
  div.className = 'alert-item';
  div.innerHTML = `
    <span class="alert-icon">${icons[evt.type] || '⚠️'}</span>
    <div class="alert-body">
      <span class="alert-type ${evt.type}">${evt.type.replace('_',' ')}</span>
      <span class="alert-msg">${evt.message}</span>
      <span class="alert-time">${evt.time}</span>
    </div>`;
  list.prepend(div);
  // keep list tidy
  while (list.children.length > 80) list.removeChild(list.lastChild);
}

function connectWS() {
  const ws = new WebSocket(`ws://${location.host}/ws/alerts`);
  ws.onmessage = e => addAlert(JSON.parse(e.data));
  ws.onclose   = () => setTimeout(connectWS, 3000);
}

function clock() {
  document.getElementById('system-time').textContent =
    new Date().toLocaleTimeString();
}

buildGrid();
connectWS();
setInterval(pollStats, 1500);
setInterval(clock, 1000);
clock();
</script>
</body>
</html>
"""
