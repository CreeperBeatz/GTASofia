"""c45_22 (Vasil Levski East, north cell): the schoolyard of SU 130 and the villa gardens.

The school yard was bare asphalt and grass, so this file lays the entrance path from the
pavement to the school door, two planters flanking it, and puts the furniture a school
yard really has there: benches, bins, bike racks, bollards, thujas at the entrance.
The villa gardens around get shrub clusters where the map data has no fence at all.
Everything stands on the height of the surface it is on, nothing in a traffic lane.
"""
import math
from shapely.geometry import Point, Polygon, box as sbox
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
    for k in ("grass",):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return True
    return False

def build(cell, m, lod):
    if lod > 0:
        return
    # --- school entrance: paved path from the pavement at the yard edge to the door,
    # routed east of the two street trees that stand in the old straight line
    m.drape("paving", Polygon([(7350.5, 2856.0), (7355.5, 2856.0), (7355.5, 2921.0), (7350.5, 2921.0)]), dz=PAV, step=4)
    m.drape("paving_slab", sbox(7340.5, 2918.5, 7356.0, 2923.5), dz=PAV, step=2)
    # --- planters flanking the path: concrete rims, soil 10 cm below the rim
    for cx, cy in ((7349.3, 2906.0), (7356.7, 2906.0)):
        m.box("concrete", (cx, cy, ground(cx, cy) + YARD + .25), (1.4, 3.0, .5), color="#a99d87")
        m.drape("soil", sbox(cx - .55, cy - 1.35, cx + .55, cy + 1.35), dz=YARD + .40, step=2)
    # --- worn gravel apron in front of the garage row, where the doors actually open
    m.drape("gravel", sbox(7243.5, 2813.0, 7256.5, 2819.5), dz=PATCH, step=4)
    # --- worn patch where the yard meets the shed row at the north of Иван Чушков
    m.drape("gravel", sbox(7298.0, 2827.0, 7314.0, 2830.0), dz=PATCH, step=4)

def place(cell):
    sf = _sf(cell)
    r = rng(cell, "yard")
    out = []

    def put(mod, name, x, y, rot=0.0, sc=1.0):
        if not _ok(x, y, sf):
            return
        out.append((f"{mod}/{name}", round(x, 2), round(y, 2), round(ground(x, y) + _z(x, y, sf), 2), round(rot, 1), sc))

    # --- benches in the yard, facing the school; bins and bike racks by the path
    for x in (7298, 7318, 7362, 7382):
        put("furniture", "bench_iron", x, 2862, rot=90)
    for x in (7303, 7323, 7367):
        put("furniture", "bin_steel", x, 2859.5)
    put("furniture", "bin_steel", 7346.0, 2915.0)
    put("furniture", "bike_rack", 7342.0, 2920.5)
    put("furniture", "bike_rack", 7345.0, 2920.5)
    for x in (7349.5, 7356.5):
        put("furniture", "bollard", x, 2857.5)
    # --- planters get shrubs, the door gets a pair of thujas
    for cx, cy in ((7349.3, 2906.0), (7356.7, 2906.0)):
        for dy in (-1.0, 0.0, 1.0):
            put("trees", "shrub", cx, cy + dy, rot=r.uniform(0, 360), sc=.7)
    put("trees", "thuja", 7338.5, 2921.0)
    put("trees", "thuja", 7357.5, 2921.0)

    # --- villa gardens: shrub clusters on the street side of a few houses, none elsewhere.
    # The map has no garden fences at all (D.lines is empty), so planting is what divides
    # the gardens from the pavement here.
    houses = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("house", "yes")]
    for b in houses:
        rr = rng(b["id"], "garden")
        if rr.random() < .55:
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