"""Downloads CC0 materials from ambientcg.com and turns them into the project's texture set. raw/tex -> gen/assets/tex + materials.json"""
import io, json, os, sys, zipfile, urllib.request, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from concurrent.futures import ThreadPoolExecutor
RAW, OUT = "/srv/krasno/raw/tex/", sys.argv[1] + "/assets/tex/"; os.makedirs(OUT, exist_ok=True)
# name: asset, size in metres, neutral (tint decides the colour), roughness, extra
T = dict(plaster=("Plaster001", 2.4, 1, .93, {}), plaster_rough=("Plaster003", 1.6, 1, .96, {}), concrete=("Concrete034", 2.2, 1, .9, {}), concrete_panel=("Concrete049", 1.1, 1, .95, {}), brick=("RED", 1.3, 1, .93, {}), clinker=("Bricks105", 2.0, 1, .85, {}), stone=("Bricks108A", 1.8, 1, .9, {}), tiles=("Tiles107", 1.0, 1, .45, {}), roof_tile=("RoofingTiles014B", 2.9, 1, .85, {}), roof_metal=("CorrugatedSteel005", 1.6, 1, .5, dict(metal=.4)), roof_bitumen=("Asphalt031", 2.5, 1, .96, {}), wood=("WoodSiding013", 1.4, 1, .85, {}), asphalt=("Road012A", 3.0, 0, .93, dict(lift=1.75)), asphalt_old=("Road015C", 6.0, 0, .95, dict(lift=2.1)), cobble=("PavingStones049", 1.5, 0, .8, dict(lift=1.45)), paving=("PavingStones147", 1.4, 0, .9, {}), paving_slab=("Tiles141", 2.0, 0, .88, dict(dark=.78)), gravel=("Gravel041", 1.5, 0, .97, {}), soil=("Ground103", 2.5, 0, .98, {}), grass=("Grass004", 1.6, 0, .98, dict(lift=1.15)), grass_dry=("Ground037", 2.1, 0, .98, {}), leaves_ground=("ScatteredLeaves009", 1.7, 0, .97, {}), sand=("Ground079L", 2.0, 0, .98, {}), ballast=("Gravel022", 1.2, 0, .97, {}), bark=("Bark014", 1.2, 1, .97, {}))
def get(a):
    f = RAW + a + ".zip"
    if not os.path.exists(f): open(f + ".t", "wb").write(urllib.request.urlopen(urllib.request.Request(f"https://ambientcg.com/get?file={a}_1K-JPG.zip", headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()); os.rename(f + ".t", f)
    z = zipfile.ZipFile(f); n = z.namelist(); g = lambda k: next((Image.open(io.BytesIO(z.read(x))) for x in n if k in x), None); return g("_Color."), g("_NormalGL."), g("_Opacity.")
def red():
    L = json.load(urllib.request.urlopen(urllib.request.Request("https://ambientcg.com/api/v2/full_json?type=Material&q=red+bricks+wall&limit=20&sort=Popular&include=imageData", headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["foundAssets"]
    return next(a["assetId"] for a in L if "red" in a["tags"] and a["assetId"].startswith("Bricks") and not {"stone", "medieval", "dirty"} & set(a["tags"]))
M = {}
def do(kv):
    k, (a, size, neutral, rough, ex) = kv
    try:
        if a == "RED": a = red()
        c, n, _ = get(a); c = c.convert("RGB").resize((1024, int(1024 * c.height / c.width)), 3); x = np.asarray(c, float) / 255
        if neutral: F = np.fft.fft2(np.asarray(c, float) / 255, axes=(0, 1)); fy, fx = np.fft.fftfreq(F.shape[0]), np.fft.fftfreq(F.shape[1]); lo = np.fft.ifft2(F * np.exp(-2 * (math.pi * 120) ** 2 * (fy[:, None] ** 2 + fx ** 2))[..., None], axes=(0, 1)).real; x = np.clip(x / np.maximum(lo, .03) * .84, 0, 1); g = x.mean(2, keepdims=True); x = g + (x - g) * .5; x = np.clip(.84 + (x - .84) * .9, 0, 1)
        else:
            if k == 'grass': g = x.mean(2, keepdims=True); x = g + (x - g) * .72
            x = np.clip(x * ex.get("lift", 1) * ex.get("dark", 1), 0, 1)
        Image.fromarray((x * 255).astype("u1")).save(OUT + k + ".webp", quality=86); M[k] = dict(color="#ffffff", rough=rough, metal=ex.get("metal", 0), tex=k + ".webp", size=[size, round(size * c.height / c.width, 3)])
        if n: n.convert("RGB").resize((1024, int(1024 * n.height / n.width)), 3).save(OUT + k + "_n.webp", quality=88); M[k].update(normal=k + "_n.webp", normalScale=.8)
        print(k, a, flush=True)
    except Exception as e: print("ERR", k, a, e, flush=True)
list(ThreadPoolExecutor(6).map(do, T.items()))
# leaf card: many real leaves scattered in a loose clump
c, _, o = get("LeafSet024"); c, o = c.convert("RGB"), o.convert("L"); W, H = c.size; R = random.Random(4); card = Image.new("RGBA", (1024, 1024), (70, 100, 40, 0)); cells = []
import skimage.measure as sm
for p in sm.regionprops(sm.label(np.asarray(o) > 128)):
    if p.area > W * H / 400: y0, x0, y1, x1 = p.bbox; im = c.crop((x0, y0, x1, y1)).convert("RGBA"); im.putalpha(o.crop((x0, y0, x1, y1))); cells.append(im)
for i in range(1100):
    q = R.choice(cells); s = R.uniform(42, 74) / max(q.size); q = q.resize((int(q.width * s), int(q.height * s)), 3).rotate(R.uniform(0, 360), expand=True, resample=3); sh = .55 + .5 * i / 1100; al = q.getchannel("A"); q = Image.fromarray((np.asarray(q.convert("RGB"), float) * [sh * .78, sh * .84, sh * .72]).clip(0, 255).astype("u1")).convert("RGBA"); q.putalpha(al); a, r = R.uniform(0, 6.28), 455 * R.random() ** .62; card.alpha_composite(q, (int(max(0, min(1024 - q.width, 512 + r * math.cos(a) - q.width / 2))), int(max(0, min(1024 - q.height, 512 + r * math.sin(a) - q.height / 2)))))
def solidify(im):
    a = np.asarray(im).copy(); m = a[..., 3] > 8; mean = a[m][:, :3].mean(0); a[~m, :3] = mean; return Image.fromarray(a)
solidify(card).save(OUT + "leaf.webp", quality=88, exact=True)
card = Image.new("RGBA", (1024, 1024), (40, 62, 38, 0)); d = ImageDraw.Draw(card)
for i in range(26):                                                                        # conifer twig card: needles along drooping twigs
    y = 60 + i * 35; sh = .7 + .5 * R.random(); L = 470 * (1 - abs(i - 13) / 30)
    for s in (-1, 1):
        for t in range(0, int(L), 4): x = 512 + s * t; yy = y + t * t / 1400; n = 34 * (1 - t / L * .5); col = (int(46 * sh), int(74 * sh), int(44 * sh), 255); d.line((x, yy, x + s * n * .5, yy + n * R.uniform(.3, 1)), fill=col, width=3); d.line((x, yy, x + s * n * .5, yy - n * R.uniform(.3, 1)), fill=col, width=3)
solidify(card).save(OUT + "leaf_conifer.webp", quality=88, exact=True)
P = lambda c, r, **k: dict(color=c, rough=r, **k)
M.update(flat=P("#ffffff", .9), metal=P("#ffffff", .45, metal=.35), metal_dark=P("#ffffff", .5, metal=.4), pvc=P("#ffffff", .5), glass=P("#ffffff", .08, metal=.55, lit=True, env=3), glass_shop=P("#ffffff", .07, metal=.45, glow=.5, env=3), glass_curtain=P("#ffffff", .06, metal=.75, lit=True, env=3), door=P("#ffffff", .6), rubber=P("#ffffff", .95), plastic=P("#ffffff", .55), fabric=P("#ffffff", .95, double=True), sign=P("#ffffff", .6, glow=.6), kerb=dict(M.get("concrete", {}), color="#d0cdc6"), marking=P("#ffffff", .8, offset=2), water=P("#ffffff", .06, metal=.3, env=2), rail=P("#ffffff", .35, metal=.8), sport=P("#ffffff", .9), leaf=P("#ffffff", .85, tex="leaf.webp", size=[1, 1], alphaTest=.45, double=True), leaf_conifer=P("#ffffff", .9, tex="leaf_conifer.webp", size=[1, 1], alphaTest=.45, double=True), hedge=P("#ffffff", .9, tex="leaf.webp", size=[1, 1], alphaTest=.2, double=True), car_paint=P("#ffffff", .28, metal=.3, env=2), car_glass=P("#ffffff", .05, metal=.6, env=3), lamp=P("#fff3d6", .4, glow=3), light_red=P("#ff3b2a", .4, glow=2), light_green=P("#38e070", .4, glow=2))
json.dump(dict(sorted(M.items())), open(sys.argv[1] + "/materials.json", "w"), indent=0); print(len(M), "materials")
S = Image.new("RGB", (9 * 200, 3 * 200 + 400), "#7a7"); [S.paste(Image.open(OUT + k + ".webp").convert("RGB").resize((196, 196)), (i % 9 * 200, i // 9 * 200)) for i, k in enumerate(T) if os.path.exists(OUT + k + ".webp")]
for i, k in enumerate(("leaf", "leaf_conifer")): q = Image.open(OUT + k + ".webp").convert("RGBA").resize((390, 390)); S.paste(q, (i * 400, 605), q)
S.save("/srv/krasno/raw/tex/out.jpg")
