"""Turn one green-key car render into the app's layers, on a transparent background.
  base.png  RGBA: everything that is not paint (glass, tyres, trim, lights) + the ground shadow; paint area black
  shade.png white, alpha = paint amount x shading   -> <Image tintColor={paint}> on top of base
  gloss.png white, alpha = paint amount x clear-coat highlight
Composite (what RN does with three stacked Images): base, then paint over it at shade alpha, then white at gloss alpha.
usage: carlayers.py render.png matte.png outdir [width=1200]   (matte from matte.py)"""
import sys, os, numpy as np, cv2
from PIL import Image
from scipy import ndimage as nd

def layers(src, matte, W=1200):
    g = np.asarray(Image.open(src).convert('RGB'), float) / 255
    H0, W0 = g.shape[:2]
    r, gr, b = g[..., 0], g[..., 1], g[..., 2]
    # --- paint (soft chroma key, as recolour_key.py)
    spill = gr - np.maximum(r, b)
    core = spill > np.percentile(spill[spill > 0.08], 50)
    k = np.median(spill[core])
    pa = np.clip(spill / k, 0, 1); pa[spill < 0.025] = 0
    lab, n = nd.label(pa > 0.3); sz = nd.sum(pa > 0.3, lab, range(1, n + 1))
    pa *= nd.binary_dilation(np.isin(lab, 1 + np.where(sz > (pa > 0.3).sum() * 0.002)[0]), iterations=4)
    # green reflected in glass makes weak, separate patches: drop components that are faint and small
    lab, n = nd.label(pa > 0.15); big = (pa > 0.3).sum()
    for i in range(1, n + 1):
        m_ = lab == i; a_ = m_.sum()
        if a_ < 0.04 * big and np.median(spill[m_]) < 0.6 * k and np.median(np.ptp(g[m_], 1)) < 0.15: pa[m_] = 0
    pa = cv2.bilateralFilter(pa.astype(np.float32), d=0, sigmaColor=0.25, sigmaSpace=3)
    t = np.clip((pa - 0.12) / 0.6, 0, 1); pa = t * t * (3 - 2 * t)
    pa = cv2.GaussianBlur(pa.astype(np.float32), (0, 0), 0.6)
    V = (g ** 2.2)[..., 1]
    S = np.exp(cv2.bilateralFilter(np.log(np.maximum(V, 1e-4)).astype(np.float32), d=0, sigmaColor=0.3, sigmaSpace=4)) / np.median(V[core])
    shade = (np.clip(S, 0, 1) ** 1.3) ** (1 / 2.2)                 # sRGB multiplier
    gloss = (np.clip((S - 1) / 1.4, 0, 1) ** 1.3) * 0.75
    desp = g.copy(); desp[..., 1] = np.minimum(gr, np.maximum(r, b) + 0.005)
    # --- background: paper with a soft gradient; model it from the border
    border = np.zeros((H0, W0), bool); m = 24; border[:m] = border[-m:] = True; border[:, :m] = border[:, -m:] = True
    yy, xx = np.mgrid[0:H0, 0:W0] / max(H0, W0)
    A = np.stack([np.ones(border.sum()), xx[border], yy[border], xx[border] ** 2, yy[border] ** 2, xx[border] * yy[border]], 1)
    bg = np.stack([(np.stack([np.ones_like(xx), xx, yy, xx ** 2, yy ** 2, xx * yy], -1) @ np.linalg.lstsq(A, g[..., c][border], rcond=None)[0]) for c in range(3)], -1)
    dark = np.clip(1 - (g.mean(2) / np.maximum(bg.mean(2), 1e-3)), 0, 1)   # how much darker than paper
    # --- the car outline: ISNet matte (matte.py, local rembg) — keeps floor out, keeps windows in
    m = np.asarray(Image.open(matte).convert('L').resize((W0, H0)), float) / 255
    m = np.clip((m - 0.1) / 0.8, 0, 1)
    lab, n = nd.label(m > 0.5); sz = nd.sum(m > 0.5, lab, range(1, n + 1))
    keep = nd.binary_dilation(lab == (1 + np.argmax(sz)), iterations=3)
    ca = (m * keep).astype(np.float32)
    car = ca > 0.5
    # ground shadow: darkening of the paper below the car, as black at that opacity
    ys_ = np.where(car.any(1))[0]; top, bot = ys_.min(), ys_.max()
    below = np.arange(H0)[:, None] > top + 0.5 * (bot - top)
    shadow = np.where(below, np.clip((dark - 0.015) / 0.85, 0, 0.8), 0) * (1 - ca)
    shadow = cv2.GaussianBlur(shadow.astype(np.float32), (0, 0), 1.5)
    # fade the shadow out near the render's frame, so a shadow cut by the frame never shows a straight edge
    yi, xi = np.mgrid[0:H0, 0:W0]; edge = np.minimum(np.minimum(yi, H0 - 1 - yi), np.minimum(xi, W0 - 1 - xi))
    shadow = shadow * np.clip(edge / 80.0, 0, 1)
    # edge pixels carry paper colour: unmultiply against the background so no light halo in dark mode
    rgb = np.where(ca[..., None] > 0.02, (desp - (1 - ca[..., None]) * bg) / np.maximum(ca[..., None], 0.02), 0)
    rgb = np.clip(rgb, 0, 1)
    base_rgb = rgb * (1 - pa[..., None])                                  # paint area black
    alpha = np.maximum(ca, shadow * (1 - ca))
    base_rgb = np.where(ca[..., None] > 0.02, base_rgb, 0)
    # crop to content with margin, resize
    ys, xs = np.where(alpha > 0.02); p = 16
    y0, y1, x0, x1 = max(0, ys.min() - p), min(H0, ys.max() + p), max(0, xs.min() - p), min(W0, xs.max() + p)
    def fit(a):
        a = a[y0:y1, x0:x1]; h = round(W * a.shape[0] / a.shape[1])
        return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((W, h), Image.LANCZOS)) / 255
    base = fit(np.dstack([base_rgb, alpha]))
    sh = fit(np.clip(pa * shade * ca, 0, 1)); gl = fit(np.clip(pa * gloss * ca, 0, 1))
    return base, sh, gl

def save(base, sh, gl, out):
    os.makedirs(out, exist_ok=True)
    Image.fromarray((base * 255).astype(np.uint8), 'RGBA').save(f'{out}/base.png', optimize=True)
    for a, n in ((sh, 'shade'), (gl, 'gloss')):
        w = np.ones(a.shape + (3,))
        Image.fromarray((np.dstack([w, a]) * 255).astype(np.uint8), 'RGBA').save(f'{out}/{n}.png', optimize=True)

def composite(base, sh, gl, paint_hex, bg_hex):
    """What the app draws: base over bg, paint at shade alpha, white at gloss alpha (all sRGB 'over')."""
    hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    o = np.ones(base.shape[:2] + (3,)) * hx(bg_hex)
    o = base[..., :3] * base[..., 3:] + o * (1 - base[..., 3:])
    o = hx(paint_hex) * sh[..., None] + o * (1 - sh[..., None])
    o = 1.0 * gl[..., None] + o * (1 - gl[..., None])
    return o

if __name__ == '__main__':
    src, matte, out = sys.argv[1:4]; W = int(sys.argv[4]) if len(sys.argv) > 4 else 1200
    save(*layers(src, matte, W), out)
