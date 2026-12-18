"""c10_11 - Park "Gybkite": the mapped winding fountain "Fontana s gybkite".

The map draws a ~4 m wide zig-zag band (361..386, 714..746) along the park
axis, running down the 0.4 m slope. Built as: a stone rim that follows the
terrain (draped top + per-vertex walls), water 18 cm below the rim lip,
three mushroom sculptures standing in the basins, a paved plaza around it
and worn gravel footpaths towards the bench clusters. The 38 mapped benches,
the drinking fountain and the trees are placed by the shared prop modules.
"""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString
from shapely.geometry.polygon import orient
from ks.data import D, ground, surfaces
from ks import roads as R


def _fountain():
    for a in D.areas:
        if a["cell"] == "c10_11" and a["kind"] == "amenity=fountain":
            return orient(Polygon(a["ring"]), 1.0)
    return None


def _paved(cell):
    S = surfaces(cell)
    keys = ("carriageway", "pavement", "path_paved", "path_unpaved", "cycleway", "parking", "steps", "building", "tram_bed", "water")
    g = [S[k] for k in keys if k in S]
    return shapely.union_all(g) if g else shapely.Point(1e9, 1e9)


def _wall(m, mat, p, q, dz0, dz1, want, color=None):
    """Vertical quad over ground points p, q from ground+dz0 to ground+dz1; normal towards `want` (2-vector)."""
    za, zb = float(ground(*p)), float(ground(*q))
    a = (p[0], p[1], za + dz0); b = (q[0], q[1], zb + dz0)
    c = (q[0], q[1], zb + dz1); d = (p[0], p[1], za + dz1)
    dx, dy = q[0] - p[0], q[1] - p[1]
    if dx * want[1] - dy * want[0] < 0:                      # winding (dy,-dx) must agree with `want`
        a, b, c, d = b, a, d, c
    m.quad(mat, a, b, c, d, color=color)


def _mushroom(m, x, y, s, cap="#8a5648", stem="#cfc6b1"):
    """Concrete mushroom sculpture: pale stem + muted red-brown cap, s = scale."""
    gz = float(ground(x, y))
    m.revolve("plaster", [(0.17 * s, -0.05), (0.11 * s, 0.5 * s), (0.10 * s, 0.74 * s)], (x, y, gz), sides=10, color=stem)
    m.revolve("plaster", [(0.10 * s, 0.70 * s), (0.44 * s, 0.80 * s), (0.52 * s, 0.94 * s), (0.34 * s, 1.08 * s), (0.0, 1.14 * s)],
              (x, y, gz), sides=12, color=cap)


def _band_axis_points(F, n=3):
    """n points along the middle of the zig-zag band, from its NW end to its SE end."""
    u = (0.615, -0.789)                                     # unit axis of the band (SE)
    v = (-u[1], u[0])
    pts = list(F.exterior.coords)[:-1]
    pr = [p[0] * u[0] + p[1] * u[1] for p in pts]
    i0, i1 = min(range(len(pr)), key=pr.__getitem__), max(range(len(pr)), key=pr.__getitem__)
    A, B = pts[i0], pts[i1]
    out = []
    for t in [(i + 0.5) / n for i in range(n)]:
        base = (A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t)
        # scan across the band, keep the middle of the inside interval
        inside = []
        for k in range(-24, 25):
            s = k * 0.25
            p = Point(base[0] + v[0] * s, base[1] + v[1] * s)
            if F.contains(p): inside.append(s)
        if inside:
            s = (min(inside) + max(inside)) / 2
            out.append((base[0] + v[0] * s, base[1] + v[1] * s))
    return out


def build(cell, m, lod):
    F = _fountain()
    if F is None: return
    paved = _paved(cell)

    # ---- worn gravel footpaths first (under everything else)
    for ls in (LineString([(364, 748), (354, 756), (342, 762)]),
               LineString([(383, 714), (392, 706), (401, 700)]),
               LineString([(360, 728), (350, 722), (338, 718)])):
        g = ls.buffer(0.9, cap_style=1).difference(paved).difference(F.buffer(8.0, join_style=1))
        if not g.is_empty and g.area > 1:
            m.drape("gravel", g, 0.09, step=2.0)

    # ---- paved plaza around the fountain, only where nothing is paved yet
    plaza = F.buffer(8.0, join_style=1).difference(paved)
    if not plaza.is_empty and plaza.area > 1:
        m.drape("paving", plaza, 0.11, step=2.0)

    # ---- stone rim: draped top + per-vertex walls, following the slope.
    # Sandstone tint - plain "stone" reads as fresh white concrete in the sun.
    RIM = "#b0a48e"
    band = F.buffer(0.35, join_style=2).difference(F)
    if band.is_empty: return
    m.drape("stone", band, 0.5, step=2.0, color=RIM)
    for poly in (band.geoms if band.geom_type == "MultiPolygon" else [band]):
        for ring, sgn in [(poly.exterior, 1.0)] + [(h, -1.0) for h in poly.interiors]:
            rr = list(ring.coords)[:-1]
            for i in range(len(rr)):
                p, q = rr[i], rr[(i + 1) % len(rr)]
                if math.dist(p, q) < 0.05: continue
                L = math.dist(p, q)
                dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
                _wall(m, "stone", p, q, -0.2, 0.5, (sgn * dy, -sgn * dx), color=RIM)

    # ---- water, 18 cm below the rim lip. The shared water material is white +
    # metallic; on a park basin that reads as a white slab, so tint it murky.
    m.polygon("water", list(F.exterior.coords)[:-1], z=lambda xs, ys: ground(xs, ys) + 0.32, color="#75806f")

    # ---- three mushroom sculptures standing in the basins
    for (x, y), s in zip(_band_axis_points(F, 3), (1.05, 1.45, 0.9)):
        _mushroom(m, x, y, s)


def place(cell):
    # two bins at the plaza ends (the mapped benches around here get none)
    for (x, y) in ((366.0, 751.0), (382.0, 709.5)):
        if not _fountain().buffer(9).contains(Point(x, y)): continue
        if R.in_lane(x, y):
            q = R.push_out(x, y)
            if not q: continue
            x, y = q
        yield "furniture/bin_steel", x, y, float(ground(x, y)), 0.0, 1.0