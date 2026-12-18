# Krasno Selo in 3D: rules for every agent

We are modelling the real district of Krasno Selo (Sofia, Bulgaria) so people can walk and fly through it in a browser. Every building and road comes from real map data. Goal: it should look like a photo-real city model, recognisably Sofia, not a generic city.

You are one of about 25 agents working at the same time. This folder is your private working copy. **You own only the files named in your task; changes to any other file are thrown away.** Finished work of the other agents appears here by itself while you work. As soon as your check passes, your files go live on the website. Others depend on the function signatures in docs/CONTRACT.md: keep them exactly.

## Read first (short)
- docs/CONTRACT.md: files, function signatures, materials, size limits
- docs/DATA.md: what the map data contains
- docs/SOFIA.md: what buildings and streets here really look like
- ks/mesh.py: the geometry toolkit. Use it, don't rewrite it. All shapes are z-up, metres.

## How to work
1. Look at 2-4 real photos for your topic first (`read photos/...jpg`; docs/SOFIA.md lists good ones). Write a short plan: list the visible parts, their sizes in metres, their colours.
2. Write a first full version quickly, then run it. Put sizes in named constants.
3. **Render and look**: `ks shot ...` then open the jpg with the read tool. Compare with the photos. Name the 3 most visible differences and fix them. Do this at least 3 times. A clean `ks check` is not proof that it looks good; only the picture is.
4. Run your check command until it prints CHECK OK.
5. Finish with 3-6 lines: what you built, what is still weak.

## Commands (on the PATH; run them from this folder)
- `ks shot --building ID[,ID] [--view front|corner|back|street] [--lod 1] [--out out/NAME.jpg]` one building, 4 views
- `ks shot --part windows` the demo of a part; `ks shot --prop MODULE[/NAME]`, `ks shot --cell c09_08 [--context] [--view street|aerial|top]`
- `ks shot --at x,y --to x,y` street view from eye height; `ks shot --photo FILE.jpg` real photo above, our model from the same camera below
- `ks list --arch panel -n 10`, `ks list --photo --min-levels 6`, `ks info ID` or `ks info c09_08`
- `ks check --arch panel`, `ks check --building ID`, `ks check --ground paths`, `ks check --props trees`
Always give your pictures your own name with --out, so agents don't overwrite each other.

## Rules that prevent the usual mistakes
- Outlines are counter-clockwise; `Wall(p, q, z0, z1)` then faces outwards. Walls start at b.z0 (below ground on purpose), floor 1 starts at b.zg, the eaves are at b.z1.
- Never put two surfaces in the same plane: they flicker. Keep at least 2 cm between them (glass is recessed, signs stick out).
- Edges with `party` > 0.5 touch a neighbour: no windows or balconies there.
- Use `rng(b.id, 'topic')` for variety, never `random` or `hash()`: results must be identical on every run.
- Every window, door, balcony must fit its wall: compute bays from the wall length, `n = max(1, round(L / 3.2))`, spacing `L / n`. Skip details on walls shorter than 1.2 m.
- Real cities are irregular: vary window frames, glazed balconies, AC units, plaster colour patches per flat. Not everything on every building.
- Colours are muted: sun-faded plaster, dusty greys. Pure saturated colours only on signs.
- Don't use bpy. Don't install packages. Don't start servers. Don't touch data/, ks/, tools/, accepted/. Python has numpy, shapely, Pillow.
- photos/survey is for looking only. Never copy its pixels into a texture or the model.
- Output of long commands: pipe through `tail`. Don't print whole data files; use `ks info`.

- Every file in gen/cells/ and gen/landmarks/ stands alone: never import from another file in gen/cells or gen/landmarks (it is not published with yours and gets lost). Copy small helper functions into each file that needs them.
