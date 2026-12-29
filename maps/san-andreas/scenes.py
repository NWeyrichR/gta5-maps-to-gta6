"""scenes.py: the scene types of GTA VI's own scenario regions: how many points, their usual flags, and names found by trying likely words against the hashes"""
import sys,glob,collections,itertools,pickle,os
sys.path[:0]=['D:/VC2VI/pylib','D:/VDLC/ext/v2vi']
from v2vi import regions
from v2vi.names import joaat
F='D:/SADLC/work/life/scenes.pickle'
def load():
    if os.path.exists(F): return pickle.load(open(F,'rb'))
    n=collections.Counter();fl=collections.defaultdict(collections.Counter);se=collections.defaultdict(collections.Counter);bad=0
    for f in glob.glob('D:/SADLC/work/life/reg/*'):
        try: _,p=regions.read(open(f,'rb').read())
        except Exception: bad+=1;continue
        for k,who,flags,x,y,z,h,hours in p: n[k]+=1;fl[k][flags]+=1;se[k][who]+=1
    print('files not read',bad);r=n,dict(fl),dict(se);pickle.dump(r,open(F,'wb'));return r
if __name__=='__main__':
    n,fl,se=load();print(len(n),sum(n.values()))
    pose='stand sit lean kneel squat crouch lay lie walk wander hangout world prop group ped human vehicle drive'.split()
    mid='wall bench chair steps ledge ground curb rail railing stool table couch sofa bar counter fence car lounger beach towel bed floor pole post door window phone street armscrossed generic wait smoke drink talk chat converse conversation argue eat coffee beer hands hips look watch camera map text cellphone guard police cop security clipboard tablet sweep broom mop hose clean window_clean dance music radio guitar basketball fish fishing sunbathe exercise pushups situps stretch yoga jog drunk drugs weed bum beggar beg sleep sign hammer weld drill repair mechanic inspect leafblower garden gardener rake binoculars photo selfie tourist newspaper book read write idle impatient bored tired back front side left right low high arms elbow male female casual a b c 01 02 1 2 cigarette cigar vape joint food burger hotdog icecream water soda bag shopping suitcase luggage umbrella dog leash baby stroller skateboard bike'.split()
    known={}
    def t(s):
        h=joaat(s)
        if h in n: known[s]=(n[h],h)
    for p in pose:
        t(p)
        for a in mid:
            t(p+'_'+a);t(a+'_'+p);t(a)
            for b in mid: t(p+'_'+a+'_'+b);t(a+'_'+b)
            for b in pose: t(p+'_'+a+'_'+b)
    for s,(c,h) in sorted(known.items(),key=lambda x:-x[1][0]): print(c,s,'%08X'%h,end=' | ')
    print();print('unnamed most common',[('%08X'%k,c) for k,c in n.most_common(60) if k not in {h for _,h in known.values()}])
    pickle.dump(known,open('D:/SADLC/work/life/scene_names.pickle','wb'))
