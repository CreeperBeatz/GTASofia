"""c32_24 detail: Nikolai Voinovski / Archaritsa side of Hadzhi Dimitar — the 1981 бл.90 panel
slab, two 2009 blocks, the 1970s brick block, the old house quarter and the big school on the south
edge. What gets added here: paved door aprons, the school flag pole, door-side furniture
(benches, bins, bike racks, a drinking fountain) and a few bollards in front of the research villa."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c32_24"
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
      "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
      "playground": 0.06, "flowerbed": 0.06, "parking": 0.0, "pitch": 0.06}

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
    # ---- paved aprons under the stair doors of бл.90 and the school gates
    for bid in ("w166931149", "w166930334"):
        b = bs.get(bid)
        if not b: continue
        for (x, y, nx, ny, ux, uy) in ent_pts(b):
            m.drape("paving", _clip(rect(x, y, ux, uy, nx, ny, 3.2, -0.15, 2.4)), dz=0.17, step=2.0, color="#b9b4a8")
    # ---- school flag pole: 12 m mast on a concrete base, flag at the top (lod 0 only)
    if lod == 0:
        b = bs.get("w166930334")
        if b:
            pts = ent_pts(b)
            if pts:
                x, y, nx, ny, ux, uy = pts[0]
                px, py = x + nx * 7.0, y + ny * 7.0
                if _clip(Polygon([(px - 1, py - 1), (px + 1, py - 1), (px + 1, py + 1), (px - 1, py + 1)])).is_empty:
                    px = py = None
                if px is not None and ok_spot(cell, px, py, 0.5):
                    z = float(ground(px, py)) + 0.06
                    m.box("concrete", (px, py, z + 0.25), (0.9, 0.9, 0.5))
                    m.tube("metal", [(px, py, z + 0.4), (px, py, z + 12.0)], 0.09, 6)
                    m.quad("fabric", (px, py, z + 11.6), (px + 1.6, py + 0.05, z + 11.45),
                           (px + 1.6, py + 0.05, z + 10.75), (px, py, z + 10.9), color="#b8433a")
    if lod == 0:
        walks(cell, m, rng(CELL, "walk"))
        links(cell, m, rng(CELL, "link"))
    m.cover("cells." + CELL)


def place(cell):
    bs = _bs(cell)
    r = rng(CELL, "c32")
    # ---- бл.90 doors: bench and bin beside every staircase
    b = bs.get("w166931149")
    if b:
        for (x, y, nx, ny, ux, uy) in ent_pts(b):
            face = math.degrees(math.atan2(ny, nx))
            for du, nm in ((3.3, "bench_iron"), (-3.0, "bin_steel")):
                xx, yy = x + ux * du + nx * 1.3, y + uy * du + ny * 1.3
                if ok_spot(cell, xx, yy):
                    yield _p(nm), round(xx, 2), round(yy, 2), round(z_at(cell, xx, yy), 2), round(face + r.uniform(-6, 6), 1), 1.0
    # ---- school gates: bike racks, bins, one drinking fountain at the main gate
    b = bs.get("w166930334")
    if b:
        for i, (x, y, nx, ny, ux, uy) in enumerate(ent_pts(b)):
            face = math.degrees(math.atan2(ny, nx))
            for du, nm in ((3.6, "bike_rack") if i < 2 else (3.6, "bin_steel"),):
                xx, yy = x + ux * du + nx * 1.8, y + uy * du + ny * 1.8
                if ok_spot(cell, xx, yy):
                    yield _p(nm), round(xx, 2), round(yy, 2), round(z_at(cell, xx, yy), 2), round(face, 1), 1.0
            xx, yy = x - ux * 3.4 + nx * 1.5, y - uy * 3.4 + ny * 1.5
            if ok_spot(cell, xx, yy) and i == 0:
                yield "furniture/drinking_fountain", round(xx, 2), round(yy, 2), round(z_at(cell, xx, yy), 2), round(face, 1), 1.0
    # ---- American Research Center villa: a row of bollards keeps cars off the little garden
    b = bs.get("w315686056")
    if b:
        e = longest_edge(b)
        if e:
            p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = e["normal"]
            for k in range(5):
                t = (k + 0.5) / 5
                xx, yy = p[0] + ux * L * t + nx * 1.7, p[1] + uy * L * t + ny * 1.7
                if ok_spot(cell, xx, yy, 0.2):
                    yield "furniture/bollard", round(xx, 2), round(yy, 2), round(z_at(cell, xx, yy), 2), 0.0, 1.0
    # ---- car-repair workshop: bins at the door
    b = bs.get("w463111505")
    if b:
        e = longest_edge(b)
        if e:
            p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            xx, yy = p[0] + (q[0] - p[0]) * 0.3 + e["normal"][0] * 2.5, p[1] + (q[1] - p[1]) * 0.3 + e["normal"][1] * 2.5
            if ok_spot(cell, xx, yy, 0.2):
                yield "furniture/bin_steel", round(xx, 2), round(yy, 2), round(z_at(cell, xx, yy), 2), round(r.uniform(0, 360), 1), 1.0