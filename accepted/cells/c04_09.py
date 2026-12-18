"""c04_09 - the bus depot "Автобусен гараж Земляне": parked buses in the yard,
wheel stops and painted bays in front of the warehouse. Geometry only in lod 0."""
import math, functools
import numpy as np, shapely
from shapely.geometry import Point, box as SBox
from ks import D, ground, rng, Mesh
from ks import roads as RO

# ------------------------------------------------------------------ where things may stand
@functools.lru_cache(None)
def _blockers(cell):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]; near = SBox(x0, y0, x1, y1).buffer(50)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge")
                              and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs); return lane, hs

def _free(cell, x, y, r=1.6):
    lane, hs = _blockers(cell)
    s = SBox(x - r, y - r, x + r, y + r)
    return not lane.intersects(s) and not hs.intersects(s)

# ------------------------------------------------------------------ the parking rows in the yard
ROW_ROAD = "w661772130"                                          # the service road through the depot

@functools.lru_cache(None)
def _depot_line():
    """The long service-road record that runs through the depot yard (the id has two pieces)."""
    for e in RO.drivable():
        r = e[1] if isinstance(e, tuple) else e
        if r["id"] == ROW_ROAD and RO.line(r).distance(Point(-921, 274)) < 4: return RO.line(r)
    return RO.line(RO.by_id()[ROW_ROAD])

def _row(cell, side=1, off=9.0):
    """Bus slots along the depot road, `off` metres to one side.
    [(x, y, rot_deg, nx, ny), ...] with (nx, ny) pointing away from the road."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    L = _depot_line(); d = np.array(L.coords)
    out = []
    for t in np.arange(.06, .55, .055):
        p = L.interpolate(t, normalized=True)
        k = int(np.argmin(np.hypot(d[:, 0] - p.x, d[:, 1] - p.y)))
        q = d[min(k + 1, len(d) - 1)] - d[max(k - 1, 0)]
        q = q / (np.linalg.norm(q) or 1); n = np.array([q[1], -q[0]]) * side
        x, y = p.x + n[0] * off, p.y + n[1] * off
        if not (x0 + 8 < x < x1 - 8 and y0 + 8 < y < y1 - 8): continue     # a 12 m bus must stay in the cell
        if _free(cell, x, y, 1.4): out.append((x, y, math.degrees(math.atan2(q[1], q[0])), n[0], n[1]))
    return out

def _buses(cell):
    r = rng(cell, "depot")
    out = []
    for x, y, rot, nx, ny in _row(cell, side=1, off=9.0):
        out.append(("vehicles/bus", x, y, rot, 1.0))
        if r.random() < .6:
            out.append(("vehicles/ducato", x + nx * 5.5 + r.uniform(-1, 1), y + ny * 5.5 + r.uniform(-1, 1), rot + r.uniform(-4, 4), 1.0))
    return out

# ------------------------------------------------------------------ build: painted bays + wheel stops
def build(cell, m, lod):
    if lod > 0: return                                                # far away: props only
    for x, y, rot, nx, ny in _row(cell, side=1, off=9.0):
        a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
        z = ground(x, y)
        # wheel stop: one low concrete bar just behind where the bus nose stops
        m.box("concrete", (x + ca * 5.2, y + sa * 5.2, z + .09), (1.8, .3, .18), rot=rot, color="#b9b4aa")
        # painted bay lines at both ends of the slot
        for s in (-1, 1):
            px, py = x - sa * s * 1.9, y + ca * s * 1.9
            m.ribbon("marking", [(px - ca * 2.6, py - sa * 2.6), (px + ca * 2.6, py + sa * 2.6)], .12,
                     lambda xs, ys: ground(xs, ys) + .015, color="#cfcabc")

# ------------------------------------------------------------------ place: the buses themselves
def place(cell):
    for n, x, y, rot, sc in _buses(cell):
        if _free(cell, x, y, 1.0):
            yield n, x, y, ground(x, y), rot, sc
    r = rng(cell, "depot2")
    # waste containers by the big warehouse wall, away from the road
    for cx, cy in ((-952, 256), (-944, 253), (-936, 250)):
        if _free(cell, cx, cy, 2.5):
            yield "furniture/container", cx, cy, ground(cx, cy), r.uniform(0, 20), 1.0