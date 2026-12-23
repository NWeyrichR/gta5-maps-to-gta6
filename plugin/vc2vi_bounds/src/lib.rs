//! vc2vi_bounds: grows the culling box and sphere of chosen models' infos, so a big drawable put in
//! place of a small stock prop is not culled by the stock prop's tiny box.
//!
//! Plain ASI (VISE loads it with LoadLibrary). A thread finds the game image (build 1.0.2.1, by PE
//! timestamp), then every second looks up each model of `vc2vi_bounds.txt` (next to this file):
//!     <model key hex>  <min x y z>  <max x y z>
//! and writes that box (info +0x30 / +0x40) and the matching sphere (info +0x20) once, as soon as the
//! model's info exists, which for a stock prop is long before any object of it is made.
//! Model table layout and RVAs from FasterMP (mods/sixm/src/own_models/bounds.rs).
//! Writes a log `vc2vi_bounds.log` next to the DLL.
use std::ffi::c_void;
use std::fs::OpenOptions;
use std::io::Write;
use std::path::PathBuf;

const PE_TIMESTAMP: u32 = 0x6AF7_83D4; // game_scarlett_master.exe 1.0.2.1
const MODELS: usize = 0x76D_5CD0;
const MODEL_TABLE: usize = 0x76D_5C98;

#[repr(C)]
struct MemInfo {
    base: usize,
    alloc_base: usize,
    alloc_protect: u32,
    partition: u16,
    size: usize,
    state: u32,
    protect: u32,
    kind: u32,
}

extern "system" {
    fn VirtualQuery(addr: *const c_void, info: *mut MemInfo, len: usize) -> usize;
    fn GetModuleFileNameW(module: *mut c_void, buf: *mut u16, len: u32) -> u32;
    fn GetModuleHandleExW(flags: u32, name: *const u16, module: *mut *mut c_void) -> i32;
}

const MEM_COMMIT: u32 = 0x1000;
const PAGE_GUARD: u32 = 0x100;
const PAGE_NOACCESS: u32 = 0x01;

fn query(at: usize) -> Option<MemInfo> {
    let mut m: MemInfo = unsafe { std::mem::zeroed() };
    let n = unsafe { VirtualQuery(at as *const c_void, &mut m, std::mem::size_of::<MemInfo>()) };
    (n != 0).then_some(m)
}

fn readable(at: usize, len: usize) -> bool {
    let mut p = at;
    let end = at.saturating_add(len);
    while p < end {
        let Some(m) = query(p) else { return false };
        if m.state != MEM_COMMIT || m.protect & (PAGE_GUARD | PAGE_NOACCESS) != 0 || m.protect == 0 {
            return false;
        }
        p = m.base + m.size;
    }
    true
}

fn writable(at: usize, len: usize) -> bool {
    // PAGE_READWRITE 0x04, PAGE_WRITECOPY 0x08, PAGE_EXECUTE_READWRITE 0x40, PAGE_EXECUTE_WRITECOPY 0x80
    readable(at, len) && query(at).is_some_and(|m| m.protect & 0xCC != 0)
}

fn get<T: Copy>(at: usize) -> Option<T> {
    readable(at, std::mem::size_of::<T>()).then(|| unsafe { (at as *const T).read_unaligned() })
}

fn ptr(at: usize) -> Option<usize> {
    get::<usize>(at).filter(|p| *p > 0x1_0000 && *p < 0x7FFF_FFFF_FFFF)
}

/// The game image: a region that is the start of its allocation, holds "MZ" and a PE header whose
/// timestamp is the 1.0.2.1 build's.
fn find_game() -> Option<usize> {
    let mut p: usize = 0x1_0000;
    while p < 0x7FFF_FFFF_0000 {
        let m = query(p)?;
        if m.state == MEM_COMMIT && m.base == m.alloc_base && get::<u16>(m.base) == Some(0x5A4D) {
            if let Some(pe) = get::<u32>(m.base + 0x3C) {
                let pe = m.base + pe as usize;
                if get::<u32>(pe) == Some(0x4550) && get::<u32>(pe + 8) == Some(PE_TIMESTAMP) {
                    return Some(m.base);
                }
            }
        }
        p = m.base + m.size.max(0x1000);
    }
    None
}

fn index_of(base: usize, key: u64) -> Option<u32> {
    let s = base + MODELS;
    let n = u64::from(get::<u32>(s + 4)?);
    if n == 0 {
        return None;
    }
    let bucket = s + 8 + 0x58 * (key % n) as usize;
    let count = get::<u32>(bucket + 4)? as usize;
    let keys = ptr(bucket + 8)?;
    let indices = ptr(bucket + 0x18)?;
    (0..count.min(4096))
        .find(|i| get::<u64>(keys + i * 8) == Some(key))
        .and_then(|i| get::<u32>(indices + i * 4))
}

fn info(base: usize, index: u32) -> Option<usize> {
    let t = base + MODEL_TABLE;
    let data = ptr(t)?;
    let stride = get::<u32>(t + 8)? as usize;
    let bits = ptr(t + 0x28)?;
    let i = (index & 0x3F_FFFF) as usize;
    if i == 0x3F_FFFF || get::<u8>(bits + (i >> 3))? & (1 << (i & 7)) == 0 {
        return None;
    }
    ptr(data + stride * i)
}

struct Target {
    key: u64,
    low: [f32; 3],
    high: [f32; 3],
    done: bool,
}

fn here() -> PathBuf {
    let mut module: *mut c_void = std::ptr::null_mut();
    // GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | UNCHANGED_REFCOUNT
    unsafe { GetModuleHandleExW(0x4 | 0x2, here as *const u16, &mut module) };
    let mut buf = [0u16; 1024];
    let n = unsafe { GetModuleFileNameW(module, buf.as_mut_ptr(), buf.len() as u32) } as usize;
    let p = PathBuf::from(String::from_utf16_lossy(&buf[..n]));
    p.parent().map(|d| d.to_path_buf()).unwrap_or_default()
}

fn log(dir: &PathBuf, msg: &str) {
    if let Ok(mut f) = OpenOptions::new().create(true).append(true).open(dir.join("vc2vi_bounds.log")) {
        let _ = writeln!(f, "{msg}");
    }
}

fn load_targets(dir: &PathBuf) -> Vec<Target> {
    let text = std::fs::read_to_string(dir.join("vc2vi_bounds.txt")).unwrap_or_default();
    let mut out = Vec::new();
    for line in text.lines() {
        let line = line.split('#').next().unwrap_or("").trim();
        let f: Vec<&str> = line.split_whitespace().collect();
        if f.len() != 7 {
            continue;
        }
        let Ok(key) = u64::from_str_radix(f[0].trim_start_matches("0x"), 16) else { continue };
        let v: Vec<f32> = f[1..].iter().filter_map(|x| x.parse().ok()).collect();
        if v.len() == 6 {
            out.push(Target { key, low: [v[0], v[1], v[2]], high: [v[3], v[4], v[5]], done: false });
        }
    }
    out
}

fn hex(at: usize, len: usize) -> String {
    (0..len / 4)
        .map(|i| match get::<u32>(at + 4 * i) {
            Some(w) => format!("{w:08x}"),
            None => "????????".into(),
        })
        .collect::<Vec<_>>()
        .join(" ")
}

fn apply(dir: &PathBuf, base: usize, t: &mut Target) {
    let Some(index) = index_of(base, t.key) else { return };
    let Some(inf) = info(base, index) else { return };
    let old: [f32; 12] = match get(inf + 0x20) {
        Some(v) => v,
        None => return,
    };
    log(dir, &format!("{:016x}: index {index} info {inf:#x}", t.key));
    for row in 0..12 {
        log(dir, &format!("  +{:02x}: {}", row * 0x10, hex(inf + row * 0x10, 0x10)));
    }
    // Sanity: the stock box (min +0x30, max +0x40) must be a real box before anything is written.
    let (lo, hi) = ([old[4], old[5], old[6]], [old[8], old[9], old[10]]);
    if (0..3).any(|a| !lo[a].is_finite() || !hi[a].is_finite() || lo[a] > hi[a]) || !old[3].is_finite() {
        log(dir, "  box at +0x30 does not look like a box: left alone");
        t.done = true;
        return;
    }
    if !writable(inf + 0x20, 0x30) {
        log(dir, "  not writable: left alone");
        t.done = true;
        return;
    }
    let c = [0, 1, 2].map(|a| (t.low[a] + t.high[a]) / 2.0);
    let r = (0..3).map(|a| (t.high[a] - t.low[a]).powi(2)).sum::<f32>().sqrt() / 2.0;
    unsafe {
        let w = |off: usize, v: f32| ((inf + off) as *mut f32).write_unaligned(v);
        for a in 0..3 {
            w(0x30 + 4 * a, t.low[a]);
            w(0x40 + 4 * a, t.high[a]);
            w(0x20 + 4 * a, c[a]);
        }
        w(0x2C, r);
    }
    log(dir, &format!("  box {:?} {:?} -> {:?} {:?}, sphere r {} -> {r}", lo, hi, t.low, t.high, old[3]));
    t.done = true;
}

fn run() {
    let dir = here();
    log(&dir, "vc2vi_bounds: started");
    let mut targets = load_targets(&dir);
    log(&dir, &format!("{} model(s) in vc2vi_bounds.txt", targets.len()));
    let base = loop {
        if let Some(b) = find_game() {
            break b;
        }
        std::thread::sleep(std::time::Duration::from_secs(2));
    };
    log(&dir, &format!("game image at {base:#x}"));
    let mut ticks = 0u32;
    loop {
        std::thread::sleep(std::time::Duration::from_secs(1));
        for t in targets.iter_mut().filter(|t| !t.done) {
            apply(&dir, base, t);
        }
        ticks += 1;
        if ticks % 120 == 0 {
            let left = targets.iter().filter(|t| !t.done).count();
            if left > 0 {
                log(&dir, &format!("{left} model(s) still not found"));
            }
        }
        if targets.iter().all(|t| t.done) {
            log(&dir, "all models done");
            return;
        }
    }
}

#[no_mangle]
#[allow(non_snake_case)]
pub extern "system" fn DllMain(_module: *mut c_void, reason: u32, _reserved: *mut c_void) -> i32 {
    if reason == 1 {
        std::thread::spawn(run);
    }
    1
}
