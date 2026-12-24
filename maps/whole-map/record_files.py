"""record_files.py: names the models in vc2vi_records.log by their ball (file +0x20): which files come to the texture manager, their kind and sort, and which files of tiles near them never come"""
import sys,re,glob,zlib,struct
F={}
for f in glob.glob('D:/GTAV/stream/vc2vi_ss/vc2vi_s*.zdr'):
    q=f.replace('\\','/').split('/')[-1][:-4];p=q.split('_')
    if p[1][:3]=='sar' or (len(p)>3 and p[2].isdigit() and 7<=int(p[2])<=12 and p[3][1:].isdigit() and 50<=int(p[3][1:])<=56): F[tuple(round(x,3) for x in struct.unpack('<4f',zlib.decompressobj(-15).decompress(open(f,'rb').read(65536)[16:],64)[32:48]))]=q
seen=set();O=[]
for l in open('C:/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_records.log'):
    a=l.split();q=F.get(tuple(float(x) for x in a[1:5]));O.append((q or '~','' if q else ' '.join(a[1:5]),' '.join(a[5:])));seen.add(q)
for o in sorted(O): print(*o)
T={'_'.join(q.split('_')[2:4]) for q in seen if q and 'sar' not in q};print('left out',sorted(q for q in F.values() if '_'.join(q.split('_')[2:4]) in T and q not in seen and 'sar' not in q))
