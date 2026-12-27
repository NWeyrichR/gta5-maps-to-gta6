"""kit.py: the parts of v2vi (https://github.com/fastlorenzo/v2vi, MIT) that build VI files, used without its build system.
VI's own pieces are fetched once from the installed game into D:/SADLC/work/vi."""
import sys,os,shutil,struct,zlib
sys.path[:0]=['D:/VDLC/ext/v2vi','D:/SADLC/tools']
from v2vi import task,tables,vi_fetch,vi_body
GAME=os.environ.get('GTAVI','C:/GTAVI/')      # the folder of game_scarlett_master.exe
EXE='D:/VDLC/converter/target/release/openrage-cli.exe'
W='D:/SADLC/work/'
T='D:/VDLC/ext/v2vi/tables/'
class Kit(task.Job):
    """a Job whose inputs are plain paths; made anew in an empty folder of ours under D:/SADLC/work"""
    def __init__(s,name,inputs=None,params=None):
        d=os.path.normpath(W+'jobs/'+name)
        if os.path.isdir(d): shutil.rmtree(d)
        os.makedirs(d)
        I={k:os.path.abspath(v) for k,v in (inputs or {}).items()};I['game_scarlett_master.exe']=os.path.abspath(GAME+'game_scarlett_master.exe')
        super().__init__(d,'sa',task.Task(name,None,params=params),I,{},{'openrage':EXE})
    def table(s,n): return T+n
    def _check_argument(s,a): pass
def piece(n): return W+'vi/'+n
def fetch(want):
    rows=[r for r in tables.read_file(T+'vi-pieces.tsv') if r['id'] in want and r['kind']!=vi_fetch.WHOLE]
    rows=[r for r in rows if not any(os.path.exists(piece(r['id']+e)) for e in('.bin','.png'))]
    if not rows: return
    j=Kit('fetch',{a:GAME+a for a in {r['archive'] for r in rows}},rows)
    vi_fetch.fetch(j);os.makedirs(W+'vi',exist_ok=True)
    for f in os.listdir(j.folder+'/out'): shutil.copyfile(j.folder+'/out/'+f,piece(f))
if __name__=='__main__':
    import time;t=time.time()
    ids=[r['id'] for r in tables.read_file(T+'vi-pieces.tsv')]
    fetch({i for i in ids if i in('host','map-types-template','map-data-template','bound-template','record-schema','list-donor') or i.startswith(('material-','texture-','list-drawable'))})
    print(sorted(os.listdir(W+'vi')),round(time.time()-t),'s')
