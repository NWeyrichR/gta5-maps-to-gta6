"""merge_tex.py <kind>: textures of all parts -> extract/all/tex (hd) or extract/far/tex (lod first, then hd), as hard links"""
import os,sys,glob
kinds={'hd':['hd'],'far':['lod','slod','hd']}[sys.argv[1]];out='D:/SANDY/extract/'+('all' if sys.argv[1]=='hd' else 'far')+'/tex';os.makedirs(out,exist_ok=True);have={}
for k in kinds:
    for d in sorted(glob.glob(f'D:/SANDY/extract/{k}?/tex')):
        if not os.path.exists(d+'/textures.txt'): continue
        for l in open(d+'/textures.txt'):
            n=l.split()[0]
            if n in have or not os.path.exists(f'{d}/{n}.bin'): continue
            have[n]=l;t=f'{out}/{n}.bin'
            if os.path.exists(t): os.remove(t)
            os.link(f'{d}/{n}.bin',t)
open(out+'/textures.txt','w').writelines(have.values());print(len(have),'textures')
