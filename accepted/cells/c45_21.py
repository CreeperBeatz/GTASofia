"""c45_21 (Vasil Levski East, south cell): the stops on Botgradsko shose and the villa gardens.

The tram stop on the boulevard and the bus stop at Рилска обител had nothing but a sign
pole: this file puts a bench, a bin and the stop furniture on the pavement beside them,
worn gravel aprons in front of the garages and sheds that face the street, and shrub
clusters in the villa gardens, because the map data carries no garden fences at all.
Everything stands on the height of the surface it is on, nothing in a traffic lane.
"""
import math
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAV, YARD, PATCH = .13, .06, .09          # heights above the terrain: pavement, yard/grass, worn patch on yard

def _sf(cell):
    return surfaces(cell)

def _z(x, y, sf):
    """Height above terrain an object standing here gets: by the surface class under it."""
    for k, dz in (("pavement", PAV), ("path_paved", PAV), ("yard", YARD), ("grass", YARD), ("pitch", YARD)):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return dz
    return .02

def _ok(x, y, sf):
    """True where a prop may stand: out of the traffic lanes and out of the buildings."""
    if R.in_lane(x, y, .3):
        return False
    b = sf.get("building")
    return b is None or not b.contains(Point(x, y))

def _garden_on(x, y, sf):
    """Garden planting only on soil, never on a path, lane or in a yard."""
    g = sf.get("grass")
    return g is not None and g.contains(Point(x, y))

def _on_pavement(x, y, sf):
    g = sf.get("pavement")
    return g is not None and g.contains(Point(x, y)) and _ok(x, y, sf)

def _near_pav(x, y, sf, rad=9):
    """First pavement point within rad metres of (x, y), nearest first: where stop furniture goes."""
    for rr in range(0, rad + 1):
        for a in range(0, 360, 20):
            px, py = x + rr * math.cos(math.radians(a)), y + rr * math.sin(math.radians(a))
            if _on_pavement(px, py, sf):
                return px, py
    return None

def _face(x, y, tx, ty):
    """Rotation (deg) so that a prop facing +x looks at (tx, ty)."""
    return math.degrees(math.atan2(ty - y, tx - x))

def build(cell, m, lod):
    if lod > 0:
        return
    # --- worn gravel aprons where garages and sheds open onto the street
    m.drape("gravel", sbox(7323.5, 2728.0, 7330.5, 2731.5), dz=PATCH, step=4)     # garage w448221361
    m.drape("gravel", sbox(7318.5, 2756.0, 7325.5, 2759.0), dz=PATCH, step=4)     # shed w448221347
    m.drape("gravel", sbox(7331.0, 2786.0, 7349.0, 2792.0), dz=PATCH, step=4)     # hall w448221426, south side
    # --- worn path from the bus stop across the pavement gap to the tram platform side
    m.drape("paving", sbox(7240.0, 2664.0, 7246.0, 2667.0), dz=PAV, step=2)

def place(cell):
    sf = _sf(cell)
    out = []

    def put(mod, name, x, y, rot=0.0, sc=1.0):
        if not _ok(x, y, sf):
            return
        out.append((f"{mod}/{name}", round(x, 2), round(y, 2), round(ground(x, y) + _z(x, y, sf), 2), round(rot, 1), sc))

    # --- bus stop "ул. Рилска Обител" ref 2161: sign, bench and bin on the pavement beside it
    p = _near_pav(7243.0, 2669.0, sf)
    if p:
        x, y = p
        put("furniture", "bus_sign", x, y, rot=_face(x, y, 7243.0, 2669.0))
        put("furniture", "bench_iron", x + 1.6, y, rot=_face(x + 1.6, y, 7243.0, 2669.0))
        put("furniture", "bin_steel", x - 1.4, y + .6)
    # --- tram stop "ул. Рилска Обител" ref 2159: bench and bin at the platform end
    p = _near_pav(7222.0, 2648.0, sf, rad=12)
    if p:
        x, y = p
        put("furniture", "bench_iron", x, y, rot=_face(x, y, 7222.0, 2648.0))
        put("furniture", "bin_steel", x + 1.5, y - .5)

    # --- villa gardens: shrub clusters on the street side of a few houses, none elsewhere.
    # The map has no garden fences at all (D.lines is empty), so planting is what divides
    # the gardens from the pavement here.
    houses = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("house", "yes")]
    for b in houses:
        rr = rng(b["id"], "garden")
        if rr.random() < .5:
            continue
        streets = [e for e in b["edges"] if e.get("road") and e.get("road_dist", 99) < 6]
        if not streets:
            continue
        e = rr.choice(streets)
        nx, ny = e["normal"]
        cx, cy = b["centre"]
        bx, by = b["box"]
        d = max(bx, by) * .5 + 3.5
        px, py = cx + nx * d, cy + ny * d
        if not (_garden_on(px, py, sf) and _ok(px, py, sf)):
            continue
        for i in range(3):
            sx, sy = px + rr.uniform(-1.6, 1.6), py + rr.uniform(-1.6, 1.6)
            if _garden_on(sx, sy, sf) and _ok(sx, sy, sf):
                out.append(("trees/shrub", round(sx, 2), round(sy, 2), round(ground(sx, sy) + YARD, 2), round(rr.uniform(0, 360), 1), round(rr.uniform(.8, 1.2), 2)))
    return out