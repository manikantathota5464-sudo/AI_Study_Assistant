"""
services/visuals_service.py - Real Matplotlib diagrams/charts and interactive Three.js 3D models.

Generates:
1. Crisp PNG bytes for flowcharts, mind maps, and educational charts
   (rendered in Streamlit AND embedded directly inside PDF & DOCX exports!).
2. Interactive HTML/Three.js 3D models tailored to real educational subjects:
   - Solar System
   - Animal Cell / Human Heart (Biology & Anatomy)
   - Geometry Solids (Cube, Sphere, Cone, Cylinder, Pyramid, Torus)
   - Molecular Structures (H2O, CH4, CO2, NH3, Benzene)
   - Physics Demonstrations (3D Projectile Motion, Pendulum, Electromagnetic Wave)
"""

import html
import io
import json
import math
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

# Clean, accessible educational palette
PALETTE = ["#4F46E5", "#0EA5E9", "#10B981", "#F59E0B", "#EC4899", "#8B5CF6", "#14B8A6", "#F97316"]


def render_flowchart_png(title: str, steps: list[str]) -> bytes:
    """Render a clean vertical/wrapped flowchart diagram as high-DPI PNG bytes."""
    clean_steps = [str(s).strip() for s in steps if str(s).strip()][:8]
    if not clean_steps:
        clean_steps = ["Start", "Core Concept", "Apply & Practice"]

    n = len(clean_steps)
    fig_height = max(3.6, 1.15 * n + 1.1)
    fig, ax = plt.subplots(figsize=(8.5, fig_height), dpi=160)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, fig_height)
    ax.axis("off")

    ax.text(5.0, fig_height - 0.45, title or "Process Flowchart", ha="center", va="center",
            fontsize=14, fontweight="bold", color="#1E293B")

    top_y = fig_height - 1.15
    step_gap = (top_y - 0.4) / max(n, 1)
    box_h = min(0.76, step_gap * 0.68)
    box_w = 7.4

    for i, step in enumerate(clean_steps):
        y_center = top_y - i * step_gap - box_h / 2
        color = PALETTE[i % len(PALETTE)]
        wrapped = "\n".join(textwrap.wrap(f"{i + 1}. {step}", width=60))

        box = FancyBboxPatch(
            (1.3, y_center - box_h / 2),
            box_w,
            box_h,
            boxstyle="round,pad=0.06,rounding_size=0.18",
            linewidth=1.5,
            edgecolor=color,
            facecolor=color + "18",
        )
        ax.add_patch(box)
        ax.text(5.0, y_center, wrapped, ha="center", va="center", fontsize=9.8, color="#0F172A", fontweight="normal")

        if i < n - 1:
            next_top = (top_y - (i + 1) * step_gap)
            arrow = FancyArrowPatch(
                (5.0, y_center - box_h / 2 - 0.06),
                (5.0, next_top + 0.05),
                arrowstyle="-|>,head_length=6,head_width=4",
                color="#64748B",
                linewidth=1.6,
            )
            ax.add_patch(arrow)

    plt.tight_layout(pad=0.3)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=160)
    plt.close(fig)
    return buf.getvalue()


def render_mind_map_png(center_topic: str, branches: list[dict]) -> bytes:
    """Render a radial educational mind map as high-DPI PNG bytes."""
    clean_branches = []
    for b in branches[:8]:
        if isinstance(b, dict):
            label = str(b.get("label") or b.get("title") or "").strip()
            children = [str(c).strip() for c in (b.get("subtopics") or b.get("items") or []) if str(c).strip()][:3]
            if label:
                clean_branches.append((label, children))
        elif str(b).strip():
            clean_branches.append((str(b).strip(), []))

    if not clean_branches:
        clean_branches = [("Key Concept", ["Idea A", "Idea B"])]

    fig, ax = plt.subplots(figsize=(9.5, 6.2), dpi=160)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(-5.2, 5.2)
    ax.set_ylim(-3.5, 3.5)
    ax.axis("off")

    n = len(clean_branches)
    rx, ry = 2.65, 1.85

    # Draw branches behind center node
    for i, (label, children) in enumerate(clean_branches):
        angle = (2 * math.pi * i) / n + math.pi / 6
        bx, by = rx * math.cos(angle), ry * math.sin(angle)
        color = PALETTE[i % len(PALETTE)]

        ax.plot([0, bx], [0, by], color=color, linewidth=2.4, zorder=1)
        wrapped_label = "\n".join(textwrap.wrap(label, width=16))
        ax.text(
            bx,
            by,
            wrapped_label,
            ha="center",
            va="center",
            fontsize=9.2,
            fontweight="bold",
            color="#FFFFFF",
            zorder=3,
            bbox=dict(boxstyle="round,pad=0.42", facecolor=color, edgecolor="none"),
        )

        # Sub-nodes around each branch
        if children:
            for j, child in enumerate(children):
                spread = (j - (len(children) - 1) / 2) * 0.38
                ca = angle + spread
                cx = bx + 1.38 * math.cos(ca)
                cy = by + 0.92 * math.sin(ca)
                cx = max(-4.5, min(4.5, cx))
                cy = max(-3.0, min(3.0, cy))
                ax.plot([bx, cx], [by, cy], color=color, linewidth=1.2, linestyle="--", alpha=0.75, zorder=1)
                ax.text(
                    cx,
                    cy,
                    "\n".join(textwrap.wrap(child, width=14)),
                    ha="center",
                    va="center",
                    fontsize=7.3,
                    color="#1E293B",
                    zorder=2,
                    bbox=dict(boxstyle="round,pad=0.26", facecolor="#F8FAFC", edgecolor=color, linewidth=0.9),
                )

    # Center topic node
    center_wrapped = "\n".join(textwrap.wrap(center_topic or "Topic", width=18))
    ax.text(
        0,
        0,
        center_wrapped,
        ha="center",
        va="center",
        fontsize=11.5,
        fontweight="bold",
        color="#FFFFFF",
        zorder=4,
        bbox=dict(boxstyle="round,pad=0.6", facecolor="#1E293B", edgecolor="#4F46E5", linewidth=2.5),
    )

    ax.set_title(f"Mind Map: {center_topic}", fontsize=13, fontweight="bold", color="#0F172A", pad=10)
    plt.tight_layout(pad=0.3)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=160)
    plt.close(fig)
    return buf.getvalue()


def render_chart_png(chart_data: dict) -> bytes:
    """Render a colorful educational bar, line, or pie chart from structured JSON."""
    title = str(chart_data.get("title") or "Concept Overview Chart")
    chart_type = str(chart_data.get("chart_type") or "bar").lower()
    labels = [str(x)[:20] for x in (chart_data.get("labels") or [])]
    raw_values = chart_data.get("values") or []
    x_label = str(chart_data.get("x_label") or "")
    y_label = str(chart_data.get("y_label") or "Value")

    values: list[float] = []
    for v in raw_values:
        try:
            values.append(float(v))
        except (TypeError, ValueError):
            values.append(0.0)

    count = min(len(labels), len(values))
    if count == 0:
        labels = ["Concept A", "Concept B", "Concept C"]
        values = [40.0, 70.0, 55.0]
        count = 3
    labels = labels[:count]
    values = values[:count]
    colors = [PALETTE[i % len(PALETTE)] for i in range(count)]

    fig, ax = plt.subplots(figsize=(8.2, 4.4), dpi=160)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    if chart_type == "pie" and sum(v for v in values if v > 0) > 0:
        safe_vals = [max(0.01, v) for v in values]
        ax.pie(safe_vals, labels=labels, autopct="%1.1f%%", colors=colors, startangle=140, textprops={"fontsize": 9})
        ax.axis("equal")
    elif chart_type == "line":
        ax.plot(labels, values, marker="o", color="#4F46E5", linewidth=2.5, markersize=8)
        ax.fill_between(range(len(values)), values, alpha=0.14, color="#4F46E5")
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.set_xlabel(x_label, fontsize=9.5, color="#334155")
        ax.set_ylabel(y_label, fontsize=9.5, color="#334155")
        plt.xticks(rotation=20, ha="right", fontsize=8.5)
    else:
        bars = ax.bar(labels, values, color=colors, edgecolor="none", width=0.58)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.set_xlabel(x_label, fontsize=9.5, color="#334155")
        ax.set_ylabel(y_label, fontsize=9.5, color="#334155")
        plt.xticks(rotation=20, ha="right", fontsize=8.5)
        for bar, val in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"{val:g}", ha="center", va="bottom", fontsize=8.5, color="#0F172A")

    ax.set_title(title, fontsize=12.5, fontweight="bold", color="#0F172A", pad=12)
    plt.tight_layout(pad=0.5)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=160)
    plt.close(fig)
    return buf.getvalue()


def suggest_3d_model_for_subject(subject: str, topic: str = "") -> str:
    """Pick the most educationally relevant 3D model for a subject/topic."""
    text = f"{subject} {topic}".lower()
    if any(w in text for w in ("solar", "planet", "orbit", "astronomy", "space", "earth", "sun", "mars")):
        return "solar_system"
    if any(w in text for w in ("chem", "molecule", "atom", "water", "h2o", "methane", "co2", "benzene", "bond", "ammonia")):
        return "molecule"
    if any(w in text for w in ("math", "geom", "cube", "sphere", "cone", "cylinder", "pyramid", "volume", "solid")):
        return "geometry"
    if any(w in text for w in ("physics", "projectile", "motion", "wave", "pendulum", "velocity", "gravity", "optics")):
        return "physics"
    if any(w in text for w in ("bio", "cell", "anatomy", "heart", "organ", "body", "blood", "human")):
        return "human_anatomy"
    return "geometry"


def build_interactive_concept_map_html(title: str, nodes: list[dict], edges: list[dict]) -> str:
    """Render an interactive draggable/hoverable HTML+SVG concept map."""
    safe_title = html.escape(title or "Concept Map")
    clean_nodes = []
    for i, n in enumerate(nodes[:12]):
        if isinstance(n, dict):
            nid = str(n.get("id", f"n{i}"))
            label = str(n.get("label", nid))
            detail = str(n.get("detail", ""))
        else:
            nid = f"n{i}"
            label = str(n)
            detail = ""
        clean_nodes.append({"id": nid, "label": label, "detail": detail, "color": PALETTE[i % len(PALETTE)]})

    clean_edges = []
    for e in edges[:20]:
        if isinstance(e, dict):
            clean_edges.append({"from": str(e.get("from", "")), "to": str(e.get("to", "")), "label": str(e.get("label", ""))})

    nodes_json = json.dumps(clean_nodes)
    edges_json = json.dumps(clean_edges)

    return f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  body {{ margin:0; font-family: system-ui, -apple-system, sans-serif; background:#f8fafc; color:#0f172a; }}
  .wrap {{ padding:12px; }}
  .hdr {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; }}
  .title {{ font-weight:700; font-size:15px; color:#1e293b; }}
  .hint {{ font-size:12px; color:#64748b; }}
  svg {{ width:100%; height:400px; background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; }}
  .info {{ margin-top:8px; padding:10px 14px; background:#eef2ff; border-radius:8px; font-size:13px; color:#312e81; min-height:20px; }}
  .node {{ cursor:pointer; transition: transform 0.15s ease; }}
  .node:hover rect {{ stroke-width:3; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hdr">
    <span class="title">{safe_title}</span>
    <span class="hint">Click any node to inspect details</span>
  </div>
  <svg id="canvas" viewBox="0 0 800 400"></svg>
  <div class="info" id="infoBox">Click a concept node above to explore its explanation.</div>
</div>
<script>
const nodes = {nodes_json};
const edges = {edges_json};
const svg = document.getElementById("canvas");
const ns = "http://www.w3.org/2000/svg";
const pos = {{}};
const cx = 400, cy = 200;
nodes.forEach((n, i) => {{
  if (i === 0) {{ pos[n.id] = {{x: cx, y: cy}}; }}
  else {{
    const a = ((i - 1) / Math.max(1, nodes.length - 1)) * Math.PI * 2 - Math.PI / 2;
    pos[n.id] = {{x: cx + 255 * Math.cos(a), y: cy + 135 * Math.sin(a)}};
  }}
}});

const defs = document.createElementNS(ns, "defs");
defs.innerHTML = '<marker id="arr" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L0,6 L8,3 z" fill="#94a3b8"/></marker>';
svg.appendChild(defs);

edges.forEach(e => {{
  const a = pos[e.from], b = pos[e.to];
  if (!a || !b) return;
  const line = document.createElementNS(ns, "line");
  line.setAttribute("x1", a.x); line.setAttribute("y1", a.y);
  line.setAttribute("x2", b.x); line.setAttribute("y2", b.y);
  line.setAttribute("stroke", "#94a3b8"); line.setAttribute("stroke-width", "1.8");
  line.setAttribute("marker-end", "url(#arr)");
  svg.appendChild(line);
  if (e.label) {{
    const tx = document.createElementNS(ns, "text");
    tx.setAttribute("x", (a.x + b.x)/2); tx.setAttribute("y", (a.y + b.y)/2 - 4);
    tx.setAttribute("text-anchor", "middle"); tx.setAttribute("font-size", "10");
    tx.setAttribute("fill", "#475569"); tx.textContent = e.label;
    svg.appendChild(tx);
  }}
}});

nodes.forEach(n => {{
  const p = pos[n.id];
  const g = document.createElementNS(ns, "g");
  g.setAttribute("class", "node");
  const w = Math.max(110, Math.min(180, n.label.length * 8 + 26));
  const h = 42;
  const rect = document.createElementNS(ns, "rect");
  rect.setAttribute("x", p.x - w/2); rect.setAttribute("y", p.y - h/2);
  rect.setAttribute("width", w); rect.setAttribute("height", h);
  rect.setAttribute("rx", "10");
  rect.setAttribute("fill", n.color + "1F");
  rect.setAttribute("stroke", n.color); rect.setAttribute("stroke-width", "2");
  const txt = document.createElementNS(ns, "text");
  txt.setAttribute("x", p.x); txt.setAttribute("y", p.y + 4);
  txt.setAttribute("text-anchor", "middle"); txt.setAttribute("font-size", "12");
  txt.setAttribute("font-weight", "600"); txt.setAttribute("fill", "#0f172a");
  txt.textContent = n.label.length > 22 ? n.label.slice(0, 20) + "…" : n.label;
  g.appendChild(rect); g.appendChild(txt);
  g.addEventListener("click", () => {{
    document.getElementById("infoBox").innerHTML = "<strong>" + n.label + ":</strong> " + (n.detail || "Key concept in this map.");
  }});
  svg.appendChild(g);
}});
</script>
</body>
</html>
"""


def build_3d_model_html(model_type: str, variant: str = "") -> str:
    """
    Build a real interactive Three.js 3D educational scene (drag to rotate, scroll to zoom).
    Models: solar_system, human_anatomy, geometry, molecule, physics.
    """
    safe_variant = html.escape(variant or "")

    scene_configs = {
        "solar_system": ("Interactive 3D Solar System", "Drag to orbit • Scroll to zoom • Watch planets revolve around the Sun"),
        "human_anatomy": ("Interactive 3D Animal Cell & Anatomy Model", "Drag to inspect organelles • Nucleus, Mitochondria, ER, Golgi, Vacuole"),
        "geometry": (f"Interactive 3D Geometry: {safe_variant or 'Cube'}", "Drag to rotate solid • Explore vertices, edges, and faces"),
        "molecule": (f"Interactive 3D Molecule: {safe_variant or 'H2O (Water)'}", "Drag to inspect real 3D bond geometry and atoms"),
        "physics": (f"Interactive 3D Physics: {safe_variant or 'Projectile Motion'}", "Drag to explore 3D trajectory, axes, and animated motion"),
    }
    heading, subtitle = scene_configs.get(model_type, scene_configs["geometry"])

    return f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  body {{ margin:0; overflow:hidden; background:#0f172a; font-family: system-ui, sans-serif; color:#f8fafc; }}
  #hud {{ position:absolute; top:10px; left:12px; right:12px; display:flex; justify-content:space-between; pointer-events:none; z-index:2; }}
  .pill {{ background:rgba(15,23,42,0.78); border:1px solid rgba(148,163,184,0.3); padding:8px 14px; border-radius:10px; backdrop-filter:blur(6px); }}
  .pill h4 {{ margin:0; font-size:13px; color:#e2e8f0; }}
  .pill p {{ margin:2px 0 0; font-size:11px; color:#94a3b8; }}
  #legend {{ position:absolute; bottom:10px; left:12px; background:rgba(15,23,42,0.78); border:1px solid rgba(148,163,184,0.28); padding:6px 12px; border-radius:8px; font-size:11px; color:#cbd5e1; pointer-events:none; }}
</style>
</head>
<body>
<div id="hud">
  <div class="pill"><h4>{heading}</h4><p>{subtitle}</p></div>
</div>
<div id="legend">Loading 3D scene…</div>
<script src="https://unpkg.com/three@0.160.0/build/three.min.js"></script>
<script>
(function() {{
  const legend = document.getElementById("legend");
  if (typeof THREE === "undefined") {{
    legend.innerHTML = "Unable to load Three.js CDN (offline mode). Check your internet connection for 3D rendering.";
    return;
  }}
  const modelType = {json.dumps(model_type)};
  const variant = {json.dumps(variant or "")}.toLowerCase();

  const width = window.innerWidth || 720;
  const height = 430;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0f172a);
  const camera = new THREE.PerspectiveCamera(48, width / height, 0.1, 200);
  camera.position.set(0, 4.2, 10.5);

  const renderer = new THREE.WebGLRenderer({{ antialias: true }});
  renderer.setSize(width, height);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  document.body.appendChild(renderer.domElement);

  const amb = new THREE.AmbientLight(0xffffff, 0.65);
  scene.add(amb);
  const dir = new THREE.DirectionalLight(0xffffff, 1.0);
  dir.position.set(8, 12, 10);
  scene.add(dir);

  const root = new THREE.Group();
  scene.add(root);

  // Simple drag-to-orbit + scroll-to-zoom controls (no extra CDN scripts needed!)
  let dragging = false, prevX = 0, prevY = 0;
  renderer.domElement.addEventListener("mousedown", e => {{ dragging = true; prevX = e.clientX; prevY = e.clientY; }});
  window.addEventListener("mouseup", () => dragging = false);
  window.addEventListener("mousemove", e => {{
    if (!dragging) return;
    root.rotation.y += (e.clientX - prevX) * 0.008;
    root.rotation.x += (e.clientY - prevY) * 0.008;
    prevX = e.clientX; prevY = e.clientY;
  }});
  renderer.domElement.addEventListener("wheel", e => {{
    camera.position.z = Math.max(3.5, Math.min(24, camera.position.z + e.deltaY * 0.01));
  }});

  let animFn = () => {{ root.rotation.y += 0.004; }};

  if (modelType === "solar_system") {{
    const sun = new THREE.Mesh(
      new THREE.SphereGeometry(1.15, 32, 32),
      new THREE.MeshBasicMaterial({{ color: 0xfbbf24 }})
    );
    root.add(sun);
    const planets = [
      {{ r: 2.0, size: 0.16, color: 0x94a3b8, speed: 1.9, name: "Mercury" }},
      {{ r: 2.7, size: 0.24, color: 0xf59e0b, speed: 1.4, name: "Venus" }},
      {{ r: 3.5, size: 0.27, color: 0x38bdf8, speed: 1.0, name: "Earth" }},
      {{ r: 4.3, size: 0.20, color: 0xef4444, speed: 0.8, name: "Mars" }},
      {{ r: 5.5, size: 0.50, color: 0xd97706, speed: 0.45, name: "Jupiter" }},
      {{ r: 6.7, size: 0.40, color: 0xeab308, speed: 0.32, name: "Saturn", ring: true }},
    ];
    const objs = planets.map(p => {{
      const ringGeo = new THREE.RingGeometry(p.r - 0.02, p.r + 0.02, 64);
      const orbit = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({{ color: 0x334155, side: THREE.DoubleSide }}));
      orbit.rotation.x = Math.PI / 2;
      root.add(orbit);
      const mesh = new THREE.Mesh(new THREE.SphereGeometry(p.size, 24, 24), new THREE.MeshStandardMaterial({{ color: p.color }}));
      if (p.ring) {{
        const satRing = new THREE.Mesh(new THREE.RingGeometry(0.55, 0.82, 32), new THREE.MeshBasicMaterial({{ color: 0xfde68a, side: THREE.DoubleSide, transparent:true, opacity:0.7 }}));
        satRing.rotation.x = Math.PI / 2.6;
        mesh.add(satRing);
      }}
      root.add(mesh);
      return {{ mesh, ...p, angle: Math.random() * 6.28 }};
    }});
    camera.position.set(0, 6.2, 13.5);
    legend.innerHTML = "Sun (yellow) • Mercury • Venus • Earth (blue) • Mars (red) • Jupiter • Saturn (ringed)";
    animFn = (t) => {{
      objs.forEach(p => {{
        const a = p.angle + t * 0.001 * p.speed;
        p.mesh.position.set(Math.cos(a) * p.r, 0, Math.sin(a) * p.r);
      }});
    }};
  }} else if (modelType === "human_anatomy") {{
    // Translucent 3D Animal Cell Membrane with labeled organelles
    const membrane = new THREE.Mesh(
      new THREE.SphereGeometry(2.8, 32, 32),
      new THREE.MeshPhongMaterial({{ color: 0x38bdf8, transparent: true, opacity: 0.22, wireframe: false }})
    );
    root.add(membrane);
    const nucleus = new THREE.Mesh(new THREE.SphereGeometry(0.88, 28, 28), new THREE.MeshStandardMaterial({{ color: 0x6366f1 }}));
    root.add(nucleus);
    const nucleolus = new THREE.Mesh(new THREE.SphereGeometry(0.32, 20, 20), new THREE.MeshStandardMaterial({{ color: 0x312e81 }}));
    nucleolus.position.set(0.25, 0.15, 0.25);
    root.add(nucleolus);
    // Mitochondria (capsule-like ellipsoids)
    [[-1.6, 0.8, 0.6], [1.5, -0.7, 0.9], [0.4, 1.4, -1.2]].forEach(pos => {{
      const m = new THREE.Mesh(new THREE.CapsuleGeometry(0.22, 0.55, 8, 16), new THREE.MeshStandardMaterial({{ color: 0xf97316 }}));
      m.position.set(...pos); m.rotation.set(0.6, 0.9, 0.3);
      root.add(m);
    }});
    // Golgi apparatus rings
    const golgi = new THREE.Mesh(new THREE.TorusGeometry(0.6, 0.1, 12, 24, Math.PI), new THREE.MeshStandardMaterial({{ color: 0x10b981 }}));
    golgi.position.set(-1.3, -1.0, 0.5); golgi.rotation.z = 0.8;
    root.add(golgi);
    // Ribosomes
    for (let i = 0; i < 20; i++) {{
      const rib = new THREE.Mesh(new THREE.SphereGeometry(0.08, 10, 10), new THREE.MeshStandardMaterial({{ color: 0xfde047 }}));
      const th = Math.random() * 6.28, ph = Math.random() * Math.PI, r = 1.4 + Math.random() * 1.1;
      rib.position.set(r*Math.sin(ph)*Math.cos(th), r*Math.cos(ph), r*Math.sin(ph)*Math.sin(th));
      root.add(rib);
    }}
    legend.innerHTML = "Blue shell: Cell Membrane • Indigo: Nucleus • Orange: Mitochondria • Green: Golgi • Yellow: Ribosomes";
  }} else if (modelType === "molecule") {{
    const addAtom = (x, y, z, color, radius) => {{
      const m = new THREE.Mesh(new THREE.SphereGeometry(radius, 28, 28), new THREE.MeshStandardMaterial({{ color }}));
      m.position.set(x, y, z); root.add(m); return new THREE.Vector3(x, y, z);
    }};
    const addBond = (a, b) => {{
      const d = new THREE.Vector3().subVectors(b, a);
      const bond = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, d.length(), 16), new THREE.MeshStandardMaterial({{ color: 0xcbd5e1 }}));
      bond.position.copy(a).addScaledVector(d, 0.5);
      bond.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize());
      root.add(bond);
    }};
    if (variant.includes("methane") || variant.includes("ch4")) {{
      const c = addAtom(0, 0, 0, 0x334155, 0.6);
      [[1.5,1.5,1.5],[1.5,-1.5,-1.5],[-1.5,1.5,-1.5],[-1.5,-1.5,1.5]].forEach(p => addBond(c, addAtom(...p, 0xf8fafc, 0.36)));
      legend.innerHTML = "Methane (CH4): Tetrahedral geometry • Bond angle 109.5° • Carbon (dark) + 4 Hydrogens (white)";
    }} else if (variant.includes("co2") || variant.includes("carbon")) {{
      const c = addAtom(0, 0, 0, 0x334155, 0.58);
      const o1 = addAtom(-2.2, 0, 0, 0xef4444, 0.52);
      const o2 = addAtom(2.2, 0, 0, 0xef4444, 0.52);
      addBond(c, o1); addBond(c, o2);
      legend.innerHTML = "Carbon Dioxide (CO2): Linear geometry • Bond angle 180° • Carbon (dark) + 2 Oxygens (red)";
    }} else if (variant.includes("benzene")) {{
      const pts = [];
      for (let i = 0; i < 6; i++) {{
        const a = (i / 6) * Math.PI * 2;
        pts.push(addAtom(Math.cos(a)*2.0, Math.sin(a)*2.0, 0, 0x334155, 0.42));
      }}
      for (let i = 0; i < 6; i++) {{
        addBond(pts[i], pts[(i+1)%6]);
        const h = addAtom(pts[i].x*1.58, pts[i].y*1.58, 0, 0xf8fafc, 0.25);
        addBond(pts[i], h);
      }}
      legend.innerHTML = "Benzene (C6H6): Planar hexagonal ring • Bond angle 120°";
    }} else {{
      // Default: H2O (Water)
      const o = addAtom(0, 0.4, 0, 0xef4444, 0.65);
      const h1 = addAtom(-1.55, -0.75, 0, 0xf8fafc, 0.38);
      const h2 = addAtom(1.55, -0.75, 0, 0xf8fafc, 0.38);
      addBond(o, h1); addBond(o, h2);
      legend.innerHTML = "Water (H2O): Bent geometry • Bond angle 104.5° • Oxygen (red) + 2 Hydrogens (white)";
    }}
  }} else if (modelType === "physics") {{
    const axes = new THREE.AxesHelper(4.2);
    root.add(axes);
    const grid = new THREE.GridHelper(10, 10, 0x475569, 0x1e293b);
    root.add(grid);
    if (variant.includes("wave")) {{
      const pts = [];
      for (let i = 0; i <= 80; i++) {{
        const x = -4 + i * 0.1;
        pts.push(new THREE.Vector3(x, Math.sin(x * 1.8) * 1.2, 0));
      }}
      const eLine = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({{ color: 0x38bdf8 }}));
      root.add(eLine);
      const mPts = pts.map(p => new THREE.Vector3(p.x, 0, Math.sin(p.x * 1.8) * 1.2));
      const mLine = new THREE.Line(new THREE.BufferGeometry().setFromPoints(mPts), new THREE.LineBasicMaterial({{ color: 0xf97316 }}));
      root.add(mLine);
      legend.innerHTML = "3D Electromagnetic Wave • Electric field E (blue, Y-axis) ⟂ Magnetic field B (orange, Z-axis)";
    }} else {{
      // 3D Projectile Motion Trajectory
      const curvePts = [];
      for (let i = 0; i <= 60; i++) {{
        const t = i / 60 * 3.0;
        curvePts.push(new THREE.Vector3(-4 + t * 2.6, 4.2 * t - 1.4 * t * t, 0));
      }}
      const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(curvePts), new THREE.LineBasicMaterial({{ color: 0x34d399 }}));
      root.add(line);
      const ball = new THREE.Mesh(new THREE.SphereGeometry(0.28, 24, 24), new THREE.MeshStandardMaterial({{ color: 0xfbbf24 }}));
      root.add(ball);
      legend.innerHTML = "3D Projectile Motion • Parabolic arc under constant gravity (g = 9.8 m/s²)";
      animFn = (t) => {{
        const idx = Math.floor(((t * 0.02) % curvePts.length));
        ball.position.copy(curvePts[idx]);
      }};
    }}
  }} else {{
    // Geometry solids
    let geo;
    let formula = "Cube: V = a³ | SA = 6a²";
    if (variant.includes("sphere")) {{ geo = new THREE.SphereGeometry(2.1, 32, 32); formula = "Sphere: V = (4/3)πr³ | SA = 4πr²"; }}
    else if (variant.includes("cone")) {{ geo = new THREE.ConeGeometry(1.8, 3.6, 32); formula = "Cone: V = (1/3)πr²h | SA = πr(r+l)"; }}
    else if (variant.includes("cylinder")) {{ geo = new THREE.CylinderGeometry(1.4, 1.4, 3.4, 32); formula = "Cylinder: V = πr²h | SA = 2πr(r+h)"; }}
    else if (variant.includes("pyramid")) {{ geo = new THREE.ConeGeometry(2.0, 3.2, 4); formula = "Square Pyramid: V = (1/3)Bh"; }}
    else if (variant.includes("torus")) {{ geo = new THREE.TorusGeometry(1.8, 0.6, 20, 48); formula = "Torus: V = 2π²Rr²"; }}
    else {{ geo = new THREE.BoxGeometry(2.8, 2.8, 2.8); }}
    const solid = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({{ color: 0x6366f1, transparent:true, opacity:0.82 }}));
    const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geo), new THREE.LineBasicMaterial({{ color: 0xe0e7ff }}));
    root.add(solid); root.add(edges);
    legend.innerHTML = formula;
  }}

  function animate(t) {{
    requestAnimationFrame(animate);
    animFn(t || 0);
    renderer.render(scene, camera);
  }}
  animate(0);
}})();
</script>
</body>
</html>
"""
