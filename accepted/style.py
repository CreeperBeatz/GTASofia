"""Colours shared by all buildings, so the district looks like one place."""
PLASTER = ["#e0cfa0", "#d9bd7c", "#e6dcc4", "#cfc9bc", "#d8ad7e", "#cd9f7c", "#ddb9a4", "#b9c2b0", "#c3ccd2", "#e2c98a", "#c99a80", "#aeaba2", "#ece6d6", "#b7c7a8"]          # old, sun-faded
PANEL = ["#b7b2a6", "#aeaaa0", "#c2bcae", "#b5b5b0", "#a9a79f", "#c5beb3"]                                                                        # bare prefab concrete
INSULATION = ["#f0ead8", "#ecc56a", "#e0924a", "#b9cf95", "#a3c6d6", "#e6a98a", "#f6f3ec", "#cf8f86", "#86ad86", "#e2c443", "#d98c8c", "#8fb3cf"]                         # single renovated flats
MODERN = ["#f2efe7", "#e4d5b6", "#d08a4c", "#b84a36", "#8c8f92", "#565c61", "#e0b455", "#9db28c", "#e9dcc6", "#7a6149", "#c9d4da", "#a8483a"]
ROOF_TILE = ["#9a4f3a", "#a65a41", "#8c4636", "#b0664a", "#7f4a3c"]; WOOD = ["#6b4a33", "#86643f", "#54402f"]; DARK = "#2f3236"
def pick(r, L, n=1): return r.choice(L)
