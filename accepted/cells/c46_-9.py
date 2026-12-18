"""c46_-9 - Mladost 1A north: the cafe of the low pavilion by Жечо Гюмюшев, the fenced
community garden behind the service road, the Synerga site hoarding and the shops of the
two 2009 apartment blocks. What the map knows and the generic modules leave empty:
  * the five leisure=outdoor_seating points on the west facade of w1203473221 become a
    real terrace: a weathered wood deck, round tables, chairs, three parasols;
  * the leisure=garden pentagon gets beds of soil with wood borders and rows of muted
    flowers, crossed by two gravel paths (the lift_gate points on the service road are
    the barrier gates of gen/ground/barriers.py - not duplicated here);
  * the Synerga Premium Complex boxes (w1424787391, w1556376689) get the hoarding of a
    live construction site: grey-blue panels on posts, 2.2 m off the footprints, opened
    wherever a road or the cell edge comes close;
  * worn desire-lines from the mapped entrances and shop doors to the nearest pavement;
  * bins, benches and bike racks at the Billa / Happy Bar entrance and the shop fronts.
Every position comes from a map record; nothing is invented."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import Mesh, ground, rng, surfaces, D, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
SOFT = ("grass", "yard", "bare", "wood")            # ground a desire-line may cross
FLOWERS = ["#a3352c", "#c07f28", "#7d3a63", "#b8452f", "#c5a227", "#8d4f6f"]
CANVAS = ["#a89f8c", "#8d9aa2", "#a5765f"]         # muted parasol canvases


def _site(cell):
    sf = surfaces(cell)

    def cls(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None
    return sf, cls


_HS = {}
def _hs(cell):
    """Every building footprint near this cell (neighbours included), the way the
    checker sees them - geometry may not stand inside one of those."""
    if cell not in _HS:
        x0, y0, x1, y1 = cell_box(cell).bounds
        near = shapely.box(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
        _HS[cell] = shapely.union_all(
            [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
            or [shapely.Point(1e9, 1e9)])
    return _HS[cell]


def _free(hs, x, y, gap=.4):
    return shapely.distance(hs, Point(x, y)) > gap


def _edge_pt(ring, edge, at):
    """(x, y, outward angle deg) of a point `at` metres along a ring edge."""
    p, q = ring[edge], ring[(edge + 1) % len(ring)]
    L = math.dist(p, q)
    if L < .3: return None
    t = min(max(at / L, 0), 1)
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) - 90
    return x, y, ang


def _poi(b, kind):
    """every mapped point of one kind on a building, with its outward angle"""
    out = []
    for p in b.get("pois") or []:
        if not (p.get("kind") or "").endswith(kind): continue
        e = p.get("edge")
        if e is None or not (0 <= e < len(b["ring"])): continue
        r = _edge_pt(b["ring"], e, p.get("at") or 0)
        if r: out.append(r)
    return out


def _desire(m, sf, cls, x, y, ang):
    """A worn dirt path: straight from the door towards the nearest paved ground, kept
    only where it crosses soft ground (it disappears under the pavement where one runs)."""
    g = sf.get("path_paved")
    if g is None or g.is_empty or g.geom_type not in ("Polygon", "MultiPolygon"): return
    from shapely.ops import nearest_points
    tx, ty = (g.exterior.interpolate(g.exterior.project(Point(x, y))).coords[0]
              if g.geom_type == "Polygon" else nearest_points(g, Point(x, y))[1].coords[0])
    sx, sy = x + math.cos(math.radians(ang)) * 2.2, y + math.sin(math.radians(ang)) * 2.2
    pts = [(sx, sy)]
    n = 30
    for i in range(1, n + 1):
        t = i / n
        pts.append((sx + (tx - sx) * t, sy + (ty - sy) * t))
    run = []
    for p in pts:
        if cls(*p) in SOFT: run.append(p)
        else:
            if len(run) > 3: yield run
            run = []
    if len(run) > 3: yield run


# ====================================================================== terrace
def _table(m, x, y, z, col):
    m.tube("metal_dark", [(x, y, z), (x, y, z + .72)], .035, 5, "#565a58")
    m.polygon("plastic", [(x + .37 * math.cos(a), y + .37 * math.sin(a))
                          for a in [2 * math.pi * k / 9 for k in range(9)]], z + .74, color=col)


def _chair(m, x, y, z, ang, col):
    """a simple cafe chair facing `ang` (deg, +x frame)"""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    m.box("plastic", (x, y, z + .44), (.40, .40, .04), ang, col, bottom=False)
    m.tube("metal_dark", [(x, y, z), (x, y, z + .44)], .025, 4, "#565a58")
    bx, by = x - ca * .19, y - sa * .19                    # back edge of the seat
    e1, e2 = (bx - sa * .19, by + ca * .19), (bx + sa * .19, by - ca * .19)
    m.quad("plastic", (e1[0], e1[1], z + .46), (e2[0], e2[1], z + .46),
           (e2[0], e2[1], z + .84), (e1[0], e1[1], z + .84), col)


def _parasol(m, x, y, z, col):
    m.tube("metal_dark", [(x, y, z), (x, y, z + 2.35)], .03, 5, "#565a58")
    m.revolve("fabric", [(.03, 2.40), (.8, 2.26), (1.4, 1.98)], (x, y, z), 9, col)


def _terrace(m, r):
    """the deck and its furniture along the five outdoor_seating points of w1203473221"""
    b = D.by_id.get("w1203473221")
    if not b: return
    ring = b["ring"]
    p0, p1 = ring[0], ring[1]
    L = math.dist(p0, p1)
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L      # along the facade
    nx, ny = uy, -ux                                       # outward for a CCW ring
    # weathered wood deck from 0.15 m to 3.5 m off the facade, a bit past both ends
    a0 = (p0[0] - ux * 1.8 + nx * .15, p0[1] - uy * 1.8 + ny * .15)
    a1 = (p1[0] + ux * 1.8 + nx * .15, p1[1] + uy * 1.8 + ny * .15)
    a2 = (p1[0] + ux * 1.8 + nx * 3.5, p1[1] + uy * 1.8 + ny * 3.5)
    a3 = (p0[0] - ux * 1.8 + nx * 3.5, p0[1] - uy * 1.8 + ny * 3.5)
    m.drape("wood", Polygon([a0, a1, a2, a3]), .12, 2.0, "#8f7f66")
    spots = sorted(_poi(b, "outdoor_seating"), key=lambda t: t[0] * ux + t[1] * uy)
    for i, (x, y, ang) in enumerate(spots):
        a = math.radians(ang)
        ox, oy = x + math.cos(a) * 2.0, y + math.sin(a) * 2.0   # table 2.0 m off the facade
        z = ground(ox, oy) + .12
        _table(m, ox, oy, z, "#b7b0a2" if i % 2 else "#a9a49a")
        for s in (-1, 1):                                     # a chair each side, facing the table
            cx, cy = ox + math.cos(a + math.pi / 2) * s * .78, oy + math.sin(a + math.pi / 2) * s * .78
            _chair(m, cx, cy, z, math.degrees(math.atan2(oy - cy, ox - cx)), "#8f9a92" if i % 2 else "#a8a294")
        if i % 2 == 0:
            _parasol(m, ox, oy, z, CANVAS[i % 3])


# ====================================================================== garden
def _garden(m, r):
    """beds and gravel paths inside the mapped leisure=garden pentagon"""
    gar = None
    for a in D.in_cell("areas", "c46_-9"):
        if a["kind"] == "leisure=garden": gar = Polygon(a["ring"], a.get("holes") or ())
    if gar is None or gar.is_empty or gar.area < 40: return
    cx, cy = gar.representative_point().coords[0]
    x0, y0, x1, y1 = gar.bounds
    pw = 1.4                                                # path width
    band_v = Polygon([(cx - pw / 2, y0 - 2), (cx + pw / 2, y0 - 2),
                      (cx + pw / 2, y1 + 2), (cx - pw / 2, y1 + 2)])
    band_h = Polygon([(x0 - 2, cy - pw / 2), (x1 + 2, cy - pw / 2),
                      (x1 + 2, cy + pw / 2), (x0 - 2, cy + pw / 2)])
    paths = gar.intersection(shapely.union_all([band_v, band_h]))
    if not paths.is_empty: m.drape("gravel", paths, .10, 2.0, "#b3a98f")
    beds = gar.buffer(-1.1).difference(shapely.union_all([band_v, band_h]))
    n = 0
    for bed in shapely.get_parts(beds) if beds.geom_type.startswith("Multi") else [beds]:
        if bed.geom_type != "Polygon" or bed.area < 3: continue
        n += 1
        bx0, by0, bx1, by1 = bed.bounds
        col = FLOWERS[(n - 1) % len(FLOWERS)]
        m.drape("soil", bed, .12, 2.0, "#6d5a44")
        # low wood border
        co = list(bed.exterior.coords)[:-1]
        for i in range(len(co)):
            p, q = co[i], co[(i + 1) % len(co)]
            m.tube("wood", [(p[0], p[1], ground(*p) + .30), (q[0], q[1], ground(*q) + .30)],
                   .05, 4, "#6f5138")
        # rows of something growing: small muted blocks on a grid inside the bed
        step = .62
        gx = math.floor(bx0 / step) * step + step / 2
        while gx < bx1:
            gy = math.floor(by0 / step) * step + step / 2
            while gy < by1:
                if bed.contains(Point(gx, gy)) and r.random() < .82:
                    h = r.uniform(.18, .34)
                    m.box("grass_dry", (gx, gy, ground(gx, gy) + .12 + h / 2),
                          (.30, .30, h), r.uniform(0, 90), col, bottom=False)
                gy += step
            gx += step
        if n >= 6: break


# ====================================================================== hoarding
def _hoarding(m, sf):
    """site fence of the Synerga boxes: panels on posts, 2.2 m off the footprints,
    opened wherever a road, the pavement or the cell edge comes close"""
    bs = [D.by_id.get(i) for i in ("w1424787391", "w1556376689")]
    bs = [b for b in bs if b and b.poly()]
    if len(bs) < 2: return
    x0, y0, x1, y1 = cell_box("c46_-9").bounds
    site = shapely.union_all([b.poly() for b in bs])
    pav = sf.get("pavement")
    ring = list(site.buffer(2.2).exterior.coords)[:-1]
    pts = []
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        n = max(1, round(L / 2.4))
        for k in range(n):
            t = k / n
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            if not (x0 + 1 < x < x1 - 1 and y0 + 1 < y < y1 - 1): pts.append(None); continue
            if R.in_lane(x, y, .5): pts.append(None); continue
            if pav is not None and shapely.covers(pav, Point(x, y)): pts.append(None); continue
            pts.append((x, y))
    # panels only between neighbouring valid posts
    prev = None
    for i, p in enumerate(pts):
        if p is None: prev = None; continue
        if prev is not None and math.dist(prev, p) < 3.4:
            z0, z1 = ground(*prev), ground(*p)
            col = "#6b747c" if (i // 3) % 2 else "#767d84"
            m.quad("plastic", (prev[0], prev[1], z0 + .06), (p[0], p[1], z1 + .06),
                   (p[0], p[1], z1 + 2.0), (prev[0], prev[1], z0 + 2.0), col)
        m.tube("metal_dark", [(p[0], p[1], ground(*p)), (p[0], p[1], ground(*p) + 2.12)],
               .04, 5, "#565a58")
        prev = p


def build(cell, m, lod):
    if lod: return                                    # only the near view gets the small stuff
    sf, cls = _site(cell)
    hs = _hs(cell)
    r = rng(cell, "mladost")

    _terrace(m, r)
    _garden(m, r)
    _hoarding(m, sf)

    # ---- worn desire-lines from the mapped doors ----------------------------------------
    doors = []
    b = D.by_id.get("w256296579")                      # the Billa / Happy Bar row
    if b:
        for e in b.get("entrances") or []:
            t = _edge_pt(b["ring"], e["edge"], e.get("at") or 0)
            if t: doors.append(t)
        doors += _poi(b, "restaurant")
    for bid, kinds in (("w166110600", ("car_parts", "hairdresser", "tattoo")),
                       ("w166110413", ("paint", "printer_ink"))):
        b = D.by_id.get(bid)
        if not b: continue
        for k in kinds: doors += _poi(b, k)
    for x, y, ang in doors:
        a = math.radians(ang)
        sx, sy = x + math.cos(a) * 1.2, y + math.sin(a) * 1.2
        if cls(sx, sy) in _BLOCK or not _free(hs, sx, sy, .5): continue
        for run in _desire(m, sf, cls, sx, sy, ang):
            g = shapely.LineString(run).buffer(.7 + .2 * r.random(), cap_style=1, join_style=1)
            m.drape("soil", g, .085, 2.0)


def place(cell):
    sf, cls = _site(cell)
    hs = _hs(cell)
    out = []

    def add(name, x, y, rot=0.0):
        c = cls(x, y)
        if c in _BLOCK or not _free(hs, x, y, .3): return
        if R.in_lane(x, y, .35):
            q = R.push_out(x, y, .7)
            if q is None: return
            x, y = q
        z = ground(x, y) + _DZ.get(cls(x, y), .02)
        out.append((name, round(x, 2), round(y, 2), round(z, 2), round(rot, 1), 1.0))

    def at(bid, kind, i, dn, dt, name, rot_off=0.0):
        b = D.by_id.get(bid)
        if not b: return
        sp = _poi(b, kind)
        if not sp: return
        x, y, ang = sp[i % len(sp)]
        a = math.radians(ang)
        add(name, x + math.cos(a) * dn - math.sin(a) * dt,
            y + math.sin(a) * dn + math.cos(a) * dt, ang + rot_off)

    # the Billa / Happy Bar entrance: bins, bike racks
    at("w256296579", "supermarket", 0, 1.7, 1.8, "furniture/bin_steel")
    at("w256296579", "supermarket", 0, 2.1, -2.4, "furniture/bike_rack")
    at("w256296579", "supermarket", 0, 2.1, 2.9, "furniture/bike_rack")
    at("w256296579", "restaurant", 0, 1.6, 0.0, "furniture/bin_steel")
    # the shop fronts of the two 2009 blocks and the industrial row
    at("w166110600", "car_parts", 0, 1.6, 0.0, "furniture/bin_steel")
    at("w166110600", "hairdresser", 0, 2.2, 0.0, "furniture/bench_flat")
    at("w166110600", "company", 0, 2.0, 0.0, "furniture/bike_rack")
    at("w166110413", "paint", 0, 1.6, 0.0, "furniture/bin_steel")
    at("w166110413", "printer_ink", 0, 1.6, 0.0, "furniture/bin_steel")
    return out