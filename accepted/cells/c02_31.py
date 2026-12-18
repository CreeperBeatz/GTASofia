"""c02_31 — the south-west edge of Moderno predgradie: the last village streets
(the garages and small houses of old Partений Зографски / Майски ден), school 37
"Райна Княгиня" with its fenced yard and pitch, kindergarten "Панорама" with a
playground, and the 2000s flat blocks by бул. Луи Пастьор.

The generic ground leaves the school and kindergarten yards as empty grass, so this
cell gives them their fences, paths, flag, playground and benches; the village gets
its yard life (clothes lines, tilled beds, wood piles, low fences, garage aprons).
Everything is placed from the real surfaces: only inside yard/grass polygons, never
in a carriageway or inside a building.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .00}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_FENCE = ["#d8d4c8", "#8fa08e", "#7d94a8", "#8a6a48", "#c8c0b0"]      # faded village paint
_RAIL = "#59645c"          # the school's grey-green tube fence
_C = {}                 # per-cell anchors, computed once


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _uni(gs):
    gs = [g for g in gs if g is not None and not g.is_empty]
    return shapely.union_all(gs) if gs else shapely.Polygon()


def _site(cell):
    """surfaces + the polygon everything may stand on (yards, grass, bare, minus roads and paths)."""
    sf = surfaces(cell)
    blocked = _uni([sf.get(k) for k in _BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial")])
    free = _uni([sf.get(k) for k in ("yard", "grass", "bare")]).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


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


def _seg(free, x0, y0, x1, y1):
    """the segment if every point on it (sampled every 0.6 m) may stand on free ground,
    else a shorter centred piece, else None"""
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


# ------------------------------------------------------------------ yard life (village)
def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 3)):                                  # a few pieces of laundry
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")
    for i in range(3):                                                # log ends on the front
        m.box("wood", (x + math.cos(a) * .58 - math.sin(a) * (-.35 + i * .35), y + math.sin(a) * .58 + math.cos(a) * (-.35 + i * .35), z + .3), (.06, .3, .3), rot=a, color="#9a7c58")


_BED = ["#9c8465", "#8a7355", "#a89070"]            # tilled-earth tints

def _garden(m, poly, r):
    """one tilled bed with a few bushes"""
    m.drape("soil", poly, .09, 2.0, color=r.choice(_BED))
    x0, y0, x1, y1 = poly.bounds
    for _ in range(r.randint(2, 4)):                                   # bushes, scattered not stacked
        px, py = r.uniform(x0, x1), r.uniform(y0, y1)
        q = poly.intersection(sbox(px - 1.0, py - .8, px + 1.0, py + .8))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 1, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.5, .7))


def _woodfence(m, x0, y0, x1, y1, color):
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


def _long_edge(poly):
    """the longest side of the minimum rotated rectangle: (mx, my, angle_rad, length)"""
    c = list(poly.minimum_rotated_rectangle.exterior.coords)
    best = None
    for i in range(len(c) - 1):
        dx, dy = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]
        L = math.hypot(dx, dy)
        if best is None or L > best[3]: best = ((c[i][0] + c[i + 1][0]) / 2, (c[i][1] + c[i + 1][1]) / 2, math.atan2(dy, dx), L)
    return best


# ------------------------------------------------------------------ school / kindergarten fences
def _metal_fence(m, x0, y0, x1, y1, r=None):
    """Sofia school yard: grey-green tube fence, posts every 2.5 m, three bars, two rails, 1.8 m."""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < .8: return
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    h = 1.8
    n = max(1, round(L / 2.5))
    for i in range(n + 1):
        t = i / n
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        _pole(m, px, py, h, "metal", .07, _RAIL)
    for i in range(n):                                                # bars and rails per bay
        t0, t1 = i / n, (i + 1) / n
        bx, by = x0 + (x1 - x0) * (t0 + t1) / 2, y0 + (y1 - y0) * (t0 + t1) / 2
        bl = L / n
        z0 = ground(bx, by)
        for k in (1, 2):                                              # two bars are enough, and the triangle budget is tight
            t = t0 + (t1 - t0) * k / 3
            _pole(m, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h - .15, "metal", .03, _RAIL)
        for vv, th in ((h - .04, .05), (h * .5, .04)):
            m.box("metal", (bx, by, z0 + vv), (bl, th, th), rot=a, color=_RAIL)


def _flag(m, x, y):
    """8 m pole and the white-green-red flag, hanging a little."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + .12), (.5, .5, .24))                 # base
    m.tube("metal", [(x, y, z), (x, y, z + 8.0)], .06, 6, "#b9bcbe")
    a = math.radians(35)                                              # flag direction
    dx, dy = math.cos(a), math.sin(a)
    px, py = -dy, dx
    w, bh = 1.5, .3                                                   # width, band height
    for k, col in enumerate(("#e8e6e0", "#3f7d4e", "#c23430")):
        zt = z + 7.75 - k * bh
        sag = .05 + k * .02
        m.quad("fabric",
               (x + dx * .06, y + dy * .06, zt),
               (x + dx * w, y + dy * w, zt - sag),
               (x + dx * w, y + dy * w, zt - bh - sag),
               (x + dx * .06, y + dy * .06, zt - bh), color=col)


def _anchors(cell):
    """the fixed points of the cell, computed once from the data"""
    if cell in _C: return _C[cell]
    sf, free = _site(cell)
    a = {}
    box = cell_box(cell)
    areas = {}
    for ar in D.in_cell("areas", cell):
        areas[ar["kind"]] = Polygon(ar["ring"], ar.get("holes") or [])
    schools = [b for b in D.buildings if b.cell == cell and b.kind == "school"]
    kinds = [b for b in D.buildings if b.cell == cell and b.kind == "kindergarten"]
    blocked = _uni([sf.get(k) for k in _BLOCK])
    if schools and "amenity=school" in areas:
        b = schools[0]
        me = b.main_edge()
        p, q = b.ring[me["i"]], b.ring[(me["i"] + 1) % len(b.ring)]
        ex, ey = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = me["normal"]
        a["sch_b"] = b
        a["sch_ent"] = (ex + nx * 2.2, ey + ny * 2.2)                 # at the porch
        a["sch_n"] = (nx, ny)
        a["sch_ring"] = areas["amenity=school"]
        # where the front (street side) and the side (service road) of the yard meet the fence
        L = LineString(list(a["sch_ring"].exterior.coords)[:-1] + [list(a["sch_ring"].exterior.coords)[0]])
        ent = Point(*a["sch_ent"])
        for tag, off in (("sch_g1", 26), ("sch_g2", -30)):
            q = L.interpolate(L.project(Point(ent.x + nx * off + (ny if tag == "sch_g1" else -ny) * 8,
                                              ent.y + ny * off - (nx if tag == "sch_g1" else -nx) * 8)))
            a[tag] = (q.x, q.y)
        a["sch_paths"] = _uni([LineString([a["sch_g1"], a["sch_ent"]]).buffer(1.4),
                               LineString([a["sch_g2"], a["sch_ent"]]).buffer(1.4),
                               # the back way past the building to the pitch and the sports hall
                               LineString([a["sch_ent"], (-1262, 4672), (-1272, 4662), (-1288, 4657)]).buffer(1.2),
                               LineString([(-1256, 4668), (-1249, 4660), (-1246, 4652)]).buffer(1.1)])
    if kinds and "amenity=kindergarten" in areas:
        b = kinds[0]
        me = b.main_edge()
        p, q = b.ring[me["i"]], b.ring[(me["i"] + 1) % len(b.ring)]
        ex, ey = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = me["normal"]
        a["kin_b"] = b
        a["kin_ent"] = (ex + nx * 2.2, ey + ny * 2.2)
        a["kin_n"] = (nx, ny)
        a["kin_ring"] = areas["amenity=kindergarten"].intersection(box)
        # the playground: open ground near the door (the area polygon also covers the
        # village, so stay within 24 m of the entrance and prefer the roomiest spot)
        zone = a["kin_ring"].intersection(free).intersection(Point(*a["kin_ent"]).buffer(24))
        bx0, by0, bx1, by1 = zone.bounds
        best = None
        for gx in range(int(bx0) + 2, int(bx1) - 1, 2):
            for gy in range(int(by0) + 2, int(by1) - 1, 2):
                pnt = Point(gx, gy)
                if not zone.covers(pnt): continue
                cov = zone.intersection(pnt.buffer(5.6)).area / (math.pi * 5.6 ** 2)
                score = cov - .004 * math.hypot(gx - ex, gy - ey)
                if best is None or score > best[0]: best = (score, gx, gy, cov)
        if best and best[3] > .6: a["kin_play"] = (float(best[1]), float(best[2]))
    m6 = [b for b in D.buildings if b.cell == cell and (b.addr or "").find("26") >= 0 and (b.levels or 0) >= 5]
    if m6:
        b = m6[0]
        e = (b.entrances or [{}])[0]
        if "edge" in e:
            p, q = b.ring[e["edge"]], b.ring[(e["edge"] + 1) % len(b.ring)]
            t = (e.get("at") or 3) / max(1e-6, math.dist(p, q))
            a["m6_ent"] = (p[0] + (q[0] - p[0]) * min(1, max(0, t)), p[1] + (q[1] - p[1]) * min(1, max(0, t)))
    _C[cell] = a
    return a


# ====================================================================== build
def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)
    a = _anchors(cell)

    # ---- school 37 "Райна Княгиня": fenced yard, paved paths, the flag
    if "sch_ring" in a:
        ring = a["sch_ring"]
        gate = a["sch_paths"]
        roads_p = _uni([sf.get(k) for k in ("carriageway", "pavement", "path_paved")])
        blds = _uni([b.poly() for b in D.buildings if b.cell == cell and b.poly().intersects(ring)])
        # the fence: every 2.5 m bay of the yard ring, skipped where a road, a
        # building or one of the paths crosses it
        pts = list(ring.exterior.coords)
        for i in range(len(pts) - 1):
            x0, y0 = pts[i][:2]
            x1, y1 = pts[i + 1][:2]
            L = math.hypot(x1 - x0, y1 - y0)
            if L < .1: continue
            nx0, ny0 = -(y1 - y0) / L, (x1 - x0) / L                  # into the yard
            n = max(1, round(L / 2.5))
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                # slide the bay inward until it clears pavement, road and building
                bay = None
                for s in range(17):
                    d = s * .25
                    ax, ay = x0 + (x1 - x0) * t0 + nx0 * d, y0 + (y1 - y0) * t0 + ny0 * d
                    bx, by = x0 + (x1 - x0) * t1 + nx0 * d, y0 + (y1 - y0) * t1 + ny0 * d
                    mx, my = (ax + bx) / 2, (ay + by) / 2
                    if all(box.buffer(-.4).covers(Point(q[0], q[1]))
                           and not (roads_p.contains(Point(*q)) or blds.contains(Point(*q)) or gate.contains(Point(*q)))
                           and not R.in_lane(q[0], q[1], .6)
                           for q in ((ax, ay), (mx, my), (bx, by))):
                        bay = (ax, ay, bx, by); break
                if bay: _metal_fence(m, *bay)
        # the paths: paving slabs from the two street gates to the porch, and the
        # worn way past the building to the pitch
        for ln, wd in ((LineString([a["sch_g1"], a["sch_ent"]]), 1.3),
                       (LineString([a["sch_g2"], a["sch_ent"]]), 1.3),
                       (LineString([a["sch_ent"], (-1262, 4672), (-1272, 4662), (-1288, 4657)]), 1.1),
                       (LineString([(-1256, 4668), (-1249, 4660), (-1246, 4652)]), 1.0)):
            g = ln.buffer(wd).intersection(free).intersection(box)
            if not g.is_empty and g.area > 6:
                m.drape("paving_slab", g, .12, 2.0)
        # flag beside the porch, planters flanking the walk
        ex, ey = a["sch_ent"]
        nx, ny = a["sch_n"]
        _flag(m, ex + ny * 3.6, ey - nx * 3.6)
        for s in (1, -1):                                             # concrete planters flanking the walk
            px, py = ex + ny * 2.0 * s + nx * 1.2, ey - nx * 2.0 * s + ny * 1.2
            if free.contains(Point(px, py)):
                zp = ground(px, py)
                m.box("concrete", (px, py, zp + .25), (.9, .9, .5), color="#b8b4a8")
                m.box("soil", (px, py, zp + .52), (.76, .76, .06))
                kit.add(m, "tree/shrub", 0, pos=(px, py, zp + .5), rot=rng(cell, "plan").uniform(0, 90), scale=rng(cell, "plan").uniform(.45, .6))

    # ---- kindergarten "Панорама": path from the street, playground with sand
    if "kin_ring" in a:
        ex, ey = a["kin_ent"]
        nx, ny = a["kin_n"]
        g = LineString([(ex + nx * 15, ey + ny * 15), (ex, ey)]).buffer(1.1).intersection(free).intersection(box)
        if not g.is_empty and g.area > 4:
            m.drape("paving_slab", g, .12, 2.0)
        # the playground: sand circle with a timber edge, equipment around it (place())
        cx, cy = a.get("kin_play") or (ex + nx * 8.5, ey + ny * 8.5)
        if "kin_play" in a:
            ln = LineString([(ex, ey), (cx, cy)]).buffer(.9).intersection(free).intersection(box)
            if not ln.is_empty and ln.area > 3:
                m.drape("soil", ln, .06, 2.0)
        if free.contains(Point(cx, cy)):
            m.drape("gravel", Point(cx, cy).buffer(4.6), .05, 2.0)
            m.drape("sand", Point(cx, cy).buffer(3.4), .09, 2.0)
            rr = 14
            for k in range(rr):                                       # low timber edge
                t0, t1 = 2 * math.pi * k / rr, 2 * math.pi * (k + 1) / rr
                x0, y0 = cx + 3.5 * math.cos(t0), cy + 3.5 * math.sin(t0)
                x1, y1 = cx + 3.5 * math.cos(t1), cy + 3.5 * math.sin(t1)
                m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, ground(x0, y0) + .12), (math.dist((x0, y0), (x1, y1)) + .04, .09, .22),
                      rot=math.degrees(math.atan2(y1 - y0, x1 - x0)), color="#8a6a48")
            for k, (ux, uy) in enumerate(((1, 0), (-.7, .7), (-.7, -.7), (0, 1))):   # a few bushes
                bx, by = cx + ux * 5.6, cy + uy * 5.6
                if free.contains(Point(bx, by)):
                    kit.add(m, "tree/shrub_b", 0, pos=(bx, by, ground(bx, by) + .06), rot=rng(cell, "kbush").uniform(0, 360), scale=rng(cell, "kbush").uniform(.7, 1.0))

    # ---- village yards: clothes lines, beds, wood, low fences
    for b in D.buildings:
        if b.cell != cell or b.kind not in ("house", "yes", "apartment") or (b.levels or 9) > 3: continue
        zone = b.poly().buffer(8).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 45]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area)
        r = rng(b.id, "yard")
        c = yard.representative_point()
        mx, my, ang, L = _long_edge(yard)
        hx, hy = math.cos(ang) * min(L * .3, 3.5), math.sin(ang) * min(L * .3, 3.5)
        if r.random() < .5 and L > 7:
            s = _seg(free, c.x - hx, c.y - hy, c.x + hx, c.y + hy)
            if s: _clothesline(m, *s, r)
        if r.random() < .45:
            bed = yard.buffer(-1.8).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 12:
                _garden(m, bed, r)
        if r.random() < .4:                                           # wood pile by the house side
            ext = min(yard.exterior.coords, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
            fa = ang + math.pi / 2
            ca, sa = math.cos(fa), math.sin(fa)
            for pull in (.12, .3, .5):
                wx, wy = ext[0] + (c.x - ext[0]) * pull, ext[1] + (c.y - ext[1]) * pull
                corners = [(wx + ca * u - sa * v, wy + sa * u + ca * v) for u in (-.62, .62) for v in (-.4, .4)]
                if all(free.contains(Point(*q)) for q in corners):
                    _woodpile(m, wx, wy, fa, r)
                    break
        if r.random() < .3 and L > 9:                                 # low fence along one yard side
            col = r.choice(_FENCE)
            ex, ey = math.cos(ang) * L * .42, math.sin(ang) * L * .42
            s = _seg(free, mx - ex, my - ey, mx + ex, my + ey)
            if s: _woodfence(m, *s, col)

    # ---- garage aprons: gravel in front of every garage door
    for b in D.buildings:
        if b.cell != cell or b.kind != "garage": continue
        cx, cy = b.centre
        best, bl = None, 0
        for k in range(8):                                            # the direction with the most free ground
            t = k * math.pi / 4
            dx, dy = math.cos(t), math.sin(t)
            n = 0
            for s in range(2, 10):
                if free.contains(Point(cx + dx * s, cy + dy * s)): n += 1
                else: break
            if n > bl: best, bl = (dx, dy), n
        if best is None or bl < 3: continue
        dx, dy = best
        ax, ay = cx + dx * 3.6, cy + dy * 3.6
        g = sbox(ax - 2.6, ay - 2.6, ax + 2.6, ay + 2.6).intersection(free).intersection(box)
        for q in _polys(g):
            if q.area > 8:
                m.drape("gravel", q, .05, 2.0)


# ====================================================================== place
def place(cell):
    sf, free = _site(cell)
    a = _anchors(cell)

    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and not R.in_lane(x, y) and (want is None or c in want)

    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)

    def put(name, x, y, rot, scale=1.0, want=None):
        if ok(x, y, want): yield name, x, y, z(x, y), rot, scale

    # ---- school: benches towards the fence, bins and bike racks by the porch
    if "sch_ring" in a:
        ex, ey = a["sch_ent"]
        nx, ny = a["sch_n"]
        px, py = -ny, nx
        ring = a["sch_ring"]
        L = LineString(list(ring.exterior.coords))
        for s in (14, 26, 38, 50):                                    # benches inside the front fence
            for sgn in (1, -1):
                q = L.interpolate(L.project(Point(ex + nx * 30 + px * s * sgn, ey + ny * 30 + py * s * sgn)))
                ix, iy = q.x - nx * 1.6, q.y - ny * 1.6                # 1.6 m inside the fence
                yield from put("furniture/bench_iron", ix, iy, math.degrees(math.atan2(-nx, -ny)) + 90)
        yield from put("furniture/bike_rack", ex + px * 3.0 + nx * 1.5, ey + py * 3.0 + ny * 1.5, 20)
        yield from put("furniture/bike_rack", ex + px * 4.4 + nx * 1.5, ey + py * 4.4 + ny * 1.5, 20)
        yield from put("furniture/bin_steel", ex - px * 2.6 + nx * 1.0, ey - py * 2.6 + ny * 1.0, 0)
        yield from put("furniture/bin_steel", ex - px * 3.6 + nx * 1.0, ey - py * 3.6 + ny * 1.0, 0)
        # two benches by the pitch path
        yield from put("furniture/bench_iron", -1272, 4660, 210)
        yield from put("furniture/bin_steel", -1263, 4669, 0)

    # ---- kindergarten: the playground equipment around the sand, a bench for the staff
    if "kin_ring" in a:
        ex, ey = a["kin_ent"]
        nx, ny = a["kin_n"]
        px, py = -ny, nx
        cx, cy = a.get("kin_play") or (ex + nx * 8.5 + px * 2.5, ey + ny * 8.5 + py * 2.5)
        if free.contains(Point(cx, cy)):
            for name, t, d in (("furniture/swing", .3, 5.2), ("furniture/slide", 1.6, 5.4),
                               ("furniture/climbing_frame", 2.9, 5.2), ("furniture/seesaw", 4.4, 5.4)):
                x, y = cx + math.cos(t) * d, cy + math.sin(t) * d
                yield from put(name, x, y, math.degrees(t) + 180)
            yield from put("furniture/bench_iron", cx + px * 6.5 + nx * 1.0, cy + py * 6.5 + ny * 1.0, math.degrees(math.atan2(-px, -py)) + 90)
            yield from put("furniture/bin_steel", ex - px * 2.4 + nx * .8, ey - py * 2.4 + ny * .8, 0)
            yield from put("furniture/drinking_fountain", ex + px * 2.6 + nx * .6, ey + py * 2.6 + ny * .6, 0)

    # ---- Майски ден 26: a bench, bins and bikes by the west entrance
    if "m6_ent" in a:
        ex, ey = a["m6_ent"]
        yield from put("furniture/bench", ex - 3.2, ey - 1.2, 90)
        yield from put("furniture/bin_steel", ex - 2.2, ey + 1.6, 0)
        yield from put("furniture/bike_rack", ex - 4.5, ey - 3.0, 60)
        yield from put("furniture/bin_steel", ex - 5.5, ey + 2.2, 0)

    # ---- the bus stop on Сливница: a bench and a bin where people wait
    bs = [p for p in D.points.get("bus_stop", []) if p.get("cell") == cell]
    for p in bs:
        x, y = p["x"], p["y"]
        d = p.get("road_dir", 0)
        yield from put("furniture/bench", x - math.sin(math.radians(d)) * 2.2 - math.cos(math.radians(d)) * 1.2,
                       y + math.cos(math.radians(d)) * 2.2 - math.sin(math.radians(d)) * 1.2, math.degrees(math.atan2(math.cos(math.radians(d)), math.sin(math.radians(d)))))
        yield from put("furniture/bin_steel", x + 2.0, y - 1.5, 0)