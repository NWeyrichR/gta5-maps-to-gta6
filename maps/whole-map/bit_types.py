"""bit_types.py [kind]: the models of the visible things of a kind, with the node bit 0x40, count, and the type's running info as words"""
import sys,struct,collections;sys.path.insert(0,'D:/GTAV/tools');K=int(sys.argv[1]) if len(sys.argv)>1 else 1;sys.argv=['x']
import visible as v
G,B=v.G,v.B;raw=G.rd(v.A,0x20*6000);C=collections.defaultdict(list)
for i in range(6000):
    e,f,mm,w,k=struct.unpack_from('<QfIQQ',raw,32*i)
    if not(0x10000<e<1<<47 and k>>33&15==K): continue
    try: x=G.rd(e,0xC0);a=struct.unpack_from('<Q',x,0x20)[0];C[a,k>>43&1].append((f,x[0xBA],x[0x30:0x34].hex(),x[0x94:0x98].hex()))
    except Exception: pass
for (a,on),q in sorted(C.items(),key=lambda z:(-z[0][1],-len(z[1]))):
    t=G.rd(a,0xC0);w=lambda o:'%08x'%struct.unpack_from('<I',t,o)[0]
    print(on,'x%-3d'%len(q),'%5.0f m'%min(x[0] for x in q),' '.join(f'{o:02X}:{w(o)}' for o in (0x18,0x50,0x54,0x58,0x5C,0x80,0x84,0x88,0x98)),'ent',q[0][1:])
