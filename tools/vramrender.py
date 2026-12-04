"""Rebuild the sprite layer from a VRAM dump (ignoring zoom/palette). usage: vramrender.py vram.bin out.png [--tiles]"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import sprview
from PIL import Image, ImageDraw
v=open(sys.argv[1],'rb').read()
w=[int.from_bytes(v[i:i+2],'big') for i in range(0,len(v),2)]
im=Image.new('RGB',(320,224)); d=ImageDraw.Draw(im)
cache={}
x=y=sz=0
log=[]
for n in range(1,381):
    s3=w[0x8200+n]; s4=w[0x8400+n]
    if s3&0x40:  # sticky
        x=(x+16)&0x1ff
    else:
        y=496-(s3>>7); sz=s3&0x3f; x=s4>>7
    for k in range(min(sz,32)):
        lo=w[n*64+k*2]; at=w[n*64+k*2+1]
        t=lo|((at&0xf0)<<12)
        if t==0: continue
        if t not in cache: cache[t]=sprview.tile(t)
        px=cache[t]; hf=at&1; vf=at&2
        sx=x if x<0x1f0 else x-0x200; sy=((y+k*16)&0x1ff); sy=sy if sy<0x1f0 else sy-0x200; sy-=16
        log.append((n,k,sx,sy,t,at>>8))
        for yy in range(16):
            for xx in range(16):
                c=px[15-yy if vf else yy][15-xx if hf else xx]
                if c and 0<=sx+xx<320 and 0<=sy+yy<224: im.putpixel((sx+xx,sy+yy),(c*17,c*17,c*17))
im.save(sys.argv[2])
if '--tiles' in sys.argv:
    for e in log: print(*[hex(a) if i==4 else a for i,a in enumerate(e)])
