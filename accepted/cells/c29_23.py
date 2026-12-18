"""c29_23 (industrial and market belt north of the rail): the small Orthodox chapel by the
service road gets its plastered walls, tile gable, dome and cross over the flat public hall
the register gave it; worn gravel tracks run from the market and the warehouses to the
service roads; the two old houses and the four-flats on the yard get tracks, fences,
clothes lines and beds. Everything stands on the real surfaces, inside the cell, never in
a traffic lane."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as SBox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .0}
_WALK = ("yard", "grass", "bare", "parking", "path_unpaved", "wood", "pavement", "path_paved", "industrial")
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]
# ---- the chapel (m2408623199): local frame on its footprint, s along the long axis (NW), t across (NE+)
_A = (4092.82, 3198.9)
_U = (-.8958, .4438)          # long axis, from the SE corner to the NW corner
_V = (.4438, .8958)           # perpendicular, toward the NE wall
_CLIP = 3201.72               # keep every point of my geometry inside the cell (+2 m margin)
_PLASTER = "#e7dfcb"
_PLINTH = "#b0a48c"
_TILE = "#8f5340"
_DOME = "#5f7a6e"


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


_C = {}
def _ctx(cell):
    c = _C.get(cell)
    if c is None:
        sf = surfaces(cell)
        preps = [(k, v) for k, v in sf.items() if v is not None and not v.is_empty]
        for _, g in preps: shapely.prepare(g)
        inner = cell_box(cell).buffer(-2.5)
        hs = [b.poly() for b in D.buildings if SBox(*D.cells[cell]["bounds"]).buffer(30).intersects(b.poly())]
        for g in hs: shapely.prepare(g)
        c = _C[cell] = (preps, inner, hs, sf)
    return c


def _surf(preps, x, y):
    p = Point(x, y)
    for k, g in preps:
        if g.contains(p): return k
    return None


def _U_(sf, keys):
    gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(gs) if gs else shapely.Polygon()


def _free(sf, inner, keys=("yard", "grass", "bare", "wood", "parking")):
    blocked = _U_(sf, ("building", "cut", "carriageway", "tram_bed", "water", "cycleway", "pavement", "path_paved"))
    g = _U_(sf, keys).difference(blocked).intersection(inner)
    shapely.prepare(g)
    return g


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _track(m, preps, inner, x0, y0, nx, ny, maxl, width, dz, mat, tint=None):
    """A worn strip from (x0, y0) along the unit normal, stopped where the ground stops being walkable."""
    pts, d = [(x0, y0)], 0.
    while d < maxl:
        x, y = x0 + nx * (d + .7), y0 + ny * (d + .7)
        if not inner.contains(Point(x, y)) or _surf(preps, x, y) not in _WALK: break
        pts.append((x, y)); d += .7
    if len(pts) < 3: return None
    line = LineString(pts)
    m.drape("gravel", line.buffer(width / 2 + .35, cap_style=1), dz - .03, 3.)
    m.drape(mat, line.buffer(width / 2, cap_style=1), dz, 2., tint)
    return pts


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


def _garden(m, poly, r):
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 2)):
        p = poly.representative_point()
        q = poly.intersection(SBox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 1, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .55))


def _fence(m, x0, y0, x1, y1, color):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    h = 1.05
    n = max(2, round(L / 2.4))
    for i in range(n + 1):
        t = i / n
        _pole(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, "wood", .09, color)
    zm = ground((x0 + x1) / 2, (y0 + y1) / 2)
    for vv in (h - .12, h * .52):
        m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, zm + vv), (L, .05, .1), rot=a, color=color)


def _seg(free, x0, y0, x1, y1):
    L = math.hypot(x1 - x0, y1 - y0)
    def ok(t0, t1):
        n = max(2, math.ceil((t1 - t0) * L / .6))
        return all(free.contains(Point(x0 + (x1 - x0) * (t0 + (t1 - t0) * i / n),
                                       y0 + (y1 - y0) * (t0 + (t1 - t0) * i / n))) for i in range(n + 1))
    if ok(0, 1):
        return (x0, y0, x1, y1)
    for k in (.75, .5, .3):
        t0, t1 = (1 - k) / 2, (1 + k) / 2
        if ok(t0, t1):
            return (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    return None


def _g(s, t):
    """chapel local (s along the long axis, t across) -> global xy"""
    return (_A[0] + s * _U[0] + t * _V[0], _A[1] + s * _U[1] + t * _V[1])


def _chapel(m, b, lod, sf):
    """Plastered Orthodox chapel wrapping the flat hall the register gave m2408623199:
    stone plinth, cream plaster, tile gable over the SE bay, flat annex roof to the NW
    (clipped at the cell edge), small verdigris dome and cross, door and windows on the
    road side, paved forecourt."""
    zg = b["ground_max"]
    ring = [Polygon(_g(s, t) for s, t in ((-.55, -5.74), (12.75, -5.74), (12.75, -3.05), (5.30, .55), (-.55, .55)))]
    ring = ring[0].intersection(SBox(3998, 2998, 4202, _CLIP))
    if ring.is_empty: return
    R2 = list(ring.exterior.coords)[:-1] if ring.geom_type == "Polygon" else list(max(ring.geoms, key=lambda p: p.area).exterior.coords)[:-1]
    z0 = b["ground_min"] - .3
    m.prism("stone", R2, z0, zg + 1.05, top=False, color=_PLINTH)
    m.prism("plaster", R2, zg + 1.05, zg + 4.15, top_mat="roof_bitumen", color=_PLASTER)
    # string course where the plinth meets the plaster: breaks the long blank wall
    for i in range(len(R2)):
        p, q = R2[i], R2[(i + 1) % len(R2)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < .3: continue
        m.box("stone", (mx, my, zg + 1.10), (L + .06, .16, .14),
              rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color="#c9bfa6")
    # ---- tile gable over the SE bay
    s0, s1 = -.55, 5.30
    e_sw, e_ne, t_ridge, z_e, z_r = -6.05, .55, -2.72, zg + 4.22, zg + 6.45
    rise = z_r - z_e
    run_sw = abs(t_ridge - e_sw)
    l = math.hypot(rise, run_sw)
    n_sw = (-_V[0] * rise / l, -_V[1] * rise / l, run_sw / l)     # up and away from the ridge, toward SW
    n_ne = (_V[0] * rise / l, _V[1] * rise / l, run_sw / l)       # up and toward NE
    # SW slope
    m.tri("roof_tile", [(*_g(s0, e_sw), z_e), (*_g(s1, e_sw), z_e), (*_g(s1, t_ridge), z_r)], None, _TILE, [n_sw] * 3)
    m.tri("roof_tile", [(*_g(s0, e_sw), z_e), (*_g(s1, t_ridge), z_r), (*_g(s0, t_ridge), z_r)], None, _TILE, [n_sw] * 3)
    # NE slope (flush with the clipped wall)
    m.tri("roof_tile", [(*_g(s0, e_ne), z_e), (*_g(s1, e_ne), z_e), (*_g(s1, t_ridge), z_r)], None, _TILE, [n_ne] * 3)
    m.tri("roof_tile", [(*_g(s0, e_ne), z_e), (*_g(s1, t_ridge), z_r), (*_g(s0, t_ridge), z_r)], None, _TILE, [n_ne] * 3)
    # gable ends (plaster triangles closing the bay at both ends)
    for s, nrm in ((s0, (-_U[0], -_U[1], 0.)), (s1, (_U[0], _U[1], 0.))):
        p, q, apex = _g(s, e_sw), _g(s, e_ne), _g(s, t_ridge)
        m.tri("plaster", [(*p, z_e - .05), (*q, z_e - .05), (*apex, z_r)], None, _PLASTER, [nrm] * 3)
    # fascia along the SW eave
    fm = _g((s0 + s1) / 2, e_sw)
    m.box("wood", (fm[0], fm[1], z_e - .08), (s1 - s0 + .1, .1, .2), rot=math.degrees(math.atan2(_U[1], _U[0])), color="#6a5844")
    # ---- dome and cross over the SE bay
    dc = _g(.9, t_ridge)
    m.revolve("roof_metal", [(1.05, 0.), (1.05, .45), (1.18, .58), (1.12, .62)], (*dc, z_r - .1), 12, color=_PLASTER, smooth=False)
    m.revolve("roof_metal", [(1.12, .62), (1.02, .95), (.78, 1.3), (.45, 1.55), (0., 1.66)], (*dc, z_r - .1), 12, color=_DOME)
    cz = z_r + 1.5
    m.box("metal_dark", (dc[0], dc[1], cz + .45), (.06, .06, 1.0), color="#6e5c38")
    m.box("metal_dark", (dc[0], dc[1], cz + .62), (.5, .06, .06), color="#6e5c38")
    m.box("metal_dark", (dc[0], dc[1], cz + .82), (.24, .06, .06), color="#6e5c38")
    m.box("metal_dark", (dc[0], dc[1], cz + .34), (.3, .06, .06), color="#6e5c38")
    # ---- door and windows on the road (SW) side
    a = math.degrees(math.atan2(_U[1], _U[0]))
    def face(s, t, wd, h, zc, dep, mat, color):
        p = _g(s, t)
        m.box(mat, (p[0], p[1], zc), (wd, dep, h), rot=a, color=color)
    face(.9, -5.80, 1.5, 2.6, zg + 1.3, .18, "stone", "#c9bfa6")           # door surround
    face(.9, -5.84, 1.1, 2.25, zg + 1.17, .1, "door", "#5a4632")            # door leaf
    for s in (2.7, 4.2, 6.4, 8.6, 10.8):                                   # windows down the road wall
        face(s, -5.78, 1.15, 1.55, zg + 2.15, .1, "plaster", "#efe8d6")     # window surround
        face(s, -5.82, .9, 1.3, zg + 2.15, .08, "glass", "#42505a")         # glass
        face(s, -5.80, 1.3, .12, zg + 2.98, .14, "stone", "#c9bfa6")        # little sill/cill lintel
    for s in (1.8, 3.6):                                                # NE wall exists only up to the clip
        face(s, .60, .9, 1.2, zg + 2.1, .09, "plaster", "#efe8d6")
        face(s, .63, .7, 1.0, zg + 2.1, .07, "glass", "#42505a")
    # ---- paved forecourt along the road side, kept off the carriageway
    court = Polygon([_g(-.55, -5.74), _g(12.6, -5.74), _g(12.6, -7.5), _g(-.55, -7.5)])
    if sf.get("carriageway") is not None:
        court = court.difference(sf["carriageway"])
    court = court.intersection(SBox(3998, 2998, 4202, _CLIP))
    if not court.is_empty:
        for q in _polys(court):
            if q.area > 6: m.drape("paving_slab", q, .13, 3.)
    # two planters by the door
    for s in (-.35, 2.15):
        p = _g(s, -6.6)
        m.box("concrete", (p[0], p[1], zg + .3), (.8, .8, .6), rot=a, color="#a9a294")
        kit.add(m, "tree/shrub", 1, pos=(p[0], p[1], zg + .6), rot=rng("chapel", "sh").uniform(0, 360), scale=.5)


def build(cell, m, lod):
    if lod > 0: return
    preps, inner, hs, sf = _ctx(cell)
    free_yard = _free(sf, inner)
    free_ind = _free(sf, inner, ("yard", "grass", "bare", "wood", "industrial", "parking"))

    # ---- the chapel over the flat hall
    ch = D.by_id.get("m2408623199")
    if ch: _chapel(m, ch, lod, sf)

    # ---- worn gravel tracks from the warehouses and the market to the service roads
    made = 0
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("warehouse", "industrial", "commercial", "transportation", "shed"): continue
        r = rng(b.id, "yard")
        cands = [e for e in b.edges if e.get("road") and e["len"] > 5 and e.get("party", 0) < .5]
        if b["id"] == "w463278484":                                  # the market has no road edge in the data
            cands = [e for e in b.edges if e["len"] > 8 and e.get("party", 0) < .5]
        if not cands: continue
        for e in (r.sample(list(cands), min(len(cands), 2)) if made < 16 else []):
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            nx, ny = e["normal"]
            t = r.uniform(.25, .75)
            sx, sy = p[0] + (q[0] - p[0]) * t + nx * .2, p[1] + (q[1] - p[1]) * t + ny * .2
            if _track(m, preps, inner, sx, sy, nx, ny, 40., 3.2, .08, "gravel"): made += 1

    # ---- yard life of the two old houses and the four-flats
    for b in D.in_cell("buildings", cell):
        if b["id"] not in ("m2406523190", "m2415523096", "w166921461", "w166921987"): continue
        r = rng(b.id, "front")
        cands = [e for e in b.edges if e.get("road") and e["len"] > 3.5 and e.get("party", 0) < .5]
        if not cands: continue
        e = max(cands, key=lambda e: e["len"])
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        nx, ny = e["normal"]
        t = r.uniform(.3, .7)
        sx, sy = p[0] + (q[0] - p[0]) * t + nx * .15, p[1] + (q[1] - p[1]) * t + ny * .15
        _track(m, preps, inner, sx, sy, nx, ny, 16., 1.2, .10, "soil")
        if r.random() < .7:                                          # low fence with a gate gap at the track
            rf = rng(b.id, "fence")
            L = e["len"]; g = min(.9 / L, .12)
            for off in (1.2, 1.8):
                ax, ay = p[0] + nx * off, p[1] + ny * off
                bx, by = q[0] + nx * off, q[1] + ny * off
                pts = [(ax + (bx - ax) * u, ay + (by - ay) * u) for u in [i / 12. for i in range(13)]]
                if not all(inner.contains(Point(x, y)) and free_yard.contains(Point(x, y)) and not R.in_lane(x, y, .25) for x, y in pts): continue
                col = rf.choice(_FENCE)
                for u0, u1 in ((0, max(0., t - g)), (min(1., t + g), 1)):
                    if u1 - u0 < .12: continue
                    x0, y0 = ax + (bx - ax) * u0, ay + (by - ay) * u0
                    x1, y1 = ax + (bx - ax) * u1, ay + (by - ay) * u1
                    s = _seg(free_yard, x0, y0, x1, y1)
                    if s: _fence(m, *s, col)
                break
        zone = b.poly().buffer(8).intersection(free_yard)
        parts = [p for p in _polys(zone) if p.area > 35]
        if parts:
            yard = max(parts, key=lambda p: p.area)
            c = yard.representative_point()
            if r.random() < .6 and yard.area > 90:
                ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
                ang = math.atan2(c.y - ext[1], c.x - ext[0])
                hx, hy = math.cos(ang) * 2.6, math.sin(ang) * 2.6
                s = _seg(free_yard, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
                if s: _clothesline(m, *s, r)
            if r.random() < .5:
                bed = yard.buffer(-1.6).intersection(SBox(c.x - 2.6, c.y - 2., c.x + 2.6, c.y + 2.))
                if not bed.is_empty and bed.area > 8:
                    _garden(m, bed, r)


def place(cell):
    preps, inner, hs, sf = _ctx(cell)

    def surf(x, y):
        return _surf(preps, x, y)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(surf(x, y), .06)

    def ok(x, y, want, half=0.):
        c = surf(x, y)
        if c is None or c not in want or not inner.contains(Point(x, y)): return False
        if R.in_lane(x, y, .45): return False
        p = Point(x, y)
        if any(g.distance(p) < 1.5 + half for g in hs): return False
        return True

    out = []
    # containers and bins by the market and the big warehouses
    for bid in ("w463278484", "w166920628", "w166926677"):
        b = D.by_id.get(bid)
        if not b: continue
        r = rng(bid, "cont")
        cands = [e for e in b.edges if e["len"] > 8 and e.get("party", 0) < .5]
        if not cands: continue
        e = max(cands, key=lambda e: e["len"])
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        nx, ny = e["normal"]
        for t in (.2, .55):
            x, y = p[0] + (q[0] - p[0]) * t + nx * 5.5, p[1] + (q[1] - p[1]) * t + ny * 5.5
            if ok(x, y, ("industrial", "yard", "bare", "parking", "grass"), half=3.4):
                out.append(("furniture/container", x, y, z(x, y), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), 1.0))
                break
        x, y = p[0] + (q[0] - p[0]) * .8 + nx * 1.6, p[1] + (q[1] - p[1]) * .8 + ny * 1.6
        if ok(x, y, ("industrial", "yard", "bare", "parking"), half=.7):
            out.append(("furniture/bin_steel", x, y, z(x, y), math.degrees(math.atan2(ny, nx)), 1.0))
    # bins and a bench by the two old houses
    for bid in ("m2406523190", "m2415523096"):
        b = D.by_id.get(bid)
        if not b: continue
        cands = [e for e in b.edges if e.get("road") and e["len"] > 3.5 and e.get("party", 0) < .5]
        if not cands: continue
        e = max(cands, key=lambda e: e["len"])
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        nx, ny = e["normal"]
        x, y = (p[0] + q[0]) / 2 + nx * 1.5, (p[1] + q[1]) / 2 + ny * 1.5
        if ok(x, y, ("yard", "grass", "bare", "path_unpaved"), half=.7):
            out.append(("furniture/bin_steel", x, y, z(x, y), math.degrees(math.atan2(ny, nx)), 1.0))
    # the chapel forecourt: a bench and a bin by the door
    ch = D.by_id.get("m2408623199")
    if ch:
        for s, want, nm in ((2.6, 1.1, "furniture/bench"), (4.6, .7, "furniture/bin_steel")):
            x, y = _g(s, -6.9)
            if ok(x, y, ("grass", "yard", "pavement", "path_paved", "bare"), half=want):
                out.append((nm, x, y, z(x, y), math.degrees(math.atan2(_U[1], _U[0])), 1.0))
    # a van parked by the market yard
    b = D.by_id.get("w463278484")
    if b:
        e = min(b.edges, key=lambda e: e.get("party", 0))
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        nx, ny = e["normal"]
        x, y = (p[0] + q[0]) / 2 + nx * 6., (p[1] + q[1]) / 2 + ny * 6.
        if ok(x, y, ("industrial", "yard", "bare", "parking"), half=2.6):
            out.append(("vehicles/ducato", x, y, z(x, y), math.degrees(math.atan2(ny, nx)) + 90, 1.0))
    return out