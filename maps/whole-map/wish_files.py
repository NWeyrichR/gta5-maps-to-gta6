"""wish_files.py [tile a b]: from vc2vi_wishes.log (plugin with vc2vi_debug.txt): which of our tile files the texture manager went through in the last five seconds, how many of their materials, nearest distance, wish cap and answer"""
import sys,re,collections,glob;sys.path.insert(0,'D:/GTAV/tools');import tex_by_file as t
L=[re.match(r'(\w+) material (\w+) owner (\w+) view (\w+) cap (\d+) factor (\S+) (\S+) calls (\d+) back (\w+) nearest (\S+) density (\S+) texels (\d+) scale (\S+) eye (.*) box (.*)',l).groups() for l in open('C:/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_wishes.log')]
O=collections.defaultdict(list)
for l in L: O[(l[2],l[3])].append(l)
A=sys.argv[1:3];pat=f'_{A[0]}_m{-int(A[1])}' if A else '';F={}
for f in glob.glob(f'D:/GTAV/stream/vc2vi_ss/vc2vi_s[sd]{pat or "_*"}*.zdr'):
    q=f.replace('\\','/').split('/')[-1][:-4]
    if A and '_'.join(q.split('_')[2:4])!=pat[1:]: continue
    F[q]=t.keys(f)[0]
print('lines',len(L),'owners',len({l[2] for l in L}),'views',collections.Counter((l[3],l[4]) for l in L))
seen=set()
for (o,v),r in sorted(O.items(),key=lambda x:-len(x[1])):
    k={int(x[0],16) for x in r};best=max(F,key=lambda q:len(F[q]&k)) if F else '';m=len(F[best]&k) if F else 0
    if m*2<len(k) or not m: continue
    seen.add(best);print('%-20s owner %s view %s cap %s materials %3d nearest %s back %s box %s eye %s'%(best,o[-6:],v[-5:],r[0][4],len(r),min(float(x[9]) for x in r),collections.Counter(x[8] for x in r).most_common(3),r[0][14],r[0][13]))
print('files of the tile never gone through:',sorted(set(F)-seen) if A else '-')
