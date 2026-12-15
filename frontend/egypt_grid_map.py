"""
Interactive 60-FPS Animated Egypt National Electricity Grid & Energy Flow Map.

Renders an accurate geographic projection of Egypt (mainland, Sinai, Nile River,
Delta, Lake Nasser) in the exact EEHC Dark Executive palette with:
  - Animated glowing energy pulses flowing along 500kV/220kV corridors from
    real Egyptian power plants to all 27 governorates
  - Distinct color-coded energy sources (Gas/CCGT, Hydro, Solar, Wind, Oil)
  - Interactive hover tooltips & click-to-highlight for plants, governorates,
    and transmission corridors
  - Zero external tile dependency (instant load, works 100% offline)
"""

from __future__ import annotations

import json
from typing import Any

from backend.theme import PALETTE, SOURCE_COLORS

# Accurate simplified geographic polygons (lat, lon) for Egypt mainland, Sinai, Nile & Lake Nasser
EGYPT_MAINLAND_POLY = [
    [31.59, 25.15], [31.50, 26.00], [31.36, 27.24], [31.08, 28.45],
    [30.92, 29.00], [31.22, 29.92], [31.46, 30.36], [31.58, 31.08],
    [31.52, 31.83], [31.28, 32.30], [30.95, 32.35], [30.58, 32.30],
    [29.95, 32.55], [29.45, 32.62], [28.95, 32.68], [28.35, 33.08],
    [27.85, 33.55], [27.25, 33.85], [26.68, 33.95], [26.10, 34.28],
    [25.55, 34.62], [24.85, 34.95], [24.20, 35.42], [23.55, 35.50],
    [22.70, 36.15], [22.00, 36.88], [22.00, 33.20], [22.00, 31.35],
    [22.00, 28.50], [22.00, 25.00], [25.00, 25.00], [27.50, 25.00],
    [29.20, 24.95], [30.50, 24.75], [31.59, 25.15],
]

SINAI_POLY = [
    [31.28, 32.32], [31.18, 33.05], [31.16, 33.80], [31.32, 34.22],
    [30.80, 34.45], [30.15, 34.68], [29.50, 34.90], [29.00, 34.68],
    [28.50, 34.52], [27.85, 34.28], [27.72, 34.24], [28.05, 33.75],
    [28.55, 33.30], [29.10, 33.05], [29.60, 32.72], [29.96, 32.56],
    [30.60, 32.35], [31.28, 32.32],
]

NILE_RIVER_LINE = [
    [22.00, 31.35], [22.65, 31.88], [23.30, 32.65], [23.97, 32.88],
    [24.45, 32.92], [25.00, 32.87], [25.69, 32.64], [26.16, 32.72],
    [26.15, 32.05], [26.56, 31.70], [27.18, 31.18], [27.75, 30.84],
    [28.12, 30.75], [28.60, 30.82], [29.07, 31.10], [29.55, 31.26],
    [30.05, 31.23], [30.18, 31.14],
]

DELTA_ROSETTA_BRANCH = [
    [30.18, 31.14], [30.55, 30.84], [30.98, 30.72], [31.42, 30.38],
]

DELTA_DAMIETTA_BRANCH = [
    [30.18, 31.14], [30.55, 31.26], [31.05, 31.38], [31.48, 31.82],
]


def build_egypt_grid_map_html(grid_state: dict[str, Any], height: int = 680) -> str:
    """Return a self-contained HTML5 Canvas animated map widget for Egypt's power grid."""
    payload_json = json.dumps(
        {
            "state": grid_state,
            "mainland": EGYPT_MAINLAND_POLY,
            "sinai": SINAI_POLY,
            "nile": NILE_RIVER_LINE,
            "rosetta": DELTA_ROSETTA_BRANCH,
            "damietta": DELTA_DAMIETTA_BRANCH,
            "sourceColors": SOURCE_COLORS,
            "palette": PALETTE,
        }
    )

    return f"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: #070B12;
    color: #F8FAFC;
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
    overflow: hidden;
  }}
  #wrap {{
    position: relative;
    width: 100%;
    height: {height}px;
    background: radial-gradient(circle at 52% 42%, #0E1829 0%, #070B12 72%);
    border: 1px solid #23324D;
    border-radius: 14px;
    overflow: hidden;
  }}
  canvas {{
    width: 100%;
    height: 100%;
    display: block;
    cursor: grab;
  }}
  canvas:active {{ cursor: grabbing; }}

  /* Floating Top-Left HUD: Live Grid Clock & Controls */
  .hud-top-left {{
    position: absolute;
    top: 14px;
    left: 14px;
    background: rgba(11, 15, 23, 0.88);
    backdrop-filter: blur(10px);
    border: 1px solid #23324D;
    border-left: 3px solid #FF6B2B;
    border-radius: 12px;
    padding: 11px 15px;
    pointer-events: auto;
    min-width: 245px;
  }}
  .hud-title {{
    font-size: 13px;
    font-weight: 800;
    letter-spacing: 0.6px;
    color: #F8FAFC;
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .pulse-dot {{
    width: 8px; height: 8px; border-radius: 50%;
    background: #10B981;
    box-shadow: 0 0 8px #10B981;
    animation: blink 1.6s infinite;
  }}
  @keyframes blink {{
    0%, 100% {{ opacity: 1; transform: scale(1); }}
    50% {{ opacity: 0.45; transform: scale(0.8); }}
  }}
  .hud-meta {{
    font-size: 11.5px;
    color: #94A3B8;
    margin-top: 4px;
  }}
  .hud-meta strong {{ color: #FF6B2B; }}
  .hud-controls {{
    display: flex;
    gap: 6px;
    margin-top: 9px;
    flex-wrap: wrap;
  }}
  .hud-btn {{
    background: #161E2E;
    color: #E2E8F0;
    border: 1px solid #2A3B59;
    border-radius: 7px;
    padding: 4px 9px;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.16s ease;
  }}
  .hud-btn:hover, .hud-btn.active {{
    border-color: #FF6B2B;
    background: rgba(255, 107, 43, 0.22);
    color: #FFFFFF;
  }}

  /* Floating Top-Right Legend: Energy Sources */
  .hud-legend {{
    position: absolute;
    top: 14px;
    right: 14px;
    background: rgba(11, 15, 23, 0.88);
    backdrop-filter: blur(10px);
    border: 1px solid #23324D;
    border-radius: 12px;
    padding: 11px 14px;
    min-width: 215px;
  }}
  .legend-hdr {{
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #94A3B8;
    margin-bottom: 8px;
  }}
  .legend-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 11.5px;
    margin-bottom: 5px;
    gap: 10px;
  }}
  .legend-left {{
    display: flex;
    align-items: center;
    gap: 7px;
  }}
  .swatch {{
    width: 10px; height: 10px; border-radius: 50%;
    flex-shrink: 0;
  }}
  .legend-mw {{
    color: #CBD5E1;
    font-variant-numeric: tabular-nums;
    font-weight: 600;
    font-size: 11px;
  }}
  .legend-sep {{
    border-top: 1px solid #1E293B;
    margin: 7px 0;
  }}

  /* Floating Bottom-Left Selection / Hint Card */
  .hud-inspect {{
    position: absolute;
    bottom: 14px;
    left: 14px;
    background: rgba(11, 15, 23, 0.90);
    backdrop-filter: blur(10px);
    border: 1px solid #23324D;
    border-radius: 12px;
    padding: 10px 14px;
    max-width: 340px;
    font-size: 11.5px;
    color: #CBD5E1;
  }}
  .hud-inspect-title {{
    font-size: 12.5px;
    font-weight: 700;
    color: #F8FAFC;
    margin-bottom: 4px;
  }}

  /* Interactive Tooltip */
  #tooltip {{
    position: absolute;
    pointer-events: none;
    display: none;
    background: rgba(7, 11, 18, 0.96);
    border: 1px solid #FF6B2B;
    border-radius: 10px;
    padding: 9px 12px;
    font-size: 11.5px;
    color: #F8FAFC;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.6);
    max-width: 280px;
    z-index: 50;
    line-height: 1.45;
  }}
  .tt-badge {{
    display: inline-block;
    padding: 1px 7px;
    border-radius: 999px;
    font-size: 10px;
    font-weight: 700;
    margin-left: 5px;
    vertical-align: middle;
  }}
  .tt-row {{ color: #CBD5E1; }}
  .tt-row b {{ color: #FFFFFF; }}
</style>
</head>
<body>
<div id="wrap">
  <canvas id="gridCanvas"></canvas>

  <div class="hud-top-left">
    <div class="hud-title">
      <span class="pulse-dot"></span>
      <span>EGYPT NATIONAL GRID LIVE FLOW</span>
    </div>
    <div class="hud-meta" id="hudMeta"></div>
    <div class="hud-controls">
      <button class="hud-btn active" id="btnAnim">Pause Flow</button>
      <button class="hud-btn active" id="btnLabels">Labels</button>
      <button class="hud-btn" id="btnReset">Reset View</button>
    </div>
  </div>

  <div class="hud-legend" id="hudLegend"></div>

  <div class="hud-inspect" id="hudInspect">
    <div class="hud-inspect-title">Interactive Grid Inspector</div>
    <div>Hover any <b>Power Plant</b> (bolt diamond), <b>Governorate</b> (glowing ring), or <b>500/220 kV Flow Corridor</b>. Click a Governorate or Plant to isolate its energy connections. Scroll to zoom · Drag to pan.</div>
  </div>

  <div id="tooltip"></div>
</div>

<script>
const DATA = {payload_json};
const STATE = DATA.state;
const SRC_COLORS = DATA.sourceColors;

const canvas = document.getElementById("gridCanvas");
const ctx = canvas.getContext("2d");
const tooltip = document.getElementById("tooltip");
const hudMeta = document.getElementById("hudMeta");
const hudLegend = document.getElementById("hudLegend");
const hudInspect = document.getElementById("hudInspect");

let dpr = window.devicePixelRatio || 1;
let W = 1000, H = {height};

// Geographic bounding box for Egypt (padded slightly right so top-right legend never overlaps Sinai/Delta)
const LON_MIN = 23.6, LON_MAX = 39.2;
const LAT_MIN = 21.4, LAT_MAX = 32.3;

// Pan / Zoom state
let zoom = 1.0;
let panX = 0, panY = 0;
let isDragging = false;
let dragStartX = 0, dragStartY = 0;
let animRunning = true;
let showLabels = true;
let selectedNode = null; // {{ type: 'gov'|'plant', name: string }}
let hoveredItem = null;
let animTime = 0;

function resize() {{
  const rect = canvas.parentElement.getBoundingClientRect();
  W = rect.width;
  H = rect.height;
  canvas.width = W * dpr;
  canvas.height = H * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}}
resize();
window.addEventListener("resize", resize);

// Aspect-preserving Mercator-like projection centered in canvas
function project(lat, lon) {{
  const cosMid = Math.cos(27.0 * Math.PI / 180);
  const spanX = (LON_MAX - LON_MIN) * cosMid;
  const spanY = (LAT_MAX - LAT_MIN);
  const pad = 42;
  const scale = Math.min((W - pad * 2) / spanX, (H - pad * 2) / spanY) * zoom;
  const cx = W / 2 + panX;
  const cy = H / 2 + panY;
  const midLon = (LON_MIN + LON_MAX) / 2;
  const midLat = (LAT_MIN + LAT_MAX) / 2;
  const x = cx + (lon - midLon) * cosMid * scale;
  const y = cy - (lat - midLat) * scale;
  return [x, y];
}}

// Populate HUD header & legend
function initHUD() {{
  const s = STATE.summary;
  hudMeta.innerHTML =
    `Time: <strong>${{STATE.hour_label}}</strong> · ${{STATE.period}}<br>` +
    `Season: <b>${{STATE.season}}</b><br>` +
    `Demand: <strong>${{(s.national_demand_mw / 1000).toFixed(2)}} GW</strong> · Clean Share: <b style="color:#14B8A6">${{s.renewable_share_pct}}%</b>`;

  const srcMeta = [
    ["Gas", "Natural Gas / CCGT"],
    ["Hydro", "Hydroelectric (Nile)"],
    ["Solar", "Solar PV (Benban)"],
    ["Wind", "Wind (Red Sea)"],
    ["Oil", "Thermal Oil / Steam"],
  ];
  let html = `<div class="legend-hdr">Energy Sources (Live Dispatch)</div>`;
  for (const [k, label] of srcMeta) {{
    const mw = (s.source_breakdown_mw && s.source_breakdown_mw[k]) ? s.source_breakdown_mw[k] : 0;
    const col = SRC_COLORS[k] || "#FF6B2B";
    const dimmed = mw <= 0 ? "opacity:0.38;" : "";
    html += `
      <div class="legend-row" style="${{dimmed}}">
        <div class="legend-left">
          <span class="swatch" style="background:${{col}}; box-shadow: 0 0 8px ${{col}};"></span>
          <span>${{label}}</span>
        </div>
        <span class="legend-mw">${{Math.round(mw).toLocaleString()}} MW</span>
      </div>`;
  }}
  html += `
    <div class="legend-sep"></div>
    <div class="legend-row" style="font-size:10.5px; color:#94A3B8;">
      <span>◆ Power Plant Hub</span>
      <span>◉ Governorate Load</span>
    </div>
    <div class="legend-row" style="font-size:10.5px; color:#94A3B8; margin-bottom:0;">
      <span>━━ 500 kV Spine</span>
      <span>┈┈ 220 kV Feeder</span>
    </div>`;
  hudLegend.innerHTML = html;
}}
initHUD();

// Precompute Bezier control point for each flow corridor
function getFlowCurve(fl) {{
  const [x1, y1] = project(fl.from_lat, fl.from_lon);
  const [x2, y2] = project(fl.to_lat, fl.to_lon);
  const mx = (x1 + x2) / 2;
  const my = (y1 + y2) / 2;
  const dx = x2 - x1;
  const dy = y2 - y1;
  const dist = Math.hypot(dx, dy) || 1;
  // Subtle curvature perpendicular to corridor
  const curveAmt = Math.min(dist * 0.18, 42) * (fl.source === "Wind" ? -1 : 1);
  const cx = mx - (dy / dist) * curveAmt;
  const cy = my + (dx / dist) * curveAmt;
  return {{ x1, y1, cx, cy, x2, y2 }};
}}

function quadPoint(x1, y1, cx, cy, x2, y2, t) {{
  const mt = 1 - t;
  return [
    mt * mt * x1 + 2 * mt * t * cx + t * t * x2,
    mt * mt * y1 + 2 * mt * t * cy + t * t * y2,
  ];
}}

function drawPolygon(coords, fill, stroke, lineWidth, glowColor = null) {{
  ctx.save();
  ctx.beginPath();
  coords.forEach(([lat, lon], idx) => {{
    const [x, y] = project(lat, lon);
    if (idx === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }});
  ctx.closePath();
  if (fill) {{
    ctx.fillStyle = fill;
    ctx.fill();
  }}
  if (stroke) {{
    if (glowColor) {{
      ctx.shadowColor = glowColor;
      ctx.shadowBlur = 14;
    }}
    ctx.strokeStyle = stroke;
    ctx.lineWidth = lineWidth;
    ctx.stroke();
  }}
  ctx.restore();
}}

function drawPolyline(coords, stroke, lineWidth, glowColor = null) {{
  ctx.save();
  ctx.beginPath();
  coords.forEach(([lat, lon], idx) => {{
    const [x, y] = project(lat, lon);
    if (idx === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }});
  if (glowColor) {{
    ctx.shadowColor = glowColor;
    ctx.shadowBlur = 10;
  }}
  ctx.strokeStyle = stroke;
  ctx.lineWidth = lineWidth;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.stroke();
  ctx.restore();
}}

function isFlowRelevant(fl) {{
  if (!selectedNode) return true;
  if (selectedNode.type === "gov") return fl.to_governorate === selectedNode.name;
  if (selectedNode.type === "plant") return fl.from_plant === selectedNode.name;
  return true;
}}

function renderFrame() {{
  ctx.clearRect(0, 0, W, H);

  // 1. Subtle geographic graticule (lat/lon grid)
  ctx.save();
  ctx.strokeStyle = "rgba(35, 50, 77, 0.25)";
  ctx.lineWidth = 0.8;
  for (let lon = 25; lon <= 36; lon += 2) {{
    const [x1, y1] = project(LAT_MIN, lon);
    const [x2, y2] = project(LAT_MAX, lon);
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
  }}
  for (let lat = 22; lat <= 32; lat += 2) {{
    const [x1, y1] = project(lat, LON_MIN);
    const [x2, y2] = project(lat, LON_MAX);
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
  }}
  ctx.restore();

  // 2. Sea labels
  ctx.save();
  ctx.font = "600 11px Segoe UI, sans-serif";
  ctx.fillStyle = "rgba(148, 163, 184, 0.35)";
  ctx.textAlign = "center";
  const [medX, medY] = project(31.85, 29.5);
  ctx.fillText("MEDITERRANEAN SEA", medX, medY);
  const [redX, redY] = project(25.7, 35.85);
  ctx.save();
  ctx.translate(redX, redY);
  ctx.rotate(0.65);
  ctx.fillText("RED SEA", 0, 0);
  ctx.restore();
  ctx.restore();

  // 3. Egypt Mainland & Sinai Landmass with Glowing Electric Cyan Border
  drawPolygon(DATA.mainland, "rgba(15, 23, 42, 0.92)", "rgba(56, 189, 248, 0.65)", 1.6, "rgba(56, 189, 248, 0.45)");
  drawPolygon(DATA.sinai, "rgba(15, 23, 42, 0.92)", "rgba(56, 189, 248, 0.65)", 1.6, "rgba(56, 189, 248, 0.45)");

  // 4. Nile River & Delta Branches
  drawPolyline(DATA.nile, "rgba(56, 189, 248, 0.42)", 2.3, "rgba(56, 189, 248, 0.35)");
  drawPolyline(DATA.rosetta, "rgba(56, 189, 248, 0.36)", 1.6);
  drawPolyline(DATA.damietta, "rgba(56, 189, 248, 0.36)", 1.6);

  // 5. Animated Energy Transmission Corridors & Moving Energy Particles
  const flows = STATE.flows || [];
  for (let i = 0; i < flows.length; i++) {{
    const fl = flows[i];
    const rel = isFlowRelevant(fl);
    const isHov = hoveredItem && hoveredItem.type === "flow" && hoveredItem.idx === i;
    const {{ x1, y1, cx, cy, x2, y2 }} = getFlowCurve(fl);
    const col = fl.color || "#FF6B2B";
    const lineW = isHov ? 3.6 : (fl.voltage_kv >= 500 ? 2.1 : 1.35);

    ctx.save();
    ctx.globalAlpha = isHov ? 0.98 : (rel ? 0.42 : 0.08);
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.quadraticCurveTo(cx, cy, x2, y2);
    ctx.strokeStyle = col;
    ctx.lineWidth = lineW;
    if (fl.voltage_kv < 500) ctx.setLineDash([5, 4]);
    if (isHov || (selectedNode && rel)) {{
      ctx.shadowColor = col;
      ctx.shadowBlur = 12;
    }}
    ctx.stroke();
    ctx.restore();

    // Flowing glowing energy pulses along corridor
    if (rel) {{
      const numPulses = Math.max(2, Math.min(5, Math.ceil(fl.flow_mw / 240)));
      const speed = 0.0042 + Math.min(fl.flow_mw / 1600, 1.0) * 0.0038;
      for (let p = 0; p < numPulses; p++) {{
        const t = ((animTime * speed) + (p / numPulses) + (i * 0.13)) % 1.0;
        const [px, py] = quadPoint(x1, y1, cx, cy, x2, y2, t);
        const [tx, ty] = quadPoint(x1, y1, cx, cy, x2, y2, Math.max(0, t - 0.045));

        // Glowing tail streak
        ctx.save();
        const grad = ctx.createLinearGradient(tx, ty, px, py);
        grad.addColorStop(0, "rgba(255,255,255,0)");
        grad.addColorStop(1, col);
        ctx.strokeStyle = grad;
        ctx.lineWidth = isHov ? 4.0 : 2.6;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(tx, ty);
        ctx.lineTo(px, py);
        ctx.stroke();

        // Bright energy core photon
        ctx.shadowColor = col;
        ctx.shadowBlur = 10;
        ctx.fillStyle = "#FFFFFF";
        ctx.beginPath();
        ctx.arc(px, py, isHov ? 3.2 : 2.2, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }}
    }}
  }}

  // 6. All 27 Governorate Load Nodes
  const govs = STATE.governorates || [];
  const maxDemand = Math.max(...govs.map(g => g.demand_mw), 100);
  for (let i = 0; i < govs.length; i++) {{
    const g = govs[i];
    const [x, y] = project(g.lat, g.lon);
    const r = 4.2 + Math.sqrt(g.demand_mw / maxDemand) * 10.5;
    const isSel = selectedNode && selectedNode.type === "gov" && selectedNode.name === g.name;
    const isHov = hoveredItem && hoveredItem.type === "gov" && hoveredItem.idx === i;
    const pulse = (Math.sin(animTime * 0.055 + i) + 1) * 0.5;

    ctx.save();
    // Outer breathing halo
    ctx.beginPath();
    ctx.arc(x, y, r + 3 + pulse * 4, 0, Math.PI * 2);
    ctx.fillStyle = isSel || isHov ? "rgba(255, 107, 43, 0.28)" : "rgba(56, 189, 248, 0.14)";
    ctx.fill();

    // Inner load circle
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fillStyle = isSel || isHov ? "rgba(255, 107, 43, 0.85)" : "rgba(18, 24, 36, 0.92)";
    ctx.strokeStyle = isSel || isHov ? "#FFE055" : "#38BDF8";
    ctx.lineWidth = isSel || isHov ? 2.4 : 1.5;
    ctx.shadowColor = isSel || isHov ? "#FF6B2B" : "#38BDF8";
    ctx.shadowBlur = isSel || isHov ? 14 : 6;
    ctx.fill();
    ctx.stroke();

    // Center bright core
    ctx.beginPath();
    ctx.arc(x, y, 2.2, 0, Math.PI * 2);
    ctx.fillStyle = "#F8FAFC";
    ctx.fill();
    ctx.restore();

    // Governorate Labels (show major ones always, or all when zoomed)
    if (showLabels && (g.share_pct >= 2.8 || zoom >= 1.45 || isSel || isHov || ["Aswan","Luxor","Red Sea","Matrouh","New Valley","North Sinai","South Sinai","Port Said"].includes(g.name))) {{
      ctx.save();
      ctx.font = (isSel || isHov) ? "700 11.5px Segoe UI, sans-serif" : "600 10px Segoe UI, sans-serif";
      ctx.fillStyle = (isSel || isHov) ? "#FFFFFF" : "#CBD5E1";
      ctx.textAlign = "left";
      ctx.shadowColor = "#070B12";
      ctx.shadowBlur = 4;
      ctx.fillText(g.name, x + r + 5, y + 3.5);
      ctx.restore();
    }}
  }}

  // 7. Active Power Plant Markers (Glowing Diamonds colored by Energy Source)
  const plants = STATE.plants || [];
  for (let i = 0; i < plants.length; i++) {{
    const p = plants[i];
    if (!p.active || p.capacity_mw < 150) continue; // Keep map crisp by prioritizing utility-scale plants >=150 MW
    const [x, y] = project(p.lat, p.lon);
    const sz = 4.5 + Math.min(Math.sqrt(p.capacity_mw / 4800), 1.0) * 6.5;
    const isSel = selectedNode && selectedNode.type === "plant" && selectedNode.name === p.name;
    const isHov = hoveredItem && hoveredItem.type === "plant" && hoveredItem.idx === i;
    const col = p.color || "#FF6B2B";

    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(Math.PI / 4);
    ctx.shadowColor = col;
    ctx.shadowBlur = isSel || isHov ? 18 : 10;
    ctx.fillStyle = col;
    ctx.strokeStyle = isSel || isHov ? "#FFFFFF" : "#0B0F17";
    ctx.lineWidth = isSel || isHov ? 2.2 : 1.2;
    ctx.fillRect(-sz / 2, -sz / 2, sz, sz);
    ctx.strokeRect(-sz / 2, -sz / 2, sz, sz);
    ctx.restore();

    // Label key flagship complexes
    const flagship = p.capacity_mw >= 1600 || ["High Dam", "Zafarana", "Gabal El-Zeit Wind Complex", "Benban Solar Park Complex"].includes(p.name);
    if (showLabels && (flagship || zoom >= 1.65 || isSel || isHov)) {{
      ctx.save();
      ctx.font = "700 9.8px Segoe UI, sans-serif";
      ctx.fillStyle = col;
      ctx.textAlign = "right";
      ctx.shadowColor = "#070B12";
      ctx.shadowBlur = 5;
      const shortName = p.name.replace(" (Siemens CCGT)", "").replace(" Complex", "");
      ctx.fillText("⚡ " + shortName, x - sz - 3, y - 3);
      ctx.restore();
    }}
  }}
}}

function loop() {{
  if (animRunning) animTime += 1.0;
  renderFrame();
  requestAnimationFrame(loop);
}}
requestAnimationFrame(loop);

// Hit testing for hover & click
function hitTest(mx, my) {{
  // 1. Check flagship/active plants first
  const plants = STATE.plants || [];
  for (let i = 0; i < plants.length; i++) {{
    const p = plants[i];
    if (!p.active || p.capacity_mw < 150) continue;
    const [x, y] = project(p.lat, p.lon);
    if (Math.hypot(mx - x, my - y) <= 12) return {{ type: "plant", idx: i, item: p }};
  }}
  // 2. Check governorates
  const govs = STATE.governorates || [];
  for (let i = 0; i < govs.length; i++) {{
    const g = govs[i];
    const [x, y] = project(g.lat, g.lon);
    if (Math.hypot(mx - x, my - y) <= 15) return {{ type: "gov", idx: i, item: g }};
  }}
  // 3. Check flow corridors (sample 16 points along curve)
  const flows = STATE.flows || [];
  let bestFlow = null, bestD = 9;
  for (let i = 0; i < flows.length; i++) {{
    const fl = flows[i];
    const {{ x1, y1, cx, cy, x2, y2 }} = getFlowCurve(fl);
    for (let s = 1; s <= 15; s++) {{
      const [px, py] = quadPoint(x1, y1, cx, cy, x2, y2, s / 16);
      const d = Math.hypot(mx - px, my - py);
      if (d < bestD) {{
        bestD = d;
        bestFlow = {{ type: "flow", idx: i, item: fl }};
      }}
    }}
  }}
  return bestFlow;
}}

function updateTooltip(hit, mx, my) {{
  if (!hit) {{
    tooltip.style.display = "none";
    return;
  }}
  let html = "";
  if (hit.type === "plant") {{
    const p = hit.item;
    html = `
      <div><b>⚡ ${{p.name}}</b> <span class="tt-badge" style="background:${{p.color}}33; color:${{p.color}}; border:1px solid ${{p.color}};">${{p.fuel}}</span></div>
      <div class="tt-row">Installed Capacity: <b>${{p.capacity_mw.toLocaleString()}} MW</b></div>
      <div class="tt-row">Live Dispatch (${{STATE.hour_label}}): <b style="color:${{p.color}}">${{p.dispatch_mw.toLocaleString()}} MW</b> (${{p.utilization_pct}}%)</div>
      <div class="tt-row" style="margin-top:4px; color:#94A3B8; font-size:10.5px;">${{p.highlight}}</div>`;
  }} else if (hit.type === "gov") {{
    const g = hit.item;
    const srcs = (g.incoming_sources && g.incoming_sources.length) ? g.incoming_sources.join(", ") : "National Grid Mix";
    html = `
      <div><b>◉ ${{g.name}} Governorate</b></div>
      <div class="tt-row">Live Demand (${{STATE.hour_label}}): <b style="color:#FF6B2B">${{g.demand_mw.toLocaleString()}} MW</b></div>
      <div class="tt-row">National Share: <b>${{g.share_pct}}%</b> · Pop: <b>${{(g.population / 1e6).toFixed(2)}}M</b></div>
      <div class="tt-row">Avg Annual Load: <b>${{g.annual_gwh.toLocaleString()}} GWh/yr</b></div>
      <div class="tt-row">Grid Energy Sources: <b style="color:#14B8A6">${{srcs}}</b></div>`;
  }} else if (hit.type === "flow") {{
    const fl = hit.item;
    html = `
      <div><b>${{fl.corridor_label}}</b></div>
      <div class="tt-row">Route: <b>${{fl.from_plant}}</b> → <b>${{fl.to_governorate}}</b></div>
      <div class="tt-row">Source: <b style="color:${{fl.color}}">${{fl.source}}</b> · Voltage: <b>${{fl.voltage_kv}} kV</b></div>
      <div class="tt-row">Live Transfer: <b style="color:${{fl.color}}">${{fl.flow_mw.toLocaleString()}} MW</b> · Distance: <b>${{fl.distance_km}} km</b></div>`;
  }}
  tooltip.innerHTML = html;
  tooltip.style.display = "block";
  const tx = Math.min(mx + 16, W - 295);
  const ty = Math.min(my + 16, H - 140);
  tooltip.style.left = Math.max(10, tx) + "px";
  tooltip.style.top = Math.max(10, ty) + "px";
}}

canvas.addEventListener("mousemove", (e) => {{
  const rect = canvas.getBoundingClientRect();
  const mx = e.clientX - rect.left;
  const my = e.clientY - rect.top;
  if (isDragging) {{
    panX += mx - dragStartX;
    panY += my - dragStartY;
    dragStartX = mx;
    dragStartY = my;
    return;
  }}
  hoveredItem = hitTest(mx, my);
  canvas.style.cursor = hoveredItem ? "pointer" : "grab";
  updateTooltip(hoveredItem, mx, my);
}});

canvas.addEventListener("mousedown", (e) => {{
  const rect = canvas.getBoundingClientRect();
  isDragging = true;
  dragStartX = e.clientX - rect.left;
  dragStartY = e.clientY - rect.top;
  canvas._downX = dragStartX;
  canvas._downY = dragStartY;
}});

window.addEventListener("mouseup", (e) => {{
  if (!isDragging) return;
  isDragging = false;
  const rect = canvas.getBoundingClientRect();
  const mx = e.clientX - rect.left;
  const my = e.clientY - rect.top;
  if (Math.hypot(mx - canvas._downX, my - canvas._downY) < 5) {{
    const hit = hitTest(mx, my);
    if (hit && (hit.type === "gov" || hit.type === "plant")) {{
      if (selectedNode && selectedNode.type === hit.type && selectedNode.name === hit.item.name) {{
        selectedNode = null;
        hudInspect.innerHTML = `<div class="hud-inspect-title">Interactive Grid Inspector</div><div>Showing all active transmission flows across Egypt. Click any Governorate or Plant to isolate its energy supply corridors.</div>`;
      }} else {{
        selectedNode = {{ type: hit.type, name: hit.item.name }};
        if (hit.type === "gov") {{
          const g = hit.item;
          const srcs = (g.incoming_sources || []).join(" · ") || "National Grid Mix";
          hudInspect.innerHTML = `
            <div class="hud-inspect-title" style="color:#FF6B2B;">◉ Isolated: ${{g.name}} Governorate</div>
            <div>Demand at ${{STATE.hour_label}}: <b>${{g.demand_mw.toLocaleString()}} MW</b> (${{g.share_pct}}% of Egypt)</div>
            <div>Primary Sources Feeding ${{g.name}}: <b style="color:#14B8A6">${{srcs}}</b></div>
            <div style="color:#94A3B8; margin-top:3px;">Click again or press Reset View to show all corridors.</div>`;
        }} else {{
          const p = hit.item;
          hudInspect.innerHTML = `
            <div class="hud-inspect-title" style="color:${{p.color}};">⚡ Isolated: ${{p.name}}</div>
            <div>Source: <b>${{p.fuel}}</b> · Live Dispatch: <b>${{p.dispatch_mw.toLocaleString()}} MW</b> / ${{p.capacity_mw.toLocaleString()}} MW</div>
            <div>${{p.highlight}}</div>`;
        }}
      }}
    }}
  }}
}});

canvas.addEventListener("wheel", (e) => {{
  e.preventDefault();
  const factor = e.deltaY < 0 ? 1.12 : 0.89;
  zoom = Math.max(0.85, Math.min(3.5, zoom * factor));
}}, {{ passive: false }});

document.getElementById("btnAnim").addEventListener("click", (e) => {{
  animRunning = !animRunning;
  e.target.textContent = animRunning ? "Pause Flow" : "Resume Flow";
  e.target.classList.toggle("active", animRunning);
}});
document.getElementById("btnLabels").addEventListener("click", (e) => {{
  showLabels = !showLabels;
  e.target.classList.toggle("active", showLabels);
}});
document.getElementById("btnReset").addEventListener("click", () => {{
  zoom = 1.0; panX = 0; panY = 0; selectedNode = null;
  hudInspect.innerHTML = `<div class="hud-inspect-title">Interactive Grid Inspector</div><div>Showing all active transmission flows across Egypt. Click any Governorate or Plant to isolate its energy supply corridors.</div>`;
}});
</script>
</body>
</html>
"""
