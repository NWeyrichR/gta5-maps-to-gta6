//! vdlc: study of the DLC loader that GTA VI (1.0.2.1) still has from GTA V.
//! Writes what the game opens as a package or as DLC to vdlc.log and copies the headers and lists to the folder in vdlc.txt.
use std::ffi::c_void;
use std::fs::OpenOptions;
use std::io::Write;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering::Relaxed};

const PE_TIMESTAMP: u32 = 0x6AF7_83D4;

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
    fn GetModuleHandleW(name: *const u16) -> usize;
    fn ReadProcessMemory(process: isize, at: usize, to: *mut c_void, len: usize, done: *mut usize) -> i32;
    fn VirtualQuery(addr: *const c_void, info: *mut MemInfo, len: usize) -> usize;
    fn GetModuleFileNameW(module: *mut c_void, buf: *mut u16, len: u32) -> u32;
    fn VirtualAlloc(at: usize, size: usize, kind: u32, protect: u32) -> usize;
    fn VirtualProtect(at: usize, size: usize, protect: u32, old: *mut u32) -> i32;
    fn FlushInstructionCache(process: isize, at: usize, size: usize) -> i32;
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
    // a copy by the system: it fails on bad memory instead of a fault, and takes about a microsecond. VirtualQuery instead takes many milliseconds
    // under the Native engine, whose memory is one huge region
    let (mut v, mut n) = (std::mem::MaybeUninit::<T>::uninit(), 0usize);
    unsafe { (ReadProcessMemory(-1, at, v.as_mut_ptr() as *mut c_void, std::mem::size_of::<T>(), &mut n) != 0 && n == std::mem::size_of::<T>()).then(|| v.assume_init()) }
}

fn ptr(at: usize) -> Option<usize> {
    get::<usize>(at).filter(|p| *p > 0x1_0000 && *p < 0x7FFF_FFFF_FFFF)
}

/// The game image: a region that is the start of its allocation, holds "MZ" and a PE header whose
/// timestamp is the 1.0.2.1 build's.
fn find_game() -> Option<usize> {
    // the Native engine: the game is the program itself
    let me = unsafe { GetModuleHandleW(std::ptr::null()) };
    if get::<u32>(me + 0x3C).and_then(|pe| get::<u32>(me + pe as usize + 8)) == Some(PE_TIMESTAMP) { return Some(me); }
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

fn here() -> PathBuf {
    let mut module: *mut c_void = std::ptr::null_mut();
    // GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | UNCHANGED_REFCOUNT
    unsafe { GetModuleHandleExW(0x4 | 0x2, here as *const u16, &mut module) };
    let mut buf = [0u16; 1024];
    let n = unsafe { GetModuleFileNameW(module, buf.as_mut_ptr(), buf.len() as u32) } as usize;
    let p = PathBuf::from(String::from_utf16_lossy(&buf[..n]));
    p.parent().map(|d| d.to_path_buf()).unwrap_or_default()
}

unsafe fn lead(base: usize, rva: usize, first: &[u8], to: usize, way_on: &AtomicUsize) -> Result<(), &'static str> {
    let at = base + rva;
    if (0..first.len()).any(|k| get::<u8>(at + k) != Some(first[k])) {
        return Err("the function looks different");
    }
    // within reach of a five-byte jump
    let page = (1..0x700).map(|k| VirtualAlloc((base & !0xFFFF) - k * 0x10_0000, 0x1000, 0x3000, 0x40)).find(|p| *p != 0).ok_or("no room near the game")?;
    let far = |at: usize, to: usize| {
        (at as *mut [u8; 6]).write([0xFF, 0x25, 0, 0, 0, 0]); // jmp [rip+0]; address
        ((at + 6) as *mut usize).write_unaligned(to);
    };
    far(page, to);
    std::ptr::copy_nonoverlapping(first.as_ptr(), (page + 0x20) as *mut u8, first.len());
    far(page + 0x20 + first.len(), at + first.len());
    way_on.store(page + 0x20, Relaxed);
    let mut word = get::<u64>(at).ok_or("unreadable")?.to_le_bytes();
    word[0] = 0xE9;
    word[1..5].copy_from_slice(&((page as i64 - at as i64 - 5) as i32).to_le_bytes());
    let mut old = 0;
    if VirtualProtect(at, 8, 0x40, &mut old) == 0 {
        return Err("the function cannot be written");
    }
    (*(at as *const AtomicU64)).store(u64::from_le_bytes(word), std::sync::atomic::Ordering::SeqCst); // 8 aligned bytes at once
    VirtualProtect(at, 8, old, &mut old);
    FlushInstructionCache(-1, at, 8);
    Ok(())
}


static BASE: AtomicUsize = AtomicUsize::new(0);
static COUNT: AtomicUsize = AtomicUsize::new(0);
fn log(msg: &str) {
    if let Ok(mut f) = OpenOptions::new().create(true).append(true).open(here().join("vdlc.log")) {
        let _ = writeln!(f, "{msg}");
    }
}
/// Copies of everything only while the game is studied: that is when vdlc.txt names a folder for them
fn study() -> bool {
    static ON: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *ON.get_or_init(|| !out().as_os_str().is_empty())
}
fn out() -> PathBuf {
    PathBuf::from(std::fs::read_to_string(here().join("vdlc.txt")).unwrap_or_default().trim())
}
fn cstr(at: usize) -> String {
    (0..260).map_while(|k| get::<u8>(at + k).filter(|c| *c != 0)).map(|c| c as char).collect()
}
/// The game's string: 16 bytes, text inside while the top bit of the last byte is set, else a pointer.
fn text(at: usize) -> String {
    if get::<u8>(at + 15).unwrap_or(0) & 0x80 != 0 { cstr(at) } else { ptr(at).map(cstr).unwrap_or_default() }
}
fn save(name: &str, b: &[u8]) {
    if !study() { return; }
    let n: String = name.chars().map(|c| if c.is_ascii_alphanumeric() || "._-".contains(c) { c } else { '~' }).collect();
    let _ = std::fs::write(out().join(n), b);
}
/// Reads a whole file through the game's devices (device by path, +0x168 attributes, +0x18 size, +0x28 open, +0x60 read, +0x90 close).
unsafe fn read(path: &str) -> Option<Vec<u8>> {
    let base = BASE.load(Relaxed);
    let p = format!("{path}\0");
    let device: extern "system" fn(*const u8, u8) -> usize = std::mem::transmute(base + 0x96_8480);
    let d = device(p.as_ptr(), 1);
    let vt = ptr(d)?;
    let attr: extern "system" fn(usize, *const u8) -> u32 = std::mem::transmute(ptr(vt + 0x168)?);
    if attr(d, p.as_ptr()) == u32::MAX {
        return None;
    }
    let open: extern "system" fn(usize, *const u8, u8) -> isize = std::mem::transmute(ptr(vt + 0x20)?);
    let h = open(d, p.as_ptr(), 1);
    if h == -1 {
        return None;
    }
    let next: extern "system" fn(usize, isize, *mut u8, i32) -> i32 = std::mem::transmute(ptr(vt + 0x50)?);
    let mut all = Vec::new();
    let mut part = vec![0u8; 0x10000];
    while all.len() < 0x200_0000 {
        let n = next(d, h, part.as_mut_ptr(), part.len() as i32);
        if n <= 0 {
            break;
        }
        all.extend_from_slice(&part[..n as usize]);
    }
    let close: extern "system" fn(usize, isize) -> i32 = std::mem::transmute(ptr(vt + 0x88)?);
    close(d, h);
    Some(all)
}
fn copy(path: &str) {
    match unsafe { read(path) } {
        Some(b) => {
            log(&format!("  file {path}: {} bytes {:02x?}", b.len(), &b[..b.len().min(24)]));
            save(path, &b);
        }
        None => log(&format!("  file {path}: not there")),
    }
}

static PACK_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn pack(this: usize, info: usize, kind: u32, mem: usize, head: usize, flag: u8) -> usize {
    let go: extern "system" fn(usize, usize, u32, usize, usize, u8) -> usize = std::mem::transmute(PACK_ON.load(Relaxed));
    let r = go(this, info, kind, mem, head, flag);
    let n = COUNT.fetch_add(1, Relaxed);
    let ok = get::<usize>(this + 8).unwrap_or(0) != 0;
    if !study() {
        let h = ptr(this + 0x18).unwrap_or(0);
        if !ok || get::<u64>(h + 0x10) == Some(0) { log(&format!("package {n} '{}' ok {ok} kind {kind}", text(info + 0x38))); }
        return r;
    }
    if n < 6000 {
        let h = ptr(this + 0x18).unwrap_or(0);
        let w: Vec<String> = (0..12).map(|k| format!("{:x}", get::<u32>(h + 4 * k).unwrap_or(0))).collect();
        log(&format!("package {n} '{}' ok {ok} kind {kind} flags {:x} at {:x} size {:x} head {}", text(info + 0x38), get::<u8>(info + 8).unwrap_or(0), get::<u64>(info + 0x20).unwrap_or(0), get::<u64>(info + 0x28).unwrap_or(0), w.join(" ")));
        let size = get::<u32>(h + 4).unwrap_or(0) as usize;
        if n < 6000 && size > 0 && size < 0x800000 && readable(h, size) {
            save(&format!("head_{n:04}_{}.bin", text(info + 0x38)), std::slice::from_raw_parts(h as *const u8, size));
            let (t, all) = (ptr(this + 0x20).unwrap_or(0), get::<u32>(h + 8).unwrap_or(0) as usize);
            if t != 0 && size > all && readable(t, size - all) {
                save(&format!("tail_{n:04}_{}.bin", text(info + 0x38)), std::slice::from_raw_parts(t as *const u8, size - all));
            }
        }
    }
    r
}
// The signature check, 0x28CE530 (reader): reader +8 -> header, +0x10 -> chunk list {u16 id, u16, u32 place}. A package of ours
// has 0 in the u64 at +0x10 of the header; all 587 packages of the game that were looked at have a number there, so those are still checked.
static SIGNED_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn signed(reader: usize) -> u8 {
    let head = *((reader + 8) as *const usize);
    if head != 0 && *((head + 0x10) as *const u64) == 0 {
        log(&format!("a package of ours, {} files", *((head + 0x24) as *const u32)));
        return 1;
    }
    let go: extern "system" fn(usize) -> u8 = std::mem::transmute(SIGNED_ON.load(Relaxed));
    go(reader)
}
/// Where the second part of a table lies: the game's own way to a cell (method +0x3F8: attribute, row) gives the address of one map record;
/// the number of that cell stands in the index table at the start of the part, so only the true start fits for every row asked.
unsafe fn second(this: usize, h: usize, all: usize, size: usize) -> Option<usize> {
    const RECORD: u64 = 0x5A9C_2ED4_8D5E_0959;
    let (n, meta) = (get::<u16>(h + 0x1A)? as usize, get::<u32>(h + 0x1C)? as usize);
    let (cols, outer, rows, w) = (get::<u16>(h + 0x20)? as usize, get::<u16>(h + 0x22)? as usize, get::<u32>(h + 0x24)? as usize, get::<u8>(h + 0x2C)? as usize);
    let at = (0x40 + ((8 * n + 15) & !15) + meta + 15) & !15;
    let (mut slot, mut found) = (0, None);
    for i in 0..cols {
        let c = h + at + 24 * i;
        if get::<u32>(c + 16)? >> 16 == 0 { continue; }
        if get::<u64>(c)? == RECORD { found = Some((slot, get::<u32>(c + 8)? as usize, get::<u32>(c + 12)? as usize)); }
        slot += 1;
    }
    let (slot, count, off) = found?;
    let vt = ptr(this)?;
    let pack: extern "system" fn(usize) -> u32 = std::mem::transmute(ptr(vt + 0x3D0)?);
    let cell: extern "system" fn(usize, u64, u32) -> usize = std::mem::transmute(ptr(vt + 0x3F8)?);
    let id = pack(this) << 16;
    let start = (outer * rows * w + 7) & !7;
    let seen: Vec<(usize, usize)> = (0..rows.min(0xFFFF)).filter_map(|r| { let p = cell(this, RECORD, id | r as u32); if p != 0 { Some((r, p)) } else { None } }).take(12).collect();
    let (r0, p0) = *seen.first()?;
    let number = |t: usize, r: usize| { let q = t + (r * outer + slot) * w; if w == 1 { get::<u8>(q).map(|x| x as usize) } else { get::<u16>(q).map(|x| x as usize) } };
    let t = (0..count).map(|k| p0.wrapping_sub(start + off + 8 * k)).find(|&t| number(t, r0) == Some((p0 - t - start - off) / 8) && seen.iter().all(|&(r, p)| number(t, r).map_or(false, |k| t + start + off + 8 * k == p)));
    if t.is_none() { log(&format!("  second part not found, {} rows asked", seen.len())); }
    t.filter(|&t| readable(t, size - all))
}
// 0x3E5BA20 (package): reads the rows of a package into the map stores; the whole table is still in memory here
static ROWS_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn rows(this: usize) -> usize {
    let is_head = |p: usize| get::<u32>(p) == Some(0x5250_4639);
    let mut at = None;
    for k in 0..64 {
        let Some(p) = ptr(this + 8 * k) else { continue };
        if is_head(p) { at = Some((this, 8 * k)); break; }
        if let Some(j) = (0..12).find(|&j| ptr(p + 8 * j).map_or(false, is_head)) { at = Some((p, 8 * j)); break; }
    }
    let n = COUNT.fetch_add(1, Relaxed);
    match at {
        Some((o, k)) => {
            let h = ptr(o + k).unwrap_or(0);
            let (size, all) = (get::<u32>(h + 4).unwrap_or(0) as usize, get::<u32>(h + 8).unwrap_or(0) as usize);
            let t = (1..6).filter_map(|j| ptr(o + k + 8 * j)).find(|&t| t > 0x10000 && readable(t, size.saturating_sub(all)) && *(t as *const u64) != 0xBBBB_BBBB_BBBB_BBBB && t != h);
            log(&format!("rows {n}: head at object {:x}+{k:x} size {size:x} first part {all:x} second part {}", o.wrapping_sub(this), t.map_or(0, |t| t)));
            if size > 0 && size < 0x1000000 && readable(h, all) {
                save(&format!("map_{n:04}_a.bin"), std::slice::from_raw_parts(h as *const u8, size.min(if readable(h, size) { size } else { all })));
                if let Some(t) = second(this, h, all, size) { save(&format!("map_{n:04}_t.bin"), std::slice::from_raw_parts(t as *const u8, size - all)); }
            }
        }
        None => log(&format!("rows {n}: no head found")),
    }
    let go: extern "system" fn(usize) -> usize = std::mem::transmute(ROWS_ON.load(Relaxed));
    go(this)
}
/// Opens an archive and gives it a drive of its own, "name:/", as the game has one for each of its packs. The DLC list could take the archive itself (kinds 1 and 3),
/// but that way is broken in this game: when it lets go of "extra:/" (0x27594D8) it deletes the open archive twice.
unsafe fn mount(path: &str, name: &str) -> bool {
    let (path, drive) = (format!("{path}\0"), format!("{name}:/\0"));
    let (mut file, mut pack) = (0usize, 0usize);
    let open: extern "system" fn(*mut usize, *const u8, usize) -> usize = std::mem::transmute(BASE.load(Relaxed) + 0xFC_21C0);
    open(&mut file, path.as_ptr(), 0);
    let Some(way) = ptr(file).and_then(|vt| ptr(vt + 8)) else { return false };
    let read: extern "system" fn(usize, *mut usize, usize, usize, usize, usize, usize) -> usize = std::mem::transmute(way);
    read(file, &mut pack, 0, 0, 0, 1, 0); // 1: ties the package to its open file (+0x58); the streaming finds it there by number (0x4EFC9F0)
    let Some(way) = ptr(pack).and_then(|vt| ptr(vt + 0x3B8)) else { return false };
    let put: extern "system" fn(usize, *const u8) -> u8 = std::mem::transmute(way);
    let ok = put(pack, drive.as_ptr()) != 0;
    log(&format!("drive {name}:/ -> {ok}"));
    ok
}
static LIST_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn list(this: usize) -> usize {
    log(&format!("== list of DLC, manager {this:x}, {} packages open before", COUNT.load(Relaxed)));
    for f in std::fs::read_to_string(here().join("vdlc_want.txt")).unwrap_or_default().lines() {
        copy(f.trim());
    }
    let go: extern "system" fn(usize) -> usize = std::mem::transmute(LIST_ON.load(Relaxed));
    let r = go(this);
    // The game reads its list twice: before its own packs are set up, and after. Ours come after them, the second time.
    if SETUPS.load(Relaxed) == 0 { return r; }
    for l in std::fs::read_to_string(here().join("vdlc_packs.txt")).unwrap_or_default().lines() {
        let Some((name, path)) = l.trim().split_once(' ') else { continue };
        if !mount(path, name) { log(&format!("our pack {name}: {path} cannot be opened")); continue; }
        let p = format!("{name}:/\0");
        // the options the game gives its own packs: bit 0 "set up now", bit 1 "has a drive already"
        let how = [HOW.load(Relaxed) as u8 | 3];
        let a = add(this, p.as_ptr() as usize, 0, how.as_ptr() as usize, 0, 0);
        log(&format!("our pack {name}: {a}, options {}", how[0]));
        let setup: extern "system" fn(usize, usize, usize) -> usize = std::mem::transmute(BASE.load(Relaxed) + 0x1E4_05F0);
        setup(this, 0, 0);
        // then what the game does with a pack without groups (0x1D4D1C7): carry out all its change sets
        let (all, n) = (ptr(this + 0x10).unwrap_or(0), get::<u32>(this + 0xC).unwrap_or(0) as usize);
        let Some(c) = (0..n).map(|k| all + 0x200 * k).find(|&c| text(c + 0x198) == format!("{name}:/")) else { log("  it did not stay in the list"); continue };
        let install: extern "system" fn(usize, u32) -> usize = std::mem::transmute(BASE.load(Relaxed) + 0x275_AEF0);
        log(&format!("  installed: {:x}", install(this, get::<u32>(c + 0x140).unwrap_or(0)) & 0xFF));
    }
    log("== end of the list");
    r
}
static HOW: AtomicUsize = AtomicUsize::new(0);
static ADD_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn add(this: usize, path: usize, kind: u32, a: usize, b: usize, c: usize) -> u8 {
    let go: extern "system" fn(usize, usize, u32, usize, usize, usize) -> u8 = std::mem::transmute(ADD_ON.load(Relaxed));
    let r = go(this, path, kind, a, b, c);
    let how = get::<u8>(a).unwrap_or(0);
    if a != 0 { HOW.store(how as usize, Relaxed); }
    log(&format!("add '{}' kind {kind} options {how} b {:x?} c '{}' -> {r}", cstr(path), get::<[usize; 2]>(b), cstr(c)));
    r
}
static SETUPS: AtomicUsize = AtomicUsize::new(0);
static SETUP_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn setup(this: usize, path: usize) -> u8 {
    let p = cstr(path);
    SETUPS.fetch_add(1, Relaxed);
    if study() { copy(&p); }
    let go: extern "system" fn(usize, usize) -> u8 = std::mem::transmute(SETUP_ON.load(Relaxed));
    let r = go(this, path);
    log(&format!("setup '{p}' of '{}' -> {r}: device '{}' data '{}' order {:x} type '{}'", text(this + 0x198), text(this + 0x110), text(this + 0x120), get::<u32>(this + 0x1a8).unwrap_or(0), text(this + 0x180)));
    if r != 0 && study() {
        let root = text(this + 0x198);
        for f in ["setup2.xml", "setup2.meta", "setup2", "content.xml", "content.meta", "content"] {
            copy(&format!("{root}{f}"));
        }
        if readable(this, 0x200) {
            save(&format!("object_{}.bin", text(this + 0x110)), std::slice::from_raw_parts(this as *const u8, 0x200));
        }
    }
    r
}

// ---------------------------------------------------------------- the hand: a few of the game's own script functions, called on its script thread

#[repr(C, align(32))]
struct Cells([u64; 16]);
/// Calls the handler of a script function: argument cells in, result cells out. Handles and vectors take two cells.
unsafe fn native(rva: usize, args: &[u64]) -> [u64; 16] {
    let (mut a, mut r) = (Cells([0; 16]), Cells([0; 16]));
    a.0[..args.len()].copy_from_slice(args);
    let ctx = [a.0.as_mut_ptr() as u64, r.0.as_mut_ptr() as u64, args.len() as u64];
    let go: extern "system" fn(*const u64) = std::mem::transmute(BASE.load(Relaxed) + rva);
    go(ctx.as_ptr());
    r.0
}
fn vector(x: f32, y: f32, z: f32) -> [u64; 2] {
    [x.to_bits() as u64 | (y.to_bits() as u64) << 32, z.to_bits() as u64]
}
const PLAYER_PED_ID: usize = 0x0450_4480;
const GET_ENTITY_COORDS: usize = 0x03C0_9D00;
const SET_ENTITY_COORDS_NO_OFFSET: usize = 0x03C1_36D0;
const FREEZE_ENTITY_POSITION: usize = 0x03C0_8A00;
const SET_CLOCK_TIME: usize = 0x03CD_69A0;

/// For study only. "call f a b c ...": f and numbers in hex, "g+123" = the game's start + 123, "v+8" = 8 in our own room of 64 KB, "'text" = a text, "[x]" = what stands at x,
/// "$" = the last result; f as "m+28 object" is not needed: use [[object]+28]. "read x n": n bytes at x.
static LAST_RESULT: AtomicUsize = AtomicUsize::new(0);
fn room() -> usize {
    static R: std::sync::OnceLock<usize> = std::sync::OnceLock::new();
    *R.get_or_init(|| unsafe { VirtualAlloc(0, 0x10000, 0x3000, 0x04) })
}
fn value(x: &str) -> usize {
    if let Some(t) = x.strip_prefix('\'') { return Box::leak(format!("{t}\0").into_boxed_str()).as_ptr() as usize; }
    let (mut depth, mut sum, mut part, mut parts) = (0, 0usize, String::new(), Vec::new());
    for c in x.chars() {
        if c == '[' { depth += 1 } else if c == ']' { depth -= 1 }
        if c == '+' && depth == 0 { parts.push(std::mem::take(&mut part)); } else { part.push(c); }
    }
    parts.push(part);
    for p in parts {
        sum = sum.wrapping_add(match p.as_str() {
            "g" => BASE.load(Relaxed),
            "v" => room(),
            "$" => LAST_RESULT.load(Relaxed),
            _ if p.starts_with('[') => get::<usize>(value(&p[1..p.len() - 1])).unwrap_or(0),
            _ => usize::from_str_radix(&p, 16).unwrap_or(0),
        });
    }
    sum
}
unsafe fn study_call(rest: &str) {
    let mut n: Vec<usize> = rest.split_whitespace().map(value).collect();
    if n.is_empty() || get::<u8>(n[0]).is_none() { return log(&format!("no function: {rest}")); }
    n.resize(9, 0);
    let go: extern "system" fn(usize, usize, usize, usize, usize, usize, usize, usize) -> usize = std::mem::transmute(n[0]);
    let r = go(n[1], n[2], n[3], n[4], n[5], n[6], n[7], n[8]);
    LAST_RESULT.store(r, Relaxed);
    log(&format!("call {rest} -> {r:x}"));
}
fn study_read(rest: &str) {
    let mut w = rest.split_whitespace();
    let (at, n) = (value(w.next().unwrap_or("")), w.next().map_or(0x40, value).min(0x1000));
    let b: Vec<u8> = (0..n).map_while(|k| get::<u8>(at + k)).collect();
    for (k, l) in b.chunks(16).enumerate() {
        log(&format!("  {:x} {} {}", at + 16 * k, l.iter().map(|x| format!("{x:02x}")).collect::<Vec<_>>().join(" "), l.iter().map(|&x| if (32..127).contains(&x) { x as char } else { '.' }).collect::<String>()));
    }
}
/// vdlc_do.txt, one order in each line: "go x y z", "hold 0" or "hold 1", "time hour". It is done once and the file removed. vdlc_at.txt: where the player is.
unsafe fn hand() {
    let me = native(PLAYER_PED_ID, &[]);
    if me[0] == 0 && me[1] == 0 { return; }
    let p = native(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
    let _ = std::fs::write(here().join("vdlc_at.txt"), format!("{:.2} {:.2} {:.2}\n", f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)));
    let file = here().join("vdlc_do.txt");
    let Ok(orders) = std::fs::read_to_string(&file) else { return };
    if std::fs::remove_file(&file).is_err() { return; }
    for l in orders.lines() {
        if let Some(rest) = l.strip_prefix("call ") { study_call(rest); continue; }
        if let Some(rest) = l.strip_prefix("read ") { study_read(rest); continue; }
        let w: Vec<&str> = l.split_whitespace().collect();
        let n: Vec<f32> = w.iter().skip(1).filter_map(|x| x.parse().ok()).collect();
        match (w.first().copied(), &n[..]) {
            (Some("go"), [x, y, z]) => { let v = vector(*x, *y, *z); native(SET_ENTITY_COORDS_NO_OFFSET, &[me[0], me[1], v[0], v[1], 0, 0, 0, 0]); }
            (Some("hold"), [on]) => { native(FREEZE_ENTITY_POSITION, &[me[0], me[1], (*on != 0.0) as u64]); }
            (Some("time"), [h]) => { native(SET_CLOCK_TIME, &[*h as u64, 0, 0, 0]); }
            _ => { log(&format!("not understood: {l}")); continue; }
        }
        log(&format!("done: {l}"));
    }
}
static TICK_ON: AtomicUsize = AtomicUsize::new(0);
static LAST: AtomicU64 = AtomicU64::new(0);
#[link(name = "kernel32")]
extern "system" { fn GetTickCount64() -> u64; }
unsafe extern "system" fn tick(thread: usize, b: usize, c: usize, d: usize) -> usize {
    let now = GetTickCount64();
    let last = LAST.load(Relaxed);
    if now > last + 200 && *((thread + 0x10) as *const u8) == 1 && LAST.compare_exchange(last, now, Relaxed, Relaxed).is_ok() {
        let slots: usize;
        std::arch::asm!("mov {}, gs:[0x58]", out(reg) slots, options(nostack, readonly));
        let slot = *(slots as *const usize);
        if slot != 0 && get::<u32>(slot + 0x1454).map_or(false, |x| x != u32::MAX) { hand(); }
    }
    let go: extern "system" fn(usize, usize, usize, usize) -> usize = std::mem::transmute(TICK_ON.load(Relaxed));
    go(thread, b, c, d)
}

// ---------------------------------------------------------------- the way in for the Native engine: it loads xinput1_4.dll from its own folder

macro_rules! pass_on { ($($name:ident $slot:ident ($($a:ident),*);)*) => { $(
    static $slot: AtomicUsize = AtomicUsize::new(0);
    #[no_mangle]
    pub unsafe extern "system" fn $name($($a: usize),*) -> u32 {
        let mut f = $slot.load(Relaxed);
        if f == 0 {
            let dll = LoadLibraryW("C:\\Windows\\System32\\xinput1_4.dll\0".encode_utf16().collect::<Vec<u16>>().as_ptr());
            f = if dll != 0 { GetProcAddress(dll, concat!(stringify!($name), "\0").as_ptr()) } else { 0 };
            if f == 0 { return 1167; } // no controller
            $slot.store(f, Relaxed);
        }
        let go: extern "system" fn($(pass_on!(@ $a)),*) -> u32 = std::mem::transmute(f);
        go($($a),*)
    }
)* }; (@ $a:ident) => { usize }; }
#[link(name = "kernel32")]
extern "system" { fn LoadLibraryW(name: *const u16) -> usize; fn GetProcAddress(dll: usize, name: *const u8) -> usize; }
pass_on! {
    XInputGetState GET_STATE (user, state);
    XInputSetState SET_STATE (user, vibration);
    XInputGetCapabilities GET_CAPABILITIES (user, flags, what);
    XInputGetBatteryInformation GET_BATTERY (user, kind, what);
    XInputGetKeystroke GET_KEYSTROKE (user, reserved, what);
}

const PUSHES: &[u8] = &[0x41, 0x57, 0x41, 0x56, 0x41, 0x54, 0x56, 0x57];
const PUSHES4: &[u8] = &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54];
fn run() {
    let _ = std::fs::remove_file(here().join("vdlc.log"));
    let Some(base) = (0..2400).find_map(|_| find_game().or_else(|| { std::thread::sleep(std::time::Duration::from_millis(5)); None })) else { return log("the game was not found") };
    BASE.store(base, Relaxed);
    unsafe {
        for (name, rva, first, to, on) in [
            ("package", 0xFC_2540usize, PUSHES, pack as *const () as usize, &PACK_ON),
            ("signature", 0x28C_E530, &[0x56, 0x48, 0x83, 0xEC, 0x20], signed as *const () as usize, &SIGNED_ON),
            ("rows", 0x3E5_BA20, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55], rows as *const () as usize, &ROWS_ON),
            ("list", 0x1E1_9350, PUSHES4, list as *const () as usize, &LIST_ON),
            ("add", 0x275_9E60, PUSHES4, add as *const () as usize, &ADD_ON),
            ("setup", 0x275_9710, PUSHES, setup as *const () as usize, &SETUP_ON),
            ("tick", 0x3DE_2550, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55], tick as *const () as usize, &TICK_ON),
        ] {
            if name == "rows" && !study() { continue; } // only for study
            let mut r = Err("");
            for _ in 0..400 {
                r = lead(base, rva, first, to, on);
                if r.is_ok() { break; }
                std::thread::sleep(std::time::Duration::from_millis(5));
            }
            log(&format!("watch {name}: {r:?}"));
        }
    }
}
#[no_mangle]
pub extern "system" fn DllMain(_module: *mut c_void, reason: u32, _reserved: *mut c_void) -> i32 {
    if reason == 1 {
        std::thread::spawn(run);
    }
    1
}
