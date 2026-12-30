"""vicut.py body ...: finds where a body taken out of the game's archives changes from its first block to the second, writes <body>.rsc as openRAGE reads it, and shows it"""
import sys,struct,subprocess,os
from concurrent.futures import ThreadPoolExecutor
from v2vi import vi_body
RANGE=3000
BIG=131072                                              # the second part again falls into blocks of this size
X='D:/VDLC/converter/target/release/openrage-cli.exe'
def cut(b,c): return [b[:c]]+[b[o:min(o+BIG,len(b))] for o in range(c,len(b),BIG)]
def go(f):
    b=open(f,'rb').read();m=0
    for o in range(0,len(b)-7,8):
        v,=struct.unpack_from('<Q',b,o)
        if v>>28==5 and (v&0xfffffff)<len(b): m=max(m,v&0xfffffff)
    def t(c):
        p='%s.%d.try'%(f,c);open(p,'wb').write(vi_body.stored(cut(b,c)));r=subprocess.run([X,'rpf','scan-open',p,'0'],capture_output=True,text=True);os.remove(p);s=r.stdout+r.stderr
        return c,None if 'error:' in s else s
    with ThreadPoolExecutor(6) as ex:
        for c,s in ex.map(t,range((m+16)//16*16,min(len(b),m+RANGE),16)):
            if s: open(f+'.rsc','wb').write(vi_body.stored(cut(b,c)));return c,'\n'.join(l for l in s.split('\n') if 'INFO' not in l)
    return m,'no cut found'
if __name__=='__main__':
    for f in sys.argv[1:]: c,s=go(f);print('==',f.split('/')[-1],'cut',c);print(s[:3000])
