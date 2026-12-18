"""Geometry kernel. Everything is z-up, metres. Faces are counter-clockwise seen from outside (glTF front face).
UVs are in METRES (u along, v up); the viewer divides by the material's tex_size."""
import math, json, struct, functools
import numpy as np, mapbox_earcut as earcut
A = lambda v: np.asarray(v, dtype=np.float64)

class Opening:
    """Rectangular hole in a wall: u, v = lower-left corner (metres from the wall's start / bottom), w x h, depth = reveal depth inwards."""
    def __init__(s, u, v, w, h, depth=.18, reveal=None): s.u, s.v, s.w, s.h, s.depth, s.reveal = u, v, w, h, depth, reveal

class Wall:
    """Vertical wall from p to q (2D), z0..z1. With the outline counter-clockwise the normal points OUT. Local frame: u along, v up from z0, n outwards."""
    def __init__(s, p, q, z0, z1):
        s.p, s.q, s.z0, s.z1 = A(p), A(q), float(z0), float(z1); d = s.q - s.p; s.L = float(np.hypot(*d)) or 1e-9; s.d = d / s.L; s.n = A([s.d[1], -s.d[0]]); s.H = s.z1 - s.z0; s._f = (*s.p.tolist(), *s.d.tolist(), *s.n.tolist())
    def at(s, u, v, n=0.0):
        x, y, a, b, c, d = s._f; return [float(x + a * u + c * n), float(y + b * u + d * n), s.z0 + v]
    def sub(s, u0, u1, z0=None, z1=None, n=0.0):
        """Part of this wall (u0..u1), optionally other heights, optionally moved outwards by n."""
        return Wall(s.p + s.d * u0 + s.n * n, s.p + s.d * u1 + s.n * n, s.z0 if z0 is None else z0, s.z1 if z1 is None else z1)
    @property
    def angle(s): return math.degrees(math.atan2(s.d[1], s.d[0]))

class Mesh:
    def __init__(m): m._b = {}; m._q = {}; m.ids = set(); m.notes = []
    @property
    def b(m):
        """{material: [(points, normals, uv, colours)]}. Quads are collected and turned into arrays in one go (much faster)."""
        if m._q: [m._flush(k) for k in list(m._q)]
        return m._b
    @b.setter
    def b(m, v): m._b, m._q = v, {}
    def _flush(m, mat):
        Q = m._q.pop(mat, None)
        if not Q: return
        c4 = np.array([q[0] for q in Q]); e1, e2 = c4[:, 1] - c4[:, 0], c4[:, 3] - c4[:, 0]; w, h = np.sqrt((e1 * e1).sum(1)), np.sqrt((e2 * e2).sum(1)); o = np.zeros(len(Q)); U = np.stack([np.stack([o, o], 1), np.stack([w, o], 1), np.stack([w, h], 1), np.stack([o, h], 1)], 1)
        i = [k for k, q in enumerate(Q) if q[1] is not None]
        if i: U[i] = np.array([Q[k][1] for k in i])
        I = (0, 1, 2, 0, 2, 3); t = c4[:, I].reshape(-1, 3, 3); n = _cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); l = np.sqrt((n * n).sum(1)); ok = ~(l <= 1e-9); C = np.repeat(np.array([q[2] for q in Q], float), 6, 0).reshape(-1, 3, 3)
        if ok.any(): m._b.setdefault(mat, []).append((t[ok].reshape(-1, 3), np.repeat(n[ok] / l[ok, None], 3, 0), U[:, I].reshape(-1, 3, 2)[ok].reshape(-1, 2), C[ok].reshape(-1, 3)))
    # ---- bookkeeping
    def cover(m, *ids): m.ids.update(ids)                         # "this map object is now modelled" - the checker counts these
    @property
    def tris(m): return sum(len(p) // 3 for v in m.b.values() for p, *_ in v)
    def bounds(m):
        P = [p for v in m.b.values() for p, *_ in v if len(p)]
        return (np.min([p.min(0) for p in P], 0), np.max([p.max(0) for p in P], 0)) if P else (np.zeros(3), np.zeros(3))
    # ---- raw
    def tri(m, mat, pts, uv=None, color=None, normals=None):
        """pts: (N*3, 3) triangle corners. color: '#rrggbb' or (r,g,b) 0..1 tint. normals: None = flat."""
        p = A(pts).reshape(-1, 3)
        if not len(p): return m
        if normals is None:
            t = p.reshape(-1, 3, 3); n = _cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); l = np.sqrt((n * n).sum(1)); ok = l > 1e-9
            p = t[ok].reshape(-1, 3); n = np.repeat(n[ok] / l[ok, None], 3, 0); uv = None if uv is None else A(uv).reshape(-1, 3, 2)[ok].reshape(-1, 2)
            if not len(p): return m
        else: n = A(normals).reshape(-1, 3)
        if uv is None:
            ax = np.abs(n).argmax(1); uv = np.where((ax == 2)[:, None], p[:, :2], np.stack([np.where(ax == 0, p[:, 1], p[:, 0]), p[:, 2]], 1))
        c = np.repeat(A(_rgb(color))[None], len(p), 0) if color is None or isinstance(color, str) or np.ndim(color) == 1 else A(color).reshape(-1, 3)
        if mat in m._q: m._flush(mat)
        m._b.setdefault(mat, []).append((p, n, A(uv).reshape(-1, 2), c)); return m
    def quad(m, mat, a, b, c, d, color=None, uv=None):
        """a,b,c,d counter-clockwise from outside. Default UV: metres along ab and ad."""
        if color is None or isinstance(color, str) or np.ndim(color) == 1:
            f = float; m._q.setdefault(mat, []).append((((f(a[0]), f(a[1]), f(a[2])), (f(b[0]), f(b[1]), f(b[2])), (f(c[0]), f(c[1]), f(c[2])), (f(d[0]), f(d[1]), f(d[2]))), None if uv is None else [(f(p[0]), f(p[1])) for p in uv], _rgb(color) if color is None or isinstance(color, str) else tuple(map(f, color)))); return m
        a, b, c, d = map(A, (a, b, c, d))
        if uv is None: w, h = np.linalg.norm(b - a), np.linalg.norm(d - a); uv = [(0, 0), (w, 0), (w, h), (0, h)]
        return m.tri(mat, [a, b, c, a, c, d], [uv[i] for i in (0, 1, 2, 0, 2, 3)], color)
    # ---- flat areas and solids
    def polygon(m, mat, ring, z=0.0, holes=(), color=None, up=True):
        """Filled polygon. z: number, or function (xs, ys) -> zs to drape it on something."""
        rs = [A(r)[:, :2] for r in [ring, *holes] if len(r) > 2]
        if not rs: return m
        v = np.concatenate(rs); i = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rs]).astype(np.uint32)).reshape(-1, 3)
        if not len(i): return m
        zs = A(z(v[:, 0], v[:, 1])) if callable(z) else np.full(len(v), float(z)); p = np.column_stack([v, zs])[i]
        s = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 2] * (1 if up else -1) < 0; p[s] = p[s][:, ::-1]; return m.tri(mat, p.reshape(-1, 3), p.reshape(-1, 3)[:, :2], color)
    def shape(m, mat, g, z=0.0, color=None, up=True):
        """Filled shapely Polygon / MultiPolygon."""
        for q in ([g] if g.geom_type == "Polygon" else getattr(g, "geoms", [])):
            if q.geom_type == "Polygon" and q.area > 1e-4: m.polygon(mat, list(q.exterior.coords)[:-1], z, [list(h.coords)[:-1] for h in q.interiors], color, up)
        return m
    def drape(m, mat, g, dz=0.0, step=4.0, color=None):
        """Filled shapely area laid on the terrain, dz above it. Cut on the terrain's own 2 m posts (step = 2, 4, 8 ...), so it follows the ground exactly and neighbours meet without gaps."""
        import shapely
        from .data import ground
        g = shapely.make_valid(g)
        if g.is_empty: return m
        x0, y0, x1, y1 = g.bounds; f = lambda a, b: np.arange(math.floor(a / step) * step, b + step, step); X, Y = np.meshgrid(f(x0, x1)[:-1] if len(f(x0, x1)) > 1 else f(x0, x1), f(y0, y1)[:-1] if len(f(y0, y1)) > 1 else f(y0, y1)); X, Y = X.ravel(), Y.ravel()
        T = np.concatenate([np.stack([np.stack([X, Y], 1), np.stack([X + step, Y], 1), np.stack([X + step, Y + step], 1), np.stack([X, Y], 1)], 1), np.stack([np.stack([X, Y], 1), np.stack([X + step, Y + step], 1), np.stack([X, Y + step], 1), np.stack([X, Y], 1)], 1)]); tr = shapely.polygons(T); shapely.prepare(g)
        hit = shapely.intersects(g, tr); tr, T = tr[hit], T[hit]; full = shapely.contains_properly(g, tr); P = [T[full][:, :3].reshape(-1, 2)]
        for q in shapely.get_parts(shapely.intersection(tr[~full], g)):
            if q.geom_type != "Polygon" or q.area < 1e-4: continue
            rs = [np.asarray(r.coords)[:-1] for r in (q.exterior, *q.interiors)]; v = np.concatenate(rs); P.append(v[earcut.triangulate_float64(v, np.cumsum([len(r) for r in rs]).astype(np.uint32))])
        v = np.concatenate(P)
        if not len(v): return m
        t = v.reshape(-1, 3, 2); d1, d2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; s = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0] < 0; t[s] = t[s][:, ::-1]; v = t.reshape(-1, 2); z = ground(v[:, 0], v[:, 1]); e = .5
        n = np.column_stack([ground(v[:, 0] - e, v[:, 1]) - ground(v[:, 0] + e, v[:, 1]), ground(v[:, 0], v[:, 1] - e) - ground(v[:, 0], v[:, 1] + e), np.full(len(v), 2 * e)]); n /= np.linalg.norm(n, axis=1)[:, None]
        return m.tri(mat, np.column_stack([v, z + dz]), v, color, n)
    def prism(m, mat, ring, z0, z1, holes=(), top=True, bottom=False, top_mat=None, color=None, top_color=None, walls=True):
        """Extruded outline. ring counter-clockwise, holes clockwise or any (fixed here)."""
        for k, r in enumerate([ring, *holes]):
            r = [tuple(p[:2]) for p in r]; a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
            if (a > 0) != (k == 0): r = r[::-1]
            if walls:
                u = 0.0
                for i in range(len(r)):
                    p, q = r[i], r[(i + 1) % len(r)]; L = math.dist(p, q)
                    if L > 1e-6: m.quad(mat, (*p, z0), (*q, z0), (*q, z1), (*p, z1), color, [(u, 0), (u + L, 0), (u + L, z1 - z0), (u, z1 - z0)]); u += L
        if top: m.polygon(top_mat or mat, ring, z1, holes, top_color or color)
        if bottom: m.polygon(top_mat or mat, ring, z0, holes, color, up=False)
        return m
    def box(m, mat, centre, size, rot=0.0, color=None, bottom=True):
        """Box: centre (x,y,z of the CENTRE), size (sx,sy,sz), rot degrees around z."""
        x, y, z = centre; a, b, c = [s / 2 for s in size]; r = math.radians(rot); C, S = math.cos(r), math.sin(r)
        return m.prism(mat, [(x + u * C - v * S, y + u * S + v * C) for u, v in ((-a, -b), (a, -b), (a, b), (-a, b))], z - c, z + c, bottom=bottom, color=color)
    # ---- facades
    def wall(m, mat, w, openings=(), color=None, reveal=None, reveal_color=None):
        """Wall surface with rectangular holes AND their reveals. Openings are clipped to the wall; overlapping ones are skipped. Returns the openings that were cut."""
        ok = []
        for o in openings:
            u0, u1, v0, v1 = max(o.u, .02), min(o.u + o.w, w.L - .02), max(o.v, 0), min(o.v + o.h, w.H - .02)
            if u1 - u0 < .08 or v1 - v0 < .08 or any(u0 < q[1] - 1e-6 and u1 > q[0] + 1e-6 and v0 < q[3] - 1e-6 and v1 > q[2] + 1e-6 for q in ok): continue
            ok.append((u0, u1, v0, v1, o))
        us = sorted({0.0, w.L, *(round(q[k], 4) for q in ok for k in (0, 1))}); P, T = [], []
        def add(u0, u1, v0, v1):
            a, b, c, d = w.at(u0, v0), w.at(u1, v0), w.at(u1, v1), w.at(u0, v1); P.extend((a, b, c, a, c, d)); T.extend(((u0, v0), (u1, v0), (u1, v1), (u0, v0), (u1, v1), (u0, v1)))
        run = None                                                 # merge neighbouring columns with the same vertical pattern
        for a, b in zip(us, us[1:]):
            mid = (a + b) / 2; hs = tuple(sorted((q[2], q[3]) for q in ok if q[0] < mid < q[1])); solid, v = [], 0.0
            for x, y in hs:
                if x > v + 1e-6: solid.append((v, x))
                v = max(v, y)
            if v < w.H - 1e-6: solid.append((v, w.H))
            if run and run[2] == solid: run[1] = b
            else:
                if run: [add(run[0], run[1], *s) for s in run[2]]
                run = [a, b, solid]
        if run: [add(run[0], run[1], *s) for s in run[2]]
        m.tri(mat, P, T, color)
        for u0, u1, v0, v1, o in ok:
            if o.depth > 0:
                k, d = o.reveal or reveal or mat, -o.depth
                for a, b in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))): m.quad(k, w.at(*a), w.at(*b), w.at(*b, d), w.at(*a, d), reveal_color or color)
        return [q[4] for q in ok]
    def panel(m, mat, w, u, v, wd, h, n=0.0, color=None):
        """Flat rectangle parallel to the wall, n metres out (negative = recessed: glass, door leaf)."""
        return m.quad(mat, w.at(u, v, n), w.at(u + wd, v, n), w.at(u + wd, v + h, n), w.at(u, v + h, n), color, [(u, v), (u + wd, v), (u + wd, v + h), (u, v + h)])
    def block(m, mat, w, u, v, wd, h, n0, n1, color=None, back=False):
        """Solid box on a wall: u..u+wd, v..v+h, from n0 to n1 outwards (sills, slabs, railings, AC units)."""
        a, b, c, d = (u, v), (u + wd, v), (u + wd, v + h), (u, v + h); K = {(p, n): w.at(*p, n) for p in (a, b, c, d) for n in (n0, n1)}; f = lambda p, n: K[p, n]
        m.quad(mat, f(a, n1), f(b, n1), f(c, n1), f(d, n1), color); m.quad(mat, f(d, n1), f(c, n1), f(c, n0), f(d, n0), color); m.quad(mat, f(a, n0), f(b, n0), f(b, n1), f(a, n1), color)
        m.quad(mat, f(a, n0), f(a, n1), f(d, n1), f(d, n0), color); m.quad(mat, f(b, n1), f(b, n0), f(c, n0), f(c, n1), color)
        if back: m.quad(mat, f(b, n0), f(a, n0), f(d, n0), f(c, n0), color)
        return m
    # ---- along paths
    def ribbon(m, mat, pts, width, z, color=None, offset=0.0):
        """Flat strip along a 2D polyline (road markings, rails from above). z: number, list per point, or function(xs, ys)."""
        p = A(pts)[:, :2]; p = p[np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 1e-4]]
        if len(p) < 2: return m
        L, Rr = _offset(p, offset + width / 2), _offset(p, offset - width / 2); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        f = (lambda q: A(z(q[:, 0], q[:, 1]))) if callable(z) else (lambda q: np.resize(A(z), len(q)) if np.ndim(z) else np.full(len(q), float(z))); L, Rr = np.column_stack([L, f(L)]), np.column_stack([Rr, f(Rr)])
        for i in range(len(p) - 1): m.quad(mat, Rr[i], Rr[i + 1], L[i + 1], L[i], color, [(s[i], 0), (s[i + 1], 0), (s[i + 1], width), (s[i], width)])
        return m
    def sweep(m, mat, profile, pts, z=0.0, closed=False, color=None, caps=True):
        """Sweep an OPEN or closed cross-section along a 2D polyline. profile: [(side, up)], side = metres to the LEFT of travel, listed so that the surface to the left of the profile direction is visible. Kerbs, walls, cornices, rails."""
        p = A(pts)[:, :2]; p = p[np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 1e-4]]
        if closed and np.hypot(*(p[0] - p[-1])) > 1e-4: p = np.vstack([p, p[:1]])
        if len(p) < 2: return m
        zz = A(z(p[:, 0], p[:, 1])) if callable(z) else np.resize(A(z), len(p)) if np.ndim(z) else np.full(len(p), float(z)); rows = [np.column_stack([_offset(p, a, closed), zz + b]) for a, b in profile]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(profile, profile[1:])])]
        for k in range(len(rows) - 1):
            for i in range(len(p) - 1): m.quad(mat, rows[k][i], rows[k + 1][i], rows[k + 1][i + 1], rows[k][i + 1], color, [(s[i], t[k]), (s[i], t[k + 1]), (s[i + 1], t[k + 1]), (s[i + 1], t[k])])
        if caps and not closed and len(profile) > 2:
            for i, flip in ((0, 0), (-1, 1)):
                c = A([r[i] for r in rows]); tri = [(c[0], c[j + 1], c[j]) if not flip else (c[0], c[j], c[j + 1]) for j in range(1, len(c) - 1)]; m.tri(mat, A(tri).reshape(-1, 3), None, color)
        return m
    def tube(m, mat, pts, r, sides=6, color=None, caps=True):
        """Round bar through 3D points (poles, railings, wires, pipes)."""
        P = A(pts); n = len(P); ring = []
        for i in range(n):
            d = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]; d = d / (np.linalg.norm(d) or 1); a = np.cross(d, [0, 0, 1.0] if abs(d[2]) < .9 else [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a); rr = r[i] if np.ndim(r) else r
            ring.append([P[i] + rr * (a * math.cos(t) + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, sides, endpoint=False)])
        for i in range(n - 1):
            for k in range(sides): q = (k + 1) % sides; m.quad(mat, ring[i][k], ring[i][q], ring[i + 1][q], ring[i + 1][k], color)
        if caps:
            for e, o in ((ring[0], -1), (ring[-1], 1)):
                for k in range(1, sides - 1): m.tri(mat, [e[0], e[k], e[k + 1]] if o > 0 else [e[0], e[k + 1], e[k]], None, color)
        return m
    def revolve(m, mat, profile, centre, sides=12, color=None, smooth=True):
        """Turned solid: profile [(radius, z)] from bottom to top around the vertical axis at centre (x, y, z)."""
        x, y, z = centre; t = np.linspace(0, 2 * math.pi, sides + 1); R = [[(x + r * math.cos(a), y + r * math.sin(a), z + h) for a in t] for r, h in profile]; P, N = [], []
        for (r0, h0), (r1, h1), a, b in zip(profile, profile[1:], R, R[1:]):
            l = math.hypot(h1 - h0, r0 - r1) or 1; nr, nz = (h1 - h0) / l, (r0 - r1) / l; nn = [(nr * math.cos(q), nr * math.sin(q), nz) for q in t]
            for k in range(sides):
                for idx in ((a[k], a[k + 1], b[k + 1]), (a[k], b[k + 1], b[k])): P += idx
                N += [nn[k], nn[k + 1], nn[k + 1], nn[k], nn[k + 1], nn[k]]
        return m.tri(mat, P, None, color, N if smooth else None)
    # ---- combine / export
    def add(m, o, pos=(0, 0, 0), rot=0.0, scale=1.0):
        """Copy mesh o into m: scale, then rotate (degrees, around z), then move."""
        r = math.radians(rot); M = A([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
        for k, v in o.b.items():
            for p, n, u, c in v: m.b.setdefault(k, []).append((p @ M.T * scale + A(pos), n @ M.T, u, c))
        m.ids |= o.ids; return m
    def glb(m, path, origin=(0, 0, 0)):
        """Write binary glTF (y-up). Material names only: colours and textures come from gen/materials.json."""
        J = dict(asset=dict(version="2.0", generator="ks"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)], meshes=[dict(primitives=[])], materials=[], accessors=[], bufferViews=[], buffers=[]); B = bytearray(); o = A(origin)
        def acc(a, ct, ty, tgt, norm=False, mm=False):
            while len(B) % 4: B.append(0)
            J["bufferViews"].append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes, target=tgt)); B.extend(a.tobytes()); d = dict(bufferView=len(J["bufferViews"]) - 1, componentType=ct, count=len(a), type=ty)
            if norm: d["normalized"] = True
            if mm: d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
            J["accessors"].append(d); return len(J["accessors"]) - 1
        lo, hi = m.bounds(); ext = np.maximum(hi - lo, 1e-3); sc = float(ext.max()) / 65535                     # 16-bit positions (KHR_mesh_quantization): 1-5 mm steps
        J["extensionsUsed"] = J["extensionsRequired"] = ["KHR_mesh_quantization"]
        for k, v in sorted(m.b.items()):
            p, n, u, c = [np.concatenate([x[i] for x in v]) for i in range(4)]
            n = np.nan_to_num(n); rec = np.column_stack([np.round((p - lo) / sc), np.round(np.clip(n, -1, 1) * 127), np.round(u * 1000), np.round(np.clip(c, 0, 1) * 255)]).astype("i4"); q, inv = _uniq(rec)
            mz = int(round(float(ext[1]) / sc)); P = np.column_stack([q[:, 0], q[:, 2], mz - q[:, 1], np.zeros(len(q), int)]).clip(0, 65535).astype("<u2"); N = np.column_stack([q[:, 3], q[:, 5], -q[:, 4], np.zeros(len(q), int)]).astype("i1")
            J["materials"].append(dict(name=k)); pa = acc(P, 5123, "VEC3", 34962); J["bufferViews"][-1]["byteStride"] = 8; J["accessors"][pa].update(min=P[:, :3].min(0).tolist(), max=P[:, :3].max(0).tolist()); na = acc(N, 5120, "VEC3", 34962, norm=True); J["bufferViews"][-1]["byteStride"] = 4
            J["meshes"][0]["primitives"].append(dict(material=len(J["materials"]) - 1, indices=acc(inv.astype("<u4") if len(q) > 65535 else inv.astype("<u2"), 5125 if len(q) > 65535 else 5123, "SCALAR", 34963), attributes=dict(POSITION=pa, NORMAL=na, TEXCOORD_0=acc((q[:, 6:8] / 1000).astype("<f4"), 5126, "VEC2", 34962), COLOR_0=acc(np.column_stack([q[:, 8:11], np.full(len(q), 255)]).astype("u1"), 5121, "VEC4", 34962, norm=True))))
        if not J["materials"]: J.update(scenes=[dict(nodes=[])]); [J.pop(k, None) for k in ("nodes", "meshes", "materials", "accessors", "bufferViews", "buffers", "extensionsUsed", "extensionsRequired")]
        else: J["nodes"][0].update(translation=[float(lo[0] - o[0]), float(lo[2] - o[2]), float(o[1] - hi[1])], scale=[sc] * 3); J["buffers"] = [dict(byteLength=len(B))]
        while len(B) % 4: B.append(0)
        s = json.dumps(J, separators=(",", ":")).encode(); s += b" " * (-len(s) % 4); body = struct.pack("<II", len(s), 0x4E4F534A) + s + (struct.pack("<II", len(B), 0x004E4942) + bytes(B) if B else b"")
        open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body); return path

def _cross(a, b): return np.column_stack([a[:, 1] * b[:, 2] - a[:, 2] * b[:, 1], a[:, 2] * b[:, 0] - a[:, 0] * b[:, 2], a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]])
def _uniq(rec):
    """np.unique(rec, axis=0, return_inverse=True) through a 64-bit hash per row, about ten times faster."""
    h = np.zeros(len(rec), "u8"); k = np.uint64(0x9E3779B97F4A7C15)
    with np.errstate(over="ignore"):
        for j in range(rec.shape[1]): h = (h ^ rec[:, j].astype("i8").astype("u8")) * k; h ^= h >> np.uint64(29)
    _, i, inv = np.unique(h, return_index=True, return_inverse=True); o = np.argsort(i, kind="stable"); rk = np.empty(len(o), "i8"); rk[o] = np.arange(len(o)); return rec[i[o]], rk[inv.reshape(-1)]
@functools.lru_cache(4096)
def _hex(c): c = c.lstrip("#"); return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
def _rgb(c):
    if c is None: return (1, 1, 1)
    if isinstance(c, str): return _hex(c)
    return c
def _offset(p, d, closed=False):
    """Parallel polyline, d metres to the LEFT, mitred (limited to 2.5 x)."""
    s = np.diff(p, axis=0); s = s / np.maximum(np.hypot(*s.T)[:, None], 1e-9); n = np.column_stack([-s[:, 1], s[:, 0]]); a, b = np.vstack([n[-1:] if closed else n[:1], n]), np.vstack([n, n[:1] if closed else n[-1:]]); k = a + b; l = np.hypot(*k.T); k = np.where(l[:, None] > 1e-6, k / np.maximum(l[:, None], 1e-9), a); return p + k * (d / np.maximum((k * a).sum(1), .4))[:, None]
