"""Mladost 1A, cell c45_-8: бул. "Александър Малинов" and бул. "Андрей Сахаров",
tower бл. 55, the 7-storey panel, the ДСК bank and Elate Plaza offices, the EKO
fuel station and the garage rows behind it. The cell file adds a little street
furniture the points do not carry: bins by the office entrances and benches on
the pavement by the boulevard.
"""
from ks.data import ground

_ITEMS = (
    ("furniture/bin_steel", 7242.0, -3094.0, 0, 1.0, 1),     # Elate Plaza entrance
    ("furniture/bin_steel", 7261.0, -3150.0, 0, 1.0, 1),     # ДСК corner
    ("furniture/bench_iron", 7242.0, -3092.0, 135, 1.0, 1),  # by Elate Plaza
    ("furniture/bench_iron", 7280.0, -3160.0, 45, 1.0, 0),   # lawn by the boulevard
    ("furniture/bike_rack", 7226.0, -3107.0, 45, 1.0, 1),
)


def build(cell, m, lod):
    return


def place(cell):
    for name, x, y, rot, k, pav in _ITEMS:
        yield name, x, y, ground(x, y) + (.13 if pav else .06), rot, k