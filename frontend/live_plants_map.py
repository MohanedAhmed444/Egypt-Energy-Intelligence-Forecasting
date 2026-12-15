"""
Independent Live Power Plants & Energy Mix Map — Standalone Egypt-Only Dark Vector Map.

Completely separate from `egypt_grid_map.py` (which remains 100% untouched).
Features:
  - Standalone EGYPT-ONLY rendering (zero world map tiles, zero neighboring countries/cities)
  - Exact same dark visual style as the first map: glowing electric-cyan Egypt & Sinai
    outline, Nile River & Delta branches, subtle graticule, "MEDITERRANEAN SEA" & "RED SEA"
    labels over solid dark #0B0F17 / #0E1829 background
  - Strictly locked zoom/pan bounds to Egypt (`minZoom=6`, `maxBounds` + `maxBoundsViscosity=1.0`)
    with a "Reset View" button
  - All 56 color-coded pulsing power plant markers (Gas/Thermal, Oil/Mazut, Wind, Solar, Hydro)
  - Rich dark-themed mouse-hover tooltips (Capacity MW, Live Dispatch MW, National Share %,
    Utilization %, Annual Output TWh/yr, Fuel/Resource) + Live 24h Auto-Tick simulator
"""

from __future__ import annotations

import json
from typing import Any

from backend.theme import PALETTE, SOURCE_COLORS

# Exact standalone Egypt-only geographic coordinates (matching the first map's precision)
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


def build_live_plants_map_html(
    live_state: dict[str, Any],
    height: int = 620,
    selected_plant: str | None = None,
) -> str:
    """Return a self-contained Egypt-only Leaflet pulsing power plants map (zero world tiles)."""
    payload = json.dumps(
        {
            "state": live_state,
            "sourceColors": SOURCE_COLORS,
            "palette": PALETTE,
            "mainland": EGYPT_MAINLAND_POLY,
            "sinai": SINAI_POLY,
            "nile": NILE_RIVER_LINE,
            "rosetta": DELTA_ROSETTA_BRANCH,
            "damietta": DELTA_DAMIETTA_BRANCH,
            "selectedPlant": selected_plant or "",
        }
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 100%;
    height: {height}px;
    background: #070B12;
    color: #F8FAFC;
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
    overflow: hidden;
  }}
  #map-shell {{
    position: relative;
    width: 100%;
    height: {height}px;
    border: 1px solid #23324D;
    border-radius: 14px;
    overflow: hidden;
    background: radial-gradient(circle at 52% 44%, #0E1829 0%, #070B12 72%);
  }}
  #map {{
    width: 100%;
    height: 100%;
    background: transparent !important;
  }}
  .leaflet-container {{
    background: transparent !important;
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
  }}
  /* Glowing electric cyan Egypt landmass & Nile styling matching the first map */
  .egypt-land-poly {{
    filter: drop-shadow(0 0 9px rgba(56, 189, 248, 0.42));
  }}
  .nile-glow-line {{
    filter: drop-shadow(0 0 6px rgba(56, 189, 248, 0.48));
  }}
  .sea-label-icon {{
    background: transparent;
    border: none;
    color: rgba(148, 163, 184, 0.38);
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2.2px;
    white-space: nowrap;
    pointer-events: none;
    text-align: center;
  }}
  .leaflet-control-zoom a {{
    background: #121824 !important;
    color: #F8FAFC !important;
    border-color: #23324D !important;
  }}
  .leaflet-control-zoom a:hover {{
    background: #1E293B !important;
    color: #FF6B2B !important;
  }}

  /* Custom Glowing SVG Plant Markers */
  .plant-marker-wrap {{
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    pointer-events: auto;
    cursor: pointer;
  }}
  .plant-pulse-ring {{
    position: absolute;
    border-radius: 50%;
    border: 1.5px solid var(--mcolor);
    background: radial-gradient(circle, var(--mcolor-alpha) 0%, transparent 72%);
    animation: plantPulse var(--pulse-dur, 2.4s) ease-out infinite;
    pointer-events: none;
  }}
  .plant-svg-icon {{
    position: relative;
    z-index: 2;
    display: flex;
    align-items: center;
    justify-content: center;
    filter: drop-shadow(0 0 6px var(--mcolor)) drop-shadow(0 0 12px var(--mcolor-alpha));
    transition: transform 0.18s ease, filter 0.18s ease;
  }}
  .plant-svg-icon svg {{
    display: block;
    overflow: visible;
  }}
  .plant-marker-wrap:hover .plant-svg-icon {{
    transform: scale(1.28);
    filter: drop-shadow(0 0 9px #FFFFFF) drop-shadow(0 0 18px var(--mcolor));
  }}
  .plant-dim .plant-svg-icon {{
    opacity: 0.42;
    filter: drop-shadow(0 0 3px var(--mcolor-alpha));
  }}
  .plant-dim .plant-pulse-ring {{
    animation: none;
    opacity: 0.14;
  }}
  .plant-selected-halo {{
    position: absolute;
    z-index: 1;
    border-radius: 50%;
    border: 2.4px solid #FFFFFF;
    background: radial-gradient(circle, rgba(56, 189, 248, 0.28) 0%, transparent 72%);
    box-shadow: 0 0 14px rgba(56, 189, 248, 0.95), 0 0 24px rgba(255, 255, 255, 0.72);
    pointer-events: none;
  }}
  @keyframes plantPulse {{
    0% {{ transform: scale(0.72); opacity: 0.72; }}
    70% {{ transform: scale(1.75); opacity: 0.08; }}
    100% {{ transform: scale(1.95); opacity: 0; }}
  }}

  /* Rich Dark-Themed Hover Tooltip */
  .leaflet-tooltip.eehc-plant-tt {{
    background: rgba(11, 15, 23, 0.96) !important;
    border: 1px solid #2A3B59 !important;
    border-top: 3px solid var(--tt-accent, #FF6B2B) !important;
    border-radius: 12px !important;
    padding: 0 !important;
    color: #F8FAFC !important;
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.72) !important;
    min-width: 270px;
    max-width: 310px;
    white-space: normal !important;
  }}
  .leaflet-tooltip-top.eehc-plant-tt::before {{
    border-top-color: #2A3B59 !important;
  }}
  .tt-box {{
    padding: 11px 13px;
    font-size: 12px;
    line-height: 1.45;
  }}
  .tt-header {{
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 6px;
  }}
  .tt-name {{
    font-size: 13.5px;
    font-weight: 800;
    color: #F8FAFC;
    line-height: 1.25;
  }}
  .tt-gov {{
    font-size: 11px;
    color: #94A3B8;
    margin-top: 2px;
  }}
  .tt-pill {{
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 10.5px;
    font-weight: 700;
    white-space: nowrap;
    flex-shrink: 0;
  }}
  .tt-kpis {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 7px;
    margin: 8px 0;
  }}
  .tt-tile {{
    background: #121824;
    border: 1px solid #23324D;
    border-radius: 8px;
    padding: 6px 8px;
  }}
  .tt-tile-lbl {{
    font-size: 9.8px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: #94A3B8;
    font-weight: 600;
  }}
  .tt-tile-val {{
    font-size: 14px;
    font-weight: 800;
    font-variant-numeric: tabular-nums;
    margin-top: 1px;
  }}
  .tt-bar-bg {{
    height: 4px;
    background: #1E293B;
    border-radius: 999px;
    margin-top: 4px;
    overflow: hidden;
  }}
  .tt-bar-fill {{
    height: 100%;
    border-radius: 999px;
  }}
  .tt-meta {{
    display: flex;
    justify-content: space-between;
    font-size: 11.2px;
    color: #CBD5E1;
    padding: 2.5px 0;
    border-bottom: 1px dashed rgba(35, 50, 77, 0.65);
  }}
  .tt-meta:last-child {{ border-bottom: none; }}
  .tt-meta span:first-child {{ color: #94A3B8; }}
  .tt-meta strong {{ color: #F8FAFC; font-variant-numeric: tabular-nums; }}

  /* Floating Top-Left LIVE Telemetry HUD */
  .live-hud {{
    position: absolute;
    top: 14px;
    left: 54px;
    z-index: 900;
    background: rgba(11, 15, 23, 0.90);
    backdrop-filter: blur(10px);
    border: 1px solid #23324D;
    border-left: 3px solid #10B981;
    border-radius: 12px;
    padding: 10px 14px;
    min-width: 262px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
  }}
  .live-top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }}
  .live-badge {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.9px;
    color: #10B981;
  }}
  .live-dot {{
    width: 8px; height: 8px;
    border-radius: 50%;
    background: #10B981;
    box-shadow: 0 0 10px #10B981;
    animation: liveBlink 1.3s ease-in-out infinite;
  }}
  @keyframes liveBlink {{
    0%, 100% {{ opacity: 1; transform: scale(1); }}
    50% {{ opacity: 0.35; transform: scale(0.75); }}
  }}
  .live-clock {{
    font-size: 14px;
    font-weight: 800;
    color: #FF6B2B;
    font-variant-numeric: tabular-nums;
  }}
  .live-sub {{
    font-size: 11px;
    color: #94A3B8;
    margin-top: 3px;
  }}
  .live-sub b {{ color: #F8FAFC; }}
  .live-actions {{
    display: flex;
    gap: 6px;
    margin-top: 8px;
  }}
  .hud-btn {{
    background: #161E2E;
    color: #E2E8F0;
    border: 1px solid #2A3B59;
    border-radius: 7px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.16s ease;
  }}
  .hud-btn:hover, .hud-btn.active {{
    border-color: #FF6B2B;
    background: rgba(255, 107, 43, 0.22);
    color: #FFFFFF;
  }}

  /* Floating Bottom-Right Legend */
  .legend-hud {{
    position: absolute;
    bottom: 18px;
    right: 14px;
    z-index: 900;
    background: rgba(11, 15, 23, 0.90);
    backdrop-filter: blur(10px);
    border: 1px solid #23324D;
    border-radius: 12px;
    padding: 10px 13px;
    min-width: 235px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
  }}
  .leg-title {{
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #94A3B8;
    margin-bottom: 7px;
  }}
  .leg-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    font-size: 11.5px;
    margin-bottom: 5px;
  }}
  .leg-row:last-child {{ margin-bottom: 0; }}
  .leg-left {{
    display: flex;
    align-items: center;
    gap: 7px;
  }}
  .leg-icon {{
    width: 18px;
    height: 18px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }}
  .leg-icon svg {{
    display: block;
    overflow: visible;
  }}
  .leg-val {{
    font-variant-numeric: tabular-nums;
    font-weight: 700;
    color: #E2E8F0;
    font-size: 11px;
  }}
  .leg-hint {{
    margin-top: 7px;
    padding-top: 6px;
    border-top: 1px solid #1E293B;
    font-size: 10px;
    color: #64748B;
  }}
</style>
</head>
<body>
<div id="map-shell">
  <div id="map"></div>

  <div class="live-hud">
    <div class="live-top">
      <div class="live-badge"><span class="live-dot"></span>LIVE GRID TELEMETRY</div>
      <div class="live-clock" id="hudClock">--:00</div>
    </div>
    <div class="live-sub" id="hudSub"></div>
    <div class="live-actions">
      <button class="hud-btn" id="btnAutoTick">▶ Live 24h Auto-Tick</button>
      <button class="hud-btn" id="btnResetView">Reset View</button>
    </div>
  </div>

  <div class="legend-hud" id="legendHud"></div>
</div>

<script>
const CFG = {payload};
const STATE = CFG.state;
const SRC_COLORS = CFG.sourceColors;

let currentHour = STATE.hour;
let autoTickTimer = null;
let selectedPlant = CFG.selectedPlant || "";

// Strictly lock view, zoom, and pan bounds to Egypt ONLY (zero world map tiles)
const EGYPT_BOUNDS = L.latLngBounds([21.1, 23.6], [32.4, 38.2]);
const EGYPT_CENTER = [27.05, 31.15];
const INITIAL_ZOOM = 6;

const map = L.map("map", {{
  center: EGYPT_CENTER,
  zoom: INITIAL_ZOOM,
  minZoom: 6,
  maxZoom: 11,
  maxBounds: EGYPT_BOUNDS,
  maxBoundsViscosity: 1.0,
  zoomControl: true,
  attributionControl: false,
}});

// 1. Subtle dark geographic graticule (lat/lon grid strictly within Egypt view)
for (let lon = 24; lon <= 38; lon += 2) {{
  L.polyline([[21.0, lon], [32.5, lon]], {{
    color: "rgba(35, 50, 77, 0.30)",
    weight: 0.8,
    interactive: false,
  }}).addTo(map);
}}
for (let lat = 22; lat <= 32; lat += 2) {{
  L.polyline([[lat, 23.5], [lat, 38.5]], {{
    color: "rgba(35, 50, 77, 0.30)",
    weight: 0.8,
    interactive: false,
  }}).addTo(map);
}}

// 2. Standalone Egypt Mainland & Sinai Landmass — Glowing Electric Cyan Border on Dark Navy
L.polygon(CFG.mainland, {{
  color: "#38BDF8",
  weight: 1.8,
  opacity: 0.78,
  fillColor: "#0F172A",
  fillOpacity: 0.94,
  interactive: false,
  className: "egypt-land-poly",
}}).addTo(map);

L.polygon(CFG.sinai, {{
  color: "#38BDF8",
  weight: 1.8,
  opacity: 0.78,
  fillColor: "#0F172A",
  fillOpacity: 0.94,
  interactive: false,
  className: "egypt-land-poly",
}}).addTo(map);

// 3. Nile River & Delta Branches (matching first map)
L.polyline(CFG.nile, {{
  color: "rgba(56, 189, 248, 0.48)",
  weight: 2.3,
  lineCap: "round",
  lineJoin: "round",
  interactive: false,
  className: "nile-glow-line",
}}).addTo(map);

L.polyline(CFG.rosetta, {{
  color: "rgba(56, 189, 248, 0.40)",
  weight: 1.6,
  interactive: false,
}}).addTo(map);

L.polyline(CFG.damietta, {{
  color: "rgba(56, 189, 248, 0.40)",
  weight: 1.6,
  interactive: false,
}}).addTo(map);

// 4. Subtle Sea Labels ("MEDITERRANEAN SEA" & "RED SEA" ONLY — zero foreign cities/countries)
L.marker([31.95, 29.2], {{
  interactive: false,
  icon: L.divIcon({{
    className: "sea-label-icon",
    html: "MEDITERRANEAN SEA",
    iconSize: [180, 18],
    iconAnchor: [90, 9],
  }}),
}}).addTo(map);

L.marker([25.9, 36.1], {{
  interactive: false,
  icon: L.divIcon({{
    className: "sea-label-icon",
    html: '<div style="transform:rotate(38deg);">RED SEA</div>',
    iconSize: [100, 18],
    iconAnchor: [50, 9],
  }}),
}}).addTo(map);

const markersLayer = L.layerGroup().addTo(map);

function hexToRgba(hex, alpha) {{
  const h = (hex || "#FF6B2B").replace("#", "");
  const r = parseInt(h.substring(0, 2), 16) || 255;
  const g = parseInt(h.substring(2, 4), 16) || 107;
  const b = parseInt(h.substring(4, 6), 16) || 43;
  return `rgba(${{r}},${{g}},${{b}},${{alpha}})`;
}}

function periodLabel(h) {{
  if (h >= 18 && h <= 22) return "Evening Peak (18:00–22:00)";
  if (h <= 6) return "Off-Peak (00:00–06:00)";
  return "Daytime Load";
}}

function buildTooltipHtml(p, dispMw, natTotalMw) {{
  const sharePct = natTotalMw > 0 ? (dispMw / natTotalMw) * 100 : 0;
  const utilPct = p.capacity_mw > 0 ? (dispMw / p.capacity_mw) * 100 : 0;
  const col = p.color || "#FF6B2B";
  const barW = Math.max(0, Math.min(100, utilPct)).toFixed(0);
  const clockStr = String(currentHour).padStart(2, "0") + ":00";

  return `
    <div class="tt-box" style="--tt-accent:${{col}};">
      <div class="tt-header">
        <div>
          <div class="tt-name">⚡ ${{p.name}}</div>
          <div class="tt-gov">📍 ${{p.governorate}} Governorate</div>
        </div>
        <span class="tt-pill" style="background:${{hexToRgba(col, 0.2)}}; color:${{col}}; border:1px solid ${{col}};">
          ${{p.source_category}}
        </span>
      </div>

      <div class="tt-kpis">
        <div class="tt-tile">
          <div class="tt-tile-lbl">National Gen Share</div>
          <div class="tt-tile-val" style="color:${{col}};">${{sharePct.toFixed(2)}}%</div>
          <div style="font-size:10px; color:#94A3B8;">at ${{clockStr}} live</div>
        </div>
        <div class="tt-tile">
          <div class="tt-tile-lbl">Utilization / Load</div>
          <div class="tt-tile-val" style="color:#F8FAFC;">${{utilPct.toFixed(1)}}%</div>
          <div class="tt-bar-bg">
            <div class="tt-bar-fill" style="width:${{barW}}%; background:${{col}};"></div>
          </div>
        </div>
      </div>

      <div class="tt-meta">
        <span>Live Output / Dispatch</span>
        <strong style="color:${{col}};">${{dispMw.toLocaleString(undefined, {{maximumFractionDigits:1}})}} MW</strong>
      </div>
      <div class="tt-meta">
        <span>Installed Capacity</span>
        <strong>${{p.capacity_mw.toLocaleString(undefined, {{maximumFractionDigits:1}})}} MW</strong>
      </div>
      <div class="tt-meta">
        <span>Annual Output (${{p.annual_basis}})</span>
        <strong>${{p.annual_output_twh.toFixed(2)}} TWh/yr</strong>
      </div>
      <div class="tt-meta">
        <span>Fuel / Resource</span>
        <strong style="font-size:10.5px; color:#CBD5E1;">${{p.fuel_consumption}}</strong>
      </div>
    </div>`;
}}

const ICON_COLORS = {{
  Gas: "#F97316",
  Wind: "#10B981",
  Solar: "#F59E0B",
  Hydro: "#38BDF8",
  Oil: "#F43F5E",
}};

function getSourceIconSvg(fuel, size) {{
  const s = size || 24;
  if (fuel === "Gas") {{
    // Hexagonal shield outline + glowing Flame / Gas Turbine
    return `<svg width="${{s}}" height="${{s}}" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg">
      <polygon points="14,1.6 25,7.8 25,20.2 14,26.4 3,20.2 3,7.8" fill="#0B1120" fill-opacity="0.92" stroke="#F97316" stroke-width="2.1" stroke-linejoin="round"/>
      <path d="M14.4 6.2C14.4 6.2 18.8 10.1 18.8 14.3C18.8 17.2 16.6 19.6 14 19.6C11.4 19.6 9.2 17.2 9.2 14.3C9.2 12.6 10.1 11.0 11.1 9.9C11.1 11.2 11.8 12.0 12.4 12.2C12.2 10.2 13.0 7.9 14.4 6.2Z" fill="#F97316"/>
      <path d="M14.1 12.0C15.5 13.4 16.1 14.8 16.1 16.0C16.1 17.4 15.1 18.4 14.0 18.4C12.9 18.4 11.9 17.4 11.9 16.0C11.9 14.7 12.8 13.4 14.1 12.0Z" fill="#FEF08A"/>
    </svg>`;
  }}
  if (fuel === "Wind") {{
    // 3-Blade Wind Turbine in Emerald Green
    return `<svg width="${{s}}" height="${{s}}" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg">
      <circle cx="14" cy="14" r="12.2" fill="#0B1120" fill-opacity="0.88" stroke="#10B981" stroke-width="1.6" stroke-opacity="0.65"/>
      <line x1="14" y1="13" x2="14" y2="24.2" stroke="#A7F3D0" stroke-width="2.0" stroke-linecap="round"/>
      <line x1="10.8" y1="24.2" x2="17.2" y2="24.2" stroke="#10B981" stroke-width="2.0" stroke-linecap="round"/>
      <path d="M14 12.5 L12.3 4.2 Q14 2.8 15.6 4.2 Z" fill="#10B981"/>
      <path d="M14 12.5 L21.8 15.8 Q22.4 17.8 20.4 18.4 Z" fill="#10B981"/>
      <path d="M14 12.5 L6.2 15.8 Q5.6 17.8 7.6 18.4 Z" fill="#10B981"/>
      <circle cx="14" cy="12.6" r="2.2" fill="#ECFDF5" stroke="#10B981" stroke-width="1.2"/>
    </svg>`;
  }}
  if (fuel === "Solar") {{
    // Sunburst / Solar Ray in Gold/Amber
    return `<svg width="${{s}}" height="${{s}}" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg">
      <circle cx="14" cy="14" r="12.2" fill="#0B1120" fill-opacity="0.88" stroke="#F59E0B" stroke-width="1.5" stroke-opacity="0.55"/>
      <g stroke="#F59E0B" stroke-width="2.2" stroke-linecap="round">
        <line x1="14" y1="3.4" x2="14" y2="6.6"/>
        <line x1="14" y1="21.4" x2="14" y2="24.6"/>
        <line x1="3.4" y1="14" x2="6.6" y2="14"/>
        <line x1="21.4" y1="14" x2="24.6" y2="14"/>
        <line x1="6.5" y1="6.5" x2="8.8" y2="8.8"/>
        <line x1="19.2" y1="19.2" x2="21.5" y2="21.5"/>
        <line x1="21.5" y1="6.5" x2="19.2" y2="8.8"/>
        <line x1="8.8" y1="19.2" x2="6.5" y2="21.5"/>
      </g>
      <circle cx="14" cy="14" r="5.0" fill="#F59E0B"/>
      <circle cx="14" cy="14" r="2.5" fill="#FEF08A"/>
    </svg>`;
  }}
  if (fuel === "Hydro") {{
    // Water Droplet / Hydro Dam Wave in Electric Cyan-Blue
    return `<svg width="${{s}}" height="${{s}}" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M14 2.4 C14 2.4 22.8 12.0 22.8 17.6 C22.8 22.4 18.8 25.8 14 25.8 C9.2 25.8 5.2 22.4 5.2 17.6 C5.2 12.0 14 2.4 14 2.4 Z" fill="#0B1120" fill-opacity="0.92" stroke="#38BDF8" stroke-width="2.2" stroke-linejoin="round"/>
      <path d="M8.0 17.8 Q10.8 15.6 14 17.6 T20.0 17.4 C19.6 20.6 17.1 22.9 14 22.9 C10.9 22.9 8.4 20.7 8.0 17.8 Z" fill="#38BDF8"/>
      <path d="M9.6 15.0 Q11.8 13.5 14 14.9 T18.4 14.8" stroke="#E0F2FE" stroke-width="1.6" stroke-linecap="round" fill="none"/>
    </svg>`;
  }}
  // Oil / Mazut: Fuel Drop inside Sleek Diamond in Crimson/Rose
  return `<svg width="${{s}}" height="${{s}}" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg">
    <polygon points="14,1.8 26.2,14 14,26.2 1.8,14" fill="#0B1120" fill-opacity="0.92" stroke="#F43F5E" stroke-width="2.1" stroke-linejoin="round"/>
    <path d="M14 7.6 C14 7.6 18.2 12.4 18.2 15.4 C18.2 17.8 16.3 19.6 14 19.6 C11.7 19.6 9.8 17.8 9.8 15.4 C9.8 12.4 14 7.6 14 7.6 Z" fill="#F43F5E"/>
    <circle cx="12.8" cy="15.2" r="1.3" fill="#FFE4E6"/>
  </svg>`;
}}

function renderAtHour(h) {{
  currentHour = ((h % 24) + 24) % 24;
  const clockStr = String(currentHour).padStart(2, "0") + ":00";
  const natTotalMw = (STATE.hourly_totals_24h && STATE.hourly_totals_24h[currentHour])
    ? STATE.hourly_totals_24h[currentHour]
    : STATE.totals.total_dispatch_mw;

  document.getElementById("hudClock").textContent = clockStr;
  document.getElementById("hudSub").innerHTML =
    `<b>${{periodLabel(currentHour)}}</b> · ${{STATE.season}}<br>` +
    `National Dispatch: <b style="color:#F97316">${{(natTotalMw / 1000).toFixed(2)}} GW</b> · ` +
    `Showing <b>${{STATE.totals.visible_plants}}</b> / ${{STATE.totals.total_plants}} plants`;

  const legendSpecs = [
    ["Gas", "Natural Gas / Thermal"],
    ["Wind", "Wind Energy"],
    ["Solar", "Solar Energy"],
    ["Hydro", "Hydroelectric"],
    ["Oil", "Oil / Mazut"],
  ];
  let legHtml = `<div class="leg-title">Energy Sources · Live Mix (${{clockStr}})</div>`;
  for (const [k, label] of legendSpecs) {{
    const col = ICON_COLORS[k] || SRC_COLORS[k] || "#F97316";
    const mw = (STATE.hourly_by_source_24h && STATE.hourly_by_source_24h[k])
      ? STATE.hourly_by_source_24h[k][currentHour]
      : 0;
    const sh = natTotalMw > 0 ? (mw / natTotalMw) * 100 : 0;
    const dim = mw <= 0.1 ? "opacity:0.4;" : "";
    legHtml += `
      <div class="leg-row" style="${{dim}}">
        <div class="leg-left">
          <span class="leg-icon" style="filter:drop-shadow(0 0 4px ${{col}});">${{getSourceIconSvg(k, 17)}}</span>
          <span>${{label}}</span>
        </div>
        <span class="leg-val">${{Math.round(mw).toLocaleString()}} MW <span style="color:${{col}}">(${{sh.toFixed(1)}}%)</span></span>
      </div>`;
  }}
  legHtml += `<div class="leg-hint">Icon size = Installed MW · Click any station for dossier</div>`;
  document.getElementById("legendHud").innerHTML = legHtml;

  markersLayer.clearLayers();
  const visiblePlants = (STATE.plants || []).filter(p => p.visible);
  visiblePlants.sort((a, b) => b.capacity_mw - a.capacity_mw);

  for (const p of visiblePlants) {{
    const dispMw = (p.hourly_dispatch_24h && p.hourly_dispatch_24h[currentHour] !== undefined)
      ? p.hourly_dispatch_24h[currentHour]
      : p.dispatch_mw;
    const utilPct = p.capacity_mw > 0 ? (dispMw / p.capacity_mw) * 100 : 0;
    const col = ICON_COLORS[p.fuel] || p.color || "#F97316";
    const isSelected = selectedPlant && p.name === selectedPlant;

    // Scale custom SVG icon cleanly by installed capacity MW (20px -> 38px)
    const iconPx = Math.round(20 + Math.min(Math.sqrt(p.capacity_mw / 4800), 1.0) * 18);
    const wrapPx = iconPx + (isSelected ? 18 : 10);
    const pulseDur = (2.9 - Math.min(utilPct / 100, 1.0) * 1.1).toFixed(2) + "s";
    const dimClass = dispMw <= 1.0 && !isSelected ? "plant-dim" : "";
    const selHalo = isSelected
      ? `<div class="plant-selected-halo" style="width:${{iconPx + 12}}px; height:${{iconPx + 12}}px;"></div>`
      : "";

    const icon = L.divIcon({{
      className: "",
      iconSize: [wrapPx, wrapPx],
      iconAnchor: [wrapPx / 2, wrapPx / 2],
      html: `
        <div class="plant-marker-wrap ${{dimClass}}"
             style="width:${{wrapPx}}px; height:${{wrapPx}}px; --mcolor:${{col}}; --mcolor-alpha:${{hexToRgba(col, 0.42)}}; --pulse-dur:${{pulseDur}};">
          ${{selHalo}}
          <div class="plant-pulse-ring" style="width:${{iconPx}}px; height:${{iconPx}}px;"></div>
          <div class="plant-svg-icon" style="width:${{iconPx}}px; height:${{iconPx}}px;">${{getSourceIconSvg(p.fuel, iconPx)}}</div>
        </div>`,
    }});

    const marker = L.marker([p.lat, p.lon], {{
      icon: icon,
      zIndexOffset: isSelected ? 10000 : Math.round(5000 - p.capacity_mw),
    }});

    marker.bindTooltip(buildTooltipHtml(p, dispMw, natTotalMw), {{
      direction: "top",
      offset: [0, -Math.round(iconPx / 2) - 4],
      opacity: 1,
      className: "eehc-plant-tt",
    }});

    marker.on("click", () => {{
      selectedPlant = p.name;
      renderAtHour(currentHour);
      try {{
        window.parent.postMessage({{ type: "EEHC_SELECT_PLANT", plant: p.name }}, "*");
      }} catch (err) {{}}
    }});

    marker.addTo(markersLayer);
  }}
}}

renderAtHour(currentHour);

// Auto-Tick 24h Live Simulation toggle
const btnAuto = document.getElementById("btnAutoTick");
btnAuto.addEventListener("click", () => {{
  if (autoTickTimer) {{
    clearInterval(autoTickTimer);
    autoTickTimer = null;
    btnAuto.classList.remove("active");
    btnAuto.textContent = "▶ Live 24h Auto-Tick";
  }} else {{
    btnAuto.classList.add("active");
    btnAuto.textContent = "❚❚ Pause Live Tick";
    autoTickTimer = setInterval(() => {{
      renderAtHour((currentHour + 1) % 24);
    }}, 1350);
  }}
}});

document.getElementById("btnResetView").addEventListener("click", () => {{
  map.setView(EGYPT_CENTER, INITIAL_ZOOM);
}});
</script>
</body>
</html>
"""


_PLANTS_MAP_V2_JS = """
export default function(component) {
  const { parentElement, data, setTriggerValue } = component;
  const h = (data && data.height) ? data.height : 620;
  let iframe = parentElement.querySelector("iframe#eehc-live-plants-frame");
  if (!iframe) {
    iframe = document.createElement("iframe");
    iframe.id = "eehc-live-plants-frame";
    iframe.style.width = "100%";
    iframe.style.border = "0";
    iframe.style.borderRadius = "14px";
    iframe.style.display = "block";
    iframe.style.background = "#070B12";
    parentElement.appendChild(iframe);
  }
  iframe.style.height = h + "px";

  if (data && data.html && iframe.dataset.sig !== data.sig) {
    iframe.dataset.sig = data.sig;
    iframe.srcdoc = data.html;
  }

  const onMsg = (ev) => {
    if (ev && ev.data && ev.data.type === "EEHC_SELECT_PLANT" && ev.data.plant) {
      setTriggerValue("clicked_plant", ev.data.plant);
    }
  };
  window.addEventListener("message", onMsg);
  return () => {
    window.removeEventListener("message", onMsg);
  };
}
"""

_PLANTS_MAP_V2_COMPONENT = None


def _get_plants_map_v2_component():
    global _PLANTS_MAP_V2_COMPONENT
    if _PLANTS_MAP_V2_COMPONENT is None:
        import streamlit as st

        if hasattr(st.components, "v2"):
            _PLANTS_MAP_V2_COMPONENT = st.components.v2.component(
                "eehc_live_plants_map_bridge_v2",
                html='<div id="eehc-live-plants-root" style="width:100%;"></div>',
                js=_PLANTS_MAP_V2_JS,
                isolate_styles=False,
            )
    return _PLANTS_MAP_V2_COMPONENT


def render_interactive_live_plants_map(
    live_state: dict[str, Any],
    height: int = 620,
    selected_plant: str | None = None,
    key: str = "eehc_live_plants_map",
) -> str | None:
    """
    Mount the standalone Egypt-only pulsing Leaflet power plants map with bidirectional
    click-to-select support via Streamlit Components v2 (fallback to v1 if unavailable).
    Returns the clicked station name when a user clicks a marker on the map.
    """
    import hashlib
    import streamlit.components.v1 as components_v1

    map_html = build_live_plants_map_html(
        live_state,
        height=height,
        selected_plant=selected_plant,
    )
    comp = _get_plants_map_v2_component()
    if comp is not None:
        sig = hashlib.md5(map_html.encode("utf-8")).hexdigest()
        res = comp(
            data={"html": map_html, "height": height, "sig": sig},
            key=key,
            on_clicked_plant_change=lambda: None,
        )
        clicked = getattr(res, "clicked_plant", None)
        return str(clicked) if clicked else None

    components_v1.html(map_html, height=height + 12, scrolling=False)
    return None
