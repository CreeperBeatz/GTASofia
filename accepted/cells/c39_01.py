"""Cell c39_01: the Musaigenitsa market row, the boulevard pavement and the yards
behind it. The market plaza already has its paved walk from the paths module; what
is missing is the life on it: benches and steel bins on the walk in front of the
rows, bins at the parking, desire lines worn across the grass between the market
and the parking / the boulevard, and worn paths between the apartment blocks of
the yards to the south. The playground at the east edge is equipped by the
furniture module itself."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

# ---- sizes (m) ---------------------------------------------------------------
PATH_W = 0.9            # half width of a worn desire line (1.8 m across)
PATH_DZ = 0.09          # above every yard patch (grass_dry .06)
FOOT_DZ = 0.06          # feet on grass / yard
PAVE_DZ = 0.13          # ... and on pavement / path_paved

# desire lines: market -> parking, market -> boulevard, and the yard paths
WAYS = [
    [(6042, -1376), (6062, -1368), (6084, -1362)],
    [(6060, -1366), (6080, -1370), (6092, -1372)],
    [(6070, -1260), (6085, -1248), (6098, -1238)],
    [(6100, -1262), (6112, -1250), (6120, -1238)],
]
WEAR = ("#b0a48f", "#b6aa95", "#a89c88", "#b2a691")


def build(cell, m, lod):
    if lod > 1:
        return
    step = 3.0 if lod == 0 else 6.0
    for w, col in zip(WAYS, WEAR):
        g = LineString(w).buffer(PATH_W, cap_style=2, join_style=2).intersection(cell_box(cell))
        if g.is_empty:
            continue
        m.drape("gravel", g, PATH_DZ, step, col)


# ---- things that stand ------------------------------------------------------------
def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        p = Point(x, y)
        for k in ("pavement", "path_paved", "parking"):
            g = sf.get(k)
            if g is not None and shapely.covers(g, p):
                return float(ground(x, y)) + PAVE_DZ
        return float(ground(x, y)) + FOOT_DZ

    def safe(x, y):
        if RO.in_lane(x, y, .25):
            q = RO.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4:
                return None
            return q
        return (x, y)

    def rot_to(x, y, tx, ty):
        return math.degrees(math.atan2(ty - y, tx - x))

    out = []
    # market walk: benches face the rows, bins at both ends of the walk
    for x, y, rot in ((6038, -1380, 215), (6041, -1378, 215), (6062, -1342, 124), (6068, -1337, 124)):
        q = safe(x, y)
        if q:
            out.append(("furniture/bench", q[0], q[1], z(*q), rot, 1.0))
    for x, y in ((6036, -1382), (6044, -1376), (6066, -1340), (6090, -1363)):
        q = safe(x, y)
        if q:
            out.append(("furniture/bin_steel", q[0], q[1], z(*q), rng(x, y, "bin").uniform(0, 360), 1.0))
    # one bench in the yard between the blocks, by the worn path
    q = safe(6088, -1240)
    if q:
        out.append(("furniture/bench", q[0], q[1], z(*q), rot_to(*q, 6098, -1238), 1.0))
    # bike rack by the market walk, where the shoppers park their bikes
    q = safe(6035, -1377)
    if q:
        out.append(("furniture/bike_rack", q[0], q[1], z(*q), 35.0, 1.0))
    return out