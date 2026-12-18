"""c47_18 - front gardens of the villa quarter (Христо Ботев - северозапад).

The houses along Поп Груйо, the unpaved north road and the service lanes get
their front gardens: low fences (plaster wall with posts, metal bars on a
concrete base, painted palissade, clipped hedge), gates aligned with the front
door, a path from the gate to the door, gravel aprons where cars come in, and
yard clutter (clotheslines, wood piles, flowerbeds, a garden table). Shops get
a paved forecourt, sheds and garages a gravel apron.

Everything follows the terrain and every choice comes from rng(b.id, ...).
Helpers are copied inline; nothing is imported from other cell files.
lod 0 only - at distance the quarter reads from the buildings and the trees.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, kit
from ks.build import arch_of
from ks import roads as R

# --------------------------------------------------------------- palettes
PLASTER = ("#cfc9ba", "#c7c0af", "#d6d0c1", "#bbb5a7", "#c6c0b0", "#d1c7b3", "#b8b0a1", "#cabfae")
CONCRETE = "#b2aea5"
CAP = "#a4a096"
METAL = "#7d8388"
METAL_D = "#666c72"
RUST = "#7d6b55"
WOOD = ("#98826a", "#8b765e", "#a18d73")
PALISSADE = ("#79a988", "#6f9a80", "#84a88e", "#7aa78f")
CLOTH = ("#b9c0c4", "#c9b8a8", "#93a7b4", "#c4c0b2", "#a8b0a0")
FIREWOOD = "#7d6b52"
GATE_W = 2.6                 # gate opening in the front fence
MARGIN = 1.5                 # keep geometry this far inside the cell box

# --------------------------------------------------------------- small helpers

def _polys(g):
    if g is None: return []
    if g.geom_type == "Polygon": return [g]
    return [q for q in getattr(g, "geoms", [])]

def _gz(P):
    return np.asarray(ground(P[:, 0], P[:, 1]), dtype=float)

def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)

def _faces(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along the 3D line (P, z), z+v0 .. z+v1."""
    for i in range(len(P) - 1):
        _ds(m, mat,
            (P[i, 0], P[i, 1], z[i] + v0), (P[i + 1, 0], P[i + 1, 1], z[i] + v0),
            (P[i + 1, 0], P[i + 1, 1], z[i] + v1), (P[i, 0], P[i, 1], z[i] + v1), color)

def _cum(P):
    return np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]

def _at(P, z, u):
    """Point (x, y, z) at arclength u along the polyline."""
    s = _cum(P)
    i = int(np.searchsorted(s, u, "right")) - 1
    i = min(max(i, 0), len(P) - 2)
    t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
    return (P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t,
            P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t,
            z[i] + (z[i + 1] - z[i]) * t)

def _post(m, mat, x, y, zb, h, s=0.07, color=None):
    m.box(mat, (x, y, zb + h / 2), (s, s, h), color=color, bottom=False)

def _cap(m, P, z, h, w, t, color=None):
    """Solid coping along the run, top at z+h."""
    prof = [(-w / 2, h), (w / 2, h), (w / 2, h + t), (-w / 2, h + t)]
    m.sweep("concrete", prof, P, z=lambda xs, ys: ground(xs, ys) + 0, closed=True, color=color)

def _path(m, a, b, w, mat):
    """Flat path strip from a to b (2D points), on the terrain."""
    m.ribbon(mat, [a, b], w, z=lambda xs, ys: ground(xs, ys) + 0.05)

def _clip(g, box, buildings, pav, lane):
    """A yard surface: inside the cell, off the buildings, the pavement and the lanes."""
    g = g.intersection(box)
    for cut in (buildings, pav, lane):
        if cut is not None and not cut.is_empty:
            g = g.difference(cut)
    return g if not g.is_empty else None

# --------------------------------------------------------------- fence kinds

def _wall_run(m, P, z, h, r):
    """Plastered wall, concrete posts and coping - the standard villa front."""
    _faces(m, "plaster" if r.random() < 0.7 else "plaster_rough", P, z, -0.2, h, r.choice(PLASTER))
    _cap(m, P, z, h, 0.34, 0.08, CAP)
    s = _cum(P)
    n = max(2, int(round(s[-1] / 2.6)))
    for k in np.linspace(0, s[-1], n + 1):
        x, y, zz = _at(P, z, k)
        _post(m, "concrete", x, y, zz - 0.05, h + 0.14, 0.16, "#b6b2a9")

def _bar_run(m, P, z, h, r):
    """Metal bars on a low concrete base."""
    col = RUST if r.random() < 0.1 else (METAL if r.random() < 0.5 else METAL_D)
    hb = 0.35
    _faces(m, "concrete", P, z, -0.15, hb, CONCRETE)
    _faces(m, "metal", P, z, h - 0.05, h + 0.01, col)               # top rail
    s = _cum(P)
    nb = max(1, int(s[-1] / 0.42))
    for k in range(nb + 1):
        x, y, zz = _at(P, z, s[-1] * k / nb)
        _ds(m, "metal", (x - 0.02, y - 0.02, zz + hb), (x + 0.02, y + 0.02, zz + hb),
            (x + 0.02, y + 0.02, zz + h - 0.05), (x - 0.02, y - 0.02, zz + h - 0.05),
            RUST if r.random() < 0.12 else col)
    n = max(2, int(round(s[-1] / 3.0)))
    for k in np.linspace(0, s[-1], n + 1):
        x, y, zz = _at(P, z, k)
        _post(m, "metal", x, y, zz + hb - 0.05, h - hb + 0.05, 0.08, col)

def _picket_run(m, P, z, h, r):
    """Boards on two rails; often the painted palissade mint of photo 117."""
    pal = r.random() < 0.6
    col = r.choice(PALISSADE) if pal else r.choice(WOOD)
    _faces(m, "concrete", P, z, -0.12, 0.1, CONCRETE)
    s = _cum(P)
    nb = max(1, int(s[-1] / 0.26))
    for k in range(nb + 1):
        x, y, zz = _at(P, z, s[-1] * k / nb)
        _ds(m, "wood", (x - 0.05, y - 0.05, zz + 0.08), (x + 0.05, y + 0.05, zz + 0.08),
            (x + 0.05, y + 0.05, zz + h), (x - 0.05, y - 0.05, zz + h), col)
    _faces(m, "wood", P, z, h * 0.4, h * 0.4 + 0.09, "#6f5f4c")
    _faces(m, "wood", P, z, h * 0.82, h * 0.82 + 0.09, "#6f5f4c")

def _gate(m, x, y, z, ang, w, r):
    """Gate leaf across the opening: wood boards, metal bars or sheet."""
    c, s = math.cos(ang), math.sin(ang)
    h = 1.3
    kind = r.choices(("wood", "metal", "open"), (45, 35, 20))[0]
    col = r.choice(("#42484d", "#4d545a")) if kind == "metal" else r.choice(WOOD)
    for u in (-w / 2 - 0.07, w / 2 + 0.07):
        _post(m, "concrete", x + u * c, y + u * s, z - 0.1, h + 0.35, 0.14, CONCRETE)
    if kind == "open":
        return
    def pt(u, v, n=0.04):
        return (x + u * c - n * s, y + u * s + n * c, z + v)
    if kind == "metal":
        _ds(m, "metal", pt(-w / 2, 0.1), pt(w / 2, 0.1), pt(w / 2, 0.18), pt(-w / 2, 0.18), col)
        _ds(m, "metal", pt(-w / 2, h - 0.08), pt(w / 2, h - 0.08), pt(w / 2, h), pt(-w / 2, h), col)
        nb = max(3, int(w / 0.32))
        for k in range(1, nb):
            u = -w / 2 + w * k / nb
            _ds(m, "metal", pt(u, 0.18), pt(u + 0.04, 0.18), pt(u + 0.04, h - 0.08), pt(u, h - 0.08), col)
    else:
        n = max(2, int(w / 0.55))
        for k in range(n):
            u0 = -w / 2 + w * k / n + 0.02
            u1 = -w / 2 + w * (k + 1) / n - 0.02
            _ds(m, "wood", pt(u0, 0.06, 0.03), pt(u1, 0.06, 0.03), pt(u1, h - 0.02, 0.03), pt(u0, h - 0.02, 0.03), col)
        _ds(m, "wood", pt(-w / 2, h * 0.55, 0.05), pt(w / 2, h * 0.55, 0.05),
            pt(w / 2, h * 0.55 + 0.12, 0.05), pt(-w / 2, h * 0.55 + 0.12, 0.05), "#6f5f4c")

# --------------------------------------------------------------- yard clutter

def _clutter(m, b, p, t, nrm, s, du, L, box, others, r):
    """One or two things in the yard strip between wall and fence."""
    zone = (du + 1.3, L - 0.7) if r.random() < 0.5 else (0.7, du - 1.3)
    if zone[1] - zone[0] < 2.0:
        zone = (du + 1.3, L - 0.7) if zone[0] > du else (0.7, du - 1.3)
    if zone[1] - zone[0] < 2.0: return
    what = r.choices(("clothes", "wood", "flowers", "table"), (30, 25, 30, 15))[0]
    v = s * 0.55 + r.uniform(-0.5, 0.5)
    ang = math.degrees(math.atan2(t[1], t[0]))
    if what == "clothes":
        u1, u2 = zone
        if u2 - u1 < 2.5: return
        pts = []
        for u in (u1 + 0.2, (u1 + u2) / 2, u2 - 0.2):
            x, y = p + t * u + nrm * v
            if not box.contains(Point(x, y)) or any(o.contains(Point(x, y)) for o in others): continue
            if R.in_lane(x, y, 0.4): continue
            zg = ground(x, y)
            m.tube("metal", [(x, y, zg - 0.05), (x, y, zg + 1.95)], 0.035, sides=5, color=METAL_D)
            pts.append((x, y, zg + 1.9))
        for a, bq in zip(pts[:-1], pts[1:]):
            m.tube("metal", [a, bq], 0.008, sides=4, color="#8a8f94")
        for _ in range(r.randrange(0, 4)):
            if len(pts) < 2: break
            a, bq = pts[r.randrange(len(pts) - 1)], pts[r.randrange(1, len(pts))]
            u = r.uniform(0.25, 0.75)
            x = a[0] + (bq[0] - a[0]) * u
            y = a[1] + (bq[1] - a[1]) * u
            zz = a[2] + (bq[2] - a[2]) * u
            w = r.uniform(0.55, 0.8)
            dx, dy = (bq[0] - a[0]), (bq[1] - a[1])
            l2 = math.hypot(dx, dy) or 1
            dx, dy = dx / l2 * w / 2, dy / l2 * w / 2
            _ds(m, "fabric", (x - dx, y - dy, zz - 0.03), (x + dx, y + dy, zz - 0.03),
                (x + dx, y + dy, zz - 0.95), (x - dx, y - dy, zz - 0.95), r.choice(CLOTH))
    elif what == "wood":
        u = r.uniform(zone[0] + 0.8, zone[1] - 0.8)
        x, y = p + t * u + nrm * (v + 0.2)
        if not box.contains(Point(x, y)) or any(o.contains(Point(x, y)) for o in others) or R.in_lane(x, y, 0.4): return
        zg = ground(x, y)
        ln = r.uniform(1.1, 1.7)
        m.box("wood", (x, y, zg + 0.42), (ln, 0.72, 0.85), ang, FIREWOOD)
        if r.random() < 0.45:
            m.box("wood", (x + nrm[0] * 0.05, y + nrm[1] * 0.05, zg + 0.98), (ln * 0.7, 0.6, 0.3), ang + r.uniform(-6, 6), "#8a785e")
    elif what == "flowers":
        side = 1 if zone[0] > du else -1
        rl = min(r.uniform(1.6, 3.0), L - 1.0 - (du + 0.8) if side > 0 else du - 1.6)
        if rl < 1.2: return
        u0 = du + 0.8 if side > 0 else du - 0.8 - rl
        uc = u0 + rl / 2
        x, y = p + t * uc + nrm * 0.5
        if not box.contains(Point(x, y)) or any(o.contains(Point(x, y)) for o in others): return
        zg = ground(x, y)
        m.box("soil", (x, y, zg + 0.07), (rl, 0.6, 0.16), ang, "#5d4f3e")
        for _ in range(int(rl * 2.4)):
            ux = r.uniform(-rl / 2 + 0.15, rl / 2 - 0.15)
            vx = r.uniform(-0.18, 0.18)
            cx, cy = x + ux * math.cos(math.radians(ang)) - vx * math.sin(math.radians(ang)), \
                     y + ux * math.sin(math.radians(ang)) + vx * math.cos(math.radians(ang))
            sz = r.uniform(0.28, 0.44)
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            ex = np.array([ca * sz / 2, sa * sz / 2])
            m.quad("leaf", (cx - ex[0], cy - ex[1], zg + 0.14), (cx + ex[0], cy + ex[1], zg + 0.14),
                   (cx + ex[0], cy + ex[1], zg + 0.14 + sz), (cx - ex[0], cy - ex[1], zg + 0.14 + sz),
                   uv=np.array([[0, 0], [1, 0], [1, 1], [0, 1]]))
    else:                                                                  # garden table
        u = r.uniform(zone[0] + 0.7, zone[1] - 0.7)
        x, y = p + t * u + nrm * v
        if not box.contains(Point(x, y)) or any(o.contains(Point(x, y)) for o in others) or R.in_lane(x, y, 0.4): return
        zg = ground(x, y)
        m.box("concrete", (x, y, zg + 0.36), (1.15, 0.78, 0.72), ang, "#b8b4ab")
        m.box("concrete", (x, y + 0.75, zg + 0.22), (1.15, 0.32, 0.44), ang, "#aca89f")

# --------------------------------------------------------------- one front garden

def _front_garden(m, b, sf, fenced, box, others, rl, lane, r):
    # the front is the edge nearest a street and facing it, not necessarily main_edge
    ring = [tuple(pt[:2]) for pt in b["ring"]]
    door_i = (b.entrances[0]["edge"] if b["entrances"] else (b.main_edge() or {}).get("i"))
    e = None
    best = 1e9
    for ed in b["edges"]:
        if ed["len"] < 3.0 or ed.get("party", 0) > 0.5: continue
        i = ed["i"]
        p0 = np.array(ring[i], float)
        q0 = np.array(ring[(i + 1) % len(ring)], float)
        mid = (p0 + q0) / 2
        n0 = np.array(ed["normal"], float)
        n0 /= np.hypot(*n0) or 1
        d, tp = 1e9, None
        for ln in rl:
            q = ln.intersection(shapely.LineString([mid, mid + n0 * 30]))
            if q.is_empty: continue
            c = q.centroid
            dd = math.hypot(c.x - mid[0], c.y - mid[1])
            if dd < d: d, tp = dd, c
        if tp is None or d > 30: continue
        if (tp.x - mid[0]) * n0[0] + (tp.y - mid[1]) * n0[1] < 0.3 * d: continue   # must face the street
        if d < best: best, e = d, ed
    if e is None: e = b.main_edge()
    if not e or e["len"] < 3.0: return
    i = e["i"]
    p = np.array(ring[i], float)
    q = np.array(ring[(i + 1) % len(ring)], float)
    d = q - p
    L = float(np.hypot(*d))
    if L < 3.0: return
    t = d / L
    nrm = np.array(e["normal"], float)
    nrm = nrm / (np.hypot(*nrm) or 1)
    if float(np.dot(nrm, np.array([t[1], -t[0]]))) < 0: nrm = -nrm          # outward for a ccw ring

    # door / gate position, same bay maths as the house arch
    area = Polygon(ring).area
    nb = max(1, round(L / (3.4 + .8 * min(1, max(0, (area - 160) / 120)))))
    sbay = L / nb
    du = (nb // 2) * sbay + (sbay - 1.0) / 2 if nb >= 3 and i == door_i else L / 2
    du = min(max(du, GATE_W / 2 + 0.6), L - GATE_W / 2 - 0.6)

    # fence line: setback from the lane edge, then clear of lane, pavement,
    # neighbours and the cell edge
    mid = (p + q) / 2
    dl = lane.boundary.distance(Point(*mid)) if not lane.contains(Point(*mid)) else 0.0
    s0 = min(5.6, max(2.3, dl - 1.0)) + r.uniform(-0.4, 0.6)
    seg = None
    for s in (s0, s0 - 0.8, 2.4):
        if s < 2.2: continue
        a = p + nrm * s
        bq = q + nrm * s
        ok = True
        for k in range(7):
            x, y = a + (bq - a) * (k / 6)
            pt = Point(x, y)
            if not box.contains(pt): ok = False; break
            if lane.contains(pt): ok = False; break
            if sf.get("pavement") is not None and sf["pavement"].contains(pt): ok = False; break
            if any(o.contains(pt) for o in others): ok = False; break
        if ok:
            seg = (a, bq, s)
            break
    if seg is None: return
    a, bq, s = seg
    # already fenced by the ground layer? (yard edge along the pavement)
    line = LineString([a, bq])
    for fl in fenced:
        if line.distance(fl) < 6.0: return

    kind = r.choices(("hedge", "wall", "bars", "picket"), (20, 38, 22, 20))[0]
    h = {"hedge": r.uniform(1.0, 1.2), "wall": r.uniform(1.15, 1.45),
         "bars": r.uniform(1.4, 1.7), "picket": r.uniform(1.3, 1.6)}[kind]
    gw = GATE_W if r.random() < 0.7 else r.uniform(1.6, 2.2)

    def offset_run(u0, u1):
        n = max(2, int(math.ceil((u1 - u0) / 2.0)))
        P = np.asarray([p + t * (u0 + (u1 - u0) * k / n) + nrm * s for k in range(n + 1)])
        return P, _gz(P)

    for u0, u1 in ((0.0, du - gw / 2), (du + gw / 2, L)):
        if u1 - u0 < 0.5: continue
        P, z = offset_run(u0, u1)
        bad = False
        for x, y in P[:, :2]:
            pt = Point(x, y)
            if R.in_lane(x, y, 0.35) or any(o.contains(pt) for o in others) or not box.contains(pt):
                bad = True; break
        if bad: continue
        if kind == "hedge": kit.hedge(m, P, z, h, 0, r)
        elif kind == "wall": _wall_run(m, P, z, h, r)
        elif kind == "bars": _bar_run(m, P, z, h, r)
        else: _picket_run(m, P, z, h, r)

    # gate at the opening
    gx, gy = p + t * du + nrm * s
    gpt = Point(gx, gy)
    if box.contains(gpt) and not R.in_lane(gx, gy, 0.35) and not any(o.contains(gpt) for o in others):
        _gate(m, gx, gy, ground(gx, gy), math.atan2(t[1], t[0]), gw, r)

    # path: gate -> front door; then a stub towards the carriageway
    door = p + t * du + nrm * 0.12
    paved = sf.get("pavement") is not None and sf["pavement"].distance(Point(*door)) < 10.0
    _path(m, (gx, gy), tuple(door), 1.3, "paving" if paved else "gravel")
    carri = sf.get("carriageway")
    if carri is not None and not carri.is_empty:
        _, tgt = nearest_points(Point(gx, gy), carri)
        dd = math.hypot(tgt.x - gx, tgt.y - gy)
        if dd > 1.6:
            u = np.array([(tgt.x - gx) / dd, (tgt.y - gy) / dd])
            ln = min(dd - 0.6, 9.0)
            end = np.array([gx, gy]) + u * ln
            blocked = False
            while ln > 1.2:
                x, y = gx + u[0] * ln, gy + u[1] * ln
                if R.in_lane(x, y, 0.35): ln -= 0.4; end = np.array([gx, gy]) + u * ln; continue
                pt = Point(x, y)
                if any(o.contains(pt) for o in others):
                    blocked = True; break
                ln -= 0.4; end = np.array([gx, gy]) + u * ln
            if ln > 1.2 and not blocked:
                mat = "gravel" if r.random() < 0.55 else ("paving" if paved else "gravel")
                wdt = 2.6 if r.random() < 0.45 else 1.3
                _path(m, (gx, gy), tuple(end), wdt, mat)

    _clutter(m, b, p, t, nrm, s, du, L, box, others, r)

# --------------------------------------------------------------- entry point

def build(cell, m, lod):
    if lod: return                                                  # lod 0 only
    sf = surfaces(cell)
    bs = D.in_cell("buildings", cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    box = sbox(x0 + MARGIN, y0 + MARGIN, x1 - MARGIN, y1 - MARGIN)

    # segments the ground layer already fences (yard edges along the pavement)
    fenced = []
    yards, pav = sf.get("yard"), sf.get("pavement")
    houses = [b for b in bs if arch_of(b) in ("house", "brick")]
    hp = [Polygon([tuple(pt[:2]) for pt in b["ring"]]) for b in houses]
    if yards is not None and pav is not None:
        pb = pav.buffer(0.9)
        for y in _polys(yards):
            if y.geom_type != "Polygon" or y.area < 60: continue
            if not any(y.distance(h) < 14 for h in hp): continue
            for bl in (y.boundary.geoms if y.boundary.geom_type == "MultiLineString" else [y.boundary]):
                if bl.geom_type != "LineString": continue
                cs = list(bl.coords)
                for a, bq in zip(cs[:-1], cs[1:]):
                    if LineString([a, bq]).intersection(pb).length > 1.0:
                        fenced.append(LineString([a, bq]))
    for l in D.in_cell("lines", cell):
        if l["kind"].startswith("barrier") and len(l["pts"]) >= 2:
            fenced.append(LineString([tuple(pt[:2]) for pt in l["pts"]]))

    # neighbouring buildings (adjacent cells count too: the checker tests them)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    nearb = [b for b in D.buildings
             if abs(b["centre"][0] - cx) < 130 and abs(b["centre"][1] - cy) < 130]
    buildings = shapely.unary_union([Polygon([tuple(pt[:2]) for pt in b["ring"]]) for b in nearb])
    lane = R._lane_area(0.3)
    rl = [shapely.LineString([tuple(pt[:2]) for pt in r["pts"]])
          for r in R.drivable() if shapely.LineString([tuple(pt[:2]) for pt in r["pts"]]).intersects(box.buffer(30))]

    for b in bs:
        arch = arch_of(b)
        others = [Polygon([tuple(pt[:2]) for pt in o["ring"]]) for o in nearb if o is not b]
        r = rng(b.id, "front")
        if arch in ("house", "brick"):
            _front_garden(m, b, sf, fenced, box, others, rl, lane, r)
        elif arch == "retail":
            _forecourt(m, b, box, buildings, pav, lane, others, r)
        else:                                                       # sheds, garages, warehouses
            _apron(m, b, box, buildings, pav, lane)

def _forecourt(m, b, box, buildings, pav, lane, others, r):
    e = b.main_edge()
    if not e: return
    ring = [tuple(pt[:2]) for pt in b["ring"]]
    p = np.array(ring[e["i"]], float)
    q = np.array(ring[(e["i"] + 1) % len(ring)], float)
    nrm = np.array(e["normal"], float)
    nrm /= np.hypot(*nrm) or 1
    t = (q - p) / (np.hypot(*(q - p)) or 1)
    corners = [p + nrm * 1.0, q + nrm * 1.0, q + nrm * 5.5, p + nrm * 5.5]
    g = _clip(Polygon(corners), box, buildings, pav, lane)
    if g is None or g.area < 6: return
    m.drape("paving", g, dz=0.05)
    # two planters at the ends of the frontage, clear of lane, neighbours and the cell edge
    for c in (p + nrm * 2.2 + t * 1.2, q + nrm * 2.2 - t * 1.2):
        pt = Point(*c)
        if not box.contains(pt) or R.in_lane(c[0], c[1], 0.6): continue
        if any(o.contains(pt) for o in others): continue
        zg = ground(*c)
        m.box("concrete", (c[0], c[1], zg + 0.25), (0.9, 0.9, 0.5), 0, "#b0aca3")
        P = np.asarray([c - t * 0.3, c + t * 0.3])
        kit.hedge(m, P, _gz(P), 0.75, 0, r, half=0.34)

def _apron(m, b, box, buildings, pav, lane):
    e = b.main_edge()
    if not e: return
    ring = [tuple(pt[:2]) for pt in b["ring"]]
    p = np.array(ring[e["i"]], float)
    q = np.array(ring[(e["i"] + 1) % len(ring)], float)
    nrm = np.array(e["normal"], float)
    nrm /= np.hypot(*nrm) or 1
    corners = [p + nrm * 0.5, q + nrm * 0.5, q + nrm * 3.4, p + nrm * 3.4]
    g = _clip(Polygon(corners), box, buildings, pav, lane)
    if g is None or g.area < 5: return
    m.drape("gravel", g, dz=0.04)

# --------------------------------------------------------------- props

def place(cell):
    """A few benches and bins where people actually stand: by the junction,
    along Поп Груйо and at the two shops."""
    def put(name, x, y, rot, scale=1.0):
        yield name, x, y, ground(x, y), rot, scale
    yield from put("furniture/bench", 7754.0, 2139.5, 205)
    yield from put("furniture/bench", 7700.5, 2101.0, 15)
    yield from put("furniture/bin_steel", 7790.5, 2003.5, 0)
    yield from put("furniture/bin_steel", 7610.5, 2047.0, 0)
    yield from put("furniture/postbox", 7764.5, 2121.5, 205)