"""c11_27 (Melnik / Varna / Tran quarter): the courtyards between the panels are
bare earth - a worn path network from every mapped entrance, a loop round the
west court, spokes to the six playground points, the kiosk corner and the
garages. Playground equipment at the six mapped playground points.
"""
import math
import shapely
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces

CELL = "c11_27"
PATH_DZ = 0.10          # above grass (0.06), below the 0.2 m lane-test height


def _avoid(cell):
    S = surfaces(cell)
    keep = ("carriageway", "pavement", "path_paved", "path_unpaved", "parking",
            "pitch", "playground", "water", "tram_bed", "steps", "cycleway", "building")
    gs = [S[k] for k in keep if k in S and S[k] is not None and not S[k].is_empty]
    return shapely.union_all(gs) if gs else shapely.Point(1e9, 1e9)


def _worn(m, pts, w, r, avoid, color=None):
    q = []
    for i, p in enumerate(pts):
        if 0 < i < len(pts) - 1:
            q.append((p[0] + r.uniform(-.7, .7), p[1] + r.uniform(-.7, .7)))
        else:
            q.append(tuple(p))
    bx = D.cells[CELL]["bounds"]
    g = shapely.LineString(q).buffer(w / 2, cap_style=1, join_style=2).difference(avoid)
    g = g.intersection(shapely.box(bx[0] - 2, bx[1] - 2, bx[2] + 2, bx[3] + 2))
    if g.is_empty:
        return
    m.drape("soil", g, PATH_DZ, step=2, color=color)


def _entrs(bid):
    """World xy of every mapped entrance of a building (edge + distance along it)."""
    b = D.by_id[bid]
    ring = list(b.poly().exterior.coords)
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    out = []
    for e in b.entrances:
        i = e["edge"]
        p, q = ring[i], ring[i + 1]
        L = math.dist(p, q) or 1.0
        t = min(max(e["at"] / L, 0.0), 1.0)
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        dx, dy = x - cx, y - cy                      # away from the middle
        L2 = math.hypot(dx, dy) or 1.0
        out.append((x, y, dx / L2, dy / L2))
    return out


def _stub_paths(m, bid, reach, w, r, avoid):
    """One worn spur from each entrance outwards, joined by a path along the row."""
    es = _entrs(bid)
    if not es:
        return
    ends = [(x + ux * reach, y + uy * reach) for x, y, ux, uy in es]
    for (x, y, _ux, _uy), (ex, ey) in zip(es, ends):
        _worn(m, [(x, y), ((x + ex) / 2, (y + ey) / 2), (ex, ey)], w, r, avoid)
    _worn(m, ends, w + .2, r, avoid)


def build(cell, m, lod):
    if lod:
        return
    r = rng(CELL, "paths")
    avoid = _avoid(cell)

    # spurs from every mapped entrance of the six panel blocks
    for bid, reach in (("w166928635", 7.0),    # bl.168
                       ("w196975522", 7.0),    # bl.354
                       ("w196975525", 6.0),    # bl.355
                       ("w166930129", 6.0),    # bl.364
                       ("w166930103", 6.0),    # bl.361
                       ("w166930107", 6.0)):   # bl.363
        _stub_paths(m, bid, reach, 2.0, r, avoid)

    # west court: bl.355 row round to the bl.354 row, past the tower
    _worn(m, [(436.7, 3836.2), (445, 3832), (455, 3828), (462.2, 3830.7)], 2.2, r, avoid)
    _worn(m, [(427.5, 3822.3), (420, 3840), (410, 3852), (406, 3855)], 2.0, r, avoid)
    # kiosk corner and the cross path east
    _worn(m, [(470, 3820), (460, 3810), (449, 3803)], 2.0, r, avoid)
    _worn(m, [(505, 3815), (520, 3822), (533, 3825)], 2.0, r, avoid)
    _worn(m, [(476, 3821), (488, 3840), (496, 3856), (505, 3872)], 2.4, r, avoid)
    _worn(m, [(505, 3872), (522, 3882), (538, 3892), (550, 3899)], 2.4, r, avoid)
    _worn(m, [(505, 3872), (509, 3890), (512, 3905)], 2.0, r, avoid)
    # north up the east court between bl.364 and bl.361/363
    _worn(m, [(550, 3899), (556, 3915), (560, 3930), (556, 3944)], 2.2, r, avoid)
    _worn(m, [(576.8, 3938.9), (572, 3955), (568, 3970)], 2.0, r, avoid)
    # west: from the bl.168 row south to the fitness corner and the bench
    _worn(m, [(456.6, 3887.7), (452, 3893), (450, 3900)], 2.0, r, avoid)
    # garages and the little house out west
    _worn(m, [(412, 3956), (425, 3940), (440, 3920), (450, 3902)], 2.2, r, avoid)


def place(cell):
    g = lambda x, y: float(ground(x, y)) + 0.06
    r = rng(CELL, "play")
    # the six mapped playground points get real equipment
    yield "furniture/swing", 449.4, 3803.1, g(449.4, 3803.1), r.uniform(0, 360), 1.0
    yield "furniture/climbing_frame", 406.2, 3855.1, g(406.2, 3855.1), r.uniform(0, 360), 0.9
    yield "furniture/seesaw", 512.1, 3905.3, g(512.1, 3905.3), r.uniform(0, 360), 1.0
    yield "furniture/spring_rider", 567.8, 3970.3, g(567.8, 3970.3), r.uniform(0, 360), 1.0
    yield "furniture/slide", 532.8, 3825.0, g(532.8, 3825.0), r.uniform(0, 360), 1.0
    yield "furniture/swing", 502.4, 3856.7, g(502.4, 3856.7), r.uniform(0, 360), 0.9
    yield "furniture/fitness", 452.0, 3897.0, g(452.0, 3897.0), 90.0, 1.0
    yield "furniture/bench", 498.0, 3866.0, float(ground(498, 3866)) + 0.02, 150.0, 1.0
    yield "furniture/bench", 450.0, 3900.0, float(ground(450, 3900)) + 0.02, 0.0, 1.0