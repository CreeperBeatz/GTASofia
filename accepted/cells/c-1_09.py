"""Cell c-1_09 (Ovcha kupel - yug): hand-made street detail the generic modules leave empty.

The cell is a 1970s co-op row along Narodno horo plus a loose cluster of sheds/garages in
the south and a kindergarten in the north-west. OSM has no paths, benches or bins here,
so the ground is bare grass. This module adds:
  - concrete entrance paths from every road-facing facade to the pavement edge,
  - worn dirt footpaths between the garage sheds,
  - gravel aprons under the shed clusters,
  - a sand playground with a low post-and-rail fence behind the kindergarten,
  - benches and bins on the co-op frontage, a bin pair by each garage cluster,
    and playground equipment in the kindergarten yard.
Nothing stands in a traffic lane; z always comes from ground().
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, roads

CELL = "c-1_09"
BOX = box(-1999.4, 200.6, -1800.6, 399.4)          # keep geometry off the cell seam

Z_PAVE = 0.13          # same step as the pavement the paths meet
Z_SOIL = 0.09          # worn footpath just above the grass (2 cm clear of it)
Z_GRAVEL = 0.10
Z_SAND = 0.10

CONCRETE = "#b3aa9c"
SLAB = "#a8a294"
CLINKER = "#9c6b52"
SOIL = "#a5947a"
GRAVEL = "#a09684"
SAND = "#c9b98e"
FENCE_WOOD = "#7d6a4e"
FENCE_METAL = "#5a6058"


def _roads_by_name():
    out = {}
    for r in D.roads:
        n = (r.get("tags") or {}).get("name")
        if n and n not in out:
            out[n] = LineString([p[:2] for p in r["pts"]]), r.get("width", 6.0)
    return out


def _building_union():
    return unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", CELL) if len(b["ring"]) > 2])


def _edge_mid_normal(b, i):
    r = b["ring"]
    p, q = np.array(r[i % len(r)]), np.array(r[(i + 1) % len(r)])
    n = np.array(b["edges"][i]["normal"], float)
    return (p + q) / 2, n / (np.linalg.norm(n) or 1)


def build(cell, m, lod):
    rb = rng(cell, "detail")
    RN = _roads_by_name()
    bu = _building_union()
    others = [Polygon(b["ring"]) for b in D.in_cell("buildings", CELL) if len(b["ring"]) > 2]

    zf = lambda xs, ys: ground(xs, ys) + Z_PAVE

    # ---- 1. entrance paths: every home gets a slab path from its door to the street ----
    for b in D.in_cell("buildings", CELL):
        if b.get("kind") not in ("house", "apartments", "kindergarten"):
            continue
        cands = [e for e in b.get("edges", []) if e.get("road_dist") and 3 < e["road_dist"] < 24]
        if not cands:
            continue
        e = min(cands, key=lambda e: e["road_dist"])
        road = RN.get(e.get("road"))
        if not road:
            continue
        line, w = road
        mid, nrm = _edge_mid_normal(b, e["i"])
        a = np.array(mid) + nrm * 0.25
        pt = line.interpolate(line.project(Point(mid)))
        d = np.array(mid) - np.array(pt.coords[0])
        dist = np.linalg.norm(d)
        if dist < 2.5:
            continue
        end = np.array(pt.coords[0]) + d / dist * (w / 2 + 1.3)
        seg = LineString([a, end]).intersection(BOX)
        if seg.is_empty:
            continue
        # never route a path through another house
        if any(seg.intersects(o) and not seg.touches(o) for o in others if not o.equals(Polygon(b["ring"]))):
            continue
        flat = seg.coords[:]
        multi = b.get("kind") == "apartments"
        mat, col = ("clinker", CLINKER) if (multi and rb.random() < .5) else (("paving_slab", SLAB) if multi else ("concrete", CONCRETE))
        if not multi and rb.random() < .3:
            mat, col = "soil", SOIL                    # worn shortcut instead of slabs
        wd = 1.6 if multi else 1.2
        m.ribbon(mat, flat, wd, zf, color=col)
        # small landing at the door
        m.box("concrete", (mid[0] + nrm[0] * .8, mid[1] + nrm[1] * .8, ground(mid[0], mid[1]) + .11),
              (2.2, 2.2, .06), rot=math.degrees(math.atan2(nrm[1], nrm[0])), color=CONCRETE, bottom=False)

    # ---- 2. garage clusters: gravel aprons + worn footpaths between the sheds ----
    clusters = [
        [(-1857, 243), (-1855, 252), (-1836, 253), (-1842, 275), (-1845, 249), (-1842, 226), (-1866, 232)],
        [(-1914, 213), (-1923, 214), (-1909, 245), (-1898, 216), (-1936, 222)],
    ]
    for cl in clusters:
        hull = shapely.convex_hull(MultiPoint(cl)).buffer(4, join_style=2).intersection(BOX)
        hull = hull.difference(bu)
        if not hull.is_empty:
            m.drape("gravel", hull, dz=Z_GRAVEL, step=4, color=GRAVEL)
    # worn footpaths threading the sheds
    for pts, wd in (
        ([(-1874, 206), (-1858, 238), (-1846, 249), (-1837, 252)], 1.2),
        ([(-1846, 249), (-1843, 262), (-1842, 271)], 1.0),
        ([(-1936, 222), (-1924, 215), (-1914, 213.5), (-1909, 238)], 1.1),
        ([(-1898, 217), (-1909, 226), (-1909.5, 243)], 1.0),
    ):
        ln = LineString(pts).intersection(BOX)
        if not ln.is_empty:
            m.ribbon("soil", ln.coords[:], wd, lambda xs, ys: ground(xs, ys) + Z_SOIL, color=SOIL)

    # ---- 3. kindergarten yard: sand play area + low fence ----
    kb = D.by_id["w167326125"]
    e = max(kb["edges"], key=lambda e: e["len"])
    mid, nrm = _edge_mid_normal(kb, e["i"])
    ang = math.degrees(math.atan2(-nrm[0], nrm[1]))     # along the facade
    c = np.array(mid) + nrm * 8.0                       # play area centre, 8 m off the wall
    along = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    across = np.array([nrm[0], nrm[1]])
    hw, hh = 8.0, 5.0                                  # half sizes of the play rectangle
    corners = [c + along * su * hw + across * sv * hh for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    lane = unary_union([LineString([p[:2] for p in r["pts"]]).buffer(r.get("width", 6.0) / 2 + .5) for r in roads.drivable()])
    play = Polygon(corners).intersection(BOX).difference(bu).difference(lane)
    if not play.is_empty and lod == 0:
        m.drape("sand", play, dz=Z_SAND, step=2, color=SAND)
        # post-and-rail fence, gate left open on the building side
        ring = list(play.exterior.coords)[:-1]
        top = [(p[0], p[1], ground(*p) + 1.0) for p in ring]
        low = [(p[0], p[1], ground(*p) + 0.55) for p in ring]
        m.tube("wood", top + [top[0]], .045, sides=5, color=FENCE_WOOD)
        m.tube("wood", low + [low[0]], .04, sides=5, color=FENCE_WOOD)
        for i in range(0, len(ring), 2):
            p = ring[i]
            m.box("wood", (p[0], p[1], ground(*p) + .55), (.09, .09, 1.1), color=FENCE_WOOD, bottom=False)

    # ---- 4. a clinker court in front of the 1986/1995 blocks, where the bins stand ----
    court = box(-1928, 313, -1912, 322).intersection(BOX).difference(bu)
    if not court.is_empty:
        m.drape("clinker", court, dz=Z_PAVE, step=2, color="#a3705a")


def place(cell):
    """Benches, bins and playground equipment. Props face +x; rot aims them at the street."""
    RN = _roads_by_name()
    bu = _building_union()
    NK, nkw = RN["Народно хоро"]

    def ok(x, y):
        if not BOX.buffer(-1).contains(Point(x, y)):
            return False
        if bu.contains(Point(x, y)):
            return False
        if roads.in_lane(x, y, .25):
            q = roads.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4:
                return False
            x, y = q
        return x, y

    def face(line, x, y):
        """Degrees so that +x of the prop points at the given road line."""
        p = line.interpolate(line.project(Point(x, y))).coords[0]
        return math.degrees(math.atan2(p[1] - y, p[0] - x))

    out = []
    # The co-op row frontage is fenced by the garden-fence module; benches and bins
    # go to the open clinker court between 881/898/921 and the meadow instead.
    for name, x, y, rot in (("furniture/bench", -1919.5, 315.5, 115), ("furniture/bench_iron", -1924.5, 318.5, 20)):
        q = ok(x, y)
        if q:
            out.append((name, q[0], q[1], ground(*q) + Z_PAVE, rot + rng(x, y, "br").uniform(-4, 4), 1.0))
    for x, y in ((-1915.5, 314.0), (-1927.5, 320.5)):
        q = ok(x, y)
        if q:
            out.append(("furniture/bin_steel" if rng(x, y, "bin").random() < .6 else "furniture/bin_stone", q[0], q[1], ground(*q) + Z_PAVE, rng(x, y, "br").uniform(0, 360), 1.0))
    # one bin pair at each garage cluster entrance
    for (x, y), rot in (((-1848, 246), 20), ((-1908, 238), -75)):
        q = ok(x, y)
        if q:
            out.append(("furniture/bin_stone", q[0], q[1], ground(*q) + Z_SOIL, rot, 1.0))
            out.append(("furniture/container", q[0] + 1.4, q[1] + .3, ground(q[0] + 1.4, q[1] + .3) + Z_SOIL, rot, 1.0))
    # kindergarten playground equipment on the sand
    kb = D.by_id["w167326125"]
    e = max(kb["edges"], key=lambda e: e["len"])
    mid, nrm = _edge_mid_normal(kb, e["i"])
    ang = math.degrees(math.atan2(-nrm[0], nrm[1]))
    c = np.array(mid) + nrm * 8.0
    along = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    across = np.array(nrm)
    for name, su, sv in (("furniture/slide", -.45, -.2), ("furniture/swing", .3, -.3), ("furniture/climbing_frame", .0, .35), ("furniture/seesaw", -.3, .45)):
        x, y = c + along * su * 8.0 + across * sv * 5.0
        q = ok(x, y)
        if q:
            out.append((name, q[0], q[1], ground(*q) + Z_SAND, ang + rng(name, "r").uniform(-8, 8), 1.0))
    # a bench by the lone light pole on the east meadow
    q = ok(-1815.5, 329.0)
    if q:
        out.append(("furniture/bench_iron", q[0], q[1], ground(*q) + Z_SOIL, face(NK, *q), 1.0))
    return [(n, x, y, z, r, s) for n, x, y, z, r, s in out]