"""lists.py: which lists of wished people (desiredpedinfo) does the running game know, and where do they come from? (order `read g+0` first)"""
import sys,struct,re
sys.path[:0]=['D:/VC2VI/pylib','D:/VDLC/ext/v2vi','D:/SADLC/tools']
import mem
m=mem.M();print('base',hex(m.g))
def keys(f): return {int(k,16) for k in re.findall(r'\n    <Key>hash_([0-9A-F]{8})</Key>',open('D:/SADLC/work/life/'+f,encoding='utf8').read())}
V=keys('ai/desiredpedinfohumans.xml');O=keys('pop/new/wishes.xml')
M=m.q(m.g+0x927f7a8);n=m.d(M+0x19c);t=m.q(M+0x1a0);print('manager',hex(M),'registered tables',n,'main map groups',m.d(M+0x118))
def table(c,p,name):
    if not c or c>4096: return print(name,'groups',c)
    b=m.r(p,c*0x710);K=[];gone=0;B=set()
    for g in range(len(b)//0x710):
        for s in range(16):
            if b[g*0x710+s]&0x80: continue
            a=b[g*0x710+16+s*0x70:][:0x70];K.append(struct.unpack_from('<I',a)[0]);x=bool(a[0x48] or a[0x68]&1);gone+=x;B|={K[-1]} if x else set()
    S=set(K);print(name,c,'groups',len(K),'lists; barred',gone,'| of VI humans',len(S&V),'| ours',len(S&O),'| barred of VI',len(B&V),'of ours',len(B&O-V));BAD.update(B)
BAD=set()
for i in range(min(n,16)): table(m.d(t+16*i),m.q(t+16*i+8),'table %d'%i)
table(m.d(M+0x118),m.q(M+0x120),'main')
b=m.r(M+0xd0,0x110);print('\n'.join('%03x '%(0xd0+i)+b[i:i+32].hex(' ',8) for i in range(0,0x110,32)))
print('--- three slots of each table in the game')
print('barred of VI:',' '.join('%08X'%k for k in sorted(BAD&V))[:900])
for i in range(min(n,2)):
    b=m.r(m.q(t+16*i+8),0x710);k=0
    for s in range(16):
        if b[s]&0x80 or k>2: continue
        k+=1;a=b[16+s*0x70:][:0x70];print(i,a.hex(' ',8))
