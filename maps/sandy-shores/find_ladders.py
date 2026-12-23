"""find_ladders.py archive start stop: map-types resources holding a ladder extension (template = joaat of a name of ladders.meta) -> out/ladders/<offset>.sys, with the record printed"""
import sys,re,os,struct
sys.path.insert(0,'D:/VC2VI/tools');sys.path.insert(0,'D:/SANDY/tools');from carve_meta import zhead,read_resource;from make_test_zmap import joaat
A,a,b=sys.argv[1],int(sys.argv[2],16),int(sys.argv[3],16);T={n:struct.pack('<I',joaat(n.lower())) for n in('RungLadder','RungLadder_AllowBehind','Embedded_RungLadder','Pool/Marina_StepLadder','Ladder_Moocher')};KEY=struct.pack('<I',0xD98BB561);size=os.path.getsize(A);n=k=0;os.makedirs('D:/SANDY/out/ladders',exist_ok=True)
with open(A,'rb') as f:
    pos=a
    while pos<min(b,size):
        f.seek(pos);buf=f.read(1<<26)
        if not buf: break
        for i in range(0,len(buf)-32,4096):
            if any(buf[i:i+16]) or not zhead(buf[i+16:i+18]): continue
            try: s=read_resource(f,pos+i,size)[0]
            except Exception: continue
            if KEY not in s: continue
            n+=1
            for t,h in T.items():
                o=s.find(h)
                while o>=0:
                    if o%4==0:
                        k+=1;print(hex(pos+i),t,hex(o),flush=True);open(f'D:/SANDY/out/ladders/{pos+i:012x}.sys','wb').write(s)
                        for q in range(max(0,(o&~15)-0x50),(o&~15)+0x20,16): print('   ',hex(q),s[q:q+16].hex(' ',4),[round(x,3) if 1e-4<abs(x)<1e5 else 0 for x in struct.unpack('<4f',s[q:q+16])])
                    o=s.find(h,o+1)
        pos+=len(buf)
        if k>=int(sys.argv[4]) : break
print('types files',n,'ladders',k,hex(pos))
