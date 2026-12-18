"""c01_13: transport depot / garage-cooperative yard.

The big empty industrial yard gets what Sofia depots actually have: corrugated
sheet and bar fences along the street edges with wide gates, gravel aprons in
front of the hall doors, oil drums, wheel stops and worn dirt paths from the
gates to the road.  Houses keep their (barrier-module) garden fences.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ------------------------------------------------------------------ constants
SHEET = ["#8d8578", "#7f5638", "#6e7d84", "#8a5f43", "#94897b", "#7c6a54"]   # faded rusty sheeting
METAL = "#7d8388"; METAL_D = "#666c72"; CONC = "#b2aea5"; PANEL = "#b7b3a9"
DRUM = ["#7f5638", "#6e7d84", "#5d6f63", "#8a5f43", "#5f6a6e"]
GATE_W = 4.2            # depot gate opening (cars drive through)
FENCE_MIN_T, FENCE_MAX_T = 2.2, 7.0     # scan distance to carriageway that justifies a street fence
STEP = 2.5

TARGETS = ["w167324503", "w167324562", "w447094499", "w447094538", "w447094550",
           "w447094565", "w447094507", "w447094549", "m1858321071"]
HALLS = {"w167324503", "w447094538", "w447094550", "w447094499", "w447094565", "w447094507", "w447094549"}


def _polys(g):
    if g is None or g.is_empty: return []
    return [g] if g.geom_type == "Polygon" else [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]


def _ds(m, mat, a, b, c, d, color=None):
    """One quad, both windings."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _faces(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along the 3D line (P, z), from z+v0 to z+v1."""
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] + v0); b = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v0)
        c = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1); d = (P[i, 0], P[i, 1], z[i] + v1)
        _ds(m, mat, a, b, c, d, color)


def _post(m, x, y, zb, h, s=0.09, color=None):
    if R.in_lane(x, y, 0.35): return
    m.box("metal", (x, y, zb + h / 2), (s, s, h), color=color, bottom=False)


def _t_road(mid, n, car):
    """Distance along the outward normal from the edge midpoint to the carriageway."""
    if car is None: return None
    for t in np.arange(0.6, 14.0, 0.25):
        if car.contains(Point(mid[0] + n[0] * t, mid[1] + n[1] * t)): return float(t)
    return None


def _resample(a, b, step=STEP):
    d = math.dist(a, b); n = max(1, int(math.ceil(d / step)))
    return [np.array([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]) for k in range(n + 1)]


def _sheet_fence(m, P, z, h, col):
    _faces(m, "roof_metal", P, z, -0.06, h, col)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(2, int(round(s[-1] / 2.4)) + 1)
    for k in np.linspace(0, s[-1], n):
        i = min(int(np.searchsorted(s, k, "right")) - 1, len(P) - 2); i = max(i, 0)
        _post(m, P[i, 0], P[i, 1], z[i] - 0.1, h + 0.25, 0.09, METAL_D)


def _bar_fence(m, P, z, h, col):
    hb = 0.42
    _faces(m, "concrete", P, z, -0.2, hb, CONC)                    # plinth
    _faces(m, "metal", P, z, h - 0.05, h + 0.02, col)              # top rail
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    pstep = 2.5 if s[-1] < 40 else 5.0
    n = max(2, int(round(s[-1] / pstep)) + 1)
    for k in np.linspace(0, s[-1], n):
        i = min(int(np.searchsorted(s, k, "right")) - 1, len(P) - 2); i = max(i, 0)
        _post(m, P[i, 0], P[i, 1], z[i] - 0.1, h + 0.2, 0.08, col)
    nb = max(1, int(s[-1] / 0.3))
    for k in range(nb + 1):
        u = s[-1] * k / nb
        i = min(int(np.searchsorted(s, u, "right")) - 1, len(P) - 2); i = max(i, 0)
        x, y, zz = P[i, 0], P[i, 1], z[i] + hb
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; nx, ny = -dy / L2 * 0.024, dx / L2 * 0.024
        _ds(m, "metal", (x - nx, y - ny, zz), (x + nx, y + ny, zz), (x + nx, y + ny, zz + h - hb), (x - nx, y - ny, zz + h - hb), col)


def _panel_fence(m, P, z, h, col):
    _faces(m, "concrete_panel", P, z, -0.1, h, col)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(2, int(round(s[-1] / 2.4)) + 1)
    for k in np.linspace(0, s[-1], n):
        i = min(int(np.searchsorted(s, k, "right")) - 1, len(P) - 2); i = max(i, 0)
        _post(m, P[i, 0], P[i, 1], z[i] - 0.1, h + 0.06, 0.12, CONC)


def _fence_run(m, a, b, lod, r, own=None, hs=None):
    """One straight fence run: gate gap in the middle, parts in the traffic lane or inside a building clipped away."""
    L = math.dist(a, b)
    if L < 3.5: return
    kind = r.choices(("sheet", "bars", "panel", "sheet"), (46, 26, 16, 12))[0]
    h = {"sheet": r.uniform(2.0, 2.25), "bars": r.uniform(1.85, 2.0), "panel": r.uniform(1.9, 2.1)}[kind]
    col = r.choice(SHEET) if kind == "sheet" else (r.choice([METAL, METAL_D]) if kind == "bars" else PANEL)
    step = 1.25
    n = max(2, int(round(L / step)))
    pts = [np.array([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]) for k in range(n + 1)]
    s = [L * k / n for k in range(n + 1)]                       # distance along the run
    g0, g1 = (L - GATE_W) / 2, (L + GATE_W) / 2 if L > GATE_W + 2.5 else (-1, -1)
    ok = [(not R.in_lane(q[0], q[1], 0.35)) and not (g0 < s[i] < g1) and not (hs is not None and hs.contains(shapely.Point(q[0], q[1]))) for i, q in enumerate(pts)]
    k0 = None
    for i in range(n + 1):
        if ok[i] and k0 is None: k0 = i
        last = i == n
        if k0 is not None and (not ok[i] or last):
            k1 = i if ok[i] else i - 1
            if s[k1] - s[k0] >= 1.5:
                P = np.asarray(pts[k0:k1 + 1])
                z = np.asarray(ground(P[:, 0], P[:, 1]), dtype=float)
                if lod:
                    _faces(m, "flat", P, z, 0, h, col)
                else:
                    {"sheet": _sheet_fence, "bars": _bar_fence, "panel": _panel_fence}[kind](m, P, z, h, col)
            k0 = None
    if g1 > 0:                                                  # gate posts
        for t in (g0, g1):
            x, y = a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L
            if not R.in_lane(x, y, 0.35) and not lod: _post(m, x, y, ground(x, y) - 0.1, h + 0.25, 0.12, METAL_D)


def _drum(m, x, y, r):
    zb = ground(x, y) - 0.02
    m.revolve("metal", [(0, 0), (0.29, 0), (0.29, 0.86), (0.26, 0.9), (0, 0.9)], (x, y, zb), 10, color=r.choice(DRUM))


def build(cell, m, lod):
    if lod >= 2: return
    S = surfaces(cell)
    car, pav = S.get("carriageway"), S.get("pavement")
    if car is not None: shapely.prepare(car)
    box = cell_box(cell)
    other = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    hs = shapely.union_all(other)
    shapely.prepare(hs)
    for bid in TARGETS:
        b = D.by_id.get(bid)
        if not b or b.cell != cell: continue
        r = rng(bid, "yard")
        poly_b = Polygon(b.ring)
        for e in b.edges:
            if not e.get("road") or e["party"] > 0.5 or e["len"] < 4.0: continue
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            nx, ny = e["normal"]; mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            t = _t_road(mid, (nx, ny), car)
            # gravel apron in front of the doors
            if t and 1.6 <= t <= 9.5:
                dep = min(3.6, t - 0.7)
                ap = Polygon([p, q, (q[0] + nx * dep, q[1] + ny * dep), (p[0] + nx * dep, p[1] + ny * dep)])
                ap = ap.intersection(box)
                cut = car.buffer(0.15) if car is not None else None
                if pav is not None: cut = (cut.union(pav.buffer(0.15)) if cut else pav.buffer(0.15))
                for o in other:
                    if o is not poly_b: cut = o.union(cut) if cut else o
                ap = ap.difference(cut) if cut else ap
                if ap.area > 4:
                    m.drape("gravel", ap, 0.09, step=2.0)
            # street fence
            if lod == 0 and t and FENCE_MIN_T <= t <= FENCE_MAX_T:
                ft = max(2.0, t - 1.4)
                _fence_run(m, (p[0] + nx * ft, p[1] + ny * ft), (q[0] + nx * ft, q[1] + ny * ft), lod, rng(bid, "fence", e["i"]), hs=hs)
            # worn path from the gate towards the road
            if lod == 0 and t and FENCE_MIN_T <= t <= FENCE_MAX_T:
                ft = max(2.0, t - 1.4); g0 = (mid[0] + nx * ft, mid[1] + ny * ft); g1 = (mid[0] + nx * (t - 0.2), mid[1] + ny * (t - 0.2))
                dx, dy = g1[0] - g0[0], g1[1] - g0[1]; L2 = math.hypot(dx, dy) or 1
                px, py = -dy / L2 * 1.1, dx / L2 * 1.1
                pa = Polygon([(g0[0] - px, g0[1] - py), (g1[0] - px, g1[1] - py), (g1[0] + px, g1[1] + py), (g0[0] + px, g0[1] + py)])
                pa = pa.intersection(box)
                if car is not None: pa = pa.difference(car.buffer(0.2))
                if pa.area > 2: m.drape("gravel", pa, 0.09, step=2.0)
        # yard furniture: drums and wheel stops in front of the halls
        if lod == 0 and bid in HALLS:
            fr = sorted((e for e in b.edges if e["party"] < 0.5 and e["len"] >= 4), key=lambda e: e.get("road_dist", 99))
            if fr:
                e = fr[0]; p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
                nx, ny = e["normal"]
                for k in range(r.randint(2, 5)):
                    u = r.uniform(0.15, 0.85); off = r.uniform(1.2, 2.4)
                    x, y = p[0] + (q[0] - p[0]) * u + nx * off, p[1] + (q[1] - p[1]) * u + ny * off
                    if box.contains(Point(x, y)) and not R.in_lane(x, y, 0.5): _drum(m, x, y, r)
                if r.random() < 0.6:
                    u = r.uniform(0.3, 0.7); off = r.uniform(2.6, 3.2)
                    x, y = p[0] + (q[0] - p[0]) * u + nx * off, p[1] + (q[1] - p[1]) * u + ny * off
                    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
                    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                    corners = [(x + du * ca - dv * sa, y + du * sa + dv * ca) for du in (-.75, .75) for dv in (-.15, .15)]
                    if box.contains(Point(x, y)) and not any(R.in_lane(cx, cy, 0.5) for cx, cy in corners):
                        m.box("concrete", (x, y, ground(x, y) + 0.1), (1.5, 0.3, 0.2), rot=ang, color=CONC)