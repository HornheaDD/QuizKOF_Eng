"""Render Neo-Geo sprite (C ROM) tiles. usage: sprview.py out.png start count [cols]
Tile n uses c1/c2 if n < 32768 else c3/c4."""
import sys, os
from PIL import Image
R=os.path.join(os.path.dirname(__file__),'..','orig')
C=[open(os.path.join(R,f'080-c{i}.bin'),'rb').read() for i in range(1,5)]
NT=len(C[0])//64
def tile(n):
    a,b=(C[0],C[1]) if n<NT else (C[2],C[3]); n%=NT
    px=[[0]*16 for _ in range(16)]
    for q,(x0,y0) in enumerate(((8,0),(8,8),(0,0),(0,8))):
        for y in range(8):
            o=n*64+q*16+y*2
            p0,p1,p2,p3=a[o],a[o+1],b[o],b[o+1]
            for x in range(8):
                px[y0+y][x0+x]=((p0>>x)&1)|(((p1>>x)&1)<<1)|(((p2>>x)&1)<<2)|(((p3>>x)&1)<<3)
    return px
if __name__=='__main__':
    st=int(sys.argv[2],0); cnt=int(sys.argv[3],0); cols=int(sys.argv[4]) if len(sys.argv)>4 else 32
    rows=(cnt+cols-1)//cols
    im=Image.new('RGB',(cols*17,rows*17),(60,0,60))
    for i in range(cnt):
        t=tile(st+i); ox=(i%cols)*17; oy=(i//cols)*17
        for y in range(16):
            for x in range(16):
                v=t[y][x]*17; im.putpixel((ox+x,oy+y),(v,v,v))
    im.save(sys.argv[1])
