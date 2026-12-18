"""c22_21 Centre / Vazrazhdane-East: hand-made details the map data does not carry.

The big courtyard green between the old blocks (west of George Washington) gets the
worn footpaths its residents have cut across it, a gravel circle where they meet,
a few benches and bins, and - because the memorial point of the painter Vladimir
Dimitrov - Maistora falls *inside* George Washington 37 (his memorial house) -
a low memorial stone by its most exposed wall instead of a statue in the grass.
Everything is derived from the map surfaces: the paths stay on the grass and never
reach a pavement, a carriageway or a wall."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, roads, surfaces, cell_box

PATH_DZ = 0.09          # the worn dirt sits over the grass drape (grass lies at 0.06)
CIRCLE_DZ = 0.09        # the gravel circle replaces the dirt where they cross
PATH_W = 2.3            # typical worn track width
CIRCLE_R = 3.6          # gravel circle radius at the crossing
GRAVEL_TINT = "#d8d4cc"   # pale, worn - the gravel material is neutral
STONE = "#8f8a7d"          # dusty concrete marker
PLAQUE = "#4c544e"         # dark bronze plate, never shiny

# waypoints of the footpaths across the courtyard green (x, y); the middle points get jitter
_TRACKS = (
    ((2659.0, 2700.5), (2662.0, 2716.0), (2659.5, 2730.0), (2664.0, 2746.0), (2662.0, 2765.0)),
    ((2636.5, 2729.0), (2652.0, 2726.5), (2666.0, 2729.0), (2680.0, 2725.5), (2687.5, 2731.0)),
    ((2645.0, 2750.0), (2656.0, 2741.0), (2666.0, 2732.0)),
    ((2666.0, 2732.0), (2676.0, 2743.0), (2684.0, 2752.0)),
)


def _lawn(sf, bx):
    """the one big courtyard green (the other grass parts are street strips)"""
    g = sf.get("grass")
    if g is None: return None
    g = g.intersection(bx)
    parts = [p for p in (g.geoms if g.geom_type.startswith("Multi") else [g]) if p.area > 300]
    return unary_union(parts) if parts else None


def _tracks(lawn, r):
    """buffered, jittered polylines cut to the grass; returns (paths, crossing point)"""
    out = []
    for t in _TRACKS:
        pts = [(x + (r.uniform(-1.6, 1.6) if 0 < i < len(t) - 1 else 0),
                y + (r.uniform(-1.6, 1.6) if 0 < i < len(t) - 1 else 0)) for i, (x, y) in enumerate(t)]
        w = PATH_W * r.uniform(.85, 1.2)
        q = LineString(pts).buffer(w / 2, cap_style=2).intersection(lawn)
        if not q.is_empty and q.area > 4: out.append(q)
    cross = Point(2663.0, 2729.0)
    return (unary_union(out) if out else None), cross


def build(cell, m, lod):
    bx = cell_box(cell)
    sf = surfaces(cell)
    r = rng(cell, "paths")
    lawn = _lawn(sf, bx)
    if lawn is not None:
        paths, cross = _tracks(lawn, r)
        circle = cross.buffer(CIRCLE_R, 16).intersection(lawn)
        if paths is not None:
            m.drape("soil", paths.difference(circle), PATH_DZ, 3 if lod == 0 else 8)
        if not circle.is_empty and circle.area > 3:
            m.drape("gravel", circle, CIRCLE_DZ, 3 if lod == 0 else 8, GRAVEL_TINT)
    _memorial_stone(cell, m, sf, bx)


def _memorial_stone(cell, m, sf, bx):
    """low stone with a bronze plate by the wall of the house the painter lived in"""
    mp = None
    for p in D.points.get("memorial", []):
        if p.get("cell") == cell and p.get("tags", {}).get("name"): mp = Point(p["x"], p["y"])
    if mp is None: return
    for b in D.in_cell("buildings", cell):
        poly = shapely.Polygon(b["ring"])
        if not poly.contains(mp): continue
        R = b["ring"]; E = {e["i"]: e for e in b.get("edges") or ()}
        best = None
        for i in range(len(R)):
            p, q = R[i], R[(i + 1) % len(R)]
            L = math.dist(p, q)
            if L < 3: continue
            party = (E.get(i) or {}).get("party") or 0
            score = party * 10 + L                      # free, long wall first
            if best is None or score < best[0]: best = (score, p, q, L)
        if best is None: return
        _, p, q, L = best
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx                               # CCW outline: outwards is to the right
        u = L * .4
        x, y = p[0] + dx * u + nx * 1.4, p[1] + dy * u + ny * 1.4
        if poly.buffer(.05).contains(Point(x, y)): return
        for k, g in sf.items():
            if k in ("carriageway", "building", "tram_bed", "water") and g is not None and g.intersection(bx).contains(Point(x, y)): return
        z = ground(x, y)
        rot = math.degrees(math.atan2(dy, dx))
        H = .95                                         # low marker, head slightly below window level
        m.box("stone", (x, y, z + H / 2), (.85, .28, H), rot, STONE)
        px, py = x + nx * .16, y + ny * .16             # bronze plate on the face turned to the street
        m.box("metal", (px, py, z + .62), (.6, .03, .42), rot, PLAQUE)
        return


def place(cell):
    """benches and bins around the courtyard green; nothing stands in a lane"""
    r = rng(cell, "seat")
    bx = cell_box(cell)
    for name, x, y, rot in (
            ("furniture/bench_iron", 2657.0, 2721.5, 8.0),      # by the N-S track, facing it
            ("furniture/bench", 2666.0, 2738.0, 187.0),
            ("furniture/bench", 2649.5, 2731.0, 262.0),         # north of the E-W track
            ("furniture/bench_iron", 2673.5, 2749.5, 214.0),    # by the north-east stub
            ("furniture/bin_steel", 2661.5, 2725.5, 0.0),
            ("furniture/bin_steel", 2653.0, 2724.0, 0.0)):
        if not sbox(*bx.bounds).contains(Point(x, y)): continue
        if roads.in_lane(x, y, .3): continue
        yield name, x, y + r.uniform(-.4, .4), ground(x, y) + r.uniform(-.0, .0), rot + r.uniform(-5, 5), 1.0