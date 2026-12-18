"""c06_10 (Хайдушка поляна west, big parking + closed fuel station): car-park desire lines
and walkways, the fuel-station canopy with pumps and a fenced perimeter (the map area is
tagged access=no - a State Intelligence Agency station), and aprons at the garage rows."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c06_10"
BX = D.cells[CELL]["bounds"]
BOX = box(*BX)

# fuel station w854142698, a wedge along the NE-SW axis; the utility building m23 stands
# in the middle of the yard and the access road runs through it - the two pump islands are
# the verified free rectangles beside the road (x, y, angle deg, length, width)
FUEL = Polygon([(-515.3, 598.9), (-519.1, 594.7), (-594.5, 521.2), (-568.7, 512.2), (-518.5, 558.4)])
ISLANDS = [(-559.0, 530.0, 40.4, 13.0, 6.6), (-537.5, 564.5, 40.4, 11.0, 6.0)]


def _lane():
    near = BOX.buffer(30)
    ls = [R.line(r).buffer(r["width"] / 2 + .2, cap_style=2) for r in R.drivable()
          if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return shapely.union_all(ls) if ls else Point(1e9, 1e9)


def _path(m, pts, w, mat="gravel", dz=.05, lane=None):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    if lane is not None:
        g = g.difference(lane)
    if not g.is_empty:
        m.drape(mat, g.intersection(BOX), dz, step=2)


def _canopy(m, c, ang, L, W):
    """One pump island: kerb, two pumps, canopy slab on four columns. c = (x, y) centre.
    Every element sits on the ground at its own spot (the yard is on a slope)."""
    x, y = c
    r = math.radians(ang)
    u = (math.cos(r), math.sin(r))
    n = (-u[1], u[0])
    zg = float(ground(x, y))
    m.box("concrete", (x, y, zg + .09), (L * .42, 1.4, .18), ang, "#b0aba0")           # island kerb
    for su in (-.11, .11):
        px, py = x + u[0] * L * su, y + u[1] * L * su
        zp = float(ground(px, py))
        m.box("metal", (px, py, zp + .95), (.5, 1.05, 1.62), ang, "#c6c2b6")            # pump body
        m.box("flat", (px, py, zp + 1.8), (.56, 1.11, .08), ang, "#7e463c")             # pump head band
    for su in (-L * .33, L * .33):
        for sn in (-W * .32, W * .32):
            cx, cy = x + u[0] * su + n[0] * sn, y + u[1] * su + n[1] * sn
            m.box("concrete", (cx, cy, float(ground(cx, cy)) + 2.55), (.38, .38, 5.1), ang, "#9b978d")   # column
    m.box("flat", (x, y, zg + 5.35), (L, W, .5), ang, "#d8d5cb")                        # canopy slab
    m.box("metal_dark", (x, y, zg + 5.68), (L + .12, W + .12, .16), ang, "#8f948c")     # fascia rim


def _fence(m, pts, lane):
    """Boundary fence along a clipped line: a sheet-metal skirt up to 45 cm and an open
    rail fence above it, with a post every 3 m - the way station and yard edges are fenced."""
    g = LineString(pts)
    for seg in getattr(g, "geoms", [g]):
        if seg.geom_type != "LineString" or seg.length < 1.5:
            continue
        d = np.asarray(seg.coords)
        for i in range(len(d) - 1):
            p, q = d[i], d[i + 1]
            L = math.dist(p, q)
            if L < .3:
                continue
            z0 = float(ground(*p))
            m.quad("metal", (*p, z0 + .05), (*q, z0 + .05), (*q, z0 + .45), (*p, z0 + .45), "#8d8a80")
            for zr in (.95, 1.30, 1.55):
                m.quad("metal_dark", (*p, z0 + zr), (*q, z0 + zr), (*q, z0 + zr + .035), (*p, z0 + zr + .035), "#6a716a")
            for k in range(int(L // 3) + 1):
                t = min(k * 3 / L, 1.0)
                x, y = p + (q - p) * t
                m.box("metal_dark", (x, y, float(ground(x, y)) + .8), (.09, .09, 1.6), 0, "#5f665f")


def build(cell, m, lod):
    if lod:
        return
    lane = _lane()

    # ---- the big car park: paved walkway from the footway up the middle, plus desire lines
    _path(m, [(-474, 428), (-469, 458), (-464, 496), (-457, 536), (-451, 572)], 2.6, "paving", .06, lane)
    _path(m, [(-499, 470), (-478, 492), (-456, 513), (-437, 533), (-421, 551)], 2.0, lane=lane)
    _path(m, [(-451, 572), (-440, 578), (-428, 582)], 2.0, lane=lane)

    # ---- fuel station: two pump islands beside the access road, fenced perimeter.
    # the fence is clipped away from roads and from the utility building m23
    for cx, cy, ang, L, W in ISLANDS:
        _canopy(m, (cx, cy), ang, L, W)
    fl = lane.buffer(1.0)
    hs = shapely.union_all([Polygon(b["ring"]) for b in D.buildings if b["cell"] == CELL]).buffer(.8)
    keep = fl.union(hs)
    for i in range(len(FUEL.exterior.coords) - 1):
        pts = list(FUEL.exterior.coords)[i:i + 2]
        g = LineString(pts).difference(keep)
        for seg in getattr(g, "geoms", [g]):
            if seg.geom_type == "LineString":
                _fence(m, list(seg.coords), lane)

    # ---- garage rows: concrete apron in front of the doors (ESE face of the long row)
    _path(m, [(-554, 417), (-530, 456)], 3.2, "paving", .05, lane)
    _path(m, [(-556, 407), (-549, 405)], 2.0, lane=lane)                               # lone garage, gravel


def place(cell):
    lane = _lane()
    hs = shapely.union_all([Polygon(b["ring"]) for b in D.buildings if b["cell"] == CELL])

    def ok(x, y):
        return not lane.contains(Point(x, y)) and not hs.contains(Point(x, y))

    def put(name, x, y, rot, sc=1.0):
        if ok(x, y):
            yield name, x, y, float(ground(x, y)) + .05, rot, sc

    # ---- car park: park lamps on the walkway, bins where paths meet
    yield from put("lights/lamp_park", -471.0, 470.0, 0)
    yield from put("lights/lamp_park", -459.0, 520.0, 0)
    yield from put("lights/lamp_park", -449.0, 565.0, 0)
    yield from put("furniture/bin_steel", -466.0, 480.0, 0)
    yield from put("furniture/bin_steel", -452.0, 550.0, 0)

    # ---- bollards where the car park meets the service road
    for x, y in [(-496.5, 464.5), (-494.0, 462.5), (-491.5, 460.5)]:
        yield from put("furniture/bollard", x, y, 0)

    # ---- fuel station lamp on the free corner
    yield from put("lights/lamp_park", -540.0, 536.0, 0)

    # ---- garage row: bin at the end of the apron
    yield from put("furniture/bin_steel", -545.0, 433.0, 0)
