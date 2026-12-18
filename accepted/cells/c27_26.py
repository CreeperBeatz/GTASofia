"""c27_26 - the Central Cemetery quarter: ritual halls and chapels among the trees on the north
side, the diagonal бул. История Славянобългарска with its shop-and-workshop row on the south side.
Cell details: a gravel apron at the cemetery gate by the service road, a paved entrance court
for the big ritual hall, and a pad at the cemetery bus stop."""
import math
from shapely.geometry import Polygon, Point, box as shbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---------------------------------------------------------------- small helpers (standalone)
PAD_AVOID = ("carriageway", "pavement", "path_paved", "cycleway", "tram_bed", "water",
             "building", "steps", "pitch", "playground")
DZ = (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
      ("parking", .0), ("carriageway", .0), ("tram_bed", .0),
      ("yard", .06), ("bare", .06), ("grass", .06), ("industrial", .06), ("building", .06))


def _clip(cell, poly):
    x0, y0, x1, y1 = cell_box(cell).bounds
    q = poly.intersection(shbox(x0 + .2, y0 + .2, x1 - .2, y1 - .2))
    return q if (not q.is_empty and q.area > 4) else None


def _pad(cell, S, poly):
    """A ground pad safe to draw: inside the cell, off roads and buildings. None if not."""
    p = _clip(cell, poly)
    if p is None:
        return None
    for c in PAD_AVOID:
        g = S.get(c)
        if g is not None:
            try:
                if g.intersection(p).area > .08 * p.area:
                    return None
            except Exception:
                pass
    return p


def _z(S, x, y):
    """Ground height plus the height of the surface a prop stands on."""
    pt = Point(x, y); z = float(ground(x, y))
    for c, dz in DZ:
        g = S.get(c)
        if g is not None and g.contains(pt):
            return z + dz
    return z + .06


_B = {}


def _prop(S, cell, x, y):
    """Prop foot: nudged out of any traffic lane, standing on its surface. None if hopeless."""
    if R.in_lane(x, y, .3):
        q = R.push_out(x, y, .6)
        if q is None or math.dist(q, (x, y)) > 4:
            return None
        x, y = q
    if cell not in _B:
        _B[cell] = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    if any(g.contains(Point(x, y)) for g in _B[cell]):
        return None
    return x, y, _z(S, x, y)


# ---------------------------------------------------------------- geometry
def build(cell, m, lod):
    S = surfaces(cell)
    # 1. gravel apron inside the cemetery gate, by the service road
    ap = _pad(cell, S, shbox(3757.0, 3704.0, 3773.0, 3721.0))
    if ap is not None:
        m.drape("gravel", ap, .08, 8.0)
    # 2. paved entrance court for the big ritual hall (w362848007) at the service road
    fc = _pad(cell, S, shbox(3667.0, 3733.0, 3680.0, 3746.0))
    if fc is not None:
        m.drape("paving_slab", fc, .08, 8.0)
    # 3. pad at the cemetery bus stop on История Славянобългарска
    pad = _pad(cell, S, shbox(3624.0, 3760.0, 3634.0, 3774.0))
    if pad is not None:
        m.drape("paving_slab", pad, .14, 8.0)


def place(cell):
    S = surfaces(cell)
    out = []
    # bollards across the gate apron so cars stay on the service road
    for x in (3760.0, 3765.0, 3770.0):
        p = _prop(S, cell, x, 3705.5)
        if p:
            out.append(("furniture/bollard", p[0], p[1], p[2], 0.0, 1.0))
    # ritual hall entrance: benches and a bin on the court
    for x, y, rot in ((3672.0, 3738.0, 45.0), (3676.0, 3743.0, 45.0)):
        p = _prop(S, cell, x, y)
        if p:
            out.append(("furniture/bench_iron", p[0], p[1], p[2], rot, 1.0))
    p = _prop(S, cell, 3678.5, 3739.0)
    if p:
        out.append(("furniture/bin_steel", p[0], p[1], p[2], 0.0, 1.0))
    # bench and bin at the bus stop
    p = _prop(S, cell, 3630.0, 3768.0)
    if p:
        out.append(("furniture/bench_iron", p[0], p[1], p[2], 45.0, 1.0))
    p = _prop(S, cell, 3632.5, 3771.0)
    if p:
        out.append(("furniture/bin_steel", p[0], p[1], p[2], 0.0, 1.0))
    p = _prop(S, cell, 3632.0, 3763.5)
    if p:
        out.append(("furniture/bus_sign", p[0], p[1], p[2], 45.0, 1.0))
    # information board at the cemetery gate
    p = _prop(S, cell, 3763.0, 3714.0)
    if p:
        out.append(("furniture/info_board", p[0], p[1], p[2], 270.0, 1.0))
    # a bin inside the gate apron
    p = _prop(S, cell, 3767.0, 3717.5)
    if p:
        out.append(("furniture/bin_stone", p[0], p[1], p[2], 0.0, 1.0))
    yield from out