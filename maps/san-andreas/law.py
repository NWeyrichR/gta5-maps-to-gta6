"""law.py : whose land it is. GTA VI sends police only where a script area with a part of class 9F84D0AE (kind 0x67) lies: the part holds the force's
people (+8, a list of poppedprofiles), its dispatch rules (+0xC), and its hospitals (0) and stations (1). VI has 26 such areas, none over San Andreas.
Four forces, in boxes that do not overlap. The parts are VI's own, only the places are San Andreas'. Used by scenery.py; alone it only checks."""
import struct,sys
from v2vi import regions,spawner
from v2vi.names import joaat
PART,PLACES,POINT=0x9F84D0AE,0x5DFC4EA0,0xDA510FBC
MOVE=(1800.,5600.,.3);SHP='D:/SADLC/work/life/shp/'
CITY,LAND=SHP+'hash_7beb5ca4a7d0ef2c',SHP+'hash_e1f889ffc42fb73b'
E=4600.                                                                                       # so far out to sea
# force: (VI's file, its area with the part), boxes (x0,y0,x1,y1) in San Andreas' numbers, hospitals, stations
FORCES={'ls':(CITY,0x53D45990,[(44,-E,E,-768)],[(1178,-1323,14.1),(2027,-1420,17)],[(1552,-1675,16.2)]),
 'sf':(CITY,0x57F0D646,[(-E,-1115.6,-1213.9,1659.7)],[(-2655,635,14.4)],[(-1605.5,715,12.9)]),
 'lv':(CITY,0x73D3DF94,[(869.5,596.3,E,E)],[(1607,1820,10.8)],[(2287,2425,10.8)]),
 'county':(LAND,0x3241908D,[(-E,-E,44,-1115.6),(-1213.9,-1115.6,44,-768),(-1213.9,-768,E,596.3),(-1213.9,596.3,869.5,E),(-E,1659.7,-1213.9,E)],
  [(1241,331,19.6),(-320,1055,19.7),(-1514,2525,55.8),(-2200,-2311,30.6)],[(631,-571,16.3),(-217,985,19.5),(-1390,2640,55.9),(-2161,-2384,30.6)])}
u=lambda b,o,f='<I': struct.unpack_from(f,b,o)[0]
def part(file,number):
    d=regions.parse(open(file,'rb').read());B=d.blocks;at=lambda p:(B[(p&0xFFFFF)-1],p>>20);x=next(b for k,b in B if k==regions.NODE)
    e=next(x[i:i+0xE0] for i in range(0,len(x),0xE0) if u(x,i+0x14)==number);(_,l),o=at(u(e,0x28,'<Q'))
    for j in range(u(e,0x24)):
        (k,b),a=at(u(l,o+8*j,'<Q'))
        if k==PART: return b[a:a+0x68]
    raise SystemExit('no such part')
def law(owner):
    """(bytes of the shape file, [(name, middle, half size)])"""
    d=regions.parse(open(CITY,'rb').read());box=regions.parse(open('D:/SADLC/work/vi/vi-traffic.bin','rb').read())
    C=spawner.classes(d);T=spawner.classes(box);assert C[regions.NODE]==T[regions.NODE] and regions.BOX not in C
    old=list(C);C[regions.BOX]=T[regions.BOX]
    if old==sorted(old): C={k:C[k] for k in sorted(C)}
    d.schema=b''.join(r for r,_ in C.values())+b''.join(m for _,m in C.values());d.counts=(len(C),d.counts[1])
    root=next(x for k,x in d.blocks if k==regions.SHAPES);K=[regions.BOX,regions.NODE,regions.REFERENCES,PART,PLACES,POINT,regions.SHAPES];b={k:b'' for k in K};num={k:i+1 for i,k in enumerate(K)};ref=lambda k: len(b[k])<<20|num[k];out=[]
    for f,(file,number,boxes,*places) in FORCES.items():
        for nr,(x0,y0,x1,y1) in enumerate(boxes):                                                # each box has its own copy of the part: the game writes into it
          p=bytearray(part(file,number));struct.pack_into('<QII',p,0x20,0,0,0);struct.pack_into('<IIQ',p,0x58,2,2,ref(PLACES));rows=[]
          for t,P in enumerate(places):
            rows.append(struct.pack('<QIIQ',t,len(P),len(P),ref(POINT)))
            for i,q in enumerate(P): x,y,z=(a+c for a,c in zip(q,MOVE));b[POINT]+=struct.pack('<I12x4f16x',joaat('%s_%s_%d_%d_%d'%(owner,f,nr,t,i)),x,y,z,x)
          b[PLACES]+=b''.join(rows);one=ref(PART);b[PART]+=bytes(p)
          n='law_%s_%d'%(f,nr);mid=[(x0+x1)/2+MOVE[0],(y0+y1)/2+MOVE[1],700.];half=[(x1-x0)/2,(y1-y0)/2,900.]
          b[regions.NODE]+=struct.pack('<16xIIQIIQ',joaat(owner+'/'+n),regions._id(owner,n),ref(regions.BOX),1,1,ref(regions.REFERENCES)).ljust(0xE0,b'\0')
          b[regions.BOX]+=struct.pack('<16x4f4f',*mid,mid[0],*half,half[0]);b[regions.REFERENCES]+=struct.pack('<Q',one);out.append((n,mid,half))
    b[regions.SHAPES]=root[:0x10]+struct.pack('<IIQ',len(out),len(out),num[regions.NODE])+root[0x20:0x20+len(root)-0x20]
    d.blocks=[[k,b[k]] for k in K];d.root=num[regions.SHAPES];return regions.build(d),out
if __name__=='__main__':
    b,o=law('sa_americas');d=regions.parse(b);print(len(b),[(('%08X'%k),len(x)) for k,x in d.blocks],d.counts,'sorted classes',list(spawner.classes(d))==sorted(spawner.classes(d)));print(*o,sep='\n');print('%08X'%regions._id('sa_americas','law_ls_0'))
    r=regions.parse(open(CITY,'rb').read());p=next(x for k,x in r.blocks if k==POINT);print(p[:0x60].hex(' ',4));s=next(x for k,x in r.blocks if k==regions.SHAPES);print(s.hex(' ',4))
