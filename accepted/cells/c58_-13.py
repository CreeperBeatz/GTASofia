"""c58_-13 - Obikolna street: the Praktiker hypermarket with its customer car
park, the two garage colonies on the service lanes behind it, wire and hedge
fences (ground/barriers builds those) and the small street furniture of a
hypermarket corner: two roadside billboards, an ATM kiosk with a coffee
vending machine, a bin and a bench at the "Практикер" bus stop.
Garage colonies get worn concrete aprons from the lane to every door.
"""
import math

import shapely
from shapely.geometry import LineString
from shapely.ops import nearest_points

from ks import D, ground, rng
from signs import sign_uv

# ------------------------------------------------------------------ constants
APRON_Z = 0.08           # worn apron 2 cm above grass, clear of the asphalt
APRON_W = 2.8            # one garage door apron
BB_H = 4.7               # billboard post height
BB_W = 5.8               # billboard frame width
BB_Z0, BB_Z1 = 4.4, 7.1  # frame bottom / top
POSTER = 2.6             # square poster on the frame


# ------------------------------------------------------------------ helpers
def _clipped(cell):
    """cell roads as lines cut to the cell box: some lanes run on into the
    neighbour and an apron from them would leave the cell"""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    box = shapely.box(x0 - 1.5, y0 - 1.5, x1 + 1.5, y1 + 1.5)
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] != "service":
            continue
        ln = shapely.LineString(r["pts"]).intersection(box)
        if ln.is_empty:
            continue
        out += [g for g in getattr(ln, "geoms", [ln])]
    return out


def _z(xs, ys):
    return ground(xs, ys) + APRON_Z


def _apron(m, a, b, width=APRON_W, box=None):
    """worn apron; with `box` the straight run is cut to the cell so a garage
    that reaches over the boundary does not drag gravel into the neighbour"""
    if box is not None:
        ln = shapely.LineString([a, b]).intersection(box)
        if ln.is_empty:
            return
        g0 = getattr(ln, "geoms", [ln])[0]
        a = (g0.coords[0][0], g0.coords[0][1])
        b = (g0.coords[-1][0], g0.coords[-1][1])
    m.ribbon("gravel", [a, b], width, _z)


def _quad_on(m, mat, ox, oy, oz, t, n, w, h, uv=None, color=None):
    """vertical quad: ox,oy,oz lower-left-ish centre at height oz, t/n horizontal axes"""
    a = (ox - t[0] * w / 2, oy - t[1] * w / 2, oz)
    b = (ox + t[0] * w / 2, oy + t[1] * w / 2, oz)
    c = (b[0], b[1], oz + h)
    d = (a[0], a[1], oz + h)
    m.quad(mat, a, b, c, d, color, uv)


def _billboard(m, x, y, rot, posters, seed):
    """double-sided poster frame on two steel posts"""
    a = math.radians(rot)
    n = (math.cos(a), math.sin(a))
    tv = (-n[1], n[0])                       # viewer's right when looking at the face
    gz = ground(x, y)
    for s in (-2.3, 2.3):
        px, py = x + tv[0] * s, y + tv[1] * s
        m.tube("metal_dark", [(px, py, gz), (px, py, gz + BB_H)], 0.14, sides=6, color="#565c62")
    m.box("metal_dark", (x, y, gz + (BB_Z0 + BB_Z1) / 2), (0.24, BB_W, BB_Z1 - BB_Z0), rot=rot, color="#565c62")
    for face in (1, -1):
        nn = (n[0] * face, n[1] * face)
        tt = (-nn[1], nn[0])
        for i, key in enumerate(posters):
            s = -1.45 if i == 0 else 1.45
            cx, cy = x + nn[0] * 0.14 + tt[0] * s, y + nn[1] * 0.14 + tt[1] * s
            _quad_on(m, "sign", cx, cy, gz + BB_Z0 + 0.2, tt, nn, POSTER, BB_Z1 - BB_Z0 - 0.4,
                     uv=sign_uv(key))


def _atm_kiosk(m, x, y, rot):
    """small concrete ATM booth: recessed glass, door, canopy, 24 h sign"""
    a = math.radians(rot)
    n = (math.cos(a), math.sin(a))
    tv = (-n[1], n[0])
    gz = ground(x, y)
    m.box("concrete", (x, y, gz + 1.35), (2.4, 1.8, 2.7), rot=rot, color="#b3aea3")
    m.box("concrete", (x + n[0] * 0.35, y + n[1] * 0.35, gz + 2.5), (0.8, 2.6, 0.12), rot=rot, color="#a8a399")
    _quad_on(m, "glass_shop", x + n[0] * 0.92 - tv[0] * 0.35, y + n[1] * 0.92 - tv[1] * 0.35,
             gz + 1.05, tv, n, 1.0, 0.85)
    _quad_on(m, "metal_dark", x + n[0] * 0.91 + tv[0] * 0.55, y + n[1] * 0.91 + tv[1] * 0.55,
             gz, tv, n, 0.75, 1.95, color="#4c5156")
    _quad_on(m, "sign", x + n[0] * 0.92 - tv[0] * 0.35, y + n[1] * 0.92 - tv[1] * 0.35,
             gz + 2.05, tv, n, 0.55, 0.55, uv=sign_uv("num_24"))


def _vending(m, x, y, rot):
    a = math.radians(rot)
    n = (math.cos(a), math.sin(a))
    tv = (-n[1], n[0])
    gz = ground(x, y)
    m.box("plastic", (x, y, gz + 0.98), (1.05, 0.9, 1.96), rot=rot, color="#7c4a3d")
    _quad_on(m, "glass_shop", x + n[0] * 0.46 - tv[0] * 0.12, y + n[1] * 0.46 - tv[1] * 0.12,
             gz + 0.62, tv, n, 0.55, 1.1)
    m.box("metal_dark", (x + n[0] * 0.46 + tv[0] * 0.3, y + n[1] * 0.46 + tv[1] * 0.3, gz + 0.9),
          (0.1, 0.22, 0.16), rot=rot, color="#4c5156")


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if cell != "c58_-13":
        return
    if lod == 0:
        _billboard(m, 9957.4, -4162.0, 58.0, ("poster_sale", "poster_loto"), "bb1")
        _billboard(m, 9951.8, -4158.9, 210.0, ("poster_concert", "poster_sale"), "bb2")
        # the mapped ATM / vending points fall inside the hypermarket footprint;
        # the kiosks stand on the paved strip by the west facade instead
        _atm_kiosk(m, 9922.1, -4092.9, 46.0)
        _vending(m, 9921.0, -4092.3, 46.0)

    # worn aprons from every service lane to every garage door
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    box = shapely.box(x0 - 1.0, y0 - 1.0, x1 + 1.0, y1 + 1.0)
    lanes = list(_clipped(cell))
    for b in D.buildings:
        if b["cell"] != cell or b.get("kind") != "roof":
            continue
        poly = b.poly()
        best = None
        for ln in lanes:
            a, g = nearest_points(poly, ln)
            d = a.distance(g)
            if best is None or d < best[0]:
                best = (d, a, g)
        if best and 1.2 < best[0] < 16.0:
            _apron(m, (best[2].x, best[2].y), (best[1].x, best[1].y),
                   APRON_W + rng(b["id"], "ap").uniform(-0.4, 0.6),
                   box=shapely.box(x0 - 1.0, y0 - 1.0, x1 + 1.0, y1 + 1.0))


def place(cell):
    if cell != "c58_-13":
        return
    g = ground
    # bench on the paved strip by the hypermarket's west facade
    yield "furniture/bench_iron", 9925.5, -4095.5, g(9925.5, -4095.5) + 0.13, 316.0, 1.0
    # street furniture of the ATM / recycling corner
    yield "furniture/bin_steel", 9924.2, -4093.2, g(9924.2, -4093.2) + 0.13, 200.0, 1.0
    yield "furniture/trashbag", 9920.9, -4090.7, g(9920.9, -4090.7) + 0.13, 150.0, 1.0