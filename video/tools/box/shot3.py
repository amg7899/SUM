"""End frame of Box shot 3: an electric car parked beside the Box.

The car is the silver hatchback of old-cable-design/Box-EV-plugged-in.jpg (same
scene and camera; it stood right of the truck with a cable plugged in). Here:
the cable and its connector are removed from the car's side (the light across
each run of the cable interpolated from both sides, then fine grain; the front
wheel's hidden lower part mirrored from its upper part, the sill continued, the
shadow under the car below it), the car is cut out along an outline traced on
3x zooms (supersampled 4x for a soft edge), mirrored so that its right side and
charge port face the Box, and set left of the Box at the same depth, a touch
darker and cooler, with a shadow under it, contact shadows at the tyres and the
tail lights' reflections in the wet asphalt. No cable: it has just arrived.

Usage: python3 shot3.py OLD_EV.jpg PLATE.jpg OUT.png
"""
import sys

import cv2
import numpy as np

old = cv2.imread(sys.argv[1]).astype(np.float32)
plate = cv2.imread(sys.argv[2]).astype(np.float32)
H, W = plate.shape[:2]
rng = np.random.default_rng(3)

# ------------------------------------------------ the cable off the car's side
m = np.zeros((H, W), np.uint8)
cable = [(1366, 556), (1357, 566), (1351, 575), (1346, 588), (1340, 600), (1333, 611), (1325, 620),
         (1317, 627), (1310, 631), (1300, 636), (1290, 640), (1280, 644), (1268, 648)]
cv2.polylines(m, [np.array(cable, np.int32)], False, 255, thickness=14, lineType=cv2.LINE_AA)
plug = [(1355, 540), (1365, 532), (1382, 529), (1400, 531), (1401, 541), (1394, 550), (1384, 558),
        (1372, 565), (1360, 564), (1353, 553)]
cv2.fillPoly(m, [np.array(plug, np.int32)], 255, lineType=cv2.LINE_AA)
m = cv2.dilate((m > 30).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)

lp = cv2.GaussianBlur(old, (0, 0), 1.5)
car = old.copy()
SPLIT = 622                    # above: the cable is steep, fill across each row; below: flat, down each column
for y in range(520, SPLIT):
    xs = np.where(m[y, 1240:1420])[0] + 1240
    if len(xs) == 0:
        continue
    for r in np.split(xs, np.where(np.diff(xs) > 1)[0] + 1):
        xa, xb = r[0] - 3, r[-1] + 3
        for x in range(r[0], r[-1] + 1):
            t = (x - xa) / (xb - xa)
            car[y, x] = (1 - t) * lp[y, xa] + t * lp[y, xb]
for x in range(1240, 1420):
    ys = np.where(m[SPLIT:680, x])[0] + SPLIT
    if len(ys) == 0:
        continue
    for r in np.split(ys, np.where(np.diff(ys) > 1)[0] + 1):
        ya, yb = max(r[0] - 3, SPLIT - 3), r[-1] + 3
        for y in range(r[0], r[-1] + 1):
            t = (y - ya) / (yb - ya)
            car[y, x] = (1 - t) * lp[ya, x] + t * lp[yb, x]
g = rng.normal(0, 1.4, (H, W, 1)).astype(np.float32)
car[m] += g[m]
car = np.clip(car, 0, 255).astype(np.uint8).astype(np.float32)

# the front wheel and the sill in front of it
CY = 598                       # the wheel's centre row
mm = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)
shadow = np.median(old[650:660, 1450:1550].reshape(-1, 3), 0)
for y in range(CY, 646):
    for x in range(1298, 1336):
        if mm[y, x] < 0.02:
            continue
        if x <= 1313:
            v = car[2 * CY - y, x]
        elif 610 <= y <= 626 and x >= 1320:
            v = car[y, x + 16]
        elif y < 606:
            continue
        else:
            v = shadow
        car[y, x] = mm[y, x] * v + (1 - mm[y, x]) * car[y, x]
bl = cv2.GaussianBlur(car, (0, 0), 0.8)
reg = np.zeros((H, W), np.float32)
reg[598:646, 1298:1336] = 1
reg = cv2.GaussianBlur(reg * mm, (0, 0), 1.0)[..., None]
car = np.clip(reg * bl + (1 - reg) * car, 0, 255).astype(np.uint8).astype(np.float32)

# ------------------------------------------------ cut out
OUTLINE = [(1312, 516), (1314, 509), (1321, 506), (1328, 507), (1335, 512),
           (1348, 501), (1360, 488), (1373, 476), (1387, 468), (1410, 465), (1440, 464), (1470, 463),
           (1490, 463), (1492, 458), (1496, 458), (1497, 463),                       # the roof fin
           (1530, 463), (1556, 464), (1571, 465), (1578, 469), (1587, 477), (1597, 490), (1605, 507),
           (1610, 520), (1620, 527), (1626, 535), (1630, 550), (1632, 570), (1634, 590), (1636, 605),
           (1636, 620), (1633, 630), (1633, 640), (1632, 655), (1628, 665), (1620, 669), (1600, 669),
           (1592, 665), (1412, 668), (1405, 670), (1385, 670), (1378, 664), (1376, 650), (1376, 638),
           (1350, 633), (1324, 628), (1323, 636), (1314, 638), (1307, 634), (1304, 622), (1303, 600),
           (1303, 580), (1302, 565), (1302, 550), (1305, 540), (1309, 531), (1313, 526)]
S = 4
big = np.zeros((H * S, W * S), np.uint8)
cv2.fillPoly(big, [np.array([(int(x * S), int(y * S)) for x, y in OUTLINE], np.int32)], 255, lineType=cv2.LINE_AA)
A = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
A = cv2.GaussianBlur(A, (0, 0), 0.6)

# ------------------------------------------------ mirrored, beside the Box
XM = 2090                      # new x = XM - old x, same rows (same depth)
M = np.float32([[1, 0, XM - W + 1], [0, 1, 0]])
carp = cv2.warpAffine(car[:, ::-1].copy(), M, (W, H), flags=cv2.INTER_LINEAR)
Ap = cv2.warpAffine(A[:, ::-1].copy(), M, (W, H), flags=cv2.INTER_LINEAR)
carp *= np.array([1.00, 0.93, 0.86], np.float32) * 0.9     # B, G, R: away from the hotel's warm light

out = plate.copy()
sh = np.zeros((H, W), np.float32)
cv2.fillPoly(sh, [np.array([(458, 672), (500, 664), (690, 664), (712, 640), (768, 632), (792, 640),
                            (790, 650), (714, 672), (690, 676), (500, 678)], np.int32)], 1.0, lineType=cv2.LINE_AA)
out *= (1 - 0.65 * cv2.GaussianBlur(sh, (0, 0), 5))[..., None]
for cx, cy, rx in [(478, 670, 22), (696, 670, 22), (780, 640, 14)]:
    c = np.zeros((H, W), np.float32)
    cv2.ellipse(c, (cx, cy), (rx, 4), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    out *= (1 - 0.7 * cv2.GaussianBlur(c, (0, 0), 2.5))[..., None]
fade = np.clip(1 - (np.arange(H)[:, None] - 676) / 40.0, 0, 1)
for x0, x1 in [(466, 497), (660, 726)]:
    r = np.zeros((H, W), np.float32)
    cv2.rectangle(r, (x0, 676), (x1, 712), 1.0, -1)
    out += (cv2.GaussianBlur(r, (0, 0), 6) * fade)[..., None] * np.array([20, 24, 95], np.float32) * 0.55
out = Ap[..., None] * carp + (1 - Ap[..., None]) * out
cv2.imwrite(sys.argv[3], np.clip(out, 0, 255).round().astype(np.uint8))
