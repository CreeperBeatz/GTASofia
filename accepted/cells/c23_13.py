"""c23_13 (Centre/Sredets west, south part): the street wall of 6-ти септември -
the Венелин Ганев memorial on the east pavement strip, the mural on the corner
block, mapped gates (parking entrance, yard gate, lane gate, lift gate),
football pitch lines, worn lines through the big courtyard and clotheslines
by the pre-war blocks; school-entrance seats."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box, kit, roads
from ks.mesh import Wall

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "parking": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _U(sf, keys):
    gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(gs) if gs else shapely.Polygon()


def _site(cell):
    sf = surfaces(cell)
    blocked = _U(sf, _BLOCK + ("pavement", "path_paved", "cycleway", "parking", "steps"))
    free = _U(sf, ("yard", "grass", "bare", "wood")).difference(blocked).intersection(cell_box(cell))
    open_ground = _U(sf, ("yard", "grass", "bare", "wood")).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free, open_ground


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 3)):
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _long_edge(poly):
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]:
            best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


def _worn(m, line, ok, cell, mat="soil", dz=.09, w=.55):
    g = line.buffer(w, 6).intersection(ok).intersection(cell_box(cell))
    if not g.is_empty and g.area > 8:
        m.drape(mat, g, dz, 2.0)


def _post(m, x, y, w, h, mat, color, cap=True):
    z = ground(x, y)
    m.box(mat, (x, y, z + h / 2), (w, w, h), color=color)
    if cap:
        m.box("concrete", (x, y, z + h + .045), (w + .12, w + .12, .09), color="#a9a59b")


def _boom(m, x, y, z):
    """the striped barrier boom, left pointing up (nothing may stand across a lane)"""
    for i in range(5):
        m.box("metal", (x, y, z + .15 + i * .78), (.08, .08, .76),
              color="#b3ada1" if i % 2 == 0 else "#a04a3c")


def _barrier(m, x, y):
    """post with the boom raised"""
    z = ground(x, y)
    m.box("metal_dark", (x, y, z + .55), (.16, .16, 1.1))
    _boom(m, x, y, z + 1.15)


def _disc(m, wall, uc, vc, r, no, color, seg=16):
    c = wall.at(uc, vc, no)
    pts = []
    for i in range(seg):
        t0, t1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        pts += [c, wall.at(uc + r * math.cos(t0), vc + r * math.sin(t0), no),
                wall.at(uc + r * math.cos(t1), vc + r * math.sin(t1), no)]
    m.tri("plaster", pts, color=color)


def build(cell, m, lod):
    if lod > 0: return
    sf, free, open_ground = _site(cell)

    # ---- the mural on the east wall of the corner block (mapped artwork point)
    p, q = (2992.37, 1186.36), (2993.61, 1201.1)
    zm = ground((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    wall = Wall(p, q, zm, zm + 9.0)
    u0, u1, v0, v1 = 6.6, wall.L - .7, 4.1, 7.7                    # panel, kept clear of the wall ends
    m.quad("plaster", wall.at(u0, v0, .05), wall.at(u1, v0, .05), wall.at(u1, v1, .05), wall.at(u0, v1, .05),
           color="#cbc4b4")
    m.quad("plaster", wall.at(u0, v0 + .12, .075), wall.at(u1, v0 + .12, .075),
           wall.at(u1, v0 + .8, .075), wall.at(u0, v0 + .8, .075), color="#5a6672")      # base band
    _disc(m, wall, u0 + 2.1, v0 + 2.1, 1.05, .075, "#4f7d78")                          # teal disc
    _disc(m, wall, u0 + 4.9, v0 + 2.5, .62, .075, "#b98a4a")                           # ochre disc
    _disc(m, wall, u1 - 1.35, v0 + 1.55, .95, .075, "#a05a42")                         # rust ring ...
    _disc(m, wall, u1 - 1.35, v0 + 1.55, .55, .10, "#cbc4b4")                          # ... with a hole
    _disc(m, wall, u0 + 3.5, v0 + .95, .3, .10, "#d8d0bc")

    # ---- the Венелин Ганев memorial: low seat wall round the statue, open to
    # the street (west) and to the blocks (east); the arc stops where the
    # neighbouring buildings come close
    mx, my = 2995.3, 1107.4
    zm = ground(mx, my)
    for mid in (30, 45, 75, 105, 135, 225, 255):
        am = math.radians(mid)
        m.box("concrete", (mx + math.cos(am) * 2.0, my + math.sin(am) * 2.0, zm + .22),
              (1.02, .34, .44), rot=mid + 90, color="#9d988d")
    for px, py, sc in ((2993.4, 1103.8, .5), (2993.5, 1111.0, .55)):
        kit.add(m, "tree/shrub", 0, pos=(px, py, ground(px, py) + .04), rot=rng(px, py, "shrub").uniform(0, 360), scale=sc)

    # ---- mapped gates; posts stand clear of the lanes, nothing crosses one
    _post(m, 2977.0, 1004.3, .5, 1.1, "brick", "#a2937f")             # parking entrance, west post
    _post(m, 2986.6, 1006.1, .5, 1.1, "brick", "#a2937f")             # parking entrance, east post
    _post(m, 2988.5, 1143.6, .34, 1.0, "stone", "#a8a49a")            # yard gate between the blocks
    _post(m, 2991.3, 1143.6, .34, 1.0, "stone", "#a8a49a")
    m.box("metal", (2989.9, 1143.6, ground(2989.9, 1143.6) + .82), (2.8, .06, .06), color="#6a6e6b")
    _post(m, 2929.6, 1194.0, .34, 1.15, "brick", "#a2937f")           # lane gate, west post ...
    _post(m, 2935.9, 1194.0, .34, 1.15, "brick", "#a2937f")           # ... east post ...
    _boom(m, 2929.6, 1194.0, ground(2929.6, 1194.0) + 1.15)           # ... boom left up
    _barrier(m, 2881.2, 1013.2)                                       # lift gate by the office yard

    # ---- football pitch lines (private pitch inside the school yard)
    pit = sf.get("pitch")
    if pit is not None and not pit.is_empty:
        for part in _polys(pit):
            outer = part.buffer(-1.4, 8)
            if outer.is_empty or outer.area < 60: continue
            lines = [shapely.LineString(outer.exterior.coords).buffer(.07, 3)]
            rr = list(outer.minimum_rotated_rectangle.exterior.coords)
            sides = [((rr[i][0] + rr[i + 1][0]) / 2, (rr[i][1] + rr[i + 1][1]) / 2,
                      math.dist(rr[i], rr[i + 1])) for i in range(4)]
            short = sorted(sides, key=lambda s: s[2])[:2]             # mid-points of the two short sides
            lines.append(LineString([(short[0][0], short[0][1]), (short[1][0], short[1][1])]).buffer(.07, 3))
            cc = Point(sum(s[0] for s in short) / 2, sum(s[1] for s in short) / 2)
            lines.append(cc.buffer(2.6, 24).difference(cc.buffer(2.46, 24)))
            g = shapely.union_all(lines).intersection(part)
            if not g.is_empty:
                m.drape("marking", g, .1, 2.0)

    # ---- worn lines through the big north courtyard (bus stop into the blocks)
    yard_ok = _U(sf, ("yard", "grass")).difference(_U(sf, _BLOCK + ("path_paved", "pavement", "parking", "steps")))
    for x0, y0, x1, y1 in ((2925.7, 1004.0, 2931.0, 1046.0),
                           (2900.0, 1108.0, 2903.0, 1058.0),
                           (2958.0, 1118.0, 2955.0, 1078.0)):
        _worn(m, LineString([(x0, y0), (x1, y1)]), yard_ok, cell, w=.7)

    # ---- clotheslines by the pre-war blocks
    done = 0
    for b in D.in_cell("buildings", cell):
        if done >= 3: break
        if b.get("kind") != "apartment" or (b.get("year_est") or 9999) > 1940: continue
        if (b.get("levels") or 0) < 4: continue
        r = rng(b["id"], "line")
        if r.random() > .5: continue
        zone = shapely.Polygon(b["ring"]).buffer(6).intersection(free)
        parts = [p2 for p2 in _polys(zone) if p2.area > 45]
        if not parts: continue
        yard = max(parts, key=lambda p2: p2.area)
        mx2, my2, ang, L = _long_edge(yard)
        if L < 8: continue
        hx, hy = math.cos(ang) * L * .28, math.sin(ang) * L * .28
        x0, y0, x1, y1 = mx2 - hx, my2 - hy, mx2 + hx, my2 + hy
        n = 8
        if all(free.contains(Point(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)) for i in range(n + 1)):
            _clothesline(m, x0, y0, x1, y1, r)
            done += 1


def place(cell):
    sf = surfaces(cell)
    def put(name, x, y, rot, scale=1.0, want=("grass", "wood", "yard", "bare", "pavement", "path_paved")):
        c = _cls(sf, x, y)
        if c is None or c not in want: return None
        if roads.in_lane(x, y, .25): return None
        return (name, x, y, float(ground(x, y)) + _DZ.get(c, 0.0), rot, scale)
    out = [q for q in (
        # seats and bikes at the school entrance (north side, on the pavement strip)
        put("furniture/bench_iron", 2848.5, 1118.3, 270),
        put("furniture/bench_iron", 2856.0, 1118.0, 270),
        put("furniture/bike_rack", 2845.5, 1116.5, 90),
    ) if q]
    return out