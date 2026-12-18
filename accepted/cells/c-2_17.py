"""Cell c-2_17 (Факултета – югозапад): village blocks between Гайтанци, the unnamed
street and 763-та, with the big grass-and-tree belt in the middle and the industrial
yard to the north-west. OSM maps no furniture here, so the cell adds what a real
Sofia street has: worn dirt paths across the grass belt, gravel pads under the two
waste-container groups, benches and bins under the big trees, a post box, a hydrant,
bollards at the foot of the corner steps and street lamps along Гайтанци and 763-та.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-2_17"

PATH_W = 1.45         # half width of a worn path
PATH_DZ = 0.11        # over the grass (0.06), just under the pavement (0.13)
PAD_DZ = 0.08
PAD_W, PAD_L = 2.6, 5.2          # gravel pad under a container group

# Worn dirt paths through the central grass belt (intersected with grass/yard below).
PATHS = [
    [(-2138, 1876), (-2120, 1871), (-2102, 1875), (-2084, 1881), (-2064, 1883), (-2050, 1879)],
    [(-2102, 1875), (-2097, 1864), (-2092, 1853), (-2089, 1845)],   # spur south to Гайтанци
    [(-2124, 1847), (-2118, 1858), (-2110, 1868)],                  # spur from the west street
    [(-2062, 1884), (-2054, 1892), (-2046, 1899)],                  # on towards 763-та
]
# Container groups on their gravel pads: (centre, row direction deg).
PADS = [((-2138, 1846), -66), ((-2070, 1840), 39)]

# Benches under the mapped trees of the belt: (x, y, facing deg).
BENCHES = [(-2119.5, 1863.5, 250), (-2108.5, 1874, 300), (-2079, 1887.5, 200), (-2062.5, 1881.5, 150)]
BINS = [(-2117.5, 1866, ), (-2106.5, 1876.5), (-2077.5, 1889.5)]

LAMPS_GAITANCI = 4        # along Гайтанци, north-west side, ~40 m apart
LAMPS_763 = 2             # along 763-та
LAMP_OFF = 4.0            # metres from the road centre line (pavement edge / grass)


def _line(name, cell):
    """A named road (all its segments merged), clipped to this cell, longest piece."""
    ls = [LineString([p[:2] for p in r["pts"]]) for r in D.roads
          if r["tags"].get("name") == name and len(r["pts"]) > 1]
    if not ls:
        return None
    g = unary_union(ls).intersection(cell_box(cell))
    parts = [p for p in shapely.get_parts(g) if p.geom_type == "LineString" and p.length > 1]
    return max(parts, key=lambda p: p.length) if parts else None


def _poles(ln, n, side, off):
    """n lamp positions along a road line at arc fraction, pushed `off` m to `side`."""
    out = []
    for f in [0.18 + 0.64 * i / max(1, n - 1) for i in range(n)]:
        q = ln.interpolate(f, normalized=True)
        q2 = ln.interpolate(min(1, f + 0.01), normalized=True)
        dx, dy = q2.x - q.x, q2.y - q.y
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L * side, dx / L * side
        # arm (local +x) points back at the road centre
        out.append((q.x + nx * off, q.y + ny * off, math.degrees(math.atan2(-ny, -nx))))
    return out


def zat(x, y, sf):
    """Standing height: terrain + the surface class we are on."""
    pt = Point(x, y)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("steps", .13), ("carriageway", 0.0),
                  ("grass", .06), ("yard", .06), ("industrial", .02), ("bare", .02)):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return float(ground(x, y)) + dz
    return float(ground(x, y)) + .06


def out(x, y, gap=.8):
    """Nudge a spot out of any traffic lane; None where it cannot be saved."""
    if not R.in_lane(x, y, .3):
        return x, y
    q = R.push_out(x, y, gap)
    if q is None or R.in_lane(q[0], q[1], .3):
        return None
    return q


def build(cell, m, lod):
    if lod:
        return                                        # far away: the ground modules carry it
    bx = cell_box(cell)
    sf = {k: g.intersection(bx) for k, g in surfaces(cell).items() if g is not None}
    solid = unary_union([g for k, g in sf.items() if k in ("building", "carriageway", "pavement", "water")])
    free = unary_union([g for k, g in sf.items() if k in ("grass", "yard")]).difference(solid.buffer(.25))
    r = rng(cell, "paths217")
    for pts in PATHS:
        ln = LineString(pts).buffer(PATH_W * r.uniform(.9, 1.1), cap_style=2, join_style=2)
        g = ln.intersection(free)
        if not g.is_empty:
            m.drape("soil", g, PATH_DZ, 2.0)
    for (cx, cy), ang in PADS:
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        ring = [(cx + ca * u - sa * v, cy + sa * u + ca * v)
                for u, v in ((-PAD_L / 2, -PAD_W / 2), (PAD_L / 2, -PAD_W / 2), (PAD_L / 2, PAD_W / 2), (-PAD_L / 2, PAD_W / 2))]
        m.drape("gravel", shapely.Polygon(ring), PAD_DZ, 1.0)


def place(cell):
    sf = surfaces(cell)
    items = []

    def add(nm, x, y, rot, k=1.0):
        q = out(x, y)
        if q is None:
            return
        items.append((nm, q[0], q[1], zat(q[0], q[1], sf), rot, k))

    # benches under the big trees, bins within a few metres of them
    for x, y, rot in BENCHES:
        add("furniture/bench_iron", x, y, rot)
    for x, y in BINS:
        add("furniture/bin_steel", x, y, 0.0)

    # waste-container groups on their pads, aligned with the street they serve
    r = rng(cell, "wd217")
    for (cx, cy), ang in PADS:
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        n = 2 if r.random() < .7 else 1
        for i in range(n):
            u = (i - (n - 1) / 2) * 1.7
            add("furniture/container_green" if r.random() < .2 else "furniture/container",
                cx + ca * u, cy + sa * u, ang + r.uniform(-3, 3))
        for _ in range(r.choice((1, 2))):              # bags that did not fit
            u, v = r.uniform(-2, 2), r.choice((-1, 1)) * r.uniform(1.1, 1.4)
            add("furniture/trashbag", cx + ca * u - sa * v, cy + sa * u + ca * v,
                r.uniform(0, 360), r.uniform(.85, 1.1))
    # two recycling bells beside the Гайтанци group
    for i, nm in enumerate(("furniture/bell_blue", "furniture/bell_green")):
        add(nm, -2068.3 + i * 1.3, 1843.0 + i * .9, 39.0)

    # street lamps where OSM mapped none: Гайтанци and 763-та
    cbx = cell_box(cell)
    for ln, n, side in ((_line("Гайтанци", cell), LAMPS_GAITANCI, 1), (_line("763-та", cell), LAMPS_763, -1)):
        if ln is None:
            continue
        for x, y, rot in _poles(ln, n, side, LAMP_OFF):
            if cbx.contains(Point(x, y)) and not R.in_lane(x, y, .3):
                items.append(("lights/lamp_steel", x, y, zat(x, y, sf), rot, 1.0))

    # small street furniture
    add("furniture/postbox", -2087.4, 1818.6, 219.0)
    add("furniture/hydrant", -2135.0, 1857.0, 20.0)
    # bollards flanking the footway at the bottom of the corner steps
    for x, y in ((-2195.8, 1801.2), (-2190.2, 1805.6)):
        add("furniture/bollard", x, y, 0.0)

    for it in items:
        yield it