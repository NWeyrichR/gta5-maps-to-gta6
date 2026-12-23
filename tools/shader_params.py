"""shader_params.py tile.zdr [shader]: the parameters of one shader record (hash, name if known, bytes) and its textures."""
import sys,struct,re,glob,itertools;sys.path.insert(0,'D:/SANDY/tools')
import decode_tile as d
def joaat(t):
    h=0
    for c in t.lower().encode(): h=(h+c)&0xffffffff;h=(h+(h<<10))&0xffffffff;h^=h>>6
    h=(h+(h<<3))&0xffffffff;h^=h>>11;return (h+(h<<15))&0xffffffff
W=set()
a="specular spec roughness smoothness gloss glossiness metallic metalness metal reflect reflection reflectivity reflective fresnel wetness wet bump bumpiness normal diffuse detail tint alpha emissive emissivemultiplier ao occlusion cavity porosity dirt dust sheen clearcoat anisotropy parallax subsurface translucency hardalphablend usetessellation f0 basecolor base albedo colour color globalanimuv0 globalanimuv1 material layer".split()
b=["","mult","multiplier","intensity","intensitymult","intensitymultiplier","falloff","falloffmult","fresnel","scale","bias","min","max","power","value","factor","strength","tex","texture","map","mask","colour","color","amount","offset","scalebias","range","level","settings","params","blend","exponent","wetmult"]
for x in a:
    for y in b:
        for p in ("","g_","mat","material","layer1","layer2","layer0"):
            for s in ("","0","1","2","_layer0","_layer1","a","b"): W|={p+x+y+s,p+x+"_"+y+s,p+y+x+s}
for f in glob.glob('D:/SANDY/extract/hd?/mesh*.txt')[:0]: pass
N={joaat(w):w for w in sorted(W,key=len,reverse=True)}
for n in ("diffusetex","diffusetex2","speculartex","tintpalettetex","bumptex","normaltex","detailtex"): N[joaat(n)]=n
f=sys.argv[1];k=int(sys.argv[2]) if len(sys.argv)>2 else 0
s,g=d.load(f);Q=lambda o:struct.unpack_from('<Q',s,o)[0];P=lambda o:Q(o)&0xFFFFFFF;I=lambda o:struct.unpack_from('<I',s,o)[0]
sg=P(0x10);r=P(P(sg+0x10)+8*k)
print('record',[hex(I(r+4*i)) for i in range(16)])
for o in (0x08,0x10,0x18,0x20,0x28,0x30):
    p=Q(r+o)
    if p>>28==5: print(hex(o),'->',hex(P(r+o)),[f'{I(P(r+o)+4*i):08x}'+(':'+N[I(P(r+o)+4*i)] if I(P(r+o)+4*i) in N else '') for i in range(72 if o==0x20 else 24)])
