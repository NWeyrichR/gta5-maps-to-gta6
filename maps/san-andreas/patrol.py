"""patrol.py: how much police each kind of district wants, as San Andreas' zones tell them apart: many in the tourist streets, few in poor districts and the country. The points are no places where police appears (it comes out of the
traffic, tools/cars.py); the plugin only counts how many lie around a police vehicle to know whether the district may keep it, and takes the force's people from the nearest one. -> mods/vdlc_patrol.txt"""
import math,random,collections
MOVE=(1800.,5600.,.3)
T='BUSINESS DESERT ENTERTAINMENT COUNTRYSIDE RESIDENTIAL_RICH RESIDENTIAL_AVERAGE RESIDENTIAL_POOR GANGLAND BEACH SHOPPING PARK INDUSTRY ENTERTAINMENT_BUSY SHOPPING_BUSY SHOPPING_POSH RESIDENTIAL_RICH_SECLUDED AIRPORT GOLF_CLUB OUT_OF_TOWN_FACTORY AIRPORT_RUNWAY ARMY'.split()
#          metres of road (each direction) for one patrol
EVERY=dict(ENTERTAINMENT_BUSY=90,SHOPPING_BUSY=90,SHOPPING_POSH=100,ENTERTAINMENT=130,SHOPPING=150,BEACH=150,BUSINESS=150,AIRPORT=250,RESIDENTIAL_RICH=350,RESIDENTIAL_RICH_SECLUDED=500,PARK=350,GOLF_CLUB=500,RESIDENTIAL_AVERAGE=600,INDUSTRY=1200,
           RESIDENTIAL_POOR=1500,GANGLAND=1800,COUNTRYSIDE=2200,DESERT=2500,OUT_OF_TOWN_FACTORY=2500)
SETS={'sa_patrol_ls':'sa_cop_la','sa_patrol_sf':'sa_cop_sf','sa_patrol_lv':'sa_cop_lv','sa_patrol_county':'sa_sheriff','sa_patrol_bike':'sa_bikecop'}      # list of cars -> who sits in them
def force(x,y):
    from law import FORCES
    return next((f for f,(_,_,boxes,*_) in FORCES.items() for a,b,c,d in boxes if a<=x<=c and b<=y<=d),'county')
def points(zone):
    """[(list, x, y, z, crew follows)] in our world"""
    import sa_roads
    from v2vi import roads
    S,_,_=sa_roads.load();R=random.Random(1947);out=[];n=collections.Counter();km=collections.Counter();left=collections.defaultdict(lambda:R.random())
    for a in sorted(S):
        v=S[a]
        if v['boat'] or v['parking']: continue
        for b,(there,back) in sorted(v['ways'].items()):
            if not there or b not in S or S[b]['boat'] or b==a: continue
            p,q=v['at'],S[b]['at'];d=math.dist(p,q)
            if d<14: continue                                                              # too short for a car between two junctions
            z=zone((p[0]+q[0])/2+MOVE[0],(p[1]+q[1])/2+MOVE[1]);t=T[z[3]] if z else 'COUNTRYSIDE'
            if t not in EVERY: continue
            km[t]+=d/1000;left[t]+=d/EVERY[t]
            if left[t]<1: continue
            left[t]-=1+R.uniform(-.25,.25);s=R.uniform(.35,.65);f=math.hypot(q[0]-p[0],q[1]-p[1]) or 1.;side=roads.WIDTH/2 if back else 0.
            x=p[0]+(q[0]-p[0])*s+side*(q[1]-p[1])/f;y=p[1]+(q[1]-p[1])*s-side*(q[0]-p[0])/f
            w='sa_patrol_bike' if R.random()<1/3 else 'sa_patrol_'+force(x,y);n[t]+=1;n[w]+=1
            out.append((w,x+MOVE[0],y+MOVE[1],p[2]+(q[2]-p[2])*s+MOVE[2]))
    from v2vi.names import joaat
    open('D:/VDLC/mods/vdlc_patrol.txt','w').write(''.join('%.2f %.2f %.2f %08x %d\n'%(x,y,z,joaat(SETS[w]),1 if 'bike' in w else 2) for w,x,y,z,*_ in out))      # the plugin gives each its crew
    print('patrols:',len(out),dict(n),'; km of lanes',{k:round(v) for k,v in km.items()});return out
