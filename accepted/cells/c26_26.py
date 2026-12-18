"""c26_26 - the Заводска back street: rows of small workshops and shops, the tall 25 m block,
the restaurant on the corner and the Central Cemetery bus stop at the north end.
Cell details: an old-asphalt parking strip with bay lines in front of the shop row, a paved
pad at the bus stop, a forecourt for the restaurant and a concrete yard by the tall block."""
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


def _bbox(bid):
    b = D.by_id[bid]
    xs = [p[0] for p in b.ring]; ys = [p[1] for p in b.ring]
    return min(xs), min(ys), max(xs), max(ys)


def _forecourt(cell, S, bid, depth=9.0):
    """Paved forecourt from the building edge towards the nearest street."""
    x0, y0, x1, y1 = _bbox(bid)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    best = min(((math.hypot(px - cx, py - cy), px, py)
                for r in D.in_cell("roads", cell) if r["kind"] not in ("footway", "steps", "track")
                for (px, py) in r["pts"]), default=None)
    if best is None:
        return None
    _, px, py = best
    ux, uy = px - cx, py - cy
    if abs(ux) >= abs(uy):
        p = shbox(x1, y0 - 1.5, x1 + depth, y1 + 1.5) if ux > 0 else shbox(x0 - depth, y0 - 1.5, x0, y1 + 1.5)
    else:
        p = shbox(x0 - 1.5, y1, x1 + 1.5, y1 + depth) if uy > 0 else shbox(x0 - 1.5, y0 - depth, x1 + 1.5, y0)
    return _pad(cell, S, p)


# ---------------------------------------------------------------- geometry
def build(cell, m, lod):
    S = surfaces(cell)
    # 1. old-asphalt parking strip between Заводска and the shop row (w651724634/639)
    ap = _pad(cell, S, shbox(3552.5, 3641.0, 3563.8, 3665.0))
    if ap is not None:
        m.drape("asphalt_old", ap, .08, 8.0)
        if lod == 0:  # perpendicular bays, 2.6 m wide, back against the shop wall
            y = ap.bounds[1] + 1.0
            while y < ap.bounds[3] - 1.0:
                q = shbox(ap.bounds[0], y - .05, ap.bounds[2], y + .05)
                j = ap.intersection(q)
                if not j.is_empty:
                    a, c = j.bounds[0], j.bounds[2]
                    za = float(ground(a, y)) + .10
                    zb = float(ground(c, y)) + .10
                    m.quad("marking", (a, y - .05, za), (c, y - .05, zb), (c, y + .05, zb),
                           (a, y + .05, za), "#8f8b81")
                y += 2.6
    # 2. paved pad at the cemetery bus stop on Заводска
    pad = _pad(cell, S, shbox(3578.0, 3732.0, 3588.5, 3742.0))
    if pad is not None:
        m.drape("paving_slab", pad, .14, 8.0)
    # 3. restaurant forecourt on the corner
    fc = _forecourt(cell, S, "w166923200", 8.0)
    if fc is not None:
        m.drape("paving_slab", fc, .14, 8.0)
    # 4. concrete yard south of the tall block (w166921924)
    yd = _pad(cell, S, shbox(3521.0, 3638.0, 3547.0, 3646.8))
    if yd is not None:
        m.drape("concrete", yd, .08, 8.0)


def place(cell):
    S = surfaces(cell)
    out = []
    # bollards keeping cars off the shop frontage
    for y in (3646.0, 3652.0, 3658.0, 3662.0):
        p = _prop(S, cell, 3563.2, y)
        if p:
            out.append(("furniture/bollard", p[0], p[1], p[2], 0.0, 1.0))
    # bus stop: bench, bin, info board
    for x, y, rot in ((3581.0, 3736.0, 270.0), (3585.5, 3739.5, 270.0)):
        p = _prop(S, cell, x, y)
        if p:
            out.append(("furniture/bench_iron", p[0], p[1], p[2], rot, 1.0))
    p = _prop(S, cell, 3587.0, 3734.5)
    if p:
        out.append(("furniture/bin_steel", p[0], p[1], p[2], 30.0, 1.0))
    p = _prop(S, cell, 3586.5, 3740.5)
    if p:
        out.append(("furniture/info_board", p[0], p[1], p[2], 90.0, 1.0))
    p = _prop(S, cell, 3583.0, 3733.0)
    if p:
        out.append(("furniture/bus_sign", p[0], p[1], p[2], 270.0, 1.0))
    # bins by the restaurant entrance
    for x, y in ((3468.0, 3740.5), (3476.0, 3740.5)):
        p = _prop(S, cell, x, y)
        if p:
            out.append(("furniture/bin_stone", p[0], p[1], p[2], 0.0, 1.0))
    # a couple of containers in the yard by the tall block
    for x, y, rot in ((3524.0, 3641.5, 0.0), (3524.0, 3645.0, 0.0)):
        p = _prop(S, cell, x, y)
        if p:
            out.append(("furniture/container", p[0], p[1], p[2], rot, 1.0))
    yield from out