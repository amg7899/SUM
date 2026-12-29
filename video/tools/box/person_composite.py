"""Put the driver from a Nano Banana edit back onto the exact frame it was made on.

As with the car (car_composite.py): Nano Banana redraws the whole picture, so
only what the edit changed is taken over and everything else stays the exact
frame, which is also shot 4's start frame. The difference (more than 14
levels after a 1 px blur, within the mask grown by GROW px, as the edit drew
part of the cable outside the mask, down the Box's front to its foot) falls
into pieces; the two large ones are the driver (with the connector in the
flap, his contact shadow and the cable hanging from his left hand) and the
cable from the left charger (with the old loop gone and the holder emptied).
The small ones (MIN px or fewer) are the edit redrawing what should not
change: the distant lights, the hills above his head, the charger's yellow
strip, the spokes of the car's front wheel, the bay's car symbol; they stay
as in the frame, so nothing but the driver and the cable moves in the clip.
The kept pieces are filled, grown 2 px and feathered 0.8 px; the matte fades
out 4 px inside the grown mask.

usage: python3 person_composite.py BASE.png EDIT.(png|webp) MASK.png OUT.png [GROW=30] [MIN=1000]
"""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, binary_erosion, binary_fill_holes, find_objects, gaussian_filter, label

BASE, EDIT, MASK, OUT = sys.argv[1:5]
GROW = int(sys.argv[5]) if len(sys.argv) > 5 else 30
MIN = int(sys.argv[6]) if len(sys.argv) > 6 else 1000
base = np.asarray(Image.open(BASE).convert('RGB')).astype(np.float64)
H, W, _ = base.shape
ed = Image.open(EDIT).convert('RGB')
if ed.size != (W, H):
    ed = ed.resize((W, H), Image.LANCZOS)
edit = np.asarray(ed).astype(np.float64)
mask = np.asarray(Image.open(MASK).convert('L').resize((W, H), Image.NEAREST)) > 127
roi = binary_dilation(mask, iterations=GROW)

d = gaussian_filter(np.abs(edit - base).mean(2), 1.0)
lab, n = label((d > 14) & roi)
touch = np.unique(lab[mask & (lab > 0)])
sizes = np.bincount(lab.ravel(), minlength=n + 1)
objs = find_objects(lab)
keep = [i for i in touch if sizes[i] > MIN]
for i in touch:
    sl = objs[i - 1]
    print(f'piece {sizes[i]:5d} px  x {sl[1].start}-{sl[1].stop - 1}  y {sl[0].start}-{sl[0].stop - 1}  '
          f'{"kept" if i in keep else "left as in the frame"}')
core = binary_fill_holes(np.isin(lab, keep))
core = binary_dilation(core, iterations=2) & roi
alpha = gaussian_filter(core.astype(np.float64), 0.8)
inner = gaussian_filter(binary_erosion(roi, iterations=4).astype(np.float64), 1.5)
alpha = np.clip(alpha, 0, 1) * inner
out = edit * alpha[..., None] + base * (1 - alpha[..., None])
Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(OUT)
print(f'matte covers {int((alpha > 0.5).sum())} px')
