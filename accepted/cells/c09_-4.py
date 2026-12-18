"""c09_-4 the bl. 200 / 201 estate (late-80s prefab slabs): the paved walk along the
service road through the estate with its benches and bins, and the dirt track down to
the little utility shed at the forest edge."""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

PAVE_Z = 0.13


def _free(cell):
    bu = [shapely.Polygon(b["ring"], b["holes"] or None) for b in D.buildings
          if shapely.Polygon(b["ring"]).intersects(shapely.box(*D.cells[cell]["bounds"]).buffer(60))]
    bu = shapely.union_all(bu)
    sf = surfaces(cell)
    keep = [sf[k] for k in ("carriageway", "pavement", "path_paved", "path_unpaved", "parking", "steps")
            if sf.get(k) is not None and not sf[k].is_empty]
    return bu, (shapely.union_all(keep) if keep else shapely.Polygon())


def build(cell, m, lod):
    bu, busy = _free(cell)
    step = 4.0 if lod == 0 else 16.0

    def pave(pts, w=1.4, dz=PAVE_Z, mat="paving_slab", col="#b6b2aa"):
        g = LineString(pts).buffer(w, cap_style=2, join_style=2).difference(bu).difference(busy)
        for q in shapely.get_parts(g):
            if q.geom_type == "Polygon" and q.area > 2: m.drape(mat, q, dz, step, col)

    # the main walk along the service road, from its west end to the north-east corner
    pave([(24, -2321), (36, -2326), (46, -2323), (56, -2318), (66, -2312), (76, -2307),
          (86, -2302), (96, -2296), (106, -2288), (116, -2283), (124, -2282)])
    # spur from the walk down to the sheds' side of bl. 200
    pave([(46, -2324), (44, -2336), (42, -2344)], w=1.2)
    # dirt track from the service road down to the utility shed at the wood edge
    g = LineString([(112, -2279), (107, -2266), (105, -2256)]).buffer(1.5, cap_style=2, join_style=2)
    g = g.difference(bu).difference(busy)
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > 2: m.drape("gravel", q, 0.07, step, "#c9c2b2")


def place(cell):
    g = ground
    ok = lambda x, y: not R.in_lane(x, y, 0.4)
    z = lambda x, y: g(x, y) + PAVE_Z
    # benches on the walk, turned towards the slabs
    if ok(56, -2318): yield "furniture/bench", 56, -2318, z(56, -2318), 250, 1.0
    if ok(86, -2302): yield "furniture/bench", 86, -2302, z(86, -2302), 250, 1.0
    # bins beside them
    if ok(58.5, -2317): yield "furniture/bin_steel", 58.5, -2317, z(58.5, -2317), 0, 1.0
    if ok(88.5, -2301): yield "furniture/bin_steel", 88.5, -2301, z(88.5, -2301), 0, 1.0
    # bike rack at the foot of the spur
    if ok(44.5, -2334): yield "furniture/bike_rack", 44.5, -2334, z(44.5, -2334), 90, 1.0
    # bollards where the walk leaves the service road at the west end
    for x, y in ((26, -2322.5), (29, -2324)):
        if ok(x, y): yield "furniture/bollard", x, y, z(x, y), 0, 1.0
    # an electric cabinet beside the track, by the little shed
    if ok(108, -2260): yield "furniture/cabinet_s", 108, -2260, g(108, -2260), 45, 1.0