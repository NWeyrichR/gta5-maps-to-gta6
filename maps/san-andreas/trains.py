"""trains.py: San Andreas' railway for GTA VI's own train system.
rails(off): data/Paths/tracks.dat as VI's rails are kept: nodes of class 11 in the road graph, a node about every 9 m (VI: 3.4 to 20, median 8.4), one way, a stop where San Andreas' train stops.
main: the timetable (a pack of ped schedules), the trains (persistent characters) and the list that names the timetable -> work/life/trains/"""
import sys,math,os,re
TRACK='E:/SteamLibrary/steamapps/common/Grand Theft Auto San Andreas/data/Paths/tracks.dat'
RAIL,STOP,CLASS=0x1,0x80000,11;FAST,NEAR,AT=24.578125,11.171875,5.0;STEP=9.
def line(off=(1800.,5600.,.3)):
    """[(place, stops here)] round the ring, evenly spaced between San Andreas' own points; the first follows the last"""
    P=[[float(v) for v in l.split()] for l in open(TRACK) if len(l.split())>3];P=[(tuple(a+b for a,b in zip(p,off)),bool(p[3])) for p in P];o=[]
    if math.dist(P[0][0],P[-1][0])<3: P.pop()
    for (a,s),(b,_) in zip(P,P[1:]+P[:1]):
        n=max(1,round(math.dist(a,b)/STEP));o+=[(tuple(u+(v-u)*i/n for u,v in zip(a,b)),s and i==0) for i in range(n)]
    r=[o[0]]
    for p in o[1:]:
        if math.dist(p[0],r[-1][0])>=3.4: r.append(p)
        elif p[1]: r[-1]=p
    return r
def speeds(L):
    n=len(L);D=[math.dist(L[i][0],L[(i+1)%n][0]) for i in range(n)];far=[1e9]*n
    for i,(_,s) in enumerate(L):
        if not s: continue
        for w in(1,-1):
            j,d=i,0.
            while d<130:
                far[j]=min(far[j],d);d+=D[j if w>0 else (j-1)%n];j=(j+w)%n
    return [AT if d<60 else NEAR if d<130 else FAST for d in far]
# ---------------------------------------------------------------- the trains
SRC='D:/SADLC/work/life/sched/';PERS='D:/VDLC/run/m2ecb.xml';OUT='D:/SADLC/work/life/trains/';ROUTE='SanAndreas/Vehicles/Train_Routes/Metro';PACK='psp_sa_trains';MODEL_ROUTE,MODEL_TRAIN='hash_126BCB5B','hash_510EF0C6'      # VI's Metrotrain_Clockwise and the character that drives it
COUNT=8;HEADWAY=120                                                                                                         # seconds between trains: round / COUNT, a little less so that all of them run
CRUISE,STAND=22.,30.                                                                                       # trains on the ring: a round of 17 minutes, one every 2 (VI's metro: 4, 8.5 minutes); metres a second, seconds at a stop
def h(n):
    from v2vi.names import joaat
    return 'hash_%08X'%(joaat(n)&0xffffffff)
def timetable(L,count=COUNT,stops=True):
    import copy,xml.etree.ElementTree as T
    r=T.parse(SRC+'2f895fb20cfd2dbd.xml').getroot();S=r.find('PedSchedules');q=next(s for s in S if s.findtext('Name')==MODEL_ROUTE)
    for s in list(S):
        if s is not q: S.remove(s)
    r.find('Name').text=h(PACK);q.find('Name').text=h(ROUTE);J=[i for i,(_,s) in enumerate(L) if s];n=len(L);legs,does,when=(q.find(t) for t in('hash_5B961EAD','hash_D17401D0','hash_1848847B'));a,b,c=(copy.deepcopy(x[0]) for x in(legs,does,when))
    for x in(legs,does,when):
        for i in list(x): x.remove(i)
    def place(e,i):
        p,t=L[i][0],L[(i+1)%n][0]
        for k,v in zip('xyz',p): e.set(k,repr(float(v)))
        return repr(math.atan2(-(t[0]-p[0]),t[1]-p[1]))
    for k,i in enumerate(J):
        name=h('sa_metro_leg_%d'%k);e=J[(k+1)%len(J)];x=copy.deepcopy(a);x.find('Name').text=name;x.find('hash_C9BF0DB7').set('value',place(x.find('hash_F29C03A4'),i));x.find('hash_68C5D73F').set('value',place(x.find('hash_6FC10890'),e))
        for t in('hash_ED22E9D1','hash_756DDE9B'): x.find(t).text=None                                             # no named station: VI's names lead to its own platforms
        x.find('hash_CF78966A').set('value','10.0');x.find('hash_BF790204').set('value','true' if stops else 'false');legs.append(x)
        y=copy.deepcopy(b);l=y.find('hash_D17401D0')[0];y.find('Name').text=y.find('hash_94605F04').text=l.find('hash_11F8B538').text=name;l.find('hash_C5123927').set('value',str(CRUISE));does.append(y)
        z=copy.deepcopy(c);m=24*60*k//len(J);z.find('hash_90BDCFAD').text='%d:%02d'%(m//60,m%60);z.find('hash_8F8D450D').text=name;when.append(z)
    p=T.parse(PERS).getroot();F=p.find('hash_0F21DCDA');P=p.find('hash_900ED08F');t=next(x for x in P if x.findtext('Name')==MODEL_TRAIN);f=next(x for x in F if x.findtext('Name')==t.findtext('hash_4F552AD2'))
    f,t=copy.deepcopy(f),copy.deepcopy(t);k=0
    for x in P:                                                                                                       # Leonida's lines: one service with a headway but no round and the game's timekeeper stops for good
        if x.findtext('hash_4F552AD2'): x.find('hash_4F552AD2').text=None;k+=1
    print(k,'services of Leonida without a headway now');F.append(f);P.append(t)                                                   # beside VI's own: the player's characters are in this list too
    for x in f.find('Frequencies'): x[1].set('value',str(HEADWAY))                                                 # day and night alike, as in San Andreas; VI's lines have two trains left at night
    print('trains by the hour',[(x[0].text,x[1].get('value')) for x in f.find('Frequencies')])
    t.find('Name').text=h('SA_METRO_TRAIN');t.find('hash_2236C815').text=h(ROUTE);t.find('hash_4F552AD2').text=f.find('Name').text=h('SA_METRO_HEADWAY')
    for k in('hash_54796D95','hash_1E2389C6'): t.find(k).set('value',str(count))
    return r,p
def transport(L):
    """PublicTransportData: the round as the game's timekeeper of trains needs it: length, minutes, and for each leg its end, speeds and a rough line. VI's own routes go, its tables by train model stay"""
    import xml.etree.ElementTree as T,copy
    r=T.parse('D:/VDLC/run/ptd.xml').getroot();E=r.find('hash_5CFD3354');K,V=E.findall('Key'),E.findall('Value');v=copy.deepcopy(next(v for k,v in zip(K,V) if k.text==MODEL_ROUTE))
    for t in('hash_5CFD3354','hash_80BC330A','hash_A0E66488','hash_3511A969','hash_62F6EC81'):
        for x in list(r.find(t)): r.find(t).remove(x)
    T.SubElement(E,'Key').text=h(ROUTE);E.append(v);S=v.find('Segments');one=copy.deepcopy(S[0])
    for x in list(S): S.remove(x)
    def xyz(e,p):
        for k,q in zip('xyz',p): e.set(k,repr(float(q)))
    def box(e,P): xyz(e.find('MinBound'),[min(p[i] for p in P) for i in range(3)]);xyz(e.find('MaxBound'),[max(p[i] for p in P) for i in range(3)])
    def item(e,p): xyz(T.SubElement(e,'Item'),p)
    n=len(L);J=[i for i,(_,s) in enumerate(L) if s];total=0.
    for k,i in enumerate(J):
        e=J[(k+1)%len(J)];e+=n*(e<=i);P=[L[q%n][0] for q in range(i,e+1)];a,b=P[-1],L[(e+1)%n][0];turn=math.atan2(-(b[0]-a[0]),b[1]-a[1]);x=copy.deepcopy(one);D=[0.]
        for p,q in zip(P,P[1:]): D.append(D[-1]+math.dist(p,q))
        total+=D[-1];x.find('UID').set('value',str(280000000+k));x.find('hash_2DFC368E').text=h(named(P[-1]));f=math.hypot(b[0]-a[0],b[1]-a[1]);xyz(x.find('hash_781D1090'),(a[0]+4*(b[1]-a[1])/f,a[1]-4*(b[0]-a[0])/f,a[2]+1));x.find('hash_B206440F').set('value',repr(turn))
        x.find('SegmentLength').set('value',repr(D[-1]));box(x,P);xyz(x.find('RouteEnd'),a);x.find('hash_9CCFAD95').set('value',repr(turn));w=x.find('hash_DA8DAA24')[0];w.find('hash_7A78A56A').set('value',str(CRUISE));w.find('hash_75B2CEA8').set('value',repr(D[-1]))
        g=x.find('VirtualPositions')
        for q in list(g): g.remove(q)
        m=max(2,round(D[-1]/330))
        for q in range(m+1): item(g,P[min(range(len(D)),key=lambda j:abs(D[j]-D[-1]*q/m))])
        S.append(x)
    v.find('hash_8686F404').text=h('SA_METRO_TRAIN');v.find('RouteLength').set('value',repr(total));v.find('hash_AF9E1A8E').set('value',repr((total/CRUISE+STAND*len(J))/60));box(v,[p for p,_ in L]);print('round %.0f m, %.1f minutes'%(total,(total/CRUISE+STAND*len(J))/60))
    return r
PLACES={'SA_ST_UNITY':(3525,3646),'SA_ST_MARKET':(2615,4233),'SA_ST_CRANBERRY':(-144,5740),'SA_ST_YELLOW_BELL':(3240,8232),'SA_ST_SOBELL':(4581,7369),'SA_ST_LINDEN':(4665,6875)}
def named(p): return min(PLACES,key=lambda n:math.dist(PLACES[n],p[:2]))
PLATFORM=54.,42.                                                                                                      # metres of platform before and behind the stop; all six lie on the right (run/platforms.py)
def stations(ring,way):
    """trainstationdata and traintrack, both beside the regions in road_nodes.rpf, from VI's own two: ring = [((region, number), place, stop)] in driving order; way(i, j) = place of j among the links of i"""
    import struct;from v2vi import metafile
    n=len(ring);J=[i for i,q in enumerate(ring) if q[2]];o=(J[0]+J[1])//2;P=struct.pack;N=lambda i: P('<HH',*ring[i%n][0]);at=lambda i: P('<4f',*ring[i%n][1],ring[i%n][1][0]);name=lambda i: P('<I',int(h(named(ring[i][1]))[5:],16))
    a,b=(metafile.parse(open('D:/VDLC/run/trst/hash_'+f,'rb').read()) for f in('c9f0b03f6951f160','772a9b22ac7f7ad5'));d=a.blocks[1][1];x=next(d[i:i+64] for i in range(0,len(d),64) if d[i+32:i+36]==P('<I',0x517FAB30));S=b''
    for i in J:
        p,q=ring[i][1],ring[(i+1)%n][1];f=math.dist(p,q);u=[(v-w)/f for v,w in zip(q,p)];S+=at(i)+P('<4f',*u,u[0])+name(i)+bytes((0,1))+x[38:40]+P('<2f',*PLATFORM)+x[48:]
    a.blocks[1][1]=S;a.put(8,P('<HH',len(J),len(J)))
    B=b.blocks;k={c:i for i,(c,_) in enumerate(B)};put=lambda c,v: B[k[c]].__setitem__(1,v)                          # the round begins and ends between two stops, as VI's metro does
    t=B[k[0x0bd917c5]][1][96:192];put(0x0bd917c5,N(o)*2+N(o+1)+N(o-1)+at(o)*2+bytes((way(o,o+1),way(o,o-1)))+t[50:56]+P('<f',round(sum(math.dist(ring[i][1],ring[(i+1)%n][1]) for i in range(n))))+t[60:80]+P('<QHHI',k[0x06267d2f]+1,len(J),len(J),0))
    put(0x06267d2f,b''.join(N(i) for i in sorted(J,key=lambda i:(i-o)%n)));f=B[k[0xa5db1937]][1][-64:];put(0xa5db1937,N(o)+f[4:16]+at(o)+P('<QHHI',k[0x15]+1,1,1,0)+P('<QHHI',k[0x4d68fbe6]+1,2,2,0));put(0x15,P('<I',0))
    f=B[k[0x4d68fbe6]][1][-48:];put(0x4d68fbe6,N(o+1)+f[4:8]+N(o-1)+f[12:24]+N(o-1)+f[28:32]+N(o+1)+f[36:48]);f=B[k[0xf07e2f7d]][1];put(0xf07e2f7d,b''.join(N(i)+f[4:16]+at(i) for i in J))
    r=bytearray(B[b.root-1][1])
    for q,(c,m) in enumerate(((0x0bd917c5,1),(0xa5db1937,1),(0xf07e2f7d,len(J)))): struct.pack_into('<QHHI',r,16*q,k[c]+1,m,m,0)
    B[b.root-1][1]=bytes(r);return [(q,metafile.build(m)) for q,m in(('trainstationdata',a),('traintrack',b))]
def main():
    import subprocess,xml.etree.ElementTree as T
    os.makedirs(OUT,exist_ok=True);a,b=timetable(line());X='D:/VDLC/converter/target/release/openrage-cli.exe'
    for r,n,like in((a,PACK,SRC+'x/hash_2f895fb20cfd2dbd'),(b,'sa_perschars','D:/SADLC/work/life/dataall/hash_2ecbb68a25ad2b5a'),(transport(line()),'sa_transport',SRC+'ptd/hash_896b1598750bc169')):
        T.ElementTree(r).write(OUT+n+'.xml',encoding='UTF-8',xml_declaration=True);q=subprocess.run([X,'meta','from-xml',OUT+n+'.xml',OUT+n,'--like',like],capture_output=True,text=True);print(n,q.returncode,(q.stdout+q.stderr).strip()[-250:],os.path.exists(OUT+n) and os.path.getsize(OUT+n))
    m=open('D:/SADLC/work/life/common/hash_417b854342326d05',encoding='utf-8-sig').read().replace('\r','');m=re.sub(r'([ \t]*</Schedules>)',lambda q: '    <Item>\n      <Name>%s</Name>\n      <Pack>%s</Pack>\n    </Item>\n'%(ROUTE,PACK)+q[1],m,count=1);assert ROUTE in m;open(OUT+'sa_pedschedules.meta','w',encoding='utf-8',newline='\n').write(m);print('list',len(m))
if __name__=='__main__': main()
