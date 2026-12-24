"""check_roads.py roads.bin: every id in the file has to exist, every road has to end at a junction (flag 0x100), every link has to have its way back. The game does not check: an end that is no junction closes it (0x35EE372)."""
import struct,sys,collections
def check(f):
    d=open(f,'rb').read();n=struct.unpack_from('<I',d)[0];o=4;N={};L={};bad=collections.Counter();ex={}
    for _ in range(n):
        r,a,b=struct.unpack_from('<3I',d,o);o+=12
        for i in range(a): q=d[o+i*0x34:o+i*0x34+0x34];N[r,i]=(struct.unpack_from('<3fI',q),struct.unpack_from('<6H',q,0x14),struct.unpack_from('<H',q,0x26)[0],q[0x2C])
        o+=a*0x34;L[r]=[struct.unpack_from('<4H',d,o+i*32) for i in range(b)];o+=b*32
    def no(w,*x): bad[w]+=1;ex.setdefault(w,x)
    W={(l[0:2],l[2:4]) for v in L.values() for l in v}
    for k,(p,ids,first,cnt) in N.items():
        if ids[:2]!=k: no('own id',k,ids)
        for e in (ids[2:4],ids[4:6]):
            if e not in N: no('end missing',k,e)
            elif not N[e][0][3]&0x100: no('end is no junction',k,p[:3],e)
        if cnt==0: no('no link',k,p[:3])
        if first+cnt>len(L[k[0]]): no('links past the end',k)
        for l in L[k[0]][first:first+cnt]:
            if l[:2]!=k: no('link of another',k,l)
            if l[2:4] not in N: no('link to nothing',k,l)
            elif (l[2:4],l[:2]) not in W: no('no way back',k,l)
    print(f,n,'regions',len(N),'nodes; faults',dict(bad),ex);return not bad
if __name__=='__main__': sys.exit(not all([check(f) for f in sys.argv[1:]]))
