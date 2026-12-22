"""Static disassembly that follows jumps and names rip-relative targets. Usage: sdis.py n rva [rva...]"""
import struct, sys, re, capstone
sys.path.insert(0, 'D:/VC2VI/tools')
from dis_at import sections
d = open('C:/Users/nic/Documents/GTAVI/game_scarlett_master.exe', 'rb').read(); b, s = sections(d)
r2o = lambda r: next(raw + r - va for n, va, vs, raw, rs in s if va <= r < va + vs)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
def dis(r, n, hop=3):
    print('==', hex(r))
    for i in md.disasm(d[r2o(r):r2o(r) + n * 9], r):
        q = re.search(r'rip ([+-]) (0x[0-9a-f]+|\d+)', i.op_str); x = ''
        if q: x = ' ; %x' % (i.address + i.size + int(q[1] + q[2], 0))
        print(f'  {i.address:x} {i.mnemonic} {i.op_str}{x}'); n -= 1
        if n <= 0 or i.mnemonic in ('ret', 'int3'): break
        if i.mnemonic == 'jmp' and i.op_str.startswith('0x') and hop and not r <= int(i.op_str, 16) < r + 4000:
            return dis(int(i.op_str, 16), n, hop - 1)
if __name__ == '__main__':
    for a in sys.argv[2:]: dis(int(a, 16), int(sys.argv[1]))
