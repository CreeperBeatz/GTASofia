"""Streets and courtyards of c16_32 (Triagalnika-Nadezhda, Sofia).

The quarter is villa rows plus a handful of 1990-2010 apartment blocks. What
the blocks' courtyards lack is any sign of life, so this file adds:

  - a worn concrete apron along the facades of the nine apartment blocks,
  - clothes poles with sagging wires in five of the courtyards,
  - benches and steel bins by the two metro entrances and the tram stop.

Everything is deterministic: keyed by building id or by coordinates.
"""
import math
import shapely
from ks import D, ground, rng, surfaces

APRON_W = 2.3        # paved apron along a facade, m
APRON_DZ = 0.10      # above terrain (yard lies at 0.06, pavement at 0.13)
POLE_H = 2.35        # clothes pole height, m
WIRES = ((2.22, 0.16), (2.04, 0.20), (1.88, 0.24))   # (height, mid sag) m

# the apartment blocks that get a courtyard apron
BLOCKS = ("w442966662", "w442969156", "w182491175", "w442966685",
          "w933496361", "w933496362", "w1306105666", "w442969189", "w442966655")
# of those, the ones whose courtyard gets a clothes line
CLOTHES = ("w442966662", "w442969156", "w182491175", "w442966685", "w1306105666")

HARD = ("carriageway", "pavement", "path_paved", "parking", "tram_bed", "cycleway", "steps", "water", "cut")


def _poly(b):
    return shapely.Polygon(b["ring"], b.get("holes") or [])


def _wire(m, a, b, za, zb, sag):
    """One sagging wire between two points, as a thin vertical ribbon (both sides)."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    mz = (za + zb) / 2 - sag
    for (x0, y0, z0), (x1, y1, z1) in ((a, (mx, my, mz)), ((mx, my, mz), b)):
        for flip in (False, True):
            if flip:
                m.quad("metal_dark", (x1, y1, z1), (x0, y0, z0), (x0, y0, z0 + .03), (x1, y1, z1 + .03))
            else:
                m.quad("metal_dark", (x0, y0, z0), (x1, y1, z1), (x1, y1, z1 + .03), (x0, y0, z0 + .03))


def _clothes(m, part, bid):
    """Two poles on the apron piece with three wires between them."""
    r = rng(bid, "clothes")
    p = part.representative_point()
    a = math.radians(r.uniform(0, 180))
    dx, dy = math.cos(a), math.sin(a)
    off = 3.4
    for t in (off, -off, off * .6, -off * .6):          # slide inwards until both poles sit on the apron
        q0 = shapely.Point(p.x + dx * t, p.y + dy * t)
        q1 = shapely.Point(p.x - dx * t, p.y - dy * t)
        if part.covers(q0) and part.covers(q1):
            break
    else:
        return
    z0, z1 = float(ground(q0.x, q0.y)), float(ground(q1.x, q1.y))
    for q, zg in ((q0, z0), (q1, z1)):
        m.box("metal_dark", (q.x, q.y, zg + POLE_H / 2), (.09, .09, POLE_H), rot=r.uniform(0, 90))
    for h, sag in WIRES:
        _wire(m, (q0.x, q0.y), (q1.x, q1.y), z0 + h - r.uniform(0, .05), z1 + h - r.uniform(0, .05), sag * r.uniform(.8, 1.2))


def build(cell, m, lod):
    sf = surfaces(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    inside = shapely.box(x0, y0, x1, y1)          # buildings straddle borders: keep our own geometry inside
    bs = D.in_cell("buildings", cell)
    polys = {b["id"]: _poly(b) for b in bs}
    hard = [sf[k] for k in HARD if sf.get(k) is not None]
    hard = shapely.union_all(hard) if hard else shapely.Point(1e7, 1e7)
    for bid in BLOCKS:
        bp = polys.get(bid)
        if bp is None:
            continue
        rest = shapely.union_all([p for k, p in polys.items() if k != bid])
        apron = bp.buffer(APRON_W, quad_segs=2).difference(bp).difference(rest).difference(hard).intersection(inside)
        parts = sorted((g for g in getattr(apron, "geoms", [apron])
                        if g.geom_type == "Polygon" and g.area > 25), key=lambda g: -g.area)
        if not parts:
            continue
        m.drape("concrete", parts[0], APRON_DZ)
        if len(parts) > 1 and parts[1].area > 45:
            m.drape("concrete", parts[1], APRON_DZ)
        if bid in CLOTHES:
            _clothes(m, parts[0], bid)


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        pt = shapely.Point(x, y)
        for k in ("pavement", "path_paved"):
            if sf.get(k) is not None and sf[k].covers(pt):
                return float(ground(x, y)) + 0.13
        return float(ground(x, y)) + 0.06

    # metro "Kv. Triagalnika" - bench and bin on the lawn by the entrance
    x, y = 1527.5, 4950.5
    yield "furniture/bench", x, y, z(x, y), 36.0, 1.0
    x, y = 1529.2, 4951.4
    yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0
    # metro "Zh.k. Tolstoi"
    x, y = 1559.5, 4980.5
    yield "furniture/bench_flat", x, y, z(x, y), 45.0, 1.0
    x, y = 1560.6, 4981.6
    yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0
    # tram stop "Han Kubrat" - on the paved strip beside the track bed
    x, y = 1540.0, 4943.5
    yield "furniture/bench", x, y, z(x, y), 224.0, 1.0
    x, y = 1541.3, 4944.6
    yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0