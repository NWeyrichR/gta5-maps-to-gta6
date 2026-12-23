"""check_zdr.py files...: every built file is whole: header, one complete deflate stream, pages as large as the header says. Exit 1 if not."""
import os, struct, sys, zlib
from concurrent.futures import ProcessPoolExecutor
def one(f):
    try:
        d = open(f, 'rb').read()
        if d[:4] != b'RSC8': return f, 'magic'
        o = zlib.decompressobj(-15); n = 0; b = o.decompress(d[16:]); n = len(b)
        if not o.eof: return f, 'stream cut'
        a, c = struct.unpack_from('<2I', d, 8); want = (a & 0x7ffffff0) + (c & 0x7ffffff0)
        if want and want != n: return f, f'pages {want} != {n}'
        return (f, None) if n >= 0x100 else (f, 'empty')
    except Exception as e: return f, repr(e)
if __name__ == '__main__':
    F = [f for a in sys.argv[1:] for f in (sorted(os.path.join(a, x) for x in os.listdir(a) if x.endswith(('.zdr', '.zdd'))) if os.path.isdir(a) else [a])]
    with ProcessPoolExecutor(int(os.environ.get('JOBS', 6))) as p: R = [r for r in p.map(one, F, chunksize=8) if r[1]]
    for f, e in R: print(os.path.basename(f), e)
    print(len(F), 'files,', len(R), 'bad', sum(os.path.getsize(f) for f in F) >> 20, 'MB'); sys.exit(bool(R))
