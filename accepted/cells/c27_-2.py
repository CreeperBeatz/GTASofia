"""c27_-2 (Софийски зоопарк, северният вход: билети, езерото, Павилионът): detail.

The entrance quarter: the ticket guard house and the small entrance hall by the
car drive, the pavilion cafe with its bench cluster, the lake with waterfowl to
the south-west and the big pedestrian yard by the parking. build() adds the
worn and paved ground the map leaves blank:

  * a dirt fringe along the paved footways that cross the cell,
  * trodden pads where the car drive meets the ticket window and at the foot
    of the entrance hall,
  * a small paving terrace in front of the pavilion cafe's south door.

place(): drinking fountain and bin at the ticket window, a bike rack by the
cafe, two terrace benches facing the pavilion. All off the lanes and out of
the buildings.
"""
import math

import shapely
from ks import D, ground, rng

SOIL = "#a5977a"          # trodden dirt
SOIL2 = "#9c8f74"
PAVE = "#c0bab0"          # cafe terrace slabs, a shade warmer than the paths
FRINGE_W = .55


# ---- helpers (copied into every cell file; they must stand alone) ----
def _fringe(m, r, box, color):
    """Worn dirt border along one mapped paved footway, clipped to the cell."""
    tags = r.get("tags") or {}
    if tags.get("bridge") or tags.get("tunnel"):
        return
    surf = (tags.get("surface") or "").lower()
    if surf and surf not in ("asphalt", "paving_stones", "concrete", "sett", "paved"):
        return
    g = shapely.LineString(r["pts"]).buffer(r["width"] / 2 + FRINGE_W, cap_style=1, join_style=1)
    g = g.intersection(box.buffer(1.0))
    if g.is_empty:
        return
    m.drape("soil", g, .08, 2, color)


def _pad(m, x, y, rad, color=SOIL, dz=.075):
    m.drape("soil", shapely.Point(x, y).buffer(rad, resolution=10), dz, 2, color)


def build(cell, m, lod):
    if lod:
        return                                      # far view: the ground modules carry it
    r = rng(cell, "zoo")
    box = shapely.box(*D.cells[cell]["bounds"])

    # worn borders along the paved footways
    for rd in D.roads:
        if rd.get("kind") not in ("footway", "path", "pedestrian"):
            continue
        try:
            ls = shapely.LineString(rd["pts"])
        except Exception:
            continue
        if not ls.intersects(box):
            continue
        _fringe(m, rd, box, r.choice([SOIL, SOIL, SOIL2]))

    # trodden ground at the ticket window and the car drive head
    _pad(m, 3728.0, -1944.0, 2.2)
    _pad(m, 3726.5, -1957.5, 1.8, color=SOIL2)
    # a worn line from the drive to the pavilion cafe, past the benches
    g = shapely.LineString([(3724, -1946), (3716, -1958), (3709, -1972), (3706, -1984)]).buffer(.65, cap_style=2, join_style=1)
    m.drape("soil", g.intersection(box.buffer(1.0)), .07, 2, r.choice([SOIL, SOIL2]))

    # cafe terrace: small paving slab in front of the pavilion's south door
    t = shapely.box(3700.2, -1999.6, 3706.0, -1994.6).intersection(box)
    m.drape("paving_slab", t, .10, 2, PAVE)


def place(cell):
    r = rng(cell, "props")
    g = ground
    # drinking fountain and bin at the ticket window (west of the guard house)
    yield "furniture/drinking_fountain", 3723.5, -1961.0, g(3723.5, -1961.0) + .06, 180, 1.0
    yield "furniture/bin_steel", 3726.0, -1956.5, g(3726.0, -1956.5) + .06, r.uniform(0, 360), 1.0
    # bike rack by the cafe, on the grass east of the pavilion
    yield "furniture/bike_rack", 3706.8, -1992.0, g(3706.8, -1992.0) + .06, 95, 1.0
    # two benches on the new terrace, facing the pavilion
    yield "furniture/bench", 3702.0, -1997.6, g(3702.0, -1997.6) + .10, 90, 1.0
    yield "furniture/bench", 3704.4, -1997.6, g(3704.4, -1997.6) + .10, 90, 1.0