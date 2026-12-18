"""c10_10 - Lagera East: entrance walks and forecourts the ground modules leave as bare yard.

Adds: a paved walk along the street facade of blk.140 (its three staircase
entrances open onto it), a forecourt at the main door of the small office
building, and a worn gravel link between the two playgrounds. A few bins
and a bike rack are placed by the new paving (the 30 mapped benches, the
trees and the lamps come from the shared prop modules).
"""
import math
import shapely
from shapely.geometry import Polygon, box
from shapely import affinity
from ks.data import D, ground, surfaces
from ks import roads as R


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


def _strip(m, b, edge, u0, u1, off, w, mat, dz):
    """Paved strip along one building edge, from u0 to u1, from offset `off` to `off + w`."""
    x0, y0, nx, ny, ux, uy = _on_edge(b, edge, u0, off)
    x1, y1, _, _, _, _ = _on_edge(b, edge, u1, off)
    L = math.dist((x0, y0), (x1, y1))
    cx, cy = (x0 + x1) / 2 + nx * w / 2, (y0 + y1) / 2 + ny * w / 2
    ang = math.degrees(math.atan2(uy, ux))
    poly = affinity.translate(affinity.rotate(box(-L / 2, -w / 2, L / 2, w / 2), ang, origin=(0, 0)), cx, cy)
    poly = poly.difference(_paved(b["cell"]))
    if not poly.is_empty and poly.area > 0.5:
        m.drape(mat, poly, dz, step=2.0)


def build(cell, m, lod):
    # ---- walk along the street facade of blk.140 (3 staircase entrances on edge 0)
    b140 = D.by_id["w166218145"]
    L = b140.edges[0]["len"]
    _strip(m, b140, 0, 3.0, L - 3.0, 1.2, 2.8, "paving", 0.13)

    # ---- forecourt at the office main door (edge 3 @ 15.58)
    o = D.by_id["w117093555"]
    _strip(m, o, 3, 9.0, 23.0, 0.8, 5.7, "paving", 0.13)

    # ---- worn gravel link between the two playgrounds (205-220,466-481) and (307-335,415-446)
    from shapely.geometry import LineString
    ls = LineString([(214, 470), (240, 462), (270, 452), (300, 440), (318, 432)])
    g = ls.buffer(1.0, cap_style=1).difference(_paved(cell))
    if not g.is_empty and g.area > 1:
        m.drape("gravel", g, 0.09, step=2.0)


def place(cell):
    # bike rack by the office forecourt
    o = D.by_id["w117093555"]
    x, y, nx, ny, ux, uy = _on_edge(o, 3, 11.0, 5.0)
    q = R.push_out(x, y, 1.0)
    if q:
        yield "furniture/bike_rack", q[0], q[1], float(ground(*q)), math.degrees(math.atan2(uy, ux)), 1.0

    # bins at both ends of the blk.140 walk
    b140 = D.by_id["w166218145"]
    for t in (6.0, b140.edges[0]["len"] - 6.0):
        x, y, nx, ny, ux, uy = _on_edge(b140, 0, t, 3.2)
        q = R.push_out(x, y, 1.0)
        if q:
            yield "furniture/bin_steel", q[0], q[1], float(ground(*q)), 0.0, 1.0