"""people.py: San Andreas' people as a small DLC pack of their own -> D:/SADLC/out/sa_people.rpf
A person of GTA VI is a record (class 0x71 of a pack) that names a body, a colour texture and a relief by 64-bit keys. Ours start from the record of an old-style
person (body in one piece) and get names of their own everywhere, so that nobody of the game is replaced. Needs pedbody.py <model> first."""
import os,sys,shutil,re,struct,json
from concurrent.futures import ThreadPoolExecutor
from kit import *
from sa import *
from dff import *
import mesh,ped
from pedread import blocks
from v2vi import pack,dictionary_file as df
from v2vi.names import key64,joaat
from v2vi import regions
NAME='sa_people';B=W+NAME+'/';P=W+'ped/'
DIAZ='cs_ricky_diaz_legacypedcs_mr1_000_fullbody_ws00'
RECORD=61497360                      # cs_ricardo_diaz in packs.rpf
PERSON=0x71
LIST=4783599616                      # packs.rpf: the game's list of people (CPedModelInfo::InitDataList), as peds.meta in GTA V. A pack may bring one of its own: PED_METADATA_FILE
OUTFITS=4781240320                   # packs.rpf: the outfits of every person, by the 32-bit name. Without a line here the game refuses to make the person
# File type 461 reads such a list (0x2779950)
OUTFIT_FILE='KITPED_DEFINITIONS'
OLD_WEAR=0x0CF1EE13,0xDF4392B7        # the two outfits of cs_ricardo_diaz, in the list and in the record
wear=lambda n: sorted((joaat(n+'_wear0'),joaat(n+'_wear1')))
PIECES=0x885CD27F,0x5A8595D4          # the numbers of its set of pieces and of its colours, for the whole game too; only the lower half changes, so that sorted lists stay sorted
LOW={}
def low(n):
    """the lower half of a person's numbers: from the name, and the next free one where two names give the same"""
    if n not in LOW:
        k=joaat(n)&0xFFFF
        while k in LOW.values(): k=k+1&0xFFFF
        LOW[n]=k
    return LOW[n]
def dressed(b,n):
    for x in PIECES: assert struct.pack('<I',x) in b;b=b.replace(struct.pack('<I',x),struct.pack('<I',x&0xFFFF0000|low(n)))
    for x,y in zip(OLD_WEAR,wear(n)):
        assert b.count(struct.pack('<I',x))==1;b=b.replace(struct.pack('<I',x),struct.pack('<I',y))
    return b
def bodies(names,like='cs_ricky_diaz_legacypedcs_mr1_000_fullbody_ws00'):
    """the list of bodies and textures of people, METAPED_ASSETS. Each package with such things in the game has a list beside it, of the same name; what's in no list stays invisible, though
    it's loaded. names: the parts by the end of the name, _full, _ab (colour), _nm (relief)"""
    import subprocess
    def run(*a):
        r=subprocess.run([EXE,*a],capture_output=True,text=True)
        if r.returncode: raise SystemExit(r.stderr)
    X={}
    for f in('m_r','tex'):                                                # packs.rpf: packs/base/models/metapeds_cutscene_m_r, and the list 0x9699559E538A9DEA with the textures of old-style people
        if not os.path.exists(P+'man/%s.xml'%f): run('meta','to-xml',P+'man/'+f,P+'man/%s.xml'%f,'--anyway')
        X[f]=open(P+'man/%s.xml'%f,encoding='utf-8').read()
    row=lambda x,k: next(m[0] for m in re.finditer(r'    <Key value="(\d+)"/>\n    <Value>\n.*?\n    </Value>\n',x,re.S) if int(m[1])==k)
    BODY,AB,NM=('hash_D66228BE','_full',key64(like+'_full')),('albedos','_ab',0xFC9DDF74E2D68700),('normals','_nm',0xC835D60FA35C4F89)
    for out,f,tags in(('metapeds','m_r',(BODY,)),('textures','tex',(AB,NM))):      # two files, as the game has: the converter writes only what the file it copies from has
        x=X[f];parts=[]
        for tag in('hash_D66228BE','albedos','normals','materials','animatedNormalMaps'):
            k,mine=0,[]
            for t,end,key in tags:
                if t==tag: k=key;mine=[n for n in names if n.endswith(end)]
            parts+=mine;o=row(X[f],k) if mine else ''
            new=''.join(re.sub(r'(<hash_20BFFBA8 value=")\d+',lambda m: m[1]+str(key64(n+'_set')),re.sub(r'(<guidLd value=")\d+',r'\g<1>0',o.replace(str(k),str(key64(n))))) for n in mine)
            x=re.sub(r'  <%s>\n.*?  </%s>\n|  <%s/>\n'%(tag,tag,tag),lambda m: '  <%s>\n%s  </%s>\n'%(tag,new,tag) if new else '  <%s/>\n'%tag,x,count=1,flags=re.S)
        open(B+out+'.xml','w',encoding='utf-8',newline='\n').write(x);run('meta','from-xml',B+out+'.xml',B+out,'--like',P+'man/'+f)
        run('meta','to-xml',B+out,B+'check.xml','--anyway');y=open(B+'check.xml',encoding='utf-8').read();assert all(y.count(str(key64(n)))==2 for n in parts),'the list was not written whole'
        print(out,len(parts))
def bank(names):
    """the colour textures of people. The game looks for them (colour and relief) only in its banks of tiled textures (.ttpf, TILED_TEXTURE_FILE), which lie beside the packs as plain files. Ours starts from
    the smallest one of the game, with 5 textures: each is replaced, then the keys, which stand in rising order behind the 5 descriptions of 16 bytes at 0x110"""
    import subprocess
    out=[]
    # the relief too: without it the game bends the light along the picture, and where a picture is mirrored one half of the body gets dark
    from PIL import Image
    Image.new('RGB',(64,64),(128,128,255)).save(B+'flat.png');T=[(key64('sa_%s_ab'%m),B+m+'.png',('bc1','--srgb','--mips','7')) for m in names]+[(key64(FLAT),B+'flat.png',('bc5','--linear','--mips','5'))]
    T+=[(key64('sa_people_spare%d'%k),B+'flat.png',('bc5','--linear','--mips','5')) for k in range(-len(T)%5)]
    def one(i):
        l=sorted(T[i:i+5]);now=GAME+'pack/core_restofworld001/data/ttdb/ui/ttdb_ui.ttpf'
        for k,(key,pic,form) in enumerate(l):
            to=B+'bank%d_%d.ttpf'%(i,k&1);r=subprocess.run([EXE,'ttpf','replace',now,'#%d'%k,pic,'-o',to,'--format',*form],capture_output=True,text=True);now=to
            if r.returncode: raise SystemExit(r.stderr)
        b=bytearray(open(now,'rb').read());assert b[0x100:0x104]==b'ETPF' and struct.unpack_from('<I',b,0x108)[0]==5
        struct.pack_into('<5Q',b,0x160,*[x[0] for x in l]);n='%s_%d'%(NAME,i//5);open('D:/SADLC/out/%s.ttpf'%n,'wb').write(b)
        for k in(0,1): os.remove(B+'bank%d_%d.ttpf'%(i,k))
        return n
    with ThreadPoolExecutor(8) as t: out=list(t.map(one,range(0,len(T),5)))
    return out
# whose entry in the game's list of people each of ours starts from: it says how somebody moves, what they carry, and that a policeman is one ('Cop')
MAN,WOMAN,COP,TROOPS='a_m_x_aa_activewear_casual_mixed_mid_00','a_f_x_aa_activewear_casual_mixed_mid_00',0xC5947F04,0x6C5401B7
def like_of(n):
    m=n[3:];kind=KIND.get(m,'CIVMALE')
    if m in('swat','fbi','army'): return TROOPS
    if kind=='COP' or m in('tenpen','pulaski','hern'): return COP
    return WOMAN if kind in('CIVFEMALE','PROSTITUTE') else MAN
def lists(names,like='cs_ricardo_diaz'):
    """our own two lists. Each of ours is a copy of the entry of a person of the game with its name changed"""
    import subprocess
    def run(*a):
        r=subprocess.run([EXE,*a],capture_output=True,text=True)
        if r.returncode: raise SystemExit(r.stderr)
    for what,at in(('peds',LIST),('outfits',OUTFITS)):
        if not os.path.exists(P+what+'-vi.pso'): run('rpf','scan-body',GAME+'packs.rpf',str(at),P+what+'-vi.pso')
    # people: only ours; the game adds them to its own. The converter writes only names it finds in the file, so the entries are written under the old name and the
    # numbers changed afterwards, in the part with the values
    src=P+'peds-vi'
    if not os.path.exists(src+'.xml'): run('meta','to-xml',src+'.pso',src+'.xml','--anyway')
    x=open(src+'.xml',encoding='utf-8').read();m=list(re.finditer(r'    <Item>\n.*?\n    </Item>\n',x,re.S));by={re.search('<Name>(.*?)</Name>',q.group())[1]:q.group() for q in m};num=lambda k: k if isinstance(k,int) else joaat(k)
    entry=lambda k: by.get('hash_%08X'%num(k)) or by[k]
    # This list isn't named in our pack's change set: it would come too late. The lists of wished people are put together before the packs are opened, and one whose people the game
    # doesn't know yet is barred for good. The plugin reads it right after the game's own list (vdlc_level.txt, `path + ours`)
    open(B+'peds.xml','w',encoding='utf-8',newline='\n').write(x[:m[0].start()]+''.join(entry(like_of(n)) for n in names)+x[m[-1].end():]);run('meta','from-xml',B+'peds.xml',B+'peds','--like',src+'.pso')
    b=bytearray(open(B+'peds','rb').read());end=struct.unpack_from('>I',b,4)[0];at=0;key=lambda n: struct.pack('<QII',key64(n),joaat(n),joaat(n));old=open(src+'.pso','rb').read()
    for n in names:
        two=struct.pack('<II',*[num(like_of(n))]*2);i=old.index(two)                # its 64-bit name stands before the two short ones
        at=b.index(old[i-8:i+8],at,end);b[at:at+16]=key(n);at+=16
    open(B+'peds','wb').write(regions.closed(bytes(b[:-20])))
    # outfits: this file takes the place of the game's, so it is the whole list and ours. A hash table of 4096 rows of 24 bytes from 0x50 on: the row is the lowest 12 bits of the
    # name, or the next free one; behind it the number of rows and how many are used
    b=bytearray(open(P+'outfits-vi.pso','rb').read());size,used=struct.unpack_from('<II',b,0x50+24*4096);assert size==4096 and used+len(names)<4000,(size,used);row=lambda k: 0x50+24*(k&4095)
    k=joaat(like)
    while b[row(k):row(k)+4]!=struct.pack('<I',joaat(like)): k+=1
    # a row: name, 0, room, number, reference (block | place << 20) to its outfits of 32 bytes: a label, the outfit's number in the record (+4), ... The numbers are the same for the
    # whole game: two people with one number wear what was loaded first. So ours get outfits of their own, at the end of the last block
    ref=struct.unpack_from('<Q',b,row(k)+16)[0];n0=struct.unpack_from('<I',b,row(k)+12)[0];first=0x60+24*4096
    H=[o for o in range(0x28,0x48,16) if b[o:o+4]==b[0x28:0x2C]];sizes=[struct.unpack_from('<I',b,o+4)[0] for o in H];end=struct.unpack_from('>I',b,4)[0]
    assert n0==2 and first+sum(sizes)==end,(n0,sizes,hex(end));q=first+sum(sizes[:(ref&0xFFFFF)-3])+(ref>>20);two=bytes(b[q:q+64]);more=b'';print('outfits of',like,two.hex(' ',4))
    assert [struct.unpack_from('<I',two,o)[0] for o in(4,36)]==list(OLD_WEAR),two.hex()
    for n in names:
        w=wear(n);k=joaat(n)                                               # the second outfit gets the person's own name, so that one can tell who wears it
        while any(b[row(k):row(k)+24]): k+=1
        b[row(k):row(k)+24]=struct.pack('<IIIIQ',joaat(n),0,2,2,2+len(H)|(sizes[-1]+len(more))<<20);more+=two[:4]+struct.pack('<I',w[0])+two[8:32]+struct.pack('<II',joaat(n),w[1])+two[40:]
    b[end:end]=more;struct.pack_into('>I',b,4,end+len(more));struct.pack_into('<I',b,H[-1]+4,sizes[-1]+len(more))
    struct.pack_into('<I',b,0x54+24*4096,used+len(names));open(B+'outfits','wb').write(regions.closed(bytes(b[:-20])));print('lists:',len(names),'people of ours, outfits of',used+len(names))

KIND={q[0]:q[2] for q in json.load(open(P+'all.json'))}
WHO=[l.strip() for l in open(P+'names.txt') if l.strip()];FLAT='sa_flat_nm'
PLACE={'metadata':'levels/americas/props/%s_metadata'%NAME,'metapeds':'models/%s_metapeds'%NAME,'textures':'compound_textures/%s_textures'%NAME}
ITEM='''    <Item>
      <filename>%s</filename>
      <fileType>%s</fileType>
      <flags>Persistent</flags>
      <contents>CONTENTS_DEFAULT</contents>
    </Item>
'''
def main():
    os.makedirs(B,exist_ok=True);g=Img(G+'models/gta3.img');rows=[]
    def picture(o,pic,form):
        j=Kit('ped-tex-'+o);df.write(j,o,[(o,pic or df.flat(j,'128,128,255,255 64x64'),form)],1,'openrage',('--max-error','255','--mean-error','24'));shutil.copyfile(j.folder+'/out/%s.stored.rsc'%o,B+o+'.rsc');shutil.rmtree(j.folder)
    for m in WHO: shutil.copyfile(P+m+'.png',B+m+'.png')
    with ThreadPoolExecutor(8) as t: list(t.map(lambda m: picture('sa_%s_ab'%m,B+m+'.png','bc1'),[m for m in WHO if not os.path.exists(B+'sa_%s_ab.rsc'%m) or os.path.getmtime(B+'sa_%s_ab.rsc'%m)<os.path.getmtime(P+m+'.png')]))
    picture(FLAT,None,'bc5');rows.append((FLAT,pack.TEXTURES,B+FLAT+'.rsc'))
    for m in WHO:
        o,h='sa_'+m,DIAZ;rows.append((o+'_ab',pack.TEXTURES,B+o+'_ab.rsc'))        # sa_tenpen: the person; sa_tenpen_full, _ab: the parts
        new={h+'_full':o+'_full',h+'_c0_000_ab':o+'_ab',h+'_c0_000_nm':FLAT}
        def named(b,need):
            b=bytes(b)
            for x,y in new.items():
                k=b.count(struct.pack('<Q',key64(x)));b=b.replace(struct.pack('<Q',key64(x)),struct.pack('<Q',key64(y))).replace(struct.pack('<I',joaat(x)),struct.pack('<I',joaat(y)))
                if x in need and not k: raise SystemExit('%s is not named here'%x)
            return b
        q=vi_body.unstored(open(P+m+'_0.rsc','rb').read());open(B+o+'_full.rsc','wb').write(vi_body.stored([named(q[0],[h+'_c0_000_ab',h+'_c0_000_nm'])]+[bytes(x) for x in q[1:]]));rows.append((o+'_full',pack.DICTIONARY,B+o+'_full.rsc'))
        open(B+o+'.rsc','wb').write(vi_body.stored([dressed(named(x,new),o) for x in blocks(RECORD)]));rows.append((o,PERSON,B+o+'.rsc'))
    PEOPLE=['sa_'+m for m in WHO]
    if 'study' in sys.argv:                                                     # which part does the game not take? the name alone; the body; the textures
        sw=lambda b,xy: [b:=b.replace(struct.pack('<Q',key64(x)),struct.pack('<Q',key64(y))).replace(struct.pack('<I',joaat(x)),struct.pack('<I',joaat(y))) for x,y in xy][-1] if xy else b
        F,A,N=(DIAZ+'_full','sa_t1_full'),(DIAZ+'_c0_000_ab','sa_tenpen_ab'),(DIAZ+'_c0_000_nm','sa_tenpen_nm');rec=bytes(blocks(RECORD)[0])
        for n,xy in(('sa_t0',[]),('sa_t1',[F]),('sa_t2',[A,N])):
            open(B+n+'.rsc','wb').write(vi_body.stored([dressed(sw(rec,xy),n)]));rows.append((n,PERSON,B+n+'.rsc'));PEOPLE.append(n)
        q=vi_body.unstored(open(P+'diaz_same.rsc','rb').read()) if 0 else blocks(1678487568)
        open(B+'sa_t1_full.rsc','wb').write(vi_body.stored([sw(bytes(q[0]),[F])]+[bytes(x) for x in q[1:]]));rows.append(('sa_t1_full',pack.DICTIONARY,B+'sa_t1_full.rsc'))
    rows=[dict(key='0x%016x'%key64(n),name=n,type='0x%02X'%k,types='',body=n,file=f) for n,k,f in rows];rows.sort(key=lambda r:r['key'])
    j=Kit(NAME+'-pack',{'seed':W+'vi/record-schema.bin',**{r['name']:r['file'] for r in rows}});parts={}
    x=pack.Archive(j,j.input('seed'));x.add(rows)
    for k in pack.SEED_FIRST: x.do('remove','--entry',k)
    x.do('drop-column','--entry',pack.SEED_COLUMN[0],'--column',pack.SEED_COLUMN[1])
    for k in pack.SEED_LAST: x.do('remove','--entry',k)
    x.do('defrag')
    with open(x.now,'r+b') as f: f.seek(16);f.write(bytes(8))
    parts['metadata']=x.now
    top=j.tmp('top/x')[:-2]
    sets={NAME:((PLACE['metadata']+'.rpf','RPF_FILE'),(PLACE['metapeds'],'METAPED_ASSETS'),(PLACE['textures'],'METAPED_ASSETS'),('data/%s_outfits'%NAME,OUTFIT_FILE))+tuple(('G:/pack/%s/data/ttdb/peds/%s'%(NAME,n),'TILED_TEXTURE_FILE') for n in bank(list(WHO)))};phase={NAME:'GROUP_DEFAULT'}
    read=lambda f: open(T+'pack/'+f,encoding='utf-8').read().replace('mapport_cayo',NAME)
    def put(n,s): open(j.tmp('top/'+n),'w',encoding='utf-8',newline='\n').write(s)
    each=lambda s,tag,make: re.sub(r'(<%s>\n).*?(\n *</%s>)'%(tag,tag),lambda m: m[1]+''.join(make(n) for n in sets).rstrip('\n')+m[2],s,flags=re.S)
    put('content.xml',each(read('content.xml'),'includedChangesets',lambda n: '    <Item>\n      <loadPath>$(root)/changesets/ccs_%s.meta</loadPath>\n      <changesetIncludeFlags>kDefault</changesetIncludeFlags>\n    </Item>\n'%n))
    put('setup2.xml',each(read('setup2.xml'),'contentChangeSetGroups',lambda n: '    <Item>\n      <NameHash>%s</NameHash>\n      <ContentChangeSets>\n        <Item>%s</Item>\n      </ContentChangeSets>\n    </Item>\n'%(phase[n],n)))
    for n,l in sets.items(): put('changesets/ccs_%s.meta'%n,re.sub(r'<id>.*?</id>','<id>%s</id>'%n,re.sub(r'(<fileList>\n).*?(  </fileList>)',lambda m: m[1]+''.join(ITEM%(f if ':/' in f else '$(target)/'+f,k) for f,k in l)+m[2],read('changeset.meta'),flags=re.S)))
    for what,f in parts.items(): os.replace(f,j.tmp('top/'+PLACE[what]))
    lists(PEOPLE);bodies([r['name'] for r in rows])
    x=pack.Archive(j,j.input('seed'));x.now=top;x.do('build','--key-from',j.input('seed'));
    for q in('peds','outfits','metapeds','textures'): x.do('add','--name',PLACE[q] if q in PLACE else 'data/%s_%s'%(NAME,q),'--with',B+q,'--class',pack.DATA_FILE)
    x.do('defrag')
    shutil.copyfile(x.now,'D:/SADLC/out/%s.rpf'%NAME);print('pack',os.path.getsize('D:/SADLC/out/%s.rpf'%NAME)>>10,'KB')
if __name__=='__main__': main()
