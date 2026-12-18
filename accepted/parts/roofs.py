"""Roofs: hipped and gabled roofs on any outline, and flat roofs with rooftop kit.

pitched_roof: the outline's edges are merged into eave lines; every roof face is the region where
its eave's plane  z = z + tan(pitch) * (distance to the eave line, lifted to pass just above the
wall top)  is the LOWEST of all eave planes. That lower envelope is continuous on any outline -
hips, valleys and ridges appear by themselves, with no holes and no flying parts, on rectangles,
L, T, U and slightly crooked (zigzag) outlines. Courtyards (b.holes) drain inwards the same way.
Gabled = the same machinery, but only the long sides of one or two rectangle parts act as eaves;
each part's faces are clipped to its own territory, the ends get plaster gable walls up to the
roof. U shapes, courtyards and other complex plans fall back to hipped. Returns the ridge z.

flat_roof: bitumen deck in two tones with strips, gravel margin, parapet with metal cap, vent shafts,
aerials, AC units, solar heaters. Works with b.ring + b.holes. The stair/lift house (one per ~20 m of
length, aligned with the longest edge) is built only when details=True AND the building has a storey
above ground to serve (levels >= 2, or wall height >= ~4.5 m): a 2.75 m hut on a 2.8 m garage is
impossible fabric, and details=False means the caller wants a plain roof (utility, tower, panel).

lod 0: everything. lod 1: stepped plain planes, no small parts. lod 2: one flat plane, <= 40 tris.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString

# ---------------------------------------------------------------- constants
SLAB = .13                       # roof slab thickness (vertical); soffits and gable tops hide in it
GUT_W, GUT_D = .12, .27          # gutter / fascia box: half width, depth below the eave
RIDGE_W, RIDGE_H = .15, .16      # ridge tile cover: half width, height above the roof
PAR_T = .30                      # parapet wall thickness
CAP_W = .44                      # parapet cap width (overhangs both sides)
STAIR_W, STAIR_D, STAIR_H = 3.2, 2.6, 2.75
VENT_H = .85
DECK = "#6b6862"                 # flat-roof bitumen deck: weathered grey (the old #4d4b47 read as a hole)
GRAV_W = 1.0                     # pale gravel ballast margin around the deck edge
PLASTER = ["#d8cdb4", "#cfc3a6", "#d9d2c3", "#d6bfa0", "#cdb3a0"]
BRICK_CH = ["#a75f47", "#b06a4e", "#9c5a44"]


# ---------------------------------------------------------------- small helpers
def _rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _shade(c, k):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v * k * 255))) for v in _rgb(c))


def _poly(ring, holes=()):
    return Polygon(np.asarray(ring, float), [np.asarray(h, float) for h in holes])


def _prep(P):
    """Valid single polygon, junk holes removed."""
    P = shapely.make_valid(P)
    if P.is_empty:
        return None
    if P.geom_type != "Polygon":
        ps = [g for g in P.geoms if g.geom_type == "Polygon" and shapely.area(g) > 4]
        if not ps:
            return None
        P = max(ps, key=shapely.area)
    holes = [Polygon(h).exterior for h in P.interiors if shapely.area(Polygon(h)) > .4]
    return Polygon(P.exterior, holes) if holes else Polygon(P.exterior)


def _polys(g):
    return [g] if g.geom_type == "Polygon" else [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]


def _verts(P):
    return np.vstack([np.asarray(r)[:, :2] for r in [P.exterior.coords] + [list(h.coords) for h in P.interiors]])


def _sarea(ring):
    """Signed area of a 2D point list (>0 = CCW)."""
    r = np.asarray(ring, float)[:, :2]
    return .5 * float(np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]))


def _ring_wall(m, mat, ring, z0, z1, color=None, flip=False):
    """Vertical wall along a ring (CCW ring -> faces out). flip points them inwards."""
    r = list(ring)
    if flip:
        r = r[::-1]
    for i in range(len(r)):
        p, q = r[i], r[(i + 1) % len(r)]
        if math.dist(p, q) > 1e-6:
            m.quad(mat, (*p, z0), (*q, z0), (*q, z1), (*p, z1), color)


def _band_box(u, s0, s1, R=300.):
    """Rectangle s0..s1 along unit u, R wide across."""
    n = np.array([-u[1], u[0]])
    return Polygon([u * s0 - n * R, u * s1 - n * R, u * s1 + n * R, u * s0 + n * R])


def _halfplane(g, c, R, near=None):
    """Big box covering ONLY the half-plane {g.p + c <= 0} (one side of the line).
    The box is anchored at the point of the line nearest to `near` - with absolute map
    coordinates the algebraic foot can sit kilometres away from the building."""
    l = math.hypot(*g) or 1e-9
    u = g / l
    w = np.array([-u[1], u[0]])
    p0 = -c / l * u                       # foot of the line: g.p0 + c = 0
    if near is not None:
        near = np.asarray(near, float)
        p0 = near - ((g @ near + c) / (l * l)) * g       # closest line point to `near`
    return Polygon([p0 + w * R, p0 - w * R, p0 - u * 2 * R - w * R, p0 - u * 2 * R + w * R])


# ---------------------------------------------------------------- eaves
def _eaves(P, minlen=.65, ang=math.radians(4), off=.14):
    """Merge near-collinear outline edges into eave lines.
    Each: p0 (2D), d (unit along), n (unit, into the building), span (s0, s1 along d from p0), L."""
    out = []
    for ring in [np.asarray(P.exterior.coords)[:-1]] + [np.asarray(h.coords)[:-1] for h in P.interiors]:
        n = len(ring)
        seg = []
        for i in range(n):
            p, q = ring[i], ring[(i + 1) % n]
            d = q - p
            L = math.hypot(*d)
            if L < 1e-6:
                seg.append(None)
                continue
            d = d / L
            nrm = np.array([-d[1], d[0]])
            if not P.contains(Point((p + q) / 2 + nrm * .06)):
                nrm = -nrm
            seg.append(dict(p=p, d=d, n=nrm, L=L))
        if all(s is None for s in seg):
            continue
        # break at a junction when the next segment does not continue the line
        brk = [True] * n
        for i in range(n):
            j = (i + 1) % n
            a, b = seg[i], seg[j]
            if a is None or b is None:
                continue
            if a["n"] @ b["n"] > math.cos(ang) and a["d"] @ b["d"] > .9993 and abs(a["n"] @ (b["p"] - a["p"])) < off:
                brk[j] = False
        starts = [i for i in range(n) if brk[i]]
        if not starts:
            groups = [[i] for i in range(n)]
        elif len(starts) == 1:
            groups = [list(range(n))]
        else:
            bounds = starts + [starts[0] + n]
            groups = [[(a + k) % n for k in range(b - a)] for a, b in zip(bounds[:-1], bounds[1:])]
        for g in groups:
            segs = [seg[i] for i in g if seg[i] is not None]
            if not segs:
                continue
            first, last = segs[0], segs[-1]
            L = sum(s["L"] for s in segs)
            if L < minlen:
                continue
            p0 = first["p"]
            d = first["d"]
            qend = last["p"] + last["d"] * last["L"]
            span = sorted([0., float((qend - p0) @ d)])
            out.append(dict(p0=p0, d=d, n=first["n"], span=tuple(span), L=L))
    return out


# ---------------------------------------------------------------- roof geometry
def _minplane(geom, xs, ys):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    return np.min(np.stack([geom["C"][k] + geom["G"][k, 0] * xs + geom["G"][k, 1] * ys for k in range(len(geom["G"]))]), 0)


def _isect(a, b):
    """Robust polygon intersection: GEOS throws on some near-degenerate overlays."""
    try:
        return a.intersection(b)
    except Exception:
        try:
            return shapely.make_valid(a).intersection(shapely.make_valid(b))
        except Exception:
            return a.buffer(0).intersection(b.buffer(0))


def _roof_geom(P, z, t, ov, sel=None, min_area=.04):
    """Lower envelope of the eave planes over Q = P.buffer(ov).
    Returns dict(faces=[(poly, plane_idx)], G, C, E, Q, ridge) or None.

    Each face is the EXACT region where its plane is the lowest of all eave planes over Q:
    Q clipped by one half-plane per rival plane (planes are linear, so {plane_i <= plane_j}
    is a half-plane). No face can then rise outside its own plane's contributing region -
    which is what made old band-clipping extrapolate one face's plane 14 m over an L-plan -
    and hips, valleys and ridges appear by themselves on any outline."""
    E = _eaves(P)
    if not E:
        return None
    Q = P.buffer(ov, join_style=2, mitre_limit=3.)
    if not Q.is_valid:
        Q = shapely.make_valid(Q)
    if Q.is_empty or shapely.area(Q) < .5:
        return None
    x0, y0, x1, y1 = Q.bounds
    R = math.hypot(x1 - x0, y1 - y0) * 1.5 + 60
    # Every plane is lifted so the sheet meets its eave line t*ov above the wall top (the wood
    # fascia bridges that band); no plane can then dip below z anywhere over P, not even where
    # it runs past the end of its eave under a neighbouring part of the outline.
    lift = np.full(len(E), ov)
    G = t * np.array([e["n"] for e in E])
    C = z + t * lift - np.einsum("ij,ij->i", G, np.array([e["p0"] for e in E]))
    if sel is not None:
        G, C, E = G[sel], C[sel], [E[i] for i in sel]
    N = len(E)
    # Plane height at the 4 corners of Q's bounding box. Planes are linear, so these bound the
    # planes over all of Q: a rival that is lower (or higher) at every corner never cuts (or is
    # never cut by) this face inside Q.
    ZC = C[:, None] + (np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]) @ G.T).T
    seen, faces = set(), []
    qp = Q.representative_point()
    near = np.array([qp.x, qp.y])       # anchors the half-plane boxes next to Q, not kilometres away
    for i in range(N):
        key = (round(float(G[i, 0]), 6), round(float(G[i, 1]), 6), round(float(C[i]), 6))
        if key in seen:
            continue                                      # same plane as an earlier eave: no twin surface
        seen.add(key)
        if np.all(ZC < ZC[i] - 1e-9, axis=1).any():
            continue                                      # some rival plane is lower over all of Q
        poly = Q
        for j in range(N):
            if i == j or np.all(ZC[j] > ZC[i] + 1e-9):
                continue                                  # j is never lower than i inside Q
            g = G[i] - G[j]
            if math.hypot(*g) < 1e-9:
                continue                                  # parallel: the corner test already decided it
            poly = _isect(poly, _halfplane(g, C[i] - C[j], R, near))
            if poly.is_empty:
                break
        for q in _polys(poly):
            if shapely.area(q) >= min_area:
                faces.append((q, i))
    # Safety net: numerical slivers of Q that no region reached go to the lowest plane there.
    if faces:
        try:
            gap = Q.difference(shapely.unary_union([f[0] for f in faces]))
        except Exception:
            gap = None
        if gap is not None and not gap.is_empty:
            for piece in _polys(gap):
                if shapely.area(piece) < min_area:
                    continue
                pt = piece.representative_point()
                pv = np.array([pt.x, pt.y])
                faces.append((piece, int(np.argmin(C + G @ pv))))
    if not faces:
        return None
    ridge = z + .05
    for poly, i in faces:
        cs = np.vstack([np.asarray(q.exterior.coords)[:, :2] for q in ([poly] if poly.geom_type == "Polygon" else _polys(poly))])
        # envelope value at each vertex, not plane i's value: a safety-net piece is labelled by its
        # centroid's plane, and that plane can run far above the roof at the piece's far corners
        ridge = max(ridge, float((cs @ G.T + C).min(axis=1).max()))
    return dict(faces=faces, G=G, C=C, E=E, Q=Q, ridge=ridge)

# ---------------------------------------------------------------- ridge / hip covers
def _ridge_segs(geom):
    """Boundary segments shared by two faces where both faces slope down away from the line."""
    G, C, faces = geom["G"], geom["C"], geom["faces"]
    seg = {}
    for fi, (poly, i) in enumerate(faces):
        for q in ([poly] if poly.geom_type == "Polygon" else _polys(poly)):
            for ring in [q.exterior] + list(q.interiors):
                cs = list(ring.coords)
                for a, b in zip(cs, cs[1:]):
                    a = np.array(a[:2], float)
                    b = np.array(b[:2], float)
                    if math.dist(a, b) < .22:
                        continue
                    key = tuple(sorted([tuple(np.round(a, 3)), tuple(np.round(b, 3))]))
                    seg.setdefault(key, []).append((fi, i))
    out = []
    for key, lst in seg.items():
        if len(lst) != 2 or lst[0][0] == lst[1][0]:
            continue
        (fi, i), (fj, j) = lst
        a, b = np.array(key[0]), np.array(key[1])
        d = b - a
        d = d / (math.hypot(*d) or 1e-9)
        nr = np.array([-d[1], d[0]])
        mid = (a + b) / 2
        ok = True
        for (fi2, ii) in ((fi, i), (fj, j)):
            poly = faces[fi2][0]
            p = next((mid + nr * .07 * s for s in (1, -1) if shapely.contains(poly, Point(mid + nr * .07 * s))), None)
            if p is None or C[ii] + G[ii] @ p >= C[ii] + G[ii] @ mid - 1e-6:
                ok = False
                break
        if ok:
            out.append((a, b, i))
    return out


def _merge_segs(segs):
    """Collinear segments -> polylines [(p0, p1, plane_idx)]. The plane index stays in the key so a
    degenerate line shared by two different face pairs is never swept at the wrong plane's height."""
    groups = {}
    for a, b, i in segs:
        d = b - a
        d = d / (math.hypot(*d) or 1e-9)
        if d[0] < -1e-9 or (abs(d[0]) < 1e-9 and d[1] < 0):
            d = -d
        po = a - (a @ d) * d
        key = (round(float(d[0]), 2), round(float(d[1]), 2), round(float(po[0]), 2), round(float(po[1]), 2), i)
        groups.setdefault(key, []).append((a, b, i, d))
    out = []
    for lst in groups.values():
        d, i0 = lst[0][3], lst[0][2]
        po = lst[0][0] - (lst[0][0] @ d) * d
        ivs = sorted([(min(a @ d, b @ d), max(a @ d, b @ d)) for a, b, _, _ in lst])
        merged = [list(ivs[0])]
        for iv in ivs[1:]:
            if iv[0] <= merged[-1][1] + .08:
                merged[-1][1] = max(merged[-1][1], iv[1])
            else:
                merged.append(list(iv))
        for s0, s1 in merged:
            if s1 - s0 < .35:
                continue
            out.append((d * s0 + po, d * s1 + po, i0))
    return out


# ---------------------------------------------------------------- gabled decomposition
def _rect_parts(P):
    """If P is one rectangle or an L/T union of two: [rect polygons]. Else None."""
    if P.interiors:
        return None
    Ps = P.simplify(.1)
    H = Ps.convex_hull.simplify(.12)
    if H.geom_type == "Polygon" and len(H.exterior.coords) - 1 == 4 and \
       shapely.area(Ps.symmetric_difference(H)) < .02 * shapely.area(Ps):
        return [H]
    # L / T: cut along a line through the concave vertex(ies)
    V = np.asarray(Ps.exterior.coords)[:-1]
    n = len(V)
    conc = []
    for i in range(n):
        a, b, c = V[(i - 1) % n], V[i], V[(i + 1) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if cr < -1e-6:                      # CCW ring -> reflex vertex here
            conc.append((V[i], V[(i + 1) % n] - V[i], V[(i - 1) % n] - V[i]))
    if not conc:
        return None
    cands = []
    for v, e1, e2 in conc:
        for e in (e1, e2):
            e = e / (math.hypot(*e) or 1e-9)
            cands.append(LineString([v - e * 500, v + e * 500]))
    if len(conc) == 2:
        v1, v2 = conc[0][0], conc[1][0]
        d = v2 - v1
        d = d / (math.hypot(*d) or 1e-9)
        cands.append(LineString([v1 - d * 500, v1 + d * 500]))
    for line in cands:
        cut = shapely.split(Ps, line)
        parts = [q for q in _polys(cut) if shapely.area(q) > 4]
        if len(parts) != 2:
            continue
        rects, ok = [], True
        for q in parts:
            h = q.convex_hull.simplify(.12)
            if h.geom_type != "Polygon" or len(h.exterior.coords) - 1 != 4 or \
               shapely.area(q.symmetric_difference(h)) > .04 * shapely.area(q):
                ok = False
                break
            rects.append(h)
        if ok:
            return rects
    return None


def _gable_arms(P, E):
    """Match each rect part's long sides to merged eaves.
    Returns (arms=[(rect, (eave_a, eave_b))], ends=[(p0, d, span, outward)]) or None."""
    rects = _rect_parts(P)
    if not rects:
        return None
    arms, ends, used = [], [], set()
    for R in rects:
        cs = list(R.exterior.coords)[:-1]
        edges = []
        for i in range(len(cs)):
            p, q = np.array(cs[i], float), np.array(cs[(i + 1) % len(cs)], float)
            edges.append((p, q, q - p, math.hypot(*(q - p))))
        edges.sort(key=lambda e: -e[3])
        sel = []
        for p, q, d, L in edges[:2]:                      # long sides = eaves
            du = d / (math.hypot(*d) or 1e-9)
            nrm = np.array([-du[1], du[0]])
            if not P.contains(Point((p + q) / 2 + nrm * .2)):
                nrm = -nrm
            hit = None
            for k, e in enumerate(E):
                if k in used:
                    continue
                if abs(e["n"] @ nrm) > .995 and abs(e["d"] @ du) > .995 and abs(e["n"] @ (p - e["p0"])) < .18:
                    hit = k
                    break
            if hit is None:
                return None
            used.add(hit)
            sel.append(hit)
        arms.append((R, tuple(sorted(sel))))
        for p, q, d, L in edges[2:]:                      # short sides = gable ends
            du = d / (math.hypot(*d) or 1e-9)
            nrm = np.array([-du[1], du[0]])
            if not P.contains(Point((p + q) / 2 + nrm * .2)):
                nrm = -nrm
            if P.boundary.distance(Point((p + q) / 2)) > .3:
                continue                                  # cut line, not on the outline
            ends.append((p, du, (0., float(L)), -nrm))
    return (arms, ends) if arms else None


def _gable_geom(P, z, t, ov, arms):
    """Gable roof: per part, the two long-side planes; faces clipped to the part's territory so a
    part's planes never dip under a neighbouring part. Returns geom dict or None."""
    got = _roof_geom(P, z, t, ov)
    if got is None:
        return None
    Q = got["Q"]
    x0, y0, x1, y1 = Q.bounds
    R = math.hypot(x1 - x0, y1 - y0) * 1.5 + 60
    G, C, E = got["G"], got["C"], got["E"]
    qp = Q.representative_point()
    near = np.array([qp.x, qp.y])
    faces, terrs = [], []
    for k, (rect, pair) in enumerate(arms):
        Qi = rect.buffer(ov + .25, join_style=2, mitre_limit=3.)
        terr = Q.intersection(Qi)
        for j, (rect2, _) in enumerate(arms):
            if j != k:
                terr = terr.difference(rect2)
        for j2 in range(k):
            terr = terr.difference(terrs[j2])
        terrs.append(terr)
        ia, ib = pair
        for i, o in ((ia, ib), (ib, ia)):
            g = G[i] - G[o]
            c = C[i] - C[o]
            poly = terr.intersection(_halfplane(g, c, R, near)) if math.hypot(*g) > 1e-9 else terr
            for q in _polys(poly):
                if shapely.area(q) >= .04:
                    faces.append((q, i))
    if not faces:
        return None
    ridge = z + .05
    for poly, i in faces:
        cs = np.vstack([np.asarray(q.exterior.coords)[:, :2] for q in ([poly] if poly.geom_type == "Polygon" else _polys(poly))])
        ridge = max(ridge, float((cs @ G[i] + C[i]).max()))
    out = dict(got)
    out.update(faces=faces, ridge=ridge, arms=[pair for _, pair in arms])
    return out


def _gable_walls(m, geom, ends, z, r):
    """Vertical plaster strips on the outline, from the wall top up to (just under) the roof."""
    col = r.choice(PLASTER)
    G, C, arms = geom["G"], geom["C"], geom.get("arms") or []

    def top(p):
        h = z + .03
        for pair in (arms or [None]):
            if pair is None:
                h = max(h, float(_minplane(geom, p[0], p[1])) - .04)
            else:
                h = max(h, min(C[pair[0]] + G[pair[0]] @ p, C[pair[1]] + G[pair[1]] @ p) - .04)
        return h

    K = 6
    for p0, d, span, outward in ends:
        pts = []
        for k in range(K + 1):
            s = span[0] + (span[1] - span[0]) * k / K
            p = p0 + d * s
            pts.append((p, top(p)))
        cross = d[0] * outward[1] - d[1] * outward[0]
        for (p, tp), (q, tq) in zip(pts, pts[1:]):
            if cross < 0:                               # winding so the face looks outwards
                a, ha, b, hb = p, tp, q, tq
            else:
                a, ha, b, hb = q, tq, p, tp
            m.quad("plaster", (*a, z), (*b, z), (*b, hb), (*a, ha), col)


def _fascia(m, geom, P, z, color, ends=()):
    """Vertical strip on the outline from the wall top up to the roof sheet - closes the gap where
    lifted eave planes leave the sheet above the wall top. Skipped at gable ends (walls there)."""
    rings = [np.asarray(P.exterior.coords)[:-1]] + [np.asarray(h.coords)[:-1] for h in P.interiors]
    for ri, ring in enumerate(rings):
        rr = ring if ri == 0 or _sarea(ring) < 0 else ring[::-1]
        for i in range(len(rr)):
            a, b = rr[i], rr[(i + 1) % len(rr)]
            L = math.hypot(*(b - a))
            if L < 1e-6:
                continue
            u = (b - a) / L
            nseg = max(1, int(math.ceil(L / 1.1)))
            for k in range(nseg):
                p = a + u * (L * k / nseg)
                q = a + u * (L * (k + 1) / nseg)
                mid = (p + q) / 2
                if any(abs(e[3] @ (mid - e[0])) < .18 and e[1] @ (mid - e[0]) > -.2 and e[1] @ (mid - e[0]) < (e[2][1] - e[2][0]) + .2
                       for e in ends):
                    continue
                tp = max(float(_minplane(geom, p[0], p[1])) - .025, z + .02)
                tq = max(float(_minplane(geom, q[0], q[1])) - .025, z + .02)
                if max(tp, tq) - z < .03:
                    continue
                m.quad("wood", (*p, z), (*q, z), (*q, tq), (*p, tp), _shade(color, .5))


# ---------------------------------------------------------------- roof kit
def _chimney(m, geom, r, z):
    poly, i = max(geom["faces"], key=lambda f: shapely.area(f[0]))
    x0, y0, x1, y1 = poly.bounds
    p = None
    for _ in range(20):
        q = np.array([x0 + (x1 - x0) * r.random(), y0 + (y1 - y0) * r.random()])
        if shapely.contains(poly, Point(q)) and poly.boundary.distance(Point(q)) > .95:
            p = q
            break
    if p is None:
        rp = poly.representative_point()
        p = np.array([rp.x, rp.y])
    G, C = geom["G"], geom["C"]
    zc = C[i] + G[i] @ p
    top = max(zc + .9, geom["ridge"] + r.uniform(.15, .55))
    ang = math.degrees(math.atan2(geom["E"][i]["d"][1], geom["E"][i]["d"][0]))
    w, dp = .8, .6
    mat, col = ("brick", r.choice(BRICK_CH)) if r.random() < .6 else ("plaster", "#c9c1b2")
    m.box(mat, (p[0], p[1], (zc - .55 + top) / 2), (w, dp, top - (zc - .55)), ang, col)
    m.box("concrete", (p[0], p[1], top + .05), (w + .18, dp + .18, .12), ang, "#a6a29a")
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for k in (-1, 1):
        m.box("brick", (p[0] + ca * k * .19, p[1] + sa * k * .19, top + .25), (.17, .17, .28), ang, "#b06a4e")


def _dormer(m, geom, r, color):
    """One gable dormer on the largest face. Returns False if it does not fit."""
    poly, i = max(geom["faces"], key=lambda f: shapely.area(f[0]))
    if shapely.area(poly) < 10:
        return False
    e = geom["E"][i]
    G, C = geom["G"], geom["C"]
    plane = lambda p: C[i] + G[i] @ np.asarray(p, float)
    run = max(float(((np.asarray(poly.exterior.coords)[:, :2] - e["p0"]) @ e["n"]).max()), 1.)
    W, D = 1.7, 1.9
    nd = min(run * .45, run - D / 2 - .25)
    if nd < D / 2 + .25:
        return False
    uc = e["span"][0] + (e["span"][1] - e["span"][0]) * r.uniform(.3, .7)
    cen = e["p0"] + e["d"] * uc + e["n"] * nd
    a, n = e["d"], e["n"]
    corners = [cen + a * sa_ * W / 2 + n * sb_ * D / 2 for sa_ in (-1, 1) for sb_ in (-1, 1)]
    if not all(shapely.contains(poly, Point(c)) for c in corners):
        return False
    front, back = cen - n * D / 2, cen + n * D / 2
    z_side = plane(cen - n * D / 2 - a * W / 2) + 1.12
    z_ridge = z_side + .62
    z_base = min(plane(cen - n * D / 2 - a * W / 2), plane(cen - n * D / 2 + a * W / 2),
                 plane(cen + n * D / 2 - a * W / 2), plane(cen + n * D / 2 + a * W / 2)) - .3
    P3 = lambda al, bb, zz: np.array([cen[0] + a[0] * al + n[0] * bb, cen[1] + a[1] * al + n[1] * bb, zz])
    col = r.choice(PLASTER)
    # front wall with window (Wall local frame: u along, v up from z0, n out = down-slope)
    from ks import Wall, Opening
    w = Wall(cen - a * W / 2 - n * D / 2, cen + a * W / 2 - n * D / 2, z_base, z_side)
    w.n = -n                                      # face down-slope (outwards)
    wo = w.sub(0, W, z_base, z_side)
    m.wall("plaster", wo, [Opening(W / 2 - .4, z_side - z_base - 1.32, .8, 1.0, depth=.1)], color=col)
    m.panel("glass", wo, W / 2 - .38, z_side - z_base - 1.3, .76, .96, n=-.09, color="#2b3941")
    m.panel("plaster", wo, W / 2 - .46, z_side - z_base - 1.4, .92, .08, n=.02, color=_shade(col, .8))
    # front gable triangle
    m.tri("plaster", [P3(-W / 2, -D / 2, z_side), P3(W / 2, -D / 2, z_side), P3(0, -D / 2, z_ridge)], None, col)
    # side walls and slopes
    for s in (-1, 1):
        m.quad("plaster", P3(s * W / 2, -D / 2, z_base), P3(s * W / 2, D / 2, z_base),
               P3(s * W / 2, D / 2, z_side), P3(s * W / 2, -D / 2, z_side), col)
        m.quad("roof_tile", P3(s * W / 2, -D / 2, z_side), P3(s * W / 2, D / 2, z_side),
               P3(0, D / 2, z_ridge), P3(0, -D / 2, z_ridge), _shade(color, .96))
    return True


def _roof_window(m, geom, r):
    """A flush roof window on a random face."""
    big = [f for f in geom["faces"] if shapely.area(f[0]) > 6]
    if not big:
        return
    poly, i = max(big, key=lambda f: shapely.area(f[0]))
    e = geom["E"][i]
    G, C = geom["G"], geom["C"]
    run = max(float(((np.asarray(poly.exterior.coords)[:, :2] - e["p0"]) @ e["n"]).max()), 1.)
    uc = e["span"][0] + (e["span"][1] - e["span"][0]) * r.uniform(.2, .8)
    cen = e["p0"] + e["d"] * uc + e["n"] * min(run * .55, run - .9)
    a, n = e["d"], e["n"]
    W, S, H = .78, 1.18, .17
    cs = [cen - a * W / 2 - n * S / 2, cen + a * W / 2 - n * S / 2, cen + a * W / 2 + n * S / 2, cen - a * W / 2 + n * S / 2]
    if not all(shapely.contains(poly, Point(c)) for c in cs):
        return
    zs = [C[i] + G[i] @ c for c in cs]
    for k in range(4):
        p, q = cs[k], cs[(k + 1) % 4]
        m.quad("metal", (*p, zs[k]), (*q, zs[(k + 1) % 4]), (*q, zs[(k + 1) % 4] + H), (*p, zs[k] + H), "#8f9296")
    iw = .08
    ic = [c + (cen - c) / max(math.hypot(*(cen - c)), 1e-9) * -iw for c in cs]
    for k in range(4):
        p, q = ic[k], ic[(k + 1) % 4]
        zp = C[i] + G[i] @ p + H
        zq = C[i] + G[i] @ q + H
        m.quad("metal", (*p, zp), (*q, zq), (*q, zq - .02), (*p, zp - .02), "#9a9da1")
    m.quad("glass", (*ic[0], C[i] + G[i] @ ic[0] + H - .06), (*ic[1], C[i] + G[i] @ ic[1] + H - .06),
           (*ic[2], C[i] + G[i] @ ic[2] + H - .06), (*ic[3], C[i] + G[i] @ ic[3] + H - .06), color="#2c3a43")


# ---------------------------------------------------------------- pitched roof, main
def _h(b, t=0.0, kind="house"):
    """Footprint helper kept for gen/arch/* imports: the building polygon,
    offset outward (+t) or inward (-t) metres, mitred."""
    P = b.ring if hasattr(b, "ring") else b.poly()
    P = shapely.Polygon(P)
    if t:
        P = P.buffer(t, join_style=2, mitre_limit=3)
    return P


class Bld:
    """Minimal stand-in for a ks.data.Building (lets the part be tested without data)."""
    def __init__(self, ring, z0=0., z1=8., zg=None, holes=None):
        self.ring = [(float(x), float(y)) for x, y in ring]
        self.z0 = float(z0)
        self.z1 = float(z1)
        self.zg = float(z1 - 3) if zg is None else float(zg)
        self.holes = holes or []
        self.id = 'demo'
        self.area = shapely.area(Polygon(self.ring))
        self.box = [10., 10.]

    def main_edge(self):
        return dict(normal=[0., -1.])


def pitched_roof(m, b, z, lod, r, kind="hipped", pitch=30, overhang=.5, color="#9a4f3a", dormers=0, chimneys=1):
    """Hipped / gabled roof on b.ring (+holes). Returns the ridge z."""
    try:
        return _pitched(m, b, z, lod, r, kind, pitch, overhang, color, dormers, chimneys)
    except Exception:
        m.polygon("roof_tile" if lod < 2 else "flat", b.ring, z, b.holes, color)
        return z + 1.


def _ring_runs(ring, ends):
    """Split a closed ring into open runs of points that are NOT at a gable end."""
    near = [any(abs(e[3] @ (p - e[0])) < .35 and -.35 <= e[1] @ (p - e[0]) <= (e[2][1] - e[2][0]) + .35
                for e in ends) for p in ring]
    n = len(ring)
    if not any(near):
        return [list(ring)]
    if all(near):
        return []
    i = near.index(False)
    runs, cur = [], []
    for k in range(n):
        f = near[(i + k) % n]
        if f:
            cur.append(ring[(i + k) % n])
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    return runs


def _pitched(m, b, z, lod, r, kind, pitch, overhang, color, dormers, chimneys):
    P = _prep(_poly(b.ring, b.holes))
    if P is None:
        m.polygon("roof_tile" if lod < 2 else "flat", b.ring, z, b.holes, color)
        return z + 1.
    t = math.tan(math.radians(max(10, min(60, pitch))))
    ov = overhang if lod < 2 else 0.
    geom = _roof_geom(P, z, t, ov)
    if geom is None:
        m.polygon("roof_tile" if lod < 2 else "flat", b.ring, z, b.holes, color)
        return z + 1.
    ends = []
    if kind == "gabled" and lod < 2:
        got = _gable_arms(P, geom["E"])
        if got:
            arms, ends = got
            g2 = _gable_geom(P, z, t, ov, arms)
            if g2:
                geom = g2
    if lod >= 1:
        # cheap: stepped plain planes
        N = 3 if lod == 1 else 1
        D = min(b.box) / 2 + ov
        mat = "roof_tile" if lod == 1 else "flat"
        prev = geom["Q"]
        m.shape("wood" if lod == 1 else "flat", P, z - .02, "#8a7a68", up=False)
        for k in range(1, N + 1):
            q = prev.buffer(-D * k / (N + .4), join_style=2)
            if q.is_empty:
                break
            zz = z + D * k / (N + .4) * t
            m.shape(mat, prev.difference(q), zz, color)
            prev = q
        m.shape(mat, prev, z + D * (N + 1) / (N + .4) * t, color)
        return z + D * (N + 1) / (N + .4) * t
    # ---- lod 0
    G, C = geom["G"], geom["C"]
    for poly, i in geom["faces"]:
        m.shape("roof_tile", poly, lambda xs, ys, i=i: C[i] + G[i, 0] * xs + G[i, 1] * ys, color)
    # soffit under the overhang band
    band = geom["Q"].difference(P)
    m.shape("wood", band, lambda xs, ys: _minplane(geom, xs, ys) - SLAB, _shade(color, .55), up=False)
    # gutter / fascia box around every eave ring (at gable ends: barge, no gutter)
    rings = []
    for q in [geom["Q"]] + (_polys(geom["Q"])[1:] if geom["Q"].geom_type != "Polygon" else []):
        rings.append(list(np.asarray(q.exterior.simplify(.05).coords)[:-1]))
        rings += [list(np.asarray(h.simplify(.05).coords)[:-1]) for h in q.interiors]
    for ring in rings:
        if len(ring) < 3:
            continue
        runs = [ring] if not ends else _ring_runs(ring, ends)
        for run in runs:
            if len(run) < 2:
                continue
            m.sweep("metal_dark", [(-GUT_W, .03), (-GUT_W, -GUT_D), (GUT_W, -GUT_D), (GUT_W, .03)], run,
                    z=lambda xs, ys: _minplane(geom, xs, ys) - .02, closed=not ends, color="#66696d")
    # fascia strips where lifted planes leave a gap above the wall top
    _fascia(m, geom, P, z, color, ends)
    # ridge / hip tile covers
    for p0, p1, i in _merge_segs(_ridge_segs(geom)):
        m.sweep("roof_tile", [(-RIDGE_W, -.03), (0, RIDGE_H), (RIDGE_W, -.03)], [p0, p1],
                z=lambda xs, ys, i=i: C[i] + G[i, 0] * xs + G[i, 1] * ys - .02, color=_shade(color, .8))
    if ends:
        _gable_walls(m, geom, ends, z, r)
    if dormers:
        for _ in range(dormers):
            if not _dormer(m, geom, r, color):
                break
    if b.area > 60:
        for _ in range(r.randint(0, 2)):
            _roof_window(m, geom, r)
    for _ in range(chimneys if chimneys > 0 else 0):
        _chimney(m, geom, r, z)
    return geom["ridge"]


# ---------------------------------------------------------------- flat roof
def _q(m, mat, a, b, c, d, color, up=True):
    """Quad with the winding fixed so its normal points up (or down)."""
    a, b, c, d = map(np.asarray, (a, b, c, d))
    n = np.cross(b - a, c - a)
    if (n[2] < 0) == up:
        m.quad(mat, a, d, c, b, color)
    else:
        m.quad(mat, a, b, c, d, color)


def _parapet(m, P, z, h, r):
    """Parapet wall + metal cap swept around every ring of P."""
    col = r.choice(PLASTER)
    t = PAR_T / 2
    rings = [np.asarray(P.exterior.simplify(.08).coords)[:-1]]
    rings += [np.asarray(hh.simplify(.08).coords)[:-1] for hh in P.interiors]
    for ring in rings:
        if len(ring) < 3:
            continue
        m.sweep("plaster", [(-t, 0.), (-t, h), (t, h), (t, 0.)], ring, z + .0, closed=True, color=col)
        m.sweep("metal_dark", [(-CAP_W / 2, h - .02), (-CAP_W / 2, h + .045), (CAP_W / 2, h + .045), (CAP_W / 2, h - .02)],
                ring, z, closed=True, color="#5c5f63")


def _strips(m, inner, z, direction, color):
    """Bitumen seam strips across the deck, running with the main edge."""
    u = np.asarray(direction, float)
    u = u / (np.linalg.norm(u) or 1)
    n = np.array([-u[1], u[0]])
    cx, cy = inner.centroid.x, inner.centroid.y
    x0, y0, x1, y1 = inner.bounds
    rad = math.hypot(x1 - x0, y1 - y0)
    step = 1.7
    for k in range(int(-rad / step), int(rad / step) + 1):
        s = k * step
        c = np.array([cx, cy]) + n * s
        line = LineString([c - u * rad * 1.5, c + u * rad * 1.5])
        seg = inner.intersection(line)
        if seg.is_empty or seg.geom_type not in ("LineString", "MultiLineString"):
            continue
        for part in (seg.geoms if seg.geom_type == "MultiLineString" else [seg]):
                cs = np.asarray(part.coords)
                if len(cs) < 2 or math.dist(cs[0], cs[-1]) < 1.2:
                    continue
                a, b = cs[0], cs[-1]
                w = n * .045
                zz = z + .045
                _q(m, "roof_bitumen", np.array([*(a - w), zz]), np.array([*(b - w), zz]),
                   np.array([*(b + w), zz]), np.array([*(a + w), zz]), _shade(color, 1.22))


def _stair_ok(b):
    """True when the building has a storey above ground for a stair / lift house to serve.
    A 3.2 x 2.6 x 2.75 m plaster hut on a 2.8 m garage reads as a tower on a shed, so flat_roof
    builds it only where there is a flat above whose users would climb to the roof."""
    lv = getattr(b, "levels", None)
    if lv:
        return lv >= 2
    h = getattr(b, "height", None)
    if h:
        return h >= 4.5
    z0, z1 = getattr(b, "z0", None), getattr(b, "z1", None)
    if z0 is not None and z1 is not None:
        return z1 - z0 >= 4.5
    return True                     # height unknown (plain shims of tall buildings): keep it


def _stairhouse(m, P, z, r):
    """Stair / lift house on the roof, one per ~20 m, aligned with the longest edge, door facing the edge.
    Callers gate this on _stair_ok(b) - a real Building needs storeys above for it to make sense."""
    from ks import Wall, Opening
    cs = np.asarray(P.exterior.simplify(.1).coords)[:-1]
    best, bl = None, 0.
    for i in range(len(cs)):
        a, b = cs[i], cs[(i + 1) % len(cs)]
        L = math.dist(a, b)
        if L > bl:
            best, bl = (np.asarray(a, float), np.asarray(b, float)), L
    if best is None or bl < 5.:
        return
    a, b = best
    d = (b - a) / bl
    n_in = np.array([-d[1], d[0]])
    if not P.contains(Point((a + b) / 2 + n_in * .3)):
        n_in = -n_in
    n_st = max(1, round(bl / 20.))
    col = r.choice(PLASTER)
    for k in range(n_st):
        uc = bl * (k + .5) / n_st + r.uniform(-1.5, 1.5)
        uc = min(max(uc, STAIR_W / 2 + 1.2), bl - STAIR_W / 2 - 1.2)
        cen = a + d * uc + n_in * (STAIR_D / 2 + .55)
        ang = math.degrees(math.atan2(d[1], d[0]))
        if not all(shapely.contains(P.buffer(-.38), Point(*c))
                   for c in [cen + d * sx * STAIR_W / 2 + n_in * sy * STAIR_D / 2 for sx in (-1, 1) for sy in (-1, 1)]):
            rp = P.representative_point()
            cen = np.array([rp.x, rp.y])
        m.box("plaster", (cen[0], cen[1], z + STAIR_H / 2), (STAIR_W, STAIR_D, STAIR_H), ang, col)
        m.box("concrete", (cen[0], cen[1], z + STAIR_H + .045), (STAIR_W + .12, STAIR_D + .12, .09), ang, "#a8a49b")
        # door on the face towards the edge
        out = -n_in
        fp = cen + out * (STAIR_D / 2)
        p, q = fp - d * (STAIR_W / 2 - .12), fp + d * (STAIR_W / 2 - .12)
        w = Wall(p + out * .03, q + out * .03, z, z + 2.16)
        if w.n @ out < 0:
            w = Wall(q + out * .03, p + out * .03, z, z + 2.16)
        u0 = (w.L - .92) / 2
        m.wall("plaster", w, [Opening(u0, 0., .92, 2.06, depth=.1)], color=_shade(col, .92))
        m.panel("door", w, u0 + .03, .02, .86, 2.0, n=-.02, color="#5d4630")
        m.panel("concrete", w, u0 - .08, 2.1, 1.08, .07, n=.05, color="#a8a49b")     # little lintel


def _solar(m, c, z, ang, r):
    """Solar water heater: tilted collector, tank, legs. c = centre on the deck."""
    a = math.radians(ang)
    u = np.array([math.cos(a), math.sin(a)])
    w = np.array([-u[1], u[0]])
    P3 = lambda al, bb, zz: np.array([c[0], c[1], zz]) + np.array([u[0], u[1], 0]) * al + np.array([w[0], w[1], 0]) * bb
    L1, L2 = P3(-.85, -.42, z + .34), P3(.85, -.42, z + .34)
    U1, U2 = P3(-.85, .42, z + .82), P3(.85, .42, z + .82)
    _q(m, "glass", L1, L2, U2, U1, "#233039")                       # collector face (up)
    _q(m, "metal_dark", L1, L2, L2 - [0, 0, .05], L1 - [0, 0, .05], "#4c4f53")     # front lip
    _q(m, "metal_dark", U1, U2, U2 - [0, 0, .05], U1 - [0, 0, .05], "#4c4f53")     # back lip
    for s in (-1, 1):                                               # side triangles
        m.tri("metal_dark", [P3(s * .85, -.42, z + .34), P3(s * .85, .42, z + .82), P3(s * .85, .42, z + .34)], None, "#4c4f53")
        m.tri("metal_dark", [P3(s * .85, -.42, z + .34), P3(s * .85, -.42, z + .82), P3(s * .85, .42, z + .82)], None, "#4c4f53")
    t1, t2 = P3(-.42, .05, z + 1.02), P3(.42, .05, z + 1.02)
    m.tube("metal", [t1, t2], .17, 8, "#b7babc")                    # tank
    zl = [z + .30, z + .78]
    for k, (al, bb) in enumerate(((-.7, -.3), (.7, -.3), (-.7, .3), (.7, .3))):
        zz = zl[0] if bb < 0 else zl[1]
        m.tube("metal_dark", [P3(al, bb, z + .02), P3(al, bb, zz)], .03, 5, "#55585c")


def _flat_details(m, inner, z, r):
    """Vents, AC units, aerials, solar heaters scattered inside the parapet."""
    x0, y0, x1, y1 = inner.bounds
    rad = min(x1 - x0, y1 - y0) / 2
    used = []

    def spot(margin=.6):
        for _ in range(30):
            p = np.array([r.uniform(x0, x1), r.uniform(y0, y1)])
            if shapely.contains(inner, Point(p)) and inner.boundary.distance(Point(p)) > margin \
               and all(math.dist(p, q) > 1.6 for q in used):
                used.append(p)
                return p
        return None

    for _ in range(r.randint(1, 3)):                                # vent shafts
        p = spot(.55)
        if p is None:
            continue
        h = r.uniform(.7, 1.0)
        m.tube("metal", [(p[0], p[1], z + .02), (p[0], p[1], z + h)], .14, 7, "#8d9094")
        m.box("metal", (p[0], p[1], z + h + .05), (.36, .36, .1), 0., "#7c7f83")
    for _ in range(r.randint(1, 2)):                                # AC units
        p = spot(.7)
        if p is None:
            continue
        ang = r.uniform(0, 180)
        m.box("concrete", (p[0], p[1], z + .05), (.95, .7, .1), ang, "#a5a19a")
        m.box("plastic", (p[0], p[1], z + .38), (.85, .6, .56), ang, "#c6c4bd")
    if r.random() < .75:                                            # aerial
        p = spot(.8)
        if p is not None:
            h = r.uniform(1.7, 2.7)
            m.tube("metal_dark", [(p[0], p[1], z + .02), (p[0], p[1], z + h)], .028, 5, "#4e5155")
            a = r.uniform(0, math.pi)
            u = np.array([math.cos(a), math.sin(a)]) * .38
            for zz in (z + h - .18, z + h - .5):
                m.tube("metal_dark", [(p[0] - u[0], p[1] - u[1], zz), (p[0] + u[0], p[1] + u[1], zz)], .016, 4, "#4e5155")
    n_sol = 0 if shapely.area(inner) < 60 else r.randint(1, 2)
    for _ in range(n_sol):                                          # solar heaters
        p = spot(1.1)
        if p is not None:
            _solar(m, p, z, r.uniform(0, 180), r)


def flat_roof(m, b, z, lod, r, parapet=.5, color=None, details=True):
    """Flat roof: bitumen deck, gravel margin, parapet, rooftop kit. The stair/lift house appears
    only with details=True and when b has a storey above ground (_stair_ok); details=False is a
    plain deck (garages, towers, panel blocks that build their own roof kit)."""
    P = _prep(_poly(b.ring, b.holes))
    if P is None:
        m.polygon("roof_bitumen" if lod < 2 else "flat", b.ring, z, b.holes, color or DECK)
        return
    base = color or DECK
    if lod >= 2:
        # the "flat" material has no texture: brighten the deck so lod 2 matches what lod 0 renders
        m.polygon("flat", b.ring, z + .02, b.holes, _shade(base, 1.2))
        return
    stair = details and _stair_ok(b)
    m.polygon("roof_bitumen", list(np.asarray(P.exterior.coords)[:-1]), z,
              [list(np.asarray(h.coords)[:-1]) for h in P.interiors], base)
    if lod >= 1:
        if parapet > .05:
            _parapet(m, P, z, parapet, r)
        if stair:
            _stairhouse(m, P, z, r)
        return
    inner = P.buffer(-PAR_T - .12, join_style=2)
    if inner.is_empty:
        return
    band = P.difference(P.buffer(-GRAV_W, join_style=2))
    if not band.is_empty and shapely.area(band) > .5:
        m.shape("gravel", band, z + .02, "#a79e8c")
    try:
        me = b.main_edge()
        nrm = np.array(me["normal"], float) if me else np.array([0., -1.])
        direction = np.array([-nrm[1], nrm[0]])
    except Exception:
        direction = np.array([1., 0.])
    _strips(m, inner, z, direction, base)
    if parapet > .05:
        _parapet(m, P, z, parapet, r)
    if stair:
        _stairhouse(m, P, z, r)
    if details:
        _flat_details(m, inner, z, r)


# ---------------------------------------------------------------- demo
TILES = ["#9a4f3a", "#8a4632", "#a05a40", "#7d4433", "#96543e", "#6f6a66"]


def _specimen(ring, holes=(), z=7., kind="hipped", pitch=30, color=None, dormers=0, chimneys=1,
              flat=None, parapet=.5, lod=0, z0=.4):
    """Walls + roof on a fresh mesh. Returns (mesh, rng-seed-key)."""
    from ks import Mesh, rng
    sub = Mesh()
    key = "demo%d" % len(ring) + str(z)
    r = rng(key)
    sub.prism("plaster", ring, z0, z, holes, color=r.choice(PLASTER))
    b = Bld(ring, z0=z0, z1=z, holes=holes)
    b.id = key
    if flat is not None:
        flat_roof(sub, b, z, lod, r, parapet=parapet, color=flat)
    else:
        pitched_roof(sub, b, z, lod, r, kind, pitch, .5, color or r.choice(TILES), dormers, chimneys)
    return sub


def demo(m):
    """Roof showcase: hipped, gabled, L/T/U/crooked, courtyard, flat with kit, lod 1 and 2."""
    R1 = [(0, 0), (12, 0), (12, 8), (0, 8)]                                    # rectangle hip
    R2 = [(0, 0), (10, 0), (10, 6), (0, 6)]                                    # rectangle gable
    L1 = [(0, 0), (14, 0), (14, 7), (7, 7), (7, 12), (0, 12)]                  # L
    T1 = [(5.5, 0), (10.5, 0), (10.5, 6), (16, 6), (16, 10), (0, 10), (0, 6), (5.5, 6)]   # T
    U1 = [(0, 0), (16, 0), (16, 12), (11, 12), (11, 5), (5, 5), (5, 12), (0, 12)]         # U
    import math as _m
    ca, sa = _m.cos(_m.radians(14)), _m.sin(_m.radians(14))
    C1 = [(11 * x * ca - 7 * y * sa + _m.radians(3) * .0, 11 * x * sa + 7 * y * ca) for x, y in
          ((-.5, -.4), (1, -.55), (.6, .5), (-.45, .42), (-.52, -.1))]         # crooked
    F1 = [(0, 0), (14, 0), (14, 10), (0, 10)]                                  # flat
    G1 = [(0, 0), (11, 0), (11, 5), (0, 5)]                                    # garage-scale flat: no stair house
    H1 = [(0, 0), (14, 0), (14, 10), (0, 10)]                                  # courtyard
    HR = [(4, 3), (10, 3), (10, 7), (4, 7)]
    S1 = [(0, 0), (8, 0), (8, 6), (0, 6)]                                      # lod 1 / 2

    specs = [
        _specimen(R1, z=6.5, pitch=30, dormers=1, chimneys=1, color="#9a4f3a"),
        _specimen(R2, z=6.8, kind="gabled", pitch=34, chimneys=1, color="#8a4632"),
        _specimen(L1, z=6.6, kind="gabled", pitch=32, chimneys=1, color="#a05a40"),
        _specimen(T1, z=6.4, kind="gabled", pitch=33, chimneys=1, color="#96543e"),
        _specimen(U1, z=7.0, pitch=28, chimneys=1, color="#7d4433"),
        _specimen(C1, z=6.7, pitch=30, chimneys=1, color="#8a4632"),
        _specimen(F1, z=7.2, flat=DECK, parapet=.55),
        _specimen(G1, z=3.2, flat=DECK, parapet=.35),                          # 2.8 m walls: plain deck only
        _specimen(H1, holes=[HR], z=6.6, pitch=30, chimneys=1, color="#9a4f3a"),
        _specimen(S1, z=5.6, pitch=30, lod=1, chimneys=0),
        _specimen(S1, z=5.6, pitch=30, lod=2, chimneys=0, color="#6f6a66"),
    ]
    placed = [(sub, *sub.bounds()) for sub in specs]
    total = sum(hi[0] - lo[0] for _, lo, hi in placed) + 6 * (len(placed) - 1)
    x = -total / 2
    for sub, lo, hi in placed:
        m.add(sub, (x - lo[0], -(lo[1] + hi[1]) / 2, 0))
        x += (hi[0] - lo[0]) + 6.
