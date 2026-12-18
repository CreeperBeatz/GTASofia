"""c-2_13 - the north-west corner of Овча купел: the Ериа supermarket box on its sea of
bare-ground car park, бл. 48 and the small office/shed/kiosk group along the service
roads, and the "ОЦ Овча купел" bus stop on the бул. Президент Линкълн.

The ground here is a patchwork of bare lot, wood and yard; the details are the apron and
parking rows the supermarket needs, the worn forest trail people beat from the bus stop
to the shops, and the concrete paths from бл. 48's staircases."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "parking": .0, "flowerbed": .06, "playground": .06}
_PAVE = ("pavement", "path_paved", "cycleway")

_WALK_W = 1.7
_PATH_DZ = .13           # pavement level: above the worn-grass patches (.09-.115)
_PARK_D = 5.2            # one parking row depth, _BAY the bay pitch along it
_BAY = 2.5
_LINE_W = .12


def _site(cell):
    sf = surfaces(cell)

    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + _PAVE + ("parking", "industrial"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    wood = sf.get("wood")
    trail = U(("yard", "grass", "bare", "wood"))
    if wood is not None and not wood.is_empty:
        trail = trail.difference(U(_BLOCK)).intersection(cell_box(cell))
    shapely.prepare(free)
    shapely.prepare(trail)
    return sf, free, trail


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return k
    return None


def _ok(free, x, y, lane=.5):
    return free.contains(Point(x, y)) and not R.in_lane(x, y, lane)


def _entrance_pts(b, off=.9):
    out = []
    ring = b["ring"]
    for e in b.get("entrances") or []:
        if e.get("kind") not in ("staircase", "yes", None):
            continue
        i = e.get("edge")
        if i is None or i >= len(ring):
            continue
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < .5:
            continue
        d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = (d[1], -d[0])
        at = e.get("at") or L / 2
        x, y = p[0] + d[0] * at + n[0] * off, p[1] + d[1] * at + n[1] * off
        out.append((x, y, n))
    return out


def _walk(m, g, pts, r, w=_WALK_W, mat="paving", col="#b9b5ab", dz=_PATH_DZ, pours=True, pcol="#a5a199"):
    """a worn path along pts, clipped to the ground it may cross"""
    line = LineString(pts).buffer(w / 2, cap_style=2, join_style=1).intersection(g)
    if line.is_empty or line.area < 4:
        return
    m.drape(mat, line, dz, 2.0, col)
    if not pours:
        return
    for _ in range(max(1, int(line.area / 70))):
        q = line.buffer(-.4)
        if q.is_empty:
            continue
        p = q.representative_point()
        s = r.uniform(.35, .8)
        gg = shapely.box(p.x - s, p.y - s * .7, p.x + s, p.y + s * .7).intersection(line)
        if not gg.is_empty and gg.area > .5:
            m.drape(mat, gg, dz + .012, 2.0, pcol)


def _dirt(m, g, pts, r, w=1.5, pours=True):
    # no tint: the soil texture is already the muted brown the bare lot shows
    _walk(m, g, pts, r, w, "soil", None, .125, pours, "#9b9488")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "shops")
    sf, free, trail = _site(cell)
    cb = cell_box(cell)
    far = lod == 1

    # ---- Ериа: paved apron around the box, clipped to the free ground
    b = D.by_id.get("w1518493468")
    if b:
        apron = shapely.Polygon(b["ring"]).buffer(6.0).intersection(free)
        if not apron.is_empty:
            m.drape("paving", apron, .13, 2.0 if not far else 4.0, "#b6b2a8")

    # ---- two parking rows on the bare lot south of the supermarket
    for (x0, n, y0) in ((-2072.0, 12, 1017.4), (-2068.0, 10, 1004.8)):
        x1 = x0 + n * _BAY
        corners = [(x0, y0), (x1, y0), (x1, y0 + _PARK_D), (x0, y0 + _PARK_D)]
        g = shapely.Polygon(corners)
        if not all(free.contains(Point(*c)) and not R.in_lane(*c, .4) for c in corners):
            continue
        m.drape("asphalt", g, .125, 2.0 if not far else 4.0, "#909194")
        if far:
            continue
        for i in range(n + 1):                                   # bay lines across the row
            bx = x0 + i * _BAY
            seg = LineString([(bx, y0 + .15), (bx, y0 + _PARK_D - .15)]).buffer(_LINE_W / 2)
            m.drape("marking", seg, .14, 1.0, "#d8d6ce")

    # ---- the beaten forest trail: bus stop <-> Ериа, across the wood belt
    _dirt(m, trail, [(-2075.0, 1173.0), (-2076.5, 1155.0), (-2078.0, 1136.0),
                     (-2079.5, 1118.0), (-2080.5, 1101.0), (-2081.5, 1090.0), (-2082.0, 1085.0)], r, 1.5, not far)

    # ---- worn concrete paths from бл. 48's staircases
    b = D.by_id.get("w167325950")
    if b:
        for (x, y, n) in _entrance_pts(b):
            pts = [(x, y)]
            for step in (1.2, 2.4, 3.8, 5.4, 7.2):
                jx = r.uniform(-.25, .25) * step / 4
                jy = r.uniform(-.25, .25) * step / 4
                nx, ny = x + n[0] * step + n[1] * jx, y + n[1] * step - n[0] * jy
                if not _ok(free, nx, ny):
                    break
                pts.append((nx, ny))
            if len(pts) >= 3:
                _walk(m, free, pts, r, pours=not far)

    # ---- the office: a short dirt spur from its corner to the service road
    _dirt(m, trail, [(-2108.0, 1117.0), (-2105.5, 1122.0), (-2103.0, 1128.0)], r, 1.2, not far)

    # ---- gravel pads: the kiosk's little forecourt and the shed by the office
    for bid, pad in (("w442126474", 2.2), ("w442126467", 1.5)):
        b = D.by_id.get(bid)
        if not b:
            continue
        g = shapely.Polygon(b["ring"]).buffer(pad).intersection(trail)
        if not g.is_empty and g.area > 4:
            m.drape("gravel", g, .125, 2.0, None)


# ---------------------------------------------------------------- place
def place(cell):
    sf, free, trail = _site(cell)

    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    r = rng(cell, "place")
    out = []
    for n, x, y, rot in (
        ("furniture/bench", -2064.0, 1185.0, 255),     # bus stop yard, looks at the shelter
        ("furniture/bench", -2184.0, 1170.0, 270),     # бл. 48 west staircase
        ("furniture/bench", -2131.0, 1180.5, 170),     # kiosk forecourt
        ("furniture/bench", -2150.0, 1199.0, 180),     # бл. 48 north staircase
    ):
        if free.contains(Point(x, y)) and not R.in_lane(x, y, .3):
            out.append((n, x, y, z(x, y), rot + r.uniform(-6, 6), .95 + .1 * r.random()))
    for x, y in ((-2067.0, 1182.0), (-2183.0, 1166.0), (-2133.5, 1180.0), (-2148.0, 1198.5)):
        if free.contains(Point(x, y)) and not R.in_lane(x, y, .3):
            out.append(("furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0))
    return out
