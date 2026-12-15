"""Constrained multi-scale PatchMatch image completion (Wexler-style EM).

complete(img, hole, lab, V, A, dv, dxm, ...) fills `hole` (bool HxW) in `img` (float32 HxWx3).
 - lab : int32 HxW label per pixel (known and hole). A[lt, ls] says which source labels a
         target label may copy from. A label penalty `lam` per mismatching pixel keeps the
         source patch's label layout equal to the target's, so layer boundaries land where
         the label map puts them.
 - V   : float32 HxW "band coordinate" (usually y, or y minus a slanted line). A source q may
         serve target p only if |V[q]-V[p]| <= dv[label] and |qx-px| <= dxm[label].
 - srcmask : bool HxW, pixels allowed as patch sources (False = never copy from here).
"""
import sys
sys.path.insert(0, '/tmp/claude-0/-home-user/6d9233d9-a0fb-5afe-ae63-4ff593257588/scratchpad/pylib_nb')
import numpy as np, cv2
from numba import njit


@njit(cache=True)
def _dist(img, lab, py, px, qy, qx, hp, lam, best):
    H, W, C = img.shape
    s = 0.0
    for dy in range(-hp, hp + 1):
        y1 = py + dy
        if y1 < 0 or y1 >= H:
            continue
        y2 = qy + dy
        for dx in range(-hp, hp + 1):
            x1 = px + dx
            if x1 < 0 or x1 >= W:
                continue
            x2 = qx + dx
            for c in range(C):
                d = img[y1, x1, c] - img[y2, x2, c]
                s += d * d
            if lab[y1, x1] != lab[y2, x2]:
                s += lam
        if s >= best:
            return s
    return s


@njit(cache=True)
def _ok(srcok, lab, V, A, dv, dxm, py, px, qy, qx):
    H, W = srcok.shape
    if qy < 0 or qy >= H or qx < 0 or qx >= W:
        return False
    if not srcok[qy, qx]:
        return False
    lt = lab[py, px]
    if not A[lt, lab[qy, qx]]:
        return False
    if abs(V[qy, qx] - V[py, px]) > dv[lt]:
        return False
    if abs(qx - px) > dxm[lt]:
        return False
    return True


@njit(cache=True)
def _rand_src(lt, v, sv, sy, sx, st, sn, ntry, srcok, lab, V, A, dv, dxm, py, px):
    """Random source for target label lt whose V lies within dv: binary search in the sorted list."""
    n = sn[lt]
    if n == 0:
        return -1, -1
    a = st[lt]
    lo = np.searchsorted(sv[a:a + n], v - dv[lt])
    hi = np.searchsorted(sv[a:a + n], v + dv[lt], side='right')
    if hi <= lo:
        return -1, -1
    for t in range(ntry):
        j = a + lo + np.random.randint(0, hi - lo)
        qy = sy[j]
        qx = sx[j]
        if _ok(srcok, lab, V, A, dv, dxm, py, px, qy, qx):
            return qy, qx
    return -1, -1


@njit(cache=True)
def _init(img, lab, V, srcok, A, dv, dxm, nny, nnx, nnd, ty, tx, hp, lam, sv, sy, sx, st, sn, k, seed):
    np.random.seed(seed)
    for i in range(ty.shape[0]):
        py = ty[i]
        px = tx[i]
        if nny[py, px] >= 0 and _ok(srcok, lab, V, A, dv, dxm, py, px, nny[py, px], nnx[py, px]):
            nnd[py, px] = _dist(img, lab, py, px, nny[py, px], nnx[py, px], hp, lam, 1e30)
            continue
        bd = 1e30
        by = -1
        bx = -1
        for t in range(k):
            qy, qx = _rand_src(lab[py, px], V[py, px], sv, sy, sx, st, sn, 20, srcok, lab, V, A, dv, dxm, py, px)
            if qy < 0:
                continue
            d = _dist(img, lab, py, px, qy, qx, hp, lam, bd)
            if d < bd:
                bd = d
                by = qy
                bx = qx
        nny[py, px] = by
        nnx[py, px] = bx
        nnd[py, px] = bd


@njit(cache=True)
def _pm(img, lab, V, srcok, A, dv, dxm, nny, nnx, nnd, ty, tx, hp, lam, rev, seed, sv, sy, sx, st, sn, nglob):
    np.random.seed(seed)
    H, W = srcok.shape
    n = ty.shape[0]
    r0 = max(H, W)
    step = 1 if rev else -1
    for k in range(n):
        i = n - 1 - k if rev else k
        py = ty[i]
        px = tx[i]
        by = nny[py, px]
        bx = nnx[py, px]
        bd = nnd[py, px] if by >= 0 else 1e30
        # propagation from the already-visited neighbours
        nx_ = px + step
        if 0 <= nx_ < W and nny[py, nx_] >= 0:
            qy = nny[py, nx_]
            qx = nnx[py, nx_] - step
            if _ok(srcok, lab, V, A, dv, dxm, py, px, qy, qx):
                d = _dist(img, lab, py, px, qy, qx, hp, lam, bd)
                if d < bd:
                    bd = d
                    by = qy
                    bx = qx
        ny_ = py + step
        if 0 <= ny_ < H and nny[ny_, px] >= 0:
            qy = nny[ny_, px] - step
            qx = nnx[ny_, px]
            if _ok(srcok, lab, V, A, dv, dxm, py, px, qy, qx):
                d = _dist(img, lab, py, px, qy, qx, hp, lam, bd)
                if d < bd:
                    bd = d
                    by = qy
                    bx = qx
        # random search around the current best
        if by >= 0:
            r = r0
            while r >= 1:
                qy = by + np.random.randint(-r, r + 1)
                qx = bx + np.random.randint(-r, r + 1)
                if _ok(srcok, lab, V, A, dv, dxm, py, px, qy, qx):
                    d = _dist(img, lab, py, px, qy, qx, hp, lam, bd)
                    if d < bd:
                        bd = d
                        by = qy
                        bx = qx
                r = r // 2
        # a few global candidates with the right label and band
        for t in range(nglob):
            qy, qx = _rand_src(lab[py, px], V[py, px], sv, sy, sx, st, sn, 6, srcok, lab, V, A, dv, dxm, py, px)
            if qy < 0:
                continue
            d = _dist(img, lab, py, px, qy, qx, hp, lam, bd)
            if d < bd:
                bd = d
                by = qy
                bx = qx
        nny[py, px] = by
        nnx[py, px] = bx
        nnd[py, px] = bd


@njit(cache=True)
def _vote(img, hole, nny, nnx, nnd, ty, tx, hp, sig2, mode):
    H, W, C = img.shape
    acc = np.zeros((H, W, C))
    ws = np.zeros((H, W))
    for i in range(ty.shape[0]):
        py = ty[i]
        px = tx[i]
        qy = nny[py, px]
        qx = nnx[py, px]
        if qy < 0:
            continue
        w = np.exp(-nnd[py, px] / (2.0 * sig2))
        if mode == 1:          # centre pixel only (sharp)
            if hole[py, px]:
                for c in range(C):
                    acc[py, px, c] += img[qy, qx, c]
                ws[py, px] += 1.0
            continue
        for dy in range(-hp, hp + 1):
            y = py + dy
            if y < 0 or y >= H:
                continue
            for dx in range(-hp, hp + 1):
                x = px + dx
                if x < 0 or x >= W:
                    continue
                if not hole[y, x]:
                    continue
                for c in range(C):
                    acc[y, x, c] += w * img[qy + dy, qx + dx, c]
                ws[y, x] += w
    out = img.copy()
    for y in range(H):
        for x in range(W):
            if hole[y, x] and ws[y, x] > 0:
                for c in range(C):
                    out[y, x, c] = acc[y, x, c] / ws[y, x]
    return out


def _down(img, hole, f):
    H, W = hole.shape
    h, w = max(1, round(H * f)), max(1, round(W * f))
    known = (~hole).astype(np.float32)
    num = cv2.resize(img * known[..., None], (w, h), interpolation=cv2.INTER_AREA)
    den = cv2.resize(known, (w, h), interpolation=cv2.INTER_AREA)
    holek = den < 0.999
    imgk = num / np.maximum(den, 1e-6)[..., None]
    return imgk.astype(np.float32), holek


def _lists(srcok, lab, V, A):
    nl = A.shape[0]
    ys, xs = np.nonzero(srcok)
    ls = lab[ys, xs]
    vv = V[ys, xs]
    SV, SY, SX, ST, SN = [], [], [], np.zeros(nl, np.int64), np.zeros(nl, np.int64)
    pos = 0
    for lt in range(nl):
        sel = A[lt, ls]
        o = np.argsort(vv[sel], kind='stable')
        SV.append(vv[sel][o]); SY.append(ys[sel][o]); SX.append(xs[sel][o])
        ST[lt] = pos; SN[lt] = int(sel.sum()); pos += SN[lt]
    return (np.concatenate(SV).astype(np.float32), np.concatenate(SY).astype(np.int64),
            np.concatenate(SX).astype(np.int64), ST, SN)


def complete(img, hole, lab, V, A, dv, dxm, srcmask=None, hp=3, lam=2500.0, coarse=40,
             em_coarse=14, em_fine=5, pm_iters=3, nglob=3, seed=1, final_mode=0, init=None, log=print,
             row_init=True, sig_pct=75.0, sig_pct_final=40.0):
    img = img.astype(np.float32); hole = hole.astype(bool)
    H, W = hole.shape
    lab = lab.astype(np.int32); V = V.astype(np.float32)
    A = A.astype(np.bool_); dv = np.asarray(dv, np.float32); dxm = np.asarray(dxm, np.float32)
    if srcmask is None:
        srcmask = np.ones_like(hole)
    ys, xs = np.nonzero(hole)
    ext = max(ys.max() - ys.min(), xs.max() - xs.min()) + 1
    nlev = 1
    while ext / 2 ** (nlev - 1) > coarse:
        nlev += 1
    log(f'hole {hole.sum()} px, extent {ext}, levels {nlev}')
    prev = None; prev_img = None
    k = 2 * hp + 1
    for lev in range(nlev - 1, -1, -1):
        f = 1.0 / 2 ** lev
        if lev > 0:
            imk, hk = _down(img, hole, f)
        else:
            imk, hk = img.copy(), hole.copy()
        h, w = hk.shape
        labk = cv2.resize(lab, (w, h), interpolation=cv2.INTER_NEAREST) if lev else lab
        Vk = (cv2.resize(V, (w, h), interpolation=cv2.INTER_LINEAR) * f) if lev else V
        smk = cv2.resize(srcmask.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST).astype(bool) if lev else srcmask
        known = ~hk
        srcok = cv2.erode(known.astype(np.uint8), np.ones((k, k), np.uint8)).astype(bool) & smk
        srcok[:hp, :] = False; srcok[-hp:, :] = False; srcok[:, :hp] = False; srcok[:, -hp:] = False
        T = cv2.dilate(hk.astype(np.uint8), np.ones((k, k), np.uint8)).astype(bool)
        ty, tx = np.nonzero(T)
        ty = ty.astype(np.int64); tx = tx.astype(np.int64)
        dvk = np.maximum(dv * f, 1.0).astype(np.float32); dxk = np.maximum(dxm * f, 1.0).astype(np.float32)
        sv, sy, sx, st, sn = _lists(srcok, labk, Vk, A)
        nny = -np.ones((h, w), np.int64); nnx = -np.ones((h, w), np.int64); nnd = np.full((h, w), 1e30)
        if prev is None:
            if init is not None:
                ik = cv2.resize(init.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA) if lev else init.astype(np.float32)
                imk[hk] = ik[hk]
            else:
                t8 = cv2.inpaint(np.clip(imk, 0, 255).astype(np.uint8), hk.astype(np.uint8), 5, cv2.INPAINT_TELEA)
                imk[hk] = t8[hk].astype(np.float32)
                if row_init:
                    hy_, hx_ = np.nonzero(hk)
                    for y_, x_ in zip(hy_, hx_):
                        lt = labk[y_, x_]
                        n_ = sn[lt]
                        if n_ == 0:
                            continue
                        a_ = st[lt]
                        v_ = Vk[y_, x_]
                        lo = np.searchsorted(sv[a_:a_ + n_], v_ - dvk[lt]); hi = np.searchsorted(sv[a_:a_ + n_], v_ + dvk[lt], side='right')
                        if hi <= lo:
                            continue
                        sel = np.arange(a_ + lo, a_ + hi)
                        selx = sx[sel]
                        ok = np.abs(selx - x_) <= dxk[lt]
                        if not ok.any():
                            continue
                        sel = sel[ok]
                        imk[y_, x_] = np.median(imk[sy[sel], sx[sel]], axis=0)
        else:
            up = cv2.resize(prev_img, (w, h), interpolation=cv2.INTER_LINEAR)
            imk[hk] = up[hk]
            hy, hx = prev[0].shape
            gy, gx = np.mgrid[0:h, 0:w]
            cy = np.minimum((gy * hy) // h, hy - 1); cx = np.minimum((gx * hx) // w, hx - 1)
            qy = prev[0][cy, cx]; qx = prev[1][cy, cx]
            valid = (qy >= 0) & T
            ry = h / hy; rx = w / hx
            nny[valid] = np.round(qy[valid] * ry + (gy[valid] - cy[valid] * ry)).astype(np.int64)
            nnx[valid] = np.round(qx[valid] * rx + (gx[valid] - cx[valid] * rx)).astype(np.int64)
        _init(imk, labk, Vk, srcok, A, dvk, dxk, nny, nnx, nnd, ty, tx, hp, lam, sv, sy, sx, st, sn, 12, seed + lev)
        n_em = em_coarse if lev == nlev - 1 else (em_fine if lev > 0 else max(3, em_fine - 1))
        for it in range(n_em):
            for j in range(pm_iters):
                _pm(imk, labk, Vk, srcok, A, dvk, dxk, nny, nnx, nnd, ty, tx, hp, lam, j % 2 == 1,
                    seed + 97 * it + j + 1000 * lev, sv, sy, sx, st, sn, nglob)
            fin = nnd[T] < 1e29
            pct = sig_pct_final if lev == 0 else sig_pct
            sig2 = float(np.percentile(nnd[T][fin], pct)) + 1e-6 if fin.any() else 1.0
            imk = _vote(imk, hk, nny, nnx, nnd, ty, tx, hp, sig2, 0)
            _refresh(imk, labk, nny, nnx, nnd, ty, tx, hp, lam)
        log(f'level {lev}: {w}x{h}, T {len(ty)}, unmatched {(nnd[T] >= 1e29).sum()}, em {n_em}')
        prev = (nny, nnx); prev_img = imk
    if final_mode == 1:
        fin = nnd[T] < 1e29
        sig2 = float(np.percentile(nnd[T][fin], 75)) + 1e-6
        imk = _vote(imk, hk, nny, nnx, nnd, ty, tx, hp, sig2, 1)
    return imk, (nny, nnx, nnd)


@njit(cache=True)
def _refresh(img, lab, nny, nnx, nnd, ty, tx, hp, lam):
    for i in range(ty.shape[0]):
        py = ty[i]
        px = tx[i]
        if nny[py, px] >= 0:
            nnd[py, px] = _dist(img, lab, py, px, nny[py, px], nnx[py, px], hp, lam, 1e30)


def _mblur(a, m, sig):
    k = int(sig * 3) * 2 + 1
    num = cv2.GaussianBlur(a * m[..., None], (k, k), sig)
    den = cv2.GaussianBlur(m.astype(np.float32), (k, k), sig)
    return num / np.maximum(den, 1e-6)[..., None]


def membrane(orig, fill, hole, scale=0.5, sig=4.0):
    """Remove the low-frequency jump at the hole edge: the jump (smoothed outside minus smoothed
    inside, measured on the inner ring) is spread over the hole by a Laplace solve."""
    import scipy.sparse as sp, scipy.sparse.linalg as spl
    H, W = hole.shape
    hole = hole.astype(bool)
    inner = hole & ~cv2.erode(hole.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    Bo = _mblur(orig.astype(np.float32), (~hole).astype(np.float32), sig)
    Bi = _mblur(fill.astype(np.float32), hole.astype(np.float32), sig)
    D = np.zeros((H, W, 3), np.float32)
    D[inner] = (Bo - Bi)[inner]
    h, w = max(8, int(round(H * scale))), max(8, int(round(W * scale)))
    wr = inner.astype(np.float32)
    Dk = cv2.resize(D, (w, h), interpolation=cv2.INTER_AREA)
    Wk = cv2.resize(wr, (w, h), interpolation=cv2.INTER_AREA)
    holek = cv2.resize(hole.astype(np.uint8), (w, h), interpolation=cv2.INTER_AREA) > 0
    fixed = Wk > 1e-3
    val = np.zeros((h, w, 3), np.float32)
    val[fixed] = Dk[fixed] / Wk[fixed][:, None]
    region = holek & ~fixed
    idx = -np.ones((h, w), np.int64)
    yy, xx = np.nonzero(region)
    idx[yy, xx] = np.arange(len(yy))
    n = len(yy)
    rows, cols, vals = [], [], []
    b = np.zeros((n, 3))
    for k, (y, x) in enumerate(zip(yy, xx)):
        cnt = 0
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            y2, x2 = y + dy, x + dx
            if not (0 <= y2 < h and 0 <= x2 < w):
                continue
            if idx[y2, x2] >= 0:
                rows.append(k); cols.append(idx[y2, x2]); vals.append(-1.0); cnt += 1
            elif fixed[y2, x2]:
                b[k] += val[y2, x2]; cnt += 1
        rows.append(k); cols.append(k); vals.append(float(max(cnt, 1)))
    sol = np.zeros((h, w, 3), np.float32)
    if n:
        M = sp.csr_matrix((vals, (rows, cols)), shape=(n, n))
        lu = spl.splu(M.tocsc())
        for c in range(3):
            sol[yy, xx, c] = lu.solve(b[:, c])
    sol[fixed] = val[fixed]
    up = cv2.resize(sol, (W, H), interpolation=cv2.INTER_LINEAR)
    out = fill.copy()
    out[hole] = fill[hole] + up[hole]
    return out


def membrane2(ref, fill, hole, known, scale=0.5, sig=4.0, eps=0.0):
    """Like membrane(), but the outside reference is only `known` (other non-hole pixels are ignored)."""
    import scipy.sparse as sp, scipy.sparse.linalg as spl
    H, W = hole.shape
    hole = hole.astype(bool); known = known.astype(bool) & ~hole
    near_known = cv2.dilate(known.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    inner = hole & near_known
    Bo = _mblur(ref.astype(np.float32), known.astype(np.float32), 1.5)
    Draw = np.zeros((H, W, 3), np.float32)
    Draw[inner] = (Bo - fill.astype(np.float32))[inner]
    Ds = _mblur(Draw, inner.astype(np.float32), sig)
    D = np.zeros((H, W, 3), np.float32)
    D[inner] = Ds[inner]
    h, w = max(8, int(round(H * scale))), max(8, int(round(W * scale)))
    Dk = cv2.resize(D, (w, h), interpolation=cv2.INTER_AREA)
    Wk = cv2.resize(inner.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
    holek = cv2.resize(hole.astype(np.uint8), (w, h), interpolation=cv2.INTER_AREA) > 0
    fixed = Wk > 1e-3
    val = np.zeros((h, w, 3), np.float32)
    val[fixed] = Dk[fixed] / Wk[fixed][:, None]
    region = holek & ~fixed
    idx = -np.ones((h, w), np.int64)
    yy, xx = np.nonzero(region)
    idx[yy, xx] = np.arange(len(yy))
    n = len(yy)
    rows, cols, vals = [], [], []
    b = np.zeros((n, 3))
    for k, (y, x) in enumerate(zip(yy, xx)):
        cnt = 0
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            y2, x2 = y + dy, x + dx
            if not (0 <= y2 < h and 0 <= x2 < w):
                continue
            if idx[y2, x2] >= 0:
                rows.append(k); cols.append(idx[y2, x2]); vals.append(-1.0); cnt += 1
            elif fixed[y2, x2]:
                b[k] += val[y2, x2]; cnt += 1
        rows.append(k); cols.append(k); vals.append(float(max(cnt, 1)) + eps)
    sol = np.zeros((h, w, 3), np.float32)
    if n:
        M = sp.csr_matrix((vals, (rows, cols)), shape=(n, n))
        lu = spl.splu(M.tocsc())
        for c in range(3):
            sol[yy, xx, c] = lu.solve(b[:, c])
    sol[fixed] = val[fixed]
    up = cv2.resize(sol, (W, H), interpolation=cv2.INTER_LINEAR)
    out = fill.copy()
    out[hole] = fill[hole] + up[hole]
    return out
