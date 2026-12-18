"""Cell c41_-21: the big construction site at the east end of Банишка река (22 500 m2 of bare
ground, three concrete frames already standing).  There are no fence lines in the map data here,
so the site gets its own hoarding: plywood panels on posts around the whole perimeter, with the
gaps where the track and the site road cross it.  Inside: a site office cabin by the track bend,
a sand and a gravel heap, a pallet stack, an open skip and a chemical toilet.  Nothing stands in
a traffic lane or inside a footprint."""
import math
from shapely import unary_union
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, roads as R, surfaces

CELL = "c41_-21"
BAY = 2.6                     # hoarding bay width, m
PANEL_H = 1.9                 # panel height; posts stand 0.2 m higher
POST_H = 2.1
PANEL_COLS = ("#a89a83", "#b3a894", "#9c9484", "#a9b2b4", "#b0a48e")
POST_COL = "#6b675e"
OFFICE = (6445.0, -5760.0, 61.0)        # x, y, rot deg - long side along the site track
CABIN = ("#aeb6b2", "#63665f")          # walls, roof slab
HEAPS = ((6470.0, -5765.0, "sand", 2.6, 1.7), (6478.0, -5758.0, "gravel", 2.0, 1.2))
BLOCKS = (6460.0, -5760.0, 25.0)
SKIP = (6456.0, -5768.0, 61.0)
TOILET = (6436.0, -5764.0, 61.0)


def _road_cut(box):
    """Everything a hoarding panel must not cross: road surfaces plus every road centre line."""
    sf = surfaces(CELL)
    parts = [sf[k] for k in ("carriageway", "path_unpaved", "path_paved") if sf.get(k) is not None]
    for rd in D.roads:
        l = LineString([p[:2] for p in rd["pts"]])
        if l.intersects(box.buffer(40)):
            parts.append(l.buffer(rd.get("width", 6.0) / 2 + 0.6, cap_style=1))
    return unary_union(parts)


def _hoard(m, lod, box, cut):
    """Plywood hoarding around the construction land, gaps left where roads cross it."""
    r = rng(CELL, "hoard")
    cons = [Polygon(a["ring"]) for a in D.in_cell("areas", CELL) if a["kind"] == "landuse=construction"]
    if not cons:
        return
    foot = [Polygon(b.ring).buffer(0.4) for b in D.buildings if b.cell == CELL]
    g = unary_union(cons).intersection(box)
    if g.is_empty:
        return
    for q in ([g] if g.geom_type == "Polygon" else g.geoms):
        ex = list(q.exterior.coords)
        if ex[0] != ex[-1]:
            ex.append(ex[0])
        ls = LineString(ex)
        n = max(8, int(ls.length / BAY))
        step = ls.length / n
        runs, run = [], []
        for k in range(n):
            p = ls.interpolate(k * step)
            if cut.distance(Point(p.x, p.y)) > 1.1 and not any(f.contains(Point(p.x, p.y)) for f in foot):
                run.append((p.x, p.y))
            elif len(run) > 1:
                runs.append(run)
                run = []
        if len(run) > 1:
            runs.append(run)
        for run in runs:
            for i in range(len(run) - 1):
                p, q = run[i], run[i + 1]
                d = math.dist(p, q)
                if d < 0.4:
                    continue
                ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d
                px, py = -uy, ux                                   # across the panel
                z0 = min(ground(*p), ground(*q)) + 0.08
                z1 = z0 + PANEL_H
                a = (p[0] + ux * 0.05, p[1] + uy * 0.05)
                b = (q[0] - ux * 0.05, q[1] - uy * 0.05)
                col = r.choice(PANEL_COLS)
                m.quad("wood", (*a, z0), (*b, z0), (*b, z1), (*a, z1), col)
                m.quad("wood", (*b, z0), (*a, z0), (*a, z1), (*b, z1), col)
                if lod == 0:
                    ring = [(p[0] + sx * 0.055 * ux + sy * 0.055 * px, p[1] + sx * 0.055 * uy + sy * 0.055 * py)
                            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    m.prism("metal_dark", ring, ground(*p) - 0.05, ground(*p) + POST_H, top=False, bottom=False, color=POST_COL)


def _cabin(m, x, y, rot, lod):
    """The site office: a 6 x 2.5 m cabin on two sleepers, door and two windows to the track."""
    z = ground(x, y)
    r = math.radians(rot)
    C, S = math.cos(r), math.sin(r)
    P = lambda u, v, h: (x + u * C - v * S, y + u * S + v * C, h)
    m.box("plaster", (x, y, z + 0.12 + 1.3), (6.0, 2.5, 2.6), rot, CABIN[0])
    m.box("metal_dark", (x, y, z + 0.12 + 2.66), (6.3, 2.8, 0.12), rot, CABIN[1], bottom=False)
    v = 1.25 + 0.03
    m.quad("door", P(-1.3, v, z + 0.12), P(-2.2, v, z + 0.12), P(-2.2, v, z + 2.12), P(-1.3, v, z + 2.12), "#5f6d74")
    for u0, u1 in ((-0.6, 0.7), (1.4, 2.6)):
        m.quad("glass", P(u1, v, z + 1.0), P(u0, v, z + 1.0), P(u0, v, z + 2.0), P(u1, v, z + 2.0), "#7e929b")
    m.box("concrete", P(-1.75, 1.25 + 0.4, z + 0.06)[:2] + (z + 0.06,), (1.5, 0.8, 0.12), rot, "#b3aea2")


def _heap(m, x, y, mat, rad, hgt):
    z = ground(x, y)
    m.revolve(mat, [(0, 0), (rad, 0.02), (rad * 0.55, hgt * 0.72), (rad * 0.16, hgt), (0, hgt * 1.03)],
              (x, y, z - 0.05), 12)


def _skip(m, x, y, rot, lod):
    """Open steel skip with a load of gravel in it."""
    z = ground(x, y)
    r = math.radians(rot)
    C, S = math.cos(r), math.sin(r)
    ring = [(x + u * C - v * S, y + u * S + v * C) for u, v in ((-1.3, -0.65), (1.3, -0.65), (1.3, 0.65), (-1.3, 0.65))]
    m.prism("metal", ring, z + 0.06, z + 0.9, top=False, color="#5d6a70")
    inner = [(x + u * C - v * S, y + u * S + v * C) for u, v in ((-1.2, -0.55), (1.2, -0.55), (1.2, 0.55), (-1.2, 0.55))]
    m.polygon("gravel", inner, z + 0.62, color="#a89a80")


def _build_site(m, lod):
    x, y, rot = BLOCKS
    z = ground(x, y)
    m.box("wood", (x, y, z + 0.07), (1.2, 0.9, 0.14), rot, "#8a7455")
    m.box("concrete", (x, y, z + 0.52), (1.14, 0.84, 0.76), rot, "#b6b2a6")
    x, y, rot = TOILET
    z = ground(x, y)
    m.box("plaster", (x, y, z + 0.1 + 1.15), (1.15, 1.25, 2.3), rot, "#7c8a7d")
    m.box("plaster", (x, y, z + 2.45), (1.3, 1.4, 0.1), rot, "#6d7a6e", bottom=False)
    r = math.radians(rot)
    C, S = math.cos(r), math.sin(r)
    P = lambda u, v, h: (x + u * C - v * S, y + u * S + v * C, h)
    m.quad("door", P(0.4, 0.66, z + 0.1), P(-0.4, 0.66, z + 0.1), P(-0.4, 0.66, z + 2.0), P(0.4, 0.66, z + 2.0), "#5d6a5f")


def build(cell, m, lod):
    box = SBox(*D.cells[cell]["bounds"])
    cut = _road_cut(box)
    _hoard(m, lod, box, cut)
    _cabin(m, *OFFICE, lod)
    for x, y, mat, rad, hgt in HEAPS:
        _heap(m, x, y, mat, rad, hgt)
    _skip(m, *SKIP, lod)
    _build_site(m, lod)


def place(cell):
    for x, y, rot in ((6447.5, -5763.5, 61.0), (6457.0, -5763.0, 61.0)):
        if not R.in_lane(x, y):
            yield ("vehicles/ducato" if x < 6450 else "vehicles/hatch"), x, y, ground(x, y), rot, 1.0