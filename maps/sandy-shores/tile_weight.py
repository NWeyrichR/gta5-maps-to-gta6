"""tile_weight.py: vertices per tile and per model, from the export's weight.txt files"""
import collections,glob,re
T=collections.Counter();M=collections.Counter()
for p in glob.glob('D:/SANDY/extract/hd?/weight.txt'):
    for l in open(p): x,y,m,v=l.rsplit(None,3) if False else l.split(' ',3)[:2]+[' '.join(l.split()[2:-1]),l.split()[-1]];T[int(x),int(y)]+=int(v);M[m]+=int(v)
S=sum(T.values());print('total',S,'tiles',len(T),'median',sorted(T.values())[len(T)//2]);print('heaviest',T.most_common(8))
for m,v in M.most_common(12): print(f'{m:44}{100*v/S:5.1f}%')
