"""Inside Blender: multilayer EXR (Combined, Diffuse Color, Normal) -> .px.npz with c = sRGB albedo + alpha (u1), n = normal in the camera frame (i1)."""
import os, numpy as np
def conv(f, M=None, ao=0):
    import OpenImageIO as oi
    B = [oi.ImageBuf(f, i, 0) for i in range(oi.ImageBuf(f).nsubimages)]; c = [n for b in B for n in b.spec().channelnames]; A = np.concatenate([b.get_pixels(oi.FLOAT) for b in B], -1); g = lambda *q: np.stack([A[..., next(i for i, n in enumerate(c) if n.endswith(x))] for x in q], -1); al = g("Combined.A"); col = g("Diffuse Color.R", "Diffuse Color.G", "Diffuse Color.B") / np.maximum(al, 1e-4)
    if ao: col = col * (1 - ao) + ao * g("Combined.R", "Combined.G", "Combined.B") / np.maximum(al, 1e-4)
    n = (g("nrm.R", "nrm.G", "nrm.B") / np.maximum(g("nwt.R"), 1e-4)) * 2 - 1 if any("nrm." in q for q in c) else g("Normal.X", "Normal.Y", "Normal.Z"); n = n if M is None else n @ np.asarray(M).T; n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6); srgb = np.where(col < .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-6) ** (1 / 2.4) - .055)
    np.savez_compressed(f[:-4] + ".px.npz", c=(np.concatenate([srgb, al], -1).clip(0, 1) * 255 + .5).astype("u1"), n=(n.clip(-1, 1) * 127).astype("i1")); os.remove(f)
