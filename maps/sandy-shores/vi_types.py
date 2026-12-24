"""vi_types.py: the stock type records (0xB8 bytes) of the GTA VI models that make_props.py places -> out/vi_types.bin (0xB8 each) and out/vi_types.txt.
In the game these records sit in type files that come with Leonida's maps; without Leonida nobody loads them, the game does not know the model and drops the entity."""
import sys,struct,glob,collections
sys.path[:0]=['D:/SANDY/tools','D:/VC2VI/tools','D:/VC2VI/pylib']
from make_test_zmap import joaat
def main():
    import make_props
    names=set(make_props.SAME.values())|set(make_props.FIT.values())|set(open('D:/SANDY/out/gallery.txt').read().split()); H={joaat(n):n for n in names}; S=collections.defaultdict(collections.Counter)
    for f in glob.glob('D:/SANDY/out/cat/types_?.bin'):
        d=open(f,'rb').read()
        for o in range(0,len(d)-0xBF,0xC0):
            h,=struct.unpack_from('<I',d,o+0x78)
            if h in H: S[h][d[o:o+0xB8]]+=1
    none=[n for h,n in H.items() if h not in S]; out=open('D:/SANDY/out/vi_types.bin','wb'); t=open('D:/SANDY/out/vi_types.txt','w'); many=[]
    for h,n in sorted(H.items(),key=lambda x:x[1]):
        if h not in S: continue
        r,c=S[h].most_common(1)[0]; many+= [n] if len(S[h])>1 else []
        p=[hex(o) for o in range(0,0xB8,8) if struct.unpack_from('<Q',r,o)[0]>>28==5]
        out.write(r); t.write(f'{n} kind {struct.unpack_from("<I",r,0x84)[0]} copies {sum(S[h].values())} versions {len(S[h])} pointers {p}\n')
    out.close(); t.close(); print(len(S),'types; no record for',none,'; more than one version',len(many)); print(open('D:/SANDY/out/vi_types.txt').read()[:1500])
main()
