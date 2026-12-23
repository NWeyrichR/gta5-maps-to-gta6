"""frag_show.py file.res ...: what a fragment is made of: bones, physics groups (tree), colliders (mass, bound), drawables, shaders"""
import sys,struct,re
def j(s):
    h=0
    for c in s.lower().encode(): h=(h+c)&0xffffffff;h=(h+(h<<10))&0xffffffff;h^=h>>6
    h=(h+(h<<3))&0xffffffff;h^=h>>11;return (h+(h<<15))&0xffffffff
N={j(n.decode()):n.decode() for n in set(re.findall(rb'[a-z][a-z0-9_]{3,60}',open('D:/SANDY/out/common/0064e000.txt','rb').read()))}
for f in sys.argv[1:]:
    s=open(f,'rb').read();q=lambda o:struct.unpack_from('<Q',s,o)[0];ok=lambda o:q(o)>>28==5;p=lambda o:q(o)&0xFFFFFFF;h=lambda o:struct.unpack_from('<H',s,o)[0];F=lambda o,n:[round(x,3) for x in struct.unpack_from(f'<{n}f',s,o)]
    text=lambda o:s[o:s.index(b'\0',o)].decode('latin1')
    print('==',f.replace('\\','/').split('/')[-1],len(s));print('root',s[:0x80].hex(' ',8))
    ng,nc=h(0x34),h(0x36);G,C=p(0x20),p(0x28);d=p(0x18);print('groups',ng,'colliders',nc,'drawable',hex(d),'root ptrs',{hex(o):hex(p(o)) for o in range(0,0x100,8) if ok(o)})
    for i in range(min(ng,40)):
        g=G+0x70*i;print('  group',i,'bones',h(g+0x10),h(g+0x12),'first child',h(g+0x14),'parent',h(g+0x16),'kids',h(g+0x18),'colliders',h(g+0x1a),h(g+0x1c),s[g+0x20:g+0x70].hex(' ',4))
    for i in range(min(nc,40)):
        c=C+0x50*i;b=p(c+0x30);print('  collider',i,'at',F(c+0x10,3),'mass',F(c+0x2c,1),'bound type',s[b+0x10],'max',F(b+0x20,3),'min',F(b+0x30,3),'group',h(c+0x48))
    sk=p(d+0x88) if ok(d+0x88) else 0;print('drawable',s[d:d+0x120].hex(' ',8)); 
    bones=[(o,text(p(o+0x30))) for o in range(0,len(s)-0x50,16) if ok(o+0x30) and p(o+0x30)<len(s) and s[p(o+0x30)]>32 and abs(sum(x*x for x in struct.unpack_from('<4f',s,o))-1)<1e-3 and h(o+0x42) in(3,7) and s[o+0x4c:o+0x50]==b'\0'*4]
    print('bones',[(n,h(o+0x48),'parent',h(o+0x46),F(o+0x10,3),hex(h(o+0x40))) for o,n in bones][:40])
    sg=p(d+0x10);print('shaders',[N.get(struct.unpack_from('<I',s,p(p(sg+0x10)+8*i))[0]) for i in range(h(sg+0x18))])
    for L in range(4):
        if ok(d+0x50+8*L):
            l=p(d+0x50+8*L);nm=h(l+8);print('  lod',L,'models',nm,[(h(p(p(l)+8*k)+0x10),hex(s[p(p(l)+8*k)+0x2c]) ) for k in range(nm)])
