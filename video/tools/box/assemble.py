"""Join the Box clips we have so far into one preview video, without sound.

usage: python3 tools/box/assemble.py OUT.mp4

Shot 1 (the take on the bays: the truck stops at about 4.75 s) dips to black
into shot 2 from 5.2 s (0.8 s; a cross-dissolve would double the truck and
the Box). Shot 2 dissolves into
shot 3 (0.5 s): the old shots 1 and 2 still show the old parking lines, shot 3
the three bays; once shots 1 and 2 are redone on the bays, shot 2 ends on
shot 3's first frame and the two join with a plain cut. A short fade in at the
start and out at the end. Audio is dropped (shot 1's take carries a generated
soundtrack, the others none). 1920x1080, 24 fps, H.264.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.path.normpath(os.path.join(HERE, '..', '..', 'box', 'clips'))
OUT = sys.argv[1]

S1_LEN, DIP, DISSOLVE = 6.0, 0.8, 0.5
SHOT = 6.0
off1 = S1_LEN - DIP                      # shot 2 starts under the dip
len12 = S1_LEN + SHOT - DIP
off2 = len12 - DISSOLVE
total = len12 + SHOT - DISSOLVE

graph = (
    f"[0:v]trim=0:{S1_LEN},setpts=PTS-STARTPTS,fps=24,format=yuv420p[a];"
    f"[1:v]setpts=PTS-STARTPTS,fps=24,format=yuv420p[b];"
    f"[2:v]setpts=PTS-STARTPTS,fps=24,format=yuv420p[c];"
    f"[a][b]xfade=transition=fadeblack:duration={DIP}:offset={off1:.3f}[ab];"
    f"[ab][c]xfade=transition=fade:duration={DISSOLVE}:offset={off2:.3f},"
    f"fade=t=in:st=0:d=0.4,fade=t=out:st={total - 0.6:.3f}:d=0.6[v]"
)
cmd = ['ffmpeg', '-y', '-v', 'error']
for n in ('BOX-shot1.mp4', 'BOX-shot2.mp4', 'BOX-shot3.mp4'):
    cmd += ['-i', os.path.join(CLIPS, n)]
cmd += ['-filter_complex', graph, '-map', '[v]', '-an',
        '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart', OUT]
subprocess.run(cmd, check=True)
print(f'{OUT}: {total:.1f} s')
