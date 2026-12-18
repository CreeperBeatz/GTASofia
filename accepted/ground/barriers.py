"""Fences, walls, hedges, gates and bollards.

From D.in_cell("lines", cell): barrier=fence / wall / hedge / gate / bollard /
delineators / planter / retaining_wall ... and D.points: gate, lift_gate,
swing_gate, wicket_gate, bollard.  Plus plausible low garden fences along the
pavement-side edges of the yards of houses.

Everything follows the terrain: polylines are resampled to <= 2.5 m steps and
every surface takes its z from ground(x, y).

lod 0: posts, bars, mesh strips, caps, gates.   lod 1: one flat strip per
8 m, no small parts, few materials.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, kit
from ks.build import arch_of

# ---------------------------------------------------------------- constants
STEP = 2.5                # terrain-following step (m)
STEP_FAR = 8.0            # lod 1
POST_STEP = 2.5           # fence posts
BAR_PITCH = 0.34          # metal bar spacing, lod 0
BAR_PITCH_LONG = 0.5      # ... on runs longer than 60 m
PLANK_PITCH = 0.15        # wooden picket spacing, short runs
CARD_STEP = 1.05          # hedge leaf cards along the run
HEDGE_H = 1.1             # hedges are 1.1 m (task)
GATE_W = 3.0              # gate opening in garden fences

PLASTER = ("#cfc9ba", "#c7c0af", "#d6d0c1", "#bbb5a7", "#c6c0b0", "#d1c7b3", "#b8b0a1", "#cabfae")
CONCRETE = "#b2aea5"
PANEL = "#b7b3a9"
CAP = "#b5b1a8"
METAL = "#7d8388"
METAL_D = "#666c72"
RUST = "#7d6b55"
WOOD = ("#98826a", "#8b765e", "#a18d73")
PALISSADE = ("#79a988", "#6f9a80", "#84a88e", "#7aa78f")     # painted palissade, photo 117 (mint, never blue)
HEDGE_CORE = "#3f572c"
BOLLARD = "#c4c7c8"

# fence kinds that are mostly solid
SOLID_FENCE = {"corrugated_metal", "metal_sheet", "panel"}
MESH_FENCE = {"chain_link", "wire", "wire_mesh", "welded_diamond_mesh", "net", "barbed_wire"}


def _polys(g):
    if g is None: return []
    if g.geom_type == "Polygon": return [g]
    out = []
    for q in getattr(g, "geoms", []): out += _polys(q)
    return out


def _resample(pts, step):
    """Polyline with every edge cut into <= step-metre pieces (original vertices kept)."""
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.dist(a, b)
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return np.asarray(P)


def _gz(P):
    return np.asarray(ground(P[:, 0], P[:, 1]), dtype=float)


def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides (two windings)."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _faces(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along the 3D line (P, z), from z+v0 to z+v1."""
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] + v0); b = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v0)
        c = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1); d = (P[i, 0], P[i, 1], z[i] + v1)
        _ds(m, mat, a, b, c, d, color)


def _cap(m, mat, P, z, h, w, t, color=None):
    """Solid coping along the run: profile swept, top at z+h."""
    prof = [(-w / 2, h), (w / 2, h), (w / 2, h + t), (-w / 2, h + t)]
    m.sweep(mat, prof, P, z=lambda xs, ys: ground(xs, ys) + 0, closed=True, color=color)


def _post(m, mat, x, y, zb, h, s=0.07, color=None):
    m.box(mat, (x, y, zb + h / 2), (s, s, h), color=color, bottom=False)


# ---------------------------------------------------------------- fence builders (lod 0)

def _bar_fence(m, P, z, h, lod, r, color=None):
    """Vertical metal bars on a concrete base (the standard Sofia yard fence)."""
    hb = min(0.45, max(0.25, h * 0.22))               # base height
    L = LineString(P).length
    pitch = BAR_PITCH if L < 25 else BAR_PITCH_LONG if L < 80 else 0.62 if L < 150 else 0.9
    pstep = POST_STEP if L < 40 else 5.0 if L < 120 else 7.0
    col = color or (RUST if r.random() < 0.12 else METAL if r.random() < 0.5 else METAL_D)
    _faces(m, "concrete", P, z, -0.2, hb, CONCRETE)  # base
    _faces(m, "concrete", P, z, hb, hb + 0.04)       # base top edge strip
    top = h - 0.04
    # posts
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(2, int(round(s[-1] / pstep)) + 1)
    for k in np.linspace(0, s[-1], n):
        i = int(np.searchsorted(s, k, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t
        _post(m, "metal", x, y, zz + hb, top - hb, 0.08, col)
    # bars
    nb = max(1, int(s[-1] / pitch))
    for k in range(nb + 1):
        u = s[-1] * k / nb
        i = int(np.searchsorted(s, u, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t + hb
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; nx, ny = -dy / L2 * 0.025, dx / L2 * 0.025
        cb = RUST if r.random() < 0.15 else col               # rust patches on individual bars
        _ds(m, "metal", (x - nx, y - ny, zz), (x + nx, y + ny, zz), (x + nx, y + ny, zz + top - hb), (x - nx, y - ny, zz + top - hb), cb)
    # top rail
    _faces(m, "metal", P, z, top, top + 0.05, col)


def _picket_fence(m, P, z, h, lod, r, palisade=True, color=None):
    """Wooden pickets / painted palissade (photo 117): boards on two rails."""
    col = color or (r.choice(PALISSADE) if palisade else r.choice(WOOD))
    _faces(m, "wood", P, z, -0.15, 0.12, CONCRETE)             # low kerb base
    L = LineString(P).length
    pitch = 0.15 if L < 25 else 0.24 if L < 80 else 0.34 if L < 150 else 0.45
    n = max(1, int(L / pitch))
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    for k in range(n + 1):
        u = s[-1] * k / n
        i = int(np.searchsorted(s, u, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i + 1, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; hw = 0.062
        nx, ny = -dy / L2 * hw, dx / L2 * hw
        hh = h + (0.0 if palisade else r.uniform(-0.05, 0.05))
        _ds(m, "wood", (x - nx, y - ny, zz + 0.1), (x + nx, y + ny, zz + 0.1), (x + nx, y + ny, zz + hh), (x - nx, y - ny, zz + hh), col)
    _faces(m, "wood", P, z, h * 0.35, h * 0.35 + 0.09, "#6f5f4c")   # rails
    _faces(m, "wood", P, z, h * 0.8, h * 0.8 + 0.09, "#6f5f4c")


def _mesh_fence(m, P, z, h, lod, r, color=None):
    """Chain-link / wire mesh: posts, top rail, thin X strips per sub-panel."""
    col = color or METAL
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    L = s[-1]
    def at(u):                                        # point (x, y, z) at distance u along the run
        i = int(np.searchsorted(s, u, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        return np.array([P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t, P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t,
                         z[i] + (z[i + 1] - z[i]) * t])
    n = max(2, int(round(L / 3.0)) + 1)
    for k in np.linspace(0, L, n):
        p = at(k)
        _post(m, "metal", p[0], p[1], p[2] - 0.1, h + 0.1, 0.06, col)
    _faces(m, "metal", P, z, h - 0.03, h + 0.03, col)          # top rail
    # lattice: thin diagonal strips, one X per sub-panel (denser on short runs)
    sub = 0.45 if L < 40 else 0.8 if L < 100 else 1.2
    ns = max(1, int(round(L / sub)))
    for k in range(ns):
        a0, a1 = at(L * k / ns), at(L * (k + 1) / ns)
        A = np.array([a0[0], a0[1], a0[2] + 0.08]); B = np.array([a1[0], a1[1], a1[2] + h - 0.04])
        C = np.array([a1[0], a1[1], a1[2] + 0.08]); D = np.array([a0[0], a0[1], a0[2] + h - 0.04])
        for (E, F) in ((A, B), (D, C)):
            d3 = F - E; l3 = np.linalg.norm(d3)
            if l3 < 1e-6: continue
            t2 = np.array([d3[0], d3[1], 0.0]); t2 /= np.linalg.norm(t2) or 1
            npl = np.array([-t2[1], t2[0], 0.0])            # fence-plane normal
            perp = np.cross(npl, d3 / l3) * 0.011
            _ds(m, "metal_dark", tuple(E - perp), tuple(F - perp), tuple(F + perp), tuple(E + perp), "#82888e")


def _railing(m, P, z, h, lod, color=None):
    """Pedestrian railing between road and pavement: tube top rail + flat mid rail."""
    col = color or METAL
    m.tube("rail", [(x, y, zz + h) for x, y, zz in zip(P[:, 0], P[:, 1], z)], 0.03, sides=4, color=col)
    _faces(m, "rail", P, z, h * 0.55, h * 0.55 + 0.05, col)
    _faces(m, "rail", P, z, h * 0.25, h * 0.25 + 0.04, col)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(2, int(round(s[-1] / 2.0)) + 1)
    for k in np.linspace(0, s[-1], n):
        i = int(np.searchsorted(s, k, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i + 1, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; hw = 0.03
        nx, ny = -dy / L2 * hw, dx / L2 * hw
        _ds(m, "rail", (x - nx, y - ny, zz - 0.05), (x + nx, y + ny, zz - 0.05), (x + nx, y + ny, zz + h), (x - nx, y - ny, zz + h), col)


def _sheet_fence(m, P, z, h, lod, r, color=None):
    """Corrugated metal / sheet: one wall, slight colour bands per panel."""
    col = color or "#787f85"
    _faces(m, "metal", P, z, -0.15, h, col)
    L = LineString(P).length
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    for k in np.arange(2.0, s[-1], 2.0):
        i = int(np.searchsorted(s, k, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i + 1, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; hw = 0.015
        nx, ny = -dy / L2 * hw, dx / L2 * hw
        _ds(m, "metal", (x - nx, y - ny, zz - 0.1), (x + nx, y + ny, zz - 0.1), (x + nx, y + ny, zz + h), (x - nx, y - ny, zz + h), "#666d73")


def _panel_wall(m, P, z, h, lod, color=None):
    """Precast concrete panel wall with joints and pilasters."""
    col = color or PANEL
    _faces(m, "concrete_panel", P, z, -0.25, h, col)
    _faces(m, "concrete", P, z, h, h + 0.06, CAP)
    L = LineString(P).length
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(1, int(round(s[-1] / 2.5)))
    for k in np.linspace(0, s[-1], n + 1):
        i = int(np.searchsorted(s, k, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i + 1, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; hw = 0.07
        nx, ny = -dy / L2 * hw, dx / L2 * hw
        m.box("concrete", (x, y, zz + h / 2 - 0.1), (0.16, 0.16, h + 0.2), math.degrees(math.atan2(dy, dx)), "#a9a59b", bottom=False)


def _plaster_wall(m, P, z, h, lod, r, brick=False, color=None):
    """Plastered (or brick) wall with concrete coping."""
    if brick:
        col = color or "#b0644a"
        _faces(m, "brick", P, z, -0.25, h, col)
    else:
        col = color or r.choice(PLASTER)
        _faces(m, "plaster" if r.random() < 0.7 else "plaster_rough", P, z, -0.25, h, col)
        # patched flats here and there, stood 2.5 cm clear of the wall so they cannot flicker
        if len(P) > 3:
            for _ in range(r.randrange(1, 3)):
                i = r.randrange(len(P) - 2)
                dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
                L2 = math.hypot(dx, dy) or 1; nx, ny = -dy / L2 * 0.025, dx / L2 * 0.025
                z0 = min(z[i], z[i + 1]) + r.uniform(0.25, max(0.3, h * 0.45))
                pc = r.choice(("#ddd8ca", "#c9cabb", "#b6afa0"))
                _ds(m, "plaster", (P[i, 0] + nx, P[i, 1] + ny, z0), (P[i + 1, 0] + nx, P[i + 1, 1] + ny, z0),
                    (P[i + 1, 0] + nx, P[i + 1, 1] + ny, z[i + 1] + h), (P[i, 0] + nx, P[i, 1] + ny, z[i] + h), pc)
    _cap(m, "concrete", P, z, h, 0.36, 0.09, "#a4a096")


def _hedge(m, P, z, h, lod, r, card_step=None):
    """Clipped hedge of the kit: rounded body with a leaf picture, twigs on it near the camera."""
    return kit.hedge(m, P, z, h, lod, r)


def _gate_leaf(m, x, y, z, ang, w, kind, r, lod, color=None):
    """One gate leaf across a span, centred on (x, y), axis at ang radians."""
    c, s = math.cos(ang), math.sin(ang)
    h = 1.25 if kind != "lift" else 1.2
    col = color or (r.choice(("#42484d", "#4d545a")) if kind != "wood" else r.choice(WOOD))
    def pt(u, v, n=0.04):
        return (x + u * c - n * s, y + u * s + n * c, z + v)
    # posts
    for u in (-w / 2 - 0.06, w / 2 + 0.06):
        m.box("concrete", (x + u * c, y + u * s, z + (h + 0.15) / 2 - 0.1), (0.12, 0.12, h + 0.35), math.degrees(ang), CONCRETE, bottom=False)
    if kind in ("metal", "lift", "bars"):
        # frame
        _ds(m, "metal", pt(-w / 2, 0.08), pt(w / 2, 0.08), pt(w / 2, 0.16), pt(-w / 2, 0.16), col)
        _ds(m, "metal", pt(-w / 2, h - 0.08), pt(w / 2, h - 0.08), pt(w / 2, h), pt(-w / 2, h), col)
        for u in (-w / 2, w / 2 - 0.05):
            _ds(m, "metal", pt(u, 0.08), pt(u + 0.05, 0.08), pt(u + 0.05, h), pt(u, h), col)
        nb = max(3, int(w / 0.3))
        for k in range(1, nb):
            u = -w / 2 + w * k / nb
            _ds(m, "metal", pt(u, 0.16), pt(u + 0.04, 0.16), pt(u + 0.04, h - 0.08), pt(u, h - 0.08), col)
        if kind == "lift":
            _ds(m, "metal", pt(-w / 2, 0.16), pt(w / 2, h - 0.08), pt(w / 2, h - 0.16), pt(-w / 2, 0.24), col)  # brace
            m.box("metal", (x - w / 2 * c, y - w / 2 * s, z + h + 0.1), (0.18, 0.1, 0.5), math.degrees(ang), METAL_D, bottom=False)  # counterweight
    elif kind == "wood":
        n = max(2, int(w / 0.6))
        for k in range(n):                                    # two leaves of boards
            u0 = -w / 2 + w * k / n + 0.02; u1 = -w / 2 + w * (k + 1) / n - 0.02
            _ds(m, "wood", pt(u0, 0.05, 0.03), pt(u1, 0.05, 0.03), pt(u1, h - 0.03, 0.03), pt(u0, h - 0.03, 0.03), col)
            _ds(m, "wood", pt(u0, h * 0.5, 0.05), pt(u1, h * 0.5, 0.05), pt(u1, h * 0.5 + 0.12, 0.05), pt(u0, h * 0.5 + 0.12, 0.05), "#6f5f4c")
    else:                                                     # sheet gate
        _ds(m, "metal", pt(-w / 2, 0.05), pt(w / 2, 0.05), pt(w / 2, h), pt(-w / 2, h), col)


def _bollard(m, x, y, z, lod, r):
    m.tube("metal", [(x, y, z - 0.05), (x, y, z + 0.82)], 0.06, sides=6, color=BOLLARD)
    m.tube("metal", [(x, y, z + 0.62), (x, y, z + 0.74)], 0.065, sides=6, color="#dfe2e3")


# ---------------------------------------------------------------- dispatch

def _height(tags, default, lo=0.3, hi=3.0):
    try: h = float(tags.get("height"))
    except (TypeError, ValueError): h = default
    return min(hi, max(lo, h))


def _fence_line(m, l, lod, r):
    kind = l["kind"].split("=", 1)[1]
    ft = (l.get("tags") or {}).get("fence_type", "")
    mat = (l.get("tags") or {}).get("material", "")
    pts = l["pts"]
    if len(pts) < 2 or kind in ("kerb", "tyres"):
        return
    P = _resample(pts, STEP if lod == 0 else STEP_FAR)
    z = _gz(P)
    L = LineString(P).length
    if L < 0.4: return
    h = _height(l.get("tags") or {}, {"chain_link": 2.0, "metal_bars": 1.8, "railing": 1.0,
                                      "picket": 1.4, "hedge": HEDGE_H}.get(ft or kind, 1.9))
    if kind == "hedge":
        if lod == 0:
            if L > 100:                                # very long hedge: coarser core line
                Pc = _resample(pts, 5.0)
                _hedge(m, Pc, _gz(Pc), h, lod, r, card_step=2.2)
            else:
                _hedge(m, P, z, h, lod, r)
        else: kit.hedge(m, P, z, h, lod, r)
        return
    if kind == "gate" or ft in ("gate", "sliding_gate"):
        _gate_leaf(m, float(np.mean(P[:, 0])), float(np.mean(P[:, 1])), float(np.mean(z)),
                   math.atan2(P[-1, 1] - P[0, 1], P[-1, 0] - P[0, 0]), min(L, 4.0),
                   "wood" if mat == "wood" else "metal", r, lod)
        return
    if lod:                                                  # far: flat strips
        col = {"hedge": "#4a6b33"}.get(ft, {"picket": "#8fae94", "wood": "#98826a"}.get(mat, "#8b9095"))
        if ft in ("railing", "knee_rail"): h = min(h, 1.1)
        if ft == "hedge": kit.hedge(m, P, z, h, lod, r); return
        _faces(m, "flat", P, z, 0, h, col)
        return
    if ft in ("railing", "knee_rail"):
        _railing(m, P, z, h, lod)
    elif ft in MESH_FENCE or (not ft and mat in ("metal", "")):
        if not ft and not mat:
            ft = r.choice(("metal_bars", "metal_bars", "chain_link", "picket", "panel", "hedge"))
            if ft == "hedge": h = HEDGE_H + r.uniform(-0.05, 0.2)
        if ft == "metal_bars" or ft == "bars" or ft == "metal":
            _bar_fence(m, P, z, h, lod, r)
        elif ft == "picket":
            _picket_fence(m, P, z, h, lod, r, palisade=mat != "wood" or r.random() < 0.5)
        elif ft == "panel":
            _panel_wall(m, P, z, h, lod)
        elif ft == "hedge":
            _hedge(m, P, z, h, lod, r)
        else:
            _mesh_fence(m, P, z, h, lod, r)
    elif ft in ("picket", "paling", "wood"):
        _picket_fence(m, P, z, h, lod, r, palisade=r.random() < 0.5)
    elif ft in SOLID_FENCE:
        _sheet_fence(m, P, z, h, lod, r)
    elif mat == "wood":
        _picket_fence(m, P, z, h, lod, r, palisade=False)
    else:
        _mesh_fence(m, P, z, h, lod, r)
    m.cover(l["id"])


def _wall_line(m, l, lod, r):
    tags = l.get("tags") or {}
    pts = l["pts"]
    if len(pts) < 2: return
    P = _resample(pts, STEP if lod == 0 else STEP_FAR)
    z = _gz(P)
    brick = tags.get("material") == "brick" or tags.get("wall") == "brick"
    if lod:
        _faces(m, "flat", P, z, 0, 1.8, "#b0644a" if brick else r.choice(PLASTER))
        return
    h = _height(tags, 2.0 if not brick else 2.2, 0.4, 3.2)
    if h <= 0.7:                                              # low garden wall / plinth
        _faces(m, "brick" if brick else "concrete", P, z, -0.2, h, "#b0644a" if brick else CONCRETE)
        _cap(m, "concrete", P, z, h, 0.34, 0.07, CAP)
    elif tags.get("fence_type") == "panel" or (not brick and r.random() < 0.2):
        _panel_wall(m, P, z, h, lod)
    else:
        _plaster_wall(m, P, z, h, lod, r, brick=brick)
    m.cover(l["id"])


def _retaining(m, l, lod, r):
    pts = l["pts"]
    if len(pts) < 2: return
    P = _resample(pts, STEP if lod == 0 else STEP_FAR)
    z = _gz(P)
    top = z.max() + 0.35
    if lod:
        _faces(m, "flat", P, z, 0, 1.2, "#a5a199")
        return
    # bottom follows the terrain, top is level
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] - 0.3); b = (P[i + 1, 0], P[i + 1, 1], z[i + 1] - 0.3)
        c = (P[i + 1, 0], P[i + 1, 1], top); d = (P[i, 0], P[i, 1], top)
        _ds(m, "concrete", a, b, c, d, "#a8a49b")
    m.sweep("concrete", [(-0.18, 0.9), (0.18, 0.9), (0.18, 0.98), (-0.18, 0.98)], P,
            z=lambda xs, ys: np.maximum(ground(xs, ys), top - 0.9), closed=True, color=CAP)
    m.cover(l["id"])


def _misc_line(m, l, lod, r):
    kind = l["kind"].split("=", 1)[1]
    pts = l["pts"]
    if len(pts) < 2: return
    P = _resample(pts, STEP if lod == 0 else STEP_FAR)
    z = _gz(P)
    if kind == "delineators":
        if lod: return
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        for k in np.arange(0, s[-1] + 0.1, 1.5):
            i = int(np.searchsorted(s, min(k, s[-1]), "right")) - 1; i = min(max(i, 0), len(P) - 2)
            t = min(1, max(0, (k - s[i]) / max(1e-9, s[i + 1] - s[i])))
            x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i + 1, 1] + (P[i + 1, 1] - P[i, 1]) * t
            zz = z[i] + (z[i + 1] - z[i]) * t
            m.tube("plastic", [(x, y, zz - 0.05), (x, y, zz + 0.75)], 0.04, sides=6, color="#d7dadb")
    elif kind == "planter":
        if lod: return
        _faces(m, "concrete", P, z, -0.15, 0.55, CONCRETE)
        _cap(m, "concrete", P, z, 0.55, 0.5, 0.06, "#a9a59b")
    m.cover(l["id"])


def _dir_at(x, y, cell):
    """Direction (radians) of the nearest barrier line through/near the point, else nearest road."""
    best, bd = None, 1e9
    for l in D.in_cell("lines", cell):
        if not l["kind"].startswith("barrier") or l["kind"] in ("barrier=kerb",): continue
        ls = LineString(l["pts"])
        d = ls.distance(Point(x, y))
        if d < bd:
            bd, best = d, (ls, l)
    if best and bd < 3.0:
        ls = best[0]; t = ls.project(Point(x, y))
        p = ls.interpolate(max(0.0, t - 1.5)); q = ls.interpolate(min(ls.length, t + 1.5))
        return math.atan2(q.y - p.y, q.x - p.x)
    bd, bang = 1e9, 0.0
    for rd in D.in_cell("roads", cell):
        ls = LineString(rd["pts"])
        d = ls.distance(Point(x, y))
        if d < bd:
            bd = d
            t = ls.project(Point(x, y))
            p = ls.interpolate(max(0.0, t - 5)); q = ls.interpolate(min(ls.length, t + 5))
            bang = math.atan2(q.y - p.y, q.x - p.x)
    return bang


def _open_gate(x, y, w):
    """Middle and angle of a gate leaf that is folded back along the edge of the street."""
    from ks import roads as R
    q = min(R.drivable_near(x, y, 12), key=lambda q: R.line(q).distance(Point(x, y)) - q["width"] / 2); l = R.line(q); s = l.project(Point(x, y))
    a, b = l.interpolate(max(0, s - .5)), l.interpolate(min(l.length, s + .5)); n = math.hypot(b.x - a.x, b.y - a.y) or 1; dx, dy = (b.x - a.x) / n, (b.y - a.y) / n; c = l.interpolate(min(l.length, s + w / 2)); o = q["width"] / 2 + .3
    return c.x - dy * o, c.y + dx * o, math.atan2(dy, dx)


def _points(cell, m, lod, r):
    from ks import roads as R
    for kind, wlo in (("gate", 3.2), ("lift_gate", 3.0), ("swing_gate", 2.6), ("wicket_gate", 1.0)):
        for p in D.points.get(kind, []):
            if p["cell"] != cell: continue
            if lod: continue                                   # gates invisible from far
            ang = _dir_at(p["x"], p["y"], cell)
            try: w = float((p.get("tags") or {}).get("width", wlo))
            except (TypeError, ValueError): w = wlo
            w = min(6.0, max(0.9, w))
            kd = "metal" if kind in ("gate", "lift_gate") else ("wood" if kind == "swing_gate" else "metal")
            x, y = p["x"], p["y"]
            if R.in_lane(x, y, 0): x, y, ang = _open_gate(x, y, w)      # people drive here: the gate stands open
            _gate_leaf(m, x, y, ground(x, y), ang, w, kd, r, lod)
            m.cover(kind)
    for p in D.points.get("bollard", []):
        if p["cell"] != cell: continue
        if lod or R.in_lane(p["x"], p["y"], 0): continue
        _bollard(m, p["x"], p["y"], ground(p["x"], p["y"]), lod, r)
        m.cover("bollard")


# ---------------------------------------------------------------- house garden fences

def _chain_segments(segs):
    """Chain (p, q) segments into polylines by shared endpoints.

    Polygon boundaries repeat each vertex exactly, so an endpoint index keeps
    this linear instead of the quadratic rescan a naive while-loop needs on
    yards with thousands of vertices.
    """
    ends = {}
    for i, (a, b) in enumerate(segs):
        ends.setdefault(a, []).append((i, b))
        ends.setdefault(b, []).append((i, a))
    used = [False] * len(segs)
    runs = []
    for i, (a, b) in enumerate(segs):
        if used[i]: continue
        used[i] = True
        run = [a, b]
        for which in (1, 0):                                  # extend both ends
            while True:
                p = run[-1] if which else run[0]
                step = None
                for j, q in ends.get(p, ()):
                    if not used[j]:
                        step = (j, q); break
                if step is None: break
                j, q = step
                used[j] = True
                if which: run.append(q)
                else: run.insert(0, q)
        runs.append(run)
    return runs


def _gardens(cell, m, lod):
    """Low fences along the pavement-side edges of house yards, with gates where paths cross."""
    sf = surfaces(cell)
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None: return
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    if not houses: return
    hp = [Polygon(b.ring) for b in houses]
    paths = sf.get("path_paved")
    pu = sf.get("path_unpaved")
    pathg = shapely.union_all([g for g in (paths, pu) if g is not None and not g.is_empty]) if (paths or pu) else None
    if pathg is not None and not pathg.is_empty: pathg = pathg.buffer(1.0)   # gate-gap width, once per cell
    pb = pav.buffer(0.9)
    mapped = [LineString(l["pts"]) for l in D.in_cell("lines", cell) if l["kind"].startswith("barrier")]
    accepted = []                                          # runs already built, for dedupe
    for y in _polys(yards):
        if y.geom_type != "Polygon" or y.area < 60: continue
        if not any(y.distance(h) < 14 for h in hp): continue
        segs = []
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0:
                    segs.append((p, q))
        if not segs: continue
        for run in _chain_segments(segs):
            ls = LineString(run)
            if ls.length < 3: continue
            if any(ls.distance(mp) < 1.3 for mp in mapped): continue        # already fenced in the data
            if any(ls.distance(acc) < 1.2 for acc in accepted): continue    # shared edge of two yards
            accepted.append(ls)
            key = (round(run[0][0]), round(run[0][1]), round(run[-1][0]), round(run[-1][1]))
            for piece in _open(m, dict(id=None, pts=[list(p) for p in run])) if len(run) > 1 else []: _garden_run(m, np.asarray(piece["pts"]), lod, rng(cell, "garden", *key), pathg)


def _garden_run(m, run, lod, r, pathg):
    """One garden fence run: type by rng, gaps + gates where a path crosses."""
    ls = LineString(run)
    L = ls.length
    gaps = []
    if pathg is not None:
        hit = ls.intersection(pathg)
        parts = getattr(hit, "geoms", [hit]) if hit is not None and not hit.is_empty else []
        for q in parts:
            if q.is_empty: continue
            c = q.centroid
            t = ls.project(c)
            gaps.append((max(0.5, t - GATE_W / 2), min(L - 0.5, t + GATE_W / 2)))
    gaps.sort()
    merged = []
    for a, b in gaps:
        if merged and a < merged[-1][1] + 0.5: merged[-1][1] = max(merged[-1][1], b)
        else: merged.append([a, b])
    kind = r.choices(("hedge", "wall", "bars", "picket"), (35, 30, 22, 13))[0]
    h = {"hedge": HEDGE_H + r.uniform(-0.05, 0.15), "wall": r.uniform(1.5, 1.9),
         "bars": r.uniform(1.5, 1.8), "picket": r.uniform(1.3, 1.6)}[kind]
    # fence pieces between the gaps
    edges = [0.0] + [x for g in merged for x in g] + [L]
    for a, b in zip(edges[:-1], edges[1:]):
        if b - a < 0.3: continue
        n = max(2, int(math.ceil((b - a) / STEP)))
        P = np.asarray([[ls.interpolate(a + (b - a) * k / n).x, ls.interpolate(a + (b - a) * k / n).y] for k in range(n + 1)])
        z = _gz(P)
        if lod and kind != "hedge":
            col = {"hedge": "#4a6b33", "wall": r.choice(PLASTER), "bars": "#84898e", "picket": "#8fae94"}[kind]
            _faces(m, "flat", P, z, 0, h, col)
            continue
        if kind == "hedge": _hedge(m, P, z, h, lod, r)
        elif kind == "wall": _plaster_wall(m, P, z, h, lod, r)
        elif kind == "bars": _bar_fence(m, P, z, h, lod, r)
        else: _picket_fence(m, P, z, h, lod, r, palisade=r.random() < 0.6)
    # gates in the gaps
    for a, b in merged:
        t = (a + b) / 2
        c = ls.interpolate(t)
        p0, p1 = ls.interpolate(max(0, t - 0.8)), ls.interpolate(min(L, t + 0.8))
        ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
        w = min(b - a, GATE_W)
        x, y = c.x, c.y
        z = ground(x, y)
        if lod: continue
        gk = r.choices(("wood", "metal", "open"), (45, 35, 20))[0]
        if gk != "open":
            _gate_leaf(m, x, y, z, ang, w, gk, r, lod)
        else:
            for u in (-w / 2, w / 2):
                xx, yy = x + u * math.cos(ang), y + u * math.sin(ang)
                _post(m, "concrete", xx, yy, ground(xx, yy) - 0.1, h + 0.1, 0.1, CONCRETE)


# ---------------------------------------------------------------- streets stay open
def _open(m, l):
    """The line without the parts where a street crosses (ks.roads.clear). A line that crosses no street comes back unchanged."""
    from ks import roads as R
    pts = l["pts"]
    if len(pts) < 2: return [l]
    q = R.clear(pts)
    if sum(LineString(p).length for p in q) > LineString([p[:2] for p in pts]).length - .05: return [l]
    if not q and l["id"]: m.cover(l["id"])
    return [{**l, "pts": [list(p) for p in s]} for s in q]


# ---------------------------------------------------------------- entry point

def build(cell, m, lod):
    r = rng(cell, "barriers")
    from ks import roads as R
    for l in [q for l in D.in_cell("lines", cell) for q in (_open(m, l) if l["kind"].startswith("barrier=") and l["kind"] != "barrier=bollard" else [l])]:
        k = l["kind"]
        try:
            if k == "barrier=fence": _fence_line(m, l, lod, r)
            elif k == "barrier=wall": _wall_line(m, l, lod, r)
            elif k in ("barrier=hedge", "barrier=gate", "barrier=sliding_gate", "barrier=bollard",
                       "barrier=delineators", "barrier=planter", "barrier=tyres"):
                if k in ("barrier=hedge", "barrier=gate", "barrier=sliding_gate"): _fence_line(m, l, lod, r)
                elif k == "barrier=bollard":
                    if not lod:
                        for p in (p for p in l["pts"] if not R.in_lane(p[0], p[1], 0)): _bollard(m, p[0], p[1], ground(p[0], p[1]), lod, r)
                        m.cover(l["id"])
                else: _misc_line(m, l, lod, r)
            elif k == "barrier=retaining_wall": _retaining(m, l, lod, r)
        except Exception as e:                                 # one bad line must not kill the cell
            m.notes.append(f"{cell}: {l['id']} {k}: {type(e).__name__}: {e}")
    _points(cell, m, lod, r)
    try:
        _gardens(cell, m, lod)
    except Exception as e:
        m.notes.append(f"{cell}: gardens: {type(e).__name__}: {e}")