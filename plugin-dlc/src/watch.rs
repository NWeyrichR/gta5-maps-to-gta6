//! Study: "watch address(hex) 1|0": who writes these four bytes, and from where it was called. The processor's own watch on an address, in every thread; vdlc_crash.txt must be there.
use super::*;
#[repr(C, align(16))]
struct Context([u8; 1232]);
#[repr(C)]
struct Thread { size: u32, usage: u32, id: u32, owner: u32, rest: [u32; 3] }
#[link(name = "kernel32")]
extern "system" {
    fn CreateToolhelp32Snapshot(flags: u32, pid: u32) -> usize;
    fn Thread32First(h: usize, t: *mut Thread) -> i32;
    fn Thread32Next(h: usize, t: *mut Thread) -> i32;
    fn OpenThread(access: u32, inherit: i32, id: u32) -> usize;
    fn SuspendThread(h: usize) -> u32;
    fn ResumeThread(h: usize) -> u32;
    fn GetThreadContext(h: usize, c: *mut Context) -> i32;
    fn SetThreadContext(h: usize, c: *const Context) -> i32;
    fn CloseHandle(h: usize) -> i32;
    fn GetCurrentProcessId() -> u32;
    fn GetCurrentThreadId() -> u32;
}
static SEEN: std::sync::Mutex<Vec<(usize, usize)>> = std::sync::Mutex::new(Vec::new());
pub unsafe fn order(rest: &str) {
    let mut w = rest.split_whitespace();
    let (Some(at), on) = (w.next().and_then(|x| usize::from_str_radix(x, 16).ok()), w.next() != Some("0")) else { return };
    if on { if let Ok(mut s) = SEEN.lock() { s.clear(); } }
    let s = CreateToolhelp32Snapshot(4, 0);
    let (me, pid) = (GetCurrentThreadId(), GetCurrentProcessId());
    let mut t = Thread { size: 28, usage: 0, id: 0, owner: 0, rest: [0; 3] };
    let (mut more, mut n) = (Thread32First(s, &mut t), 0);
    while more != 0 {
        if t.owner == pid && t.id != me {
            let h = OpenThread(0x1A, 0, t.id);
            if h != 0 {
                let mut c = Context([0; 1232]);
                let p = c.0.as_mut_ptr();
                *(p.add(0x30) as *mut u32) = 0x10_0010;
                SuspendThread(h);
                if GetThreadContext(h, &mut c) != 0 {
                    *(p.add(0x48) as *mut u64) = if on { at as u64 } else { 0 };
                    *(p.add(0x68) as *mut u64) = 0;
                    *(p.add(0x70) as *mut u64) = if on { 0xD_0001 } else { 0 };
                    if SetThreadContext(h, &c) != 0 { n += 1; }
                }
                ResumeThread(h);
                CloseHandle(h);
            }
        }
        more = Thread32Next(s, &mut t);
    }
    CloseHandle(s);
    log(&format!("watching {at:x}: {on}, {n} threads"));
}
/// from the crash recorder: one step of the processor's watch
pub unsafe fn hit(ctx: usize, base: usize) -> i32 {
    let r = |o: usize| *((ctx + o) as *const usize);
    let (ip, sp) = (r(0xF8), r(0x98));
    let mut from = Vec::new();
    for k in 0..500 { if let Some(v) = get::<usize>(sp + 8 * k) { if v > base + 0x1000 && v < base + 0x5F4_0000 { from.push(v - base); if from.len() > 39 { break; } } } else { break; } }
    if let Ok(mut s) = SEEN.try_lock() {
        let key = (ip, from.iter().take(6).sum());
        if s.len() < 40 && !s.contains(&key) { s.push(key); log(&format!("WRITTEN before {:x}, value {:?}; task {:x}; stack {}", ip - base, get::<f32>(r(0x48)), get::<usize>(sp + 0x118).unwrap_or(0), from.iter().map(|x| format!("{x:x}")).collect::<Vec<_>>().join(" "))); }
    }
    *((ctx + 0x68) as *mut usize) = 0;
    -1
}
