"""c26_-2 (Софийски зоопарк, север: Големи котки / аквариум и терариум): ground detail.

Dense map: 84 wall lines and 43 fences already close the animal yards, the
curved "Големи котки, аквариум и терариум" hall stands in the middle and a
row of picnic tables sits south-east. build() adds the trodden ground the map
leaves as plain grass:

  * a worn dirt fringe along the paved footways crossing the cell,
  * dirt pads on the visitor side of every mapped gate around the big-cats
    hall (queues stand there, the grass is dead),
  * a gravel apron around the aviary and the toilets block,
  * a hardstanding pad under the picnic-table cluster.

place(): two bins at the gates people actually use. Nothing in a lane or a
building; every pad is clipped to the cell box.
"""
import math

import shapely
from ks import D, ground, rng

SOIL = "#a5977a"          # trodden dirt
SOIL2 = "#9c8f74"
GRAVEL = "#b2ab9c"
HARD = "#b8ab8e"          # worn hardstanding under the picnic tables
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


def _apron(m, poly, w=1.4, dz=.07, color=GRAVEL, box=None):
    """Gravel ring around a building outline."""
    ring = poly.buffer(w, join_style=1).difference(poly.buffer(-.2))
    if box is not None:
        ring = ring.intersection(box.buffer(1.5))
    for q in getattr(ring, "geoms", [ring]):
        if q.geom_type != "Polygon" or q.area < 1:
            continue
        m.drape("gravel", q, dz, 3, color)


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

    # the big-cats hall and its gate queue pads
    hall = shapely.Polygon(D.by_id["w231916000"]["ring"])
    hc = hall.centroid
    for p in D.points.get("gate", []):
        if p.get("cell") != cell:
            continue
        g = shapely.Point(p["x"], p["y"])
        if not hall.distance(g) < 12:               # only the hall's own gates
            continue
        n = hall.boundary.interpolate(hall.boundary.project(g))
        vx, vy = g.x - n.x, g.y - n.y
        ln = math.hypot(vx, vy) or 1.0
        c = shapely.Point(g.x + vx / ln * 1.9, g.y + vy / ln * 1.9)
        _pad(m, c.x, c.y, 2.0, r.choice([SOIL, SOIL2]))

    # gravel aprons: the aviary and the toilets block
    for bid in ("w1314899578", "w1313935841"):
        b = D.by_id.get(bid)
        if b is None or b["cell"] != cell:
            continue
        _apron(m, shapely.Polygon(b["ring"]), w=1.3, dz=.07, box=box,
               color=r.choice([GRAVEL, "#ada695"]))

    # hardstanding under the mapped picnic-table cluster (south-east corner)
    m.drape("gravel", shapely.Point(3588.5, -1929.5).buffer(6.5, resolution=12)
            .intersection(box.buffer(1.0)), .07, 3, HARD)


def place(cell):
    r = rng(cell, "props")
    g = ground
    # bins where the queue pads are: south gate of the cats hall, east gates
    yield "furniture/bin_steel", 3485.4, -1940.9, g(3485.4, -1940.9) + .06, r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", 3553.1, -1938.5, g(3553.1, -1938.5) + .06, r.uniform(0, 360), 1.0