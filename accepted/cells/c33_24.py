"""c33_24 detail: the east end of Hadzhi Dimitar — the 1977-80 panel row бл.190/191/192 on Уошбърн,
бл.91 tower and бл.78 (2008, shops on the ground) on Васил Петлешков, the restaurant "при Хаджията",
the bakery, and the kindergarten with its walled yard. Added here: door aprons, the shop-front
pavement, courtyard benches and bins, a small play corner in the kindergarten yard and the
restaurant's summer tables."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

CELL = "c33_24"
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
      "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
      "playground": 0.06, "flowerbed": 0.06, "parking": 0.0}

_B = {}
_SF = {}

_BOX = None


def _clip(g):
    """geometry clipped to this cell's box: nothing may leave the cell"""
    global _BOX
    if _BOX is None: _BOX = cell_box(CELL)
    g = g.intersection(_BOX)
    return g if (g is not None and not g.is_empty) else Polygon()


def _p(nm):
    """prop name for place(): module-qualified"""
    return nm if "/" in nm else "furniture/" + nm


WALK_C = ("#b9b4a8", "#b3aea2", "#bdb8ac")


def walks(cell, m, r, skip=()):
    """a concrete walk strip along every street-facing wall: the empty grass band between
    facade and pavement is where people walk, so it gets paved (2 cm above the pavement)"""
    for bid, b in _bs(cell).items():
        if bid in skip: continue
        for e in b["edges"]:
            if e["party"] > 0.5 or not e.get("road"): continue
            if e.get("road_dist", 9) < 2.8 or e["len"] < 6: continue
            p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = e["normal"]
            m.drape("paving", _clip(rect(p[0] + ux * L / 2, p[1] + uy * L / 2, ux, uy, nx, ny,
                                         min(L - 0.4, e["len"] - 0.4), -0.1, 1.9)),
                    dz=0.15, step=2.0, color=r.choice(WALK_C))



def _bs(cell):
    if not _B:
        for b in D.in_cell("buildings", cell): _B[b["id"]] = b
    return _B


def _sf(cell):
    if not _SF:
        g = surfaces(cell)
        for k in BLOCK: g.pop(k, None)
        _SF.update(g)
    return _SF


def cls_at(cell, x, y):
    pt = Point(x, y)
    for k, g in _sf(cell).items():
        if g is not None and not g.is_empty and shapely.covers(g, pt): return k
    return None


def z_at(cell, x, y, c=None):
    c = c if c is not None else cls_at(cell, x, y)
    return float(ground(x, y)) + DZ.get(c or "", 0.0)


def ent_pts(b):
    ring, E = b["ring"], {e["i"]: e for e in b["edges"]}
    out = []
    for e in b["entrances"]:
        ed = E.get(e["edge"])
        if ed is None or ed["party"] > 0.5: continue
        p, q = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 0.5: continue
        t = min(max(e["at"] / L, 0.05), 0.95)
        x, y = p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])
        nx, ny = ed["normal"]
        out.append((x, y, nx, ny, (q[0] - p[0]) / L, (q[1] - p[1]) / L))
    return out


def rect(x, y, ux, uy, nx, ny, w, d0, d1):
    return Polygon([(x + ux * a + nx * d, y + uy * a + ny * d)
                    for a, d in ((-w / 2, d0), (w / 2, d0), (w / 2, d1), (-w / 2, d1))])


def ok_spot(cell, x, y, gap=0.35):
    if R.in_lane(x, y, 0.3): return False
    c = cls_at(cell, x, y)
    if c in BLOCK or c is None: return False
    for b in _bs(cell).values():
        if shapely.distance(Point(x, y), Polygon(b["ring"])) < gap: return False
    return True


def longest_edge(b, road=True):
    best, bl = None, 0.0
    for e in b["edges"]:
        if e["party"] > 0.5: continue
        if road and not e.get("road"): continue
        if e["len"] > bl: best, bl = e, e["len"]
    return best


def edge_frame(b, e):
    p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    return p[0], p[1], (q[0] - p[0]) / L, (q[1] - p[1]) / L, e["normal"], L


def links(cell, m, r):
    """worn paved desire lines from every staircase door across the yard to the pavement:
    these yards are 15-35 m deep and people cut exactly these corners all year"""
    for bid, b in _bs(cell).items():
        E = {e["i"]: e for e in b["edges"]}
        for e in b["entrances"]:
            ed = E.get(e["edge"])
            if ed is None or ed["party"] > 0.5: continue
            rd = ed.get("road_dist") or 0
            if rd < 6: continue
            p, q = b["ring"][e["edge"]], b["ring"][(e["edge"] + 1) % len(b["ring"])]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            if L < 0.5: continue
            t = min(max(e["at"] / L, 0.05), 0.95)
            x, y = p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])
            nx, ny = ed["normal"]
            ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            d1 = min(rd - 3.0, 30.0)
            m.drape("paving", _clip(rect(x, y, ux, uy, nx, ny, 2.2, 1.8, d1)),
                    dz=0.15, step=2.0, color=r.choice(WALK_C))


def build(cell, m, lod):
    bs = _bs(cell)
    # ---- paved aprons under every mapped staircase door (бл.190/191/192, бл.91, бл.84?)
    for bid in ("w166928877", "w166928879", "w166928881", "w166931168", "w166923189"):
        b = bs.get(bid)
        if not b: continue
        for (x, y, nx, ny, ux, uy) in ent_pts(b):
            m.drape("paving", _clip(rect(x, y, ux, uy, nx, ny, 3.2, -0.15, 2.4)), dz=0.17, step=2.0, color="#b9b4a8")
    # ---- бл.78 shop front: a continuous paved strip along Васил Петлешков under the awnings
    b = bs.get("w166930917")
    if b:
        e = longest_edge(b)
        if e and e["len"] > 10:
            x, y, ux, uy, n, L = edge_frame(b, e)
            m.drape("paving", _clip(rect(x + ux * L / 2, y + uy * L / 2, ux, uy, n[0], n[1], L - 1.0, -0.15, 2.6)),
                    dz=0.17, step=2.0, color="#b5b0a4")
    # ---- restaurant "при Хаджията": small paved terrace in front
    b = bs.get("w383545796")
    if b:
        e = longest_edge(b)
        if e:
            x, y, ux, uy, n, L = edge_frame(b, e)
            m.drape("paving", _clip(rect(x + ux * L / 2, y + uy * L / 2, ux, uy, n[0], n[1], L - 0.6, -0.15, 3.0)),
                    dz=0.17, step=2.0, color="#bcb2a0")
    # ---- kindergarten yard: worn gravel court inside the walled hole
    b = bs.get("r6205535")
    if b and b["holes"]:
        h = b["holes"][0]
        poly = Polygon(h)
        if poly.area > 60:
            m.drape("gravel", _clip(poly.buffer(-1.0)), dz=0.08, step=2.0, color="#b0a48e")
            if lod == 0:
                # one clipped hedge all round the court keeps the gravel where it belongs
                rh = rng(CELL, "hedge")
                co = list(poly.buffer(-1.2).exterior.coords)
                if len(co) > 3:
                    P = [(x, y) for x, y in co]
                    kit.hedge(m, P, [float(ground(x, y)) for x, y in P], 1.05, lod, rh)
    if lod == 0:
        walks(cell, m, rng(CELL, "walk"))
        links(cell, m, rng(CELL, "link"))
    m.cover("cells." + CELL)


def place(cell):
    bs = _bs(cell)
    r = rng(CELL, "c33")
    # ---- benches and bins beside the doors of the panel row and the tower
    for bid in ("w166928877", "w166928879", "w166928881", "w166931168", "w166923189"):
        b = bs.get(bid)
        if not b: continue
        for (x, y, nx, ny, ux, uy) in ent_pts(b):
            face = math.degrees(math.atan2(ny, nx))
            for du, nm in ((3.3, "bench_iron"), (-3.0, "bin_steel")):
                xx, yy = x + ux * du + nx * 1.3, y + uy * du + ny * 1.3
                if ok_spot(cell, xx, yy):
                    yield _p(nm), round(xx, 2), round(yy, 2), round(z_at(cell, xx, yy), 2), round(face + r.uniform(-6, 6), 1), 1.0
    # ---- бл.78 shops: two benches and a bin on the new pavement
    b = bs.get("w166930917")
    if b:
        e = longest_edge(b)
        if e:
            x, y, ux, uy, n, L = edge_frame(b, e)
            for t, nm in ((0.3, "bench_iron"), (0.7, "bin_steel")):
                xx, yy = x + ux * L * t + n[0] * 1.6, y + uy * L * t + n[1] * 1.6
                if ok_spot(cell, xx, yy):
                    yield _p(nm), round(xx, 2), round(yy, 2), round(z_at(cell, xx, yy), 2), round(math.degrees(math.atan2(n[1], n[0])), 1), 1.0
    # ---- restaurant terrace: two picnic tables and a bench
    b = bs.get("w383545796")
    if b:
        e = longest_edge(b)
        if e:
            x, y, ux, uy, n, L = edge_frame(b, e)
            for t in (0.32, 0.68):
                xx, yy = x + ux * L * t + n[0] * 1.7, y + uy * L * t + n[1] * 1.7
                if ok_spot(cell, xx, yy):
                    yield "furniture/picnic_table", round(xx, 2), round(yy, 2), round(z_at(cell, xx, yy), 2), round(r.uniform(0, 180), 1), 1.0
            xx, yy = x + ux * L * 0.5 + n[0] * 2.2, y + uy * L * 0.5 + n[1] * 2.2
            if ok_spot(cell, xx, yy):
                yield "furniture/bench_iron", round(xx, 2), round(yy, 2), round(z_at(cell, xx, yy), 2), round(math.degrees(math.atan2(n[1], n[0])), 1), 1.0
    # ---- bakery: a bin by the door
    b = bs.get("w417397334")
    if b:
        e = longest_edge(b)
        if e:
            x, y, ux, uy, n, L = edge_frame(b, e)
            xx, yy = x + ux * L * 0.5 + n[0] * 2.0, y + uy * L * 0.5 + n[1] * 2.0
            if ok_spot(cell, xx, yy, 0.2):
                yield "furniture/bin_steel", round(xx, 2), round(yy, 2), round(z_at(cell, xx, yy), 2), round(r.uniform(0, 360), 1), 1.0
    # ---- kindergarten play corner inside the walled yard
    b = bs.get("r6205535")
    if b and b["holes"]:
        poly = Polygon(b["holes"][0]).buffer(-2.2)
        if not poly.is_empty and poly.area > 40:
            cx, cy = poly.representative_point().coords[0]
            spots = [("slide", -2.6, 1.2), ("swing", 2.2, -1.6), ("bench_iron", 0.0, -3.0)]
            for nm, dx, dy in spots:
                xx, yy = cx + dx, cy + dy
                if poly.contains(Point(xx, yy)):
                    yield _p(nm), round(xx, 2), round(yy, 2), round(float(ground(xx, yy)) + 0.08, 2), round(r.uniform(0, 360), 1), 0.85