# colour proposals: bright saturated red/orange blobs -> list of (x0,y0,x1,y1) in image px
import cv2, numpy as np
def blobs(img, max_side=1600, min_px=6, max_frac=0.2):
    h, w = img.shape[:2]; s = min(1.0, max_side / max(h, w))
    im = cv2.resize(img, (int(w*s), int(h*s))) if s < 1 else img
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    red = ((H <= 22) | (H >= 160)) & (S >= 90) & (V >= 110)
    # local contrast: brighter than surroundings (lit lamp, not red paint)
    blur = cv2.blur(V, (31, 31)).astype(np.int16)
    lit = (V.astype(np.int16) - blur) > 25
    m = (red & lit).astype(np.uint8)
    # halo of blown-out lamps: include near-white pixels adjacent to red
    white = ((S < 90) & (V > 200)).astype(np.uint8)
    m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=2)
    m = m | (white & cv2.dilate(m, np.ones((7, 7), np.uint8)))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    out = []
    for i in range(1, n):
        x, y, bw, bh, a = st[i]
        if max(bw, bh) < min_px or bw*bh > max_frac*im.shape[0]*im.shape[1]: continue
        out.append((x/s, y/s, (x+bw)/s, (y+bh)/s))
    return out
