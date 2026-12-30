"""shadercmp.py <VI body> <our stored model>: which numbers of the shaders differ, every VI shader against each of ours with the same effect"""
import re,sys,subprocess
sys.path[:0]=['D:/SADLC/tools']
import vicut
def P(t):
    o={};s=None
    for l in t.split('\n'):
        m=re.match(r'\s+shader (\d+)\s+hash_(\w+)',l)
        if m: s=(m[1],m[2]);o[s]={};continue
        m=re.match(r'\s+(constant|texture \d+)\s+(\S+): (.*)',l)
        if m and s: o[s][m[2]]=re.sub(r'.*?\[','[',m[3])
    return o
a=vicut.go(sys.argv[1])[1];b=subprocess.run([vicut.X,'rpf','scan-open',sys.argv[2],'0'],capture_output=True,text=True,errors='replace').stdout
for t in (a,b): print('\n'.join(l[:190] for l in t.split('\n') if re.search(r'  shader \d|geometry \d|drawable  ',l)));print('--')
A,B=P(a),P(b)
for q,x in A.items():
    for r,y in B.items():
        if q[1]==r[1]:
            print('VI',q,'ours',r)
            for k in sorted(set(x)|set(y)):
                if x.get(k)!=y.get(k): print('  ',k,x.get(k),'|',y.get(k))
