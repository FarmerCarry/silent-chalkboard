"""A room comes folded: its light in single video frames, its shape in two small pictures. This unfolds it for the chalk engine.
usage: python unpack.py <assets/rooms/name> <out dir>"""
import numpy as np, subprocess as sp, sys, os, json
from PIL import Image
def unpack(src, out):
    os.makedirs(out, exist_ok=True); J = json.load(open(f'{src}/room.json'))
    def write(name, a): f = open(f'{out}/{name}.f32', 'wb'); np.array(a.shape, np.int32).tofile(f); a.astype(np.float32).tofile(f); f.close()
    for n, (W, H, top) in J.items():
        r = sp.run(["ffmpeg", '-v', 'error', '-i', f'{src}/{n}.hevc', '-f', 'rawvideo', '-pix_fmt', 'yuv444p12le', '-'], stdout=sp.PIPE, check=True).stdout; y, u, v = np.frombuffer(r, '<u2').reshape(3, H, W).astype(np.float32)/4095
        b = y+(u-.5)*1.8556; q = y+(v-.5)*1.5748; g = (y-.2126*q-.0722*b)/.7152; write(n, np.stack([q, g, b], -1).clip(0, 1)**3*top)
    grey = lambda n: np.asarray(Image.open(f'{src}/{n}.png').convert('L'), np.float32)[..., None]/255
    write('mask', np.repeat(grey('mask'), 3, 2)); write('gobo', grey('gobo')[::-1]**2)      # where the board is; and where direct light falls on it
if __name__ == '__main__': unpack(*sys.argv[1:3])
