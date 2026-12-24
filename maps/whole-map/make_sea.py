"""make_sea.py [lakes] [canals]: the sea round Los Santos -> out/sea.txt for the plugin (holes and quads, as in make_water.py).
Los Santos lies where GTA VI has Leonida, so the game's own sea has holes there. Inside GTA V's own sea box its shape is taken from water.xml; outside there is open sea up to X0..Y1.
Only cells of 512 m that differ from the stock table (out/stock_water.txt, from sea_map.py) are given. lakes: the pieces of out/waterquads.txt as well."""
import re,sys,collections
src=open('D:/GTAV/tools/make_water.py',encoding='utf-8').read();ns={};i=src.index('def corner');j=src.index('out=[\'hole');exec('import re,math\n'+src[i:j],ns);i=src.index('def merge');j=src.index('def size');exec(src[i:j],ns);split,merge=ns['split'],ns['merge']
X0,Y0,X1,Y1=-14336,-11264,7168,9216;Z=0.3;S=512   # borders of cells
W=open('D:/GTAV/out/0_water.xml').read().split('</WaterQuads>')[0];CELL=collections.defaultdict(list);B=[9e9,9e9,-9e9,-9e9];n=0
key=lambda x,y:((int(x)+19456)//S,(int(y)+17408)//S)
for s in re.findall(r'<Item>(.*?)</Item>',W,re.S):
    v=dict(re.findall(r'<(\w+) value="([^"]*)"',s))
    if float(v['z'])>=1: continue
    x0,x1,y0,y1=[float(v[k])+d for k,d in (('minX',2400),('maxX',2400),('minY',150),('maxY',150))];n+=1;B=[min(B[0],x0),min(B[1],y0),max(B[2],x1),max(B[3],y1)]
    for p in split((x0,y0,x1,y1,int(v['Type']))):
        a=[round(k) for k in p[:4]]
        if a[0]>=a[2] or a[1]>=a[3]: continue
        k=m=0.
        if p[4]: k=(a[3]-a[1])/(a[2]-a[0])*(1 if p[4] in(2,4) else -1);m=a[1]-k*a[0] if p[4] in(2,4) else a[3]-k*a[0]
        CELL[key(a[0],a[1])].append('quad %d %d %d %d %d %.6f %.4f %.3f 26 26 26 26 45'%(*a,p[4],k,m,Z))
B=[round(b) for b in B];print('sea quads of GTA V',n,'box',B)
def outside(x,y):   # a cell without GTA V's box
    a,b,c,d=max(x,B[0]),max(y,B[1]),min(x+S,B[2]),min(y+S,B[3])
    if a>=c or b>=d: return [(x,y,x+S,y+S)]
    return [r for r in ((x,y,a,y+S),(c,y,x+S,y+S),(a,y,c,b),(a,d,c,y+S)) if r[0]<r[2] and r[1]<r[3]]
stock=collections.defaultdict(list)
for l in open('D:/GTAV/out/stock_water.txt'): p=l.split();stock[int(p[-1])].append(p)
L=[l.strip() for l in open('D:/GTAV/out/waterquads.txt') if l.startswith('quad')] if 'lakes' in sys.argv else []
if 'canals' in sys.argv: L+=[l.strip() for l in open('D:/GTAV/out/canals.txt') if l.startswith('quad')]
for l in L: p=l.split();CELL[key(p[1],p[2])].append(l)
out=[];cells=same=0
for x in range(X0,X1,S):
    for y in range(Y0,Y1,S):
        k=key(x,y);rows=merge(CELL[k]+['quad %d %d %d %d 0 0.000000 0.0000 %.3f 26 26 26 26 45'%(*r,Z) for r in outside(x,y)]);st=stock[k[0]*68+k[1]]
        full=lambda r:r.split()[1:6]==[str(x),str(y),str(x+S),str(y+S),'0']
        if len(rows)==1 and full(rows[0]) and len(st)==1 and st[0][:6]==[str(x),str(y),str(x+S),str(y+S),'0','0.3']: same+=1;continue
        cells+=1;out+=[f'hole {x} {y} {x+S} {y+S}']+rows
q=[r for r in out if r[0]=='q'];c=collections.Counter(key(r.split()[1],r.split()[2]) for r in q)
open('D:/GTAV/out/sea.txt','w',newline='\n').write('\n'.join(out)+'\n');print('cells changed',cells,'as before',same,'pieces',len(q),'most in a cell',max(c.values()),'stock pieces they replace',sum(len(stock[a*68+b]) for a in range((X0+19456)//S,(X1+19456)//S) for b in range((Y0+17408)//S,(Y1+17408)//S)))
