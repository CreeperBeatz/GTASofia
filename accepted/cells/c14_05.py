"""Courtyard details for c14_05 (Стрелбище, south of Златишки проход).

The cell has no mapped ground surfaces, so this file lays the courtyard itself:
an irregular yard mosaic (worn paving near the houses, dry grass and soil
further out), worn gravel door paths from every block entrance to the street,
flower beds flanking the school, and the mapped playground (sand + kerb,
equipment from place()).

Everything is draped on the terrain; nothing stands in a traffic lane or
inside a building footprint.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box
from ks import roads as R
import ground.terrain as T
import ground.areas as A

# ---- sizes (metres)
PATH_W = 2.2          # worn door path width
PATH_DZ = .02         # gravel surface above the terrain (unpaved path)
PATH_REACH = 42.      # longest a door path runs from the wall
BED_DZ = .06          # soil / flower-bed surface
SCHOOL_BED = (6.0, 2.2)   # flower bed flanking a school entrance
PLAY_R = 6.5          # playground radius
MOSAIC = 14.          # yard patch lattice spacing, lod 0

# the mapped playground and its equipment: (angle deg, prop)
PLAY = (1072.55, -494.34)
PLAY_ITEMS = ((20, "swing"), (140, "slide"), (260, "seesaw"))
# benches facing the playground from its edge
PLAY_SEATS = ((1065.8, -499.6), (1078.9, -499.2))


def _lanes(cell, grow=.3):
    """What cars may drive near this cell, a little wider than the checker's lanes."""
    near = cell_box(cell).buffer(30)
    gs = [R.line(r).buffer(r["width"] / 2 + grow, cap_style=2)
          for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return unary_union(gs) if gs else sbox(1e7, 1e7, 1e7 + 1, 1e7 + 1)


def _built(cell):
    return unary_union([Polygon(b["ring"], b["holes"]) for b in D.in_cell("buildings", cell)])


def _edge_frame(b, rec, at):
    """Point, along-vector and outward normal at a point `at` metres along an
    edge record (edges[k] = {i, len, normal, ...}; i = index into the ring)."""
    ring = b["ring"]; i = rec["i"]
    p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
    L = float(np.hypot(*(q - p))) or 1e-9; u = (q - p) / L
    n = np.array(rec["normal"], float); n = n / (float(np.hypot(*n)) or 1)
    return p + u * min(max(at, 0.), L), u, n


def _mosaic(cell, m, g, r, sp, far=False):
    """Irregular yard patches in three materials, more worn paving near houses.
    Far away (lod 1) only the lanes are cut out: one flat drape under everything,
    the buildings cover their own footprints."""
    built = _built(cell)
    if far:
        m.drape("grass_dry", g, T.DZ["grass_dry"], 16, T.TINT["grass_dry"][1])
        return
    near = built.buffer(10)
    g = g.difference(built.buffer(.25))
    x0, y0, x1, y1 = g.bounds; e = sp + 6
    x0 -= e; y0 -= e; x1 += e; y1 += e
    nx = int((x1 - x0) / sp) + 2; ny = int((y1 - y0) / sp) + 2
    J = [[(r.uniform(-4, 4), r.uniform(-4, 4)) for _ in range(ny + 1)] for _ in range(nx + 1)]
    groups = {}
    for i in range(nx):
        for j in range(ny):
            q = Polygon([(x0 + a * sp + J[a][b][0], y0 + b * sp + J[a][b][1])
                         for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
            p = q.intersection(g)
            if p.is_empty or p.area < 2: continue
            cx, cy = q.centroid.coords[0]
            u = rng(cell, "mosaic", i, j).random()
            mat = "paving" if u < (.34 if shapely.contains_xy(near, cx, cy) else .12) \
                else "soil" if u < .62 else "grass_dry"
            ti = rng(cell, "mosaic", "tint", i, j).random()
            t = 0 if ti < .42 else (1 if ti < .8 else 2)
            for part in getattr(p, "geoms", [p]):
                if part.geom_type == "Polygon" and part.area >= 2:
                    groups.setdefault((mat, t), []).append(part)
    step = 8 if sp <= MOSAIC else 16
    for (mat, t), parts in groups.items():
        m.drape(mat, unary_union(parts), T.DZ[mat], step, T.TINT[mat][t])


def _door_paths(cell, m, lod, lanes, built, cb):
    """Worn gravel from every block entrance to the street it faces."""
    r = rng(cell, "paths"); step = 2 if not lod else 8
    for b in D.in_cell("buildings", cell):
        if (b.get("levels") or 0) < 4: continue
        for e in (b.get("entrances") or [])[:3]:
            if e.get("edge") is None or e["edge"] >= len(b["edges"]): continue
            p, u, n = _edge_frame(b, b["edges"][e["edge"]], e.get("at") or 0.)
            w = PATH_W + r.uniform(-.3, .5)
            ln = LineString([tuple(p + n * .35), tuple(p + n * PATH_REACH)]).difference(lanes)
            for g in getattr(ln, "geoms", [ln]):
                if g.geom_type != "LineString" or g.length < 4: continue
                poly = g.buffer(w / 2, cap_style=2).difference(built).intersection(cb)
                for q in getattr(poly, "geoms", [poly]):
                    if q.geom_type == "Polygon" and q.area > 3:
                        m.drape("gravel", q, PATH_DZ, step)


BED_COL = ("#5f7245", "#6a7a4c", "#57683f", "#74805a",            # dusty foliage, most clumps
           "#8d6a62", "#a08a5c", "#7a6a7e", "#9a6a56")             # sun-faded flowers, a few


def _bed(m, g, r, clumps):
    """One soil bed; with low muted clumps at lod 0 (no saturated flower boxes)."""
    m.drape("soil", g, BED_DZ, 4)
    if not clumps: return
    x0, y0, x1, y1 = g.bounds; inner = g.buffer(-.25)
    if inner.is_empty: return
    n = max(4, min(26, int(g.area / 1.3)))
    for _ in range(n * 4):
        if n <= 0: break
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        if not inner.contains(Point(cx, cy)): continue
        A.clump(m, cx, cy, float(ground(cx, cy)) + BED_DZ, r.uniform(.35, .6), r.uniform(.16, .3), r.choice(BED_COL))
        n -= 1


def _school_beds(cell, m, lod, skip, cb, r):
    """Flower beds flanking the school entrance front."""
    for b in D.in_cell("buildings", cell):
        if (b.get("kind") or "") != "school": continue
        me = b.main_edge()
        for f in (.3, .7):
            p, u, n = _edge_frame(b, me, me["len"] * f)
            c = p + n * (1.2 + SCHOOL_BED[1] / 2)
            g = Polygon([tuple(c + u * a * SCHOOL_BED[0] / 2 + n * s * SCHOOL_BED[1] / 2)
                         for a, s in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).intersection(cb)
            if g.is_empty or g.area < 5 or g.intersection(skip).area > .5: continue
            _bed(m, g, rng(b["id"], "sbed", f), not lod)


def _playgrounds(cell, m, lod, r):
    g = A.blob(PLAY[0], PLAY[1], PLAY_R, r, wob=.12, sq=.8, ang=r.uniform(0, 3.14))
    g = g.intersection(cell_box(cell))
    if g.is_empty or g.area < 30: return
    A.build_playground(cell, m, lod, g, r, {"surface": "sand"})


def build(cell, m, lod):
    r = rng(cell, "cell")
    cb = cell_box(cell)
    lanes = _lanes(cell)
    built = _built(cell)
    open_g = cb.difference(lanes)
    _mosaic(cell, m, open_g, r, MOSAIC, far=bool(lod))
    _door_paths(cell, m, lod, lanes, built, cb)
    _school_beds(cell, m, lod, unary_union([lanes, built]), cb, r)
    _playgrounds(cell, m, lod, r)


def place(cell):
    """Playground equipment and its two benches; the mapped bins and containers
    are placed by props/furniture."""
    zg = lambda x, y: float(ground(x, y)) + .06
    px, py = PLAY
    for a, name in PLAY_ITEMS:
        x = px + 3.6 * math.cos(math.radians(a)); y = py + 3.6 * math.sin(math.radians(a))
        yield "furniture/" + name, x, y, zg(x, y), math.degrees(math.atan2(py - y, px - x)), 1.0
    for x, y in PLAY_SEATS:
        yield "furniture/bench", x, y, zg(x, y), math.degrees(math.atan2(py - y, px - x)), 1.0