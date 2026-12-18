"""c36_09 — Geo Milev South, middle cell: the guarded compound (guardhouse at the
west gate, gatehouse in the middle), the ЦРД office, the consulate and the six-storey
office behind the car park. The yard is one big mapped surface; this file lays the
slab walk the guards actually walk — west gate to the yard edge before the ЦРД
service road — with slab pads at the ЦРД and consulate doors, and places the
bollards at the gate pass, benches, bins and racks that belong to a gated office
compound."""
import math
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ---- colours ----------------------------------------------------------------------
SLAB = None               # paving_slab texture has its own grey; no tint
SLAB_DZ = 0.10            # slab walk above terrain (yard drapes at 0.06)
WALK_W = 2.4              # main courtyard walk
BR_W = 1.8                # branch to a door

# the guards' walk: west gate up to the yard edge where the ЦРД service road starts
WALK = [(5455, 219), (5462, 228), (5470, 238), (5479, 249), (5488, 257),
        (5497, 258)]
# doorstep links: the mapped path on the ЦРД west side, and the consulate door
CRD_LINK = [(5504, 230), (5510, 231)]
TO_CONSULATE = [(5528, 250), (5537, 253)]              # consulate west door
APRONS = [(5510, 231, 4.0, 3.0, 90),       # ЦРД west-door pad (x, y, len, width, rot)
          (5537, 253, 4.0, 3.0, 0)]        # consulate door

BENCHES = [(5521, 246, 200), (5531, 254, 250)]
BINS = [("bin_steel", 5519, 245, 0), ("bin_steel", 5533, 250, 0),
        ("container_green", 5497, 258, 115)]
BIKES = [(5505, 258, 20)]
# bollards across the guard-gate pass (probe-verified off the service road)
BOLLARDS = [(5453.3, 220.1), (5449.9, 215.3), (5447.0, 217.4)]


def _bldgs(cell):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return [b for b in D.buildings if b.poly().intersects(sbox(x0 - 30, y0 - 30, x1 + 30, y1 + 30))]


def _ok(blds, x, y, gap=0.35):
    if RO.in_lane(x, y, gap):
        return False
    p = Point(x, y)
    return not any(b.poly().covers(p) for b in blds)


def _zg(x, y):
    return float(ground(x, y))


def _walk(m, pts, w):
    m.ribbon("paving_slab", pts, w, z=lambda xs, ys: ground(xs, ys) + SLAB_DZ)


def build(cell, m, lod):
    r = rng(cell, "yard")
    _walk(m, WALK, WALK_W)
    _walk(m, CRD_LINK, BR_W)
    _walk(m, TO_CONSULATE, BR_W)
    # slab aprons at the gates and doors: one flat slab, joints implied by colour only
    for x, y, ln, wd, rot in APRONS:
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        ring = [(x + u * ca - v * sa, y + u * sa + v * ca)
                for u, v in ((-ln / 2, -wd / 2), (ln / 2, -wd / 2), (ln / 2, wd / 2), (-ln / 2, wd / 2))]
        m.polygon("paving_slab", ring, z=lambda xs, ys: ground(xs, ys) + SLAB_DZ + 0.02)
    # a few worn dirt spots where the slabs end in the grass of the yard
    for _ in range(4 if lod == 0 else 2):
        x, y = r.uniform(5458, 5500), r.uniform(222, 258)
        if not _ok(_bldgs(cell), x, y, 1.0):
            continue
        rr = [(x + r.uniform(0.7, 1.6) * math.cos(a), y + r.uniform(0.5, 1.2) * math.sin(a))
              for a in [2 * math.pi * k / 6 for k in range(6)]]
        m.polygon("soil", rr, z=lambda xs, ys: ground(xs, ys) + 0.08, color="#a08c68")


def place(cell):
    blds = _bldgs(cell)
    for x, y, rot in BENCHES:
        if _ok(blds, x, y):
            yield "furniture/bench_iron", x, y, _zg(x, y) + 0.06, rot + rng(x, y, "br").uniform(-5, 5), 1.0
    for name, x, y, rot in BINS:
        if _ok(blds, x, y, 0.6):
            yield "furniture/" + name, x, y, _zg(x, y) + 0.06, rot + rng(x, y, "bn").uniform(-6, 6), 1.0
    for x, y, rot in BIKES:
        if _ok(blds, x, y, 0.6):
            yield "furniture/bike_rack", x, y, _zg(x, y) + 0.06, rot, 1.0
    # bollards across the guard-gate pass: posts flanking the opening
    for x, y in BOLLARDS:
        if _ok(blds, x, y, 0.5):
            yield "furniture/bollard", x, y, _zg(x, y) + 0.06, 0.0, 1.0