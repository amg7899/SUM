"""Join the Box clips we have so far into one preview video, without sound.

usage: python3 tools/box/assemble.py OUT.mp4 [SHOTS]

SHOTS (default 3): join only the first 2 while shot 3 is being redone.

Shot 1 (the truck stops at about 4.75 s) dips to black into shot 2 from 5.2 s
(0.8 s; a cross-dissolve would double the truck and the Box). Shot 2 ends on
the Box alone beside the empty bays and shot 3 starts on the same view, but
Veo renders the asphalt, the hotel and the Box with other fine detail (mean
difference 7.7 levels, 13 on the bays), so a plain cut would flicker: shot 3's
first frame is held 0.4 s and shot 2 dissolves into it over that hold, a
dissolve between two still frames of one view; the car enters right after.
A short fade in at the start and out at the end. Audio is dropped (shot 1's
take carries a generated soundtrack, the others none). 1920x1080, 24 fps,
H.264.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.path.normpath(os.path.join(HERE, '..', '..', 'box', 'clips'))
OUT = sys.argv[1]
SHOTS = int(sys.argv[2]) if len(sys.argv) > 2 else 3

S1_LEN, DIP, HOLD = 6.0, 0.8, 0.4
SHOT = 6.0
off1 = S1_LEN - DIP                      # shot 2 starts under the dip
len12 = S1_LEN + SHOT - DIP
off2 = len12 - HOLD                      # the dissolve covers the hold
total = len12 + SHOT if SHOTS == 3 else len12

graph = (
    f"[0:v]trim=0:{S1_LEN},setpts=PTS-STARTPTS,fps=24,format=yuv420p[a];"
    f"[1:v]setpts=PTS-STARTPTS,fps=24,format=yuv420p[b];"
)
if SHOTS == 3:
    graph += (
        f"[2:v]setpts=PTS-STARTPTS,fps=24,format=yuv420p,"
        f"tpad=start_duration={HOLD}:start_mode=clone[c];"
        f"[a][b]xfade=transition=fadeblack:duration={DIP}:offset={off1:.3f}[ab];"
        f"[ab][c]xfade=transition=fade:duration={HOLD}:offset={off2:.3f},"
    )
else:
    graph += f"[a][b]xfade=transition=fadeblack:duration={DIP}:offset={off1:.3f},"
graph += f"fade=t=in:st=0:d=0.4,fade=t=out:st={total - 0.6:.3f}:d=0.6[v]"
cmd = ['ffmpeg', '-y', '-v', 'error']
for n in ('BOX-shot1.mp4', 'BOX-shot2.mp4', 'BOX-shot3.mp4')[:SHOTS]:
    cmd += ['-i', os.path.join(CLIPS, n)]
cmd += ['-filter_complex', graph, '-map', '[v]', '-an',
        '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart', OUT]
subprocess.run(cmd, check=True)
print(f'{OUT}: {total:.1f} s')
