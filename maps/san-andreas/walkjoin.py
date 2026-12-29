"""walkjoin.py x y r: do the squares meet?"""
import sys;from walk import *
x,y,r=map(int,sys.argv[1:4]);X,Y=int((x+wk.FAR)//wk.SIDE),int((y+wk.FAR)//wk.SIDE)
F={}
for i in range(-r,r+1):
    for j in range(-r,r+1):
        p=OUT+'%d_%d'%(X+i,Y+j)
        if os.path.exists(p): F[(Y+j)*wk.ACROSS+X+i]=wk.File(open(p,'rb').read())
g,b,o=wk.joins(F);print(x,y,len(F),'files',g,'edges meet',len(b),"don't",b[:3],'outside',o)
