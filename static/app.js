const REFRESH_INTERVAL_MS = 5000;
let refreshInProgress = false;

async function loadDashboard() {
  if (refreshInProgress) return;
  refreshInProgress = true;
  setLiveStatus('Updating...', 'updating');
  try {
    const [readingsRes, alertsRes, statesRes, thresholdsRes] = await Promise.all([
      fetch('/api/readings?limit=20', {cache: 'no-store'}),
      fetch('/api/alerts?limit=10', {cache: 'no-store'}),
      fetch('/api/sensors/states', {cache: 'no-store'}),
      fetch('/api/thresholds', {cache: 'no-store'})
    ]);
    if (![readingsRes, alertsRes, statesRes, thresholdsRes].every(r => r.ok)) throw new Error('API request failed');
    const [readings, alerts, states, thresholds] = await Promise.all([
      readingsRes.json(), alertsRes.json(), statesRes.json(), thresholdsRes.json()
    ]);
    renderReadings(readings);
    renderAlerts(alerts);
    renderStates(states);
    renderThresholds(thresholds);
    setLiveStatus('Live', 'live');
  } catch (error) {
    console.error(error);
    setLiveStatus('Connection error', 'error');
  } finally { refreshInProgress = false; }
}

function renderReadings(readings) {
  document.getElementById('readingTable').innerHTML = readings.map(r => `
    <tr><td>${escapeHtml(r.sensor_id)}</td><td>${escapeHtml(r.location)}</td><td>${r.temperature}</td><td>${r.humidity}</td><td>${r.air_quality}</td><td>${r.noise}</td>
    <td class="status ${r.status === 'ALERT' ? 'alert' : 'normal'}">${r.status}</td>
    <td class="health ${String(r.sensor_state).toLowerCase()}">${r.sensor_state}</td></tr>`).join('');
  document.getElementById('readingCount').textContent = readings.length;
  document.getElementById('alertCount').textContent = readings.filter(r => r.status === 'ALERT').length;
  document.getElementById('latestLocation').textContent = readings[0]?.location || '--';
  document.getElementById('lastUpdated').textContent = readings.length ? `Latest record: ${readings[0].created_at}` : 'Waiting for data...';
}

function renderAlerts(alerts) {
  document.getElementById('alertTable').innerHTML = alerts.length ? alerts.map(a => `
    <tr><td>${escapeHtml(a.sensor_id)}</td><td>${escapeHtml(a.location)}</td><td>${escapeHtml(a.alert_type)}</td><td><span class="severity ${String(a.severity).toLowerCase()}">${a.severity}</span></td><td>${a.value ?? '--'}</td><td>${a.created_at}</td></tr>`).join('') : '<tr><td colspan="6">No alerts recorded.</td></tr>';
}

function renderStates(states) {
  const online = states.filter(s => s.sensor_state === 'ONLINE').length;
  const warning = states.filter(s => s.sensor_state === 'WARNING').length;
  const offline = states.filter(s => s.sensor_state === 'OFFLINE').length;
  document.getElementById('stateSummary').textContent = `${online} online • ${warning} warning • ${offline} offline`;
}

function renderThresholds(thresholds) {
  document.getElementById('thresholds').innerHTML = Object.entries(thresholds).map(([metric, limits]) => `
    <div class="threshold"><strong>${metric.replace('_', ' ')}</strong><span>${limits.min} – ${limits.max}</span></div>`).join('');
}

function setLiveStatus(text, state) {
  const status = document.getElementById('liveStatus');
  status.textContent = text;
  status.className = `live-status ${state}`;
}

async function simulateReading() {
  const button = document.getElementById('simulateBtn');
  button.disabled = true; button.textContent = 'Sending...';
  try {
    const response = await fetch('/api/readings', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        sensor_id: `SIM-${Math.floor(Math.random() * 900 + 100)}`,
        location: 'Computer Science Block',
        temperature: +(20 + Math.random() * 16).toFixed(2),
        humidity: +(30 + Math.random() * 55).toFixed(2),
        air_quality: +(40 + Math.random() * 160).toFixed(2),
        noise: +(35 + Math.random() * 60).toFixed(2)
      })
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    await loadDashboard();
  } catch (error) {
    console.error(error); setLiveStatus('Connection error', 'error'); alert('Unable to create sensor reading. Check the Flask server.');
  } finally { button.disabled = false; button.textContent = 'Simulate Reading'; }
}

function escapeHtml(value) { return String(value).replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c])); }

document.getElementById('simulateBtn').addEventListener('click', simulateReading);
loadDashboard();
setInterval(loadDashboard, REFRESH_INTERVAL_MS);
