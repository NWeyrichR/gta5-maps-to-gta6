"""heads.py: copies every package table the running game holds in memory (they start with 9FPR) to work/ped/tables. Reads only."""
import ctypes as C,ctypes.wintypes as W,struct,subprocess,sys,time,hashlib
import numpy as np
k=C.WinDLL('kernel32',use_last_error=True);k.OpenProcess.restype=W.HANDLE
class I(C.Structure): _fields_=[('base',C.c_ulonglong),('ab',C.c_ulonglong),('ap',W.DWORD),('p',W.DWORD),('size',C.c_ulonglong),('state',W.DWORD),('prot',W.DWORD),('type',W.DWORD),('q',W.DWORD)]
k.VirtualQueryEx.argtypes=[W.HANDLE,C.c_ulonglong,C.POINTER(I),C.c_size_t];k.ReadProcessMemory.argtypes=[W.HANDLE,C.c_ulonglong,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)]
def spaces(h):
    a=0;i=I()
    while k.VirtualQueryEx(h,a,C.byref(i),C.sizeof(i)):
        if i.state==0x1000 and i.prot&0xEE and not i.prot&0x100: yield i.base,i.size
        a=i.base+i.size
i_skip=lambda a,s: False
def read(h,a,n):
    b=C.create_string_buffer(n);g=C.c_size_t();k.ReadProcessMemory(h,a,b,n,C.byref(g));return b.raw[:g.value]
if __name__=='__main__':
    h=k.OpenProcess(0x410,False,int(sys.argv[1]));t=time.time();n=0;seen=set();tot=0
    for a,s in spaces(h):
        if s>1<<30 or i_skip(a,s): continue
        for o in range(0,s,1<<24):
            b=read(h,a+o,min(s-o,(1<<24)+64));tot+=len(b);q=b.find(b'9FPR')
            while q>=0:
                if q+16<=len(b):
                    size,first=struct.unpack_from('<II',b,q+4)
                    if 64<first<=size<0x4000000:
                        d=read(h,a+o+q,size);x=hashlib.md5(d[:first]).hexdigest()
                        if x not in seen: seen.add(x);open('D:/SADLC/work/ped/tables/%04d_%x.bin'%(n,a+o+q),'wb').write(d);n+=1
                q=b.find(b'9FPR',q+4)
    print("tables",n,'memory read',tot>>20,'MB',round(time.time()-t),'s')
