"""c-11_10, Gorna banya hillside quarter: villa gardens on a slope.

What the shared modules leave empty here, and what this file adds:
  - the yard of the German school (villa + garage hall inside): a tube fence along
    the mapped plot with a gate gap, a worn gravel walk from the gate to the villa;
  - gravel aprons in front of the garage rows (cadastre use 180 / shed kind);
  - a concrete seat wall on the stair landing where people of the slope rest;
  - bike racks under the metro entrance canopy, bins by the garages.
Nothing here invents landmarks: only fences, paths, seats, bins and racks.
"""
import math

from shapely.geometry import LineString, Point, Polygon, box as SBox

from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-11_10"

FENCE_H = 1.75          # tube fence of a school plot
POST_STEP = 2.6         # posts along the fence
BAR_STEP = .30          # vertical tube bars between posts
GATE_AT = .75           # gate gap on the south-east plot edge (share along it)
GATE_W = 2.4

_SF = {}


def _surfaces(cell):
    if cell not in _SF:
        _SF[cell] = surfaces(cell)
    return _SF[cell]


def _z(cell, x, y):
    """Surface height a prop stands on: the terrain plus the dz of the class under it."""
    for k, dz in (("pavement", .13), ("path_paved", .13), ("playground", .06), ("parking", .0),
                  ("grass", .06), ("yard", .06), ("bare", .06), ("industrial", .06),
                  ("path_unpaved", .02)):
        g = _surfaces(cell).get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y) + .06


def _polys(cell):
    """Solid building footprints; open canopies (kind roof) do not block a spot."""
    return [Polygon(b.ring) for b in D.buildings if b.cell == cell and b.kind != "roof"]


def _free(cell, x, y):
    p = Point(x, y)
    return (not any(g.contains(p) for g in _polys(cell))) and not R.in_lane(x, y)


def _school_plot(cell):
    for a in D.in_cell("areas", cell):
        if "school" in (a.get("kind") or ""):
            return a
    return None


def _edge_parts(ring, keep):
    """The part of every ring edge that lies inside the keep box, as metre pairs."""
    box = keep.bounds
    out = []
    for i in range(len(ring)):
        a, b = ring[i], ring[(i + 1) % len(ring)]
        ln = LineString([a, b]).intersection(SBox(*box))
        if ln.is_empty:
            continue
        for g in getattr(ln, "geoms", [ln]):
            if g.geom_type == "LineString" and g.length > 3:
                out.append((list(g.coords[0]), list(g.coords[-1])))
    return out


def _fence(m, p, q, gate=None):
    """One run of tube fence: posts, two rails, vertical bars. gate = point left open."""
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    n = max(1, round(L / POST_STEP))
    cuts = [L * i / n for i in range(n + 1)]
    if gate:
        gc = (gate[0] - p[0]) * ux + (gate[1] - p[1]) * uy
        cuts = [c for c in cuts if not (gc - GATE_W / 2 < c < gc + GATE_W / 2)]
    pts = [(p[0] + ux * c, p[1] + uy * c) for c in cuts]
    zs = [ground(x, y) for x, y in pts]
    for (x, y), z in zip(pts, zs):
        m.tube("metal_dark", [(x, y, z - .1), (x, y, z + FENCE_H)], .04, 4, color="#4a4f4b")
    for a, b, za, zb in zip(pts, pts[1:], zs, zs[1:]):
        m.tube("metal_dark", [(a[0], a[1], za + FENCE_H - .02), (b[0], b[1], zb + FENCE_H - .02)], .03, 4, color="#4a4f4b")
        m.tube("metal_dark", [(a[0], a[1], za + .12), (b[0], b[1], zb + .12)], .025, 4, color="#4a4f4b")
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, round(seg / BAR_STEP))
        for i in range(1, k):
            t = i / k
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            z = ground(x, y)
            m.tube("metal_dark", [(x, y, z + .1), (x, y, z + FENCE_H - .04)], .016, 4, color="#4a4f4b")


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "yard")
    plot = _school_plot(cell)
    if plot:
        ring = plot["ring"]
        parts = _edge_parts(ring, cell_box(cell))
        gate = None
        for p, q in parts:                       # the run ending at the SE plot corner
            if math.hypot(q[0] - ring[1][0], q[1] - ring[1][1]) < 1:
                gate = (p[0] + (q[0] - p[0]) * GATE_AT, p[1] + (q[1] - p[1]) * GATE_AT)
        for p, q in parts:
            _fence(m, p, q, gate)
        if gate:
            # worn gravel walk from the gate to the yard side of the school villa
            villa = D.by_id.get("w175071279")
            end = None
            if villa:
                end = min(villa.ring, key=lambda pt: math.hypot(pt[0] - gate[0], pt[1] - gate[1]))
                end = (end[0] + (gate[0] - end[0]) * .05, end[1] + (gate[1] - end[1]) * .05)
            mid = (gate[0] + ((end[0] if end else gate[0] - 7) - gate[0]) / 2 + r.uniform(-.7, .7),
                   gate[1] + ((end[1] if end else gate[1] - 5) - gate[1]) / 2 + r.uniform(-.7, .7))
            walk = LineString([gate, mid] + ([end] if end else [])).buffer(.75, cap_style=2)
            m.drape("gravel", walk, .09, 2)
    _garage_aprons(cell, m)
    _landing(cell, m)


def _garage_aprons(cell, m):
    """Gravel in front of every garage row the map registers (kind shed / thin bar)."""
    for b in D.buildings:
        if b.cell != cell:
            continue
        thin = min(b.box) < 4.5 and max(b.box) >= 12
        if b.kind not in ("shed", "utility") and not thin:
            continue
        ws = [(i, e) for i, e in enumerate(b.edges) if e["party"] < .5]
        if not ws:
            continue
        i, e = min(ws, key=lambda t: (t[1].get("road_dist", 999), -t[1]["len"]))
        if e.get("road_dist", 999) > 60 and e["len"] < 6:
            continue
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        depth = 3.0 if not R.in_lane(mx + nx * 2, my + ny * 2) else max(1.0, e.get("road_dist", 3) - .6)
        half = min(e["len"], 8.0) / 2
        ax, ay = (q[0] - p[0]) / e["len"], (q[1] - p[1]) / e["len"]
        ring = [(mx - ax * half, my - ay * half), (mx + ax * half, my + ay * half),
                (mx + ax * half + nx * depth, my + ay * half + ny * depth),
                (mx - ax * half + nx * depth, my - ay * half + ny * depth)]
        g = Polygon(ring).intersection(cell_box(cell))
        if g.is_empty or g.area < 2:
            continue
        m.drape("gravel", g, .09, 2)


def _landing(cell, m):
    """A concrete seat wall on the stair landing of the slope, where people rest."""
    x, y = -3913.5, 463.5
    if not _free(cell, x, y):
        return
    z = ground(x, y)
    m.box("concrete", (x, y, z + .21), (.45, 1.8, .42), rot=-40)


def place(cell):
    out = [
        ("furniture/bench", -3986.5, 477.0, 197, 1.0),          # school plot, under the trees
        ("furniture/bench", -3985.0, 486.0, -121, 1.0),
        ("furniture/picnic_table", -3983.6, 480.3, 30, 1.0),
        ("furniture/bike_rack", -3936.0, 499.0, 55, 1.0),       # beside the metro entrance
        ("furniture/bike_rack", -3929.0, 498.0, 55, 1.0),
        ("furniture/bin_steel", -3906.0, 464.0, 145, 1.0),      # by the garage rows
        ("furniture/container_green", -3914.0, 484.0, 145, 1.0),
    ]
    for name, x, y, rot, sc in out:
        if not _free(cell, x, y):
            continue
        yield name, x, y, _z(cell, x, y), rot, sc