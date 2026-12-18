"""Arena 8888 Sofia (бул. Асен Йорданов 1): a big single-hall sports/arena block, 2000s.
Real building (photo cityphotos/w225073102_5.jpg): long light-grey panelled volume, the SW front
is one huge leaning glass curtain wall (top overhangs ~3 m) under a grey fascia band that carries
the blue "Арена 8888" name; at the base a row of concrete columns, a terrace with railings and a
recessed glass entrance; the west end is blank panel with a rust-brown louvered band; flat roof.
Geometry from the OSM outline (124 x 108 m, 14.9 m high).
"""
import math
import shapely
from ks import Wall
from shapely.geometry import Point

CLAD = "#a29c94"          # warm brown-grey panel cladding (photo)
CLAD_D = "#918b84"
SEAM = "#a59f97"
FASCIA = "#b0aaa2"
HALL = "#b6b9bb"          # silver ribbed metal of the upper hall volume
HALL_RIB = "#a3a6a8"
HALL_ROOF = "#adb0b2"
BAND = "#c9cdd1"          # light aluminium shading bands on the glass
GLASS = "#6f95ad"         # sky-reflective blue-grey glass
GLASS_D = "#57707f"
FRAME = "#57626b"         # mullions
DIAG = "#8b979e"          # faint diagonal bracing
LOBBY = "#3f4447"         # dark recessed lobby glass
CONC = "#b6b2a9"          # terrace, columns
DARK = "#43403c"
ROOF = "#8f8e8a"
LOUVER = "#9c5038"
SIGN_BLUE = "#1c57a8"

GLASS_EDGES = [3, 8, 9, 10, 11, 12]     # the leaning glass front, SW chain
PODIUM = 0.45       # dark base kerb top above zg
GB, GT = 3.6, 12.6  # glass bottom / top above zg (lobby recess below GB)
OVER = 4.0          # top overhang of the leaning glass, m
INSET = 0.8         # bottom recess of the glass, m
RECESS = 2.4        # lobby glass recess behind the wall line, m
TERR = 1.25         # terrace top above zg
COL_H = 3.9         # entrance column top above zg

GLYPHS = {
    "А": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "Р": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Е": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "Н": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
}


def _name_sign(m, w, text, px, color):
    """Blue pixel-letter name on the fascia band."""
    adv = 5.9 * px
    total = sum(4.0 * px if c == " " else adv for c in text)
    u = (w.L - total) * .82                              # photo: logo sits right of centre
    v0 = .5
    for ch in text:
        if ch == " ":
            u += 4.0 * px
            continue
        for r, row in enumerate(GLYPHS[ch]):
            for c, bit in enumerate(row):
                if bit == "1":
                    m.panel("flat", w, u + c * px, v0 + (6 - r) * px, px * .92, px * .92, .07, color)
        u += adv


def _glass_front(m, w, zg, z0, z1, sign=None):
    """Leaning banded glass wall over a dark recessed lobby, fascia above, kerb below."""
    vb, vt = (zg + GB) - z0, (zg + GT) - z0
    # dark kerb at the wall line, recessed lobby glass behind the columns
    m.wall("concrete", Wall(w.p, w.q, z0, zg + PODIUM), color=DARK)
    lw = Wall(w.p - w.n * RECESS, w.q - w.n * RECESS, z0, z1)
    m.wall("glass", lw, color=LOBBY)
    if w.L > 6:
        for j in range(1, int(w.L / 1.5)):               # lobby door/stile mullions
            m.panel("metal_dark", lw, j * 1.5 - .04, 0, .08, (zg + 2.8) - z0, .05, FRAME)
    # leaning glass
    m.quad("glass_curtain", w.at(0, vb, -INSET), w.at(w.L, vb, -INSET),
           w.at(w.L, vt, OVER), w.at(0, vt, OVER), color=GLASS)
    hv = vt - vb

    def surf(u, t, off=.06):
        """point on the leaning glass plane: t 0..1 bottom..top, off outward of glass"""
        return w.at(u, vb + t * hv, -INSET + t * (OVER + INSET) + off)
    v = 0.0
    while v < hv - .45:                                  # light horizontal shading bands
        t0, t1 = v / hv, (v + .38) / hv
        m.quad("metal", surf(0, t0, .05), surf(w.L, t0, .05),
               surf(w.L, t1, .05), surf(0, t1, .05), color=BAND)
        v += 1.05
    n = max(2, round(w.L / 2.6))
    for k in range(1, n):                                # vertical mullions following the lean
        u = k * w.L / n
        m.quad("metal_dark", surf(u, 0), surf(u + .11, 0), surf(u + .11, 1), surf(u, 1), color=FRAME)
    for sgn in (1, -1):                                   # faint diagonal bracing (photo)
        d = 9.0
        a = -d + 1.5
        while a < w.L + d:
            cs = sorted(t for t in (-a / (sgn * d), (w.L - a) / (sgn * d)) if 0 <= t <= 1)
            if len(cs) == 2 and cs[1] - cs[0] > .03:
                t1, t2 = cs
                u1, u2 = a + sgn * t1 * d, a + sgn * t2 * d
                m.quad("metal_dark", surf(u1, t1, .1), surf(u1 + .05, t1, .1),
                       surf(u2 + .05, t2, .1), surf(u2, t2, .1), color=DIAG)
            a += 3.0
    # fascia band at the overhang line
    fw = Wall(w.p + w.n * OVER, w.q + w.n * OVER, zg + GT, z1)
    m.wall("concrete_panel", fw, color=FASCIA)
    # end closures where the overhang meets the neighbours
    m.tri("concrete_panel", [w.at(0, vt, OVER), w.at(0, vt, 0), w.at(0, (zg + GT) - z0, 0)], color=CLAD_D)
    m.tri("concrete_panel", [w.at(w.L, vt, 0), w.at(w.L, vt, OVER), w.at(w.L, (zg + GT) - z0, 0)], color=CLAD_D)
    if sign:
        _name_sign(m, fw, sign, .15, SIGN_BLUE)
    return fw


def _hall(m, ring, z1):
    """The taller sports-hall volume rising above the entrance block, silver ribbed
    metal, roof falling from NE to SW (photo cityphotos/w225073102_5.jpg)."""
    poly = shapely.Polygon(ring)
    p9, p12 = shapely.Point(ring[9]), shapely.Point(ring[12])
    dx, dy = p12.x - p9.x, p12.y - p9.y
    L = math.hypot(dx, dy)
    dx, dy = dx / L, dy / L
    ox, oy = -dy, dx                                     # normal of the glass front line
    cen = poly.centroid
    if (cen.x - p9.x) * ox + (cen.y - p9.y) * oy > 0:
        ox, oy = -ox, -oy                                # point outward (SW)
    hall = poly.buffer(-4.0).intersection(shapely.Polygon([
        (p9.x - ox * 16, p9.y - oy * 16), (p12.x - ox * 16, p12.y - oy * 16),
        (p12.x - ox * 16 - ox * 500, p12.y - oy * 16 - oy * 500),
        (p9.x - ox * 16 - ox * 500, p9.y - oy * 16 - oy * 500)]))
    if hall.is_empty:
        return
    if hall.geom_type != "Polygon":
        hall = max(hall.geoms, key=lambda g: g.area)
    pts = list(hall.exterior.coords)[:-1]
    n = len(pts)
    proj = [p[0] * -ox + p[1] * -oy for p in pts]        # depth behind the glass front
    pmin, pmax = min(proj), max(proj)
    zs = [z1 + 3.0 + (2.8 * (t - pmin) / (pmax - pmin) if pmax > pmin else 2.8) for t in proj]
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        zp, zq = zs[i], zs[(i + 1) % n]
        ex, ey = q[0] - p[0], q[1] - p[1]
        el = math.hypot(ex, ey)
        if el < .3:
            continue
        ex, ey = ex / el, ey / el
        nx, ny = ey, -ex                                 # outward normal of the hall wall
        if (q[0] + p[0]) / 2 * nx + (q[1] + p[1]) / 2 * ny < hall.centroid.x * nx + hall.centroid.y * ny:
            nx, ny = -nx, -ny
        m.quad("flat", (p[0], p[1], z1 - .25), (q[0], q[1], z1 - .25),
               (q[0], q[1], zq), (p[0], p[1], zp), color=HALL)
        m.quad("metal_dark",                              # dark recess band at the hall base
               (p[0] + nx * .06, p[1] + ny * .06, z1 + .15), (q[0] + nx * .06, q[1] + ny * .06, z1 + .15),
               (q[0] + nx * .06, q[1] + ny * .06, z1 + 1.05), (p[0] + nx * .06, p[1] + ny * .06, z1 + 1.05),
               color=LOBBY)
        for j in range(1, int(el / 2.2)):                 # standing-seam ribs
            u = j * 2.2
            m.quad("flat", (p[0] + ex * u + nx * .12, p[1] + ey * u + ny * .12, z1 - .2),
                   (p[0] + ex * (u + .08) + nx * .12, p[1] + ey * (u + .08) + ny * .12, z1 - .2),
                   (p[0] + ex * (u + .08) + nx * .12, p[1] + ey * (u + .08) + ny * .12, min(zp, zq) - .15),
                   (p[0] + ex * u + nx * .12, p[1] + ey * u + ny * .12, min(zp, zq) - .15), color=HALL_RIB)
    cx, cy = hall.centroid.x, hall.centroid.y
    cp = cx * -ox + cy * -oy
    cz = z1 + 3.0 + (2.8 * (cp - pmin) / (pmax - pmin) if pmax > pmin else 2.8)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        m.tri("flat", [(q[0], q[1], zs[(i + 1) % n]), (p[0], p[1], zs[i]), (cx, cy, cz)], color=HALL_ROOF)


def build(b, m, lod, r, P):
    ring = b.ring
    z0, zg, z1 = b.z0, b.zg, b.z1
    if lod == 2:
        m.prism("flat", ring, z0, z1, color=CLAD)
        return
    glass_walls = {}
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
        if w.L < .3:
            continue
        if i in GLASS_EDGES:
            glass_walls[i] = w
            _glass_front(m, w, zg, z0, z1, sign="АРЕНА 8888" if i == 10 and lod == 0 else None)
            continue
        # plain panelled wall: cladding + panel seams + a few tone-varied panels
        m.wall("concrete_panel" if lod == 0 else "flat", w, color=CLAD)
        if lod == 0:
            k = max(1, int(w.L / 1.8))
            for j in range(1, k):
                m.panel("flat", w, j * w.L / k - .04, 0, .08, w.H, .05, SEAM)
            v = (zg - z0) + 2.9
            while v < w.H - .6:                          # horizontal panel joints
                m.panel("flat", w, 0, v, w.L, .07, .05, SEAM)
                v += 2.9
            for _ in range(r.randint(1, 2)):             # sun-faded tone patches
                pu = r.uniform(.5, max(.6, w.L - 3.5))
                m.panel("flat", w, pu, r.uniform((zg - z0) - 4, w.H - 3.2),
                        r.uniform(1.8, 3.4), r.uniform(1.4, 2.8), .05,
                        CLAD_D if r.random() < .5 else "#aaa49b")
    # rust louver band on the west end (photo: reddish slats)
    w5 = Wall(ring[5], ring[6], z0, z1)
    if lod == 0 and w5.L > 4:
        for j in range(8):
            m.panel("flat", w5, w5.L * .15, (zg + 6.2) - z0 + j * .34, w5.L * .7, .16, .12, LOUVER)
    if lod == 0:                                           # corner posts closing the glass seams
        for i in list(range(8, 14)):
            x, y = ring[i]
            m.box("metal_dark", (x, y, (z0 + zg + GT) / 2), (.34, .34, zg + GT - z0),
                  Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1).angle, FRAME)
    # columns + terrace along the glass front
    if lod == 0:
        for i in GLASS_EDGES:
            w = glass_walls[i]
            if w.L < 3:
                continue
            k = max(1, round(w.L / 3.4))
            for j in range(k + 1):
                u = min(max(j * w.L / k, .3), w.L - .3)
                top = zg + COL_H
                m.box("concrete", (w.at(u, 0, 1.7)[0], w.at(u, 0, 1.7)[1], (z0 + top) / 2),
                      (.42, .55, top - z0), rot=w.angle, color=CONC)
            m.block("concrete", w, 0, (zg + TERR) - z0, w.L, .22, -1.0, 2.3, CONC)   # terrace slab
            rail = []
            for j in range(k * 2 + 1):
                u = j * w.L / (k * 2)
                rail.append(w.at(u, (zg + TERR) - z0 + 1.05, 2.2))
                if j % 2 == 0:
                    m.tube("metal", [w.at(u, (zg + TERR) - z0 + .2, 2.2), w.at(u, (zg + TERR) - z0 + 1.05, 2.2)], .035, color=FRAME)
            m.tube("metal", rail, .04, color=FRAME)
    # roof: deck, parapet; the taller hall volume above (plant sits on the hall)
    m.polygon("roof_bitumen", ring, z1, color=ROOF)
    if lod in (0, 1):
        _hall(m, ring, z1)
    if lod == 0:
        for i in range(len(ring)):
            w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
            if w.L < .3:
                continue
            m.sweep("concrete", [(-.18, 0.), (-.18, .55)], [w.p, w.q], z1, color=CLAD_D)
    return