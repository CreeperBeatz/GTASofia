"""Посолство на Италия (Embassy of Italy, Shipka 2) - a 1920s neoclassical villa,
modelled from the real 14-point footprint and the cityphotos:
  - north (Shipka) facade 51 m: cream plaster, warm-grey ground storey, tall
    grilled windows between grey pilasters, greek-key (meander) frieze, string
    course and grey cornice;
  - entrance bay: two dark doors with gold kick plates and oval knockers,
    grilled transoms, grilled centre window over a white notice board, round
    medallion in a laurel wreath under a grey pediment, laurel wreaths over the
    doors, gold plaques, mailbox, steps, two flag poles (IT, EU);
  - hipped red-tile roof;
  - garden (south) facade: rusticated cream ground storey, arched piano-nobile
    windows with grey surrounds, central balcony under a curved baroque gable
    with an oval medallion and urns, roof-line balustrade;
  - other sides plain two-tone with recessed windows; the party wall is bare.
Params: wall_color, roof_color, accent."""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import Wall, Opening
from parts.windows import window

CREAM = "#e7dcc4"     # sun-faded warm cream plaster
GREY = "#b1a695"      # warm grey trim / ground storey
GREY_D = "#94897a"
STONE = "#b5ac9d"
CORN = "#cfc6b2"
ROOF = "#9a5a41"      # red tile
DOOR = "#262e28"      # near-black green doors
GOLD = "#b6974d"
GLASSD = "#3a4149"    # dark reflective glass
GRILLE = "#3a3f42"
WHITE = "#f0ece1"
IRON = "#3c4247"
ITG, ITW, ITR = "#2f7a44", "#efece2", "#b83a35"
EUB = "#28408c"

# local frame of the north facade: u from the east end (ring[13]) to the west end;
# entrance centre measured from the east end (photo 2 camera).
U_ENT = 32.78         # mid of bay boundaries 8..10 (bays 8,9 become the entrance)
Z_G1 = 3.8            # top of the ground storey
Z_ME = 4.25           # top of the meander band
Z_S1, WH1 = 4.6, 2.8  # piano nobile windows
Z_B2 = 7.75           # string course
Z_S2, WH2 = 8.05, 1.85  # upper floor windows


def _w3(want):
    v = np.asarray(want, float)
    return (float(v[0]), float(v[1]), float(v[2])) if v.size == 3 else (float(v[0]), float(v[1]), 0.0)


def tri3(m, mat, pts, color, want=None):
    a, b, c = (np.asarray(p, float) for p in pts)
    n = np.cross(b - a, c - a)
    if want is not None and float(np.dot(n, np.asarray(_w3(want)))) < 0:
        pts = (pts[0], pts[2], pts[1])
    m.tri(mat, pts, color=color)


def disc(m, w, uc, vc, rad, n, color, mat="plaster", segs=12):
    for k in range(segs):
        a0, a1 = 2 * math.pi * k / segs, 2 * math.pi * (k + 1) / segs
        m.tri(mat, [w.at(uc, vc, n), w.at(uc + rad * math.cos(a0), vc + rad * math.sin(a0), n),
                    w.at(uc + rad * math.cos(a1), vc + rad * math.sin(a1), n)], color=color)


def oval_ring(m, w, uc, vc, rx, ry, t, n0, n1, color, mat="plaster", segs=12):
    """Oval relief ring standing t wide, from n0 to n1 out."""
    for k in range(segs):
        a0, a1 = 2 * math.pi * k / segs, 2 * math.pi * (k + 1) / segs
        q = lambda rr, aa, nn: w.at(uc + rr[0] * math.cos(aa), vc + rr[1] * math.sin(aa), nn)
        m.quad(mat, q((rx, ry), a0, n1), q((rx, ry), a1, n1), q((rx - t, ry - t), a1, n1), q((rx - t, ry - t), a0, n1), color)
        m.quad(mat, q((rx, ry), a0, n0), q((rx, ry), a0, n1), q((rx, ry), a1, n1), q((rx, ry), a1, n0), color)


def urn(m, x, y, z, s=1.0, color=STONE):
    m.revolve("stone", [(0.14 * s, 0), (0.2 * s, 0.12 * s), (0.12 * s, 0.3 * s), (0.16 * s, 0.42 * s), (0.05 * s, 0.5 * s)],
              (x, y, z), sides=8, color=color)


def grille(m, w, u, v, wd, h, n=0.06):
    """Thin dark bars over a window."""
    for k in (-0.28, 0.0, 0.28):
        m.quad("metal_dark", w.at(u + wd / 2 + k * wd - 0.015, v, n), w.at(u + wd / 2 + k * wd + 0.015, v, n),
               w.at(u + wd / 2 + k * wd + 0.015, v + h, n), w.at(u + wd / 2 + k * wd - 0.015, v + h, n), GRILLE)
    for kk in (0.33, 0.66):
        m.quad("metal_dark", w.at(u, v + h * kk - 0.015, n), w.at(u + wd, v + h * kk - 0.015, n),
               w.at(u + wd, v + h * kk + 0.015, n), w.at(u, v + h * kk + 0.015, n), GRILLE)


def flag(m, w, u, v, kind, n=0.18):
    """Hanging flag; pole drawn by the caller. v = top edge, n = distance off the wall."""
    if kind == "it":
        for k, c in enumerate((ITG, ITW, ITR)):
            m.quad("fabric", w.at(u - 0.55 + k * 0.37, v, n), w.at(u - 0.55 + (k + 1) * 0.37, v, n),
                   w.at(u - 0.55 + (k + 1) * 0.37, v - 1.15, n - 0.12), w.at(u - 0.55 + k * 0.37, v - 1.15, n - 0.12), c)
    else:
        m.quad("fabric", w.at(u - 0.5, v, n), w.at(u + 0.5, v, n), w.at(u + 0.5, v - 0.66, n - 0.08), w.at(u - 0.5, v - 0.66, n - 0.08), EUB)
        for k in range(6):
            a = 2 * math.pi * k / 6
            disc(m, w, u + 0.28 * math.cos(a), v - 0.33 + 0.28 * math.sin(a), 0.035, n + 0.01, "#e8c84a", segs=4)


def meander(m, w, u0, u1, v0, v1):
    """Greek-key frieze band: darker band + light ticks."""
    m.block("plaster", w, u0, v0, u1 - u0, v1 - v0, 0, 0.06, "#d9cdb4")
    n = int((u1 - u0) / 0.34)
    for k in range(n):
        u = u0 + 0.08 + k * (u1 - u0) / n
        m.quad("plaster", w.at(u, v0 + 0.09, 0.07), w.at(u + 0.10, v0 + 0.09, 0.07),
                w.at(u + 0.10, v1 - 0.09, 0.07), w.at(u, v1 - 0.09, 0.07), GREY_D)


def arch_win(m, w, uc, v, wd, h, col, gv, lod, segs=6):
    """Arched window: surround ring + dark glass with a radial fan. v = height above zg."""
    rad = wd / 2
    cy = v + h - rad
    at = lambda u, vv, n=0.04: w.at(u, gv + vv, n)
    m.block("plaster", w, uc - rad - 0.14, gv + v - 0.1, 0.14, cy - v + 0.1, 0, 0.1, col)
    m.block("plaster", w, uc + rad, gv + v - 0.1, 0.14, cy - v + 0.1, 0, 0.1, col)
    for k in range(segs):
        a0, a1 = math.pi * k / segs, math.pi * (k + 1) / segs
        q = lambda rr, a: at(uc + rr * math.cos(a), cy + rr * math.sin(a), 0.02)
        m.quad("plaster", q(rad + 0.14, a0), q(rad + 0.14, a1), q(rad, a1), q(rad, a0), col)
        m.quad("plaster", q(rad + 0.14, a0), q(rad + 0.14, a1), w.at(uc + (rad + 0.14) * math.cos(a1), gv + cy + (rad + 0.14) * math.sin(a1), 0.1),
               w.at(uc + (rad + 0.14) * math.cos(a0), gv + cy + (rad + 0.14) * math.sin(a0), 0.1), col)
    m.quad("glass", at(uc - rad, v), at(uc + rad, v), at(uc + rad, cy - v + v), at(uc - rad, cy), GLASSD)
    p0 = at(uc, cy - v)
    for k in range(segs):
        a0, a1 = math.pi * k / segs, math.pi * (k + 1) / segs
        m.tri("glass", [p0, at(uc + rad * math.cos(a0), cy - v + rad * math.sin(a0)),
                        at(uc + rad * math.cos(a1), cy - v + rad * math.sin(a1))], color=GLASSD)


def _hp(g, c, near, R=100.):
    """Big box covering the half-plane {g.x + c <= 0}, anchored near `near`.
    A near-parallel constraint puts its boundary line far away; then the whole box
    lies on one side, so return the box (or nothing) instead of a huge quad -
    those broke the GEOS overlays with TopologyExceptions."""
    g = np.asarray(g, float)
    l = math.hypot(*g) or 1e-9
    u = g / l
    w = np.array([-u[1], u[0]])
    near = np.asarray(near, float)
    s = float(g @ near + c)
    box = Polygon([near + (u + w) * R, near + (-u + w) * R, near + (-u - w) * R, near + (u - w) * R])
    if abs(s) > l * R * 1.5:                      # boundary line far outside the box
        return box if s < 0 else Polygon()
    p0 = near - (s / (l * l)) * g                 # boundary crosses the box
    return Polygon([p0 + w * 4 * R, p0 - w * 4 * R, p0 - u * 4 * R - w * 4 * R, p0 - u * 4 * R + w * 4 * R])


def hip_roof(m, pts, z, pitch, ov, color, mat="roof_tile", min_area=.5):
    """Hipped roof over ANY (even non-convex) outline. Each eave plane counts only
    inside its own strip (the perpendiculars through the eave ends) and at or above
    the eaves height z; a plane wins a spot where no other active plane is lower
    there. All overlays run in a local frame (world coords ~3500 break GEOS).
    Returns (ridge z, ridge apex xy in world coords)."""
    import shapely
    t = math.tan(math.radians(max(8, min(60, pitch))))
    P = Polygon(pts)
    off = np.array(P.centroid.coords[0], float)
    PL = Polygon([tuple(np.asarray(p, float) - off) for p in pts])
    Q = PL.buffer(ov, join_style=2, mitre_limit=3.) if ov > 0 else PL
    near = np.array(Q.representative_point().coords[0], float)
    G, C, EDGE, seen = [], [], [], set()
    n = len(pts)
    for i in range(n):
        p = np.asarray(pts[i], float) - off
        q = np.asarray(pts[(i + 1) % n], float) - off
        d = q - p
        L = math.hypot(*d)
        if L < 1e-6:
            continue
        d = d / L
        nrm = np.array([-d[1], d[0]])
        if not PL.contains(Point((p + q) / 2 + nrm * .06)):
            nrm = -nrm
        g = t * nrm
        c = z + t * ov - float(g @ p)
        key = (round(g[0], 6), round(g[1], 6), round(c, 6))
        if key in seen:
            continue
        seen.add(key)
        EDGE.append((d, p, q))
        G.append(g)
        C.append(c)
    G, C = np.array(G), np.array(C)
    N = len(G)

    def _parts(r):
        """Polygonal parts of a result, snapped to 1 mm; None when nothing usable."""
        if r is None or r.is_empty:
            return None
        r = shapely.set_precision(r, 1e-3)
        if r.is_empty:
            return None
        if r.geom_type == "Polygon":
            return r
        ps = [x for x in (r.geoms if hasattr(r, "geoms") else []) if x.geom_type == "Polygon" and not x.is_empty]
        if not ps:
            return None
        return ps[0] if len(ps) == 1 else shapely.MultiPolygon(ps)

    def _ip(a, b):
        if a is None or b is None or a.is_empty or b.is_empty:
            return None
        try:
            return _parts(a.intersection(b))
        except Exception:
            return None

    # ACT[i]: where plane i can be the roof - at/above the eaves, inside its own strip
    ACT = []
    for i in range(N):
        poly = _ip(Q, _hp(-G[i], -(C[i] - z), near))
        d, p, q = EDGE[i]
        poly = _ip(poly, _hp(-d, float(d @ p), near))          # d.(x - p) >= 0
        poly = _ip(poly, _hp(d, float(-d @ q), near))          # d.(x - q) <= 0
        ACT.append(poly)

    faces = []
    for i in range(N):
        poly = ACT[i]
        if poly is None:
            continue
        # lose wherever some other ACTIVE plane is lower there; one clean difference
        # (chained intersections accumulated slivers and crashed GEOS)
        loses = [L for L in (_ip(ACT[j], _hp(G[j] - G[i], C[j] - C[i], near))
                             for j in range(N) if j != i) if L is not None]
        if loses:
            try:
                poly = _parts(poly.difference(shapely.unary_union(loses)))
            except Exception:
                poly = None                        # the flat gap cap will cover it
        if poly is None:
            continue
        for q in ([poly] if poly.geom_type == "Polygon" else [x for x in poly.geoms if x.geom_type == "Polygon"]):
            if q.area >= min_area:
                faces.append((q, i))
    # NB: no "true min-envelope" second pass - with this cross plan the extended
    # planes of short walls cut across the building and the intersection form
    # empties every face (verified numerically). The strip overlap clip above is
    # the right model; leftovers near the inner corners are capped by the gap
    # pieces at eave height.
    try:
        gap = Q if not faces else Q.difference(shapely.unary_union([f[0] for f in faces]))
    except Exception:
        gap = Q
    if gap is not None and not gap.is_empty:
        pieces = [gap] if gap.geom_type == "Polygon" else ([x for x in gap.geoms if x.geom_type == "Polygon"] if hasattr(gap, "geoms") else [])
        for piece in pieces:
            if piece.area >= 0.02:                              # close even the pinholes in the valleys
                faces.append((piece, -1))
    # ridge: highest point over the faces' OWN planes (the all-planes min-envelope
    # dips below z because extended lines of short walls cut across the building)
    ridge, apex = z, None
    for poly, i in faces:
        if i < 0:
            continue
        for q in ([poly] if poly.geom_type == "Polygon" else list(poly.geoms)):
            for v in np.asarray(q.exterior.coords)[:, :2]:
                zv = float(C[i] + G[i] @ v)
                if zv > ridge:
                    ridge, apex = zv, v + off
    if apex is None:
        apex = np.array(Q.representative_point().coords[0], float) + off

    C_abs = C - G @ off                                        # plane heights in world coords
    for poly, i in faces:                                      # tile faces on their plane
        pw = shapely.affinity.translate(poly, off[0], off[1])
        if i >= 0:
            m.shape(mat, pw, (lambda xs, ys, i=i: C_abs[i] + G[i, 0] * xs + G[i, 1] * ys), _shade(color, .92))
        else:
            m.shape(mat, pw, z, color)
    band = shapely.affinity.translate(Q, off[0], off[1]).difference(P)   # soffit under the overhang
    if not band.is_empty:
        m.shape("wood", band, z - .02, _shade(color, .5))
    for i in range(n):                                         # fascia board at the eave edge
        p = np.asarray(pts[i], float)
        q = np.asarray(pts[(i + 1) % n], float)
        d = q - p
        L = math.hypot(*d)
        if L < 1e-6:
            continue
        d = d / L
        nrm = np.array([-d[1], d[0]])
        if P.contains(Point((p + q) / 2 + nrm * .06)):
            nrm = -nrm
        a, b = p + nrm * ov, q + nrm * ov
        m.quad("wood", (*a, z - .18), (*b, z - .18), (*b, z + .02), (*a, z + .02), _shade(color, .8))
    return ridge, apex


def _shade(hexcol, f):
    c = np.asarray([int(hexcol[k:k + 2], 16) for k in (1, 3, 5)], float) / 255 * f
    return tuple(np.clip(c, 0, 1))


def build(b, m, lod, r, P):
    pts = [tuple(p) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    gv = zg - z0
    cream = P.get("wall_color") or CREAM
    grey = P.get("accent") or GREY
    roofc = P.get("roof_color") or ROOF
    ws = [Wall(pts[i], pts[(i + 1) % len(pts)], z0, z1) for i in range(len(pts))]

    def OP(w, H, u, wd, h, d=.16):
        return Opening(u, zg + H - w.z0, wd, h, d)

    # ------------------------------------------------------------ LOD 2
    if lod == 2:
        m.prism("flat", pts, z0, zg + Z_G1, color=grey, top=False)
        m.prism("flat", pts, zg + Z_G1, z1, color=cream, top=False)
        m.prism("flat", Polygon(pts).buffer(0.14).exterior.coords[:-1], z1 - 0.5, z1 + 0.05, color=CORN, top=True)
        m.polygon("flat", pts, z1 + 0.06, color=_shade(roofc, .95))
        wN = ws[13]
        tri3(m, "flat", [wN.at(U_ENT - 3.2, gv + 10.9, 0.05), wN.at(U_ENT + 3.2, gv + 10.9, 0.05), wN.at(U_ENT, gv + 12.9, 0.05)], cream, tuple(wN.n))
        return

    # ------------------------------------------------------------ cornices / plinth
    m.prism("plaster", Polygon(pts).buffer(0.02).exterior.coords[:-1], z0, zg + 0.5, color=STONE, top=True)
    m.prism("plaster", Polygon(pts).buffer(0.14).exterior.coords[:-1], z1 - 0.55, z1 + 0.05, color=CORN, top=False)

    # ------------------------------------------------------------ north facade (Shipka)
    w = ws[13]
    wA = w.sub(0, w.L, z0, zg + Z_G1)
    wB = w.sub(0, w.L, zg + Z_G1, z1)
    n_bay = 14
    s = w.L / n_bay
    ent_bays = (8, 9)                                   # the two bays of the entrance
    opsA, opsB = [], []
    for k in range(n_bay):
        uc = (k + 0.5) * s
        if k not in ent_bays:
            opsA.append(OP(wA, 1.0, uc - 0.55, 1.1, 0.95))
            opsB.append(OP(wB, Z_S1 - Z_G1, uc - 0.75, 1.5, WH1))
        opsB.append(OP(wB, Z_S2 - Z_G1, uc - 0.65, 1.3, WH2))
    # entrance openings (in the grey band)
    for sg in (-1, 1):
        opsA.append(OP(wA, 0.35, U_ENT + sg * 1.8 - 0.75, 1.5, 3.4))   # door + transom
    opsA.append(OP(wA, 0.9, U_ENT - 0.7, 1.4, 2.6))                    # centre window
    m.wall("plaster", wA, opsA, color=grey)
    m.wall("plaster", wB, opsB, color=cream)
    # grey pilasters between the bays
    for k in range(n_bay + 1):
        if k == 9:
            continue
        uc = k * s
        m.block("plaster", w, uc - 0.28, gv + Z_ME, 0.56, z1 - zg - Z_ME - 0.9, 0, 0.07, grey)
        m.block("plaster", w, uc - 0.34, gv + z1 - zg - 1.0, 0.68, 0.24, 0, 0.1, grey)
    meander(m, w, 0.1, w.L - 0.1, gv + Z_G1, gv + Z_ME)
    m.block("plaster", w, 0.1, gv + Z_B2, w.L - 0.2, 0.3, 0, 0.05, grey)
    # windows
    for k in range(n_bay):
        uc = (k + 0.5) * s
        if k not in ent_bays:
            window(m, wB, uc - 0.75, Z_S1 - Z_G1, 1.5, WH1, lod, "dark", r, sill=True)
            m.panel("plaster", w, uc - 0.69, gv + Z_S1 + 0.06, 1.38, WH1 - 0.12, -0.03, GLASSD)  # dark glass, as in the photos
            if lod == 0:
                grille(m, w, uc - 0.75, gv + Z_S1, 1.5, WH1)
        window(m, wB, uc - 0.65, Z_S2 - Z_G1, 1.3, WH2, lod, "dark", r, sill=True)
        m.panel("plaster", w, uc - 0.59, gv + Z_S2 + 0.06, 1.18, WH2 - 0.12, -0.03, GLASSD)
        if lod == 0:
            grille(m, w, uc - 0.65, gv + Z_S2, 1.3, WH2)
    # small basement windows
    for k in range(n_bay):
        if k in ent_bays:
            continue
        uc = (k + 0.5) * s
        m.panel("concrete", w, uc - 0.62, gv + 0.93, 1.24, 0.12, 0.03, "#9a8f7f")
        if lod == 0:
            grille(m, w, uc - 0.5, gv + 1.05, 1.0, 0.95, n=0.05)

    # ---- entrance bay
    ue = U_ENT
    for sg in (-1, 1):                                       # bay frame pilasters
        m.block("plaster", w, ue + sg * 3.62 - 0.3, gv + 0.5, 0.6, z1 - zg - 1.5, 0, 0.1, grey)
        m.block("plaster", w, ue + sg * 3.62 - 0.38, gv + z1 - zg - 1.05, 0.76, 0.26, 0, 0.13, grey)
    for sg in (-1, 1):                                       # doors + transoms
        u0 = ue + sg * 1.8 - 0.75
        m.panel("door", w, u0 + 0.04, gv + 0.39, 1.42, 2.52, -0.05, DOOR)
        m.panel("metal", w, u0 + 0.04, gv + 0.39, 1.42, 0.3, -0.03, GOLD)             # kick plate
        for k in (-0.33, 0.33):
            disc(m, w, u0 + 0.75 + k, gv + 1.75, 0.12, 0.0, GOLD, mat="metal", segs=8)
        m.panel("glass", w, u0 + 0.06, gv + 3.0, 1.38, 0.7, -0.03, GLASSD)            # transom
        if lod == 0:
            grille(m, w, u0 + 0.06, gv + 3.0, 1.38, 0.7, n=0.02)
        m.block("plaster", w, u0 - 0.14, gv + 0.35, 0.14, 3.45, 0, 0.09, GREY_D)      # jambs
        m.block("plaster", w, u0 - 0.14, gv + 3.75, 1.78, 0.14, 0, 0.09, GREY_D)      # lintel
    # centre window with grille
    window(m, wA, U_ENT - 0.7, (zg + 0.9) - wA.z0, 1.4, 2.6, lod, "dark", r, sill=True)
    m.panel("plaster", w, U_ENT - 0.64, gv + 0.96, 1.28, 2.48, -0.03, GLASSD)
    if lod == 0:
        grille(m, w, U_ENT - 0.7, gv + 0.9, 1.4, 2.6)
    # medallion + pediment + wreaths
    disc(m, w, ue, gv + 4.55, 0.5, 0.08, WHITE)
    oval_ring(m, w, ue, gv + 4.55, 0.62, 0.62, 0.08, 0.06, 0.11, GOLD, segs=14)
    m.block("plaster", w, ue - 1.5, gv + 5.1, 3.0, 0.14, 0, 0.13, CORN)               # pediment shelf
    tri3(m, "plaster", [w.at(ue - 1.5, gv + 5.24, 0.03), w.at(ue + 1.5, gv + 5.24, 0.03), w.at(ue, gv + 6.35, 0.03)], grey, tuple(w.n))
    for sg in (1, -1):
        tri3(m, "plaster", [w.at(ue, gv + 6.35, 0.05), w.at(ue + sg * 1.5, gv + 5.24, 0.05), w.at(ue + sg * 1.28, gv + 5.24, 0.05)], CORN, tuple(w.n))
    for sg in (-1, 1):                                                            # laurel wreaths over the doors
        oval_ring(m, w, ue + sg * 2.55, gv + 4.7, 0.62, 0.45, 0.13, 0.04, 0.13, GREY_D, segs=12)
    # plaques + notice board + mailbox
    for sg in (-1, 1):
        m.quad("metal", w.at(ue + sg * 1.15 - 0.24, gv + 2.0, 0.06), w.at(ue + sg * 1.15 + 0.24, gv + 2.0, 0.06),
               w.at(ue + sg * 1.15 + 0.24, gv + 2.32, 0.06), w.at(ue + sg * 1.15 - 0.24, gv + 2.32, 0.06), GOLD)
    m.panel("sign", w, ue - 0.62, gv + 0.18, 1.24, 0.6, 0.06, "#dcd8cc")
    m.block("metal_dark", w, ue - 1.0, gv + 1.35, 0.34, 0.26, 0.02, 0.2, "#26282a")
    # steps
    for dd, hh in ((0.5, 0.17), (0.28, 0.17)):
        c = w.at(ue - 3.3, 0, 0.3)
        p = w.at(ue + 3.3, 0, 0.3 + dd)
        m.box("concrete", ((c[0] + p[0]) / 2, (c[1] + p[1]) / 2, zg - hh / 2 + 0.0), (6.6, dd * 2 + 0.6, hh), w.angle, STONE)
    # flag poles + flags: raked brackets (as in the photo), flags hang off the wall
    for sg, kind in ((-1, "it"), (1, "eu")):
        base = w.at(ue + sg * 4.3, gv + 3.6, 0.12)
        top = w.at(ue + sg * 5.2, gv + 9.7, 1.7)
        m.tube("metal_dark", [base, top], 0.035, 6, "#8d9094")
        flag(m, w, ue + sg * 4.9, gv + 9.5, kind, n=1.62)

    # ------------------------------------------------------------ garden (south) facade
    w = ws[3]
    wA = w.sub(0, w.L, z0, zg + Z_G1)
    wB = w.sub(0, w.L, zg + Z_G1, z1)
    n_bay = 9
    s = w.L / n_bay
    uc_c = 4.5 * s
    opsA, opsB = [], []
    for k in range(n_bay):
        uc = (k + 0.5) * s
        if k == 4:
            opsA.append(OP(wA, 0.35, uc - 0.8, 1.6, 2.5))                    # garden gate
            opsB.append(OP(wB, Z_S1 - Z_G1, uc - 0.75, 1.5, 2.9))             # French doors
        else:
            opsA.append(OP(wA, 0.8, uc - 0.6, 1.2, 2.3))
            opsB.append(OP(wB, Z_S1 - Z_G1, uc - 0.7, 1.4, 2.9))
        opsB.append(OP(wB, 8.15 - Z_G1, uc - 0.5, 1.0, 1.5))
    m.wall("plaster", wA, opsA, color=cream)
    m.wall("plaster", wB, opsB, color=cream)
    # rustication lines on the ground storey
    if lod == 0:
        for k in range(1, 8):
            m.block("plaster", w, 0.15, gv + k * 0.47, w.L - 0.3, 0.045, 0, 0.03, "#d8ccb2")
    # grey quoins at the corners
    for uc in (0.0, w.L - 0.5):
        m.block("plaster", w, uc, gv + 0.5, 0.5, z1 - zg - 1.4, 0, 0.06, CORN)
    for k in range(n_bay):
        uc = (k + 0.5) * s
        if k != 4:
            window(m, wB, uc - 0.7, Z_S1 - Z_G1, 1.4, 2.9, lod, "white", r, sill=True)
            if lod == 0:
                arch_win(m, w, uc, Z_S1, 1.4, 2.9 + 0.35, grey, gv, lod)      # grey surround over the head
        window(m, wB, uc - 0.5, 8.15 - Z_G1, 1.0, 1.5, lod, "white", r, sill=True)
        m.panel("concrete", w, uc - 0.68, gv + 0.72, 1.36, 0.1, 0.04, CORN)
        if lod == 0:
            grille(m, w, uc - 0.6, gv + 0.8, 1.2, 2.3, n=0.05)
    # central bay: balcony, French doors, curved baroque gable
    window(m, wB, uc_c - 0.75, Z_S1 - Z_G1, 1.5, 2.9, lod, "white", r, sill=False)
    m.block("plaster", w, uc_c - 1.3, gv + Z_S1 - 0.15, 2.6, 0.18, 0, 0.85, CORN)          # balcony slab
    if lod == 0:
        for k in range(9):
            u = uc_c - 1.2 + k * 0.3
            m.block("metal_dark", w, u - 0.02, gv + Z_S1 + 0.03, 0.04, 0.82, 0.85, 0.93, IRON)
        m.block("metal_dark", w, uc_c - 1.3, gv + Z_S1 + 0.83, 2.6, 0.06, 0.85, 0.95, IRON)
    cx, cy, R = uc_c, 7.45, 2.9                                                          # swan-neck gable
    for k in range(10):
        a0, a1 = math.pi * (0.1 + 0.8 * k / 10), math.pi * (0.1 + 0.8 * (k + 1) / 10)
        q = lambda rr, a, nn: w.at(cx + rr * math.cos(a), gv + cy + rr * math.sin(a), nn)
        m.quad("plaster", q(R + 0.4, a0, 0.02), q(R + 0.4, a1, 0.02), q(R + 0.04, a1, 0.02), q(R + 0.04, a0, 0.02), grey)
        m.quad("plaster", q(R + 0.4, a0, 0.02), q(R + 0.4, a1, 0.02), q(R + 0.4, a1, 0.15), q(R + 0.4, a0, 0.15), CORN)
    for sg in (-1, 1):
        disc(m, w, cx + sg * (R + 0.2) * math.cos(0.28), gv + cy + (R + 0.2) * math.sin(0.28), 0.22, 0.16, CORN, segs=8)
    disc(m, w, cx, gv + cy + R - 0.75, 0.4, 0.1, WHITE)
    oval_ring(m, w, cx, gv + cy + R - 0.75, 0.4, 0.4, 0.06, 0.08, 0.14, CORN, segs=12)
    px, py = w.at(cx, 0, 0.08)[:2]
    urn(m, px, py, zg + cy + R + 0.42, 1.0)
    # roof-line balustrade with urns
    m.block("plaster", w, 0.2, gv + z1 - zg - 0.5, w.L - 0.4, 0.1, 0, 0.16, CORN)
    nb = int((w.L - 0.8) / 0.65)
    for k in range(nb + 1):
        u = 0.4 + k * (w.L - 0.8) / nb
        m.block("plaster", w, u - 0.06, gv + z1 - zg - 0.4, 0.12, 0.42, 0.02, 0.14, CORN)
    m.block("plaster", w, 0.2, gv + z1 - zg + 0.02, w.L - 0.4, 0.12, 0, 0.18, CORN)
    for k in range(6):
        u = 1.5 + k * (w.L - 3.0) / 5
        px, py = w.at(u, 0, 0.09)[:2]
        urn(m, px, py, zg + z1 - zg + 0.14, 1.0)

    # ------------------------------------------------------------ other facades
    for i, w2 in enumerate(ws):
        if i in (3, 13) or w2.L < 2.4:
            continue
        if b.edges[i].get("party", 0) > 0.5:
            m.wall("plaster", w2, color="#ddd5c2")                                # party wall: bare
            continue
        wA = w2.sub(0, w2.L, z0, zg + Z_G1)
        wB = w2.sub(0, w2.L, zg + Z_G1, z1)
        nb = max(1, round(w2.L / 3.4))
        opsA, opsB = [], []
        for k in range(nb):
            uc = (k + 0.5) * w2.L / nb
            opsA.append(OP(wA, 1.0, uc - 0.5, 1.0, 0.95))
            opsB.append(OP(wB, Z_S1 - Z_G1, uc - 0.6, 1.2, 2.4))
            opsB.append(OP(wB, 8.25 - Z_G1, uc - 0.5, 1.0, 1.5))
        m.wall("plaster", wA, opsA, color=grey)
        m.wall("plaster", wB, opsB, color=cream)
        for k in range(nb):
            uc = (k + 0.5) * w2.L / nb
            window(m, wB, uc - 0.6, Z_S1 - Z_G1, 1.2, 2.4, lod, "dark", r, sill=True)
            window(m, wB, uc - 0.5, 8.25 - Z_G1, 1.0, 1.5, lod, "dark", r, sill=True)

    # ------------------------------------------------------------ roof
    ridge, apex = hip_roof(m, pts, z1, 24, 0.45, roofc)
    chx, chy = apex[0] + 1.6, apex[1] + 1.1                    # chimney near the ridge
    m.box("stone", (chx, chy, (z1 - 1.0 + ridge + 1.05) / 2), (0.9, 0.7, ridge + 1.05 - z1 + 1.0), 20, "#a08a76")
    m.box("stone", (chx, chy, ridge + 1.14), (1.1, 0.9, 0.18), 20, CORN)

    # gable dormers on the Shipka-side slope (photo 3): four along the north roof
    wN = ws[13]
    p13 = np.asarray(pts[13], float)
    d13 = np.asarray(wN.d)
    n13 = np.asarray(wN.n, float)
    t13 = math.tan(math.radians(24))
    def DP(uo, no, zz):
        q = p13 + d13 * uo + n13 * no
        return (q[0], q[1], zz)

    # photo 3: the dormers are prisms that PUNCH THROUGH the roof surface - the tile
    # strips beside each gable are the main roof plane itself. The box sinks into the
    # roof at the back; its front face emerges from the slope at mid-height.
    zb = z1 + 0.35                                             # buried bottom of the box
    zt = z1 + 2.45                                             # top of the box front face
    no_f = 0.45 - 1.05 / t13                                   # front face: roof cuts it at z1+1.05

    for kc in (2.5, 4.5, 6.5, 11.5):
        u = kc * wN.L / 14.0
        m.box("plaster", DP(u, no_f - 0.85, (zb + zt) / 2), (1.88, 1.7, zt - zb), wN.angle, cream)
        m.quad("plaster", DP(u - 0.66, no_f + 0.02, z1 + 1.20), DP(u + 0.66, no_f + 0.02, z1 + 1.20),
               DP(u + 0.66, no_f + 0.02, z1 + 2.35), DP(u - 0.66, no_f + 0.02, z1 + 2.35), WHITE)
        m.quad("plaster", DP(u - 0.52, no_f + 0.04, z1 + 1.26), DP(u + 0.52, no_f + 0.04, z1 + 1.26),
               DP(u + 0.52, no_f + 0.04, z1 + 2.25), DP(u - 0.52, no_f + 0.04, z1 + 2.25), DOOR)
        m.quad("glass", DP(u - 0.52, no_f + 0.06, z1 + 1.26), DP(u + 0.52, no_f + 0.06, z1 + 1.26),
               DP(u + 0.52, no_f + 0.06, z1 + 2.25), DP(u - 0.52, no_f + 0.06, z1 + 2.25), GLASSD)
        tri3(m, "plaster", [DP(u - 0.95, no_f + 0.02, zt - 0.05), DP(u + 0.95, no_f + 0.02, zt - 0.05),
                            DP(u, no_f + 0.02, z1 + 3.30)], cream, tuple(n13))