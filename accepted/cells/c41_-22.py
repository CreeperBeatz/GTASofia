"""Cell c41_-22 (north edge of the district, three construction sites): the
graded dirt track that runs along the south side of the parcels, spoil and
ballast heaps on the empty ground, concrete pours where the site boxes stand,
and the containers / blocks / bags parked by the track.  Nothing tall goes
into the carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

TRACK_Z = 0.08      # graded gravel track, above the 0.06 scrub, below a pavement
PAVE_Z = 0.13       # concrete pours

# the site track: along the parcels, north of the diagonal road
TRACK = [(6416.0, -5877.5), (6426.0, -5880.0), (6440.0, -5882.0), (6455.0, -5884.0),
         (6470.0, -5886.0), (6485.0, -5886.0), (6500.0, -5886.0), (6515.0, -5888.0),
         (6530.0, -5891.0), (6545.0, -5891.0), (6560.0, -5892.0)]

# spoil heaps and ballast piles on the empty parcels: x, y, radius, height, mat, tint
MOUNDS = [
    (6575.0, -5860.0, 3.0, 1.5, "soil", "#8a7a5e"),
    (6580.0, -5842.0, 2.2, 1.1, "ballast", "#9a958a"),
    (6498.0, -5860.0, 2.5, 1.3, "soil", "#8f7f63"),
    (6450.0, -5850.0, 2.2, 1.0, "soil", "#8a7a5e"),
    (6436.0, -5850.0, 2.4, 1.2, "ballast", "#a09a8e"),
    (6438.0, -5868.0, 1.8, 0.9, "soil", "#94836a"),
    (6500.0, -5842.0, 1.6, 0.8, "soil", "#8a7a5e"),
    (6448.0, -5872.0, 1.5, 0.7, "ballast", "#9a958a"),
    (6494.0, -5872.0, 2.2, 1.1, "soil", "#94836a"),
    (6502.0, -5852.0, 1.8, 0.9, "ballast", "#a09a8e"),
    (6578.0, -5875.0, 2.4, 1.2, "soil", "#8a7a5e"),
    (6584.0, -5855.0, 1.6, 0.8, "ballast", "#9a958a"),
    (6496.0, -5845.0, 1.5, 0.7, "soil", "#8f7f63"),
]

# concrete pours under the site boxes (min/max corners)
POURS = [
    ((6467.0, -5888.0), (6479.0, -5884.0)),
    ((6417.0, -5882.0), (6429.0, -5878.0)),
    ((6529.0, -5893.0), (6539.0, -5889.0)),
]

DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn track: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _mound(m, x, y, rad, h, mat, tint, r):
    g = ground(x, y)
    wob = r.uniform(0.85, 1.15)
    m.revolve(mat, [(0.0, 0.0), (rad * wob, 0.0), (rad * 0.55 * wob, h * 0.72), (0.0, h)],
              (x, y, g - 0.15), 10, tint)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "site")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    _ribbon(m, TRACK, 3.5, "gravel", "#b5a98f", TRACK_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for x, y, rad, h, mat, tint in MOUNDS:
            _mound(m, x, y, rad, h, mat, tint, r)
        for (x0, y0), (x1, y1) in POURS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape("concrete", g, PAVE_Z, 8, "#a9a59d")
            for _ in range(2):                          # tyre marks and patched pours
                cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
                cy = r.uniform(min(y0, y1) + 0.4, max(y0, y1) - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        PAVE_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/container", 6532.0, -5891.0, 100),      # site office + store
        ("furniture/container_green", 6536.0, -5891.0, 100),
        ("furniture/container", 6502.0, -5887.0, 95),
        ("furniture/block", 6470.0, -5886.0, 0),            # concrete blocks / pipes
        ("furniture/block", 6476.0, -5886.0, 25),
        ("furniture/block", 6420.0, -5880.0, 10),
        ("furniture/block", 6426.0, -5880.0, -15),
        ("furniture/trashbag", 6473.0, -5885.0, 0),
        ("furniture/trashbag", 6534.5, -5890.0, 0),
        ("furniture/trashbag", 6501.0, -5885.5, 0),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()