# Contract
Imports that work in gen/: `from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box`, `from parts.windows import window`.
Frame: x east, y north, z up, metres. Front of a wall's local frame: u along, v up from wall.z0, n outwards.

## Detail levels (lod)
| lod | seen from | triangles per building | rule |
|---|---|---|---|
| 0 | < 140 m | average 3,000-7,000, hard limit 26,000 | real window reveals, frames, balconies, roof details |
| 1 | < 700 m | up to 1,800 | windows = flat dark glass panels 2 cm in front of the wall (one strip per floor is fine), balconies = plain boxes, no small parts |
| 2 | far | up to 140 | only material `flat` with colour; walls + roof in the same colours as lod 0 |
Colours must match across lods, otherwise buildings pop when you approach.

## Buildings: gen/arch/NAME.py
```python
def build(b, m, lod, r, P)       # add geometry for b to Mesh m; r = rng(b.id); P = overrides dict
```
P may contain (all optional, honour them): wall_color, wall_color2, accent, roof_color, roof ("flat" "gabled" "hipped" "mansard"), balcony ("open" "glazed" "mixed" "none"), shops (bool), levels, height, insulated (0..1 = share of flats with new insulation patches), window ("white" "brown" "dark"), style (free string), plus anything the module documents in its docstring under `Params:`.
Archetypes: panel (prefab blocks), tower (10+ floors, EPK/slip-form), brick (3-7 floors, 1930-80), modern (flats after 1995), office, house, retail (shops, markets, kiosks, supermarkets), public (schools, kindergartens, hospitals, churches, sport), utility (garages, sheds, substations, industry, roof-only, construction), fallback.
ks/classify.py decides which building gets which archetype (`ks list --arch NAME`). gen/arch/fallback.py is a small complete example that uses all parts; its `walls(b)` helper gives every outer and courtyard wall.

## Parts: gen/parts/*.py (used by all archetypes; do not change these signatures)
```python
# windows.py
def window(m, w, u, v, wd, h, lod=0, style="white", r=None, sill=True, depth=.16, blind=None)   # fills an opening already cut with m.wall(): frame, 1-3 sashes, glass, sill. u, v = lower-left corner
def facade(m, w, lod, r, wall_mat, color, floors, bays, storey, v0, ww=1.5, wh=1.5, sillh=.9, style="white", skip=None, door_bays=())   # complete wall with a regular window grid: cuts, reveals, windows. skip(floor, bay) -> True leaves the wall blank. At lod 1/2 draws the cheap version
# balconies.py
def balcony(m, w, u, v, wd, depth=1.2, lod=0, kind="open", r=None, rail="metal", color=None, slab_color=None, h=2.7)   # kind: open | glazed | loggia; v = floor level; rail: metal | solid | glass
# entrances.py
def entrance(m, w, u, v, lod=0, style="panel", r=None)                  # door, canopy, steps down to the ground, letter boxes. style: panel | brick | modern | house | shop
# roofs.py
def flat_roof(m, b, z, lod, r, parapet=.5, color=None, details=True)     # waterproofing, parapet, stair/lift house, vents, aerials. Works for b.ring with b.holes
def pitched_roof(m, b, z, lod, r, kind="hipped", pitch=30, overhang=.5, color="#9a4f3a", dormers=0, chimneys=1) -> float   # returns ridge z. Must work on L, T, U shapes: no holes, no flying parts
# shops.py
def shopfront(m, w, u0, u1, v0, h, lod=0, r=None, name=None, kind=None)  # glazing, door, fascia sign with Cyrillic text, awning, roller shutters
# clutter.py
def ac_unit(m, w, u, v, r=None); def downpipe(m, w, u, v0, v1); def satellite(m, w, u, v, r=None); def vent(m, x, y, z, r=None); def patch(m, w, u0, u1, v0, v1, color, t=.06)   # patch = one flat's own insulation
```
Every part file also has `def demo(m)` that shows its variants side by side: `ks shot --part windows`. Extend it when you add variants.
Until a part is finished it exists as a simple working version, so you can call everything from the start.

## Ground: gen/ground/*.py  `def build(cell, m, lod)` (lod 0 near, 1 far: no kerbs, step 16, few materials)
`surfaces(cell)` gives areas that never overlap; `m.drape(mat, shape, dz, step)` lays them on the terrain. Geometry must stay inside the cell box.
Heights dz: carriageway, parking 0.00; markings 0.015; tram_bed 0.00; pavement, path_paved, cycleway, steps landing 0.13; unpaved paths 0.02; grass, yard, wood 0.06; water -0.6 (with banks).
| module | builds | adds to terrain.DONE |
|---|---|---|
| terrain | yard, bare, industrial, building, anything not in DONE | |
| areas | grass, wood, flowerbed, pitch (lines, goals, courts), playground, parking (bays, lines), water | yes |
| carriageway | carriageway asphalt or cobbles by tags, kerbs where it meets pavement, patches, manholes, gutters | yes |
| markings | centre/edge/lane lines, zebra crossings, stop lines, arrows, bus stops on bigger roads | |
| paths | pavement, path_paved, path_unpaved, cycleway, steps (real steps, rails) | yes |
| tram | tram_bed, rails, sleepers or paving, platforms, poles and overhead wires, trolleybus wires | yes |
| structures | bridges, underpass on Tsar Boris III (cut, walls, portals, ramps), metro entrances, retaining walls | cut |
| barriers | fences, walls, hedges, gates, bollards from D.lines / D.points | |
A module takes over a class with `import ground.terrain as T; T.DONE |= {"carriageway"}` at the top of its file.

## Props: gen/props/*.py
```python
PROPS = {"name": fn(m, lod), ...}                          # built at the origin, standing on z=0, facing +x
def place(cell): yield name, x, y, z, rot_deg, scale       # z = ground(x, y) (+0.13 on pavement)
BUDGET = {"name": (lod0, lod1, lod2)}                      # optional triangle limits, default (2500, 400, 24)
```
Empty lod 2 = invisible beyond 420 m. Props are instanced: thousands are fine. Modules: trees, lights (street lamps, traffic signals, signs), furniture (benches, bins, containers, bollards, kiosks, shelters, playground equipment, hydrants), vehicles (parked cars, vans, trams, buses).

## Materials: gen/materials.json (ready, with photo textures; nobody edits it)
`{"name": {"color", "rough", "metal", "tex": "file.webp", "normal": "file.webp", "normalScale", "size": [w_m, h_m], "double", "opacity", "alphaTest", "offset", "glow", "lit"}}`. Vertex colour multiplies the texture: pass `color="#..."` (it can only darken). Textures of plaster, plaster_rough, concrete, concrete_panel, brick, clinker, stone, tiles, roof_*, wood, bark and everything without a texture are neutral light grey: ALWAYS pass the real colour (brick "#b0644a"). Ground textures (asphalt*, cobble, paving*, gravel, soil, grass*, leaves_ground, sand, ballast) already have their natural colour: pass nothing or a very light tint. `leaf`, `leaf_conifer`, `hedge`: transparent leaf cards, UV 0..1 over the whole card (pass uv!), already green, light tints only. All other UVs are in metres (the default). `lit` = some windows glow at night, `glow` = always lit at night.
Names everyone may use: flat, plaster, plaster_rough, concrete, concrete_panel, brick, clinker, stone, tiles, roof_tile, roof_metal, roof_bitumen, metal, metal_dark, pvc, wood, glass, glass_shop, glass_curtain, door, rubber, plastic, fabric, sign, asphalt, asphalt_old, cobble, paving, paving_slab, kerb, marking, gravel, soil, grass, grass_dry, leaves_ground, sand, water, rail, ballast, sport, bark, leaf, leaf_conifer, hedge, car_paint, car_glass, lamp, light_red, light_green.
`sign`: an atlas; `from signs import sign_uv; uv = sign_uv(text_or_kind)` -> 4 corners for m.quad(uv=...).
