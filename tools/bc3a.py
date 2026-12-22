import struct
def alphas(d,w,h):
    out=[bytearray(w) for _ in range(h)]; o=0
    for by in range(0,h,4):
        for bx in range(0,w,4):
            a0,a1=d[o],d[o+1]; ix=int.from_bytes(d[o+2:o+8],'little'); o+=16
            t=[a0,a1]+([((7-i)*a0+i*a1)//7 for i in range(1,7)] if a0>a1 else [((5-i)*a0+i*a1)//5 for i in range(1,5)]+[0,255])
            for k in range(16):
                y,x=by+k//4,bx+k%4
                if y<h and x<w: out[y][x]=t[ix>>(3*k)&7]
    return out
