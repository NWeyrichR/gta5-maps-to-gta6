"""lake_bed.py part parts: depth of the land under water in the finished tiles (every 3rd vertex of the full version), south of the ramp -> out/bed_<part>.txt "x y z". GTA VI coordinates."""
import sys,glob,os,re,struct
sys.path.insert(0,'D:/SANDY/tools')
import decode_tile as d, area
k,n=int(sys.argv[1]),int(sys.argv[2]);B=area.bases();bad=0;seen=0
F=sorted(f for f in glob.glob('D:/SANDY/out/ny/tiles/vc2vi_ss_*.zdr') if 3000<9450-200*int(re.search(r'_m(\d+)',f)[1])<5400)[k::n]
out=open(f'D:/SANDY/out/bed_{k}.txt','w')
for f in F:
    m=re.search(r'ss_(\d+)_m(\d+)',f);t=(int(m[1]),-int(m[2]));org=(-700+200*t[0],9450+200*t[1],73+B.get(t,0))
    try:
        s,g=d.load(f);Q=lambda o:struct.unpack_from('<Q',s,o)[0];P=lambda o:Q(o)&0xFFFFFFF
        e=P(0x50)
        for mi in range(struct.unpack_from('<H',s,e+8)[0]):
            md=P(P(e)+8*mi)
            for gi in range(struct.unpack_from('<H',s,md+0x10)[0]):
                geo=P(P(md+8)+8*gi);vb=P(geo+0x68);ib=P(P(P(geo+0x40))+0x18)
                nm,_,nt,_,nr,_=struct.unpack_from('<6H',g,ib);r0=ib+12+16*nm+4*nt
                if not nr: continue
                c=max(struct.unpack_from(f'<{nr}H',g,r0))+1
                a=struct.unpack_from('<I',g,vb+0x6C)[0];mn=struct.unpack_from('<3f',g,vb+0x60);st=struct.unpack_from('<3f',g,vb+0x70);po=(struct.unpack_from('<I',g,vb)[0]>>8)*2
                od=(a,(a+1)%3,(a+2)%3)
                for q in struct.unpack_from(f'<{c}Q',g,vb+po)[::3]:
                    v=((q>>8)&0xFFFFFF,(q&0xFF)|((q>>32)&0xFFFF)<<8,q>>48);p=[0]*3
                    for j in range(3): p[od[j]]=mn[od[j]]+v[j]*st[od[j]]
                    seen+=1
                    if p[2]+org[2]<0: out.write('%.0f %.0f %.1f\n'%tuple(p[i]+org[i] for i in range(3)))
    except Exception as x: bad+=1;print(os.path.basename(f),repr(x))
print(k,len(F),'files',seen,'points',bad,'unreadable')
