"""hero.py [field,field...]: VI's list of people with Jason's ways of moving exchanged for those of a member of San4San (VI's own street gang), for CJ. The file keeps its size: only name hashes inside Jason's entry change.
Written to work/life/pop/new/sa_metapeds; vdlc_level.txt: platform:/packs/base/data/metapeds => sa_life:/data/sa_metapeds"""
import struct,sys,re
P='D:/SADLC/work/ped/';OUT='D:/SADLC/work/life/pop/new/sa_metapeds';JASON,GANG=0xAE2449EF,0xCFB080E1
FIELDS='877619B0 DF0E1FB5'.split()
AT={'877619B0':0x10,'3A8C80CA':0x14,'B9638A5D':0x18,'37D1CEDE':0x1C,'DF0E1FB5':0x48,'57134685':0x4C,'7689B960':0x50,'6DE6E30D':0x60,'24F58FE0':0xDC,'895861DA':0xFC}       # from the name in an entry
def main(F=FIELDS,style=None):
    """the donor is a person of VI's gangs who has that style; Jason's own style: his line stays as it is"""
    b=bytearray(open(P+'peds-vi.pso','rb').read())
    def place(who): n=struct.pack('<I',who)*2;assert b.count(n)==1;return b.index(n)
    j=place(JASON);own=struct.unpack_from('<I',b,j+AT['877619B0'])[0]
    if style is None: g=place(GANG)
    elif style==own: g=j
    else:
        g=next(p for p in (m.start() for m in re.finditer(re.escape(struct.pack('<I',style)),bytes(b))) if b[p-AT['877619B0']:p-AT['877619B0']+4]==b[p-AT['877619B0']+4:p-AT['877619B0']+8])-AT['877619B0']
    for t in F: print(t,b[j+AT[t]:][:4][::-1].hex(),'->',b[g+AT[t]:][:4][::-1].hex());b[j+AT[t]:j+AT[t]+4]=b[g+AT[t]:g+AT[t]+4]
    open(OUT,'wb').write(b)
if __name__=='__main__': print('run manner.py <way>: it writes this list and the personalities together')
