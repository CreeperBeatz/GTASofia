"""c11_10 - Dom na kulturata "Krasno selo" square, bar front, mosaic, outdoor gym.

Adds what the archetypes cannot know: the paved entrance square on the SE
facade, a blank name plate over the main door, the "Alibi bar & grill"
fascia and door on the NE facade, the "Zelenoto srce" mosaic pedestal by
the park-side main entrance, and the six outdoor fitness stations that the
map puts around the small house m205 (they are building pois, so no prop
module places them).
"""
import math
import shapely
from shapely.geometry import Polygon, box
from shapely import affinity
from ks.data import D, ground, surfaces
from ks import roads as R
from signs import sign_uv

DK = "w75612454"


def _on_edge(b, edge, t, off=0.0):
    """(x, y, nx, ny, ux, uy): point on building edge at distance t, pushed off along the outward normal."""
    Rr = b.ring; p, q = Rr[edge], Rr[(edge + 1) % len(Rr)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    nx, ny = b.edges[edge]["normal"]
    return p[0] + ux * t + nx * off, p[1] + uy * t + ny * off, nx, ny, ux, uy


def _paved(cell):
    S = surfaces(cell)
    keys = ("carriageway", "pavement", "path_paved", "path_unpaved", "cycleway", "parking", "steps", "building", "tram_bed", "water")
    g = [S[k] for k in keys if k in S]
    return shapely.union_all(g) if g else shapely.Point(1e9, 1e9)


def build(cell, m, lod):
    dk = D.by_id[DK]; zg = dk.zg
    paved = _paved(cell)

    # ---- paved entrance square in front of the main door (edge 2 @ 28.48)
    x, y, nx, ny, ux, uy = _on_edge(dk, 2, 28.48, 5.5)
    ang = math.degrees(math.atan2(uy, ux))
    sq = affinity.translate(affinity.rotate(box(-9, -5.0, 9, 5.0), ang, origin=(0, 0)), x, y)
    sq = sq.difference(paved)
    if not sq.is_empty and sq.area > 0.5:
        m.drape("paving", sq, 0.13, step=2.0)
        # kerb strip along the square's outer edge
        for poly in (sq.geoms if sq.geom_type == "MultiPolygon" else [sq]):
            rr = list(poly.exterior.coords)[:-1]
            for i in range(len(rr)):
                p, q = rr[i], rr[(i + 1) % len(rr)]
                if math.dist(p, q) < 0.3: continue
                m.quad("kerb", (p[0], p[1], ground(p[0], p[1]) + 0.13), (q[0], q[1], ground(q[0], q[1]) + 0.13),
                       (q[0], q[1], ground(q[0], q[1]) + 0.21), (p[0], p[1], ground(p[0], p[1]) + 0.21))

    # ---- blank name plate over the main door (no text in the atlas for a DK)
    x, y, nx, ny, ux, uy = _on_edge(dk, 2, 28.48, 0.06)
    v0, v1, w = zg + 4.0, zg + 4.9, 4.2
    a = (x - ux * w / 2, y - uy * w / 2, v0); b = (x + ux * w / 2, y + uy * w / 2, v0)
    c = (x + ux * w / 2, y + uy * w / 2, v1); d = (x - ux * w / 2, y - uy * w / 2, v1)
    m.quad("plaster", a, b, c, d, color="#8f887a")
    m.quad("stone", (a[0], a[1], v0 - 0.08), (b[0], b[1], v0 - 0.08), b, a, color="#b9b0a0")  # sill

    # ---- "Alibi bar & grill": bar fascia + dark door + canopy on edge 3 @ 21.22
    x, y, nx, ny, ux, uy = _on_edge(dk, 3, 21.22, 0.07)
    v0, w, h = zg + 2.55, 3.4, 0.85
    a = (x - ux * w / 2, y - uy * w / 2, v0); b = (x + ux * w / 2, y + uy * w / 2, v0)
    c = (x + ux * w / 2, y + uy * w / 2, v0 + h); d = (x - ux * w / 2, y - uy * w / 2, v0 + h)
    m.quad("sign", a, b, c, d, uv=sign_uv("amenity=bar"))
    # door: dark glass panel, 5 cm off the wall
    x, y, nx, ny, ux, uy = _on_edge(dk, 3, 21.22, 0.05)
    v0, w, h = zg + 0.05, 2.6, 2.3
    m.quad("glass", (x - ux * w / 2, y - uy * w / 2, v0), (x + ux * w / 2, y + uy * w / 2, v0),
           (x + ux * w / 2, y + uy * w / 2, v0 + h), (x - ux * w / 2, y - uy * w / 2, v0 + h), color="#2c343b")
    # slim canopy over the door
    x, y, nx, ny, ux, uy = _on_edge(dk, 3, 21.22, 0.65)
    ang = math.degrees(math.atan2(uy, ux))
    can = affinity.translate(affinity.rotate(box(-2.0, -0.65, 2.0, 0.65), ang, origin=(0, 0)), x, y)
    zb = zg + 2.38
    m.prism("metal_dark", list(can.exterior.coords)[:-1], zb, zb + 0.1)

    # ---- "Zelenoto srce" mosaic: stone pedestal with a green mosaic face (edge 5 @ 4.44)
    x, y, nx, ny, ux, uy = _on_edge(dk, 5, 4.44, 2.6)
    gz = float(ground(x, y))
    ang = math.degrees(math.atan2(uy, ux))
    ped = affinity.translate(affinity.rotate(box(-1.9, -0.3, 1.9, 0.3), ang, origin=(0, 0)), x, y)
    m.prism("stone", list(ped.exterior.coords)[:-1], gz - 0.15, gz + 0.95)
    mx, my = x + nx * 0.32, y + ny * 0.32
    v0, w, h = gz + 0.02, 3.0, 0.8
    m.quad("tiles", (mx - ux * w / 2, my - uy * w / 2, v0), (mx + ux * w / 2, my + uy * w / 2, v0),
           (mx + ux * w / 2, my + uy * w / 2, v0 + h), (mx - ux * w / 2, my - uy * w / 2, v0 + h), color="#3f7350")


def place(cell):
    # outdoor gym around the small house m205 (six mapped fitness stations)
    hb = D.by_id["m205"]
    for p in hb.pois:
        if "fitness" not in p["kind"]: continue
        x, y, nx, ny, ux, uy = _on_edge(hb, p["edge"], p["at"], 2.4)
        if R.in_lane(x, y):
            q = R.push_out(x, y)
            if not q: continue
            x, y = q
        yield "furniture/fitness", x, y, float(ground(x, y)), math.degrees(math.atan2(-ny, -nx)), 1.0

    # notice board with posters beside the DK entrance
    dk = D.by_id[DK]
    x, y, nx, ny, ux, uy = _on_edge(dk, 2, 24.5, 7.0)
    q = R.push_out(x, y, 1.2)
    if q:
        yield "furniture/info_board", q[0], q[1], float(ground(*q)), math.degrees(math.atan2(uy, ux)) + 90.0, 1.0

    # bike rack at the bar corner
    x, y, nx, ny, ux, uy = _on_edge(dk, 3, 26.0, 4.0)
    q = R.push_out(x, y, 1.2)
    if q:
        yield "furniture/bike_rack", q[0], q[1], float(ground(*q)), math.degrees(math.atan2(ny, nx)), 1.0