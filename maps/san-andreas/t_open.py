"""t_open.py: standing outside at the original places, how often is the first thing at chest height a face seen from behind (one could walk through it)?"""
from t_ray import *
rng=np.random.default_rng(2);tot=collections.Counter();who=collections.Counter()
for x,y in((4290,3930),(-200,6300),(3850,7100),(3300,4000),(4040,4338),(-600,6900),(2100,3900)):
    N,T,K=soup(x,y,70)
    for i in range(70):
        a=np.array([x+rng.uniform(-40,40),y+rng.uniform(-40,40),400.]);t,k,f=shoot(T,a,a-[0,0,450.])
        if t is None: continue
        c=a-[0,0,t-1.1];g=rng.uniform(0,6.283);t,k,f=shoot(T,c,c+[60*math.cos(g),60*math.sin(g),0])
        r='nothing' if t is None else ('box ' if K[k] else 'mesh ')+('front' if f else 'BACK');tot[r]+=1
        if r=='mesh BACK': who[N[k]]+=1
print(dict(tot));print(who.most_common(25))
