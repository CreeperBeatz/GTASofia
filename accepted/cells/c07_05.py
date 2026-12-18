"""c07_05: the Пчела / Ген. Стефан Тошев / Царица Елеонора courtyard block.
Worn desire-lines from the staircase doors across the yards, a footpath through the
south-west wood park, benches and a sandbox at the playground point by the school.
Everything else (pavements, fences, trees, lamps, bins) comes from the shared modules.
"""
import math
from shapely.geometry import Point
from ks import D, Mesh, ground, rng, surfaces, cell_box

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_WALK = ("pavement", "path_paved", "parking", "steps", "path_unpaved", "cycleway")
_PATH_Z = 0.075          # worn dirt a little above the yard (0.06), below the pavement (0.13)


def _sf(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and g.covers(pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and g.covers(pt): return k
    return None


def _quad_strip(m, pts, width, z_off, mat="soil", color=None):
    """A worn path: quads along pts, each corner on the local ground."""
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]; x1, y1 = pts[i + 1]
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        if L < 1e-6: continue
        px, py = -dy / L * width / 2, dx / L * width / 2
        c = [(x0 + px, y0 + py), (x0 - px, y0 - py), (x1 - px, y1 - py), (x1 + px, y1 + py)]
        m.quad(mat, (c[0][0], c[0][1], ground(*c[0]) + z_off), (c[1][0], c[1][1], ground(*c[1]) + z_off),
               (c[2][0], c[2][1], ground(*c[2]) + z_off), (c[3][0], c[3][1], ground(*c[3]) + z_off), color)


def _stubs(m, cell, lod):
    """Short worn paths from every entrance door out to the pavement / parking."""
    if lod != 0: return
    sf = _sf(cell)
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("apartments", "residential", "yes", "house", "detached"): continue
        R = b["ring"]
        for ent in (b.get("entrances") or []):
            i = ent.get("edge")
            if i is None or i >= len(R): continue
            p, q = R[i], R[(i + 1) % len(R)]
            L = math.dist(p, q)
            if L < 2: continue
            at = ent.get("at")
            at = min(max(float(at or L / 2), 1.0), L - 1.0)
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
            nx, ny = d[1], -d[0]                            # outward normal (ring is ccw)
            r = rng(b["id"], "stub", i)
            x0 = p[0] + d[0] * at + nx * .55
            y0 = p[1] + d[1] * at + ny * .55
            ang = math.atan2(ny, nx) + r.uniform(-.18, .18)
            dx, dy = math.cos(ang), math.sin(ang)
            pts = [(x0, y0)]
            for s in range(1, 10):
                xx, yy = x0 + dx * s * .8, y0 + dy * s * .8
                c = _cls(sf, xx, yy)
                if c is None or c in _BLOCK: break
                if c in _WALK:                              # reached a real surface: done
                    pts.append((xx, yy)); break
                pts.append((xx, yy))
            if len(pts) >= 2:
                _quad_strip(m, pts, 1.1 + r.uniform(-.1, .25), _PATH_Z)


def _park_path(m, cell, lod):
    """A footpath through the wood park in the south-west, from the bench row to the wood."""
    if lod != 0: return
    sf = _sf(cell)
    r = rng("c07_05", "parkpath")
    route = [(-313.0, -591.5), (-322.0, -585.0), (-333.0, -577.0), (-345.0, -566.0),
             (-356.0, -556.0), (-366.0, -545.0), (-374.0, -533.0), (-380.0, -522.0)]
    pts = []
    for (x, y) in route:
        xx, yy = x + r.uniform(-1.2, 1.2), y + r.uniform(-1.2, 1.2)
        c = _cls(sf, xx, yy)
        if c in (None,) + _BLOCK: continue
        pts.append((xx, yy))
    if len(pts) >= 2:
        _quad_strip(m, pts, 1.4, _PATH_Z - .01, "gravel")


def _sandbox(m, x, y, lod):
    """A wooden sandbox with sand, by the playground point."""
    if lod != 0: return
    z = ground(x, y)
    w, h, t = 2.6, 0.32, 0.06
    m.box("wood", (x, y - w / 2 + t / 2, z + h / 2), (w, t, h), 0, "#8a6a48")
    m.box("wood", (x, y + w / 2 - t / 2, z + h / 2), (w, t, h), 0, "#8a6a48")
    m.box("wood", (x - w / 2 + t / 2, y, z + h / 2), (t, w - 2 * t, h), 0, "#8a6a48")
    m.box("wood", (x + w / 2 - t / 2, y, z + h / 2), (t, w - 2 * t, h), 0, "#8a6a48")
    m.box("sand", (x, y, z + 0.10), (w - 2 * t, w - 2 * t, 0.20), 0)


def build(cell, m, lod):
    if cell != "c07_05": return
    _stubs(m, cell, lod)
    if lod == 0:
        _park_path(m, cell, lod)
        _sandbox(m, -306.6, -583.0, lod)                   # by the playground point (-307.8, -583.8)


def place(cell):
    """Benches the data missed: two by the sandbox, one at the wood path start."""
    if cell != "c07_05": return
    sf = _sf(cell)
    for (x, y, rot) in [(-304.8, -585.6, 200), (-309.5, -580.6, 20)]:
        if _cls(sf, x, y) in (None,) + _BLOCK: continue
        yield "furniture/bench", x, y, ground(x, y) + 0.06, rot, 1.0