"""Lightest form of a 2 km region, for distances of more than about 4 km: boxes for the larger buildings; small houses and all trees are only painted into the ground picture. Called by ks/cells.py region_job."""
import numpy as np
from .data import D

def lin(c): return (np.asarray(c, "f8") / 255.) ** 2.2
def srgb(c): return np.clip(c, 0, 1) ** (1 / 2.2) * 255

def colours(V, polys):
    """Mean roof and wall colour (linear), gloss of the walls and roof height per building, from the triangles of the region tile. V = [(P int32 mm, N int8, C u8 with alpha = child + 4 * gloss)]"""
    import shapely
    E = np.concatenate([v[0] for v in V]).reshape(-1, 3, 3) / 1000.; nz = np.concatenate([v[1] for v in V])[::3, 2]; C = np.concatenate([v[2] for v in V])[::3]; col = lin(C[:, :3]); gl = C[:, 3] // 4
    ar = np.linalg.norm(np.cross(E[:, 1] - E[:, 0], E[:, 2] - E[:, 0]), axis=1) / 2; ctr = E.mean(1); m = len(polys)
    a, b = shapely.STRtree(shapely.buffer(polys, .6)).query(shapely.points(ctr[:, 0], ctr[:, 1]), predicate="intersects"); roof = nz[a] > 45
    def mean(w, v): return np.bincount(b, w * v, m) / np.maximum(np.bincount(b, w, m), 1e-6)
    wr, ww = ar[a] * roof, ar[a] * ~roof; R = np.stack([mean(wr, col[a, i]) for i in range(3)], 1); W = np.stack([mean(ww, col[a, i]) for i in range(3)], 1)
    return R, W, mean(ww, gl[a]), mean(wr, ctr[a, 2]), np.bincount(b, wr, m) > 5, np.bincount(b, ww, m) > 5

def boxes(polys, own, R, W, gloss, top, okr, okw):
    """Prisms: smallest rectangle around the building (shrunk to the same area) or a simplified outline -> P metres, N, C"""
    import shapely
    from shapely.affinity import scale
    P, N, C = [], [], []
    for i, p in enumerate(polys):
        if not okr[i] or p.is_empty: continue
        g = own[i].ground_min; h = top[i] - g
        if p.area < 45 or p.area < 90 and h < 8 or h < 2: continue
        r = shapely.minimum_rotated_rectangle(p); f = p.area / max(r.area, 1.)
        if f < .6: r = shapely.simplify(p, 4)
        elif f < .97: r = scale(r, f ** .5, f ** .5)
        if r.geom_type != "Polygon" or r.is_empty: continue
        r = shapely.Polygon(r.exterior); c = np.asarray(r.exterior.coords)[:-1, :2]
        if not r.exterior.is_ccw: c = c[::-1]
        k = len(c); c2 = np.roll(c, -1, 0); e = c2 - c; n = np.stack([e[:, 1], -e[:, 0]], 1) / np.maximum(np.linalg.norm(e, axis=1), .01)[:, None]; z0, z1 = np.full(k, g - 1), np.full(k, top[i])
        a, b, a1, b1 = np.column_stack([c, z0]), np.column_stack([c2, z0]), np.column_stack([c, z1]), np.column_stack([c2, z1]); P.append(np.stack([a, b, b1, a, b1, a1], 1).reshape(-1, 3)); N.append(np.repeat(np.column_stack([n, np.zeros(k)]), 6, 0)); C.append(np.tile(np.append(srgb(W[i] if okw[i] else R[i]), 4 * round(float(min(gloss[i], 63)))), (6 * k, 1)))
        T = []
        for q in shapely.get_parts(shapely.constrained_delaunay_triangles(r)):
            t = np.asarray(q.exterior.coords)[:3, :2]; u, v = t[1] - t[0], t[2] - t[0]; T.append(t if u[0] * v[1] - u[1] * v[0] > 0 else t[::-1])
        if T: T = np.concatenate(T); P.append(np.column_stack([T, np.full(len(T), top[i])])); N.append(np.tile([0., 0., 1.], (len(T), 1))); C.append(np.tile(np.append(srgb(R[i]), 0), (len(T), 1)))
    return (np.concatenate(P), np.concatenate(N), np.clip(np.concatenate(C), 0, 255).astype("u1")) if P else None

def paint(pic, x0, y0, polys, R, top, okr, trees):
    """Ground picture 2 m per pixel (row 0 = south) with roofs and trees"""
    import shapely
    from PIL import Image, ImageDraw
    n, s = 1000, 2.; im = Image.fromarray(pic[..., :3]).resize((n, n), Image.BILINEAR); d = ImageDraw.Draw(im)
    for i in np.argsort(top):
        if okr[i]:
            c = tuple(int(v) for v in srgb(R[i]))
            for q in shapely.get_parts(polys[i]):
                if q.geom_type == "Polygon" and not q.is_empty: d.polygon([((x - x0) / s, (y - y0) / s) for x, y in np.asarray(q.exterior.coords)[:, :2]], fill=c)
    r = np.random.default_rng(11)
    for q in trees:
        for L in (q or {}).values():
            for p in L: a = max(.8, .3 * 13 * p[4] / s); x, y, j = (p[0] - x0) / s, (p[1] - y0) / s, r.random() * 16 - 8; d.ellipse((x - a, y - a, x + a, y + a), fill=(int(60 + j), int(78 + j), int(45 + j * .6)))
    return np.asarray(im)

def build(t, x0, y0, pic, V, trees):
    """Adds the buildings to tile t, returns the painted ground picture"""
    import shapely
    own = [b for c in D.cells for b in D.in_cell("buildings", c)]; polys = np.array([shapely.make_valid(shapely.Polygon(b.ring)) for b in own], object)
    if not V or not len(own): return paint(pic, x0, y0, [], np.zeros((0, 3)), np.zeros(0), np.zeros(0, bool), trees)
    R, W, gloss, top, okr, okw = colours(V, polys); q = boxes(polys, own, R, W, gloss, top, okr, okw)
    if q: t.add("fr", np.round(q[0] * 1000).astype("<i4"), np.round(q[1] * 127).astype("i1"), np.zeros((len(q[0]), 2), "<u2"), q[2], groups="mod4")
    return paint(pic, x0, y0, polys, R, top, okr, trees)
