"""tex_names.py names.txt: which of these texture names GTA VI has: pool, format, size. All keys are kept in out/texkeys.pkl."""
import sys,pickle,os,pathlib
sys.path.insert(0,'D:/VC2VI/ref/vise_src/VISE/scripts/stream-texture');import ttpf,dgtex
G=pathlib.Path('C:/Users/nic/Documents/GTAVI');C='D:/SANDY/out/texkeys.pkl'
if not os.path.exists(C):
    K={}
    for p in sorted((G/'data/ttdb').rglob('*.ttpf')):
        try: d=ttpf.read_pool_directory(p)
        except (OSError,ValueError): continue
        for k,i in d['index_of'].items():
            f=ttpf.descriptor_fields(d['records'][i]);K[k]=(p.relative_to(G).as_posix(),f['format'],f['width'],f['height'],f['mips'])
    pickle.dump(K,open(C,'wb'))
K=pickle.load(open(C,'rb'))
if __name__=='__main__':
    print(len(K),'keys')
    for n in open(sys.argv[1]).read().split():
        if dgtex.mm3_64(n) in K: print(n,K[dgtex.mm3_64(n)])
