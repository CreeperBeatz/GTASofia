"""Place details of cell c-3_42 - Obelya south, the warehouse fringe on Андрей Германов.
The 110 kV line that crosses the cell: one lattice tower and the two portal masts at the
substation edge, conductor bundles with real sag. The "Подстанция Метро" yard itself:
concrete-panel fence on the mapped power=substation outline, gravel apron, one oil
transformer. Worn dirt paths and gravel working pads in front of the warehouses.
Standalone file: no imports from other gen/cells or gen/landmarks files."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import Mesh, Wall, D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---------------------------------------------------------------- helpers (cell files are standalone)
def _lanes(cell, grow=.3):
    bx = cell_box(cell).buffer(40)
    return shapely.union_all([R.line(r).buffer(r["width"] / 2 + grow, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(bx)]
                             or [Polygon()])

def _blocks(cell, shrink=.3):
    bx = cell_box(cell).buffer(30)
    g = [b.poly().buffer(shrink) for b in D.buildings if b.poly().intersects(bx)]
    return shapely.union_all(g) if g else Polygon()

def _free(x, y, keep, gap=.5):
    return (not R.in_lane(x, y, gap)) and not keep["blk"].contains(Point(x, y))

def _edge_spots(b, off, n):
    """n points off the middle of the building's main (street facing) edge, at distance off."""
    ring = list(b.poly().exterior.coords)[:-1]
    e = b.main_edge(); i = e["i"]
    u0 = np.array(ring[i % len(ring)]); u1 = np.array(ring[(i + 1) % len(ring)])
    nx, ny = e["normal"]
    for k in range(n):
        t = (k + .5) / n
        yield u0 + (u1 - u0) * t + np.array([nx, ny]) * off, math.degrees(math.atan2(u1[1] - u0[1], u1[0] - u0[0]))

# ---------------------------------------------------------------- the 110 kV tower and its wires
_T = (-2281.14, 6858.75)                                    # D.points tower
_ARMS = ((-2246.2, 6848.0), 24.0), ((-2255.2, 6835.3), 27.5)   # portal mast centres, arm height on the tower

def _wire(m, a, b, sag, n, r=.032):
    pts = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n,
            a[2] + (b[2] - a[2]) * i / n - sag * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]
    m.tube("metal_dark", pts, r, 4, caps=False)

def _mast(m, p, u, h):
    """Portal mast at the substation edge: two posts and a cross arm, u = unit span direction."""
    x, y = p; z = ground(x, y); nrm = (-u[1], u[0]); s = 2.0
    for k in (-1, 1):
        m.tube("metal_dark", [(x + nrm[0] * s * k, y + nrm[1] * s * k, z),
                              (x + nrm[0] * s * k * .8, y + nrm[1] * s * k * .8, z + h)], .09, 4)
    m.tube("metal_dark", [(x - nrm[0] * s, y - nrm[1] * s, z + h), (x + nrm[0] * s, y + nrm[1] * s, z + h)], .07, 4)

def _pylon(m, lod):
    x, y = _T; z = ground(x, y)
    hb, ht, H = 2.7, .75, 30.0                              # base / top half width, height
    n = 8 if lod == 0 else 4
    zz = [z + H * i / n for i in range(n + 1)]
    hw = [hb + (ht - hb) * i / n for i in range(n + 1)]
    base = [(x - hb, y - hb), (x + hb, y - hb), (x + hb, y + hb), (x - hb, y + hb)]
    top = [(x + (px - x) * ht / hb, y + (py - y) * ht / hb) for px, py in base]
    for i in range(4):                                      # legs
        m.tube("metal_dark", [(base[i][0], base[i][1], z), (top[i][0], top[i][1], z + H)], .11, 5 if lod == 0 else 4)
    for k in range(1, n + 1):
        w = hw[k]
        ring = [(x - w, y - w, zz[k]), (x + w, y - w, zz[k]), (x + w, y + w, zz[k]), (x - w, y + w, zz[k])]
        for i in range(4):
            a, b = ring[i], ring[(i + 1) % 4]
            m.tube("metal_dark", [a, b], .05, 4, caps=False)
            if lod == 0:
                w0 = hw[k - 1]
                ring0 = [(x - w0, y - w0, zz[k - 1]), (x + w0, y - w0, zz[k - 1]), (x + w0, y + w0, zz[k - 1]), (x - w0, y + w0, zz[k - 1])]
                c, d = ring0[i], ring0[(i + 1) % 4]
                if (i + k) % 2: m.tube("metal_dark", [c, a], .042, 4, caps=False); m.tube("metal_dark", [d, b], .042, 4, caps=False)
                else: m.tube("metal_dark", [c, b], .042, 4, caps=False); m.tube("metal_dark", [d, a], .042, 4, caps=False)
    for (p1, hz) in _ARMS:                                  # cross arms towards the portal masts
        a = math.atan2(p1[1] - y, p1[0] - x); u = (math.cos(a), math.sin(a)); nrm = (-u[1], u[0])
        for s in (-1, 1):
            m.tube("metal_dark", [(x, y, z + hz), (x + nrm[0] * s * 2.4, y + nrm[1] * s * 2.4, z + hz - .25)], .06, 4)

def _power(m, lod):
    x, y = _T; z = ground(x, y)
    for (p1, hz) in _ARMS:
        a = math.atan2(p1[1] - y, p1[0] - x); u = (math.cos(a), math.sin(a)); nrm = (-u[1], u[0])
        _mast(m, p1, u, 11.0)
        zt = ground(*p1)
        for k in (-1, 0, 1):                                # three conductors per span
            aa = (x + nrm[0] * k * 1.3, y + nrm[1] * k * 1.3, z + hz - .45)
            bb = (p1[0] - u[0] * 1.2 + nrm[0] * k * 1.3, p1[1] - u[1] * 1.2 + nrm[1] * k * 1.3, zt + 10.4)
            _wire(m, aa, bb, 1.65, 9 if lod == 0 else 4)
            if lod == 0: m.tube("plaster", [(aa[0], aa[1], aa[2] + .45), aa], .045, 5)   # insulator strings

# ---------------------------------------------------------------- the substation yard
def _substation(cell, m, lod):
    ring = None
    for l in D.in_cell("lines", cell):
        if l["kind"] == "power=substation" and len(l["pts"]) > 3: ring = Polygon(l["pts"])
    if ring is None: return
    ring = shapely.make_valid(ring).intersection(cell_box(cell).buffer(1.0))    # only the part inside this cell
    if ring.is_empty: return
    lane, blk = _lanes(cell), _blocks(cell)
    geoms = [g for g in getattr(ring, "geoms", [ring]) if g.geom_type == "Polygon"]
    if not geoms: return
    m.drape("gravel", shapely.union_all([g.difference(lane).difference(blk) for g in geoms]), .02, 6.0 if lod == 0 else 16.0, "#b9b3a4")
    if lod > 0: return
    rr = rng(cell, "substation")
    cb = cell_box(cell)
    for ring in geoms:                                      # concrete panel fence, open where a road or a building is
        co = list(ring.exterior.coords)[:-1]
        for i in range(len(co)):
            a = np.array(co[i]); b = np.array(co[(i + 1) % len(co)])
            L = float(np.hypot(*(b - a))); u = (b - a) / L
            n = max(1, round(L / 2.5))
            for k in range(n):
                cx, cy = a + u * L * (k + .5) / n
                if lane.contains(Point(cx, cy)) or blk.buffer(.5).contains(Point(cx, cy)) or not cb.contains(Point(cx, cy)): continue
                ang = math.degrees(math.atan2(u[1], u[0]))
                m.box("concrete_panel", (cx, cy, ground(cx, cy) + 1.0), (L / n - .06, .14, 2.2), ang,
                      ["#b6b1a4", "#aca89c", "#c0bbae"][rr.randrange(3)])
    inner = shapely.union_all(geoms).difference(blk.buffer(.5)).difference(lane.buffer(1.5))
    if inner.is_empty: return
    c = max(getattr(inner, "geoms", [inner]), key=lambda g: g.area).centroid     # one oil transformer
    x, y = c.x, c.y; z = ground(x, y); ang = rr.uniform(-25, 25)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    P = lambda du, dv: (x + ca * du - sa * dv, y + sa * du + ca * dv)
    m.box("metal", (*P(0, 0), z + 1.35), (3.4, 2.3, 2.5), ang, "#6e7d70")
    for s in (-1, 1):
        for k in range(6):
            m.box("metal", (*P(-1.4 + k * .56, s * 1.32), z + 1.2), (.4, .18, 1.9), ang, "#77857b")
    for k in (-1, 0, 1):
        m.tube("plaster", [(*P(k * .9, -.3), z + 2.6), (*P(k * .9, -.3), z + 3.5)], .07, 6, "#9a8f7a")
    m.tube("metal", [(*P(-1.9, .7), z + 2.2), (*P(1.9, .7), z + 2.2)], .28, 8, "#5f6a64")

# ---------------------------------------------------------------- warehouse yards
def _yards(cell, m, lod):
    lane, blk = _lanes(cell), _blocks(cell)
    cb = cell_box(cell).buffer(1.5)
    B = {b["id"]: b for b in D.buildings if b["cell"] == cell}
    for pts in [[(-2372, 6806), (-2360, 6812), (-2350, 6817)],    # worn dirt from the doors to the service road
                [(-2338, 6822), (-2328, 6817), (-2320, 6814)],
                [(-2374, 6850), (-2362, 6852), (-2350, 6857)]]:
        q = LineString(pts).intersection(cb).difference(lane)
        for g in getattr(q, "geoms", [q]):
            if g.geom_type != "LineString" or g.length < 3: continue
            p = g.buffer(1.5, cap_style=2).difference(blk).intersection(cb)
            for pc in getattr(p, "geoms", [p]):
                if pc.geom_type == "Polygon" and pc.area > 4: m.drape("soil", pc, .02, 3.0, "#8d7f68")
    for bid in ("w208539842", "w26672264", "w208539578"):         # gravel working pads at the warehouses
        b = B.get(bid)
        if b is None: continue
        p = b.poly().buffer(6.0).intersection(cb).difference(lane).difference(blk)
        for pc in getattr(p, "geoms", [p]):
            if pc.geom_type == "Polygon" and pc.area > 6: m.drape("gravel", pc, .02, 5.0 if lod == 0 else 12.0, "#b0aa9c")

# ---------------------------------------------------------------- place() objects
def place(cell):
    lane, blk = _lanes(cell), _blocks(cell)
    keep = {"lane": lane, "blk": blk}
    cb = cell_box(cell).buffer(-3)
    B = {b["id"]: b for b in D.buildings if b["cell"] == cell}
    rr = rng(cell, "place")
    out = []

    def put(name, x, y, dz=.06, rot=None):
        if not cb.contains(Point(x, y)) or not _free(x, y, keep):
            q = R.push_out(x, y, .6)
            if q is None: return
            x, y = q
        if not _free(x, y, keep) or not cb.contains(Point(x, y)): return
        out.append((name, x, y, ground(x, y) + dz, rr.uniform(0, 360) if rot is None else rot, 1.0))

    for bid, n in (("w208539842", 3), ("w26672264", 2), ("w208539578", 2), ("w26671469", 1)):
        b = B.get(bid)
        if b is None: continue
        for (x, y), ang in _edge_spots(b, 3.4, n):
            put("furniture/container" if rr.random() < .8 else "furniture/container_green", x, y, .06, ang)
            if rr.random() < .5: put("furniture/trashbag", x + rr.uniform(-2.5, 2.5), y + rr.uniform(-2, 2))
    for bid in ("w342130777", "m1762026884", "w26669020"):        # yard furniture at the houses
        b = B.get(bid)
        if b is None: continue
        for (x, y), ang in _edge_spots(b, 1.8, 1):
            put("furniture/cabinet", x, y)
            if rr.random() < .6: put("furniture/bin_steel", x + 1.2, y + .8)
    return out

# ---------------------------------------------------------------- build
def build(cell, m, lod):
    _power(m, lod)
    _substation(cell, m, lod)
    _yards(cell, m, lod)