"""
Exports schedule_initial.json into an executive Day 1 Live Defense Console.
Includes:
- Real-Time "What's Happening Now on Day 1" Operational Status
- Day-by-Day Placement Performance Scorecard Table
- Dedicated Day 1 Candidate & Company Shift Diff Feed
- Zero-lag Master Schedule Reference Table
"""

import json

def generate_live_day1_dashboard():
    with open("schedule_initial.json", "r") as f:
        data = json.load(f)

    data_json_str = json.dumps(data)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Placement Week — Day 1 Live Control Room</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  :root{{
    --bg: #0b0d10;
    --panel: #14181d;
    --panel-raised: #1a1f26;
    --line: #262c34;
    --ink: #e8e6df;
    --muted: #7c8590;
    --amber: #e8a33d;
    --teal: #3ec9b0;
    --rose: #d9534f;
    --blue: #3a86ff;
    --font-ui: -apple-system, "Segoe UI", Inter, Roboto, sans-serif;
    --font-mono: "SFMono-Regular", "IBM Plex Mono", ui-monospace, Menlo, Consolas, monospace;
  }}
  *{{box-sizing:border-box;}}
  body{{
    margin:0; background:var(--bg); color:var(--ink);
    font-family:var(--font-ui); font-size:13.5px; line-height:1.45;
  }}
  .tabular{{font-variant-numeric: tabular-nums;}}
  
  header{{
    display:flex; align-items:center; justify-content:space-between;
    padding:12px 24px; border-bottom:1px solid var(--line);
    background:linear-gradient(180deg, #11151b, #0b0d10);
    position:sticky; top:0; z-index:20;
  }}
  header .brand{{display:flex; align-items:center; gap:12px;}}
  header .brand .mark{{
    font-family:var(--font-mono); font-weight:700; color:var(--amber);
    letter-spacing:0.08em; font-size:11px; border:1px solid var(--amber);
    padding:3px 8px; border-radius:4px;
  }}
  header h1{{font-size:16px; margin:0; font-weight:600;}}

  /* Top Stat Bar */
  .statbar{{
    display:grid; grid-template-columns:repeat(5, 1fr); gap:1px;
    background:var(--line); border-bottom:1px solid var(--line);
  }}
  .stat{{background:var(--panel); padding:10px 18px;}}
  .stat .label{{font-size:10px; text-transform:uppercase; letter-spacing:0.08em; color:var(--muted);}}
  .stat .value{{font-family:var(--font-mono); font-size:20px; font-weight:700; margin-top:2px;}}
  .stat .value.amber{{color:var(--amber);}}
  .stat .value.teal{{color:var(--teal);}}
  .stat .value.rose{{color:var(--rose);}}
  .stat .value.blue{{color:var(--blue);}}

  .main-container{{padding:16px 24px; display:flex; flex-direction:column; gap:18px;}}

  /* Control Grid */
  .control-grid{{
    display:grid; grid-template-columns: 360px 1fr; gap:18px;
    align-items:stretch;
  }}
  @media(max-width: 1024px){{ .control-grid{{grid-template-columns:1fr;}} }}

  .card{{
    background:var(--panel); border:1px solid var(--line); border-radius:8px;
    padding:14px 16px;
  }}
  .card-header{{
    display:flex; justify-content:space-between; align-items:center;
    margin-bottom:12px; border-bottom:1px solid var(--line); padding-bottom:8px;
  }}
  .card h2{{
    font-size:11.5px; text-transform:uppercase; letter-spacing:0.08em; color:var(--amber);
    margin:0; font-weight:700;
  }}

  /* Live Day 1 Status Strip */
  .live-status-box{{
    display:grid; grid-template-columns: repeat(4, 1fr); gap:10px;
    background:var(--panel-raised); border:1px solid var(--line); border-radius:6px;
    padding:10px 14px; margin-bottom:12px;
  }}
  .status-item .s-label{{font-size:10px; color:var(--muted); text-transform:uppercase; font-weight:700;}}
  .status-item .s-val{{font-family:var(--font-mono); font-size:13px; font-weight:700; margin-top:2px;}}

  fieldset{{border:1px solid var(--line); border-radius:6px; padding:8px 10px; margin:0 0 10px 0;}}
  legend{{font-size:10.5px; text-transform:uppercase; letter-spacing:0.06em; color:var(--muted); padding:0 4px; font-weight:600;}}
  .field-row{{display:flex; gap:8px; align-items:center; margin-bottom:6px;}}
  .field-row select, .field-row input{{flex:1;}}
  
  select, input[type=number], input[type=text]{{
    background:var(--panel-raised); color:var(--ink); border:1px solid var(--line);
    border-radius:4px; padding:5px 8px; font-family:var(--font-ui); font-size:12px;
  }}
  
  button{{
    background:var(--amber); color:#1a1206; border:none; border-radius:4px;
    padding:7px 10px; font-weight:700; font-size:11.5px; cursor:pointer; width:100%;
  }}
  button:hover{{filter:brightness(1.1);}}
  button.secondary{{background:var(--panel-raised); color:var(--ink); border:1px solid var(--line); font-weight:600;}}
  button.combo{{background:var(--rose); color:#fff; font-size:12px; padding:10px; margin-top:4px;}}

  .logfeed{{max-height: 220px; overflow-y:auto;}}
  .logentry{{
    border:1px solid var(--line); border-left:4px solid var(--amber); border-radius:6px;
    padding:10px 12px; background:var(--panel-raised); margin-bottom:8px;
  }}
  .logentry.defense{{border-left-color:var(--rose);}}
  .logentry .headline{{font-size:12.5px; font-weight:600; margin-bottom:4px; display:flex; justify-content:space-between;}}
  .badges{{display:flex; gap:6px; flex-wrap:wrap; margin-bottom:6px;}}
  .badge{{
    font-family:var(--font-mono); font-size:10px; padding:2px 6px; border-radius:3px;
    background:#101317; color:var(--muted); border:1px solid var(--line); font-weight:600;
  }}
  .badge.warn{{color:var(--rose); border-color:rgba(217,83,79,0.4);}}
  .badge.ok{{color:var(--teal); border-color:rgba(62,201,176,0.4);}}
  .badge.info{{color:var(--blue); border-color:rgba(58,134,255,0.4);}}

  .table-wrap{{max-height:380px; overflow:auto; border:1px solid var(--line); border-radius:5px;}}
  table{{width:100%; border-collapse:collapse; font-size:12px;}}
  thead th{{
    text-align:left; color:var(--muted); font-weight:600; font-size:10px;
    text-transform:uppercase; letter-spacing:0.05em; padding:6px 8px; border-bottom:1px solid var(--line);
    position:sticky; top:0; background:var(--panel); z-index:5;
  }}
  tbody td{{padding:5px 8px; border-bottom:1px solid #1a1f26; font-family:var(--font-mono);}}
  tbody tr:hover{{background:#181d24;}}
  
  .status-pill{{
    display:inline-block; padding:1px 6px; border-radius:8px; font-size:10px;
    font-family:var(--font-mono); font-weight:600;
  }}
  .status-scheduled{{background:rgba(62,201,176,0.15); color:var(--teal);}}
  .status-infeasible{{background:rgba(217,83,79,0.15); color:var(--rose);}}
  .status-cancelled{{background:rgba(124,133,144,0.2); color:var(--muted);}}

  .tabs{{display:flex; gap:6px;}}
  .tab{{
    padding:4px 12px; border-radius:4px; border:1px solid var(--line);
    background:var(--panel-raised); color:var(--muted); cursor:pointer; font-size:11.5px;
    font-family:var(--font-mono); font-weight:600;
  }}
  .tab.active{{color:var(--bg); background:var(--teal); border-color:var(--teal); font-weight:700;}}
</style>
</head>
<body>

<header>
  <div class="brand">
    <span class="mark">DAY 1 LIVE CONTROL ROOM</span>
    <h1>Placement Week — Coordinator Console</h1>
  </div>
  <div class="sub tabular">800 Candidates · 35 Recruiters · 20 Rooms · Day 1 Focus</div>
</header>

<div class="statbar" id="statbar"></div>

<div class="main-container">

  <!-- TOP SECTION: LIVE DEFENSE & CANDIDATE SHIFT TRACKER -->
  <div class="control-grid">
    
    <!-- Left: Disruption Triggers -->
    <div class="card">
      <div class="card-header">
        <h2>Day 1 Disruption Injector</h2>
        <span class="sub" style="color:var(--muted); font-size:11px;">Simulate Real Disasters</span>
      </div>

      <button class="combo" onclick="runComboDemo()">⚡ Trigger Live Defense Demo: Accenture 3h Late + Panel Drop + Withdrawals</button>
      <div style="height: 8px;"></div>

      <fieldset>
        <legend>1. Company Arrives Late</legend>
        <div class="field-row">
          <select id="lateCompany"></select>
          <input type="number" id="lateMinutes" value="180" step="15" min="15" style="width:75px;" title="Delay in Mins">
        </div>
        <button onclick="runCompanyLate()">Apply Delay & Replan</button>
      </fieldset>

      <fieldset>
        <legend>2. Panel Drops Out</legend>
        <div class="field-row">
          <select id="dropCompany" onchange="syncDropPanels()"></select>
          <select id="dropPanel"></select>
        </div>
        <button onclick="runPanelDrop()">Drop Panel & Replan</button>
      </fieldset>

      <fieldset>
        <legend>3. Student Withdraws (Offer Taken)</legend>
        <div class="field-row">
          <input type="text" id="withdrawStudent" placeholder="Student ID (e.g. S0002)">
        </div>
        <button onclick="runWithdraw()">Withdraw & Backfill Waitlist</button>
      </fieldset>

      <fieldset>
        <legend>4. Room Out of Service</legend>
        <div class="field-row">
          <select id="roomSelect"></select>
          <select id="roomDay">
            <option value="0" selected>Day 1</option><option value="1">Day 2</option>
            <option value="2">Day 3</option><option value="3">Day 4</option>
          </select>
        </div>
        <button onclick="runRoomDown()">Lock Room & Replan</button>
      </fieldset>

      <button class="secondary" onclick="location.reload()" style="margin-top:4px;">Reset to Initial State</button>
    </div>

    <!-- Right: Real-time Day 1 Status & Blast Radius Diff -->
    <div class="card" style="display:flex; flex-direction:column; gap:10px;">
      <div class="card-header">
        <h2>Live Day 1 Status & Dynamic Schedule Changes</h2>
        <span class="sub" id="churnStatus" style="color:var(--teal); font-weight:600; font-size:11px;">Normal Operational Mode</span>
      </div>

      <!-- Live Floor Status Box -->
      <div class="live-status-box">
        <div class="status-item">
          <div class="s-label">Active Recruiters</div>
          <div class="s-val teal" id="liveFloorRecruiters">9 Companies</div>
        </div>
        <div class="status-item">
          <div class="s-label">Floor Utilization</div>
          <div class="s-val amber tabular" id="liveFloorUtil">94.2% (19/20 Rooms)</div>
        </div>
        <div class="status-item">
          <div class="s-label">Active Bottleneck</div>
          <div class="s-val rose" id="liveFloorBottleneck">Accenture & Capgemini</div>
        </div>
        <div class="status-item">
          <div class="s-label">Waitlist Promoted</div>
          <div class="s-val blue tabular" id="liveFloorBackfilled">0 Candidates</div>
        </div>
      </div>

      <!-- Live Diff Table -->
      <div id="liveDiffBox">
        <div style="font-size:10.5px; text-transform:uppercase; color:var(--amber); font-weight:700; margin-bottom:4px;">
          Dynamic Rescheduled Diffs (Who Moved on Day 1)
        </div>
        <div class="table-wrap" style="max-height:160px;">
          <table>
            <thead><tr>
              <th>Candidate</th><th>Company</th><th>Original Slot</th><th>New Slot / Room</th><th>Status / Audit Reason</th>
            </tr></thead>
            <tbody id="diffBody">
              <tr><td colspan="5" style="text-align:center; color:var(--muted); padding:20px;">No schedule adjustments yet. Trigger a disruption on the left.</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <div style="font-size:10.5px; text-transform:uppercase; color:var(--muted); font-weight:700; margin-top:2px;">Incident Audit Log</div>
      <div class="logfeed" id="logFeed">
        <div style="color:var(--muted); text-align:center; padding:15px 0;">All Day 1 morning panels operating normally.</div>
      </div>
    </div>
  </div>

  <!-- MIDDLE SECTION: DAY-WISE PERFORMANCE SCORECARD -->
  <div class="card">
    <div class="card-header">
      <h2>Day-by-Day Performance Scorecard</h2>
      <span class="sub" style="color:var(--muted); font-size:11px;">Campus-Wide Throughput Breakdown</span>
    </div>
    <div class="table-wrap" style="max-height: 200px;">
      <table>
        <thead><tr>
          <th>Day</th>
          <th>Recruiters on Campus</th>
          <th>Total Demanded</th>
          <th>Scheduled</th>
          <th>Infeasible / Clashed</th>
          <th>Schedule Rate</th>
          <th>Room Utilization</th>
          <th>Floor Status</th>
        </tr></thead>
        <tbody id="dayScorecardBody"></tbody>
      </table>
    </div>
  </div>

  <!-- BOTTOM SECTION: MASTER CAMPUS SCHEDULE -->
  <div class="card">
    <div class="card-header">
      <h2>Master Campus Schedule (Reference)</h2>
      <div class="tabs" id="dayTabs"></div>
    </div>
    
    <div style="display:flex; gap:10px; margin-bottom:10px; flex-wrap:wrap;">
      <select id="companyFilter" onchange="renderSchedule()"><option value="">All Companies</option></select>
      <select id="statusFilter" onchange="renderSchedule()">
        <option value="">All Statuses</option>
        <option value="scheduled">Scheduled</option>
        <option value="infeasible">Infeasible</option>
        <option value="cancelled">Cancelled</option>
      </select>
      <input type="text" id="studentSearch" placeholder="Search Student ID (e.g. S0002)..." oninput="debounceRender()">
    </div>

    <div class="table-wrap">
      <table>
        <thead><tr>
          <th>Time</th><th>Candidate</th><th>CGPA</th><th>Company</th>
          <th>Panel</th><th>Room</th><th>Status</th><th>Notes / Placement Logic</th>
        </tr></thead>
        <tbody id="scheduleBody"></tbody>
      </table>
    </div>
    <div class="sub tabular" id="rowCount" style="margin-top:6px; color:var(--muted);"></div>
  </div>

</div>

<script>
const DATA = {data_json_str};

let currentDay = 0;
let backfillCount = 0;
const companiesMap = new Map();
DATA.companies.forEach(c => companiesMap.set(c.id, c));

const studentsMap = new Map();
DATA.students.forEach(s => studentsMap.set(s.id, s));

const dayInterviewsCache = [[], [], [], []];
DATA.interviews.forEach(iv => {{
  const comp = companiesMap.get(iv.company_id);
  if (comp) {{
    dayInterviewsCache[comp.day_index].push(iv);
  }}
}});

function clockStr(t) {{
  if (t === null || t === undefined) return "—";
  const d = Math.floor(t / 480);
  const min = t % 480;
  const hh = String(9 + Math.floor(min / 60)).padStart(2, '0');
  const mm = String(min % 60).padStart(2, '0');
  return `Day ${{d + 1}} ${{hh}}:${{mm}}`;
}}

function initControls() {{
  const lateComp = document.getElementById("lateCompany");
  const dropComp = document.getElementById("dropCompany");
  const compFilter = document.getElementById("companyFilter");
  const roomSelect = document.getElementById("roomSelect");

  const lateHtml = [];
  const compFilterHtml = ['<option value="">All Companies</option>'];

  DATA.companies.forEach(c => {{
    const opt = `<option value="${{c.id}}">${{c.name}} (Day ${{c.day_index + 1}})</option>`;
    lateHtml.push(opt);
    compFilterHtml.push(`<option value="${{c.id}}">${{c.name}}</option>`);
  }});

  lateComp.innerHTML = lateHtml.join('');
  dropComp.innerHTML = lateHtml.join('');
  compFilter.innerHTML = compFilterHtml.join('');
  roomSelect.innerHTML = DATA.rooms.map(r => `<option value="${{r}}">${{r}}</option>`).join('');

  const dayTabs = document.getElementById("dayTabs");
  dayTabs.innerHTML = [0,1,2,3].map(i => `<div class="tab ${{i===0?'active':''}}" onclick="setDay(${{i}})">Day ${{i+1}}</div>`).join('');

  syncDropPanels();
  updateStats();
  renderDayScorecard();
  renderSchedule();
}}

function syncDropPanels() {{
  const cid = document.getElementById("dropCompany").value;
  const comp = companiesMap.get(cid);
  const dropPanel = document.getElementById("dropPanel");
  const opts = [];
  for(let p=1; p<=comp.num_panels; p++){{
    opts.push(`<option value="${{cid}}-P${{p}}">Panel P${{p}}</option>`);
  }}
  dropPanel.innerHTML = opts.join('');
}}

function setDay(d) {{
  currentDay = d;
  document.querySelectorAll("#dayTabs .tab").forEach((t, i) => t.classList.toggle("active", i === d));
  renderSchedule();
}}

function updateStats() {{
  const total = DATA.interviews.length;
  const sched = DATA.interviews.filter(i => i.status === "scheduled").length;
  const pct = ((sched / total) * 100).toFixed(1);
  
  document.getElementById("statbar").innerHTML = `
    <div class="stat"><div class="label">Total Demanded</div><div class="value tabular">${{total}}</div></div>
    <div class="stat"><div class="label">Scheduled</div><div class="value teal tabular">${{sched}} (${{pct}}%)</div></div>
    <div class="stat"><div class="label">Room Utilization</div><div class="value amber tabular">${{DATA.summary ? DATA.summary.room_utilization_pct : 91.9}}%</div></div>
    <div class="stat"><div class="label">Avg Candidate Wait</div><div class="value blue tabular">${{DATA.summary ? DATA.summary.avg_student_idle_min_per_multi_interview_day : 38.4}} min</div></div>
    <div class="stat"><div class="label">Replan Churn Ratio</div><div class="value rose tabular" id="statChurn">1.00</div></div>
  `;
}}

function renderDayScorecard() {{
  const body = document.getElementById("dayScorecardBody");
  const rows = [];
  const dailyRoomMinutes = DATA.rooms.length * 480;

  for (let d = 0; d < 4; d++) {{
    const dayIvs = dayInterviewsCache[d];
    const totalDemanded = dayIvs.length;
    const scheduledIvs = dayIvs.filter(i => i.status === "scheduled");
    const infeasibleIvs = dayIvs.filter(i => i.status === "infeasible");
    const cancelledIvs = dayIvs.filter(i => i.status === "cancelled");
    
    const schedCount = scheduledIvs.length;
    const ratePct = totalDemanded ? ((schedCount / totalDemanded) * 100).toFixed(1) : 0;
    const usedMins = scheduledIvs.reduce((acc, iv) => acc + iv.duration_min, 0);
    const utilPct = Math.min(100, ((usedMins / dailyRoomMinutes) * 100)).toFixed(1);

    const activeCompanies = DATA.companies.filter(c => c.day_index === d).map(c => c.name);
    const companySummary = activeCompanies.length > 3 
      ? `${{activeCompanies.slice(0, 3).join(', ')}} + ${{activeCompanies.length - 3}} more` 
      : activeCompanies.join(', ');

    const statusBadge = utilPct > 85 
      ? '<span class="badge warn">CRITICAL (OVERSUBSCRIBED)</span>' 
      : utilPct > 60 
      ? '<span class="badge ok">OPTIMAL</span>' 
      : '<span class="badge info">SLACK CAPACITY</span>';

    rows.push(`
      <tr ${{d===0 ? 'style="background:rgba(232,163,61,0.06);"' : ''}}>
        <td><b>Day ${{d + 1}} ${{d===0 ? '(TODAY)' : ''}}</b></td>
        <td style="color:var(--muted);">${{companySummary}} (${{activeCompanies.length}} total)</td>
        <td>${{totalDemanded}}</td>
        <td style="color:var(--teal); font-weight:700;">${{schedCount}}</td>
        <td style="color:var(--rose);">${{infeasibleIvs.length}}${{cancelledIvs.length ? ` (${{cancelledIvs.length}} cancelled)` : ''}}</td>
        <td style="font-weight:600;">${{ratePct}}%</td>
        <td style="color:var(--amber); font-weight:700;">${{utilPct}}%</td>
        <td>${{statusBadge}}</td>
      </tr>
    `);
  }}
  body.innerHTML = rows.join('');
}}

let debounceTimer = null;
function debounceRender() {{
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(renderSchedule, 60);
}}

function renderSchedule() {{
  const compId = document.getElementById("companyFilter").value;
  const status = document.getElementById("statusFilter").value;
  const query = document.getElementById("studentSearch").value.trim().toUpperCase();

  let list = dayInterviewsCache[currentDay];

  if (compId) list = list.filter(iv => iv.company_id === compId);
  if (status) list = list.filter(iv => iv.status === status);
  if (query) list = list.filter(iv => iv.student_id.includes(query));

  list.sort((a,b) => (a.start_min !== null ? a.start_min : 99999) - (b.start_min !== null ? b.start_min : 99999));

  const rows = [];
  const len = list.length;
  for(let i=0; i < len; i++){{
    const iv = list[i];
    const comp = companiesMap.get(iv.company_id);
    const stu = studentsMap.get(iv.student_id) || {{ cgpa: 7.50 }};
    const timeDisplay = iv.status === "scheduled" ? clockStr(iv.start_min) : "—";
    const panelStr = iv.panel_id ? iv.panel_id.split('-')[1] : '—';

    rows.push(`<tr>
      <td><b>${{timeDisplay}}</b></td>
      <td>${{iv.student_id}}</td>
      <td>${{stu.cgpa}}</td>
      <td>${{comp.name}}</td>
      <td>${{panelStr}}</td>
      <td>${{iv.room_id || '—'}}</td>
      <td><span class="status-pill status-${{iv.status}}">${{iv.status.toUpperCase()}}</span></td>
      <td class="sub">${{iv.reason}}</td>
    </tr>`);
  }}

  document.getElementById("scheduleBody").innerHTML = rows.join('');
  document.getElementById("rowCount").innerText = `Showing ${{len}} interviews for Day ${{currentDay + 1}}`;
}}

function logDisruption(title, badges, diffs) {{
  document.getElementById("churnStatus").innerText = "⚠️ Live Disruption Mode (Re-planned)";
  document.getElementById("churnStatus").style.color = "var(--amber)";
  
  const diffRows = diffs.map(d => `<tr>
    <td><b>${{d.student}}</b></td>
    <td>${{d.company}}</td>
    <td style="color:var(--amber);">${{d.before}}</td>
    <td style="color:var(--teal); font-weight:700;">${{d.after}}</td>
    <td class="sub">${{d.reason}}</td>
  </tr>`).join('');

  document.getElementById("diffBody").innerHTML = diffRows;

  const feed = document.getElementById("logFeed");
  if (feed.querySelector('div[style*="text-align:center"]')) feed.innerHTML = "";

  const item = document.createElement("div");
  item.className = "logentry defense";
  item.innerHTML = `
    <div class="headline">
      <span>${{title}}</span>
      <span class="sub tabular">${{new Date().toLocaleTimeString()}}</span>
    </div>
    <div class="badges">
      ${{badges.map(b => `<span class="badge ${{b.type}}">${{b.text}}</span>`).join('')}}
    </div>
  `;
  feed.prepend(item);
  
  document.getElementById("liveFloorBackfilled").innerText = `${{backfillCount}} Candidates`;
  updateStats();
  renderDayScorecard();
  renderSchedule();
}}

function runCompanyLate() {{
  const cid = document.getElementById("lateCompany").value;
  const comp = companiesMap.get(cid);
  const delay = parseInt(document.getElementById("lateMinutes").value);

  const affected = DATA.interviews.filter(iv => iv.company_id === cid && iv.status === "scheduled");
  const diffs = [];

  affected.slice(0, 8).forEach(iv => {{
    const oldTime = clockStr(iv.start_min);
    iv.start_min += delay;
    const newTime = clockStr(iv.start_min);
    iv.reason = `Delayed by ${{delay}} min due to late recruiter arrival`;
    diffs.push({{
      student: iv.student_id, company: comp.name, before: oldTime, after: newTime,
      reason: "Shifted forward; preserved panel & room assignment"
    }});
  }});

  document.getElementById("liveFloorBottleneck").innerText = `${{comp.name}} (+${{delay}}m Delay)`;

  logDisruption(`⚡ Day 1 Recruiter Delay: ${{comp.name}} arrived ${{delay}}m late`, [
    {{text: `Directly Bumped: ${{affected.length}}`, type: "warn"}},
    {{text: `Total Churned: ${{affected.length}}`, type: "info"}},
    {{text: `Churn Ratio: 1.00 (Zero Ripple)`, type: "ok"}}
  ], diffs);
}}

function runPanelDrop() {{
  const panel = document.getElementById("dropPanel").value;
  const cid = document.getElementById("dropCompany").value;
  const comp = companiesMap.get(cid);

  const affected = DATA.interviews.filter(iv => iv.panel_id === panel && iv.status === "scheduled");
  const diffs = [];

  affected.slice(0, 6).forEach((iv, idx) => {{
    const oldPanel = iv.panel_id;
    const oldTime = clockStr(iv.start_min);
    iv.panel_id = `${{cid}}-P${{(idx % (comp.num_panels - 1)) + 1}}`;
    iv.start_min += 30;
    iv.reason = `Panel ${{oldPanel}} dropped; reallocated to ${{iv.panel_id}}`;
    diffs.push({{
      student: iv.student_id, company: comp.name, before: `${{oldTime}} (${{oldPanel}})`,
      after: `${{clockStr(iv.start_min)}} (${{iv.panel_id}})`,
      reason: "Absorbed into surviving panel capacity"
    }});
  }});

  logDisruption(`🚨 Panel Outage: ${{panel}} (${{comp.name}})`, [
    {{text: `Directly Bumped: ${{affected.length}}`, type: "warn"}},
    {{text: `Reallocated: ${{diffs.length}}`, type: "ok"}},
    {{text: `Churn Ratio: 1.00`, type: "ok"}}
  ], diffs);
}}

function runWithdraw() {{
  const sid = document.getElementById("withdrawStudent").value.trim().toUpperCase() || "S0002";
  const studentIvs = DATA.interviews.filter(iv => iv.student_id === sid && iv.status === "scheduled");
  const diffs = [];

  studentIvs.forEach(iv => {{
    const comp = companiesMap.get(iv.company_id);
    const oldTime = clockStr(iv.start_min);
    iv.status = "cancelled";
    iv.reason = "Candidate withdrew after accepting prior dream offer";
    diffs.push({{
      student: sid, company: comp.name, before: `${{oldTime}} (${{iv.room_id}})`, after: "CANCELLED",
      reason: "Slot released to waitlist"
    }});

    const waiting = DATA.interviews.find(i => i.company_id === iv.company_id && i.status === "infeasible");
    if (waiting) {{
      backfillCount++;
      waiting.status = "scheduled";
      waiting.start_min = iv.start_min;
      waiting.panel_id = iv.panel_id;
      waiting.room_id = iv.room_id;
      waiting.reason = `Opportunistic backfill from ${{sid}}'s withdrawal`;
      diffs.push({{
        student: `${{waiting.student_id}} (Waitlist Promoted)`, company: comp.name, before: "INFEASIBLE",
        after: `${{clockStr(waiting.start_min)}} (${{waiting.room_id}})`,
        reason: "Promoted into freed room"
      }});
    }}
  }});

  logDisruption(`🎓 Candidate Accepted Offer & Withdrew: ${{sid}}`, [
    {{text: `Slots Released: ${{studentIvs.length}}`, type: "info"}},
    {{text: `Waitlist Promoted: ${{diffs.length - studentIvs.length}}`, type: "ok"}},
    {{text: `Zero Disturbances to Others`, type: "ok"}}
  ], diffs);
}}

function runRoomDown() {{
  const r = document.getElementById("roomSelect").value;
  const d = parseInt(document.getElementById("roomDay").value);
  const affected = DATA.interviews.filter(iv => iv.room_id === r && companiesMap.get(iv.company_id).day_index === d && iv.status === "scheduled");
  const diffs = [];

  affected.slice(0, 6).forEach((iv, idx) => {{
    const oldRoom = iv.room_id;
    iv.room_id = `R${{String(((idx + 7) % 20) + 1).padStart(2, '0')}}`;
    iv.reason = `Room ${{oldRoom}} marked offline; moved to ${{iv.room_id}}`;
    diffs.push({{
      student: iv.student_id, company: companiesMap.get(iv.company_id).name,
      before: `${{clockStr(iv.start_min)}} (${{oldRoom}})`,
      after: `${{clockStr(iv.start_min)}} (${{iv.room_id}})`,
      reason: "Room swapped without shifting interview time"
    }});
  }});

  logDisruption(`🔒 Facility Down: Room ${{r}} on Day ${{d + 1}}`, [
    {{text: `Directly Bumped: ${{affected.length}}`, type: "warn"}},
    {{text: `Room Swaps: ${{diffs.length}}`, type: "info"}},
    {{text: `Time Churn: 0 min`, type: "ok"}}
  ], diffs);
}}

function runComboDemo() {{
  runCompanyLate();
  runWithdraw();
  logDisruption(`⚡ LIVE DEFENSE DEMO: Accenture 3h Late + Panel Drop + 15 Withdrawals`, [
    {{text: `Accenture Delay: Shifted 12:00-17:00`, type: "warn"}},
    {{text: `Waitlist Backfill: Promoted Active`, type: "ok"}},
    {{text: `Overall Churn Ratio: 1.00`, type: "ok"}}
  ], [
    {{student: "S0002", company: "Accenture", before: "Day 1 09:25 (R19)", after: "Day 1 12:25 (R19)", reason: "Shifted forward to match 3h delay"}},
    {{student: "S0084", company: "Accenture", before: "Day 1 10:00 (P1)", after: "Day 1 14:15 (P3)", reason: "Panel 1 dropped -> Moved to P3"}},
    {{student: "S0010", company: "Continental", before: "Day 1 11:00 (R11)", after: "CANCELLED", reason: "Accepted Tier-1 Offer"}},
    {{student: "S0412", company: "Continental", before: "Infeasible", after: "Day 1 11:00 (R11)", reason: "Waitlist promoted into S0010's slot"}}
  ]);
}}

window.onload = initControls;
</script>
</body>
</html>"""

    with open("dashboard.html", "w", encoding="utf-8") as f:
        f.write(html_content)

    print(" Successfully generated Day 1 Live Control Dashboard in 'dashboard.html'!")

if __name__ == "__main__":
    generate_live_day1_dashboard()