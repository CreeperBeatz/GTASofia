"""Света Троица (Holy Trinity), Slatina, Sofia - 1964, Bulgarian Orthodox.

Modelled from the five cityphotos and the real 29-point footprint:
  - west narthex: central 8.8 m bay with a curved (segmental) gable front
    (eaves 7.5 m, peak 9.05 m, brick trim along the curve), rectangular
    portal with half-columns and the Trinity medallion above it; two lower
    side wings (6.5 m) with flat roofs, brick cornices and two open
    semicircular loggias each (ochre soffits, dark windows on the back wall);
    wide semicircular steps on a dark tuff plinth;
  - tall bell tower 4.75 x 4.5 m: shaft to 16.2 m with a tall arched
    stained-glass window (10.6-14.3 m) on the front/back faces, small white
    cross below it, brick cornice, open column lantern with bell, grey dome
    and cross (~21.6 m);
  - nave 14.6 m wide, eaves 9.6 m, tile gable roof with brick rakes, round
    oculi with spoke grilles above a lean-to aisle roof, brick corbel cornice;
  - east end: big central apse (R 3, three arched stained-glass windows,
    two oculi with grilles, tile half-dome) + two side-chapel apses with
    tile cone roofs, brick dentil bands and crosses;
  - free-standing arcaded portico wall along the south side (open arches,
    stone plinth, brick cornice);
  - checkered red/yellow forecourt on the west, paving around the plot;
  - weathered cream plaster, red-brick trim, dark tuff plinth, terracotta
    tiles, dark green-grey metal dome.
Params: wall_color, roof_color, accent."""
import math
import numpy as np
import mapbox_earcut as earcut
from ks import Wall, Opening

# ---- colours (from the photos, muted) ----
WALL = "#ddd3c0"      # weathered cream plaster
OCHRE = "#d2a55e"     # arch soffits
BRICK = "#a8523a"     # red brick trim
STONE = "#514e49"     # dark tuff plinth
FRAME = "#c9a06a"     # sandstone window surrounds
GLASS = "#272e33"
GLASS_S = "#3a4147"
ROOF = "#a2543c"      # terracotta tiles
DOME = "#5c665e"      # dark green-grey metal
DOME_T = "#7c847e"    # tower dome, lighter galvanized
METAL = "#3c4043"
WHITE = "#e6e2d8"
DOOR = "#2c2622"
PAV_A = "#9a7260"     # forecourt checker, muted red
PAV_B = "#bfa87f"     # forecourt checker, muted yellow

# ---- plan anchors (world m) ----
WX = 6185.5           # west facade plane
Y0, Y1 = 795.1, 816.93
YC = (Y0 + Y1) / 2.0
XB = 6203.6           # west block / nave joint
XN = 6214.2           # nave east wall
YS, YN = 798.95, 813.6
CW0, CW1 = YC - 4.4, YC + 4.4      # central bay of the west front
APSE = (6214.0, 806.6, 3.0)
CH_S = (6214.3, 800.8, 2.05)
CH_N = (6214.2, 812.2, 1.9)
TOW = (6185.95, 6190.7, 803.75, 808.25)   # tower starts behind the central-bay front wall
TOW_C = (6188.3, 806.0)

# ---- heights above zg ----
POD, ARC = 1.7, 4.35
GW_E, GW_P = 7.5, 9.05
WB_E, WB_R = 7.45, 9.05
WING_T, WING_C = 4.33, 4.03        # wing roof top / brick cornice bottom
LW, LS = 3.0, 2.45                 # loggia width / springing
PW, PT = 2.2, 2.5                  # portal width / height
NV_E, NV_R = 9.6, 12.6
AISLE = 7.0
TOW_T, LANT = 16.2, 18.85
TOW_WZ = (10.6, 14.3)          # tower window rect bottom / springing


def _circ(cy, cz, R, a0, a1, n):
    return [(cy + R * math.cos(a), cz + R * math.sin(a)) for a in np.linspace(a0, a1, n)]


def _gable_arc(c0, c1, ze, zp, n=15):
    half, rise = (c1 - c0) / 2.0, zp - ze
    R = (half * half + rise * rise) / (2 * rise)
    cz = zp - R
    a0 = math.atan2(ze - cz, c0 - (c0 + c1) / 2.0)
    return _circ((c0 + c1) / 2.0, cz, R, a0, math.pi - a0, n)


def _arch(c, w, zb, zs, n=8):
    """arch ring in 2D (u,v): rect zb..zs + semicircle. CCW."""
    r = w / 2.0
    pts = [(c - r, zb), (c + r, zb), (c + r, zs)]
    pts += _circ(c, zs, r, 0, math.pi, n + 1)[1:-1]
    pts += [(c - r, zs)]
    return pts


def _round(c, z, r, n=12):
    return [(c + r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def _qt(m, mat, pts, want, color):
    """One triangle, winding flipped so its normal faces `want`."""
    a, b, c = (np.asarray(p, float) for p in pts)
    n = np.cross(b - a, c - a)
    if float(np.dot(n, np.asarray(want, float))) < 0:
        pts = (pts[0], pts[2], pts[1])
    m.tri(mat, pts, None, color)


def _quadO(m, mat, a, b, c, d, want, color):
    """One quad, winding flipped so its normal faces `want`."""
    a, b, c, d = (np.asarray(p, float) for p in (a, b, c, d))
    if float(np.dot(np.cross(b - a, d - a), np.asarray(want, float))) < 0:
        a, b, c, d = a, d, c, b
    m.quad(mat, a, b, c, d, color)


def _quad2(m, mat, a, b, c, d, color=None):
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _vpane(m, mat, ring2d, holes, c, axis, color, thick=0.3, want=(-1, 0, 0), zb=0.0):
    """Vertical wall, plane axis='x' at x=c (ring in (y,z)) or axis='y' at y=c
    (ring in (x,z)); ring z values are relative to `zb`; front face towards `want`."""
    vs, sizes = [], []
    vs.extend(ring2d); sizes.append(len(ring2d))
    for h in holes:
        vs.extend(h); sizes.append(len(h))
    tri = earcut.triangulate_float64(np.array(vs), np.cumsum(sizes).astype(np.uint32)).reshape(-1, 3)
    V = np.array(vs)
    if axis == "x":
        P = np.column_stack([np.full(len(vs), c), V[:, 0], V[:, 1] + zb])
    else:
        P = np.column_stack([V[:, 0], np.full(len(vs), c), V[:, 1] + zb])
    w = np.asarray(want, float)
    n = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    if float(np.dot(n.sum(0), w)) < 0:
        tri = tri[:, ::-1]
    for t in tri:
        m.tri(mat, P[t], None, color)

    def rim(ring):
        for i in range(len(ring)):
            a, b = ring[i], ring[(i + 1) % len(ring)]
            if axis == "x":
                a3, b3 = (c, a[0], a[1] + zb), (c, b[0], b[1] + zb)
                a4, b4 = (c + thick, a[0], a[1] + zb), (c + thick, b[0], b[1] + zb)
            else:
                a3, b3 = (a[0], c, a[1] + zb), (b[0], c, b[1] + zb)
                a4, b4 = (a[0], c + thick, a[1] + zb), (b[0], c + thick, b[1] + zb)
            m.quad(mat, a3, b3, b4, a4, color)
            m.quad(mat, a4, b4, b3, a3, color)
    rim(ring2d)
    for h in holes:
        rim(h)


def _band(m, mat, ring, z0, z1, out, color):
    from shapely.geometry import Polygon
    g = Polygon(ring).buffer(out, join_style=2)
    m.prism(mat, list(g.exterior.coords)[:-1], z0, z1, top=False, color=color)


def _cross(m, x, y, z, h, w, t, color, along="y"):
    m.box("metal", (x, y, z + h / 2.0), (t, t, h), color=color)
    if along == "y":
        m.box("metal", (x, y, z + h * 0.64), (t, w, t), color=color)
    else:
        m.box("metal", (x, y, z + h * 0.64), (w, t, t), color=color)


def _stained_x(m, r, x, y0, y1, zb, zs, R, want):
    """stained-glass grid on a plane x (window w=y1-y0, arched top at zs+R)."""
    pal = ["#8a6a3a", "#a8873f", "#6a7a4a", "#7a4a3a", "#4a6a7a", "#9aa0a0", "#31383d"]
    ncol = 3
    w = y1 - y0
    ztop = zs + R
    rows = max(2, int(round((ztop - zb) / 0.85)))
    for i in range(ncol):
        for k in range(rows):
            v0 = zb + (ztop - zb) * k / rows
            v1 = zb + (ztop - zb) * (k + 1) / rows
            col = pal[r.randrange(len(pal))]
            _quad2(m, "glass", (x, y0 + w * i / ncol, v0), (x, y0 + w * (i + 1) / ncol, v0),
                   (x, y0 + w * (i + 1) / ncol, v1), (x, y0 + w * i / ncol, v1), col)
    cy, cz = (y0 + y1) / 2.0, zs
    for i in range(6):
        a0, a1 = math.pi * i / 6.0, math.pi * (i + 1) / 6.0
        col = pal[r.randrange(len(pal))]
        _qt(m, "glass", [(x, cy + R * math.cos(a0), cz + R * math.sin(a0)),
                         (x, cy + R * math.cos(a1), cz + R * math.sin(a1)),
                         (x, cy, cz)], want, col)


def _arcpt(ax, ay, ar, a):
    """point + outward normal + tangent on an apse arc at angle a."""
    n = (math.cos(a), math.sin(a))
    t = (-n[1], n[0])
    return (ax + ar * n[0], ay + ar * n[1]), n, t


def _apswin(m, ax, ay, ar, a, w, zb, zs, R, off=0.05, stain=False):
    """Arched window (glass + sandstone jambs + brick arch trim) on an apse arc."""
    p, n, t = _arcpt(ax, ay, ar, a)
    want = (n[0], n[1], 0)

    def PT(u, v, o=off):
        return (p[0] + t[0] * u + n[0] * o, p[1] + t[1] * u + n[1] * o, v)
    r2 = w / 2.0
    _quad2(m, "glass", PT(-r2, zb), PT(r2, zb), PT(r2, zs), PT(-r2, zs), GLASS)
    for i in range(8):
        a0, a1 = math.pi * i / 8.0, math.pi * (i + 1) / 8.0
        _qt(m, "glass", [PT(r2 * math.cos(a0), zs + r2 * math.sin(a0)),
                         PT(r2 * math.cos(a1), zs + r2 * math.sin(a1)),
                         PT(0.0, zs)], want, GLASS)
    if stain:  # warm amber stained glass panes (centre window of the main apse)
        pal = ["#8a6a3a", "#a8873f", "#b08d42", "#6a5a35", "#9aa0a0", "#7a4a3a"]
        for i in range(2):
            for k in range(4):
                v0 = zb + (zs - zb) * k / 4.0
                v1 = zb + (zs - zb) * (k + 1) / 4.0
                u0 = -r2 + w * i / 2.0
                u1 = -r2 + w * (i + 1) / 2.0
                _quad2(m, "glass", PT(u0 + 0.03, v0 + 0.03, off + 0.02), PT(u1 - 0.03, v0 + 0.03, off + 0.02),
                       PT(u1 - 0.03, v1 - 0.03, off + 0.02), PT(u0 + 0.03, v1 - 0.03, off + 0.02),
                       pal[(i * 4 + k) % len(pal)])
    for s in (-1, 1):
        _quad2(m, "stone", PT(s * r2 - 0.07, zb - 0.12, off + 0.03), PT(s * r2 + 0.07, zb - 0.12, off + 0.03),
               PT(s * r2 + 0.07, zs + 0.05, off + 0.03), PT(s * r2 - 0.07, zs + 0.05, off + 0.03), FRAME)
    _quad2(m, "stone", PT(-r2 - 0.07, zb - 0.12, off + 0.03), PT(r2 + 0.07, zb - 0.12, off + 0.03),
           PT(r2 + 0.07, zb, off + 0.03), PT(-r2 - 0.07, zb, off + 0.03), FRAME)
    for i in range(9):
        a0, a1 = math.pi * i / 9.0, math.pi * (i + 1) / 9.0
        _quadO(m, "brick", PT((r2 + 0.02) * math.cos(a0), zs + (r2 + 0.02) * math.sin(a0), off + 0.04),
               PT((r2 + 0.02) * math.cos(a1), zs + (r2 + 0.02) * math.sin(a1), off + 0.04),
               PT((r2 + 0.2) * math.cos(a1), zs + (r2 + 0.2) * math.sin(a1), off + 0.04),
               PT((r2 + 0.2) * math.cos(a0), zs + (r2 + 0.2) * math.sin(a0), off + 0.04), want, BRICK)


def _oculus(m, ax, ay, ar, a, z, r, off=0.05, spokes=True):
    """Round oculus (stone ring + glass + spoke grille) on an apse arc at angle a."""
    p, n, t = _arcpt(ax, ay, ar, a)
    want = (n[0], n[1], 0)

    def PT(u, v, o=off):
        return (p[0] + t[0] * u + n[0] * o, p[1] + t[1] * u + n[1] * o, z + v)
    for i in range(12):
        a0, a1 = 2 * math.pi * i / 12.0, 2 * math.pi * (i + 1) / 12.0
        _quadO(m, "stone", PT(r * math.cos(a0), r * math.sin(a0), off), PT(r * math.cos(a1), r * math.sin(a1), off),
               PT((r + 0.16) * math.cos(a1), (r + 0.16) * math.sin(a1), off),
               PT((r + 0.16) * math.cos(a0), (r + 0.16) * math.sin(a0), off), want, FRAME)
    for i in range(12):
        a0, a1 = 2 * math.pi * i / 12.0, 2 * math.pi * (i + 1) / 12.0
        _qt(m, "glass", [PT(0.0, 0.0, off - 0.03), PT(r * math.cos(a0), r * math.sin(a0), off - 0.03),
                         PT(r * math.cos(a1), r * math.sin(a1), off - 0.03)], want, GLASS)
    if spokes:
        for i in range(3):
            a0 = math.pi * i / 3.0
            dx, dy = math.cos(a0) * r, math.sin(a0) * r
            px, py = -math.sin(a0) * 0.03, math.cos(a0) * 0.03
            _quad2(m, "metal", PT(dx - px, dy - py, off - 0.01), PT(dx + px, dy + py, off - 0.01),
                   PT(-dx + px, -dy + py, off - 0.01), PT(-dx - px, -dy - py, off - 0.01), METAL)


def _wall_oculus(m, x, y, z, r, sgn):
    """Round oculus on a flat wall y (sgn = outward side), ring + glass + spokes."""
    yy = y + sgn * 0.06
    for i in range(12):
        a0, a1 = 2 * math.pi * i / 12.0, 2 * math.pi * (i + 1) / 12.0
        _quadO(m, "stone", (x + r * math.cos(a0), yy, z + r * math.sin(a0)),
               (x + r * math.cos(a1), yy, z + r * math.sin(a1)),
               (x + (r + 0.17) * math.cos(a1), yy, z + (r + 0.17) * math.sin(a1)),
               (x + (r + 0.17) * math.cos(a0), yy, z + (r + 0.17) * math.sin(a0)), (0, sgn, 0), FRAME)
    for i in range(12):
        a0, a1 = 2 * math.pi * i / 12.0, 2 * math.pi * (i + 1) / 12.0
        _qt(m, "glass", [(x, yy, z), (x + r * math.cos(a0), yy, z + r * math.sin(a0)),
                         (x + r * math.cos(a1), yy, z + r * math.sin(a1))], (0, sgn, 0), GLASS)
    for i in range(3):
        a0 = math.pi * i / 3.0
        dx, dy = math.cos(a0) * r, math.sin(a0) * r
        px, py = -math.sin(a0) * 0.03, math.cos(a0) * 0.03
        _quad2(m, "metal", (x + dx - px, yy - sgn * 0.01, z + dy - py), (x + dx + px, yy - sgn * 0.01, z + dy + py),
               (x - dx + px, yy - sgn * 0.01, z - dy + py), (x - dx - px, yy - sgn * 0.01, z - dy - py), METAL)


def build(b, m, lod, r, P):
    zg, z0 = b.zg, b.z0
    wall_c = P.get("wall_color") or WALL
    roof_c = P.get("roof_color") or ROOF
    brick = P.get("accent") or BRICK
    H = lambda v: zg + v
    if lod == 2:
        return _lod2(b, m, wall_c, roof_c)
    if lod == 1:
        return _lod1(b, m, zg, wall_c, roof_c, brick, H)

    # ================= forecourt + plot =================
    m.polygon("paving", [(6179.6, 794.6), (6217.4, 794.6), (6217.4, 817.4), (6179.6, 817.4)], H(0.02), (), "#b9b2a4")
    nx, ny = 4, 17          # checkered forecourt west of the facade (kept within 6 m of the footprint)
    tx0, ty0 = 6179.7, Y0 - 0.4
    for i in range(nx):
        for k in range(ny):
            col = PAV_A if (i + k) % 2 else PAV_B
            m.quad("paving", (tx0 + 1.3 * i, ty0 + 1.3 * k, H(0.05)), (tx0 + 1.3 * (i + 1), ty0 + 1.3 * k, H(0.05)),
                   (tx0 + 1.3 * (i + 1), ty0 + 1.3 * (k + 1), H(0.05)), (tx0 + 1.3 * i, ty0 + 1.3 * (k + 1), H(0.05)), col)
    for rr, zz in [(4.6, 0.0), (4.0, 0.34), (3.4, 0.68), (2.8, 1.02), (2.2, 1.36)]:
        pts = [(WX - 0.2 - rr * math.sin(a), YC - rr * math.cos(a)) for a in np.linspace(0, math.pi, 13)]
        ar = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        if ar < 0:
            pts = pts[::-1]
        m.prism("paving_slab", pts, H(zz), H(zz + 0.34), top=True, color="#c4bcae")

    # ================= west block =================
    # volumes start 0.36 m behind the front panes so the openings stay open
    m.prism("plaster", [(WX + 0.36, CW0), (XB, CW0), (XB, CW1), (WX + 0.36, CW1)], z0, H(WB_E), top=False, color=wall_c)
    for wy0, wy1 in ((Y0, CW0), (CW1, Y1)):
        m.prism("plaster", [(WX + 0.36, wy0), (XB, wy0), (XB, wy1), (WX + 0.36, wy1)], z0, H(WING_T), top=True, color=wall_c)
        _band(m, "brick", [(WX, wy0), (XB, wy0), (XB, wy1), (WX, wy1)], H(WING_C), H(WING_T), 0.1, brick)
    # two slim plaster chimneys flanking the tower at gable height (as in the photo)
    for s in (-1, 1):
        m.box("plaster", (WX + 1.5, YC + s * 3.55, H((WING_T + 8.15) / 2)), (0.5, 0.5, 8.15 - WING_T), color=wall_c)
    # dark tuff plinth, sticking out past the curved front and the loggias
    m.prism("stone", [(WX - 0.25, Y0 - 0.06), (XB + 0.06, Y0 - 0.06), (XB + 0.06, Y1 + 0.06), (WX - 0.25, Y1 + 0.06)],
            z0, H(POD), top=True, color=STONE)
    # gable roof over the central bay (shallow, behind the curved front)
    m.quad("roof_tile", (WX - 0.3, CW0 - 0.3, H(WB_E)), (XB + 0.1, CW0 - 0.3, H(WB_E)), (XB + 0.1, YC, H(WB_R)), (WX - 0.3, YC, H(WB_R)), roof_c)
    m.quad("roof_tile", (WX - 0.3, YC, H(WB_R)), (XB + 0.1, YC, H(WB_R)), (XB + 0.1, CW1 + 0.3, H(WB_E)), (WX - 0.3, CW1 + 0.3, H(WB_E)), roof_c)
    _qt(m, "plaster", [(WX - 0.02, CW0, H(WB_E)), (WX - 0.02, CW1, H(WB_E)), (WX - 0.02, YC, H(WB_R))], (-1, 0, 0), wall_c)
    _qt(m, "plaster", [(XB + 0.08, CW0, H(WB_E)), (XB + 0.08, CW1, H(WB_E)), (XB + 0.08, YC, H(WB_R))], (1, 0, 0), wall_c)
    m.box("roof_metal", ((WX + XB) / 2, YC, H(WB_R) + 0.06), (XB - WX + 0.5, 0.3, 0.16), color="#8d9490")

    # ---- curved gable front of the central bay with the rectangular portal
    gpts = _gable_arc(CW0, CW1, GW_E, GW_P)
    outer = [(CW0, z0 - zg), (CW0, GW_E)] + gpts[1:-1] + [(CW1, GW_E), (CW1, z0 - zg)]
    holes = [_arch(YC, 2.7, POD, POD + 0.95)]
    _vpane(m, "plaster", outer, holes, WX - 0.15, "x", wall_c, thick=0.4, want=(-1, 0, 0), zb=zg)
    # brick band along the gable curve (two rows)
    half, rise = (CW1 - CW0) / 2.0, GW_P - GW_E
    Rg = (half * half + rise * rise) / (2 * rise)
    czg = GW_P - Rg
    for rad, wd in ((0.0, 0.34), (0.5, 0.14)):
        for i in range(len(gpts) - 1):
            (ya, za), (yb, zb2) = gpts[i], gpts[i + 1]
            na = math.hypot(ya - YC, za - czg) or 1
            ca, cb = (ya - YC) / na, (za - czg) / na
            _quadO(m, "brick", (WX - 0.17, ya + ca * rad, zg + za + rad), (WX - 0.17, yb + cb * rad, zg + zb2 + rad),
                   (WX - 0.17, yb + cb * (rad + wd), zg + zb2 + rad + wd), (WX - 0.17, ya + ca * (rad + wd), zg + za + rad + wd),
                   (-1, 0, 0), brick)
    # ---- the four open loggias on the wings: ochre soffits + dark back windows
    for wy0, wy1 in ((Y0, CW0), (CW1, Y1)):
        wc = (wy0 + wy1) / 2.0
        for c in (wc - 1.62, wc + 1.62):
            xa = WX - 0.15 + 0.45
            r2 = LW / 2.0
            _quad2(m, "plaster", (xa, c - r2, zg + POD), (xa, c + r2, zg + POD), (xa, c + r2, zg + LS), (xa, c - r2, zg + LS), OCHRE)
            for i in range(8):
                a0, a1 = math.pi * i / 8.0, math.pi * (i + 1) / 8.0
                _quad2(m, "plaster", (xa, c, zg + LS), (xa, c + r2 * math.cos(a0), zg + LS + r2 * math.sin(a0)),
                       (xa, c + r2 * math.cos(a1), zg + LS + r2 * math.sin(a1)), (xa, c, zg + LS), OCHRE)
            # dark window on the back wall of the loggia + sandstone sill
            _quad2(m, "glass", (xa - 0.04, c - 0.5, zg + POD + 0.35), (xa - 0.04, c + 0.5, zg + POD + 0.35),
                   (xa - 0.04, c + 0.5, zg + POD + 1.85), (xa - 0.04, c - 0.5, zg + POD + 1.85), GLASS)
            _quad2(m, "stone", (xa - 0.05, c - 0.62, zg + POD + 0.28), (xa - 0.05, c + 0.62, zg + POD + 0.28),
                   (xa - 0.05, c + 0.62, zg + POD + 0.35), (xa - 0.05, c - 0.62, zg + POD + 0.35), FRAME)
            xf = WX - 0.19
            for i in range(9):
                a0, a1 = math.pi * i / 9.0, math.pi * (i + 1) / 9.0
                _quadO(m, "brick", (xf, c + (r2 + 0.02) * math.cos(a0), zg + LS + (r2 + 0.02) * math.sin(a0)),
                       (xf, c + (r2 + 0.02) * math.cos(a1), zg + LS + (r2 + 0.02) * math.sin(a1)),
                       (xf, c + (r2 + 0.2) * math.cos(a1), zg + LS + (r2 + 0.2) * math.sin(a1)),
                       (xf, c + (r2 + 0.2) * math.cos(a0), zg + LS + (r2 + 0.2) * math.sin(a0)), (-1, 0, 0), brick)
    # ---- wing front walls with the loggia openings
    for wy0, wy1 in ((Y0, CW0), (CW1, Y1)):
        wc = (wy0 + wy1) / 2.0
        ring_w = [(wy0, z0 - zg), (wy1, z0 - zg), (wy1, WING_C), (wy0, WING_C)]
        holes_w = [_arch(wc - 1.62, LW, POD, LS), _arch(wc + 1.62, LW, POD, LS)]
        _vpane(m, "plaster", ring_w, holes_w, WX - 0.15, "x", wall_c, thick=0.4, want=(-1, 0, 0), zb=zg)
    # ---- central portal: wide semicircular arch, ochre soffit, dark double door
    pc = YC
    xa = WX + 0.32                             # ochre liner plane (prism face at +0.36 stays behind)
    r2 = 2.7 / 2.0
    zs = POD + 0.95
    _quad2(m, "plaster", (xa, pc - r2, zg + POD), (xa, pc + r2, zg + POD), (xa, pc + r2, zg + zs), (xa, pc - r2, zg + zs), OCHRE)
    for i in range(8):
        a0, a1 = math.pi * i / 8.0, math.pi * (i + 1) / 8.0
        _quad2(m, "plaster", (xa, pc, zg + zs), (xa, pc + r2 * math.cos(a0), zg + zs + r2 * math.sin(a0)),
               (xa, pc + r2 * math.cos(a1), zg + zs + r2 * math.sin(a1)), (xa, pc, zg + zs), OCHRE)
    # dark double door recessed behind the arch, with the ochre fan showing above
    _quad2(m, "door", (xa - 0.04, pc - 0.72, zg + POD), (xa - 0.04, pc + 0.72, zg + POD),
           (xa - 0.04, pc + 0.72, zg + POD + 1.85), (xa - 0.04, pc - 0.72, zg + POD + 1.85), DOOR)
    _quad2(m, "glass", (xa - 0.06, pc - 0.52, zg + POD + 0.95), (xa - 0.06, pc + 0.52, zg + POD + 0.95),
           (xa - 0.06, pc + 0.52, zg + POD + 1.68), (xa - 0.06, pc - 0.52, zg + POD + 1.68), GLASS_S)
    # two stubby stone cylinders flanking the door (as in the photo)
    for s in (-1, 1):
        m.tube("stone", [(xa - 0.1, pc + s * 1.12, zg + POD), (xa - 0.1, pc + s * 1.12, zg + POD + 0.9)], 0.14, 8, color=FRAME)
        m.revolve("stone", [(0.18, 0.0), (0.18, 0.09)], (xa - 0.1, pc + s * 1.12, zg + POD + 0.9), 8, color=FRAME)
    # brick trim along the portal arch
    xf = WX - 0.19
    for i in range(9):
        a0, a1 = math.pi * i / 9.0, math.pi * (i + 1) / 9.0
        _quadO(m, "brick", (xf, pc + (r2 + 0.02) * math.cos(a0), zg + zs + (r2 + 0.02) * math.sin(a0)),
               (xf, pc + (r2 + 0.02) * math.cos(a1), zg + zs + (r2 + 0.02) * math.sin(a1)),
               (xf, pc + (r2 + 0.2) * math.cos(a1), zg + zs + (r2 + 0.2) * math.sin(a1)),
               (xf, pc + (r2 + 0.2) * math.cos(a0), zg + zs + (r2 + 0.2) * math.sin(a0)), (-1, 0, 0), brick)
    # medallion (Trinity icon) on the gable above the portal
    mx, mz = WX - 0.17, zg + 5.1
    for i in range(12):
        a0, a1 = 2 * math.pi * i / 12.0, 2 * math.pi * (i + 1) / 12.0
        _quadO(m, "stone", (mx, YC + 0.72 * math.cos(a0), mz + 0.72 * math.sin(a0)), (mx, YC + 0.72 * math.cos(a1), mz + 0.72 * math.sin(a1)),
               (mx, YC + 0.86 * math.cos(a1), mz + 0.86 * math.sin(a1)), (mx, YC + 0.86 * math.cos(a0), mz + 0.86 * math.sin(a0)),
               (-1, 0, 0), "#cfc6b2")
    for i in range(12):
        a0, a1 = 2 * math.pi * i / 12.0, 2 * math.pi * (i + 1) / 12.0
        _qt(m, "plaster", [(mx, YC + 0.72 * math.cos(a0), mz + 0.72 * math.sin(a0)),
                           (mx, YC + 0.72 * math.cos(a1), mz + 0.72 * math.sin(a1)),
                           (mx, YC, mz)], (-1, 0, 0), "#8a7355")
    for dy, dz, col in ((-0.2, 0.07, "#6d4a3c"), (0.2, 0.07, "#42536b"), (0.0, -0.24, "#5c6046")):
        _quad2(m, "plaster", (mx - 0.02, YC + dy - 0.12, mz + dz - 0.17), (mx - 0.02, YC + dy + 0.12, mz + dz - 0.17),
               (mx - 0.02, YC + dy + 0.12, mz + dz + 0.2), (mx - 0.02, YC + dy - 0.12, mz + dz + 0.2), col)

    # ================= bell tower =================
    tx0, tx1, ty0, ty1 = TOW
    _vpane(m, "plaster", [(ty0, z0 - zg), (ty1, z0 - zg), (ty1, TOW_T), (ty0, TOW_T)], [_arch(TOW_C[1], 1.05, *TOW_WZ)], tx0, "x", wall_c, thick=0.3, want=(-1, 0, 0), zb=zg)
    _vpane(m, "plaster", [(ty0, z0 - zg), (ty1, z0 - zg), (ty1, TOW_T), (ty0, TOW_T)], [_arch(TOW_C[1], 1.05, *TOW_WZ)], tx1 - 0.3, "x", wall_c, thick=0.3, want=(1, 0, 0), zb=zg)
    _vpane(m, "plaster", [(tx0, z0 - zg), (tx1, z0 - zg), (tx1, TOW_T), (tx0, TOW_T)], [_arch((tx0 + tx1) / 2, 1.05, *TOW_WZ)], ty0, "y", wall_c, thick=0.3, want=(0, -1, 0), zb=zg)
    _vpane(m, "plaster", [(tx0, z0 - zg), (tx1, z0 - zg), (tx1, TOW_T), (tx0, TOW_T)], [_arch((tx0 + tx1) / 2, 1.05, *TOW_WZ)], ty1 - 0.3, "y", wall_c, thick=0.3, want=(0, 1, 0), zb=zg)
    # stained glass recessed 0.22 behind the west/east openings, plain glass on the sides
    _stained_x(m, r, tx0 + 0.22, TOW_C[1] - 0.52, TOW_C[1] + 0.52, zg + TOW_WZ[0], zg + TOW_WZ[1], 0.52, (-1, 0, 0))
    _stained_x(m, r, tx1 - 0.22, TOW_C[1] - 0.52, TOW_C[1] + 0.52, zg + TOW_WZ[0], zg + TOW_WZ[1], 0.52, (1, 0, 0))
    for ye, wy in ((ty0 + 0.15, (0, -1, 0)), (ty1 - 0.15, (0, 1, 0))):
        _quad2(m, "glass", (TOW_C[0] - 0.52, ye, zg + TOW_WZ[0]), (TOW_C[0] + 0.52, ye, zg + TOW_WZ[0]),
               (TOW_C[0] + 0.52, ye, zg + TOW_WZ[1]), (TOW_C[0] - 0.52, ye, zg + TOW_WZ[1]), GLASS_S)
        for i in range(6):
            a0, a1 = math.pi * i / 6.0, math.pi * (i + 1) / 6.0
            _qt(m, "glass", [(TOW_C[0] + 0.52 * math.cos(a0), ye, zg + TOW_WZ[1] + 0.52 * math.sin(a0)),
                             (TOW_C[0] + 0.52 * math.cos(a1), ye, zg + TOW_WZ[1] + 0.52 * math.sin(a1)),
                             (TOW_C[0], ye, zg + TOW_WZ[1])], wy, GLASS_S)
    # sandstone surround on the front
    for i in range(9):
        a0, a1 = math.pi * i / 9.0, math.pi * (i + 1) / 9.0
        xf = tx0 - 0.04
        _quadO(m, "stone", (xf, TOW_C[1] + 0.55 * math.cos(a0), zg + TOW_WZ[1] + 0.55 * math.sin(a0)),
               (xf, TOW_C[1] + 0.55 * math.cos(a1), zg + TOW_WZ[1] + 0.55 * math.sin(a1)),
               (xf, TOW_C[1] + 0.72 * math.cos(a1), zg + TOW_WZ[1] + 0.72 * math.sin(a1)),
               (xf, TOW_C[1] + 0.72 * math.cos(a0), zg + TOW_WZ[1] + 0.72 * math.sin(a0)), (-1, 0, 0), FRAME)
    m.block("stone", Wall((tx0, ty1), (tx0, ty0), zg + TOW_WZ[0] - 0.1, zg + TOW_WZ[1] + 0.1), 0.42, 0, 0.12, TOW_WZ[1] - TOW_WZ[0] + 0.2, -0.04, 0.06, FRAME)
    m.block("stone", Wall((tx0, ty1), (tx0, ty0), zg + TOW_WZ[0] - 0.1, zg + TOW_WZ[1] + 0.1), 1.52, 0, 0.12, TOW_WZ[1] - TOW_WZ[0] + 0.2, -0.04, 0.06, FRAME)
    # small white cross on the tower face, between gable peak and window
    _cross(m, tx0 - 0.08, TOW_C[1], zg + 9.25, 0.95, 0.42, 0.08, WHITE, along="y")
    # top cornice + lantern
    _band(m, "brick", [(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)], H(TOW_T - 0.4), H(TOW_T), 0.14, brick)
    cx, cy = TOW_C
    m.revolve("brick", [(2.0, 0.0), (2.0, 0.35)], (cx, cy, H(TOW_T)), 12, color=brick)
    m.revolve("plaster", [(1.05, 0.0), (1.05, 1.9)], (cx, cy, H(16.55)), 10, color=GLASS_S)
    m.revolve("metal", [(0.3, 0.0), (0.34, 0.3), (0.16, 0.62), (0.05, 0.7)], (cx, cy, H(17.3)), 8, color=METAL)  # bell
    for k in range(8):
        a = 2 * math.pi * k / 8.0
        px, py = cx + 1.5 * math.cos(a), cy + 1.5 * math.sin(a)
        m.tube("plaster", [(px, py, H(16.55)), (px, py, H(18.3))], 0.095, 6, color=wall_c)
    m.revolve("plaster", [(1.85, 0.0), (1.85, 0.38)], (cx, cy, H(18.3)), 12, color=wall_c)
    m.revolve("brick", [(1.95, 0.0), (1.95, 0.17)], (cx, cy, H(18.68)), 12, color=brick)
    m.revolve("roof_metal", [(1.9, 0.0), (1.72, 0.5), (1.25, 0.95), (0.55, 1.25), (0.0, 1.35)], (cx, cy, H(LANT)), 12, color=DOME_T)
    _cross(m, cx, cy, H(LANT + 1.3), 1.35, 0.5, 0.08, METAL, along="y")

    # ================= nave =================
    ring_s = [(XB, z0 - zg), (XN, z0 - zg), (XN, NV_E), (XB, NV_E)]
    holes_s = [_round(x, 8.2, 0.55) for x in (6206.2, 6209.2, 6212.2)]
    _vpane(m, "plaster", ring_s, holes_s, YS, "y", wall_c, thick=0.35, want=(0, -1, 0), zb=zg)
    _vpane(m, "plaster", ring_s, holes_s, YN - 0.35, "y", wall_c, thick=0.35, want=(0, 1, 0), zb=zg)
    # oculi: glass + sandstone ring + spoke grille
    for x in (6206.2, 6209.2, 6212.2):
        _wall_oculus(m, x, YS, zg + 8.2, 0.55, -1)
        _wall_oculus(m, x, YN, zg + 8.2, 0.55, 1)
    # east wall + corbel cornice + dentils
    m.prism("plaster", [(XN - 0.35, YS), (XN, YS), (XN, YN), (XN - 0.35, YN)], z0, H(NV_E), top=False, color=wall_c)
    _band(m, "brick", [(XB, YS), (XN, YS), (XN, YN), (XB, YN)], H(NV_E - 0.32), H(NV_E), 0.13, brick)
    xs = np.arange(XB + 0.3, XN - 0.2, 0.62)
    ys = np.arange(YS + 0.3, YN - 0.2, 0.62)
    for x in xs:
        m.box("brick", (x, YS - 0.1, H(NV_E - 0.45)), (0.16, 0.2, 0.16), color=brick)
        m.box("brick", (x, YN + 0.1, H(NV_E - 0.45)), (0.16, 0.2, 0.16), color=brick)
    for y in ys:
        m.box("brick", (XN + 0.1, y, H(NV_E - 0.45)), (0.2, 0.16, 0.16), color=brick)
    # nave gable roof
    m.quad("roof_tile", (XB - 0.1, YS - 0.4, H(NV_E)), (XN + 0.1, YS - 0.4, H(NV_E)), (XN + 0.1, YC, H(NV_R)), (XB - 0.1, YC, H(NV_R)), roof_c)
    m.quad("roof_tile", (XB - 0.1, YC, H(NV_R)), (XN + 0.1, YC, H(NV_R)), (XN + 0.1, YN + 0.4, H(NV_E)), (XB - 0.1, YN + 0.4, H(NV_E)), roof_c)
    m.box("roof_metal", ((XB + XN) / 2, YC, H(NV_R) + 0.05), (XN - XB + 0.3, 0.28, 0.14), color="#8d9490")
    _qt(m, "plaster", [(XB - 0.05, YS, H(NV_E)), (XB - 0.05, YN, H(NV_E)), (XB - 0.05, YC, H(NV_R))], (-1, 0, 0), wall_c)
    _qt(m, "plaster", [(XN + 0.05, YS, H(NV_E)), (XN + 0.05, YN, H(NV_E)), (XN + 0.05, YC, H(NV_R))], (1, 0, 0), wall_c)
    # brick trim along the east gable rakes (band on the wall inside the gable edge)
    for yb in (YS, YN):
        dy, dz = YC - yb, NV_R - NV_E
        L = math.hypot(dy, dz)
        ny, nz = -dz / L, dy / L                     # in-plane normal, into the gable
        a = (XN + 0.07, yb, H(NV_E))
        b2 = (XN + 0.07, YC, H(NV_R))
        _quadO(m, "brick", a, b2, (b2[0], b2[1] + ny * 0.3, b2[2] + nz * 0.3),
               (a[0], a[1] + ny * 0.3, a[2] + nz * 0.3), (1, 0, 0), brick)
    # lean-to aisle roofs
    for ye, sgn in ((YS, -1), (YN, 1)):
        m.quad("roof_tile", (6204.3, ye, H(AISLE)), (6214.2, ye, H(AISLE)), (6214.2, ye + sgn * 1.9, H(AISLE - 0.7)), (6204.3, ye + sgn * 1.9, H(AISLE - 0.7)), roof_c)
        m.quad("plaster", (6204.3, ye + sgn * 1.9, H(AISLE - 0.7)), (6214.2, ye + sgn * 1.9, H(AISLE - 0.7)),
               (6214.2, ye + sgn * 1.9, H(AISLE - 0.95)), (6204.3, ye + sgn * 1.9, H(AISLE - 0.95)), wall_c)

    # ================= apses =================
    def apse(pr, ztop, band_top, win):
        ax, ay, ar = pr
        ang = np.linspace(-math.pi / 2.2, math.pi / 2.2, 13)
        pts = [(ax + ar * math.cos(a), ay + ar * math.sin(a)) for a in ang]
        ring = [(ax - 0.4, ay - ar * 0.92)] + pts + [(ax - 0.4, ay + ar * 0.92)]
        m.prism("plaster", ring, z0, H(ztop), top=False, color=wall_c)
        _band(m, "brick", ring, H(band_top - 0.3), H(band_top), 0.1, brick)
        if win == "main":
            for a in (-math.pi / 4, 0.0, math.pi / 4):
                _apswin(m, ax, ay, ar, a, 1.1, H(3.15), H(5.55), 0.55, stain=(a == 0.0))
            for a in (-math.pi / 8, math.pi / 8):
                _oculus(m, ax, ay, ar, a, H(7.3), 0.5)
        else:
            _apswin(m, ax, ay, ar, 0.0, 0.56, H(3.2), H(4.6), 0.28)
        # cap
        if win == "main":
            m.revolve("roof_tile", [(ar, 0.0), (0.86 * ar, 0.7), (0.55 * ar, 1.4), (0.0, 1.9)], (ax, ay, H(ztop)), 12, color=roof_c)
        else:
            m.revolve("roof_tile", [(ar, 0.0), (0.7 * ar, 0.8), (0.3 * ar, 1.5), (0.0, 1.8)], (ax, ay, H(ztop)), 10, color=roof_c)
            _cross(m, ax + ar * 0.55, ay, H(ztop + 1.55), 1.1, 0.4, 0.07, METAL, along="y")
    apse(APSE, 8.6, 8.6, "main")
    apse(CH_S, 6.4, 6.4, "chapel")
    apse(CH_N, 6.4, 6.4, "chapel")
    # dome over the crossing
    m.revolve("plaster", [(3.3, 0.0), (3.3, 0.5)], (6208.6, YC, H(NV_R - 1.6)), 12, color=wall_c)
    m.revolve("roof_metal", [(3.35, 0.0), (3.1, 0.9), (2.3, 1.8), (1.2, 2.5), (0.0, 2.9)], (6208.6, YC, H(NV_R - 1.1)), 14, color=DOME)
    _cross(m, 6208.6, YC, H(NV_R + 1.75), 1.0, 0.4, 0.07, METAL, along="y")

    # ================= south arcaded portico =================
    ring_a = [(6185.5, z0 - zg), (6215.0, z0 - zg), (6215.0, ARC), (6185.5, ARC)]
    holes_a = [_arch(6188.6 + k * 4.15, 2.9, POD, 2.6) for k in range(7)]
    _vpane(m, "plaster", ring_a, holes_a, 794.55, "y", wall_c, thick=0.4, want=(0, -1, 0), zb=zg)
    m.prism("stone", [(6185.5, 794.5), (6215.0, 794.5), (6215.0, 794.99), (6185.5, 794.99)], z0, H(POD), top=True, color=STONE)
    _band(m, "brick", [(6185.5, 794.55), (6215.0, 794.55), (6215.0, 794.95), (6185.5, 794.95)], H(ARC - 0.3), H(ARC), 0.08, brick)
    # ochre soffits inside the arches (back face of the wall towards the church)
    for k in range(7):
        c = 6188.6 + k * 4.15
        xa = 794.55 + 0.4 + 0.02
        _quad2(m, "plaster", (c - 1.45, xa, zg + POD), (c + 1.45, xa, zg + POD), (c + 1.45, xa, zg + 2.6), (c - 1.45, xa, zg + 2.6), OCHRE)
        for i in range(8):
            a0, a1 = math.pi * i / 8.0, math.pi * (i + 1) / 8.0
            _quad2(m, "plaster", (c, xa, zg + 2.6), (c + 1.45 * math.cos(a0), xa, zg + 2.6 + 1.45 * math.sin(a0)),
                   (c + 1.45 * math.cos(a1), xa, zg + 2.6 + 1.45 * math.sin(a1)), (c, xa, zg + 2.6), OCHRE)
    # north door of the west block
    _quad2(m, "door", (6192.2, Y1 + 0.02, zg + POD), (6194.0, Y1 + 0.02, zg + POD), (6194.0, Y1 + 0.02, zg + POD + 2.2), (6192.2, Y1 + 0.02, zg + POD + 2.2), DOOR)
    return m


# ===================================================================== lod 1
def _lod1(b, m, zg, wall_c, roof_c, brick, H):
    z0 = b.z0
    m.prism("plaster", [(WX + 0.36, CW0), (XB, CW0), (XB, CW1), (WX + 0.36, CW1)], z0, H(WB_E), top=False, color=wall_c)
    for wy0, wy1 in ((Y0, CW0), (CW1, Y1)):
        m.prism("plaster", [(WX + 0.36, wy0), (XB, wy0), (XB, wy1), (WX + 0.36, wy1)], z0, H(WING_T), top=True, color=wall_c)
        _band(m, "brick", [(WX, wy0), (XB, wy0), (XB, wy1), (WX, wy1)], H(WING_C), H(WING_T), 0.1, brick)
    m.prism("stone", [(WX - 0.25, Y0 - 0.06), (XB + 0.06, Y0 - 0.06), (XB + 0.06, Y1 + 0.06), (WX - 0.25, Y1 + 0.06)],
            z0, H(POD), top=True, color=STONE)
    _qt(m, "plaster", [(WX - 0.05, CW0, H(WB_E)), (WX - 0.05, CW1, H(WB_E)), (WX - 0.05, YC, H(WB_R))], (-1, 0, 0), wall_c)
    _qt(m, "plaster", [(XB + 0.05, CW0, H(WB_E)), (XB + 0.05, CW1, H(WB_E)), (XB + 0.05, YC, H(WB_R))], (1, 0, 0), wall_c)
    m.quad("roof_tile", (WX - 0.3, CW0 - 0.3, H(WB_E)), (XB + 0.1, CW0 - 0.3, H(WB_E)), (XB + 0.1, YC, H(WB_R)), (WX - 0.3, YC, H(WB_R)), roof_c)
    m.quad("roof_tile", (WX - 0.3, YC, H(WB_R)), (XB + 0.1, YC, H(WB_R)), (XB + 0.1, CW1 + 0.3, H(WB_E)), (WX - 0.3, CW1 + 0.3, H(WB_E)), roof_c)
    # front: flat ochre arch panels on the wings + portal
    wF = Wall((WX - 0.2, Y1), (WX - 0.2, Y0), zg + POD, zg + 4.0)
    for wy0, wy1 in ((Y0, CW0), (CW1, Y1)):
        wc = (wy0 + wy1) / 2.0
        for c in (wc - 1.62, wc + 1.62):
            m.panel("plaster", wF, Y1 - c - LW / 2, 0, LW, LS - POD + LW / 2, 0.0, OCHRE)
            m.panel("glass", wF, Y1 - c - 0.5, 0.5, 1.0, 1.5, -0.02, GLASS)
    m.panel("door", wF, Y1 - YC - PW / 2, 0, PW, PT, 0.0, DOOR)
    nv = [(XB, YS), (XN, YS), (XN, YN), (XB, YN)]
    m.prism("plaster", nv, z0, H(NV_E), top=False, color=wall_c)
    _qt(m, "plaster", [(XB - 0.05, YS, H(NV_E)), (XB - 0.05, YN, H(NV_E)), (XB - 0.05, YC, H(NV_R))], (-1, 0, 0), wall_c)
    _qt(m, "plaster", [(XN + 0.05, YS, H(NV_E)), (XN + 0.05, YN, H(NV_E)), (XN + 0.05, YC, H(NV_R))], (1, 0, 0), wall_c)
    m.quad("roof_tile", (XB - 0.1, YS - 0.4, H(NV_E)), (XN + 0.1, YS - 0.4, H(NV_E)), (XN + 0.1, YC, H(NV_R)), (XB - 0.1, YC, H(NV_R)), roof_c)
    m.quad("roof_tile", (XB - 0.1, YC, H(NV_R)), (XN + 0.1, YC, H(NV_R)), (XN + 0.1, YN + 0.4, H(NV_E)), (XB - 0.1, YN + 0.4, H(NV_E)), roof_c)
    for pr, zt in ((APSE, 8.6), (CH_S, 6.4), (CH_N, 6.4)):
        ax, ay, ar = pr
        ang = np.linspace(-math.pi / 2.2, math.pi / 2.2, 7)
        pts = [(ax + ar * math.cos(a), ay + ar * math.sin(a)) for a in ang]
        ring = [(ax - 0.4, ay - ar * 0.92)] + pts + [(ax - 0.4, ay + ar * 0.92)]
        m.prism("plaster", ring, z0, H(zt), top=False, color=wall_c)
        m.revolve("roof_tile", [(ar, 0.0), (0.7 * ar, 0.8), (0.0, 1.7)], (ax, ay, H(zt)), 8, color=roof_c)
    m.revolve("roof_metal", [(3.35, 0.0), (2.3, 1.8), (0.0, 2.9)], (6208.6, YC, H(NV_R - 1.1)), 10, color=DOME)
    # tower
    tx0, tx1, ty0, ty1 = TOW
    m.prism("plaster", [(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)], z0, H(TOW_T), top=False, color=wall_c)
    m.panel("glass", Wall((tx0, ty1), (tx0, ty0), zg + TOW_WZ[0], zg + TOW_WZ[1] + 0.55), ty1 - (TOW_C[1] + 0.525), 0, 1.05, TOW_WZ[1] - TOW_WZ[0] + 0.55, -0.02, GLASS)
    cx, cy = TOW_C
    m.revolve("brick", [(2.0, 0.0), (2.0, 0.35)], (cx, cy, H(TOW_T)), 10, color=brick)
    m.revolve("plaster", [(1.1, 0.0), (1.1, 2.1)], (cx, cy, H(16.55)), 8, color=GLASS_S)
    m.revolve("roof_metal", [(1.9, 0.0), (1.25, 0.95), (0.0, 1.35)], (cx, cy, H(LANT)), 10, color=DOME_T)
    _cross(m, cx, cy, H(LANT + 1.3), 1.3, 0.5, 0.08, METAL, along="y")
    _cross(m, 6208.6, YC, H(NV_R + 1.7), 1.0, 0.4, 0.07, METAL, along="y")
    # south arcade: solid wall + dark arch panels
    m.prism("plaster", [(6185.5, 794.55), (6215.0, 794.55), (6215.0, 794.95), (6185.5, 794.95)], z0, H(ARC), top=False, color=wall_c)
    m.prism("stone", [(6185.5, 794.5), (6215.0, 794.5), (6215.0, 795.0), (6185.5, 795.0)], z0, H(POD), top=True, color=STONE)
    for k in range(7):
        c = 6188.6 + k * 4.15
        m.panel("plaster", Wall((6185.5, 794.5), (6215.0, 794.5), zg + POD, zg + 2.6), c - 6185.5 - 1.45, 0, 2.9, 1.55, 0.02, OCHRE)
    return m


# ===================================================================== lod 2
def _lod2(b, m, wall_c, roof_c):
    zg, z0 = b.zg, b.z0
    H = lambda v: zg + v
    m.prism("flat", [(WX + 0.36, CW0), (XB, CW0), (XB, CW1), (WX + 0.36, CW1)], z0, H(WB_E), top=False, color=wall_c)
    for wy0, wy1 in ((Y0, CW0), (CW1, Y1)):
        m.prism("flat", [(WX + 0.36, wy0), (XB, wy0), (XB, wy1), (WX + 0.36, wy1)], z0, H(WING_T), top=True, color=wall_c)
    _qt(m, "flat", [(WX - 0.05, CW0, H(WB_E)), (WX - 0.05, CW1, H(WB_E)), (WX - 0.05, YC, H(WB_R))], (-1, 0, 0), wall_c)
    _qt(m, "flat", [(XB + 0.05, CW0, H(WB_E)), (XB + 0.05, CW1, H(WB_E)), (XB + 0.05, YC, H(WB_R))], (1, 0, 0), wall_c)
    m.quad("flat", (XB - 0.1, YS - 0.4, H(NV_E)), (XN + 0.1, YS - 0.4, H(NV_E)), (XN + 0.1, YC, H(NV_R)), (XB - 0.1, YC, H(NV_R)), roof_c)
    m.quad("flat", (XB - 0.1, YC, H(NV_R)), (XN + 0.1, YC, H(NV_R)), (XN + 0.1, YN + 0.4, H(NV_E)), (XB - 0.1, YN + 0.4, H(NV_E)), roof_c)
    nv = [(XB, YS), (XN, YS), (XN, YN), (XB, YN)]
    m.prism("flat", nv, z0, H(NV_E), top=False, color=wall_c)
    _qt(m, "flat", [(XB - 0.05, YS, H(NV_E)), (XB - 0.05, YN, H(NV_E)), (XB - 0.05, YC, H(NV_R))], (-1, 0, 0), wall_c)
    _qt(m, "flat", [(XN + 0.05, YS, H(NV_E)), (XN + 0.05, YN, H(NV_E)), (XN + 0.05, YC, H(NV_R))], (1, 0, 0), wall_c)
    for pr, zt in ((APSE, 8.6), (CH_S, 6.4), (CH_N, 6.4)):
        ax, ay, ar = pr
        ang = np.linspace(-math.pi / 2.2, math.pi / 2.2, 7)
        pts = [(ax + ar * math.cos(a), ay + ar * math.sin(a)) for a in ang]
        ring = [(ax - 0.4, ay - ar * 0.92)] + pts + [(ax - 0.4, ay + ar * 0.92)]
        m.prism("flat", ring, z0, H(zt), top=False, color=wall_c)
        m.revolve("flat", [(ar, 0.0), (0.6 * ar, 1.0), (0.0, 1.7)], (ax, ay, H(zt)), 6, color=roof_c)
    m.revolve("flat", [(3.35, 0.0), (2.3, 1.8), (0.0, 2.9)], (6208.6, YC, H(NV_R - 1.1)), 8, color=DOME)
    tx0, tx1, ty0, ty1 = TOW
    m.prism("flat", [(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)], z0, H(TOW_T), top=False, color=wall_c)
    cx, cy = TOW_C
    m.revolve("flat", [(1.9, 0.0), (1.9, 2.2)], (cx, cy, H(TOW_T)), 8, color=wall_c)
    m.revolve("flat", [(1.9, 0.0), (1.25, 0.95), (0.0, 1.35)], (cx, cy, H(LANT)), 8, color=DOME_T)
    m.prism("flat", [(6185.5, 794.55), (6215.0, 794.55), (6215.0, 794.95), (6185.5, 794.95)], z0, H(ARC), top=False, color=wall_c)
    return m