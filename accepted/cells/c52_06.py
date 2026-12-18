"""c52_06: wooded slope above the Slatina rail fringe. One warehouse (w166204036, rotated 45 deg)
stands in a gravel industrial pad at the west, two old rail spurs (OSM kind=track) run down the
middle of the cell and nobody else draws them: this file lays ballast, sleepers and rusty rails
on both corridors, a gravel door apron at the warehouse, drums and a pallet, and a bench + bin
where the trail reaches the door. The rest of the cell stays wood; the trees come from props."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box

DZ_BALLAST = .14        # ballast top above terrain
DZ_PATH = .09
BALLAST_COL = "#9a948a"  # oily grey-brown bed, otherwise the raw texture reads as pale gravel
GAUGE2 = .7175          # half gauge of the 1435 mm spur
RAIL_R = .055
RAIL_COL = "#7d7469"
SLEEP_COL = "#5f5342"
RUST = ("#8a5f43", "#77685a", "#6f7a70", "#94897b", "#7d5a40", "#8d8578")
WOOD = "#6b5a44"
GRAV_COL = "#c2bdb2"


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _track_ways(cell):
    """Clipped centre lines (x, y) of every kind=track road inside the cell, as shapely lines."""
    cb = cell_box(cell)
    out = []
    for r in D.roads:
        if r["kind"] != "track" or len(r["pts"]) < 2: continue
        ln = LineString([p[:2] for p in r["pts"]])
        if not ln.intersects(cb): continue
        g = ln.intersection(cb)
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            if q.geom_type == "LineString" and q.length > 3: out.append(q)
    return out


def _rails(m, lod, lines):
    step_dz = 2 if lod == 0 else 8               # coarser ground grid far away
    step = 2.0 if lod == 0 else 6.0              # rail sample spacing
    sides = 4 if lod == 0 else 3
    for line in lines:
        m.drape("ballast", line.buffer(1.8, cap_style=2, join_style=2), DZ_BALLAST, step_dz, BALLAST_COL)
        L = line.length
        n = int(L // step) + 1
        xs, ys = [], []
        for t in np.linspace(0, L, n):
            p = line.interpolate(float(t))
            xs.append(p.x); ys.append(p.y)
        xs, ys = np.array(xs), np.array(ys)
        dx, dy = np.gradient(xs), np.gradient(ys)
        l = np.maximum(np.hypot(dx, dy), 1e-9)
        nx, ny = -dy / l, dx / l
        zg = ground(xs, ys)
        for o in (GAUGE2, -GAUGE2):
            pts = [(xs[i] + nx[i] * o, ys[i] + ny[i] * o, float(zg[i]) + DZ_BALLAST + .13 + RAIL_R) for i in range(n)]
            m.tube("rail", pts, RAIL_R, sides, RAIL_COL)
        if lod == 0:
            for i in range(int(L // .8)):
                t = i * .8 + .4
                p = line.interpolate(float(t))
                q = line.interpolate(min(L, float(t) + .3))
                a = math.degrees(math.atan2(q.y - p.y, q.x - p.x)) + 90
                m.box("wood", (p.x, p.y, float(ground(p.x, p.y)) + DZ_BALLAST + .065), (2.3, .26, .13), a, SLEEP_COL)


def _drums(m, x, y, n, r, col, h=.92):
    for k in range(n):
        ox, oy = x + k * .68 * math.cos(.4), y + k * .68 * math.sin(.4)
        g = float(ground(ox, oy))
        ring = [(ox + r * math.cos(i * math.pi / 4 + .3), oy + r * math.sin(i * math.pi / 4 + .3)) for i in range(8)]
        m.prism("metal", ring, g - .04, g + h, [], color=col, top=True, top_color="#5d5348")


def build(cell, m, lod):
    r = rng(cell, "slope")
    _rails(m, lod, _track_ways(cell))

    # ---- gravel apron + worn soil at the warehouse door (its long north-east face)
    b = D.by_id["w166204036"]
    rr = _ccw(b["ring"])
    e = max(b["edges"], key=lambda e: e["len"]) if b["edges"] else None
    i = e["i"] if e else 1
    p, q = rr[i], rr[(i + 1) % len(rr)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    nx, ny = uy, -ux
    if ny < 0: nx, ny = -nx, -ny                      # outward = north-east
    dep = 5.0
    ap = Polygon([p, q, (q[0] + nx * dep, q[1] + ny * dep), (p[0] + nx * dep, p[1] + ny * dep)])
    sf = surfaces(cell)
    if sf.get("carriageway") is not None: ap = ap.difference(sf["carriageway"].buffer(.4))
    m.drape("gravel", ap, DZ_PATH, 2 if lod == 0 else 4, GRAV_COL)
    mid = ((p[0] + q[0]) / 2 + nx * dep, (p[1] + q[1]) / 2 + ny * dep)
    _drums(m, mid[0] - nx * 2.0 - ux * 4, mid[1] - ny * 2.0 - uy * 4, 3, .3, r.choice(RUST))
    if lod == 0:
        m.box("wood", (mid[0] - nx * 2.4 + ux * 3, mid[1] - ny * 2.4 + uy * 3, float(ground(mid[0], mid[1])) + .16),
              (1.2, .8, .14), math.degrees(math.atan2(uy, ux)), WOOD)


def place(cell):
    g = lambda x, y: float(ground(x, y))
    yield "furniture/bench", 8612.0, -292.5, g(8612, -292.5), 135, 1.0
    yield "furniture/bin_steel", 8609.0, -291.0, g(8609, -291), 135, 1.0
    yield "vehicles/hatch", 8617.0, -298.5, g(8617, -298.5), 135, 1.0
    yield "furniture/container_green", 8636.0, -322.0, g(8636, -322), 45, 1.0