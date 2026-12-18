"""c-12_-7 (Къпина / Смрика, forest edge): the last houses before the woods.
The data already has 133 forest trees, so the cell adds the village scale: worn
dirt desire paths from a few doors down to the footpath into the forest, a small
trailhead clearing at the path's north end (board, bench, bin), fruit trees and
garden shrubs. Everything drapes over the terrain; nothing crosses a lane.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box


# ---------------------------------------------------------------- helpers (copied, cells are standalone)
def _lane_hs(cell):
    """(lane, houses) exactly as the checker defines them."""
    from ks import roads as RO
    bx = D.cells[cell]["bounds"]; near = sbox(*bx).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
                             or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
                           or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane, hs


def _free(lane, hs, x, y, bx, margin=1.5):
    if not (bx[0] + margin < x < bx[2] - margin and bx[1] + margin < y < bx[3] - margin): return False
    return not lane.contains(Point(x, y)) and not hs.contains(Point(x, y))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    sf = surfaces(cell)
    paths = sf.get("path_unpaved")
    if paths is None or paths.is_empty: return
    r = rng(cell, "spur")
    # worn dirt spurs: three doors on the east side walk down to the forest path
    for bid in ("w176844733", "w176844725", "w176844721"):
        b = D.by_id.get(bid)
        if not b: continue
        cx, cy = b.centre
        start = Point(cx, cy)
        if paths.distance(start) > 60: continue
        # nearest point on the path network, with a little wander so it is not a straight line
        end = nearest_points(paths, start)[1]
        lm = LineString([(start.x, start.y),
                         ((start.x + end.x) / 2 + r.uniform(-2, 2), (start.y + end.y) / 2 + r.uniform(-2, 2)),
                         (end.x, end.y)])
        if not lm.is_valid: continue
        try:
            m.drape("soil", lm.buffer(r.uniform(.7, 1.1), cap_style=2, join_style=2), dz=.05, step=3.0)
        except Exception:
            pass


# ---------------------------------------------------------------- place
def place(cell):
    lane, hs = _lane_hs(cell)
    bx = D.cells[cell]["bounds"]
    r = rng(cell, "garden")
    # fruit trees and shrubs in the gardens
    for b in D.buildings:
        if b.get("cell") != cell or (b.get("kind") or "") not in ("house", "yes", None): continue
        rg = rng(b["id"], "garden")
        cx, cy = b.centre
        for _ in range(3):
            ang = rg.uniform(0, 2 * math.pi); d = rg.uniform(6, 12)
            x, y = cx + math.cos(ang) * d, cy + math.sin(ang) * d
            if _free(lane, hs, x, y, bx):
                yield "trees/fruit", x, y, ground(x, y), rg.uniform(0, 360), rg.uniform(.8, 1.1)
                break
        for _ in range(2):                                         # a couple of shrubs by the fence line
            ang = rg.uniform(0, 2 * math.pi); d = rg.uniform(5, 9)
            x, y = cx + math.cos(ang) * d, cy + math.sin(ang) * d
            if _free(lane, hs, x, y, bx, margin=1.0):
                yield "trees/shrub", x, y, ground(x, y), rg.uniform(0, 360), rg.uniform(.8, 1.3)
    # trailhead at the north end of the forest path: board, bench, bin
    tx, ty = -4019.0, -2827.0
    for name, dx, dy, rot in (("furniture/info_board", 0, 0, 90), ("furniture/bench", 2.6, 1.2, 250),
                              ("furniture/bin_steel", -1.8, 1.6, 0)):
        x, y = tx + dx, ty + dy
        if _free(lane, hs, x, y, bx, margin=.8):
            yield name, x, y, ground(x, y) + .13, rot, 1.0