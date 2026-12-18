"""c55_-19: the warehouse yard below the quarter (old produce base by Tsarichina poliana)
and a few houses strung along the service road through the trees.
Details here: worn dirt tracks between the yard and the road, a waste container group and
working vehicles by the warehouse, a bench where the road bends past the houses."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

HERE = "c55_-19"


def _on_pave(sf, x, y):
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return True
    return False


def _walk_out(mx, my, nx, ny, limit):
    step, x, y, px, py = .5, mx + nx * .4, my + ny * .4, mx, my
    for _ in range(int(limit / step) + 2):
        if R.in_lane(x, y, .1):
            return px, py
        px, py, x, y = x, y, x + nx * step, y + ny * step
    return None


def build(cell, m, lod):
    if cell != HERE or lod > 0:
        return
    bx = D.cells[cell]["bounds"]
    inside = sbox(bx[0] + .4, bx[1] + .4, bx[2] - .4, bx[3] - .4)
    r = rng(cell, "details")
    _worn_tracks(m, r, inside)


def _worn_tracks(m, r, inside):
    """Dirt worn by feet and carts: house gates to the road, and the yard shortcut
    from the warehouse gate down to the public road."""
    done = set()
    for b in sorted(D.in_cell("buildings", HERE), key=lambda b: b["id"]):
        for e in b["edges"]:
            if not e.get("road") or e.get("party", 0) > .5 or e["len"] < 3.5:
                continue
            if e.get("road_dist", 99) > 16:
                continue
            i = e["i"]
            R0, R1 = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
            mx, my = (R0[0] + R1[0]) / 2, (R0[1] + R1[1]) / 2
            nx, ny = e["normal"]
            end = _walk_out(mx, my, nx, ny, 16)
            if not end:
                continue
            d = math.hypot(end[0] - mx, end[1] - my)
            if d < 1.6 or d > 15.5:
                continue
            key = (round(mx / 6), round(my / 6), round(nx, 1))
            if key in done:
                continue
            done.add(key)
            g = LineString([(mx, my), end]).buffer(.6, cap_style=2).intersection(inside)
            if g.is_empty or g.area < 2:
                continue
            m.drape(r.choice(["gravel", "soil"]), g, dz=.09, step=2)
    # the yard itself: a broad worn patch in front of the warehouse gates
    g = LineString([(9366, -5334), (9360, -5318), (9356, -5306)]).buffer(2.2, cap_style=1).intersection(inside)
    if not g.is_empty:
        m.drape("gravel", g, dz=.08, step=2)


def place(cell):
    if cell != HERE:
        return
    sf = surfaces(cell)
    z = lambda x, y: ground(x, y) + (.13 if _on_pave(sf, x, y) else .06)
    # waste container group by the warehouse gate, aligned with the drive
    yield "furniture/container_green", 9368.5, -5327.5, z(9368.5, -5327.5), 205, 1.0
    yield "furniture/container", 9366.0, -5322.0, z(9366.0, -5322.0), 205, 1.0
    yield "furniture/trashbag", 9367.2, -5326.0, z(9367.2, -5326.0), 30, 1.0
    # a van and a car actually working at the base
    yield "vehicles/ducato", 9372.5, -5334.0, ground(9372.5, -5334.0), 25, 1.0
    yield "vehicles/vaz", 9368.0, -5331.0, ground(9368.0, -5331.0), 200, 1.0
    # bench where the road bends past the houses, under the trees
    yield "furniture/bench", 9377.5, -5243.0, z(9377.5, -5243.0), 118, 1.0