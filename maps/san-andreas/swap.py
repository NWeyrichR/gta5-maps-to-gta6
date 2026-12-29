"""swap.py name=file …: puts new bodies for entries that are already in the finished pack sa_life.rpf (seconds instead of a whole build)"""
import subprocess,sys,os,shutil
sys.path[:0]=['D:/VDLC/ext/v2vi'];from v2vi.names import key64
X='D:/VDLC/converter/target/release/openrage-cli.exe';G=os.environ.get('GTAVI','C:/GTAVI/')+'game_scarlett_master.exe';P='D:/SADLC/out/sa_life.rpf'
now=P
for i,a in enumerate(sys.argv[1:]):
    n,f=a.split('=',1);o='D:/SADLC/out/swap%d.tmp'%i;r=subprocess.run([X,'rpf9','replace',now,'--entry','0x%016X'%key64(n),'--with',f,'--out',o,'--exe',G],capture_output=True,text=True,env={**os.environ,'OPENRAGE_GTA6_EXE':G})
    print(n,r.returncode,(r.stdout+r.stderr).strip()[-160:])
    if r.returncode: raise SystemExit(1)
    if now!=P: os.remove(now)
    now=o
os.replace(now,P)
