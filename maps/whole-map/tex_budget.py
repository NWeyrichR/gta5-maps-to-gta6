"""tex_budget.py [times]: the two limits of the game's texture streaming, live: textures in use / most (image+0x9C3E118 / +0x9C3E11C) memory in use / most (+0x98D26D8 / +0x9C3E060) and the byte counters +0x9C3E120.. (MB)"""
import sys,time;sys.path.insert(0,'D:/GTAV/tools');import gmem
G=gmem.Game();B=G.base
for _ in range(int(sys.argv[1]) if len(sys.argv)>1 else 1):
    c=G.u('2I',B+0x9C3E118);b=G.u('10q',B+0x9C3E120);m=[(G.u('Q',B+a) or (0,))[0]>>20 for a in(0x98D26D8,0x9C3E060)];print(time.strftime('%T'),'textures',c,'memory MB',m,'levels',[x>>20 for x in b]);time.sleep(1)
P=G.u('Q',B+0x98D26A0)[0];q=G.u('2Q8I',P);print('tracked textures: used',q[6-0+0] if 0 else G.u('I',P+0x10)[0],'of',G.u('I',P+0xC)[0],'| table',G.u('2I',B+0x98D26C0))
