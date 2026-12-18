"""c27_25 - south-west edge of the depot quarter: the big warehouse hall on Грънчарска, the
college on Сапунджийска, rows of small workshops and the Каменоделска office slab.
Cell details: a concrete loading apron in front of the depot hall, paved forecourts for the
college and the office, bollards along the hall wall, benches and bins by the college gate."""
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
    # 1. loading apron along the south wall of the great depot hall (w259135813)
    x0, y0, x1, _y1 = _bbox("w259135813")
    ap = _pad(cell, S, shbox(x0 - 3, y0 - 13, x1 + 3, y0 + .5))
    if ap is not None:
        m.drape("concrete", ap, .08, 8.0)
        if lod == 0:  # expansion joints every 12 m and a dirty wheel strip at the doors
            xs = [ap.bounds[0] + 6 + 12 * k for k in range(int((ap.bounds[2] - ap.bounds[0]) / 12) + 1)]
            for x in xs:
                q = shbox(x - .06, ap.bounds[1], x + .06, ap.bounds[3])
                j = ap.intersection(q)
                if not j.is_empty:
                    a, b = j.bounds[1], j.bounds[3]
                    m.quad("marking", (x - .05, a, float(ground(x, a)) + .10), (x + .05, a, float(ground(x, a)) + .10),
                           (x + .05, b, float(ground(x, b)) + .10), (x - .05, b, float(ground(x, b)) + .10), "#8f8b81")
    # 2. college forecourts on Сапунджийска
    for bid in ("w651724618", "w651724617"):
        fc = _forecourt(cell, S, bid, 8.0)
        if fc is not None:
            m.drape("paving_slab", fc, .13, 8.0)
    # 3. office slab forecourt on Каменоделска (w166926881)
    fc = _forecourt(cell, S, "w166926881", 10.0)
    if fc is not None:
        m.drape("paving_slab", fc, .13, 8.0)


def place(cell):
    S = surfaces(cell)
    out = []
    # bollards along the depot hall's south wall
    x0, y0, x1, _y1 = _bbox("w259135813")
    x = x0 + 5
    while x < x1 - 4:
        p = _prop(S, cell, x, y0 - 1.6)
        if p:
            out.append(("furniture/bollard", p[0], p[1], p[2], 0.0, 1.0))
        x += 6.0
    # college gate: benches and a bin on the forecourt
    for x, y, rot in ((3648.5, 3464.0, 90.0), (3655.5, 3464.0, 90.0)):
        p = _prop(S, cell, x, y)
        if p:
            out.append(("furniture/bench_iron", p[0], p[1], p[2], rot, 1.0))
    p = _prop(S, cell, 3652.0, 3462.0)
    if p:
        out.append(("furniture/bin_steel", p[0], p[1], p[2], 30.0, 1.0))
    # information board by the depot gate on Каменоделска
    p = _prop(S, cell, 3756.2, 3425.5)
    if p:
        out.append(("furniture/info_board", p[0], p[1], p[2], 180.0, 1.0))
    # bins by the office slab entrance
    for x, y in ((3739.5, 3558.0), (3739.5, 3568.0)):
        p = _prop(S, cell, x, y)
        if p:
            out.append(("furniture/bin_stone", p[0], p[1], p[2], 0.0, 1.0))
    # a couple of containers at the west end of the depot hall
    for x, y, rot in ((3636.0, 3556.0, 0.0), (3636.0, 3563.0, 0.0)):
        p = _prop(S, cell, x, y)
        if p:
            out.append(("furniture/container", p[0], p[1], p[2], rot, 1.0))
    yield from out