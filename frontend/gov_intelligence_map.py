"""
Governorate Energy Intelligence — Custom Glowing SVG Map Component (27 Governorates).

Features:
  1. Real Egyptian 27-governorate administrative boundaries loaded locally from
     `eehc_web_app/data/egypt_governorates.geojson` (geoBoundaries ADM1 simplified)
     with thin glowing cyan internal borders and electric cyan outer coastline/borders.
  2. Custom glowing hexagonal lightning-bolt SVG markers color-coded across 3 tiers:
       - National Demand Nexus (>100k GWh): EEHC Orange (#FF6B1A) + double hexagonal halo
       - Major Urban Hub (50k – 100k GWh): Warm Gold/Amber (#F59E0B) + outer glow ring
       - Regional Hub (<50k GWh): Electric Cyan (#06B6D4) + subtle glow ring
  3. Top-left glassmorphic legend card (`GOVERNORATE ENERGY INTELLIGENCE`) with matching
     mini hexagonal lightning-bolt SVG icons.
  4. Collision-free directional labels around the Nile Delta & Nile Valley + sleek
     right-side vertical `6-FY Demand (GWh)` colorbar (`10k` → `50k` → `100k` → `150k+`).
  5. Bidirectional click-to-select via `st.components.v2.component` + rich dark glass hover tooltips.
"""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

APP_DIR = Path(__file__).resolve().parent.parent
GEOJSON_PATH = APP_DIR / "data" / "egypt_governorates.geojson"

# Map official geoBoundaries ADM1 shapeName -> EEHC Governorate Name
GEO_NAME_MAP: dict[str, str] = {
    "Al Sharqia Governorate": "Sharqia",
    "Alexandria Governorate": "Alexandria",
    "Aswan Governorate": "Aswan",
    "Asyut Governorate": "Asyut",
    "Beheira Governorate": "Beheira",
    "Beni Suef Governorate": "Beni Suef",
    "Cairo Governorate": "Cairo",
    "Dakahlia Governorate": "Dakahlia",
    "Damietta Governorate": "Damietta",
    "Faiyum Governorate": "Fayoum",
    "Gharbiyya Governorate": "Gharbia",
    "Giza Governorate": "Giza",
    "Ismailia Governorate": "Ismailia",
    "Kafr el-Sheikh Governorate": "Kafr El Sheikh",
    "Luxor Governate": "Luxor",
    "Matrouh Governorate": "Matrouh",
    "Minya Governate": "Minya",
    "Monufia Governorate": "Monufia",
    "New Valley Governorate": "New Valley",
    "North Sinai Governorate": "North Sinai",
    "Port Said Governorate": "Port Said",
    "Qalyubia Governorate": "Qalyubia",
    "Qena Governorate": "Qena",
    "Red Sea Governorate": "Red Sea",
    "Sohag Governorate": "Sohag",
    "South Sinai Governorate": "South Sinai",
    "Suez Governorate": "Suez",
}

# Hand-tuned collision-free label offsets (dx, dy, text-anchor, optional display_name, leader_line)
# Designed so all 27 governorate labels fan cleanly around the Nile Delta & Nile Valley
LABEL_OFFSETS: dict[str, tuple[int, int, str, str | None, bool]] = {
    "Matrouh": (0, 20, "middle", None, False),
    "Alexandria": (-22, -14, "end", None, True),
    "Beheira": (-32, 6, "end", None, True),
    "Kafr El Sheikh": (-10, -28, "end", "Kafr El-Sheikh", True),
    "Damietta": (10, -26, "start", None, True),
    "Port Said": (22, -12, "start", None, True),
    "North Sinai": (14, 14, "start", None, False),
    "Dakahlia": (30, -4, "start", None, True),
    "Gharbia": (-34, 19, "end", None, True),
    "Monufia": (-30, 31, "end", None, True),
    "Sharqia": (26, 4, "start", None, True),
    "Qalyubia": (22, 14, "start", None, True),
    "Ismailia": (20, -2, "start", None, True),
    "Suez": (18, 6, "start", None, False),
    "South Sinai": (14, -4, "start", None, False),
    "Cairo": (24, 18, "start", "Cairo", False),
    "Giza": (-24, 8, "end", None, True),
    "Fayoum": (-18, 4, "end", None, False),
    "Beni Suef": (16, 8, "start", None, False),
    "Minya": (-16, 4, "end", None, False),
    "Asyut": (16, 4, "start", "Assiut", False),
    "Sohag": (16, 4, "start", None, False),
    "Qena": (16, -2, "start", None, False),
    "Luxor": (16, 6, "start", None, False),
    "Red Sea": (16, 4, "start", None, False),
    "New Valley": (0, 20, "middle", None, False),
    "Aswan": (16, 4, "start", None, False),
}


@lru_cache(maxsize=1)
def _load_projected_egypt_svg_paths() -> list[dict[str, Any]]:
    """
    Load the real 27-governorate Egypt GeoJSON and project all polygon rings once
    into crisp SVG path strings on viewBox 0 0 920 620.
    """
    if not GEOJSON_PATH.exists():
        return []

    gj = json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))
    features = gj.get("features", [])

    # Geographic bounds for Egypt + padding for top-left legend & right colorbar
    # Map sits cleanly in x: [215 .. 785], y: [36 .. 586]
    lon_min, lon_max = 24.7, 36.9
    lat_min, lat_max = 21.8, 31.8

    # Aspect-ratio-preserving equirectangular projection at Egypt's mid-latitude (~27°N)
    cos_lat = 0.891
    geo_w = (lon_max - lon_min) * cos_lat
    geo_h = lat_max - lat_min
    box_w, box_h = 560.0, 540.0
    scale = min(box_w / geo_w, box_h / geo_h)
    offset_x = 225.0 + (box_w - geo_w * scale) / 2.0
    offset_y = 42.0 + (box_h - geo_h * scale) / 2.0

    def proj(lon: float, lat: float) -> tuple[float, float]:
        x = offset_x + (lon - lon_min) * cos_lat * scale
        y = offset_y + (lat_max - lat) * scale
        return round(x, 1), round(y, 1)

    def ring_to_path(ring: list[list[float]]) -> str:
        if len(ring) < 3:
            return ""
        pts = [proj(pt[0], pt[1]) for pt in ring]
        segs = [f"M{pts[0][0]},{pts[0][1]}"] + [f"L{x},{y}" for x, y in pts[1:]] + ["Z"]
        return "".join(segs)

    projected: list[dict[str, Any]] = []
    for feat in features:
        raw_name = str(feat.get("properties", {}).get("shapeName", ""))
        gov_name = GEO_NAME_MAP.get(raw_name, raw_name.replace(" Governorate", "").replace(" Governate", ""))
        geom = feat.get("geometry", {})
        gtype = geom.get("type")
        coords = geom.get("coordinates", [])
        d_parts: list[str] = []
        if gtype == "Polygon":
            for ring in coords:
                s = ring_to_path(ring)
                if s:
                    d_parts.append(s)
        elif gtype == "MultiPolygon":
            for poly in coords:
                for ring in poly:
                    s = ring_to_path(ring)
                    if s:
                        d_parts.append(s)
        if d_parts:
            projected.append({"governorate": gov_name, "d": " ".join(d_parts)})
    return projected


def _project_point(lon: float, lat: float) -> tuple[float, float]:
    """Exact same projection as `_load_projected_egypt_svg_paths()`."""
    lon_min, lon_max = 24.7, 36.9
    lat_min, lat_max = 21.8, 31.8
    cos_lat = 0.891
    geo_w = (lon_max - lon_min) * cos_lat
    geo_h = lat_max - lat_min
    box_w, box_h = 560.0, 540.0
    scale = min(box_w / geo_w, box_h / geo_h)
    offset_x = 225.0 + (box_w - geo_w * scale) / 2.0
    offset_y = 42.0 + (box_h - geo_h * scale) / 2.0
    x = offset_x + (lon - lon_min) * cos_lat * scale
    y = offset_y + (lat_max - lat) * scale
    return round(x, 1), round(y, 1)


def _tier_info(gwh: float) -> tuple[str, str, str, int]:
    """Return (tier_key, tier_label, hex_color, icon_size) for 6-FY Cumulative Demand."""
    if gwh > 100_000.0:
        return "nexus", "National Demand Nexus (>100k GWh)", "#FF6B1A", 30
    if gwh >= 50_000.0:
        return "urban", "Major Urban Hub (50k – 100k GWh)", "#F59E0B", 22
    return "regional", "Regional Hub (<50k GWh)", "#06B6D4", 17


def build_gov_intelligence_map_html(
    dir_df: pd.DataFrame,
    selected_gov: str,
    height: int = 530,
) -> str:
    """Build self-contained glowing SVG Governorate Energy Intelligence map HTML."""
    gov_paths = _load_projected_egypt_svg_paths()

    nodes: list[dict[str, Any]] = []
    for row in dir_df.to_dict(orient="records"):
        gname = str(row["Governorate"])
        gwh = float(row["Combined_Total_GWh"])
        twh = float(row["Combined_Total_TWh"])
        peak_mw = float(row["AllTime_Peak_MW"])
        growth_pct = float(row["Forecast_Growth_Pct"])
        share_pct = float(row["National_Share_Pct"])
        rank = int(row["Rank"])
        px, py = _project_point(float(row["Longitude"]), float(row["Latitude"]))
        tier_key, tier_label, color, size = _tier_info(gwh)
        dx, dy, anchor, disp_name, has_leader = LABEL_OFFSETS.get(gname, (14, 4, "start", None, False))
        nodes.append(
            {
                "governorate": gname,
                "display_name": disp_name or gname,
                "x": px,
                "y": py,
                "gwh": round(gwh, 1),
                "twh": round(twh, 1),
                "peak_mw": round(peak_mw, 1),
                "growth_pct": round(growth_pct, 2),
                "share_pct": round(share_pct, 2),
                "rank": rank,
                "tier_key": tier_key,
                "tier_label": tier_label,
                "color": color,
                "size": size,
                "dx": dx,
                "dy": dy,
                "anchor": anchor,
                "has_leader": has_leader,
            }
        )

    # Sort so smaller regional nodes draw first and Cairo (Nexus) draws cleanly on top
    nodes.sort(key=lambda n: n["gwh"])

    payload = json.dumps(
        {
            "paths": gov_paths,
            "nodes": nodes,
            "selectedGov": selected_gov,
        }
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 100%;
    height: {height}px;
    background: #0A0F1C;
    color: #F8FAFC;
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
    overflow: hidden;
  }}
  #map-root {{
    position: relative;
    width: 100%;
    height: {height}px;
    border-radius: 14px;
    border: 1px solid rgba(56, 189, 248, 0.22);
    background:
      radial-gradient(circle at 54% 40%, rgba(14, 34, 58, 0.72) 0%, rgba(10, 15, 28, 0.98) 65%),
      #0A0F1C;
    overflow: hidden;
  }}
  svg#egypt-svg {{
    width: 100%;
    height: 100%;
    display: block;
  }}
  .gov-poly {{
    fill: rgba(13, 28, 48, 0.86);
    stroke: rgba(56, 189, 248, 0.34);
    stroke-width: 0.95;
    stroke-linejoin: round;
    cursor: pointer;
    transition: fill 0.18s ease, stroke 0.18s ease;
  }}
  .gov-poly:hover {{
    fill: rgba(56, 189, 248, 0.18);
    stroke: rgba(56, 189, 248, 0.85);
    stroke-width: 1.35;
  }}
  .gov-poly.selected {{
    fill: rgba(249, 115, 22, 0.16);
    stroke: #F97316;
    stroke-width: 1.5;
  }}
  .egypt-outer-glow {{
    fill: none;
    stroke: #38BDF8;
    stroke-width: 1.65;
    stroke-opacity: 0.72;
    pointer-events: none;
    filter: drop-shadow(0 0 6px rgba(56, 189, 248, 0.65));
  }}
  .sea-lbl {{
    fill: rgba(148, 163, 184, 0.42);
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2.6px;
    pointer-events: none;
    user-select: none;
  }}
  .gov-node {{
    cursor: pointer;
  }}
  .gov-node .hex-group {{
    transition: transform 0.16s ease;
    transform-box: fill-box;
    transform-origin: center;
  }}
  .gov-node:hover .hex-group {{
    transform: scale(1.24);
  }}
  .gov-label {{
    fill: #CBD5E1;
    font-size: 9.8px;
    font-weight: 600;
    pointer-events: none;
    user-select: none;
    paint-order: stroke;
    stroke: rgba(10, 15, 28, 0.92);
    stroke-width: 2.6px;
    stroke-linejoin: round;
  }}
  .gov-label-cairo {{
    fill: #FFFFFF;
    font-size: 13.5px;
    font-weight: 800;
  }}
  .gov-label-cairo-sub {{
    fill: #E2E8F0;
    font-size: 10.5px;
    font-weight: 700;
  }}
  .leader-line {{
    stroke: rgba(148, 163, 184, 0.40);
    stroke-width: 0.75;
    pointer-events: none;
  }}
  /* Top-Left Glassmorphic Legend Card */
  .legend-card {{
    position: absolute;
    top: 14px;
    left: 14px;
    z-index: 20;
    background: rgba(15, 23, 42, 0.85);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(56, 189, 248, 0.26);
    border-radius: 12px;
    padding: 11px 14px;
    min-width: 222px;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45);
    pointer-events: none;
  }}
  .legend-title {{
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.85px;
    color: #F8FAFC;
    text-transform: uppercase;
  }}
  .legend-sub {{
    font-size: 9.8px;
    color: #94A3B8;
    margin-top: 2px;
    padding-bottom: 8px;
    margin-bottom: 8px;
    border-bottom: 1px solid rgba(56, 189, 248, 0.16);
  }}
  .legend-row {{
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 10.5px;
    color: #E2E8F0;
    font-weight: 600;
    margin-bottom: 6px;
  }}
  .legend-row:last-child {{ margin-bottom: 0; }}

  /* Right-Side Vertical Gradient Colorbar Card */
  .colorbar-card {{
    position: absolute;
    right: 14px;
    top: 50%;
    transform: translateY(-50%);
    z-index: 20;
    background: rgba(15, 23, 42, 0.84);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(56, 189, 248, 0.24);
    border-radius: 12px;
    padding: 11px 11px 12px 11px;
    display: flex;
    flex-direction: column;
    align-items: center;
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
    pointer-events: none;
  }}
  .cb-title {{
    font-size: 9.6px;
    font-weight: 800;
    color: #E2E8F0;
    text-align: center;
    line-height: 1.25;
    margin-bottom: 9px;
  }}
  .cb-body {{
    display: flex;
    align-items: stretch;
    gap: 7px;
  }}
  .cb-bar {{
    width: 11px;
    height: 185px;
    border-radius: 999px;
    border: 1px solid rgba(255, 255, 255, 0.16);
    background: linear-gradient(
      180deg,
      #FF6B1A 0%,
      #F97316 18%,
      #F59E0B 44%,
      #2DD4BF 68%,
      #38BDF8 86%,
      #06B6D4 100%
    );
    box-shadow: 0 0 10px rgba(249, 115, 22, 0.25);
  }}
  .cb-ticks {{
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    font-size: 9.6px;
    font-weight: 700;
    color: #CBD5E1;
    font-variant-numeric: tabular-nums;
  }}

  /* Floating Dark Glass Hover Tooltip */
  #gov-tooltip {{
    position: absolute;
    z-index: 40;
    display: none;
    pointer-events: none;
    background: rgba(10, 15, 28, 0.95);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(56, 189, 248, 0.42);
    border-top: 3px solid #FF6B1A;
    border-radius: 11px;
    padding: 10px 12px;
    min-width: 225px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.65);
  }}
  .tt-head {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
    margin-bottom: 4px;
  }}
  .tt-name {{
    font-size: 13px;
    font-weight: 800;
    color: #FFFFFF;
  }}
  .tt-rank {{
    font-size: 10px;
    font-weight: 700;
    color: #94A3B8;
  }}
  .tt-tier {{
    display: inline-block;
    font-size: 9.5px;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 999px;
    margin-bottom: 7px;
  }}
  .tt-row {{
    display: flex;
    justify-content: space-between;
    gap: 14px;
    font-size: 11px;
    padding: 2.5px 0;
    border-bottom: 1px dashed rgba(30, 41, 59, 0.85);
    font-variant-numeric: tabular-nums;
  }}
  .tt-row:last-of-type {{ border-bottom: none; }}
  .tt-row span:first-child {{ color: #94A3B8; }}
  .tt-row strong {{ color: #F8FAFC; }}
  .tt-hint {{
    margin-top: 5px;
    font-size: 9.5px;
    color: #64748B;
    font-style: italic;
  }}
</style>
</head>
<body>
<div id="map-root">
  <!-- Top-Left Glassmorphic Legend Card -->
  <div class="legend-card">
    <div class="legend-title">GOVERNORATE ENERGY INTELLIGENCE</div>
    <div class="legend-sub">27 Egyptian Governorates · 6-FY Cumulative Demand</div>
    <div class="legend-row">
      <svg width="16" height="16" viewBox="0 0 24 24">
        <polygon points="12,1.5 21,6.7 21,17.3 12,22.5 3,17.3 3,6.7" fill="rgba(255,107,26,0.22)" stroke="#FF6B1A" stroke-width="2"/>
        <polygon points="13.2,5.5 7.8,13.1 11.7,13.1 10.8,18.6 16.2,10.9 12.3,10.9" fill="#FEF08A"/>
      </svg>
      <span>National Demand Nexus (&gt;100k GWh)</span>
    </div>
    <div class="legend-row">
      <svg width="16" height="16" viewBox="0 0 24 24">
        <polygon points="12,1.5 21,6.7 21,17.3 12,22.5 3,17.3 3,6.7" fill="rgba(245,158,11,0.20)" stroke="#F59E0B" stroke-width="2"/>
        <polygon points="13.2,5.5 7.8,13.1 11.7,13.1 10.8,18.6 16.2,10.9 12.3,10.9" fill="#FEF3C7"/>
      </svg>
      <span>Major Urban Hub (50k - 100k GWh)</span>
    </div>
    <div class="legend-row">
      <svg width="16" height="16" viewBox="0 0 24 24">
        <polygon points="12,1.5 21,6.7 21,17.3 12,22.5 3,17.3 3,6.7" fill="rgba(6,182,212,0.20)" stroke="#38BDF8" stroke-width="2"/>
        <polygon points="13.2,5.5 7.8,13.1 11.7,13.1 10.8,18.6 16.2,10.9 12.3,10.9" fill="#E0F2FE"/>
      </svg>
      <span>Regional Hub (&lt;50k GWh)</span>
    </div>
  </div>

  <!-- Right-Side Vertical Gradient Colorbar Card -->
  <div class="colorbar-card">
    <div class="cb-title">6-FY Demand<br/>(GWh)</div>
    <div class="cb-body">
      <div class="cb-bar"></div>
      <div class="cb-ticks">
        <span>150k+</span>
        <span>100k</span>
        <span>50k</span>
        <span>10k</span>
      </div>
    </div>
  </div>

  <!-- Hover Tooltip -->
  <div id="gov-tooltip"></div>

  <!-- Interactive Vector SVG Map -->
  <svg id="egypt-svg" viewBox="0 0 920 620" preserveAspectRatio="xMidYMid meet">
    <defs>
      <filter id="glow-orange" x="-60%" y="-60%" width="220%" height="220%">
        <feGaussianBlur stdDeviation="4.5" result="blur"/>
        <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
      <filter id="glow-amber" x="-60%" y="-60%" width="220%" height="220%">
        <feGaussianBlur stdDeviation="3.2" result="blur"/>
        <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
      <filter id="glow-cyan" x="-60%" y="-60%" width="220%" height="220%">
        <feGaussianBlur stdDeviation="2.6" result="blur"/>
        <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
    </defs>
    <g id="layer-outer"></g>
    <g id="layer-polys"></g>
    <g id="layer-seas">
      <text x="485" y="42" text-anchor="middle" class="sea-lbl">MEDITERRANEAN SEA</text>
      <text x="728" y="348" text-anchor="middle" class="sea-lbl">RED SEA</text>
    </g>
    <g id="layer-leaders"></g>
    <g id="layer-nodes"></g>
    <g id="layer-labels"></g>
  </svg>
</div>

<script>
const CFG = {payload};
const SVG_NS = "http://www.w3.org/2000/svg";
let activeGov = CFG.selectedGov || "Cairo";
const nodeByGov = {{}};
for (const n of CFG.nodes) nodeByGov[n.governorate] = n;

const rootEl = document.getElementById("map-root");
const ttEl = document.getElementById("gov-tooltip");
const layerOuter = document.getElementById("layer-outer");
const layerPolys = document.getElementById("layer-polys");
const layerLeaders = document.getElementById("layer-leaders");
const layerNodes = document.getElementById("layer-nodes");
const layerLabels = document.getElementById("layer-labels");

function el(tag, attrs) {{
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs || {{}})) node.setAttribute(k, String(v));
  return node;
}}

function hexPoints(cx, cy, r) {{
  const pts = [];
  for (let i = 0; i < 6; i++) {{
    const a = (Math.PI / 180) * (60 * i - 90);
    pts.push(`${{(cx + r * Math.cos(a)).toFixed(1)}},${{(cy + r * Math.sin(a)).toFixed(1)}}`);
  }}
  return pts.join(" ");
}}

function boltPoints(cx, cy, r) {{
  const s = r / 11.5;
  const raw = [
    [1.4, -6.2], [-4.2, 1.3], [-0.3, 1.3],
    [-1.4, 6.4], [4.2, -1.2], [0.3, -1.2]
  ];
  return raw.map(([dx, dy]) => `${{(cx + dx * s).toFixed(1)}},${{(cy + dy * s).toFixed(1)}}`).join(" ");
}}

function showTooltip(govName, ev) {{
  const n = nodeByGov[govName];
  if (!n) return;
  const badgeBg = n.tier_key === "nexus" ? "rgba(255,107,26,0.18)" : (n.tier_key === "urban" ? "rgba(245,158,11,0.18)" : "rgba(6,182,212,0.18)");
  ttEl.style.borderTopColor = n.color;
  ttEl.innerHTML = `
    <div class="tt-head">
      <span class="tt-name">${{n.governorate}}</span>
      <span class="tt-rank">Rank #${{n.rank}} / 27</span>
    </div>
    <span class="tt-tier" style="color:${{n.color}}; background:${{badgeBg}}; border:1px solid ${{n.color}};">${{n.tier_label}}</span>
    <div class="tt-row"><span>6-FY Cumulative Demand</span><strong style="color:${{n.color}};">${{n.gwh.toLocaleString()}} GWh (${{n.twh.toFixed(1)}} TWh)</strong></div>
    <div class="tt-row"><span>All-Time Peak Load</span><strong style="color:#F59E0B;">${{n.peak_mw.toLocaleString()}} MW</strong></div>
    <div class="tt-row"><span>Forecast Growth (3-FY)</span><strong style="color:#10B981;">+${{n.growth_pct.toFixed(1)}}%</strong></div>
    <div class="tt-row"><span>National Grid Share</span><strong>${{n.share_pct.toFixed(2)}}%</strong></div>
    <div class="tt-hint">Click to inspect full governorate dossier</div>
  `;
  ttEl.style.display = "block";
  moveTooltip(ev);
}}

function moveTooltip(ev) {{
  const rect = rootEl.getBoundingClientRect();
  let left = ev.clientX - rect.left + 16;
  let top = ev.clientY - rect.top - 14;
  const tw = ttEl.offsetWidth || 235;
  const th = ttEl.offsetHeight || 155;
  if (left + tw > rect.width - 12) left = ev.clientX - rect.left - tw - 16;
  if (top + th > rect.height - 10) top = rect.height - th - 10;
  if (top < 10) top = 10;
  ttEl.style.left = left + "px";
  ttEl.style.top = top + "px";
}}

function hideTooltip() {{
  ttEl.style.display = "none";
}}

function selectGovernorate(govName) {{
  activeGov = govName;
  renderMap();
  try {{
    window.parent.postMessage({{ type: "EEHC_SELECT_GOV", governorate: govName }}, "*");
  }} catch (e) {{}}
}}

function renderMap() {{
  layerOuter.innerHTML = "";
  layerPolys.innerHTML = "";
  layerLeaders.innerHTML = "";
  layerNodes.innerHTML = "";
  layerLabels.innerHTML = "";

  // 1. Real 27-governorate outer glow + interactive administrative polygons
  for (const p of CFG.paths) {{
    layerOuter.appendChild(el("path", {{ d: p.d, class: "egypt-outer-glow" }}));
    const poly = el("path", {{
      d: p.d,
      class: "gov-poly" + (p.governorate === activeGov ? " selected" : ""),
      "data-gov": p.governorate,
    }});
    poly.addEventListener("mouseenter", (ev) => showTooltip(p.governorate, ev));
    poly.addEventListener("mousemove", moveTooltip);
    poly.addEventListener("mouseleave", hideTooltip);
    poly.addEventListener("click", () => selectGovernorate(p.governorate));
    layerPolys.appendChild(poly);
  }}

  // 2. Custom Glowing Hexagonal Lightning-Bolt Markers + Collision-Free Labels
  for (const n of CFG.nodes) {{
    const isSel = n.governorate === activeGov;
    const r = n.size * 0.56;
    const filterId = n.tier_key === "nexus" ? "url(#glow-orange)" : (n.tier_key === "urban" ? "url(#glow-amber)" : "url(#glow-cyan)");

    // Optional leader tick for dense Delta labels
    if (n.has_leader) {{
      const lx = n.x + (n.dx > 0 ? n.dx - 3 : (n.dx < 0 ? n.dx + 3 : 0));
      const ly = n.y + n.dy - 3;
      layerLeaders.appendChild(el("line", {{
        x1: n.x, y1: n.y, x2: lx, y2: ly, class: "leader-line"
      }}));
    }}

    const g = el("g", {{ class: "gov-node", "data-gov": n.governorate }});
    const hg = el("g", {{ class: "hex-group" }});

    // Concentric outer hexagonal halos
    if (n.tier_key === "nexus") {{
      hg.appendChild(el("polygon", {{
        points: hexPoints(n.x, n.y, r + 9.5),
        fill: "rgba(255, 107, 26, 0.14)",
        stroke: "rgba(255, 107, 26, 0.55)",
        "stroke-width": "1.2",
        filter: filterId,
      }}));
      hg.appendChild(el("polygon", {{
        points: hexPoints(n.x, n.y, r + 4.8),
        fill: "rgba(255, 107, 26, 0.24)",
        stroke: "#FF6B1A",
        "stroke-width": "1.5",
      }}));
    }} else if (n.tier_key === "urban") {{
      hg.appendChild(el("polygon", {{
        points: hexPoints(n.x, n.y, r + 4.8),
        fill: "rgba(245, 158, 11, 0.16)",
        stroke: "rgba(250, 204, 21, 0.55)",
        "stroke-width": "1.1",
        filter: filterId,
      }}));
    }} else {{
      hg.appendChild(el("polygon", {{
        points: hexPoints(n.x, n.y, r + 3.6),
        fill: "rgba(6, 182, 212, 0.14)",
        stroke: "rgba(56, 189, 248, 0.45)",
        "stroke-width": "0.9",
      }}));
    }}

    // Bright white selection halo when active
    if (isSel) {{
      hg.appendChild(el("polygon", {{
        points: hexPoints(n.x, n.y, r + 7.2),
        fill: "none",
        stroke: "#FFFFFF",
        "stroke-width": "2.1",
        filter: "url(#glow-cyan)",
      }}));
    }}

    // Core Hexagon + Lightning Bolt
    const coreFill = n.tier_key === "nexus" ? "#FF6B1A" : (n.tier_key === "urban" ? "rgba(245,158,11,0.34)" : "rgba(6,182,212,0.26)");
    const boltFill = n.tier_key === "nexus" ? "#FFFBEB" : (n.tier_key === "urban" ? "#FEF08A" : "#E0F2FE");
    hg.appendChild(el("polygon", {{
      points: hexPoints(n.x, n.y, r),
      fill: coreFill,
      stroke: isSel ? "#FFFFFF" : n.color,
      "stroke-width": n.tier_key === "nexus" ? "2.0" : "1.7",
      filter: filterId,
    }}));
    hg.appendChild(el("polygon", {{
      points: boltPoints(n.x, n.y, r),
      fill: boltFill,
    }}));

    g.appendChild(hg);
    g.addEventListener("mouseenter", (ev) => showTooltip(n.governorate, ev));
    g.addEventListener("mousemove", moveTooltip);
    g.addEventListener("mouseleave", hideTooltip);
    g.addEventListener("click", () => selectGovernorate(n.governorate));
    layerNodes.appendChild(g);

    // Directional Collision-Free Label
    if (n.governorate === "Cairo") {{
      const t1 = el("text", {{ x: n.x + n.dx, y: n.y + n.dy, "text-anchor": n.anchor, class: "gov-label gov-label-cairo" }});
      t1.textContent = "Cairo";
      const t2 = el("text", {{ x: n.x + n.dx, y: n.y + n.dy + 13, "text-anchor": n.anchor, class: "gov-label gov-label-cairo-sub" }});
      t2.textContent = `(${{n.twh.toFixed(1)}} TWh)`;
      layerLabels.appendChild(t1);
      layerLabels.appendChild(t2);
    }} else {{
      const lbl = el("text", {{
        x: n.x + n.dx,
        y: n.y + n.dy,
        "text-anchor": n.anchor,
        class: "gov-label",
      }});
      if (isSel) {{
        lbl.setAttribute("fill", "#FFFFFF");
        lbl.setAttribute("font-weight", "800");
      }}
      lbl.textContent = n.display_name;
      layerLabels.appendChild(lbl);
    }}
  }}
}}

renderMap();
</script>
</body>
</html>
"""


_GOV_MAP_V2_JS = """
export default function(component) {
  const { parentElement, data, setTriggerValue } = component;
  const h = (data && data.height) ? data.height : 530;
  let iframe = parentElement.querySelector("iframe#eehc-gov-intel-frame");
  if (!iframe) {
    iframe = document.createElement("iframe");
    iframe.id = "eehc-gov-intel-frame";
    iframe.style.width = "100%";
    iframe.style.border = "0";
    iframe.style.borderRadius = "14px";
    iframe.style.display = "block";
    iframe.style.background = "#0A0F1C";
    parentElement.appendChild(iframe);
  }
  iframe.style.height = h + "px";

  if (data && data.html && iframe.dataset.sig !== data.sig) {
    iframe.dataset.sig = data.sig;
    iframe.srcdoc = data.html;
  }

  const onMsg = (ev) => {
    if (ev && ev.data && ev.data.type === "EEHC_SELECT_GOV" && ev.data.governorate) {
      setTriggerValue("clicked_gov", ev.data.governorate);
    }
  };
  window.addEventListener("message", onMsg);
  return () => {
    window.removeEventListener("message", onMsg);
  };
}
"""

_GOV_MAP_V2_COMPONENT = None


def _get_gov_map_v2_component():
    global _GOV_MAP_V2_COMPONENT
    if _GOV_MAP_V2_COMPONENT is None:
        import streamlit as st

        if hasattr(st.components, "v2"):
            _GOV_MAP_V2_COMPONENT = st.components.v2.component(
                "eehc_gov_intelligence_map_v2",
                html='<div id="eehc-gov-intel-root" style="width:100%;"></div>',
                js=_GOV_MAP_V2_JS,
                isolate_styles=False,
            )
    return _GOV_MAP_V2_COMPONENT


def render_gov_intelligence_map(
    dir_df: pd.DataFrame,
    selected_gov: str,
    height: int = 530,
    key: str = "gov_intelligence_map",
) -> str | None:
    """
    Mount the glowing 27-governorate SVG intelligence map with bidirectional
    click-to-select via Streamlit Components v2.
    """
    import streamlit.components.v1 as components_v1

    map_html = build_gov_intelligence_map_html(dir_df, selected_gov=selected_gov, height=height)
    comp = _get_gov_map_v2_component()
    if comp is not None:
        sig = hashlib.md5(map_html.encode("utf-8")).hexdigest()
        res = comp(
            data={"html": map_html, "height": height, "sig": sig},
            key=key,
            on_clicked_gov_change=lambda: None,
        )
        clicked = getattr(res, "clicked_gov", None)
        return str(clicked) if clicked else None

    components_v1.html(map_html, height=height + 10, scrolling=False)
    return None
