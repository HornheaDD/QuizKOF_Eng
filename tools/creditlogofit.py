"""Offline: cut the HornHeaDD lettering out of images/DDlogo.jpeg and make font/credit_logo.png for creditlogo.py.

The lettering has a dark outline and 3D edge all round, so the background is found by filling from the image border
through everything that isn't dark (the dark pixels thickened by 5 px first, to close small gaps in the outline).
The city skyline at the bottom is cut off below a line just under the word's lowest edge. What is left is scaled to
WxH, reduced to 15 colours and saved as an indexed PNG (index 0 = transparent).
usage: creditlogofit.py [source.jpg]
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'images', 'DDlogo.jpeg')
OUT = os.path.join(ROOT, 'font', 'credit_logo.png')
W, H = 224, 80                    # canvas: 14 x 5 sprite tiles
INK_W = 222                       # logo width on the canvas
DARK = 70                         # max(R,G,B) below this = outline / 3D edge
CUT = ((160, 452), (1370, 318))   # line under the word (source pixels): the skyline is below it
LEFT = 155                        # bits of skyline left of the H


def main(src=SRC):
    im = np.asarray(Image.open(src).convert('RGB')).astype(float)
    h, w = im.shape[:2]
    dark = im.max(axis=2) < DARK
    yy, xx = np.mgrid[0:h, 0:w]
    (ax, ay), (bx, by) = CUT
    below = yy > ay + (xx - ax) * (by - ay) / (bx - ax)
    wall = nd.binary_dilation(dark & ~below, iterations=5)
    lab, _ = nd.label(~wall)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(border))
    for _ in range(5):                                      # give back the dilation where it isn't outline
        bg |= nd.binary_dilation(bg) & ~dark
    mask = ~bg & ~below
    mask[:, :LEFT] = False
    lab, n = nd.label(mask)
    mask = lab == 1 + int(np.argmax(nd.sum(mask, lab, range(1, n + 1))))
    mask = nd.binary_fill_holes(mask)                       # the counters are dark 3D edge in the art: keep them
    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    th = int(round((y1 - y0) * INK_W / (x1 - x0)))
    assert th <= H, th
    a = mask[y0:y1, x0:x1].astype(float)
    rs = lambda arr: np.asarray(Image.fromarray(arr.astype(np.float32), mode='F').resize((INK_W, th), Image.LANCZOS))
    A = rs(a * 255) / 255
    C = np.stack([rs(im[y0:y1, x0:x1, i] * a) for i in range(3)], -1)
    op = A >= 0.45
    C = np.where(op[..., None], C / np.maximum(A, 1e-3)[..., None], 0).clip(0, 255)
    q = Image.fromarray(C.astype(np.uint8)).quantize(colors=15, method=Image.Quantize.MEDIANCUT,
                                                     dither=Image.Dither.NONE)
    idx = np.asarray(q).astype(np.uint8) + 1
    idx[~op] = 0
    canvas = np.zeros((H, W), np.uint8)
    ox, oy = (W - INK_W) // 2, (H - th) // 2
    canvas[oy:oy + th, ox:ox + INK_W] = idx
    out = Image.fromarray(canvas, mode='P')
    out.putpalette([0, 0, 0] + q.getpalette()[:45])
    out.save(OUT)
    print(OUT, W, H)


if __name__ == '__main__':
    main(*sys.argv[1:])
