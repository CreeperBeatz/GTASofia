"""c24_04 - Lozenets, streets Bigla / Plachkovitsa / Krichim / Korable Planina.

Houses-and-blocks neighbourhood: 4-5 storey panel and brick blocks along the
streets, a few semidetached houses with yards, garages. The map data carries
none of the small ground story, so this file adds:

  * worn entrance aprons in front of the recorded staircases (paving, .10),
  * dirt paths worn between entrances that face each other (soil, .09/.05/.03
    depending on what they lie on),
  * clotheslines in a few house yards,
  * three benches at staircase entrances and a picnic table in the big yard.

Every piece is derived from the building data; nothing is invented.
"""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box

# ---- sizes (metres) -----------------------------------------------------------
APRON_OUT = 0.45        # apron starts this far out from the wall line
                        # (ground.terrain already lays a 0.7 m concrete strip)
APRON_L = 4.6           # length along the facade
APRON_D = 2.4           # depth outwards
APRON_DZ = 0.10
WORN_HW = 1.1           # half width of a worn path
WORN_MIN, WORN_MAX = 6.0, 45.0     # facing entrances this far apart
WORN_DZ = ((("grass", "yard", "wood", "playground", "flowerbed", "pitch", "bare"), 0.09),
           (("path_unpaved",), 0.05),
           (("parking", "industrial"), 0.03))
WORN_COL = "#d6ccb9"    # dry dirt on grey textures
APRON_COL = "#b3ac9f"
POLE_H = 1.75           # clothesline poles
LINE_SPAN = 3.2
CLOTH = ("#b9c2c6", "#c8b9a2", "#9fb0ba", "#c2b4b8")

# ---- helpers (copied per cell file; gen/cells must stand alone) ---------------
def _unit(dx, dy):
    n = math.hypot(dx, dy) or 1.0
    return dx / n, dy / n


def _parts(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _union(*gs):
    gs = [g for g in gs if g is not None and not g.is_empty]
    return shapely.union_all(gs) if gs else shapely.GeometryCollection()


def _clip(g, box):
    try:
        r = g.intersection(box)
    except Exception:
        return shapely.GeometryCollection()
    return r if not r.is_empty else shapely.GeometryCollection()


def _entrances(b):
    """(x, y, nx, ny, edge_len, party) for every recorded entrance; n = outward."""
    out = []
    ring, edges = b["ring"], b.get("edges") or []
    for e in b.get("entrances") or []:
        i = e.get("edge")
        if i is None or not (0 <= i < len(ring)):
            continue
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < 1.2:
            continue
        ux, uy = _unit(q[0] - p[0], q[1] - p[1])
        at = min(max(e.get("at", L / 2), 0.4), L - 0.4)
        ed = edges[i] if i < len(edges) else {}
        nx, ny = _unit(*(ed.get("normal") or (uy, -ux)))
        out.append((p[0] + ux * at, p[1] + uy * at, nx, ny, L, ed.get("party", 0.0)))
    return out


def _main_point(b):
    """Midpoint of the most street-facing edge, pushed 1 m out - for houses
    without recorded entrances."""
    e = b.main_edge()
    i = e["i"]
    ring = b["ring"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    x, y = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = _unit(*e["normal"])
    return x + nx * 1.0, y + ny * 1.0, nx, ny


def _rect(cx, cy, ang, along, out0, depth):
    """Rectangle starting out0 from the wall line (along it: centred), depth out."""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(cx + u * ca - v * sa, cy + u * sa + v * ca)
           for u, v in ((-along / 2, out0), (along / 2, out0),
                        (along / 2, out0 + depth), (-along / 2, out0 + depth))]
    return Polygon(pts)


def _lanes(cell, box):
    """Traffic lane buffer exactly like ks.cli.check_details uses it."""
    from ks import roads as R
    near = box.buffer(30)
    ls = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
          if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return shapely.union_all(ls) if ls else shapely.Point(1e7, 1e7)


def _cls_dz(x, y, S):
    """Height of the surface a point stands on (same table as gen/props/furniture)."""
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("path_unpaved", .02), ("grass", .06), ("yard", .06), ("wood", .06),
                  ("playground", .06), ("flowerbed", .06), ("pitch", .06)):
        g = S.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return dz
    return .0


def _worn_bases(S, box):
    """Areas worn paths may lie on, split by the height of what they cover."""
    blocked = _union(S.get("pavement"), S.get("path_paved"), S.get("cycleway"),
                     S.get("steps"), S.get("carriageway"), S.get("tram_bed"),
                     S.get("water"), S.get("building"))
    out = []
    for keys, dz in WORN_DZ:
        g = _clip(_union(*[S.get(k) for k in keys]).difference(blocked), box)
        if not g.is_empty and g.area > 0.5:
            out.append((g, dz))
    return out


# ---- the pieces ----------------------------------------------------------------
def _aprons(m, cell, S, box):
    """Worn paved apron in front of every recorded staircase."""
    paved = _union(S.get("pavement"), S.get("path_paved"), S.get("cycleway"),
                   S.get("steps"), S.get("carriageway"), S.get("tram_bed"),
                   S.get("water"), S.get("building"))
    all_a = []
    for b in D.in_cell("buildings", cell):
        for (x, y, nx, ny, L, party) in _entrances(b):
            if party > 0.6 or L < 2.0:
                continue
            g = _clip(_rect(x, y, math.atan2(ny, nx), min(APRON_L, L - 0.6),
                            APRON_OUT, APRON_D).difference(paved), box)
            if not g.is_empty and g.area > 1.0:
                all_a.append(g)
    if all_a:
        m.drape("paving", shapely.union_all(all_a), APRON_DZ, 2, APRON_COL)


def _worn_paths(m, ents, bases, S):
    """Dirt strips between entrances that face each other across 6-45 m, and a
    short worn patch from every staircase door out to the pavement."""
    strips = [[] for _ in bases]

    def add(strip):
        for k, (base, dz) in enumerate(bases):
            g = strip.intersection(base)
            if not g.is_empty and g.area > 0.5:
                strips[k].append(g)

    for i in range(len(ents)):
        for j in range(i + 1, len(ents)):
            x1, y1, n1x, n1y = ents[i][1:5]
            x2, y2, n2x, n2y = ents[j][1:5]
            dx, dy = x2 - x1, y2 - y1
            dist = math.hypot(dx, dy)
            if not (WORN_MIN <= dist <= WORN_MAX):
                continue
            ux, uy = _unit(dx, dy)
            if n1x * ux + n1y * uy < 0.6 or -n2x * ux - n2y * uy < 0.6:
                continue                          # not facing each other
            add(LineString([(x1 + n1x * 1.6, y1 + n1y * 1.6),
                            (x2 + n2x * 1.6, y2 + n2y * 1.6)]).buffer(WORN_HW, cap_style=2))

    for e in ents:
        x, y, nx, ny, L, party = e[1:]
        if party > 0.6:
            continue
        end = None
        t = 2.9                                   # start past the apron edge
        while t <= 16.0:
            p = Point(x + nx * t, y + ny * t)
            if any((S.get(k) is not None and not S.get(k).is_empty and S[k].contains(p))
                   for k in ("pavement", "path_paved", "path_unpaved", "carriageway", "steps")):
                end = t
                break
            t += 0.5
        if end is None:
            continue
        add(LineString([(x + nx * 2.9, y + ny * 2.9), (x + nx * end, y + ny * end)]).buffer(WORN_HW - .1, cap_style=2))

    for k in range(len(bases)):
        if strips[k]:
            m.drape("soil", shapely.union_all(strips[k]), bases[k][1], 2, WORN_COL)


def _clothesline(m, x, y, ang, z, r):
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for s in (-LINE_SPAN / 2, LINE_SPAN / 2):
        px, py = x + ux * s, y + uy * s
        m.tube("metal_dark", [(px, py, z), (px, py, z + POLE_H)], .032, color="#4a4640")
    m.tube("metal_dark", [(x - ux * LINE_SPAN / 2, y - uy * LINE_SPAN / 2, z + POLE_H - .06),
                          (x + ux * LINE_SPAN / 2, y + uy * LINE_SPAN / 2, z + POLE_H - .06)],
            .009, color="#3c3a36")
    for u0, wd in ((-1.15, .8), (0.25, .7)):
        za, zb = z + POLE_H - .10, z + POLE_H - .95
        m.quad("fabric", (x + ux * u0, y + uy * u0, za),
               (x + ux * (u0 + wd), y + uy * (u0 + wd), za),
               (x + ux * (u0 + wd), y + uy * (u0 + wd), zb),
               (x + ux * u0, y + uy * u0, zb), color=CLOTH[r.randint(0, len(CLOTH) - 1)])


def _clotheslines(m, cell, S, box, lanes):
    """A few house yards get a line; only where the data says house."""
    cands = []
    for b in D.in_cell("buildings", cell):
        if (b.get("kind") or "") not in ("semidetached_house", "detached", "detached_house", "house"):
            continue
        if (b.get("levels") or 2) > 2 or (b.get("area") or 0) > 280:
            continue
        es = _entrances(b)
        x, y, nx, ny = (es[0][:4] if es else _main_point(b))
        cands.append((x + nx * 4.2, y + ny * 4.2))
    r = rng(cell, "clotheslines")
    r.shuffle(cands)
    n = 0
    for (x, y) in cands:
        if n >= 4:
            break
        p = Point(x, y)
        if lanes.contains(p):
            continue
        if not any((S.get(k) is not None and not S.get(k).is_empty and S[k].contains(p))
                   for k in ("yard", "grass", "bare")):
            continue
        _clothesline(m, x, y, r.uniform(0, 180), ground(x, y), r)
        n += 1


# ---- frame ----------------------------------------------------------------------
def build(cell, m, lod):
    if lod > 0:
        return                                      # near view only
    S = surfaces(cell)
    box = cell_box(cell)
    ents = [(b["id"],) + e for b in D.in_cell("buildings", cell) for e in _entrances(b)]
    _aprons(m, cell, S, box)
    _worn_paths(m, ents, _worn_bases(S, box), S)
    _clotheslines(m, cell, S, box, _lanes(cell, box))


def place(cell):
    S = surfaces(cell)
    box = cell_box(cell)
    lanes = _lanes(cell, box)
    r = rng(cell, "place")

    # benches beyond the aprons, facing away from the wall they serve
    spots = []
    for b in D.in_cell("buildings", cell):
        es = _entrances(b)
        if not es:
            continue
        x, y, nx, ny, L, party = es[0]
        bx, by = x + nx * 3.4, y + ny * 3.4         # past the 2.85 m apron edge
        p = Point(bx, by)
        if lanes.contains(p):
            continue
        if not any((S.get(k) is not None and not S.get(k).is_empty and S[k].contains(p))
                   for k in ("pavement", "path_paved", "grass", "yard", "path_unpaved", "parking")):
            continue
        spots.append((bx, by, math.degrees(math.atan2(ny, nx))))
    r.shuffle(spots)
    for (x, y, rot) in spots[:3]:
        yield "furniture/bench", x, y, ground(x, y) + _cls_dz(x, y, S), rot, 1.0

    # one picnic table in the biggest shared yard
    gy = S.get("yard")
    if gy is not None and not gy.is_empty:
        big = max(_parts(gy), key=lambda g: g.area)
        c = big.representative_point()
        if big.area > 500 and not lanes.contains(c):
            yield "furniture/picnic_table", c.x, c.y, ground(c.x, c.y) + .06, r.uniform(0, 360), 1.0