"""c02_21 - the deep wood of Западен парк with the big car park on its south edge
and one warehouse in the corner by the service road.  The generic ground lays the
wood floor, the parking surface with its bay lines and the park fence; vehicles
park themselves.  What this file adds (props only, nothing at lod 0/1 from build):
  - waste bins at both ends of the car park where people leave from the wood
  - bollards where the car park meets the footpath by the warehouse
  - an iron bench and a park lamp at the wood edge above the car park
  - a bin and a cabinet by the warehouse door
Everything is checked against the traffic lanes and the parking bays.
"""
import math
import shapely
from shapely.geometry import LineString, Point

from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c02_21"


def build(cell, m, lod):
    """Worn dirt desire lines from the car park into the wood (the paths people
    actually take to the benches), only at lod 0."""
    if lod:
        return
    sf = surfaces(cell)
    wood = sf.get("wood")
    bx = shapely.box(*D.cells[cell]["bounds"]).buffer(.02)
    for i, (a, b) in enumerate((((-1396.0, 2641.0), (-1392.0, 2652.0)),
                                ((-1268.0, 2641.0), (-1272.0, 2652.0)),
                                ((-1282.0, 2641.0), (-1290.0, 2658.0)))):
        rr = rng("desire", i)
        line = LineString([a, b])
        patch = line.buffer(rr.uniform(.55, .8), cap_style=2)
        if wood is not None:
            patch = patch.intersection(wood)
        patch = patch.intersection(bx)
        if patch.is_empty or patch.area < 2:
            continue
        m.drape("soil", patch, .02, step=1.5, color=["#8d7f66", "#948468", "#87795f"][i % 3])
    m.cover("c02_21")


def place(cell):
    bx = shapely.box(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    wood = sf.get("wood")
    park = sf.get("parking")
    pave = shapely.union_all([q for q in (sf.get("path_paved"),) if q is not None]) if sf.get("path_paved") else shapely.Polygon()
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()])
    hs = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    for g in (wood, park, pave, lane, hs):
        if g is not None:
            shapely.prepare(g)
    r = rng("c02_21", "props")

    def ok(x, y, on=None):
        p = Point(x, y)
        if not bx.contains(p) or lane.contains(p) or hs.contains(p):
            return False
        if park is not None and park.contains(p):
            return False                      # no props inside the bays (cars live there)
        if on is not None and not on.contains(p):
            return False
        return not R.in_lane(x, y, .25)

    def z_at(x, y):
        z = ground(x, y)
        p = Point(x, y)
        if pave.contains(p) or (sf.get("path_paved") and sf["path_paved"].contains(p)):
            z += .13
        return z

    # ---- bins at the wood-side ends of the car park (north of the bays, on the wood edge)
    for x in (-1396.0, -1268.0):
        if ok(x, 2641.0, wood):
            yield "furniture/bin_steel", x, 2641.0, z_at(x, 2641.0), r.uniform(0, 360), 1.0

    # ---- bollards between car park and the footpath by the warehouse
    for x in (-1262.0, -1259.5, -1257.0):
        if ok(x, 2622.0):
            yield "furniture/bollard", x, 2622.0, ground(x, 2622.0) + .06, r.uniform(0, 360), 1.0

    # ---- bench + park lamp at the wood edge above the car park
    if ok(-1282.0, 2641.0, wood):
        yield "furniture/bench_iron", -1282.0, 2641.0, ground(-1282.0, 2641.0) + .06, 180.0 + r.uniform(-6, 6), 1.0
    if ok(-1276.0, 2643.0, wood):
        yield "lights/lamp_park", -1276.0, 2643.0, ground(-1276.0, 2643.0) + .06, r.uniform(0, 360), 1.0

    # ---- warehouse (w425426419 at -1232..-1219 / 2595..2609): bin + cabinet by the door
    if ok(-1224.0, 2612.0, pave):
        yield "furniture/bin_steel", -1224.0, 2612.0, z_at(-1224.0, 2612.0), r.uniform(0, 360), 1.0
    if ok(-1228.5, 2612.5, pave):
        yield "furniture/cabinet", -1228.5, 2612.5, z_at(-1228.5, 2612.5), r.uniform(0, 360), 1.0