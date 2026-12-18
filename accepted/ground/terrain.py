"""Ground terrain: the surfaces nobody else claims.

yard      mix of grass_dry, soil and worn paving, split into irregular patches of ~12 m
          (worn paving gathers near the houses, dry grass and soil further out). The mapped
          outline is eroded by a smooth noise (0.8-1.2 m) so the sheet has no straight map
          edges, and a grass_dry / soil fringe 0.5-1.5 m inside the eroded edge lets the
          pad fade into the surrounding lawn instead of ending at the polygon.
bare      soil / gravel patches
industrial old asphalt with concrete slab patches
building  concrete under the footprint (mostly hidden) + a 0.7 m concrete apron strip
          around every building at dz 0.08
anything else that no module has taken yet gets the plain flat colour it used to have.

The drape step follows the ground: 8 m where it is flat, 4 m where the terrain
bends more than the flat triangles can follow without poking through.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon
from ks import D, ground, surfaces, cell_box, rng

DONE = set()       # surface classes another ground module now builds
MINE = ("yard", "bare", "industrial", "building")

import importlib
for _sib in ("carriageway", "areas", "markings", "paths", "tram", "structures", "barriers"):
    # They register their classes in DONE when imported; terrain is built FIRST in every
    # process, so import them here (after DONE exists) or the first cell of a worker
    # would double-drape roads etc. that a later module also builds. Circular imports
    # are fine: a half-loaded module is taken from sys.modules as-is.
    try: importlib.import_module("ground." + _sib)
    except Exception: pass

COL = dict(building="#8d8a84", cut="#77777a", carriageway="#6d6f73", tram_bed="#8a8178", water="#5d87a3", steps="#b3aea6", cycleway="#a4624f", pavement="#b5b1aa", path_paved="#bdb8ae", path_unpaved="#b09d7e", parking="#7d7f83", pitch="#5f9a63", playground="#c69a63", flowerbed="#b8697d", wood="#5c7a45", grass="#7f9d58", bare="#a8977a", industrial="#989488", yard="#94a070")

DZ = dict(grass_dry=.06, soil=.045, paving=.055, gravel=.035, asphalt_old=.02, paving_slab=.04)   # yard / bare / industrial patches
APRON_DZ = .08
UNDER_DZ = -.10; UNDER_COL = "#8c8c8c"
CONCRETE_DZ = .02
CONCRETE_COL = "#8f8c86"          # concrete texture is a neutral light grey: pass the real colour

TINT = dict(                       # darkening tints (vertex colour can only darken), three per
    grass_dry=("#c8ccc2", "#b8bcae", "#aaae9e"),   # material: kills the straw yellow, dusty olive
    # The soil texture is russet underneath (mean #7a6851, R-B=42) and a tint can only
    # multiply it down, so warm greys keep the rust. These are COOL blue-grey tints:
    # they pull R down hardest and cancel the texture's warmth. Stronger than before:
    # street agents saw saturated orange-brown aprons around the blocks; the deeper
    # tint leaves dusty grey earth (#535045 .. #47463d) that sits quietly in the yard.
    soil=("#acc4d8", "#a0b8cc", "#94aac0"),
    paving=("#d8d6d0", "#cac8c2", "#bcbab4"),      # worn concrete, not fresh pavement
    gravel=("#dcdad4", "#d0cec8", "#c4c2bc"),
    asphalt_old=("#e4e4e2", "#d8d8d6", "#ccccca"),
    paving_slab=("#e2e0da", "#d6d4ce", "#cac8c2"),
)

# patch size / corner jitter in m, and the material mix per distance band to a building
PATCH = dict(
    yard=dict(sp=11., jit=4.2, bands=dict(
        # dry grass leads: real courtyards are a mottle of dry grass with worn paving by the
        # doors and soil only where cars have been; the soil share came down after street
        # agents reported saturated bare-soil aprons around the blocks
        near=[("paving", .30), ("grass_dry", .46), ("soil", .24)],
        mid=[("paving", .15), ("grass_dry", .56), ("soil", .29)],
        far=[("paving", .06), ("grass_dry", .64), ("soil", .30)])),
    bare=dict(sp=9., jit=4.4, bands=dict(one=[("soil", .58), ("gravel", .42)])),   # high jitter: worn ground has no square corners
    industrial=dict(sp=16., jit=5., bands=dict(one=[("asphalt_old", .68), ("paving_slab", .32)])),
)

# yard outline: eroded inward by YARD_EDGE base +- amp metres, wavering smoothly along the
# edge (three sine waves, densified first so the waver sits on the edge, not only on corners);
# the 0.5-1.5 m band inside the eroded edge gets a grass_dry / soil fringe that blends the
# pad into the surrounding lawn
YARD_EDGE = dict(base=1.0, amp=.25, densify=1.6)
FRINGE = dict(wmin=.5, wmax=1.5, soil=.25)


def _cut(a, b):
    """a minus b. Nearly touching edges make GEOS fail now and then: repair and round to 1 mm."""
    try: return a.difference(b)
    except shapely.errors.GEOSException:
        f = lambda q: shapely.set_precision(q if q.geom_type.endswith("LineString") else q.buffer(0), .001)
        return shapely.difference(f(a), f(b), grid_size=.001)


def _both(a, b):
    """a and b, with the same repair as _cut."""
    try: return a.intersection(b)
    except shapely.errors.GEOSException: return shapely.intersection(shapely.set_precision(a.buffer(0), .001), shapely.set_precision(b.buffer(0), .001), grid_size=.001)


def _rough(cell, geoms):
    """Largest deviation of the terrain from a plane inside a 4 m block, sampled only
    where my surfaces lie: decides how fine the drape grid has to be."""
    if not geoms: return 0.
    U = shapely.union_all(geoms) if len(geoms) > 1 else geoms[0]
    x0, y0, x1, y1 = cell_box(cell).bounds
    xs = np.arange(math.ceil((x0 + 2) / 4.) * 4 + 2, x1 - 1., 4.)
    ys = np.arange(math.ceil((y0 + 2) / 4.) * 4 + 2, y1 - 1., 4.)
    if not len(xs) or not len(ys): return 0.
    X, Y = np.meshgrid(xs, ys, indexing="ij"); X, Y = X.ravel(), Y.ravel()
    hit = shapely.contains_xy(U, X, Y)
    if not hit.any(): return 0.
    X, Y = X[hit], Y[hit]
    off = [(a, b) for a in (-2., 0., 2.) for b in (-2., 0., 2.)]
    Z = np.stack([ground(X + a, Y + b) for a, b in off], 1)
    A = np.stack([np.ones(len(off)), [o[0] for o in off], [o[1] for o in off]], 1)
    coef = np.linalg.solve(A.T @ A, (Z @ A)[..., None])[..., 0]
    return float(np.abs(Z - coef @ A.T).max())


def _step(dev, lod):
    if lod: return 16. if dev <= .12 else 4.
    return 8. if dev <= .12 else 4.          # flat ground can take the coarse grid


def _quads(g, sp, jit, rot, r):
    """Jittered, rotated lattice over g's bounds: shared corners, so the quads tile
    without gaps; intersected with g they become the irregular yard patches."""
    x0, y0, x1, y1 = g.bounds; e = sp + 2 * jit + 2
    x0 -= e; y0 -= e; x1 += e; y1 += e
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cr, sr = math.cos(rot), math.sin(rot)
    nx = int((x1 - x0) / sp) + 2; ny = int((y1 - y0) / sp) + 2
    J = [[(r.uniform(-jit, jit), r.uniform(-jit, jit)) for _ in range(ny + 1)] for _ in range(nx + 1)]

    def C(i, j):
        dx, dy = x0 + i * sp + J[i][j][0] - cx, y0 + j * sp + J[i][j][1] - cy
        return cx + dx * cr - dy * sr, cy + dx * sr + dy * cr
    for i in range(nx):
        for j in range(ny):
            yield i, j, Polygon([C(i, j), C(i + 1, j), C(i + 1, j + 1), C(i, j + 1)])


def _patched(m, cell, g, kind, step):
    """Irregular patches of the area, grouped per material and tint and draped together:
    one drape per group keeps the cost on the outer boundary instead of every patch edge."""
    P = PATCH[kind]
    r = rng(cell, kind, "grid"); rot = r.uniform(-.14, .14)
    bs = D.in_cell("buildings", cell)
    if bs and "near" in P["bands"]:
        near = shapely.union_all([Polygon(b.ring) for b in bs])
        n10, n25 = near.buffer(10.), near.buffer(25.)
    else:
        n10 = n25 = None
    one = P["bands"].get("one")
    groups = {}
    for i, j, q in _quads(g, P["sp"], P["jit"], rot, r):
        p = _both(q, g)
        if p.is_empty or p.area < .02: continue
        if n10 is None:
            mix = one or P["bands"]["far"]   # open country: no houses near, use the far mix
        else:
            cx, cy = q.centroid.coords[0]
            mix = P["bands"]["near"] if shapely.contains_xy(n10, cx, cy) else \
                  P["bands"]["mid"] if shapely.contains_xy(n25, cx, cy) else P["bands"]["far"]
        r2 = rng(cell, kind, i, j); u = r2.random()
        mat = mix[-1][0]; acc = 0.
        for name, w in mix:
            acc += w
            if u < acc: mat = name; break
        r3 = rng(cell, kind, "tint", i, j); u2 = r3.random()
        ti = 0 if u2 < .42 else (1 if u2 < .8 else 2)   # per-patch tint: mottled like a real yard, no quilt blocks
        for part in getattr(p, "geoms", [p]):
            if part.geom_type != "Polygon" or part.area < .02: continue
            groups.setdefault((mat, ti), []).append(part)
    for (mat, ti), parts in groups.items():
        gg = shapely.union_all(parts)
        m.drape(mat, gg, DZ[mat], step, TINT[mat][ti])


def _eroded(g, r):
    """The yard outline eroded inward by YARD_EDGE base +- amp metres, wavering smoothly along
    the edge (three sine waves over the arc length, ring densified first so the wavering sits
    on the edge and not only on its corners): no more straight mapped-polygon edges. Holes
    (building footprints) stay as they are. Slivers fall back to a plain round buffer."""
    P = YARD_EDGE
    out = []
    for p0 in getattr(g, "geoms", [g]):
        if p0.geom_type != "Polygon": continue
        p = shapely.geometry.polygon.orient(p0, 1.0)     # surfaces are stored CW; inside must be on the left
        if p.area < 9.:                              # tiny pad: erosion would eat it whole
            out.append(p); continue
        ring = list(shapely.segmentize(p.exterior, P["densify"]).coords)
        if ring[0] != ring[-1]: ring.append(ring[0])
        n = len(ring) - 1
        s = [0.]
        for i in range(n): s.append(s[-1] + math.dist(ring[i], ring[i + 1]))
        NX, NY = [], []
        for i in range(n):                            # inward normal: ring is CCW, inside on the left
            ax, ay = ring[(i - 1) % n]; bx, by = ring[i]; cx, cy = ring[(i + 1) % n]
            d1 = math.hypot(bx - ax, by - ay) or 1.; d2 = math.hypot(cx - bx, cy - by) or 1.
            ux = -(by - ay) / d1 - (cy - by) / d2; uy = (bx - ax) / d1 + (cx - bx) / d2
            l = math.hypot(ux, uy) or 1.
            NX.append(ux / l); NY.append(uy / l)
        f = [r.uniform(.15, .45) for _ in range(3)]; ph = [r.uniform(0., 2. * math.pi) for _ in range(3)]
        q = []
        for i in range(n):
            w = P["base"] + P["amp"] * sum(math.sin(f[k] * s[i] + ph[k]) for k in range(3)) / 3
            q.append((ring[i][0] + NX[i] * w, ring[i][1] + NY[i] * w))
        poly = Polygon(q, [list(h.coords) for h in p.interiors])
        if not poly.is_valid: poly = poly.buffer(0)
        if poly.is_empty or poly.area < 4.:
            poly = p.buffer(-P["base"] * .5, join_style="round")
        for part in getattr(poly, "geoms", [poly]):
            if part.geom_type == "Polygon" and part.area > 1.: out.append(part)
    return shapely.MultiPolygon(out) if out else shapely.Polygon()


def _fringe(m, cell, g, er, step):
    """Cover the worn edge of a yard pad: the band between the mapped outline and the eroded
    one (otherwise the dark under-soil shows through as a rim) plus a 0.5-1.5 m band inside the
    eroded edge, in grass_dry or soil (a quarter soil, keyed per piece). Returns the interior
    left for the patches: the dry-grass edge fades the pad into the surrounding lawn."""
    r = rng(cell, "yard", "fringe")
    cores, rings = [], []
    for p in getattr(er, "geoms", [er]):
        if p.geom_type != "Polygon": continue
        if p.area < 16.: cores.append(p); continue       # small pad: no room for a fringe
        cores.extend(q for q in getattr(p.buffer(-r.uniform(FRINGE["wmin"], FRINGE["wmax"]), join_style="round"), "geoms", [])
                     if q.geom_type == "Polygon")
    core = shapely.MultiPolygon(cores) if cores else shapely.Polygon()
    band = _cut(g, core)
    rings.extend(q for q in getattr(band, "geoms", [band]) if q.geom_type == "Polygon" and q.area > .02)
    groups = {}
    for part in rings:
        rr = rng(cell, "yard", "fband", round(part.centroid.x, 1), round(part.centroid.y, 1))
        mat = "soil" if rr.random() < FRINGE["soil"] else "grass_dry"
        groups.setdefault((mat, rr.randint(0, 1)), []).append(part)
    for (mat, ti), parts in groups.items():
        m.drape(mat, shapely.union_all(parts), DZ[mat], step, TINT[mat][ti])
    return core


def _apron(m, cell):
    """0.7 m concrete strip around every building footprint, above the surrounding ground.
    A ribbon along the ring: two triangles per segment instead of clipping a thin strip.
    Cut where it would cross a traffic lane (ks.roads._lane_area)."""
    from ks import roads as R
    lanes = R._lane_area(.3)
    cb = cell_box(cell); z = lambda x, y: ground(x, y) + APRON_DZ
    for b in D.in_cell("buildings", cell):
        for ring in [b.ring, *b.holes]:
            p = [(q[0], q[1]) for q in ring]
            a = sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
            poly = Polygon(p)
            if not poly.is_valid: poly = poly.buffer(0)
            if not cb.contains(poly.buffer(.75)): continue   # crosses the cell edge: the neighbour's apron stops there
            off = -.35 if a > 0 else .35
            q = _cut(shapely.LineString(p + [p[0]]), lanes)
            for g in getattr(q, "geoms", [q]):
                if g.geom_type == "LineString" and g.length > .3:
                    m.ribbon("concrete", [list(c) for c in g.coords], .7, z, color=CONCRETE_COL, offset=off)


def _under(m, cell, S, step):
    """Dark earth below everything: slivers between the other modules' surfaces and open kerb steps
    show earth instead of the sky. Each corner takes the LOWEST ground around it, so the sheet stays
    under walls, kerbs and steep slopes. Open where the ground really opens (underpasses, water, steps)
    and where there is no map data."""
    own = [g for g in S.values() if not g.is_empty]
    if not own: return
    g = shapely.union_all(own).buffer(1.).intersection(cell_box(cell))
    holes = [S[k].buffer(1.) for k in ("cut", "water", "steps") if k in S and not S[k].is_empty]
    if holes: g = _cut(g, shapely.union_all(holes))
    if g.is_empty: return
    st = 4.; tri = []
    x0, y0, x1, y1 = cell_box(cell).bounds; nx, ny = round((x1 - x0) / st), round((y1 - y0) / st)
    X, Y = np.meshgrid(x0 + np.arange(nx + 1) * st, y0 + np.arange(ny + 1) * st, indexing="ij")
    off = np.linspace(-st, st, 9)
    Z = np.min([ground((X + a).ravel(), (Y + b).ravel()) for a in off for b in off], 0).reshape(X.shape) + UNDER_DZ
    Q = shapely.box(X[:-1, :-1], Y[:-1, :-1], X[1:, 1:], Y[1:, 1:]); shapely.prepare(g)
    full, part = shapely.covers(g, Q), shapely.intersects(g, Q)
    P = np.stack([X, Y, Z], -1)
    for i, k in zip(*np.nonzero(part)):
        a, b, c, d = P[i, k], P[i + 1, k], P[i + 1, k + 1], P[i, k + 1]
        if full[i, k]: m.quad("soil", a, b, c, d, UNDER_COL); continue
        low = min(a[2], b[2], c[2], d[2])                     # partly covered: flat piece at the lowest corner
        for q in shapely.get_parts(Q[i, k].intersection(g)):
            if q.geom_type != "Polygon" or q.area < .01: continue
            for t in shapely.get_parts(shapely.constrained_delaunay_triangles(q)) if hasattr(shapely, "constrained_delaunay_triangles") else [t for t in shapely.get_parts(shapely.delaunay_triangles(q)) if q.contains(t.representative_point())]:
                r = list(shapely.geometry.polygon.orient(t).exterior.coords)[:3]
                m.tri("soil", [(u[0], u[1], low) for u in r], color=UNDER_COL)


def build(cell, m, lod):
    S = surfaces(cell)
    mine = {k: g for k, g in S.items() if k in MINE}
    dev = _rough(cell, list(mine.values()))
    step = _step(dev, lod)
    g = mine.get("building")
    if g is not None and not g.is_empty:
        m.drape("concrete", g, CONCRETE_DZ, 16., CONCRETE_COL)   # hidden under the walls: no fine step needed
    _apron(m, cell)
    for kind in ("yard", "bare", "industrial"):
        g = mine.get(kind)
        if g is None or g.is_empty: continue
        if kind == "yard":
            er = _eroded(g, rng(cell, "yard", "edge"))
            if er.is_empty: continue
            g = _fringe(m, cell, g, er, step)           # fringe draped, patches get the interior
            if g.is_empty: continue
        _patched(m, cell, g, kind, step)
    if lod == 0: _under(m, cell, S, step)
    for k, g in S.items():                                   # classes nobody has taken yet
        if k in DONE or k in MINE: continue
        m.drape("flat", g, 0, (8. if dev <= .12 else 4.) if lod == 0 else 16., COL[k])