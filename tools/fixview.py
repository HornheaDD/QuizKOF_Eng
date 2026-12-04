"""Render Neo-Geo fix-layer (S ROM) tiles to a PNG sheet. usage: fixview.py s1.bin out.png [start] [count]"""
import sys
from PIL import Image
def tile(d, n):
    px=[[0]*8 for _ in range(8)]
    b=d[n*32:n*32+32]
    for g,x0 in enumerate((4,6,0,2)):
        for y in range(8):
            v=b[g*8+y]; px[y][x0]=v&15; px[y][x0+1]=v>>4
    return px
def main():
    d=open(sys.argv[1],'rb').read()
    st=int(sys.argv[3],0) if len(sys.argv)>3 else 0
    cnt=int(sys.argv[4],0) if len(sys.argv)>4 else len(d)//32-st
    cols=32; rows=(cnt+cols-1)//cols; sc=2
    im=Image.new('RGB',(cols*9*sc,rows*9*sc),(60,0,60))
    pal=[(0,0,0)]+[(int(255*i/15),)*3 for i in range(1,16)]
    for i in range(cnt):
        t=tile(d,st+i); ox=(i%cols)*9; oy=(i//cols)*9
        for y in range(8):
            for x in range(8):
                c=pal[t[y][x]]
                for a in range(sc):
                    for b in range(sc): im.putpixel(((ox+x)*sc+a,(oy+y)*sc+b),c)
    im.save(sys.argv[2])
main()
