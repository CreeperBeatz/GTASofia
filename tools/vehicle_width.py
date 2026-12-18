"""Body width below the mirrors (heights 0.3-0.75 m, from the body0 level of OUTDIR/KEY.bin) -> width and hw (collision box) in OUTDIR/KEY.json. Run after tools/kit_vehicle.py: vehicle_width.py OUTDIR"""
import json, struct, sys, numpy as np
D = sys.argv[1]
import os
for k in [k for k in "city sedan taxi sports suv van police jeep truck".split() if os.path.exists(f"{D}/{k}.bin")]:
    b = open(f"{D}/{k}.bin", "rb").read(); n = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + n]); V, I = h["parts"]["body0"]; P = np.frombuffer(b, np.int16, V * 4, 4 + n).reshape(-1, 4)[:, :3] * h["scale"]
    H = P[:, 1]; top = H.max(); s = (H > .3) & (H < min(.75, top * .45)); w = np.percentile(np.abs(P[s, 2]), 99.5)
    j = json.load(open(f"{D}/{k}.json")); print(k, "width was", j["width"], "now", round(2 * w, 3), "mirrors", round(2 * np.abs(P[:, 2]).max(), 3)); j["width"] = round(2 * w, 3); j["hw"] = round(w - .02, 3); json.dump(j, open(f"{D}/{k}.json", "w"))
