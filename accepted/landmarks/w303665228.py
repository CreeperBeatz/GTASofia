"""Къщата с ягодите - Strawberry House, San Stefano 6 (Sofia, Centre).

A 1940s aristocratic villa (two floors, eaves 6.2 m) of the eclectic style:
sun-faded ochre plaster over a grey granite plinth, a rounded east bay that
carries the entrance, an octagonal corner turret at the SE with an open loggia
and a verdigris copper dome, a semicircular stone balcony over a columned
portico, a triangular pediment on the NE roofline, tall windows with grey
surrounds, dark charcoal tile hip roofs over the wing and the draped villa
roof, and a granite terrace with star-panel balustrade and steps on both sides.

Params: wall_color, accent (trim colour), roof_color."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon as SPoly
from shapely.ops import unary_union
from ks import Wall, Opening, ground, rng
from ks.mesh import Mesh, earcut
from parts.windows import window
from parts.roofs import pitched_roof
from arch.utility import _Shim

WALL = "#cfba82"          # sun-faded ochre plaster
PATCH = "#e4d5ae"         # peeled plaster, lighter
PATCH2 = "#b4ae9d"        # peeled plaster, grey stone under
STONE = "#8f8e89"         # grey granite: plinth, terrace, balustrade
STONE_D = "#75746e"
TRIM = "#c8c4b8"          # light stone surrounds, cornices
ROOF = "#474c4b"          # dark charcoal tile roof, as in the photo
DOME = "#5e7a70"          # verdigris copper dome, weathered and muted

# roof constants
OVH = 0.45                # eave overhang
BASE = 0.42               # eave height of the draped villa roof above z1
SLOPE = 0.45              # draped roof slope (tan), ~24 deg like the wing
WING_PITCH = 24           # degrees, the long wing's hip roof
WING_CUT = 0.35           # wing roof cut back from the R9-R14 line
VILL_STEP = 0.7           # drape grid step, m


def _col(m, x, y, z0, z1, rad, sides=10, color=STONE):
    m.revolve("flat", [(rad * 1.3, 0), (rad * 1.3, .14), (rad, .34), (rad, z1 - z0 - .30),
                       (rad * 1.35, z1 - z0 - .16), (rad * 1.35, z1 - z0)],
              (x, y, z0), sides=sides, color=color)


class _RShim:
    """What parts.roofs.pitched_roof wants from a building."""
    def __init__(s, ring, rc):
        s.ring, s.holes, s.roof_colour = ring, [], rc
        s.area = 0.0; s.box = [17.7, 16.0]
    def poly(s):
        return SPoly(_RShim._ccw(s.ring))
    @staticmethod
    def _ccw(r):
        a = np.asarray(r, float)
        x, y = a[:, 0], a[:, 1]
        if 0.5 * np.dot(x, np.roll(y, -1)) - 0.5 * np.dot(y, np.roll(x, -1)) < 0:
            return r[::-1]
        return r


def _oq(m, mat, a, b, c, d, color):
    """Quad, winding fixed so its normal points away from the quad's centre."""
    P = np.array([a, b, c, d], float)
    n = np.cross(P[1] - P[0], P[2] - P[0])
    if np.dot(n, P[0] - P.mean(axis=0)) < 0:
        m.quad(mat, a, d, c, b, color)
    else:
        m.quad(mat, a, b, c, d, color)


def _drape_grid(m, mat, g, color):
    """Fill a shapely polygon with a quad grid and lift it by a per-vertex
    function z = f(xs, ys) - the ks drape() pattern, with our own height fn."""
    x0, y0, x1, y1 = g.bounds
    xs = np.arange(x0, x1 + VILL_STEP, VILL_STEP)
    ys = np.arange(y0, y1 + VILL_STEP, VILL_STEP)
    XX, YY = np.meshgrid(xs, ys)
    pts = np.column_stack([XX.ravel(), YY.ravel()])
    v = earcut.triangulate_float64(pts, np.array([len(pts)], dtype=np.uint32))
    if not len(v):
        return
    tris = pts[v].reshape(-1, 3, 2)
    keep = np.array([shapely.covers(g, SPoly(t)) for t in tris])
    tris = tris[keep]
    if not len(tris):
        return
    z = np.asarray([f(t[:, 0], t[:, 1]) for t in tris]).reshape(-1)
    p = np.column_stack([tris.reshape(-1, 2), z])
    s = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 2] < 0
    p[s] = p[s][:, ::-1]
    m.tri(mat, p.reshape(-1, 3), p.reshape(-1, 3)[:, :2], color)


def _disc(m, w, u, v, rad, n, color, seg=12):
    """Full disc (fan of triangles) on wall w at (u, v), n metres out."""
    c = w.at(u, v, n)
    pts = [w.at(u + rad * math.cos(2 * math.pi * k / seg),
                v + rad * math.sin(2 * math.pi * k / seg), n) for k in range(seg)]
    for k in range(seg):
        m.tri("flat", [tuple(c), tuple(pts[k]), tuple(pts[(k + 1) % seg])], color=color)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    holes = [[tuple(p[:2]) for p in h] for h in (b.holes or [])]
    z0, zg, z1 = b.z0, b.zg, b.z1
    H = z1 - z0
    wc = P.get("wall_color") or WALL
    tc = P.get("accent") or TRIM
    rc = P.get("roof_color") or ROOF
    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        return m

    PORCH = set(range(0, 6))               # rounded east bay with the entrance
    PED = 6                                # wall carrying the pediment
    wins = (13, 14, 12, 7, 9, 11, 6, 10)   # facades with a regular window grid

    # ------------------------------------------------------------ walls
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
        if w.L < 1.0:
            m.wall("plaster" if lod == 0 else "flat", w, color=wc)
            continue
        ops = []
        if i == 3:                                            # entrance door in the bay
            ops.append(Opening(w.L / 2 - .95, zg - z0 + .02, 1.9, 2.62, .18))
        elif i in (2, 4) and lod == 0:                        # tall windows above the porch
            ops.append(Opening(w.L / 2 - .55, zg - z0 + 3.45, 1.1, 1.8, .18))
        elif i in wins:
            n = max(1, round(w.L / 3.6))
            for k in range(n):
                cu = (k + .5) * w.L / n
                ops.append(Opening(cu - .6, zg - z0 + .85, 1.2, 1.95, .18))
                ops.append(Opening(cu - .6, zg - z0 + 3.45, 1.2, 1.8, .18))
        m.wall("plaster" if lod == 0 else "flat", w, ops, wc)

        if lod == 0:
            if i in wins:
                n = max(1, round(w.L / 3.6))
                for k in range(n):
                    cu = (k + .5) * w.L / n
                    window(m, w, cu, zg - z0 + .85, 1.2, 1.95, 0, "white", r)
                    window(m, w, cu, zg - z0 + 3.45, 1.2, 1.8, 0, "white", r)
            if i == 3:                                            # door + fanlight
                cu = w.L / 2
                m.wall("flat", w.sub(cu - .95, cu + .95, zg - z0 + .02, zg - z0 + 2.64, n=.02),
                       color="#4a3b30")
                for sgn in (-1, 1):                               # door jamb trim
                    m.wall("flat", w.sub(cu + sgn * .95 - .07, cu + sgn * .95 + .07,
                                         zg - z0, zg - z0 + 3.3, n=.05), color=tc)
                m.wall("flat", w.sub(cu - 1.02, cu + 1.02, zg - z0 + 3.14, zg - z0 + 3.3, n=.05),
                       color=tc)
            # plinth band
            m.wall("flat", w.sub(0, w.L, 0, zg - z0 + .55, n=.04), color=STONE)
            # cornice under the eaves
            m.wall("flat", w.sub(0, w.L, H - .35, H, n=.07), color=tc)
            if i == 14:                                           # west gable end: coping
                m.wall("flat", w.sub(0, w.L, H, H + .22, n=.02), color=STONE)
            if i in (12, 13, 7, 9, 10, 11):                       # rustication on the wing
                for k in range(1, int((zg - z0) / .55)):
                    zz = k * .55
                    m.wall("flat", w.sub(0, w.L, zz, zz + .04, n=.045), color=STONE_D)
            if i in (6, 8) and lod == 0:                          # string course, villa
                m.wall("flat", w.sub(0, w.L, zg - z0 + 3.0, zg - z0 + 3.18, n=.06), color=tc)
            # peeling plaster patches
            if i in (8, 9, 11, 13, 14) and w.L > 3:
                k = 0
                while k < 2:
                    cu = r.uniform(.15, .85) * w.L
                    ww = r.uniform(.5, 1.3)
                    zz0 = r.uniform(zg - z0 + .7, H - 1.6)
                    hh = r.uniform(.4, .9)
                    col = PATCH if r.random() < .6 else PATCH2
                    m.wall("plaster" if lod == 0 else "flat", w.sub(cu - ww / 2, cu + ww / 2,
                                                                    zz0, zz0 + hh, n=.015), color=col)
                    k += 1

    # ------------------------------------------------------------ glazing
    if lod >= 1:
        for i in range(len(ring)):
            w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
            if w.L < 1.2 or (i not in wins and i not in (2, 4)):
                continue
            if i in (2, 4):
                window(m, w, w.L / 2, zg - z0 + 3.45, 1.1, 1.8, lod, "white", r)
            else:
                n = max(1, round(w.L / 3.6))
                for k in range(n):
                    cu = (k + .5) * w.L / n
                    window(m, w, cu, zg - z0 + .85, 1.2, 1.95, lod, "white", r)
                    window(m, w, cu, zg - z0 + 3.45, 1.2, 1.8, lod, "white", r)

    # ------------------------------------------------------------ roofs
    # wing: proper hip roof from the shared parts machinery, cut back from
    # the R9-R14 line so the villa's own drape owns the corner
    d = np.array([ring[9][0] - ring[14][0], ring[9][1] - ring[14][1]])
    d = d / np.linalg.norm(d)
    perp = np.array([-d[1], -d[0]])
    cen = np.array([4172.0, 2001.0])
    if np.dot(perp, cen - np.array(ring[14])) > 0:
        perp = -perp
    sh = perp * WING_CUT
    R9w = (ring[9][0] + sh[0], ring[9][1] + sh[1])
    R14w = (ring[14][0] + sh[0], ring[14][1] + sh[1])
    cut_a = (R9w[0], R9w[1])
    cd = np.array([R14w[0] - R9w[0], R14w[1] - R9w[1]]); cd = cd / np.linalg.norm(cd)
    cut_n = (-cd[1], cd[0])                            # unit normal, points east (villa side)
    wing = [R9w, ring[11], ring[12], ring[13], R14w]
    pitched_roof(m, _RShim(wing, rc), z1, lod, r, "hip", WING_PITCH, OVH, rc,
                 dormers=False, chimneys=False)

    # villa: draped hip roof - z = z1 + BASE + SLOPE * max(0, min distance to
    # the four eave sides), clipped at the wing cut. The max(0,.) clamp keeps
    # the corner near the turret and the pediment wall at eave level.
    R = ring
    villa = SPoly(R[0:9] + [R[14]])
    u = np.array([R[14][0] - R[9][0], R[14][1] - R[9][1]]); u = u / np.linalg.norm(u)
    Ex, Ey = cut_n[0] * 40.0, cut_n[1] * 40.0          # cut_n points east, villa side
    clip = SPoly([(R9w[0] - 3 * u[0], R9w[1] - 3 * u[1]),
                  (R14w[0] + 3 * u[0], R14w[1] + 3 * u[1]),
                  (R14w[0] + 3 * u[0] + Ex, R14w[1] + 3 * u[1] + Ey),
                  (R9w[0] - 3 * u[0] + Ex, R9w[1] - 3 * u[1] + Ey)])
    villa = villa.buffer(OVH, join_style=2).intersection(clip)
    E_lines = []
    for a, bb in [(R[1], R[2]), (R[2], R[3]), (R[3], R[4]), (R[4], R[5]),
                  (R[5], R[6]), (R[6], R[7]),          # east arc
                  (R[14], R[0]), (R[0], R[1]),         # south
                  (R[7], R[8]), (R[8], R[9])]:         # north
        ax, ay = a; bx, by = bb
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        E_lines.append(((ax, ay), (dx / L, dy / L), (-dy / L, dx / L)))

    def zf(xs, ys):
        xs = np.asarray(xs, float); ys = np.asarray(ys, float)
        ds = []
        for (ax, ay), (dx, dy), (nx, ny) in E_lines:
            ds.append((xs - ax) * nx + (ys - ay) * ny)
        ds.append((xs - cut_a[0]) * cut_n[0] + (ys - cut_a[1]) * cut_n[1])
        return z1 + BASE + SLOPE * np.maximum(0.0, np.min(ds, axis=0))

    if lod == 0:
        _drape_grid(m, "roof_tile", villa, rc)
    else:
        m.shape("flat", villa, zf, rc)

    # eave fascia: vertical strips from z1 up to the roof surface along the
    # whole boundary. At the wing cut the strip sits 4 cm towards the villa so
    # it is not coplanar with the wing roof's own fascia on the cut line.
    def _cutdist(p):
        return abs((p[0] - R9w[0]) * cut_n[0] + (p[1] - R9w[1]) * cut_n[1])
    if lod >= 1:
        bnd = list(villa.exterior.coords)
        for k in range(len(bnd) - 1):
            a, bb = bnd[k], bnd[k + 1]
            off = .04 if (_cutdist(a) < .3 and _cutdist(bb) < .3) else 0.0
            ox, oy = cut_n[0] * off, cut_n[1] * off
            za, zb = float(zf([a[0]], [a[1]])[0]), float(zf([bb[0]], [bb[1]])[0])
            m.quad("flat", (a[0] + ox, a[1] + oy, z1), (bb[0] + ox, bb[1] + oy, z1),
                   (bb[0] + ox, bb[1] + oy, zb), (a[0] + ox, a[1] + oy, za), color=STONE_D)
        # gutter: a round tube hugging the eave line, skipped at the cut (valley)
        gut = []
        for k in range(len(bnd) - 1):
            a, bb = bnd[k], bnd[k + 1]
            if _cutdist(a) < .3 or _cutdist(bb) < .3:
                continue
            gut.append((a[0], a[1], z1 + .12))
        if len(gut) > 2:
            m.tube("roof_metal", gut, .09, sides=6, color=STONE_D)

    # ------------------------------------------------------------ pediment on wall 6
    w = Wall(ring[PED], ring[PED + 1], z0, z1)
    if w.L > 1.2:
        apex = 2.9
        A0 = tuple(w.at(0, H, .06)); B0 = tuple(w.at(w.L, H, .06))
        C0 = tuple(w.at(w.L / 2, H + apex, .06))
        A1 = tuple(w.at(0, H, -.12)); B1 = tuple(w.at(w.L, H, -.12))
        C1 = tuple(w.at(w.L / 2, H + apex, -.12))
        mat = "plaster" if lod == 0 else "flat"
        m.tri(mat, [A0, B0, C0], color=wc)              # front face
        m.tri(mat, [B1, A1, C1], color=wc)              # back face
        _oq(m, "flat", A0, B0, B1, A1, tc)              # base band
        _oq(m, "flat", C0, A0, A1, C1, tc)              # left raking cornice
        _oq(m, "flat", B0, C0, C1, B1, tc)              # right raking cornice
        if lod == 0:
            cu = w.L / 2
            _disc(m, w, cu, H + 1.15, .36, .085, tc)        # oculus trim
            _disc(m, w, cu, H + 1.15, .27, .11, "#3a352e")  # oculus glass

    # ------------------------------------------------------------ porch (east bay)
    cx, cy = 4185.1, 1996.9
    zt = z1 + 1.0                                     # drum top
    m.revolve("flat", [(2.62, z1), (2.62, z1 + .18), (2.35, z1 + .30), (2.35, zt)],
              (cx, cy, 0), sides=8, color=wc)
    m.revolve("roof_metal", [(2.55, zt), (2.55, zt + .16), (1.9, zt + .55), (1.15, zt + 1.05),
                             (.5, zt + 1.45), (.12, zt + 1.72), (0, zt + 1.78)],
              (cx, cy, 0), sides=8, color=DOME)
    # loggia openings in the drum (dark recesses)
    for k in range(8):
        ang = (k + .5) * math.pi / 4
        px, py = cx + 2.36 * math.cos(ang), cy + 2.36 * math.sin(ang)
        nx, ny = math.cos(ang), math.sin(ang)
        tx, ty = -ny, nx
        q = [(px + tx * .55 - nx * .02, py + ty * .55 - ny * .02, z1 + .5),
             (px - tx * .55 - nx * .02, py - ty * .55 - ny * .02, z1 + .5),
             (px - tx * .55 - nx * .02, py - ty * .55 - ny * .02, zt - .25),
             (px + tx * .55 - nx * .02, py + ty * .55 - ny * .02, zt - .25)]
        m.quad("flat", q[0], q[1], q[2], q[3], color="#3a352e")
        _col(m, px, py, z1 + .30, zt - .25, .13, sides=8, color=tc)

    # semicircular balcony + steps over the bay
    bal_c = (4185.6, 1998.6)
    zb = zg + 3.3
    m.revolve("flat", [(2.9, zb - .35), (2.9, zb), (2.55, zb), (2.55, zb - .35)],
              (bal_c[0], bal_c[1], 0), sides=14, color=STONE)
    m.revolve("flat", [(2.9, zb), (2.9, zb + .95), (2.78, zb + .95), (2.78, zb)],
              (bal_c[0], bal_c[1], 0), sides=14, color=STONE)
    for k in range(6):                                     # portico columns
        ang = math.radians(-72 + 28.8 * k)
        _col(m, bal_c[0] + 2.7 * math.cos(ang), bal_c[1] + 2.7 * math.sin(ang),
             zg + .1, zb - .35, .15, sides=10, color=STONE)
    for k in range(24):                                # balusters on the rim
        ang = math.pi * (.06 + .88 * k / 23)
        px, py = bal_c[0] + 2.84 * math.cos(ang), bal_c[1] + 2.84 * math.sin(ang)
        _col(m, px, py, zb, zb + .95, .05, sides=6, color=STONE)
    m.revolve("flat", [(2.95, zb + .95), (2.95, zb + 1.07), (2.72, zb + 1.07), (2.72, zb + .95)],
              (bal_c[0], bal_c[1], 0), sides=14, color=tc)
    for k in range(6):                                 # steps down to the terrace
        zz = zg + 3.3 - (k + 1) * .28
        m.prism("flat", [(4187.3 + k * .3, 1997.6), (4188.6 + k * .3, 1997.6),
                         (4188.6 + k * .3, 1999.6), (4187.3 + k * .3, 1999.6)],
                zz, zz + .28, [], color=STONE)

    # ------------------------------------------------------------ terrace + balustrade
    tz = zg + .12
    m.prism("flat", [(4183.6, 1994.6), (4189.9, 1994.6), (4189.9, 2006.2), (4183.6, 2006.2)],
            tz - .25, tz, [], color=STONE)
    # balustrade: posts + rail along the east and south edges
    for (ax, ay), (bx, by) in [((4189.7, 1994.8), (4189.7, 2006.0)), ((4183.8, 1994.8), (4189.7, 1994.8))]:
        L = math.hypot(bx - ax, by - ay)
        n = max(2, round(L / .8))
        for k in range(n + 1):
            t = k / n
            _col(m, ax + (bx - ax) * t, ay + (by - ay) * t, tz, tz + .85, .06, sides=6, color=STONE)
        m.sweep("flat", [(-.08, 0), (-.08, .12), (.08, .12), (.08, 0), (-.08, 0)],
                [(ax, ay), (bx, by)], z=tz + .85, color=tc)
    # star panel on the south terrace wall
    m.prism("flat", [(4185.2, 1994.55), (4186.8, 1994.55), (4186.8, 1994.7), (4185.2, 1994.7)],
            tz - 1.2, tz - .1, [], color=STONE_D)
    return m