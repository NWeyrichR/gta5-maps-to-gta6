"""shine.py <person> [test]: how each part of a person of San Andreas throws back the light -> work/ped/<person>_ma.png, _mb.png
GTA VI keeps it in two pictures beside the colour. _ma: red metal, green how matt, blue the soft edge of cloth, alpha the shade in folds. _mb: which fine weave lies on it (two
numbers that go together; the pairs below are those the game's own clothes have) and 128. A person's record names both by one key, <body>_m, in the list of textures ('materials')."""
import sys,os,numpy as np
from PIL import Image,ImageFilter
from ped import *
#            metal matt cloth   weave
KINDS=dict(cotton=(0,243,178, 66,57),denim=(4,241,175,131,89),leather=(0,120,0,16,180),polished=(0,85,0,16,180),metal=(255,120,0,0,53),skin=(0,140,0,0,53),hair=(0,175,60,0,53),rubber=(0,190,0,0,53),wet=(0,35,0,0,53),black=(0,243,0,0,53))
TEST=dict(cotton=(255,60,0,0,53),denim=(0,20,0,0,53),skin=(0,250,0,0,53),hair=(0,20,0,0,53))
def cj_parts(rgb):
    """which kind each point of CJ's picture is (512 x 512: body, face, jeans, shoes)"""
    from dff import txd
    import mesh
    g=Img(G+'models/player.img');vest=np.array(Image.fromarray(mesh.pixels(txd(g.get('vest.txd'))['vest'])).convert('RGBA').resize((256,256)))[...,3]>127
    L=rgb.astype(float)@[.3,.59,.11];soft=np.array(Image.fromarray(L.astype('u1')).filter(ImageFilter.GaussianBlur(3)),float);k=np.full((512,512),'skin',object);y,x=np.mgrid[:512,:512]
    k[:256,:256][vest]='cotton'
    k[(x>=256)&(y<256)&(soft<48)&(y<190)]='hair'
    box=lambda a,b,c,d: (x>=a)&(x<c)&(y>=b)&(y<d)
    k[box(302,200,345,232)]='wet';k[box(310,236,382,256)]='wet'
    k[box(0,256,256,512)]='denim';k[box(0,256,256,265)]='cotton';k[box(0,265,256,279)]='leather';k[box(218,264,240,279)&(L>65)]='metal'
    k[box(256,256,512,512)]='polished';k[box(256,256,324,352)]='cotton'
    k[box(324,256,512,382)&(rgb[...,0]>rgb[...,2].astype(int)+14)]='rubber';k[box(256,480,512,512)]='rubber'
    return k
def blur(v,r):
    n=int(3*r)+1;w=np.exp(-.5*(np.arange(-n,n+1)/r)**2);w/=w.sum()
    for e in(0,1): v=np.apply_along_axis(lambda q: np.convolve(np.pad(q,n,'edge'),w,'valid'),e,v)
    return v
def parts(name,rgb):
    """which kind each point of a person's one picture is. The picture does not say, but the body does: each triangle hangs on bones, so its place in the picture is head, hand, foot, leg ...;
    within these the colour of the skin (hands and the front of the face) tells bare from dressed"""
    from PIL import ImageDraw
    import pedbody
    r=fit(name,None,pedbody.PICS.get(name,name));H,Wd=rgb.shape[:2];P,T,uv=np.array(r['pos']),np.array(r['tri']),np.array(r['uv'],float)
    dom=np.array(r['bones'],object)[r['J'][np.arange(len(r['J'])),r['w'].argmax(1)]];tail=lambda b: b[2:] if b[1:2]==' ' else b
    where=lambda b: 'head' if b in('Head','Jaw','L Brow','R Brow') else 'hand' if tail(b) in('Hand','Finger','Finger01') else 'arm' if tail(b) in('ForeArm','UpperArm') else 'foot' if tail(b) in('Foot','Toe0') else 'leg' if tail(b) in('Thigh','Calf') else 'neck' if b=='Neck' else 'hip' if b=='Pelvis' else 'torso'
    at=np.array([where(b) for b in dom],object);y=P[:,1];ankle,toe=[np.array([tail(b)==n for b in dom]) for n in('Foot','Toe0')];sign=np.sign(np.median(y[toe])-np.median(y[ankle])) if toe.any() and ankle.any() else np.sign(np.median(y[at=='foot'])-np.median(y[at=='leg']))
    top=P[at=='head',2];mid=(top.min()+top.max())/2;yh=y[at=='head'].mean();O=['torso','hip','arm','leg','neck','foot','hand','head','face'];m=Image.new('L',(Wd,H),255);d=ImageDraw.Draw(m)
    tri=[]
    for t in T:
        c=[at[i] for i in t];n=max(set(c),key=c.count)
        if n=='head' and P[t,2].mean()<mid+.03 and (y[t].mean()-yh)*sign>.03: n='face'
        tri.append(n)
    for n in O:
        for t,q in zip(T,tri):
            if q==n: d.polygon([(float(u*Wd),float(v*H)) for u,v in uv[t]-np.floor(uv[t].mean(0))],fill=O.index(n),outline=O.index(n))
    m=np.array(m)
    for _ in range(6):                                                              # a little over the edges, for the smaller sizes of the picture
        for e,s in((0,1),(0,-1),(1,1),(1,-1)): q=np.roll(m,s,e);m=np.where(m==255,q,m)
    c=rgb.astype(float);L=c@[.3,.59,.11];is_=lambda *n: np.isin(m,[O.index(q) for q in n]);med=lambda b: np.median(c[b],0) if b.sum()>40 else None
    skin,hand=med(is_('face')&(L>35)),med(is_('hand')&(L>25));skin=hand if skin is None else skin
    def near(s,wide=1.):                                                             # the same tone, lighter or darker
        l=float(s@[.3,.59,.11]);t=c/np.maximum(c.sum(-1,keepdims=True),30);u=s/max(s.sum(),30);return (np.abs(t-u).max(-1)<.055*wide)&(L>l*.42)&(L<l*1.9)
    bare=near(skin) if skin is not None else np.zeros(L.shape,bool);smooth=(blur(bare.astype(float),2+3*(name in TROOPS)))>.5+.3*(name in TROOPS)
    k=np.full(L.shape,'cotton',object);blue=(c[...,2]>c[...,0]*1.12)&(c[...,2]>c[...,1]*.98)
    k[is_('arm','torso','leg','hip')&smooth]='skin';k[is_('neck')&(smooth|(L<40))]='skin'
    k[is_('hand')]='skin' if hand is None or skin is None or np.abs(hand/max(hand.sum(),30)-skin/max(skin.sum(),30)).max()<.07 and hand.sum()>skin.sum()*.4 else 'leather'
    legs=is_('leg','hip')&~smooth
    if legs.any() and (blue&legs).sum()>legs.sum()*.45 and np.median(L[legs])>38: k[legs]='denim'
    k[is_('face','head')]='skin';k[is_('head')&~smooth]='hair';lum=blur(L,2);k[is_('face')&(lum<(float(skin@[.3,.59,.11])*.45 if skin is not None else 30))]='hair'
    feet=is_('foot')&~smooth;k[feet]='leather' if np.median(L[feet])<110 else 'rubber'
    if feet.any() and np.median(L[feet])<45: k[feet]='polished'
    k[is_('hip')&~smooth&(lum<26)]='leather'                                           # belts, holsters
    if name in HELMET: k[is_('head','face')&~smooth]='rubber'
    return k
HELMET='swat','lapdm1','army';TROOPS='army','swat'
def pictures(name,test=False):
    rgb=np.array(Image.open(W+name+'.png').convert('RGB'));k=cj_parts(rgb) if name=='cj' else parts(name,rgb);a=np.zeros(rgb.shape[:2]+(4,),'u1');b=np.zeros(rgb.shape,'u1');b[...,2]=128;L=rgb.astype(float)@[.3,.59,.11]
    near=np.array(Image.fromarray(L.astype('u1')).filter(ImageFilter.GaussianBlur(8)),float);fold=np.clip(1+(L-near)/np.maximum(near,24)*.8,.55,1)*255   # what is darker than its surroundings is a fold
    use=dict(KINDS,**(TEST if test else {}))
    for n,v in use.items():
        m=k==n;a[m,:3]=v[:3];b[m,:2]=v[3:]
    a[...,3]=np.where((k=='hair')|(k=='wet'),255,fold)
    # the relief: what is darker lies deeper. Drawn for each kind by itself, so that the edge between two of them is no step
    z=rgb.shape[0]/512;h=np.zeros(L.shape);DEEP=dict(cotton=5,denim=7,leather=4,polished=3,skin=2.5,hair=9,rubber=5)
    for n,d in DEEP.items():
        m=(k==n).astype(float);G_=blur
        w=np.maximum(G_(m,12),1e-3);t=L*m;l=G_(t,12)/w;fine=(np.where(m>0,L,l)-l)/np.maximum(l,20);h+=m*d*np.clip(fine,-.6,.6)
    h=blur(h,.7)*z;gy,gx=np.gradient(h);same=lambda e: (k==np.roll(k,1,e))&(k==np.roll(k,-1,e));gx*=same(1);gy*=same(0)
    v=np.stack([-gx,gy,np.ones_like(h)],-1);v/=np.linalg.norm(v,axis=-1,keepdims=True);Image.fromarray(((v*.5+.5)*255).round().astype('u1')).save(W+name+'_nm.png')
    side=lambda p,n: p.resize((min(n,p.width),min(n,p.height)),Image.BOX if n<p.width else 0);n=512 if name=='cj' else 256
    side(Image.fromarray(a),n).save(W+name+'_ma.png');side(Image.fromarray(b),n if name=='cj' else 128).save(W+name+'_mb.png');return k
def look(name):
    """the parts and the picture side by side, for the eye -> work/ped/shine/<name>.png"""
    k=pictures(name);C=dict(cotton=(230,230,230),denim=(60,90,220),leather=(140,80,30),polished=(20,20,20),metal=(255,230,0),skin=(255,150,130),hair=(170,0,200),rubber=(0,170,80),wet=(0,255,255),black=(0,0,0));o=np.zeros(k.shape+(3,),'u1')
    for n,c in C.items(): o[k==n]=c
    os.makedirs(W+'shine',exist_ok=True);p=Image.open(W+name+'.png').convert('RGB');q=Image.new('RGB',(256,128));q.paste(p.resize((128,128)),(0,0));q.paste(Image.fromarray(o).resize((128,128),0),(128,0));q.save(W+'shine/%s.png'%name);return name
if __name__=='__main__':
    import os
    from concurrent.futures import ProcessPoolExecutor
    who=[l.strip() for l in open(W+'names.txt') if l.strip()] if sys.argv[1]=='all' else [a for a in sys.argv[1:] if a!='test']
    if len(who)==1: look(who[0])
    else:
        with ProcessPoolExecutor(6) as t:
            for f in [(n,t.submit(look,n)) for n in who]:
                try: f[1].result()
                except Exception as e: print(f[0],'FAILED',type(e).__name__,e)
