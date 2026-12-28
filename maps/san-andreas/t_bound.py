"""t_bound.py <stored.rsc>: the children of a collision file: kind, box, type words, triangles"""
from whole import *
def inside(p):
    return b"".join(vi_body.unstored(vi_body.read(p)))
def show(b,n=60):
    u=lambda f,a: struct.unpack_from('<'+f,b,a); ptr=lambda a:(lambda q:q-0x50000000 if q else None)(u('Q',a)[0])
    print('size',len(b),'kind',b[0x10]);print(' '.join('%02x'%x for x in b[:0xC0]))
    kids,tw,c=ptr(0x70),ptr(0x88),u('H',0x98)[0];print('children',c)
    o=[]
    for i in range(c):
        k=ptr(kids+8*i);bx=u('4f',k+0x30)+u('4f',k+0x40);o.append((k,bx));
        if i<n: print(i,'kind',b[k+0x10],'box',[round(v,1) for v in u('3f',k+0x20)+u('3f',k+0x30)+u('3f',k+0x40)+u('3f',k+0x50)],'type',['%x'%x for x in u('QQ',tw+16*i)])
    return kids,o
if __name__=='__main__': show(inside(sys.argv[1]))
