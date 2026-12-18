"""Ректорат на Софийски университет „Св. Климент Охридски“ (бул. Цар Освободител 15).

A neo-baroque horseshoe: a five-storey cream plaster block with three courtyard
holes, taller gabled wings at the two ends of the south-west front, three
square domed pavilions on the corners and a monumental central portal with a
six-column risalit, a giant arch, gold block letters and a turquoise dome.
The south-east end curves around its pavilion with a giant arched window,
paired columns and a curved pediment. Everything roofed in verdigris copper;
the courtyard passage between the wings is glazed.

Visible parts (metres, from the OSM ring and the photos):
  - main block eaves zg+17.9, wings zg+21.9, domes up to ~zg+31;
  - cream plaster #d8d1bf, stone plinth, dark recessed windows 1.5x2.0;
  - verdigris roofs #5f9c8d, domes a shade brighter;
  - portal risalit 18 m wide, 1.4 m proud, six columns, arch 5 m wide.

Params: none.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from shapely.ops import unary_union
from ks import Wall, Opening, ground

# ---- colours (muted, sun-faded; verdigris only on roofs)
PLASTER = "#e3dbc6"       # facade plaster, sun-faded cream
PLASTER2 = "#d8d0bc"      # a patchier tone for some bays
STONE = "#c9c1ae"         # sills, lintels, string courses
PLINTH = "#aca494"        # ground storey
BALU = "#ddd6c4"          # balustrade, a touch whiter than the wall
GLASS = "#39424a"         # dark recessed glass
GLASS2 = "#47525a"
COPPER = "#5f9c8d"        # verdigris roof
COPPER2 = "#548d7e"
DOME = "#66b3a4"          # turquoise domes
GOLD = "#c8a13a"
DARK = "#2b3036"          # doors, shadow gaps
COL = "#d3ccba"           # columns, slightly lighter than plaster

ZE_O = 17.9               # main block eaves above zg
ZW_O = 21.9               # wing / pavilion eaves above zg
LEV = 6
PORTAL_W = 18.0           # risalit width
PORTAL_U = None           # set in build (centre u of the front edge)
ARCH_W = 5.0              # giant arch width (portal and curved end)

# ---------------------------------------------------------------- block letters
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Л": [(0, 6, 5, 7), (0, 0, 1, 6), (4, 0, 5, 6)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3.2, 4.5, 4.2), (1, 0, 5, 1)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4)],
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
    "У": [(0, 6.2, 1.1, 7), [(0, 6.2), (1.1, 7), (4.6, 1.6), (3.5, 1.6)], (3.9, 0, 4.9, 7)],
    "Й": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)],
          (1.4, 6.5, 2.2, 7), (2.8, 6.5, 3.6, 7)],
    "Ф": [(2.1, 0, 2.9, 7), (0.5, 4.8, 4.5, 5.8), (0.5, 1.2, 4.5, 2.2), (0.5, 2.2, 1.3, 4.8), (3.7, 2.2, 4.5, 4.8)],
    "Х": [(0, 0, 1.1, 7), [(0, 0), (1.1, 0), (5, 7), (3.9, 7)], [(3.9, 0), (5, 0), (1.1, 7), (0, 7)]],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (2, 7), (3, 2.5), (2, 2.5)],
          [(3, 7), (4, 7), (3, 2.5), (2, 2.5)]],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    """Closed solid prism of a CCW (u,v) polygon extruded n0..n1 out of the wall."""
    out = [w.at(a, b, n1) for a, b in q]
    inn = [w.at(a, b, n0) for a, b in q]
    n = len(q)
    for i in range(1, n - 1):
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
    for i in range(1, n - 1):
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        du, dv = dv / L, -du / L
        des = np.array([w.d[0] * du, w.d[1] * du, dv])
        nrm = np.cross(bo - ao, bi - ao)
        m.quad(mat, *(ao, bo, bi, ai) if nrm @ des > 0 else (ai, bi, bo, ao), color)


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.10):
    """Block Cyrillic letters as SOLID prisms standing out of a wall."""
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                q = st if isinstance(st, list) else [(st[0], st[1]), (st[2], st[1]), (st[2], st[3]), (st[0], st[3])]
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                _prism(m, mat, w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


# ---------------------------------------------------------------- pieces
def arch_openings(uc, v0, vs, rw):
    """Rectangular Opening list that cuts a rectangle plus a semicircular top
    (stepped in four bands, the steps hide under the applied arch band)."""
    op = [Opening(uc - rw, v0, 2 * rw, vs - v0, depth=0.0)]
    nb = 4
    for k in range(nb):
        a0, a1 = math.pi * k / nb, math.pi * (k + 1) / nb
        hw = rw * math.cos(a0)
        vv = vs + rw * math.sin(a0)
        hh = rw * (math.sin(a1) - math.sin(a0))
        op.append(Opening(uc - hw, vv, 2 * hw, hh + .02, depth=0.0))
    return op


def arch_fill(m, w, uc, v0, vs, rw, n=-0.22, color=GLASS, nb=12):
    """Recessed arched glazing for an opening already cut by arch_openings."""
    m.panel("glass", w, uc - rw, v0, 2 * rw, vs - v0, n, color)
    c = w.at(uc, vs, n)
    for k in range(nb):
        a0, a1 = math.pi * k / nb, math.pi * (k + 1) / nb
        p0 = w.at(uc + rw * math.cos(a0), vs + rw * math.sin(a0), n)
        p1 = w.at(uc + rw * math.cos(a1), vs + rw * math.sin(a1), n)
        m.tri("glass", np.array([c, p0, p1]), None, color)


def arch_band(m, w, uc, vs, rw, r_out=0.55, n0=0.02, n1=0.34, nb=12, color=STONE, a0=0.0):
    """Proud voussoir band following a semicircle (springing at vs)."""
    for k in range(nb):
        t0, t1 = a0 + math.pi * k / nb, a0 + math.pi * (k + 1) / nb
        q = _quad_ccw([(uc + rw * math.cos(t0), vs + rw * math.sin(t0)),
                       (uc + rw * math.cos(t1), vs + rw * math.sin(t1)),
                       (uc + (rw + r_out) * math.cos(t1), vs + (rw + r_out) * math.sin(t1)),
                       (uc + (rw + r_out) * math.cos(t0), vs + (rw + r_out) * math.sin(t0))])
        _prism(m, "concrete", w, q, n0, n1, color)


def dome(m, x, y, zb, rad=6.2, dh=5.0, sides=12, col=DOME, lod=0, drum=2.4):
    """Turquoise copper dome on a windowed drum with a small finial."""
    if drum > 0:
        # plaster drum, a little narrower than the dome overhang
        prof = [(rad * .84, -drum), (rad * .84, 0.05)]
        m.revolve("plaster", prof, (x, y, zb), sides, PLASTER)
        if lod == 0:
            for k in range(8):
                a = 2 * math.pi * k / 8 + math.pi / 8
                bx, by = x + rad * .84 * math.cos(a), y + rad * .84 * math.sin(a)
                m.box("glass", (bx, by, zb - drum * .45), (1.0, .5, 1.7), math.degrees(a), DARK)
    prof = [(rad, 0.0), (rad, 1.0), (rad * .96, 1.9), (rad * .82, dh * .55),
            (rad * .52, dh * .82), (rad * .2, dh * .97), (0.0, dh)]
    m.revolve("roof_metal", prof, (x, y, zb + drum - .3), sides, col)
    m.tube("metal_dark", [(x, y, zb + drum + dh - .4), (x, y, zb + drum + dh + .9)], [.14, .04], sides=6, color="#4a4f52")


def balustrade(m, w, v, step=1.5):
    """Baluster row with rails standing on the wall line at height v (wall coords)."""
    L = w.L
    if L < 3.0:
        return
    m.block("concrete", w, 0, v, L, .16, 0, .28, BALU)
    m.block("concrete", w, 0, v + .84, L, .18, .02, .34, BALU)
    n = max(2, int(L / step))
    for k in range(1, n):
        u = k * L / n
        m.block("concrete", w, u - .13, v + .16, .26, .68, .03, .24, BALU)


def dormers(m, poly, zfun, step=6.5):
    """A row of small plaster dormers sitting on a pillow roof along its long axis."""
    if poly.is_empty or poly.area < 40:
        return
    r = poly.minimum_rotated_rectangle
    rc = list(r.exterior.coords)
    best, bi = -1.0, 0
    for i in range(4):
        ax, ay = rc[i]
        bx, by = rc[i + 1]
        L = math.hypot(bx - ax, by - ay)
        if L > best:
            best, bi = L, i
    ax, ay = rc[bi]
    bx, by = rc[bi + 1]
    dx, dy = (bx - ax) / best, (by - ay) / best
    rot = math.degrees(math.atan2(dy, dx))
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    k = max(1, int((best - 6) / step))
    for j in range(k):
        t = 3 + (j + .5) * (best - 6) / k
        x, y = cx + (t - best / 2) * dx, cy + (t - best / 2) * dy
        z = float(zfun(x, y))
        if not math.isfinite(z):
            continue
        m.box("plaster", (x, y, z + .1), (1.5, 1.9, 1.5), rot, PLASTER)
        m.box("glass", (x + dx * .76, y + dy * .76, z + .25), (.06, 1.1, .9), rot, DARK)


def windows(m, w, ztop_mass, zg, z0, rr, skip_u=None, lod=0):
    """Regular bay grid: recessed glass, sill, lintel. Returns the bay list."""
    L = w.L
    if L < 2.2:
        return []
    storey = (ztop_mass - zg) / LEV
    v0 = zg - z0
    n = max(1, round(L / 3.4))
    out = []
    for k in range(LEV):
        v = v0 + k * storey + .85
        if v + 2.1 > ztop_mass - z0 - .5:
            break
        for j in range(n):
            u = (j + .5) * L / n
            if skip_u and skip_u(u, L):
                continue
            gc = GLASS if rr.random() < .8 else GLASS2
            out.append((u - .75, v, gc, rr.random() < .3))
    return out


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    ZE, ZW = zg + ZE_O, zg + ZW_O
    ring = [tuple(p[:2]) for p in b.ring]
    holes = [[tuple(p[:2]) for p in h] for h in (b.holes or [])]
    R = shapely.Polygon(ring, holes)
    high_ids = ("w1365383481", "r20297451", "w508176179", "w508176180", "w508176184")
    pav_ids = ("w508176179", "w508176180", "w508176184")
    HIGH = unary_union([shapely.Polygon(p["ring"]) for p in b.parts if p["id"] in high_ids])
    PAV = unary_union([shapely.Polygon(p["ring"]) for p in b.parts if p["id"] in pav_ids])
    LOW = R.difference(HIGH)

    if lod == 2:
        m.prism("flat", ring, z0, ZE, holes, top=False, color=PLASTER)
        return

    # ---- which ring edges belong to the tall mass
    def ztop_at(mid):
        return ZW if HIGH.covers(Point(mid)) else ZE

    # front facade: the long 63 m edge (index found by length)
    front_i = max(range(len(b.edges)), key=lambda i: b.edges[i]["len"])
    fe = b.edges[front_i]
    fp, fq = ring[front_i], ring[(front_i + 1) % len(ring)]
    fw = Wall(fp, fq, z0, ZW if HIGH.covers(Point(((fp[0]+fq[0])/2, (fp[1]+fq[1])/2))) else ZE)
    PORTAL_U = fw.L / 2

    # ---- outer walls
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        e = b.edges[i]
        if e["len"] < .4:
            continue
        zt = ztop_at(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2))
        w = Wall(p, q, z0, zt)
        L = w.L
        op, extra = [], []
        skip = None
        if i == front_i:
            skip = lambda u, L: abs(u - L / 2) < PORTAL_W / 2 + .5
        wins = windows(m, w, zt, zg, z0, r, skip) if lod == 0 else []
        op = []
        for (u, v, gc, shut) in wins:
            op.append(Opening(u, v, 1.5, 2.0, depth=0.0))
        m.wall("plaster", w, op, color=PLASTER)
        for (u, v, gc, shut) in wins:
            m.panel("glass", w, u, v, 1.5, 2.0, -.16, gc)
            m.block("concrete", w, u - .12, v - .22, 1.74, .22, 0, .14, STONE)
            m.block("concrete", w, u - .12, v + 2.0, 1.74, .2, 0, .12, STONE)
        # plinth, cornice
        m.block("concrete", w, 0, 0, L, (zg - z0) + .55, 0, .16, PLINTH)
        m.block("concrete", w, 0, zt - z0 - .55, L, .55, 0, .22, STONE)
        if lod == 0 and L >= 4:
            balustrade(m, w, zt - z0)
    # courtyard walls (face into the holes)
    for h in holes:
        hc = np.array(shapely.Polygon(h).centroid.coords[0])
        for a, bq in zip(h, h[1:] + h[:1]):
            d = (bq[0] - a[0], bq[1] - a[1])
            L = math.hypot(*d)
            if L < .4:
                continue
            nx, ny = d[1] / L, -d[0] / L
            mid = np.array([(a[0] + bq[0]) / 2, (a[1] + bq[1]) / 2])
            if nx * (hc[0] - mid[0]) + ny * (hc[1] - mid[1]) < 0:
                a, bq = bq, a
                nx, ny = -nx, -ny
            w = Wall(a, bq, z0, ZE)
            op = []
            cwins = windows(m, w, ZE, zg, z0, r) if lod == 0 else []
            for (u, v, gc, shut) in cwins:
                op.append(Opening(u, v, 1.3, 1.8, depth=0.0))
            m.wall("plaster", w, op, color=PLASTER2)
            for (u, v, gc, shut) in cwins:
                m.panel("glass", w, u, v, 1.3, 1.8, -.14, gc)
            m.block("concrete", w, 0, 0, L, (zg - z0) + .5, 0, .14, PLINTH)

    # ---- roofs
    shapely.prepare(LOW)
    bd = LOW.boundary

    def z_low(xs, ys):
        d = shapely.distance(bd, shapely.points(xs, ys))
        return ZE + 1.5 * np.minimum(1.0, d / 7.0) ** .8

    m.polygon("roof_metal", list(LOW.exterior.coords)[:-1], z_low, [list(q.coords)[:-1] for q in LOW.interiors], COPPER)
    tent = HIGH.difference(PAV.buffer(.5))
    shapely.prepare(tent)
    tb = tent.boundary
    hw = max(6.0, math.sqrt(tent.area) / 9.0)

    def z_high(xs, ys):
        d = shapely.distance(tb, shapely.points(xs, ys))
        return ZW + 2.6 * np.minimum(1.0, d / hw) ** .9

    for q in ([tent] if tent.geom_type == "Polygon" else tent.geoms):
        if q.geom_type == "Polygon" and q.area > 1:
            m.polygon("roof_metal", list(q.exterior.coords)[:-1], z_high, [list(h.coords)[:-1] for h in q.interiors], COPPER2)
            if lod == 0:
                dormers(m, q, z_high)
    for pid in pav_ids:
        pp = [p for p in b.parts if p["id"] == pid][0]
        pr = [tuple(p[:2]) for p in pp["ring"]]
        c = np.array(shapely.Polygon(pr).centroid.coords[0])
        m.polygon("roof_metal", pr, ZW, color=COPPER2)
        dome(m, c[0], c[1], ZW, rad=6.2, dh=5.0, sides=12 if lod == 0 else 8, lod=lod, drum=2.6)

    # glazed courtyard passage (the glass roof seen from the air)
    if lod == 0 and holes:
        h = max(holes, key=len)
        m.polygon("glass", h, ZW - 1.2, color="#5c6a70")

    # ---- monumental portal on the front edge: a proud risalit with six
    # columns, a giant arch, gold letters and a dome behind
    w = fw
    u0, u1 = PORTAL_U - PORTAL_W / 2, PORTAL_U + PORTAL_W / 2
    gv = ground(*((fp[0] + fq[0]) / 2, (fp[1] + fq[1]) / 2))
    gz = gv - z0
    NP = 1.38                                   # how far the risalit stands proud
    m.block("plaster", w, u0, 0, PORTAL_W, ZE + 1.6 - z0, 0, NP, PLASTER)
    # giant arch applied on the risalit face: dark glass, proud band, doors
    uc, vs, rw = PORTAL_U, gz + 6.4, ARCH_W / 2
    m.panel("glass", w, uc - rw, gz + .2, 2 * rw, vs - gz - .2, NP + .04, GLASS)
    c = w.at(uc, vs, NP + .04)
    for k in range(12):
        a0, a1 = math.pi * k / 12, math.pi * (k + 1) / 12
        p0 = w.at(uc + rw * math.cos(a0), vs + rw * math.sin(a0), NP + .04)
        p1 = w.at(uc + rw * math.cos(a1), vs + rw * math.sin(a1), NP + .04)
        m.tri("glass", np.array([c, p0, p1]), None, GLASS)
    arch_band(m, w, uc, vs, rw, nb=12, color=STONE, n0=NP + .02, n1=NP + .34)
    m.panel("door", w, uc - 1.6, gz + .2, 3.2, 3.6, NP + .06, DARK)
    # six columns standing on the risalit front
    for k in range(6):
        u = u0 + 1.2 + k * (PORTAL_W - 2.4) / 5
        x, y, _z = w.at(u, 0, NP + .62)
        m.tube("concrete", [(x, y, gv + .3), (x, y, gv + 9.6)], [.55, .5], sides=10 if lod == 0 else 6, color=COL)
        m.box("concrete", (x, y, gv + .15), (1.5, 1.5, .3), w.angle, STONE)
        m.box("concrete", (x, y, gv + 9.75), (1.5, 1.5, .35), w.angle, STONE)
    # entablature + gold letters above the columns (two lines that fit the risalit)
    m.block("concrete", w, u0 - .6, gz + 10.0, PORTAL_W + 1.2, 2.6, NP, NP + .5, STONE)
    m.block("plaster", w, u0 - .6, gz + 12.6, PORTAL_W + 1.2, ZE + 1.6 - gz - 12.6, NP, NP + .3, PLASTER)
    hgt = .82
    for txt, vl in (("СОФИЙСКИ УНИВЕРСИТЕТ", gz + 10.35), ("СВ. КЛИМЕНТ ОХРИДСКИ", gz + 11.45)):
        tw = text_width(txt, hgt)
        if lod == 0:
            block_text(m, w, PORTAL_U - tw / 2, vl, txt, hgt, GOLD, NP + .52, depth=.14)
    # steps down to the pavement
    for k in range(8):
        vt = gz - k * .32
        if vt < 0:
            break
        m.block("concrete", w, u0 - 1.5, 0, PORTAL_W + 3.0, vt, NP - (k + 1) * .38, NP - k * .38, STONE)
    # dome over the portal — the dominant one, as in the real aerial photo
    cx, cy = w.at(PORTAL_U, 0, -4.0)[:2]
    dome(m, cx, cy, ZE + 1.6, rad=7.0, dh=5.5, sides=12 if lod == 0 else 8, lod=lod, drum=3.4)

    # ---- curved end: giant arched window with paired columns at the arc mid
    for i, e in enumerate(b.edges):
        if e["len"] < 8 or e["normal"][0] < .9:
            continue
        p, q = ring[i], ring[(i + 1) % len(ring)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if mid[0] < 3860:
            continue
        w = Wall(p, q, z0, ZW)
        uc, vs, rw = w.L / 2, (zg - z0) + 9.0, 2.6
        if lod == 0:
            op = arch_openings(uc, (zg - z0) + 1.0, vs, rw)
            m.wall("plaster", w, op, color=PLASTER)
            arch_fill(m, w, uc, (zg - z0) + 1.0, vs, rw, n=-.2, color=GLASS2)
            arch_band(m, w, uc, vs, rw, nb=12, color=STONE)
        else:
            m.wall("plaster", w, color=PLASTER)
            m.panel("glass", w, uc - rw, (zg - z0) + 1.0, 2 * rw, vs - (zg - z0) - 1.0, .02, GLASS2)
            c = w.at(uc, vs, .02)
            for k in range(8):
                a0, a1 = math.pi * k / 8, math.pi * (k + 1) / 8
                p0 = w.at(uc + rw * math.cos(a0), vs + rw * math.sin(a0), .02)
                p1 = w.at(uc + rw * math.cos(a1), vs + rw * math.sin(a1), .02)
                m.tri("glass", np.array([c, p0, p1]), None, GLASS2)
        for s in (-1, 1):
            for k in range(2):
                u = uc + s * (3.6 + k * 1.5)
                x, y, _z = w.at(u, 0, .7)
                m.tube("concrete", [(x, y, gv + .2), (x, y, gv + 10.5)], [.42, .38], sides=8 if lod == 0 else 6, color=COL)
                m.box("concrete", (x, y, gv + 10.65), (1.2, 1.2, .3), w.angle, STONE)
        m.block("concrete", w, 0, zg + 10.8 - z0, w.L, 1.0, 0, .4, STONE)