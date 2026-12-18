"""c38_15 Poduyane — hand details for the block between Kaipakchalan / Kademiya /
Ilariion Dragostinov: the school fore-court of ПГТ „Макгахан“, the little park with
the playground, the customers' parking by Velcho Atanasov and the two long-standing
construction plots.

What this file adds (lod 0 only, everything deterministic, z from ground()):
- a paved desire path from the Kademiya pavement across the school fore-court to the
  jog in the south facade, and a short entry path from the west pavement into the park;
- galvanised sheet fencing around the two landuse=construction plots (one run, so the
  shared edge between the plots is fenced once);
- street furniture by place(): benches / bin / bike racks at the school, park benches
  and a bin, picnic-table terraces at the two ground-floor POIs (K?6 and K49),
  two park lamps + entrance bollards at the parking, a site container with trash bags.
"""
import math

import shapely
from shapely.geometry import LineString, Point, Polygon

from ks import D, ground, rng, surfaces, cell_box

# ---- sizes (m) ------------------------------------------------------------------
FENCE_H = 2.05          # construction sheet-fence height
FENCE_STEP = 2.6        # fence post spacing
FENCE_POST = .07        # square post section
FENCE_PANEL = .05       # panel stands this far inside the post line
SCHOOL_PATH_W = 2.2     # desire path across the school fore-court
PARK_PATH_W = 1.8       # park entry path

SCHOOL_PATH = [(5916.5, 1537.8), (5913.0, 1545.0), (5910.0, 1553.8)]
PARK_PATH = [(5935.0, 1428.5), (5943.5, 1428.5)]


def _lines(g):
    """Every LineString inside any geometry."""
    if g is None or g.is_empty: return
    if g.geom_type == "LineString": yield g
    elif g.geom_type == "MultiLineString":
        yield from g.geoms
    elif g.geom_type == "GeometryCollection":
        for q in g.geoms: yield from _lines(q)


def _cut(poly, sf, *keys, buf=0.0):
    for k in keys:
        g = sf.get(k)
        if g is not None and not g.is_empty:
            poly = poly.difference(g.buffer(buf) if buf else g)
    return poly


def _fence_run(m, line, r):
    """One run of construction fence: steel posts + a sheet panel between them, both faces."""
    n = max(1, round(line.length / FENCE_STEP))
    pts = [line.interpolate(i / n, normalized=True) for i in range(n + 1)]
    for p in pts:
        gz = ground(p.x, p.y)
        m.box("metal_dark", (p.x, p.y, gz + FENCE_H / 2), (FENCE_POST, FENCE_POST, FENCE_H), 0.0, "#6f7570")
    for a, b in zip(pts, pts[1:]):
        za, zb = ground(a.x, a.y), ground(b.x, b.y)
        col = r.choice(["#8b948b", "#87908a", "#90968c", "#828d86"])     # faded sheet green-greys
        q = [(a.x, a.y, za + .10), (b.x, b.y, zb + .10), (b.x, b.y, zb + FENCE_H), (a.x, a.y, za + FENCE_H)]
        m.quad("flat", *q, color=col)
        m.quad("flat", *q[::-1], color=col)


def _construction_fence(m, cell):
    """Sheet fencing around the construction plots; nothing across a road, pavement or building."""
    areas = [a for a in D.in_cell("areas", cell) if a.get("kind") == "landuse=construction"]
    if not areas: return
    near = cell_box(cell).buffer(5)
    blds = [Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(near)]
    blocked = shapely.union_all([b.buffer(.55) for b in blds]) if blds else None
    sf = surfaces(cell)
    for k in ("carriageway", "pavement", "parking", "tram_bed"):
        g = sf.get(k)
        if g is not None and not g.is_empty:
            blocked = g.buffer(.35) if blocked is None else shapely.union_all([blocked, g.buffer(.35)])
    site = shapely.union_all([Polygon(a["ring"]) for a in areas])
    ext = LineString(site.exterior.coords) if site.geom_type == "Polygon" else \
        shapely.MultiLineString([p.exterior for p in site.geoms])
    r = rng(cell, "sitefence")
    for ln in _lines(ext.difference(blocked) if blocked is not None else ext):
        if ln.length > 1.5: _fence_run(m, ln, r)


def build(cell, m, lod):
    if lod: return                                             # near only; the far view keeps the plain ground
    sf = surfaces(cell)
    # desire path across the school fore-court, from the Kademiya pavement to the facade jog
    p = LineString(SCHOOL_PATH).buffer(SCHOOL_PATH_W / 2, cap_style=2, join_style=2)
    m.drape("paving", _cut(p, sf, "pavement", "carriageway", "building", "tram_bed", "water"), dz=.13, step=2, color="#b6b2aa")
    # entry path from the west pavement into the park, stopping at the playground sand
    p = LineString(PARK_PATH).buffer(PARK_PATH_W / 2, cap_style=2, join_style=2)
    m.drape("paving", _cut(p, sf, "pavement", "carriageway", "building", "playground", "parking", "water"), dz=.13, step=2, color="#b0aca4")
    _construction_fence(m, cell)


def place(cell):
    sf = surfaces(cell)

    def z(x, y):
        p = Point(x, y)
        for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13),
                      ("grass", .06), ("yard", .06), ("wood", .06), ("flowerbed", .06),
                      ("playground", .06), ("pitch", .06), ("path_unpaved", .02),
                      ("parking", 0.0), ("bare", 0.0), ("industrial", 0.0)):
            g = sf.get(k)
            if g is not None and g.contains(p): return ground(x, y) + dz
        return ground(x, y) + .06

    def F(name, x, y, rot, s=1.0):
        return "furniture/" + name, x, y, z(x, y), rot, s

    yield from (
        # school fore-court: two benches by the path, a bin, bike racks at the gate
        F("bench", 5914.8, 1546.5, 220), F("bench", 5906.5, 1550.0, 45),
        F("bin_steel", 5915.6, 1543.6, 0),
        F("bike_rack", 5919.0, 1538.8, 30), F("bike_rack", 5920.2, 1539.6, 30),
        # park: benches looking at the playground, a bin at the west entry
        F("bench", 5937.0, 1430.0, 100), F("bench", 5952.5, 1433.5, 230),
        F("bin_steel", 5937.8, 1431.0, 0),
        # restaurant terrace at Каймакчалан 26 (POI on the park side), cafe table at Каймакчалан 49
        F("picnic_table", 5935.8, 1421.1, 300), F("bin_steel", 5935.2, 1420.6, 0),
        F("picnic_table", 5833.6, 1482.2, 130), F("bin_steel", 5834.4, 1482.9, 0),
        # customers' parking: two park lamps, bollards at the east entrance
        ("lights/lamp_park", 5803.0, 1492.5, z(5803.0, 1492.5), 0.0, 1.0),
        ("lights/lamp_park", 5816.0, 1506.5, z(5816.0, 1506.5), 180.0, 1.0),
        F("bollard", 5818.5, 1495.5, 0), F("bollard", 5818.5, 1500.5, 0),
        # construction sites: a site container, a few bags that did not make it
        F("container", 5852.0, 1488.0, 205),
        F("trashbag", 5853.5, 1487.0, 40), F("trashbag", 5854.5, 1487.6, 190, .9),
        F("container", 5860.0, 1545.0, 95),
    )