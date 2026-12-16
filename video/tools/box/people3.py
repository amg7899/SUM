# Remove the two guests walking into the hotel from the truck frame (end frame of Box shot 1),
# so that in the clip they walk on and disappear into the porch (client, 2026-12-16: "the people should move").
import sys, numpy as np, cv2
sys.path.insert(0, '/home/user/SUM/video/tools')
from h2lib import harmonic
from PIL import Image
B = '/tmp/claude-0/s/973182705433/scratchpad/box/'
S = np.asarray(Image.open(B + 'BOX-truck-3cables.png').convert('RGB')).astype(np.float32)
H, W, _ = S.shape
yy, xx = np.mgrid[0:H, 0:W]
people = [
    [(1300, 436), (1313, 436), (1316, 445), (1321, 449), (1322, 492), (1316, 495), (1315, 523), (1311, 533),
     (1295, 533), (1294, 520), (1294, 496), (1289, 492), (1290, 450), (1297, 445)],
    [(1338, 436), (1351, 436), (1353, 446), (1359, 450), (1360, 488), (1357, 492), (1356, 522), (1352, 531),
     (1339, 531), (1336, 521), (1335, 494), (1330, 490), (1331, 450), (1336, 446)],
    [(1353, 511), (1360, 511), (1360, 522), (1353, 522)],
]
m = np.zeros((H, W), np.uint8)
for p in people:
    cv2.fillPoly(m, [np.array(p, np.int32)], 1)
hole = cv2.dilate(m, np.ones((5, 5), np.uint8)).astype(bool)
# labels: 0 porch interior, 1 pavement (below the step edge), 2 lit stone pillar
edge = np.where(xx <= 1311, 505, np.where(xx >= 1321, 497, 505 - (xx - 1311) * 0.8))
lab = np.where(yy >= edge, 1, 0).astype(np.int32)
lab[(xx >= 1359) & (yy < 497)] = 2
# region-aware Laplace fill: each region takes its values only from its own known pixels,
# so the dark porch, the lit pavement and the pillar keep a clean edge (patch copying left blocks)
import scipy.sparse as sp, scipy.sparse.linalg as spl
from scipy import ndimage as ndi
comp = S.astype(np.float64).copy()
for r in (0, 1, 2):
    m_r = hole & (lab == r)
    ys, xs = np.nonzero(m_r); n = len(ys)
    if n == 0: continue
    idx = -np.ones((H, W), int); idx[ys, xs] = np.arange(n)
    rows = []; cols = []; vals = []; b = np.zeros((n, 3))
    for i, (y, x) in enumerate(zip(ys, xs)):
        cnt = 0
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            y2, x2 = y + dy, x + dx
            if lab[y2, x2] != r: continue
            cnt += 1
            j = idx[y2, x2]
            if j >= 0: rows.append(i); cols.append(j); vals.append(-1.0)
            else: b[i] += S[y2, x2]
        rows.append(i); cols.append(i); vals.append(float(max(cnt, 1)))
    Am = sp.csr_matrix((vals, (rows, cols)), shape=(n, n))
    for k in range(3): comp[ys, xs, k] = spl.spsolve(Am, b[:, k])
    # grain: monochrome, from the robust spread of the luminance high-pass around the hole (bokeh lights excluded)
    ring = (cv2.dilate(m_r.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)) & ~hole & (lab == r)
    Lm = S.mean(2).astype(np.float64)
    hp = Lm - ndi.gaussian_filter(Lm, 2)
    sig = min(3.0, 1.4826 * np.median(np.abs(hp[ring] - np.median(hp[ring])))) if ring.any() else 0.0
    rng = np.random.default_rng(10 + r)
    nz = ndi.gaussian_filter(rng.normal(0, 1, (H, W)), 0.7)
    nz /= nz[m_r].std() + 1e-6
    comp[m_r] += (nz[m_r] * sig)[:, None]
    print('region', r, 'px', n, 'grain', round(sig, 2))
O = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8))
O.save(B + 'BOX-truck-3cables-nopeople.png')
O.crop((1230, 410, 1410, 550)).resize((720, 560), Image.LANCZOS).save(B + 'people3_zoom.png')
