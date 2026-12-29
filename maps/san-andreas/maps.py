"""maps.py file [slot size hex]: is a PSO file's map laid out as the game looks it up? 16 slots to a group: byte i of the head = low 7 bits of key i (0x80 = empty), group = key>>7 & (groups-1)"""
import sys,struct,collections
sys.path[:0]=['D:/VC2VI/pylib','D:/VDLC/ext/v2vi']
from v2vi import regions
def check(f,slot):
    d=regions.parse(open(f,'rb').read());G=16+16*slot
    for i,(k,b) in enumerate(d.blocks):
        if len(b)<G or len(b)%G: continue
        n=len(b)//G;good=bad=0;full=0;ok=True;h=collections.Counter()
        for g in range(n):
            c=b[g*G:g*G+16]
            for s in range(16):
                key=struct.unpack_from('<I',b,g*G+16+s*slot)[0];h[c[s]>>7]+=1
                if c[s]&0x80: continue
                if c[s]!=key&0x7f: ok=False
                good+=(key>>7)&(n-1)==g;bad+=(key>>7)&(n-1)!=g
        print(f,'block',i,'%08X'%k,n,'groups; control bytes right',ok,'; in own group',good,'elsewhere',bad,'empty',h[1])
if __name__=='__main__':
    for f in sys.argv[2:]: check(f,int(sys.argv[1],16))
