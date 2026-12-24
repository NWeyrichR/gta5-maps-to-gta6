"""tex_life.py name ...: one line per texture and moment of reading: which levels came (offset:bytes) and whether the list of pages is complete from the start"""
import sys,collections;sys.path.insert(0,'D:/GTAV/tools')
import tex_reads as t,bisect
T=t.table();S={k:[x[0] for x in v] for k,v in T.items()};G=collections.OrderedDict();t0=None
for l in open(t.LOG):
    ms,k,at,size,dst,page,opt=l.split();k,at,ms=int(k),int(at),int(ms);t0=t0 or ms;i=bisect.bisect_right(S[k],at)-1
    if i<0 or T[k][i][1] not in sys.argv[1:]: continue
    G.setdefault((T[k][i][1],(ms-t0)//400),[]).append((at-S[k][i],int(size)))
for n in sys.argv[1:]:
    print(n)
    for (m,s),v in G.items():
        if m==n: print('  %6.1f s '%(s*.4),' '.join(f'{a>>10}:{b>>10}K' for a,b in sorted(set(v))),'' if min(v)[0]==0 else '  NOT FROM THE START')
