"""hollow.py [processes]: v2vi gives each model a box as large as the model, and the box is solid. The real collision is in files of its own,
so the box gets type words 0 0: it collides with nothing. Can be repeated."""
from whole import *
if __name__=='__main__':
    from multiprocessing import Pool
    w=json.load(open(B+'world.json'));L=[OUT+'sa_'+m+'.stored.rsc' for m in w['models']];c=collections.Counter();odd=[]
    with Pool(int(sys.argv[1]) if len(sys.argv)>1 else 6) as pool:
        for p,r in pool.imap_unordered(hollow,L,64):
            c[r]+=1
            if r!='done': odd.append((os.path.basename(p),r))
    say(dict(c),odd[:6])
