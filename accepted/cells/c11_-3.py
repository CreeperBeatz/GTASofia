"""c11_-3 — the old village along 409-та street.

The map has no fence lines here, so the cell adds what a village street really has:
- a low yard fence in front of every house (wooden pickets / planks / wire mesh,
  varied per house), with a gate opening at the door;
- worn dirt desire paths from each gate to the street edge;
- a paved forecourt, bench and bin at the kiosk;
- a few vegetable plots behind the houses.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c11_-3"
PATH_W = .9                         # desire path half-width... full width 2 * .45
FENCE_H = {"picket": 1.25, "plank": 1.55, "mesh": 1.6}
POST_STEP = 2.6
GATE_W = 2.2
WOOD = "#8a7355"
WOOD_DARK = "#6f5f4c"
METAL = "#a7adae"
SOIL = "#8a6f52"
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "parking": 0.0,
       "carriageway": 0.0, "bare": .06}


def _houses(cell):
    out = []
    for b in D.in_cell("buildings", cell):
        if b["id"] == "w174749179": continue                # the 5-floor brick block: no village yard
        if b.get("kind") == "retail": continue              # the kiosk gets its own forecourt
        out.append(b)
    return out


def _edge_mid(b, i):
    ring = b["ring"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
    nx, ny = dy / L, -dx / L
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), (dx / L, dy / L), (nx, ny), L


def _nearest_road(b, box, dmax=40.0):
    """Nearest drivable road line to the house, as (line, nearest point)."""
    c = Point(sum(p[0] for p in b["ring"]) / len(b["ring"]), sum(p[1] for p in b["ring"]) / len(b["ring"]))
    best = None
    for rd in R.drivable():
        ln = R.line(rd)
        if not ln.intersects(box.buffer(dmax)): continue
        d = ln.distance(c)
        if d > dmax: continue
        if best is None or d < best[0]: best = (d, ln, ln.interpolate(ln.project(c)), rd)
    return best


def _front_edge(b, ln, q):
    """Building edge whose outward normal looks at the road and is nearest to it."""
    best = None
    for e in b["edges"]:
        (mx, my), (tx, ty), (nx, ny), L = _edge_mid(b, e["i"])
        vx, vy = q.x - mx, q.y - my; vl = math.hypot(vx, vy) or 1
        if (nx * vx + ny * vy) / vl < .3: continue           # normal must face the road
        d = vl
        if best is None or d < best[0]: best = (d, e, (mx, my), (tx, ty), (nx, ny), L)
    return best


# ---------------------------------------------------------------- fence
def _fence_span(m, p, q, h, kind, lod, r):
    zp, zq = ground(*p), ground(*q)
    if lod >= 1:
        m.quad("wood" if kind != "mesh" else "metal",
               (p[0], p[1], zp + h - .05), (q[0], q[1], zq + h - .05),
               (q[0], q[1], zq + h + .05), (p[0], p[1], zp + h + .05),
               color=WOOD if kind != "mesh" else METAL)
        return
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy)
    ox, oy = -dy / (L or 1) * .06, dx / (L or 1) * .06         # rails sit behind the boards
    if kind == "picket":
        col = WOOD
        for pt, z in ((p, zp), (q, zq)):
            m.box("wood", (pt[0], pt[1], z + h / 2 - .05), (.09, .09, h + .1), color=WOOD_DARK)
        m.quad("wood", (p[0], p[1], zp + .1), (q[0], q[1], zq + .1),
               (q[0], q[1], zq + h - .05), (p[0], p[1], zp + h - .05), color=col)
        for f in (.35, .72):                                  # two rails behind the boards
            m.quad("wood", (p[0] - ox, p[1] - oy, zp + h * f), (q[0] - ox, q[1] - oy, zq + h * f),
                   (q[0] - ox, q[1] - oy, zq + h * f + .09), (p[0] - ox, p[1] - oy, zp + h * f + .09), color=WOOD_DARK)
    elif kind == "plank":
        for pt, z in ((p, zp), (q, zq)):
            m.box("wood", (pt[0], pt[1], z + h / 2 - .05), (.09, .09, h + .1), color=WOOD_DARK)
        m.quad("wood", (p[0], p[1], zp + .08), (q[0], q[1], zq + .08),
               (q[0], q[1], zq + h), (p[0], p[1], zp + h), color=WOOD)
        m.quad("wood", (p[0] + ox, p[1] + oy, zp + h - .06), (q[0] + ox, q[1] + oy, zq + h - .06),
               (q[0] + ox, q[1] + oy, zq + h + .04), (p[0] + ox, p[1] + oy, zp + h + .04), color=WOOD_DARK)
    else:                                                       # wire mesh
        for pt, z in ((p, zp), (q, zq)):
            m.box("metal", (pt[0], pt[1], z + h / 2 - .05), (.07, .07, h + .1), color=METAL)
        m.quad("metal", (p[0], p[1], zp + h - .04), (q[0], q[1], zq + h - .04),
               (q[0], q[1], zq + h + .04), (p[0], p[1], zp + h + .04), color=METAL)
        m.quad("metal", (p[0], p[1], zp + .25), (q[0], q[1], zq + .25),
               (q[0], q[1], zq + h - .06), (p[0], p[1], zp + h - .06), color=METAL)


def _fence_run(m, a, bpt, h, kind, lod, seed, gate_at=None):
    """One straight fence run from a to b (2D); optional gate gap at parameter t."""
    r = rng(seed, "fence")
    dx, dy = bpt[0] - a[0], bpt[1] - a[1]; L = math.hypot(dx, dy)
    if L < 1: return
    steps = max(1, int(round(L / POST_STEP)))
    for k in range(steps):
        t0, t1 = k / steps, (k + 1) / steps
        if gate_at is not None and t0 <= gate_at <= t1: continue
        p = (a[0] + dx * t0, a[1] + dy * t0); q = (a[0] + dx * t1, a[1] + dy * t1)
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if R.in_lane(*mid, .45): continue
        _fence_span(m, p, q, h, kind, lod, r)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if cell != CELL: return
    box = cell_box(cell)
    sf = surfaces(cell)

    for b in _houses(cell):
        nr = _nearest_road(b, box)
        if nr is None: continue
        d, ln, q, rd = nr
        fe = _front_edge(b, ln, q)
        if fe is None: continue
        _, e, (mx, my), (tx, ty), (nx, ny), L = fe
        rr = rng(b["id"], "yard")
        kind = rr.choice(("picket", "picket", "plank", "mesh"))
        h = FENCE_H[kind]
        # the fence may not stand in the street: clamp the setback to the room there is
        dc = ln.distance(Point(mx, my))
        fd = min(rr.uniform(2.2, 4.2), dc - (rd["width"] / 2 + 1.0))
        fl = L / 2 + rr.uniform(.5, 2.5)                       # half length of the run
        a = (mx - tx * fl + nx * fd, my - ty * fl + ny * fd)
        b2 = (mx + tx * fl + nx * fd, my + ty * fl + ny * fd)
        # keep the run inside the cell and out of the street
        gate_t = .5
        if fd >= 1.0 and dc <= 20 and lod == 0:
            _fence_run(m, a, b2, h, kind, lod, b["id"], gate_t)
        # desire path: door -> gate -> street edge
        gp = (mx + nx * fd, my + ny * fd)
        # walk from the gate towards the road until just outside the lane
        vx, vy = q.x - gp[0], q.y - gp[1]; vl = math.hypot(vx, vy) or 1
        vx, vy = vx / vl, vy / vl
        stop = None
        for t in np.arange(0, vl + 6, .3):
            x2, y2 = gp[0] + vx * t, gp[1] + vy * t
            if R.in_lane(x2, y2, .35): stop = (x2 - vx * .4, y2 - vy * .4); break
        else:
            stop = (gp[0] + vx * min(vl, 8), gp[1] + vy * min(vl, 8))
        if stop is None: stop = (gp[0] + vx * 3, gp[1] + vy * 3)
        path = LineString([(mx, my), gp, stop]).buffer(.45, cap_style=1, join_style=2)
        path = path.difference(R._lane_area(.35)).intersection(box)
        if not path.is_empty:
            m.drape("soil", path, .085, 2.0, color="#8a7458")

    # ---- kiosk forecourt
    k = D.by_id.get("w1209135163") if hasattr(D, "by_id") else None
    if k is None:
        k = next((b for b in D.in_cell("buildings", cell) if b.get("kind") == "retail"), None)
    if k is not None:
        e = max(k["edges"], key=lambda e: e["len"] if e.get("party", 0) < .5 else -1)
        (mx, my), (tx, ty), (nx, ny), L = _edge_mid(k, e["i"])
        cx, cy = mx + nx * 2.3, my + ny * 2.3
        ring = [(cx + u * tx * 3.2 + v * nx * 2.2, cy + u * ty * 3.2 + v * ny * 2.2)
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        g = Polygon(ring)
        if not R.in_lane(cx, cy, .5):
            m.drape("paving", g.intersection(box), .15, 2.0)

    if lod >= 1: return

    # ---- vegetable plots in the open ground behind the houses
    r = rng(CELL, "plots")
    cands = []
    x0, y0, x1, y1 = box.bounds
    for _ in range(600):
        x, y = r.uniform(x0 + 8, x1 - 8), r.uniform(y0 + 8, y1 - 8)
        p = Point(x, y)
        ds = [p.distance(Polygon(b["ring"])) for b in D.in_cell("buildings", cell)]
        if not ds or min(ds) < 7 or min(ds) > 16: continue      # behind a house, not in the open field
        if R.in_lane(x, y, 1.5): continue
        c = None
        for k2, g2 in sf.items():
            if k2 in ("grass", "wood", "bare", "yard") and not g2.is_empty and g2.contains(p): c = k2; break
        if c is None: continue
        if any(math.dist((x, y), c2) < 14 for c2 in cands): continue
        cands.append((x, y))
        if len(cands) >= 3: break
    for i, (x, y) in enumerate(cands):
        ang = r.uniform(-25, 25)
        w, d = r.uniform(4.5, 6.5), r.uniform(7, 9)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        ring = [(x + u * w / 2 * ca - v * d / 2 * sa, y + u * w / 2 * sa + v * d / 2 * ca)
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        g = Polygon(ring)
        if R.in_lane(x, y, 1.0) or any(R.line(rd).distance(Point(x, y)) < rd["width"] / 2 + 2 for rd in R.drivable()): continue
        g = g.difference(R._lane_area(.8)).intersection(box)    # never cover a traffic lane
        if g.is_empty or g.area < 6: continue
        la = R._lane_area(.1)                                   # checker's lane buffer
        m.drape("soil", g, .09, 2.0, color="#7d6a4e")
        if lod == 0:                                            # low wooden border
            for j in range(4):
                p1, p2 = ring[j], ring[(j + 1) % 4]
                if LineString([p1, p2]).intersects(la): continue
                zm = (ground(*p1) + ground(*p2)) / 2
                m.box("wood", ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, zm + .11),
                      (math.dist(p1, p2), .1, .22), rot=math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0])), color=WOOD_DARK)
            nrow = 4                                            # rows of low vegetables
            half = (w - 1.4) / 2
            for k3 in range(nrow):
                v = -d / 2 + (k3 + .5) * d / nrow
                rx, ry = x - v * sa, y + v * ca
                a1, a2 = (rx - half * ca, ry - half * sa), (rx + half * ca, ry + half * sa)
                if LineString([a1, a2]).buffer(.35).intersects(la): continue
                zm2 = ground(rx, ry)
                m.box("grass", (rx, ry, zm2 + .15), (w - 1.4, .7, .34),
                      rot=math.degrees(math.atan2(sa, ca)), color="#7d8a4a")


# ---------------------------------------------------------------- place
def place(cell):
    if cell != CELL: return
    k = next((b for b in D.in_cell("buildings", cell) if b.get("kind") == "retail"), None)
    if k is None: return
    e = max(k["edges"], key=lambda e: e["len"] if e.get("party", 0) < .5 else -1)
    (mx, my), (tx, ty), (nx, ny), L = _edge_mid(k, e["i"])
    r = rng("w1209135163", "forecourt")
    face = math.degrees(math.atan2(-nx, -ny))                   # towards the kiosk
    for side, nm in ((-1, "bench_iron"), (1, "bin_steel")):
        bx, by = mx + tx * side * 2.2 + nx * 2.6, my + ty * side * 2.2 + ny * 2.6
        if R.in_lane(bx, by, .5): continue
        yield "furniture/" + nm, bx, by, ground(bx, by) + .06, face + r.uniform(-5, 5), 1.0