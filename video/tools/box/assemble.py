"""Join the Box clips we have so far into one preview video, without sound.

usage: python3 tools/box/assemble.py OUT.mp4 [SHOTS]

SHOTS (default 3): join only the first 2 while shot 3 is being redone.

Shot 1 -> shot 2, a dip to black (a cross-dissolve would double the truck and
the Box): shot 1 (the truck stops by 5.0 s) fades out over 5.2-5.6 s and ends
there, shot 2 starts on black and fades in over its first 0.4 s; across the
black the truck stays where it stopped and only the Box has moved from its
bed to the head of the bays. (xfade's fadeblack, used before, takes the first
clip to black in about 3 frames and the second up in 16: a near cut to black.)
Shot 2 ends on the Box alone at the head of the empty bays and shot 3 starts
on the same view, but Veo renders the asphalt, the hotel and the Box with
other fine detail (about 12 levels), so a plain cut would flicker: shot 3's
first frame is held 0.4 s and shot 2 dissolves into it over that hold, a
dissolve between two still frames of one view; the car enters right after.
Shot 3 was made from shot 2's last frame (softened, see soften_for_veo.py)
and still comes out sharper than shots 1 and 2 (fine-detail energy 24 against
18-19.5): a 0.5 px Gaussian blur on it (gblur, 3 steps) brings it to 18.8, so
the look does not change at the join. A short fade in at the start and out at
the end. Audio is dropped (shot 1's first take carried a generated
soundtrack). 1920x1080, 24 fps, H.264.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.path.normpath(os.path.join(HERE, '..', '..', 'box', 'clips'))
OUT = sys.argv[1]
SHOTS = int(sys.argv[2]) if len(sys.argv) > 2 else 3

S1_OUT, FADE = 5.2, 0.4                   # shot 1 fades out from 5.2 s for 0.4 s
S1_END = S1_OUT + FADE                    # and ends black at 5.6 s
SHOT, HOLD = 6.0, 0.4
len12 = S1_END + SHOT                     # shot 2 follows on black
off2 = len12 - HOLD                       # the dissolve covers shot 3's hold
total = len12 + SHOT if SHOTS == 3 else len12

graph = (
    f"[0:v]trim=0:{S1_END},setpts=PTS-STARTPTS,fps=24,format=yuv420p,"
    f"fade=t=out:st={S1_OUT}:d={FADE}[a];"
    f"[1:v]setpts=PTS-STARTPTS,fps=24,format=yuv420p,fade=t=in:st=0:d={FADE}[b];"
    f"[a][b]concat=n=2:v=1:a=0,settb=1/24[ab];"
)
if SHOTS == 3:
    graph += (
        f"[2:v]setpts=PTS-STARTPTS,fps=24,gblur=sigma=0.5:steps=3,format=yuv420p,"
        f"tpad=start_duration={HOLD}:start_mode=clone[c];"
        f"[ab][c]xfade=transition=fade:duration={HOLD}:offset={off2:.3f},"
    )
else:
    graph += "[ab]"
graph += f"fade=t=in:st=0:d=0.4,fade=t=out:st={total - 0.6:.3f}:d=0.6[v]"
cmd = ['ffmpeg', '-y', '-v', 'error']
for n in ('BOX-shot1.mp4', 'BOX-shot2.mp4', 'BOX-shot3.mp4')[:SHOTS]:
    cmd += ['-i', os.path.join(CLIPS, n)]
cmd += ['-filter_complex', graph, '-map', '[v]', '-an',
        '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart', OUT]
subprocess.run(cmd, check=True)
print(f'{OUT}: {total:.1f} s')
