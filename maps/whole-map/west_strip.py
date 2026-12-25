"""west_strip.py: what the collision holds in the tiles with a negative column (west of V x -3200)"""
import sys,glob,os
sys.path.insert(0,'D:/VC2VI/pylib')
import numpy as np
for f in sorted(glob.glob('D:/GTAV/out/vb/split/-*.npy')):
    d=np.load(f);v=d['v'].reshape(-1,3);up=d['v'].mean(1)[:,2]>1
    print(os.path.basename(f)[:-4],len(d),'above sea',int(up.sum()),'x',int(v[:,0].min()),int(v[:,0].max()),'z max',round(float(v[:,2].max()),1))
