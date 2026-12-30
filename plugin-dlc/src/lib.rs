//! vdlc: study of the DLC loader that GTA VI (1.0.2.1) still has from GTA V.
//! Writes what the game opens as a package or as DLC to vdlc.log and copies the headers and lists to the folder in vdlc.txt.
mod eyes;
mod gangs;
mod hop;
mod doors;
mod portal;
mod names;
mod people;
mod water;
mod trains;
mod lakes;
mod watch;
mod tips;
mod plates;
mod sea;
mod patrol;
mod cheats;
mod mayhem;
mod coords;
mod heights;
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
    if !study() && !study_level() { return; }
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
            let n: String = path.chars().map(|c| if c.is_ascii_alphanumeric() || "._-".contains(c) { c } else { '~' }).collect();
            let to = here().join("vdlc_copied");
            let _ = std::fs::create_dir_all(&to);
            let _ = std::fs::write(to.join(n), &b);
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
/// The packs of vdlc_packs.txt get their drives once: with the list of DLC, or before it when a row of the level's lists (vdlc_level.txt, "=> name:/file") leads into one
unsafe fn drive_of(name: &str, path: &str) -> bool {
    static HAVE: std::sync::Mutex<Vec<String>> = std::sync::Mutex::new(Vec::new());
    let Ok(mut have) = HAVE.lock() else { return false };
    if have.iter().any(|h| h == name) { return true; }
    let ok = mount(path, name);
    if ok { have.push(name.to_string()); }
    ok
}
// 0x27558A0 (item): reads one file of the game's lists. item: +0 the row (0xC0 bytes, the path first), +8 state, +C whether it is on; 0x20 bytes. "platform:/x + pack:/y" in vdlc_level.txt: when the
// game has read x it reads y too, as a file of the same type. A row alone isn't enough: a pack of the game names the files it switches on in a second list, and what isn't there is never read
static MORE_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn one_more(item: usize) -> usize {
    static WANT: std::sync::OnceLock<Vec<(String, String)>> = std::sync::OnceLock::new();
    let want = WANT.get_or_init(|| std::fs::read_to_string(here().join("vdlc_level.txt")).unwrap_or_default().lines().filter(|l| !l.starts_with('#')).filter_map(|l| l.split_once(" + ")).map(|(a, b)| (a.trim().to_lowercase(), b.trim().to_string())).collect());
    let go: extern "system" fn(usize) -> usize = std::mem::transmute(MORE_ON.load(Relaxed));
    let at = get::<usize>(item).unwrap_or(0);
    let ours = if want.is_empty() || at == 0 { Vec::new() } else { let p = cstr(at).to_lowercase(); want.iter().filter(|(x, to)| *x == p && to.len() < 127).collect() };
    let (row, like) = (get::<[u8; 0xC0]>(at), get::<[u8; 0x20]>(item));
    // "platform:/packs/x => pack:/y": a file of the game's own packs is exchanged here, just before it is read; earlier, under another name, it would not be switched on
    static OURS: std::sync::OnceLock<Vec<(String, String)>> = std::sync::OnceLock::new();
    let other = OURS.get_or_init(|| std::fs::read_to_string(here().join("vdlc_level.txt")).unwrap_or_default().lines().filter(|l| l.starts_with("platform:/packs/")).filter_map(|l| l.split_once("=>")).map(|(a, b)| (a.trim().to_lowercase(), b.trim().to_string())).collect());
    if at != 0 && !other.is_empty() {
        let p = cstr(at).to_lowercase();
        if let Some((_, to)) = other.iter().find(|(a, to)| *a == p && to.len() < 127) {
            if writable(at, 0x80) {
                if let Some((drive, _)) = to.split_once(":/") {
                    for (name, file) in std::fs::read_to_string(here().join("vdlc_packs.txt")).unwrap_or_default().lines().filter_map(|l| l.trim().split_once(' ')) { if name == drive { drive_of(name, file); } }
                }
                std::ptr::copy_nonoverlapping(format!("{to}\0").as_ptr(), at as *mut u8, to.len() + 1);
                log(&format!("{p}: {to} read instead"));
            }
        }
    }
    let r = go(item);
    for (x, to) in ours {
        let (Some(mut row), Some(mut like)) = (row, like) else { break };
        if let Some((drive, _)) = to.split_once(":/") {
            for (name, file) in std::fs::read_to_string(here().join("vdlc_packs.txt")).unwrap_or_default().lines().filter_map(|l| l.trim().split_once(' ')) { if name == drive { drive_of(name, file); } }
        }
        row[..0x90].fill(0); // the path, and a text of the row's own that only one row may free
        row[..to.len()].copy_from_slice(to.as_bytes());
        let row = Box::leak(Box::new(row)).as_ptr() as usize; // for good: the game may keep it
        like[..8].copy_from_slice(&row.to_le_bytes());
        let like = Box::leak(Box::new(like)).as_ptr() as usize;
        log(&format!("{x}: read ({r:x}), and {to} after it: {:x}", go(like)));
    }
    r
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
        if !drive_of(name, path) { log(&format!("our pack {name}: {path} cannot be opened")); continue; }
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
    interiors("after our packs");
    log(&format!("== end of the list; {} files of the level left out", LEFT_OUT.load(Relaxed)));
    r
}
/// Interiors wait in a list (0x76D50A0) until their map is known; the game goes through it after each of its own change sets (0x27572E5, 0x27572EC), and so do we after ours.
/// A map whose interior isn't registered stops the game when it loads (0xA5FD6C).
unsafe fn interiors(when: &str) {
    let base = BASE.load(Relaxed);
    let pool = ptr(base + 0x9E5_76C8).unwrap_or(0);
    let count = || (get::<u32>(base + 0x76D_50A0).unwrap_or(0), get::<u32>(pool + 0x10).unwrap_or(0));
    if pool == 0 { log(&format!("interiors {when}: no table yet")); return; }
    let before = count();
    let take: extern "system" fn() -> usize = std::mem::transmute(base + 0x170_2E30);
    let link: extern "system" fn(u32) -> usize = std::mem::transmute(base + 0x174_4930);
    take();
    link(0);
    log(&format!("interiors {when}: waiting, registered {before:?} -> {:?}", count()));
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
thread_local! { static OURS: std::cell::Cell<bool> = const { std::cell::Cell::new(false) }; } // is it this plugin that calls the game's function, and not a script?
unsafe fn native(rva: usize, args: &[u64]) -> [u64; 16] {
    let (mut a, mut r) = (Cells([0; 16]), Cells([0; 16]));
    a.0[..args.len()].copy_from_slice(args);
    let ctx = [a.0.as_mut_ptr() as u64, r.0.as_mut_ptr() as u64, args.len() as u64];
    let go: extern "system" fn(*const u64) = std::mem::transmute(BASE.load(Relaxed) + rva);
    let before = OURS.with(|o| o.replace(true));
    go(ctx.as_ptr());
    OURS.with(|o| o.set(before));
    r.0
}
fn vector(x: f32, y: f32, z: f32) -> [u64; 2] {
    [x.to_bits() as u64 | (y.to_bits() as u64) << 32, z.to_bits() as u64]
}
const PLAYER_PED_ID: usize = 0x0450_4480;
const GET_ENTITY_COORDS: usize = 0x03C0_9D00;
const SET_ENTITY_COORDS_NO_OFFSET: usize = 0x03C1_36D0;
const FREEZE_ENTITY_POSITION: usize = 0x03C0_8A00;
const START_PLAYER_TELEPORT: usize = 0x0450_9330;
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
    if PLAYER.load(Relaxed) == 0 { PLAYER.store(GetTickCount64(), Relaxed); }
    let p = native(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
    let _ = std::fs::write(here().join("vdlc_at.txt"), format!("{:.2} {:.2} {:.2}\n", f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)));
    new_game(f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32), GetTickCount64());
    coords::here_is([f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)], [me[0], me[1]]);
    water::keep();
    let file = here().join("vdlc_do.txt");
    let Ok(orders) = std::fs::read_to_string(&file) else { return };
    if std::fs::remove_file(&file).is_err() { return; }
    for l in orders.lines() {
        // tip type style(hex) seconds words; texts part-of-a-text
        if l.trim() == "riders" { patrol::riders(); continue; }
        if l.trim() == "rooms" { doors::told(); continue; }
        if let Some(r) = l.trim().strip_prefix("hop ") { let v: Vec<f32> = r.split_whitespace().filter_map(|x| x.parse().ok()).collect(); if v.len() == 3 { hop::ask([v[0], v[1], v[2]]); } continue; }
        if let Some(r) = l.trim().strip_prefix("water ") { // "water x y z": the game's own answer to how high the water stands there
            let v: Vec<f32> = r.split_whitespace().filter_map(|x| x.parse().ok()).collect();
            if v.len() == 3 { static OUT: [AtomicU64; 4] = [const { AtomicU64::new(0) }; 4]; let p = OUT.as_ptr() as u64; let xy = (v[1].to_bits() as u64) << 32 | v[0].to_bits() as u64; let mut say = String::new();
                for f in [0x4A8_7930usize, 0x4A8_79A0] { OUT[0].store(0, Relaxed); let r = timed(f, &[xy, v[2].to_bits() as u64, p])[0] as u8; say += &format!(" {} {:.2}", r & 1, f32::from_bits(OUT[0].load(Relaxed) as u32)); }
                log(&format!("water {} {}:{say}", v[0], v[1])); }
            continue;
        }
        if let Some(r) = l.strip_prefix("cheat ") { cheats::word(r.trim()); continue; }
        // weapon <weapon> <build> <how counted> <how much> <place> <flags>, all hex: to CJ, for tests
        if let Some(r) = l.strip_prefix("weapon ") { let v: Vec<u32> = r.split_whitespace().filter_map(|x| u32::from_str_radix(x, 16).ok()).collect(); if let Ok(k) = <[u32; 6]>::try_from(v) { cheats::weapon(k); } continue; }
        if let Some(r) = l.strip_prefix("texts ") { names::find_words(BASE.load(Relaxed), r); continue; }
        if let Some(r) = l.strip_prefix("tip ") {
            let f: Vec<&str> = r.splitn(4, ' ').collect();
            if let [kind, style, secs, words] = f[..] { tips::tip(kind.parse().unwrap_or(11), u32::from_str_radix(style, 16).unwrap_or(0), secs.parse().unwrap_or(5.0), words); }
            continue;
        }
        // nat address(hex) values(hex, 64 bits each): one of the script functions of the game, with its answer
        if let Some(r) = l.strip_prefix("nat ") {
            let v: Vec<u64> = r.split_whitespace().filter_map(|x| u64::from_str_radix(x, 16).ok()).collect();
            if v.len() > 1 || v.len() == 1 { let o = native(v[0] as usize, &v[1..]); log(&format!("nat {r} -> {:x} {:x}", o[0], o[1])); }
            continue;
        }
        if let Some(rest) = l.strip_prefix("call ") { study_call(rest); continue; }
        if let Some(rest) = l.strip_prefix("person ") { people::want(rest, false); continue; }
        if let Some(rest) = l.strip_prefix("player ") { people::want(rest, true); continue; }
        if let Some(rest) = l.strip_prefix("copy ") { copy(rest.trim()); continue; } // a file of the game, to the study folder
        if let Some(rest) = l.strip_prefix("plate ") { let me = native(0x450_4480, &[]); plates::study(me, u64::from_str_radix(rest.trim(), 16).unwrap_or(0)); continue; }
        if let Some(rest) = l.strip_prefix("poke ") { // poke x value bytes
            let w: Vec<usize> = rest.split_whitespace().map(value).collect();
            if w.len() == 3 && writable(w[0], w[2].min(8)) { std::ptr::copy_nonoverlapping(w[1].to_le_bytes().as_ptr(), w[0] as *mut u8, w[2].min(8)); log(&format!("written {l}")); }
            continue;
        }
        if let Some(rest) = l.strip_prefix("dump ") {
            let w: Vec<&str> = rest.split_whitespace().collect(); // dump x n name: to a file in the study folder
            if w.len() == 3 { let (at, n) = (value(w[0]), value(w[1]).min(0x800_0000)); if readable(at, n) { save(w[2], std::slice::from_raw_parts(at as *const u8, n)); log(&format!("dumped {l}")); } else { log(&format!("not readable: {l}")); } }
            continue;
        }
        // ask <rva> <cells>: any script function; a cell is 12 (number), 1.5 (with a point: a fraction), x,y,z (a place: two cells) or out (room for an answer, shown afterwards)
        if let Some(rest) = l.strip_prefix("ask ") {
            let mut w = rest.split_whitespace();
            let Some(f) = w.next().and_then(|x| usize::from_str_radix(x, 16).ok()) else { log("ask: which function?"); continue };
            let (mut a, mut outs) = (Vec::new(), Vec::new());
            for t in w {
                if t == "out" { let at = room() + 0x6000 + 64 * outs.len(); std::ptr::write_bytes(at as *mut u8, 0, 64); outs.push(at); a.push(at as u64); }
                else if t.contains(',') { let v: Vec<f32> = t.split(',').filter_map(|x| x.parse().ok()).collect(); if v.len() == 3 { let v = vector(v[0], v[1], v[2]); a.extend([v[0], v[1]]); } }
                else if t.contains('.') { a.push(t.parse::<f32>().unwrap_or(0.0).to_bits() as u64); }
                else { a.push(t.parse::<i64>().unwrap_or(0) as u64); }
            }
            let r = native(f, &a);
            let show = |at: usize| (0..4).filter_map(|k| get::<u32>(at + 4 * k)).map(|v| format!("{v:x}={:.2}", f32::from_bits(v))).collect::<Vec<_>>().join(" ");
            log(&format!("asked {rest}: {:x} {:x} | {}", r[0], r[1], outs.iter().map(|o| show(*o)).collect::<Vec<_>>().join(" ; ")));
            continue;
        }
        if let Some(rest) = l.strip_prefix("watch ") { watch::order(rest); continue; }
        if let Some(rest) = l.strip_prefix("read ") { study_read(rest); continue; }
        // study: "blank address(hex) 1|0": the triangles of a model's list are taken away or put back
        if let Some(rest) = l.strip_prefix("blank ") {
            static KEPT: std::sync::Mutex<Vec<(usize, Vec<u32>)>> = std::sync::Mutex::new(Vec::new());
            let w: Vec<&str> = rest.split_whitespace().collect();
            if let (Some(at), Some(on), Ok(mut k)) = (w.first().and_then(|x| usize::from_str_radix(x, 16).ok()), w.get(1), KEPT.lock()) {
                let (n, t) = (get::<u16>(at).unwrap_or(0) as usize, get::<u16>(at + 4).unwrap_or(0) as usize);
                if get::<u16>(at + 2) == Some(0x8000) && n > 0 && n <= 2048 {
                    let p = (at + 12 + 16 * n) as *mut u32;
                    if *on == "1" { let old: Vec<u32> = (0..t).map(|i| p.add(i).read_volatile()).collect(); for i in 0..t { p.add(i).write_volatile(old[i] & 0xFFE0_0000); } k.push((at, old)); }
                    else if let Some(j) = k.iter().position(|x| x.0 == at) { let old = k.remove(j).1; for i in 0..old.len() { p.add(i).write_volatile(old[i]); } }
                    log(&format!("blank {at:x} {on}: {t} triangles"));
                }
            }
            continue;
        }
        let w: Vec<&str> = l.split_whitespace().collect();
        let n: Vec<f32> = w.iter().skip(1).filter_map(|x| x.parse().ok()).collect();
        match (w.first().copied(), &n[..]) {
            (Some("go"), [x, y, z]) => { let v = vector(*x, *y, *z); native(SET_ENTITY_COORDS_NO_OFFSET, &[me[0], me[1], v[0], v[1], 0, 0, 0, 0]); }
            // the game's own way for the player: it waits until the place is loaded. ground 1: down to the ground. The one above, called while the player stands frozen, can wait forever for the physics
            (Some("jump"), [x, y, z, heading, ground]) => { let v = vector(*x, *y, *z); teleport(&[0, v[0], v[1], heading.to_bits() as u64, 1, (*ground != 0.0) as u64, 0, 0, 0, 0]); }
            (Some("hold"), [on]) => { native(FREEZE_ENTITY_POSITION, &[me[0], me[1], (*on != 0.0) as u64]); }
            (Some("scripts"), []) => {
                native(0x446_1FA0, &[]);
                for _ in 0..600 {
                    let id = native(0x446_1F50, &[0, 0])[0];
                    if id as u32 == 0 || id as u32 == u32::MAX { break; }
                    let r = native(0x445_E410, &[id]);
                    log(&format!("script {id:x} {:x} '{}'", r[0], cstr(r[0] as usize)));
                }
            }
            // hit: this many points less, as a script does it; asks first how many there are
            (Some("hit"), [n]) => { let h = native(0x3C0_9F50, &[me[0], me[1]])[0] as i32; native(0x3C1_3BE0, &[me[0], me[1], (h - *n as i32).max(0) as u32 as u64, 0, 0, 0]); log(&format!("health {h} -> {}", native(0x3C0_9F50, &[me[0], me[1]])[0] as i32)); }
            (Some("fog"), [on]) => FOG.store((*on == 0.0) as usize, Relaxed),
            (Some("kill"), [id]) => { native(0x446_8B10, &[*id as u64]); }
            (Some("reveal"), [step]) => { reveal(*step); }
            // study: the player in the nearest empty vehicle, put at a place and thrown ahead
            (Some("ram"), [x, y, z, h, v]) => {
                let ride = native(0x4BF_5050, &[me[0], me[1], 0]);
                let car = if ride[1] != 0 { Some([ride[0], ride[1]]) } else {
                    let p = native(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
                    let far = |c: &[u64; 2]| { let q = native(GET_ENTITY_COORDS, &[c[0], c[1], 1]); let d = |i: usize, s: u32| f32::from_bits((q[i] >> s) as u32) - f32::from_bits((p[i] >> s) as u32); d(0, 0).hypot(d(0, 32)) };
                    plates::cars(me).into_iter().filter(|c| native(patrol::FREE, &[c[0], c[1], u32::MAX as u64])[0] & 1 == 1).min_by(|a, b| far(a).total_cmp(&far(b))) // never one with a driver: two in a seat broke the game
                };
                if let Some(c) = car {
                    if ride[1] == 0 { native(0x4BF_8EA0, &[me[0], me[1], c[0], c[1], u64::MAX]); }
                    let w = vector(*x, *y, *z);
                    native(SET_ENTITY_COORDS_NO_OFFSET, &[c[0], c[1], w[0], w[1], 0, 0, 0, 0]);
                    native(0x3C1_3B80, &[c[0], c[1], (*h as f32).to_radians().to_bits() as u64]);
                    native(0x4A9_4020, &[c[0], c[1], 1, 0, 0]);
                    native(0x4A9_33C0, &[c[0], c[1], (*v as f32).to_bits() as u64, 0]);
                    log(&format!("ram: {:x} {:x}", c[0], c[1]));
                } else { log("ram: no vehicle near"); }
            }
            // study: the nearest empty vehicle, of the police (1) or any other (0), is put at this place with this heading
            (Some("bring"), [police, x, y, z, heading]) => {
                let p = native(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
                let far = |c: &[u64; 2]| { let q = native(GET_ENTITY_COORDS, &[c[0], c[1], 1]); let d = |i: usize, s: u32| f32::from_bits((q[i] >> s) as u32) - f32::from_bits((p[i] >> s) as u32); d(0, 0).hypot(d(0, 32)) };
                let car = plates::cars(me).into_iter().filter(|c| {
                    let kind = native(0x3C0_A460, c)[0];
                    (kind == 0xbf0a_70c5_2349_c98f) == (*police != 0.0) && native(patrol::FREE, &[c[0], c[1], u32::MAX as u64])[0] & 1 == 1
                }).min_by(|a, b| far(a).total_cmp(&far(b)));
                if let Some(c) = car {
                    let v = vector(*x, *y, *z);
                    native(SET_ENTITY_COORDS_NO_OFFSET, &[c[0], c[1], v[0], v[1], 0, 0, 0, 0]);
                    native(0x3C1_3B80, &[c[0], c[1], heading.to_bits() as u64, 1]);
                    native(0x4A9_4020, &[c[0], c[1], 1, 0, 0]);
                    log(&format!("bring: {:x} from {:.0} m", c[1], far(&c)));
                } else { log("bring: none"); }
            }
            // study: the player drives about by the game's own task, as fast and with the manners asked for (0 = through everything); no teleport
            (Some("cruise"), [v, how]) => {
                let ride = native(0x4BF_5050, &[me[0], me[1], 0]);
                let p = native(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
                let far = |c: &[u64; 2]| { let q = native(GET_ENTITY_COORDS, &[c[0], c[1], 1]); let d = |i: usize, s: u32| f32::from_bits((q[i] >> s) as u32) - f32::from_bits((p[i] >> s) as u32); d(0, 0).hypot(d(0, 32)) };
                // a vehicle that has not moved since the last order is stuck or broken: another one
                static LAST: AtomicU64 = AtomicU64::new(0);
                let stuck = ride[1] != 0 && { let l = LAST.load(Relaxed); (f32::from_bits(l as u32) - f32::from_bits(p[0] as u32)).hypot(f32::from_bits((l >> 32) as u32) - f32::from_bits((p[0] >> 32) as u32)) < 3.0 };
                LAST.store(p[0], Relaxed);
                if stuck { log("cruise: stuck, another vehicle"); }
                let car = if ride[1] != 0 && !stuck { Some([ride[0], ride[1]]) } else { plates::cars(me).into_iter().filter(|c| c[1] != ride[1] && native(patrol::FREE, &[c[0], c[1], u32::MAX as u64])[0] & 1 == 1).min_by(|a, b| far(a).total_cmp(&far(b))) };
                if let Some(c) = car {
                    // through the door, as a person does; the next order drives off
                    if stuck { native(0x44C_7440, &[me[0], me[1], 0, 0]); }
                    else if ride[1] == 0 { native(0x4BF_A020, &[me[0], me[1], c[0], c[1], 20_000, u32::MAX as u64, 2f32.to_bits() as u64, 1]); }
                    else { native(patrol::DRIVE, &[me[0], me[1], c[0], c[1], (*v as f32).to_bits() as u64, *how as u64, 0]); }
                    log(&format!("cruise: {:x} at {:.0} {:.0}", c[1], f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32)));
                } else { log("cruise: no empty vehicle near"); }
            }
            // who of the people around has what weapon and belongs to which group
            (Some("arms"), []) => {
                let list = room() + 0x4000;
                std::ptr::write_bytes(list as *mut u8, 0, 0x1000);
                native(0x4BC_B640, &[me[0], me[1], list as u64, u64::MAX]);
                let l = get::<usize>(list).unwrap_or(0);
                let n = get::<u32>(l + 8).unwrap_or(0);
                for i in 0..(n as usize).min(48) {
                    let Some(e) = get::<[u64; 2]>(l + 0x28 + 16 * i) else { break };
                    let at = native(GET_ENTITY_COORDS, &[e[0], e[1], 1]);
                    let w = native(0x4A8_21A0, &[e[0], e[1], 1, 1])[0]; // GET_BEST_PED_WEAPON
                    log(&format!("arms {:016x}{:016x} model {:016x} weapon {:x} kind {:x} group {:x} at {:.0} {:.0}", e[1], e[0], native(0x3C0_A460, &[e[0], e[1]])[0], w, native(0x4A8_7C60, &[w])[0], native(0x4BC_D6A0, &[e[0], e[1]])[0], f32::from_bits(at[0] as u32), f32::from_bits((at[0] >> 32) as u32)));
                }
            }
            // a line from one place to another against the collision: what it hits
            (Some("ray"), [x, y, z, x2, y2, z2]) => {
                let (a, b) = (vector(*x, *y, *z), vector(*x2, *y2, *z2));
                let h = native(0x446_2E00, &[a[0], a[1], b[0], b[1], u32::MAX as u64, 0, 0, 7])[0];
                let mut o = Cells([0; 16]);
                let at = o.0.as_mut_ptr() as u64;
                let state = native(0x445_F390, &[h, at, at + 16, at + 32, at + 48, 0])[0];
                let f = |k: usize| (f32::from_bits(o.0[k] as u32), f32::from_bits((o.0[k] >> 32) as u32), f32::from_bits(o.0[k + 1] as u32));
                log(&format!("ray {x} {y} {z} {x2} {y2} {z2} | {state} hit {} at {:?} normal {:?}", o.0[0] as u32 & 0xFF, f(2), f(4)));
            }
            // near: how many people and vehicles the game itself counts round the player. The answer is a list of its own: +8 how many, +0x20 the numbers
            (Some("near"), []) => for (what, f) in [("people", 0x4BC_B640usize), ("vehicles", 0x4BC_B6A0)] {
                let list = room() + 0x4000;
                std::ptr::write_bytes(list as *mut u8, 0, 0x1000);
                native(f, &[me[0], me[1], list as u64, u64::MAX]);
                let l = get::<usize>(list).unwrap_or(0);
                let n = get::<u32>(l + 8).unwrap_or(0);
                log(&format!("near {what}: Some({n})"));
                // its members stand in it from +0x28, 16 bytes each: model, human?, in a vehicle?, kind of population, place
                for i in 0..(n as usize).min(200) {
                    let Some(e) = get::<[u64; 2]>(l + 0x28 + 16 * i) else { break };
                    let ask = |f: usize| native(f, &[e[0], e[1], 0])[0];
                    let at = native(GET_ENTITY_COORDS, &[e[0], e[1], 1]);
                    let f = |v: u64| f32::from_bits(v as u32);
                    log(&format!("  one of the {what}: model {:x} human {} riding {} population {} at {:.1} {:.1} {:.1} number {:x}", ask(0x3C0_A460), if what == "people" { ask(0x4BD_0A10) as u8 } else { 0 },
                        if what == "people" { ask(0x4BF_5E90) as u8 } else { 0 }, ask(0x3C0_A5A0) as i32, f(at[0]), f(at[0] >> 32), f(at[1]), e[1]));
                }
            },
            // wander: tells everybody near to walk about, as a script does it; says first whether the walkable ground is loaded there
            (Some("wander"), []) => {
                let list = room() + 0x4000;
                std::ptr::write_bytes(list as *mut u8, 0, 0x1000);
                native(0x4BC_B640, &[me[0], me[1], list as u64, u64::MAX]);
                let l = get::<usize>(list).unwrap_or(0);
                let n = get::<u32>(l + 8).unwrap_or(0);
                log(&format!("walkable ground loaded: {}", native(0x4BC_6A80, &[])[0] as u8));
                for i in 0..(n as usize).min(200) {
                    let Some(e) = get::<[u64; 2]>(l + 0x28 + 16 * i) else { break };
                    native(0x44C_A780, &[e[0], e[1], 40f32.to_bits() as u64, 10]);
                }
                log(&format!("told {n} to walk"));
            }
            // scenes x y z r: how many places for people (scenario points) the game knows there
            (Some("scenes"), [x, y, z, r]) => {
                let (v, list) = (vector(*x, *y, *z), room() + 0x5000);
                std::ptr::write_bytes(list as *mut u8, 0, 0x1000);
                log(&format!("scenes within {r} m: {}", native(0x445_F170, &[v[0], v[1], r.to_bits() as u64, list as u64])[0] as u32));
            }
            // study: that many stars, the way the game itself gives them: the points, then its own look at what level they make, which tells screen and police
            (Some("stars"), [n]) => {
                let me = native(PLAYER_PED_ID, &[]);
                // points alone are stars nobody comes for: first the law has to know of a crime and who it was
                if *n > 0.0 { let p = native(GET_ENTITY_COORDS, &[me[0], me[1], 1]); eyes::crime(me, [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)], eyes::kinds(if *n < 4.0 { 4 } else { 0 }), &[0x8F]); }
                eyes::stars(*n as usize);
                if *n > 0.0 { eyes::sighted(me); }
            }
            // study: tells the law of the player's trespass, crime number k of eyes.rs
            (Some("crime"), [k, set @ ..]) => {
                let me = native(PLAYER_PED_ID, &[]);
                let p = native(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
                eyes::crime(me, [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)], eyes::kinds(*k as usize), &set.iter().map(|x| *x as usize).collect::<Vec<_>>());
            }
            (Some("time"), [h]) => { native(SET_CLOCK_TIME, &[*h as u64, 0, 0, 0]); }
            _ => { log(&format!("not understood: {l}")); continue; }
        }
        log(&format!("done: {l}"));
    }
}
// The game's stores have the size its configuration gives them (0x50CEF40: table, rows, hash of the name, default). The store of models has 172,000 places and nearly all are
// taken, so a big map needs more. The game asks once, before it makes the store, so it makes a bigger one itself. vdlc_room.txt: lines "name places to add", or #hash for a name that is not known
static ROOM_ON: AtomicUsize = AtomicUsize::new(0);
fn joaat(s: &str) -> u32 {
    let mut h = 0u32;
    for c in s.to_lowercase().bytes() { h = h.wrapping_add(c as u32); h = h.wrapping_add(h << 10); h ^= h >> 6; }
    h = h.wrapping_add(h << 3); h ^= h >> 11; h.wrapping_add(h << 15)
}
fn more() -> &'static Vec<(u32, u32, String)> {
    static M: std::sync::OnceLock<Vec<(u32, u32, String)>> = std::sync::OnceLock::new();
    M.get_or_init(|| std::fs::read_to_string(here().join("vdlc_room.txt")).unwrap_or_default().lines()
        .filter_map(|l| { let (n, k) = l.trim().split_once(' ')?; Some((n.strip_prefix('#').and_then(|h| u32::from_str_radix(h, 16).ok()).unwrap_or_else(|| joaat(n)), k.trim().parse().ok()?, n.to_string())) }).collect())
}
unsafe extern "system" fn room_for(table: usize, rows: u32, name: u32, usual: u32) -> u32 {
    // the lookup itself, as the game has it: its first instructions hold a jump, so they cannot be moved elsewhere and called
    let mut r = usual;
    if rows != 0 {
        let mut row = *((table + 8 * (name % rows) as usize) as *const usize);
        while row != 0 {
            if *(row as *const u32) == name { let v = *((row + 4) as *const u32); if v != u32::MAX { r = v; } break; }
            row = *((row + 8) as *const usize);
        }
    }
    ASKED.with(|x| x.set(name));
    match more().iter().find(|m| m.0 == name) {
        Some(m) => { log(&format!("room for {}: {r} + {}", m.2, m.1)); r + m.1 }
        None => { if study_room() { log(&format!("room {name:08x}: {r}, usual {usual}")); } r }
    }
}
// study: all pools of the game (constructor 0x16CBE00: pool, places, bytes of one) with the name their size was asked for; says when one gets nearly full
thread_local! { static ASKED: std::cell::Cell<u32> = const { std::cell::Cell::new(0) }; }
static POOLS: std::sync::Mutex<Vec<(usize, u32, u32)>> = std::sync::Mutex::new(Vec::new());
static POOL_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn pool(this: usize, places: u32, size: u32, d: usize) -> usize {
    if let Ok(mut l) = POOLS.lock() { l.retain(|x| x.0 != this); l.push((this, ASKED.with(|x| x.replace(0)), 0)); }
    let go: extern "system" fn(usize, u32, u32, usize) -> usize = std::mem::transmute(POOL_ON.load(Relaxed));
    go(this, places, size, d)
}
fn guard() {
    loop {
        if let Ok(mut l) = POOLS.lock() {
            for x in l.iter_mut() {
                let Some([size, places, used]) = get::<[u32; 3]>(x.0 + 8) else { continue };
                if places == 0 || used > places { continue; }
                let p = used * 100 / places.max(1);
                let step = if used == places { 100 } else if p >= 95 { 95 } else if p >= 80 { 80 } else { 0 };
                if step > x.2 && places > 4 { log(&format!("pool #{:08x}: {used} of {places} ({size:x} bytes each)", x.1)); x.2 = step; }
            }
        }
        std::thread::sleep(std::time::Duration::from_millis(2));
    }
}
/// study: vdlc_without.txt names parts of the plugin that rest
fn study_without(part: &str) -> bool { static S: std::sync::OnceLock<Vec<String>> = std::sync::OnceLock::new(); S.get_or_init(|| std::fs::read_to_string(here().join("vdlc_without.txt")).unwrap_or_default().split_whitespace().map(|w| w.to_string()).collect()).iter().any(|w| w == part) }
fn study_room() -> bool { static S: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *S.get_or_init(|| here().join("vdlc_rooms_log.txt").exists()) }
// The level is a list of files; for each the game asks whether to keep it. vdlc_level.txt: one piece of a path per line, files with it are left out; ! in front keeps a file all the same
static ASKED_FOR: std::sync::Mutex<String> = std::sync::Mutex::new(String::new());
// With vdlc_crash.txt present: where an access violation in the game's program happened, and who called (first chance, at most 60 lines)
#[link(name = "kernel32")]
extern "system" { fn GetModuleHandleA(n: *const u8) -> usize; fn AddVectoredExceptionHandler(first: u32, f: usize) -> usize; }
unsafe extern "system" fn fell(info: *const [usize; 2]) -> i32 {
    static N: AtomicUsize = AtomicUsize::new(0);
    let (rec, ctx) = ((*info)[0], (*info)[1]);
    let code = *(rec as *const u32);
    let at = *((rec + 16) as *const usize);
    let base = BASE.load(Relaxed);
    if code == 0x8000_0004 && *((ctx + 0x68) as *const usize) & 1 != 0 { return watch::hit(ctx, base); }
    // outside the game's own image: another module, or a jump into nowhere; the game's part of the stack tells who was there
    static OUT: AtomicUsize = AtomicUsize::new(0);
    if code >> 28 == 0xC && (at <= base || at >= base + 0xD00_0000) && OUT.fetch_add(1, Relaxed) < 40 {
        let r = |o: usize| *((ctx + o) as *const usize);
        let mut from = Vec::new();
        for k in 0..400 { match get::<usize>(r(0x98) + 8 * k) { Some(v) => if v > base + 0x1000 && v < base + 0x5F4_0000 { from.push(format!("{:x}", v - base)); if from.len() > 24 { break; } }, None => break } }
        let near = [("kernel32", GetModuleHandleA(b"kernel32.dll\0".as_ptr())), ("ntdll", GetModuleHandleA(b"ntdll.dll\0".as_ptr())), ("vulkan", GetModuleHandleA(b"vulkan-1.dll\0".as_ptr())), ("d3d12", GetModuleHandleA(b"D3D12Core.dll\0".as_ptr()))].into_iter().filter(|m| m.1 != 0 && at > m.1).min_by_key(|m| at - m.1);
        log(&format!("FELL OUTSIDE {code:x} at {at:x} ({near:x?}), touching {:x}; rcx {:x} rdx {:x}; stack {}", *((rec + 40) as *const usize), r(0x80), r(0x88), from.join(" ")));
    }
    if matches!(code, 0xC000_0005 | 0xC000_001D | 0xC000_0094 | 0x8000_0003 | 0xC000_00FD) && at > base && at < base + 0xD00_0000 && N.fetch_add(1, Relaxed) < 60 {
        let r = |o: usize| *((ctx + o) as *const usize);
        let sp = r(0x98);
        let mut from = Vec::new();
        for k in 0..400 { if let Some(v) = get::<usize>(sp + 8 * k) { if v > base + 0x1000 && v < base + 0x5F4_0000 { from.push(format!("{:x}", v - base)); if from.len() > 24 { break; } } } else { break; } }
        log(&format!("FELL {code:x} at {:x}, touching {:x}; rax {:x} rcx {:x} rdx {:x} rbx {:x} rsi {:x} rdi {:x} r8 {:x} r9 {:x} r14 {:x}; stack {}", at - base, *((rec + 40) as *const usize), r(0x78), r(0x80), r(0x88), r(0x90), r(0xA8), r(0xB0), r(0xB8), r(0xC0), r(0xE8), from.join(" ")));
        // everything a later look may need: all registers, the stack, and what lies around each address among them
        let mut all = format!("== {code:x} at {:x}, base {base:x}\n", at - base);
        const NAMES: [&str; 16] = ["rax", "rcx", "rdx", "rbx", "rsp", "rbp", "rsi", "rdi", "r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15"];
        let near = |what: &str, v: usize, all: &mut String| {
            all.push_str(&format!("{what} {v:x}\n"));
            if v < 0x1_0000 || (v > base && v < base + 0xD00_0000) { return; }
            for i in 0..24 { let a = (v & !0xF).wrapping_sub(0x80) + 32 * i; if let Some(b) = get::<[usize; 4]>(a) { all.push_str(&format!("  {a:x}: {:016x} {:016x} {:016x} {:016x}\n", b[0], b[1], b[2], b[3])); } }
        };
        for (k, name) in NAMES.iter().enumerate() { near(name, r(0x78 + 8 * k), &mut all); }
        if let (Some(row), true) = (r(0x90).checked_add(r(0xF0)), r(0xF0) < 0x10_0000) { near("rbx+r15", row, &mut all); near("rbx+r15+100", row + 0x100, &mut all); }
        for k in 0..96 { if let Some(v) = get::<usize>(sp + 8 * k) { all.push_str(&format!("stack+{:x} {v:x}{}\n", 8 * k, if v > base && v < base + 0xD00_0000 { format!(" = {:x}", v - base) } else { String::new() })); } }
        // people and vehicles among the addresses on the stack: +0x30 kind (3 vehicle, 4 person), +0x9C number, +0x20 their line in the lists
        let player = get::<usize>(base + people::JASON).unwrap_or(0);
        let mut told = std::collections::HashSet::new();
        for k in 0..900 { let Some(v) = get::<usize>(sp + 8 * k) else { break };
            for (how, e) in std::iter::once((String::new(), v)).chain((0..40).map(|i| (format!("+{:x} ", 8 * i), get::<usize>(v.wrapping_add(8 * i)).unwrap_or(0)))) {
                if e < 0x1_0000 || !told.insert(e) { continue; }
                let (Some(t), Some(kind), Some(n), Some(line)) = (get::<usize>(e), get::<u8>(e + 0x30), get::<u32>(e + 0x9C), get::<usize>(e + 0x20)) else { continue };
                if !(2..=5).contains(&kind) || n == 0 || n == u32::MAX || t <= base || t >= base + 0xD00_0000 || get::<usize>(line).is_none() { continue; }
                let names: Vec<String> = (0..12).filter_map(|i| get::<u32>(line + 0x10 + 4 * i)).map(|x| format!("{x:x}")).collect();
                all.push_str(&format!("who: stack+{:x} {how}{e:x} kind {kind} number {n:x}{} line {}\n", 8 * k, if e == player { " THE PLAYER" } else { "" }, names.join(" ")));
                log(&format!("who: {how}kind {kind} number {n:x}{}", if e == player { " THE PLAYER" } else { "" }));
            }
        }
        if let Ok(mut o) = std::fs::OpenOptions::new().create(true).append(true).open(here().join("vdlc_fell.txt")) { let _ = std::io::Write::write_all(&mut o, all.as_bytes()); }
        for k in [0x90, 0xE8] { let a = r(k) & !0xF; if let Some(b) = get::<[u32; 24]>(a) { log(&format!("  at {a:x}: {b:08x?}")); } }
    }
    0
}
fn study_level() -> bool { static S: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *S.get_or_init(|| here().join("vdlc_level_log.txt").exists()) }
static KEEP_ON: AtomicUsize = AtomicUsize::new(0);
static LEFT_OUT: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn keep_file(path: usize) -> u64 {
    static WORDS: std::sync::OnceLock<Vec<String>> = std::sync::OnceLock::new();
    // "platform:/x => G:/pack/y": a row of the game's own lists of files opens ours instead. Only rows (128 letters, caller 0x2743C88) can be changed
    static OURS: std::sync::OnceLock<Vec<(String, String)>> = std::sync::OnceLock::new();
    let ours = OURS.get_or_init(|| std::fs::read_to_string(here().join("vdlc_level.txt")).unwrap_or_default().lines().filter(|l| !l.starts_with('#')).filter_map(|l| l.split_once("=>")).map(|(a, b)| (a.trim().to_lowercase(), b.trim().to_string())).collect());
    if !ours.is_empty() {
        let name = cstr(path).to_lowercase();
        if let Some((_, to)) = ours.iter().find(|(a, _)| *a == name && !a.starts_with("platform:/packs/")) {
            let mut at = [0usize; 6];
            let n = RtlCaptureStackBackTrace(0, 6, at.as_mut_ptr(), std::ptr::null_mut()) as usize;
            if at[..n].contains(&(BASE.load(Relaxed) + 0x274_3C88)) && to.len() < 127 && writable(path, 128) {
                if let Some((drive, _)) = to.split_once(":/") {
                    for (name, file) in std::fs::read_to_string(here().join("vdlc_packs.txt")).unwrap_or_default().lines().filter_map(|l| l.trim().split_once(' ')) { if name == drive { drive_of(name, file); } }
                }
                std::ptr::copy_nonoverlapping(format!("{to}\0").as_ptr(), path as *mut u8, to.len() + 1);
                log(&format!("{name}: {to} instead"));
                if study_level() && name.contains("weaponanim") {
                    let mut at = [0usize; 24];
                    let n = RtlCaptureStackBackTrace(0, 24, at.as_mut_ptr(), std::ptr::null_mut()) as usize;
                    let base = BASE.load(Relaxed);
                    log(&format!("{name} asked by {}", at[..n].iter().map(|a| format!("{:x}", a.wrapping_sub(base))).collect::<Vec<_>>().join(" ")));
                }
                return 1;
            }
        }
    }
    let words = WORDS.get_or_init(|| std::fs::read_to_string(here().join("vdlc_level.txt")).unwrap_or_default().lines().map(|l| l.trim().to_lowercase()).filter(|l| l.len() > 3 && !l.starts_with('#') && !l.contains("=>") && !l.contains(" + ")).collect());
    if !words.is_empty() {
        let name = cstr(path).to_lowercase();
        if study_level() { if let Ok(mut l) = ASKED_FOR.lock() { l.push_str(&name); l.push('\n'); if l.len() % 7 == 0 || name.contains("dlc") || l.len() > 200_000 { let _ = std::fs::write(here().join("vdlc_level_asked.txt"), l.as_bytes()); } } }
        if study_level() && (name.contains("modelsets") || name.ends_with("data/dispatch")) {
            let mut at = [0usize; 24];
            let n = RtlCaptureStackBackTrace(0, 24, at.as_mut_ptr(), std::ptr::null_mut()) as usize;
            let base = BASE.load(Relaxed);
            log(&format!("{name} asked by {}", at[..n].iter().map(|a| format!("{:x}", a.wrapping_sub(base))).collect::<Vec<_>>().join(" ")));
        }
        if words.iter().any(|w| !w.starts_with('!') && name.contains(w.as_str())) && !words.iter().any(|w| w.starts_with('!') && name.contains(&w[1..])) {
            LEFT_OUT.fetch_add(1, Relaxed);
            return 0;
        }
    }
    let go: unsafe extern "system" fn(usize) -> u64 = std::mem::transmute(KEEP_ON.load(Relaxed));
    go(path)
}
// After loading the game's script asks for the scenes a player can wake up in (each with its own camera and place in Leonida) and plays one.
// With vdlc_start.txt present there are none: the player starts where they were saved
static SCENES_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn scenes(ctx: usize) -> usize {
    if let Some(r) = get::<usize>(ctx + 8) { if writable(r, 8) { *(r as *mut u64) = 0; } }
    0
}
// While the player's place loads the script shows another place of Leonida from a still camera of its own. In the first minute that camera is not switched on: the picture stays with the player
static CAMS_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn cams(ctx: usize) -> usize {
    let args = get::<usize>(ctx).unwrap_or(0);
    let now = GetTickCount64();
    let since = PLAYER.load(Relaxed);
    let on = get::<u32>(args).unwrap_or(0);
    let start = since == 0 || now < since + 60_000;
    if start { log(&format!("the script's own camera: {on}, {} s after the player", if since == 0 { 0 } else { (now - since) / 1000 })); }
    if start && on != 0 && writable(args, 4) { *(args as *mut u32) = 0; }
    let go: extern "system" fn(usize) -> usize = std::mem::transmute(CAMS_ON.load(Relaxed));
    go(ctx)
}
// The view the script shows for some seconds before it goes to the player: from its loading order until it lets go of the place, the end of the black screen is held back
static VIEW: AtomicUsize = AtomicUsize::new(0);
static VIEW_ON: AtomicUsize = AtomicUsize::new(0);
static FREE_ON: AtomicUsize = AtomicUsize::new(0);
static LIGHT_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn view(ctx: usize) -> usize {
    let since = PLAYER.load(Relaxed);
    if since == 0 || GetTickCount64() < since + 60_000 { VIEW.store(1, Relaxed); }
    let go: extern "system" fn(usize) -> usize = std::mem::transmute(VIEW_ON.load(Relaxed));
    go(ctx)
}
unsafe extern "system" fn free(ctx: usize) -> usize {
    VIEW.store(0, Relaxed);
    let go: extern "system" fn(usize) -> usize = std::mem::transmute(FREE_ON.load(Relaxed));
    go(ctx)
}
unsafe extern "system" fn light(ctx: usize) -> usize {
    if let Some(a) = get::<usize>(ctx).and_then(|a| get::<[u64; 3]>(a)) { log(&format!("light by {:08x} ({} {})", a[0] as u32, a[1] as i32, a[2] as i32)); }
    if VIEW.load(Relaxed) == 1 { log("the view at the start stays black"); return 0; }
    let go: extern "system" fn(usize) -> usize = std::mem::transmute(LIGHT_ON.load(Relaxed));
    go(ctx)
}
// A new game. The story begins with a place of Leonida that is not there and waits for it behind the loading picture, for ever.
// vdlc_newgame_at.txt "x y z heading": the player goes there instead, by the game's own teleport; then the loading picture and the dark end. The story goes on waiting, so no scene and no mission start
static DARK_ON: AtomicUsize = AtomicUsize::new(0);
static DARK: std::sync::Mutex<Vec<u32>> = std::sync::Mutex::new(Vec::new()); // who made the screen dark: only the same number ends it
// 0x3DDC2B0 closes one of the engine's curtains: time, stay closed, colour of the four corners, curtain, 0. After a death the game goes on only when the screen is dark,
// so the curtain does close, but in a colour one can see through
static CURTAIN_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn curtain(ms: i32, stay: u32, colour: *const u32, which: u32, e: u32) -> usize {
    let go: extern "system" fn(i32, u32, *const u32, u32, u32) -> usize = std::mem::transmute(CURTAIN_ON.load(Relaxed));
    let after_death = DEAD.load(Relaxed) + 3000 > GetTickCount64();
    log(&format!("curtain {which} closes: {ms} ms, stays {stay}, colour {:x?}, after a death {after_death}", get::<[u32; 4]>(colour as usize)));
    let clear = [0u32; 4];
    go(ms, stay, if after_death { clear.as_ptr() } else { colour }, which, e)
}
unsafe extern "system" fn dark(ctx: usize) -> usize {
    let a = get::<usize>(ctx).unwrap_or(0);
    let id = get::<u32>(a).unwrap_or(0);
    if let Ok(mut d) = DARK.lock() { if !d.contains(&id) { d.push(id); } { log(&format!("dark by {id:08x} ({:?} {:?} {:?} {:?})", get::<i32>(a + 8), get::<i32>(a + 16), get::<i32>(a + 24), get::<i32>(a + 32))); } }
    let go: extern "system" fn(usize) -> usize = std::mem::transmute(DARK_ON.load(Relaxed));
    go(ctx)
}
const JASON: u32 = 0x072B_3FF4;
const STORY_START: (f32, f32) = (-1782.6, -1909.3);
unsafe fn new_game(x: f32, y: f32, z: f32, now: u64) {
    static AT: std::sync::OnceLock<Option<[f32; 4]>> = std::sync::OnceLock::new();
    static STEP: AtomicUsize = AtomicUsize::new(0);
    static SINCE: AtomicU64 = AtomicU64::new(0);
    static NEW: AtomicUsize = AtomicUsize::new(0);
    let Some(to) = AT.get_or_init(|| { let t = std::fs::read_to_string(here().join("vdlc_newgame_at.txt")).ok()?; let v: Vec<f32> = t.split_whitespace().filter_map(|w| w.parse().ok()).collect(); v.try_into().ok() }) else { return };
    let waited = now.saturating_sub(SINCE.load(Relaxed));
    let next = |s: usize| { STEP.store(s, Relaxed); SINCE.store(now, Relaxed); };
    let go = || { let v = vector(to[0], to[1], to[2]); teleport(&[0, v[0], v[1], to[3].to_bits() as u64, 1, 1, 0, 0, 0, 0]); };
    let there = (x - to[0]).hypot(y - to[1]) < 5.0 && (z - to[2]).abs() < 4.0;
    match STEP.load(Relaxed) {
        0 | 9 if (x - STORY_START.0).hypot(y - STORY_START.1) < 60.0 => { log("a new game"); NEW.store(1, Relaxed); next(1); } // also one begun from the pause menu, later
        // a save made in Leonida waits for its ground in the same way
        0 if now > PLAYER.load(Relaxed) + 15_000 => {
            if (x - to[0]).hypot(y - to[1]) > 7500.0 && native(0x3CC_DFF0, &[])[0] as u32 & 1 == 1 { log("a save of a place that is not there"); NEW.store(0, Relaxed); next(1); } else { next(9); }
        }
        1 if waited > 2500 => {
            // the same curtain, closed at once until all is ready (0x3DDC2B0: time, still closed after, colour, curtain, 0)
            let black = [0xFF00_0000u32; 4];
            let close: extern "system" fn(i32, u32, *const u32, u32, u32) -> usize = std::mem::transmute(BASE.load(Relaxed) + 0x3DD_C2B0);
            close(0, 1, black.as_ptr(), 2, 0);
            go(); next(2);
        }
        2 if there && waited > 1500 => next(3),
        2 if waited > 8000 => { log("the player did not arrive, once more"); go(); next(2); }
        3 if waited > 2000 => {
            native(0x446_2B40, &[]);                                   // SHUTDOWN_LOADING_SCREEN; the screen stays dark
            native(0x445_C750, &[]);                                   // CLEAR_FOCUS
            next(4);
        }
        // _CHANGE_PLAYER_PERSCHAR_ASYNC: the new game begins as Lucia. Jason stands where he lives in Leonida, so the way to the place comes once more
        4 if waited > 4000 => {
            if NEW.load(Relaxed) == 1 && native(0x450_0A90, &[0])[0] as u32 != JASON { log("change to Jason"); native(0x44F_CE20, &[JASON as u64, 0, 0, 0, 0, 0]); }
            next(5);
        }
        5 if NEW.load(Relaxed) == 0 => next(6),
        5 if native(0x450_0A90, &[0])[0] as u32 == JASON && waited > 1500 => { log("it is Jason"); go(); next(6); }
        5 if waited > 15000 => { log("Jason did not come; on with the one there is"); go(); next(6); }
        6 if there && waited > 3000 => {
            VIEW.store(0, Relaxed);
            for id in DARK.lock().map(|d| d.clone()).unwrap_or_default() { native(0x3CD_6350, &[id as u64, 1000, 0]); }
            next(7);
        }
        // The engine has a curtain for each kind of user (98C13D0, 0x14 bytes each); that of the scripts is number 2. The story closed it and will not come to open it: opened as the scripts' own handler does (0x2B1CD19)
        7 if waited > 1500 => {
            native(0x3CD_6210, &[]); // _RESET_GAMEPLAY_CAM_HEADING_AND_PITCH: it looked down after the fall
            if native(0x3CD_4910, &[])[0] as u32 & 1 == 1 {
                let black = [0xFF00_0000u32; 4];
                let open: extern "system" fn(i32, *const u32, u32, u32) -> usize = std::mem::transmute(BASE.load(Relaxed) + 0x1D8_7EB0);
                open(1000, black.as_ptr(), 2, 0);
            }
            native(0x44B_CCC0, &[]); // BUSYSPINNER_OFF
            log("the game starts at the chosen place");
            next(9);
        }
        6 if waited > 8000 => { log("Jason did not arrive, once more"); go(); next(6); }
        _ => {}
    }
}
// Every script the game's scripts start: (script, argument object, entry). vdlc_newgame.txt: scripts (joaat, hex) that are not started
static STARTS_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn starts(ctx: usize) -> usize {
    static OUT: std::sync::OnceLock<Vec<u32>> = std::sync::OnceLock::new();
    let out = OUT.get_or_init(|| std::fs::read_to_string(here().join("vdlc_newgame.txt")).unwrap_or_default().lines().filter(|l| !l.starts_with('#')).filter_map(|l| u32::from_str_radix(l.split_whitespace().next()?, 16).ok()).collect());
    let a = get::<usize>(ctx).unwrap_or(0);
    let (script, entry) = (get::<u32>(a).unwrap_or(0), get::<u32>(a + 16).unwrap_or(0));
    let no = out.contains(&script);
    let since = PLAYER.load(Relaxed);
    let go: extern "system" fn(usize) -> usize = std::mem::transmute(STARTS_ON.load(Relaxed));
    let r = if no { if let Some(r) = get::<usize>(ctx + 8) { if writable(r, 8) { *(r as *mut u64) = 0; } } 0 } else { go(ctx) };
    log(&format!("script start {script:08x} entry {entry:08x} {} s after the player -> {}", if since == 0 { 0 } else { (GetTickCount64() - since) / 1000 }, if no { "left out".into() } else { format!("{:?}", get::<usize>(ctx + 8).and_then(|r| get::<u32>(r))) }));
    r
}
// vdlc_off.txt: address (hex) and name of script functions that shall do nothing; a question among them is answered with no
unsafe extern "system" fn nothing(ctx: usize) -> usize {
    if let Some(r) = get::<usize>(ctx + 8) { if writable(r, 8) { *(r as *mut u64) = 0; } }
    0
}
// The same for a function without an answer. What stands at ctx + 8 is then an old address: a zero written there breaks the scripts' own memory, and the game ends later, when that is swept (0x558F29B)
unsafe extern "system" fn silent(_ctx: usize) -> usize { 0 }
/// true when the handler puts down an answer: "mov rcx, [rsi + 8]" before its last jump
unsafe fn answers(at: usize) -> bool {
    let b: [u8; 0xA0] = get(at).unwrap_or([0; 0xA0]);
    let end = (0..b.len() - 5).find(|&k| b[k] == 0xE9 && at as i64 + k as i64 + 5 + i32::from_le_bytes([b[k + 1], b[k + 2], b[k + 3], b[k + 4]]) as i64 == BASE.load(Relaxed) as i64 + 0x4D9_DAB0).unwrap_or(0);
    b[..end].windows(4).any(|w| w == [0x48, 0x8B, 0x4E, 0x08])
}
// MAP::BLIP_ADD_FOR_...: off for the game's scripts, so that the story puts nothing on the map, but open for our own icons (names.rs) and for what the law puts there: the scripts draw the search
// area of a wanted player this way. All off, the map showed no search area at all
const MAKERS: [usize; 7] = [0x44B_BFE0, 0x44B_C040, 0x44B_C1C0, 0x44B_C150, 0x44B_C0D0, 0x44B_C230, 0x44B_C290];
const LAW_STYLES: [u32; 14] = [
    0x6D6B_E4B8, // asked for as a map area (44BC150) when the chase is over and the heat begins
    0x3ED1_133E, 0xAC3A_2A2B, 0xBA51_183D, 0x914F_7B04, // the search area of a wanted player, made as volumes (44BC290) the moment the stars come; seen in the game without our map
    0x4575_7068, // blip_style_wanted_radius
    0xA0ED_772A, // blip_style_cop
    0xE793_A75A, // blip_style_cop_persistent
    0x318C_617C, // blip_style_enemy
    0xC62E_CC79, 0xA186_D16B, 0xF31D_9A7F, // blip_style_heat_appearance, _outfit, _vehicle
    0x17CE_5DE0, // blip_wanted_star
    0x7CB9_547E, // stands between the search area and the enemy in the engine's own list (615A378)
];
static BLIP_ON: [AtomicUsize; 7] = [const { AtomicUsize::new(0) }; 7];
thread_local! { static OUR_ICON: std::cell::Cell<bool> = const { std::cell::Cell::new(false) }; }
unsafe extern "system" fn blip<const K: usize>(ctx: usize) -> usize {
    static ASKED: std::sync::Mutex<Vec<(usize, u32)>> = std::sync::Mutex::new(Vec::new());
    let style = get::<usize>(ctx).and_then(get::<u32>).unwrap_or(0);
    let open = OUR_ICON.with(|x| x.get()) || LAW_STYLES.contains(&style);
    if let Ok(mut l) = ASKED.lock() { if l.len() < 200 && !l.contains(&(K, style)) { l.push((K, style)); log(&format!("a script asks for a marker {style:08x} by {:x}: {}", MAKERS[K], if open { "made" } else { "left out" })); } }
    if !open { return nothing(ctx); }
    let go: extern "system" fn(usize) -> usize = std::mem::transmute(BLIP_ON[K].load(Relaxed));
    go(ctx)
}
static BLIPS: [unsafe extern "system" fn(usize) -> usize; 7] = [blip::<0>, blip::<1>, blip::<2>, blip::<3>, blip::<4>, blip::<5>, blip::<6>];
unsafe fn off_all(base: usize) {
    static DUMMY: AtomicUsize = AtomicUsize::new(0);
    for l in std::fs::read_to_string(here().join("vdlc_off.txt")).unwrap_or_default().lines() {
        let Some(rva) = l.split_whitespace().next().filter(|_| !l.starts_with('#')).and_then(|x| usize::from_str_radix(x, 16).ok()) else { continue };
        let b: [u8; 12] = get(base + rva).unwrap_or([0; 12]);
        let n = [(&[0x56u8, 0x57, 0x48, 0x83, 0xEC][..], 6), (&[0x56, 0x48, 0x83, 0xEC][..], 5), (&[0x56, 0x57, 0x53, 0x48, 0x83, 0xEC][..], 7), (&[0x48, 0x83, 0xEC][..], 4)].iter().find(|(f, _)| b.starts_with(f)).map_or(0, |x| x.1);
        let answer = answers(base + rva);
        let maker = MAKERS.iter().position(|m| *m == rva);
        let r = if let Some(k) = maker.filter(|_| n >= 5) { lead(base, rva, &b[..n], BLIPS[k] as *const () as usize, &BLIP_ON[k]) } else if n < 5 { Err("not known how it begins") } else { lead(base, rva, &b[..n], if answer { nothing as *const () as usize } else { silent as *const () as usize }, &DUMMY) };
        log(&format!("off {l}: {r:?}{}", if answer { "" } else { ", no answer" }));
    }
}
// Every icon of the map is made here: manager, style, place -> icon or nothing. vdlc_icons.txt: callers (return address, hex) whose icons are left out
static ICON_ON: AtomicUsize = AtomicUsize::new(0);
#[link(name = "ntdll")]
extern "system" { fn RtlCaptureStackBackTrace(skip: u32, count: u32, out: *mut usize, hash: *mut u32) -> u16; }
unsafe extern "system" fn icon(this: usize, style: u32, place: usize, d: usize) -> usize {
    static OUT: std::sync::OnceLock<Vec<usize>> = std::sync::OnceLock::new();
    static SEEN: std::sync::Mutex<Vec<(usize, u32)>> = std::sync::Mutex::new(Vec::new());
    let out = OUT.get_or_init(|| std::fs::read_to_string(here().join("vdlc_icons.txt")).unwrap_or_default().lines().filter(|l| !l.starts_with('#')).filter_map(|l| usize::from_str_radix(l.split_whitespace().next()?, 16).ok()).collect());
    let mut f = [0usize; 6];
    let n = RtlCaptureStackBackTrace(0, 6, f.as_mut_ptr(), std::ptr::null_mut()) as usize;
    let base = BASE.load(Relaxed);
    let from: Vec<usize> = f[..n].iter().map(|x| x.wrapping_sub(base)).filter(|x| *x < 0xC00_0000).collect();
    let by = from.first().copied().unwrap_or(0);
    if let Ok(mut l) = SEEN.lock() { if l.len() < 300 && !l.contains(&(by, style)) { l.push((by, style)); log(&format!("icon {style:08x} from {from:x?}")); } }
    if from.iter().any(|x| out.contains(x)) { return 0; }
    let go: extern "system" fn(usize, u32, usize, usize) -> usize = std::mem::transmute(ICON_ON.load(Relaxed));
    go(this, style, place, d)
}
// ---- STUDY: which script functions the game's own scripts call while it starts (vdlc_spy.txt present) ----
const SPIED: usize = 109;
static SPY_ON: [AtomicUsize; SPIED] = [const { AtomicUsize::new(0) }; SPIED];
static SPY_N: [AtomicUsize; SPIED] = [const { AtomicUsize::new(0) }; SPIED];
static SPY: [(usize, &str, &[u8]); SPIED] = [
    (0x3ccd830, "CAMERA::ALLOW_MOTION_BLUR_DECAY", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3ccd8e0, "CAMERA::ATTACH_CAM_TO_ENTITY", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x48]),
    (0x3ccd950, "CAMERA::ATTACH_CAM_TO_PED_BONE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x58]),
    (0x3ccfe80, "CAMERA::CREATE_CAMERA", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3ccfee0, "CAMERA::CREATE_CAMERA_WITH_PARAMS", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x58]),
    (0x3cd00e0, "CAMERA::DESTROY_CAM", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd0130, "CAMERA::DETACH_CAM", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd5500, "CAMERA::POINT_CAM_AT_COORD", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x38]),
    (0x3cd5560, "CAMERA::POINT_CAM_AT_ENTITY", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x48]),
    (0x3cd55d0, "CAMERA::POINT_CAM_AT_PED_BONE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x58]),
    (0x3cd64a0, "CAMERA::SET_CAM_ACTIVE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd6440, "CAMERA::SET_CAM_ACTIVE_WITH_INTERP", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd64f0, "CAMERA::SET_CAM_CONTROLS_MINI_MAP_HEADING", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd6540, "CAMERA::SET_CAM_COORD", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x38]),
    (0x3cd65a0, "CAMERA::SET_CAM_FAR_CLIP", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd6640, "CAMERA::SET_CAM_FOV", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd6690, "CAMERA::SET_CAM_MOTION_BLUR_STRENGTH", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd66e0, "CAMERA::SET_CAM_NEAR_CLIP", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd67e0, "CAMERA::SET_CAM_ROT", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x38]),
    (0x44621c0, "CAMERA::SET_CAM_SPLINE_SMOOTHING_STYLE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd68a0, "CAMERA::SET_CINEMATIC_CAM_SHAKE_AMPLITUDE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd7460, "CAMERA::SET_FOLLOW_PED_CAM_VIEW_MODE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3c153a0, "CAMERA::SET_GAMEPLAY_CAM_MAX_MOTION_BLUR_STRENGTH_THIS_UPDATE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd74b0, "CAMERA::SET_GAMEPLAY_CAM_SHAKE_AMPLITUDE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd8d50, "CAMERA::SHAKE_CAM", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd8df0, "CAMERA::SHAKE_GAMEPLAY_CAM", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd8e40, "CAMERA::SHAKE_SCRIPT_GLOBAL", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd9240, "CAMERA::STOP_CAM_POINTING", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd9290, "CAMERA::STOP_CAM_SHAKING", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd92e0, "CAMERA::STOP_CINEMATIC_CAM_SHAKING", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd9330, "CAMERA::STOP_CODE_GAMEPLAY_HINT", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd9380, "CAMERA::STOP_GAMEPLAY_CAM_SHAKING", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd9430, "CAMERA::STOP_RENDERING_SCRIPT_CAMS_USING_CATCH_UP", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd9490, "CAMERA::STOP_SCRIPT_GLOBAL_SHAKING", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3ccd9d0, "CAMERA::_CAM_ATTACH_TO_ENTITY_AT_CURRENT_POSITION", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x38]),
    (0x3ccda30, "CAMERA::_CAM_ATTACH_TO_ENTITY_OFFSET", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x48]),
    (0x3ccdb70, "CAMERA::_CAM_SET_GAMEPLAY_HEADING_AND_PITCH", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3ccdbd0, "CAMERA::_CAM_SET_GAMEPLAY_RELATIVE_HEADING_AND_PITCH", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3ccdc30, "CAMERA::_CAM_SET_GAMEPLAY_WORLD_HEADING", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3ccdc90, "CAMERA::_CAM_SET_SCRIPTED_SCENE_MODE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3ccdce0, "CAMERA::_CAM_SET_VIEW_MODE_LOCKED", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cce0d0, "CAMERA::_CLEAR_CAM_DOF_PARAMS", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cce2b0, "CAMERA::_CLEAR_FOLLOW_PED_CAM_VIEW_MODE", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x3212b70, "CAMERA::_CREATE_CAMERA_DATA_REQUEST", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3212cb0, "CAMERA::_CREATE_CAMERA_POI", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3212b20, "CAMERA::_CREATE_CAMERA_VIEW_MODE_OVERRIDE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3212ad0, "CAMERA::_CREATE_CUSTOM_CAMERA_REQUEST", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3212bc0, "CAMERA::_CREATE_GAMEPLAY_HINT", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3212c60, "CAMERA::_CREATE_LETTER_BOX_REQUEST", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3212a30, "CAMERA::_CREATE_PHOTO_MODE_CAMERA", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x32129e0, "CAMERA::_CREATE_SCRIPTED_SHOT_LOCATION", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd0020, "CAMERA::_CUT_GAMEPLAY_CAM_TO_RELATIVE_HEADING_AND_PITCH", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd0180, "CAMERA::_DISABLE_CAM_ATTACHMENT", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cda780, "CAMERA::_DISPATCH_CAMERA_RESET", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd0890, "CAMERA::_FORCE_CINEMATIC_CAM_RENDERING", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd08f0, "CAMERA::_FORCE_CINEMATIC_VEHICLE_CAM", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd0940, "CAMERA::_FORCE_GAMEPLAY_CAM_HEADING_LIMITS", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd38f0, "CAMERA::_INITIATE_SCREEN_FADE_OUT", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x48]),
    (0x3cd4c30, "CAMERA::_LOAD_CAMERA_DATA_DICT", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x44609c0, "CAMERA::_OVERRIDE_GAMEPLAY_CAM_HEADING_AND_PITCH_AFTER_SWITCH", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x4460a60, "CAMERA::_OVERRIDE_NEXT_GAMEPLAY_CAM_HEADING_AND_PITCH", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd58a0, "CAMERA::_REGISTER_HEADSHOT_EXECUTE_SLOWCAM_PED", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x38]),
    (0x3cd6250, "CAMERA::_RESET_GAMEPLAY_CAM_HEADING", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x3cd6210, "CAMERA::_RESET_GAMEPLAY_CAM_HEADING_AND_PITCH", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x3c11de0, "CAMERA::_RESET_GAMEPLAY_CAM_MOTION_BLUR_SCALE", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x3cd6290, "CAMERA::_RESET_GAMEPLAY_CAM_PITCH", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x3cd6350, "CAMERA::_REVOKE_SCREEN_FADE_OUT", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd6850, "CAMERA::_SET_CAMERA_AIM_ZOOM_BLEND", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd65f0, "CAMERA::_SET_CAM_FOCUS_DISTANCE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd6b10, "CAMERA::_SET_CUSTOM_CAM_DOF_PARAMS", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd6bb0, "CAMERA::_SET_DIRECTOR_HINT_PED", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x38]),
    (0x3cd7500, "CAMERA::_SET_GAMEPLAY_DIRECTOR_FLAG", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd7550, "CAMERA::_SET_GAMEPLAY_DIRECTOR_SHAKE_AMPLITUDE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd76e0, "CAMERA::_SET_LENS_MODEL_OF_CAM", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd7730, "CAMERA::_SET_LOOK_SENSITIVITY_SCALE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd88b0, "CAMERA::_SET_SCRIPTED_CAM_FLAG", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd8860, "CAMERA::_SET_SCRIPT_GLOBAL_SHAKE_AMPLITUDE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd8af0, "CAMERA::_SET_VEHICLE_CAM_OVERRIDE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd8c10, "CAMERA::_SET_VIEW_MODE_FIRST_PERSON", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd93d0, "CAMERA::_STOP_RENDERING_SCRIPT_CAMS_USING_BLEND", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd9730, "CAMERA::_TRIGGER_CINEMATIC_CAM_EXIT", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x3cd9770, "CAMERA::_TRIGGER_GAMEPLAY_CAM_RESET", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x3cd9a40, "CAMERA::_UNFLAG_HEADSHOT_EXECUTE_SLOWCAM_PED", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x38]),
    (0x3cd9b40, "CAMERA::_UNLOAD_CAMERA_DATA_DICT", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3c0edd0, "GRAPHICS::ANIMPOSTFX_IS_PRELOADING_BY_STACKHASH", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x4bd8430, "PED::SET_PED_CAN_TELEPORT_TO_GROUP_LEADER", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x48]),
    (0x4509330, "PLAYER::START_PLAYER_TELEPORT", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x58]),
    (0x45093d0, "PLAYER::STOP_PLAYER_TELEPORT", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x450ac70, "PLAYER::UPDATE_PLAYER_TELEPORT", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x44fc690, "PLAYER::_ALTER_PLAYER_ACTION_SET_HELP_TEXT", &[0x56, 0x48, 0x83, 0xec, 0x50]),
    (0x45092d0, "PLAYER::_START_PLAYER_SWITCH_SCENE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x4460930, "SCRIPT::SET_NO_LOADING_SCREEN", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x4462b40, "SCRIPT::SHUTDOWN_LOADING_SCREEN", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x445c750, "STREAMING::CLEAR_FOCUS", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x44607c0, "STREAMING::LOAD_SCENE_START", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x48]),
    (0x4460840, "STREAMING::LOAD_SCENE_START_SPHERE", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x38]),
    (0x44608b0, "STREAMING::LOAD_SCENE_STOP", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x44608f0, "STREAMING::NEW_LOAD_SCENE_STOP", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x446a1c0, "STREAMING::SET_FOCUS_ENTITY", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x38]),
    (0x446a220, "STREAMING::SET_FOCUS_POS_AND_VEL", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x48]),
    (0x44626d0, "STREAMING::SET_PLAYER_SWITCH_ESTABLISHING_SHOT", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x4462720, "STREAMING::SET_PLAYER_SWITCH_OUTRO", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x58]),
    (0x4464e70, "STREAMING::STOP_PLAYER_SWITCH", &[0x56, 0x48, 0x83, 0xec, 0x20]),
    (0x3c07090, "STREAMING::_DELETE_FOCUS_FRUSTUM", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3c07040, "STREAMING::_DELETE_FOCUS_FRUSTUM_AFTER_TIME", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x4460b70, "STREAMING::_PREFETCH_PLAYER_SWITCH_AREA", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x38]),
    (0x4a953e0, "STREAMING::_SETUP_STREAMING_FOCUS", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x38]),
    (0x4462f30, "STREAMING::_START_PLAYER_SWITCH_LONG", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x28]),
    (0x3cd91e0, "STREAMING::_START_UNLOADING_GUID_ASSET", &[0x56, 0x57, 0x48, 0x83, 0xec, 0x38]),
];
thread_local! { static ME: std::cell::Cell<u32> = const { std::cell::Cell::new(0) }; }
unsafe extern "system" fn spy<const K: usize>(ctx: usize) -> usize {
    let n = SPY_N[K].fetch_add(1, Relaxed);
    if n < 4 {
        let (args, count) = (ptr(ctx + 8).map_or(0, |_| get::<usize>(ctx).unwrap_or(0)), 6usize);
        let show: Vec<String> = (0..count).filter_map(|k| get::<u64>(args + 8 * k)).map(|v| {
            let (a, b) = (f32::from_bits(v as u32), f32::from_bits((v >> 32) as u32));
            let real = |x: f32| x.abs() > 1e-3 && x.abs() < 1e5;
            if real(a) || real(b) { format!("{a:.2}/{b:.2}") } else { format!("{v:x}") }
        }).collect();
        log(&format!("SPY {} {} script {:x} ({})", GetTickCount64() % 10_000_000, SPY[K].1, ME.with(|m| m.get()), show.join(", ")));
    }
    let go: extern "system" fn(usize) -> usize = std::mem::transmute(SPY_ON[K].load(Relaxed));
    go(ctx)
}
unsafe fn spy_all(base: usize) {
    let to: [usize; SPIED] = [spy::<0> as *const () as usize, spy::<1> as *const () as usize, spy::<2> as *const () as usize, spy::<3> as *const () as usize, spy::<4> as *const () as usize, spy::<5> as *const () as usize, spy::<6> as *const () as usize, spy::<7> as *const () as usize, spy::<8> as *const () as usize, spy::<9> as *const () as usize, spy::<10> as *const () as usize, spy::<11> as *const () as usize, spy::<12> as *const () as usize, spy::<13> as *const () as usize, spy::<14> as *const () as usize, spy::<15> as *const () as usize, spy::<16> as *const () as usize, spy::<17> as *const () as usize, spy::<18> as *const () as usize, spy::<19> as *const () as usize, spy::<20> as *const () as usize, spy::<21> as *const () as usize, spy::<22> as *const () as usize, spy::<23> as *const () as usize, spy::<24> as *const () as usize, spy::<25> as *const () as usize, spy::<26> as *const () as usize, spy::<27> as *const () as usize, spy::<28> as *const () as usize, spy::<29> as *const () as usize, spy::<30> as *const () as usize, spy::<31> as *const () as usize, spy::<32> as *const () as usize, spy::<33> as *const () as usize, spy::<34> as *const () as usize, spy::<35> as *const () as usize, spy::<36> as *const () as usize, spy::<37> as *const () as usize, spy::<38> as *const () as usize, spy::<39> as *const () as usize, spy::<40> as *const () as usize, spy::<41> as *const () as usize, spy::<42> as *const () as usize, spy::<43> as *const () as usize, spy::<44> as *const () as usize, spy::<45> as *const () as usize, spy::<46> as *const () as usize, spy::<47> as *const () as usize, spy::<48> as *const () as usize, spy::<49> as *const () as usize, spy::<50> as *const () as usize, spy::<51> as *const () as usize, spy::<52> as *const () as usize, spy::<53> as *const () as usize, spy::<54> as *const () as usize, spy::<55> as *const () as usize, spy::<56> as *const () as usize, spy::<57> as *const () as usize, spy::<58> as *const () as usize, spy::<59> as *const () as usize, spy::<60> as *const () as usize, spy::<61> as *const () as usize, spy::<62> as *const () as usize, spy::<63> as *const () as usize, spy::<64> as *const () as usize, spy::<65> as *const () as usize, spy::<66> as *const () as usize, spy::<67> as *const () as usize, spy::<68> as *const () as usize, spy::<69> as *const () as usize, spy::<70> as *const () as usize, spy::<71> as *const () as usize, spy::<72> as *const () as usize, spy::<73> as *const () as usize, spy::<74> as *const () as usize, spy::<75> as *const () as usize, spy::<76> as *const () as usize, spy::<77> as *const () as usize, spy::<78> as *const () as usize, spy::<79> as *const () as usize, spy::<80> as *const () as usize, spy::<81> as *const () as usize, spy::<82> as *const () as usize, spy::<83> as *const () as usize, spy::<84> as *const () as usize, spy::<85> as *const () as usize, spy::<86> as *const () as usize, spy::<87> as *const () as usize, spy::<88> as *const () as usize, spy::<89> as *const () as usize, spy::<90> as *const () as usize, spy::<91> as *const () as usize, spy::<92> as *const () as usize, spy::<93> as *const () as usize, spy::<94> as *const () as usize, spy::<95> as *const () as usize, spy::<96> as *const () as usize, spy::<97> as *const () as usize, spy::<98> as *const () as usize, spy::<99> as *const () as usize, spy::<100> as *const () as usize, spy::<101> as *const () as usize, spy::<102> as *const () as usize, spy::<103> as *const () as usize, spy::<104> as *const () as usize, spy::<105> as *const () as usize, spy::<106> as *const () as usize, spy::<107> as *const () as usize, spy::<108> as *const () as usize];
    for k in 0..SPIED {
        if let Err(e) = lead(base, SPY[k].0, SPY[k].2, to[k], &SPY_ON[k]) { log(&format!("spy {}: {e}", SPY[k].1)); }
    }
}
// With vdlc_quiet.txt present the game's own switches for its random people and vehicles are off (vehicles and people made by scripts are not touched)
/// Marks every place of the map as visited, a point every `step` metres. false: the map is not ready
unsafe fn reveal(step: f32) -> bool {
    let fog = ptr(BASE.load(Relaxed) + 0x7BC_7EA8).unwrap_or(0);
    let (list, count) = (get::<usize>(fog + 0x120).unwrap_or(0), get::<u32>(fog + 0x128).unwrap_or(0));
    let Some(zone) = (0..count.min(64) as usize).filter_map(|k| ptr(list + 8 * k)).find_map(|n| get::<u32>(n)) else { return false };
    let (mut n, from) = (0, GetTickCount64());
    // the sea far out in wide steps, the game's own land in fine ones (its areas are small there)
    for (x0, y0, x1, y1, step) in [(-20000.0f32, -20000.0f32, 20000.0, 20000.0, 4.0 * step), (-13400.0, -9800.0, 5200.0, 11300.0, step)] {
        let mut y = y0;
        while y <= y1 {
            let mut x = x0;
            while x <= x1 { let v = vector(x, y, 0.0); native(0x44C_26C0, &[v[0], v[1], zone as u64]); n += 1; x += step; }
            y += step;
        }
    }
    log(&format!("{n} places marked as visited in {} ms", GetTickCount64() - from));
    true
}
static FOG: AtomicUsize = AtomicUsize::new(1);
static FRAME: AtomicU64 = AtomicU64::new(0);
static PLAYER: AtomicU64 = AtomicU64::new(0); // since when there is a player
unsafe fn quiet(now: u64) {
    let since = PLAYER.load(Relaxed);
    if since == 0 || now < since + 1000 { return; }
    static ON: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    if !*ON.get_or_init(|| here().join("vdlc_quiet.txt").exists()) { return; }
    let last = FRAME.load(Relaxed);
    if now < last + 5 || FRAME.compare_exchange(last, now, Relaxed, Relaxed).is_err() { return; }
    // vdlc_life.txt: the city lives (its own walkable ground, roads and lists are there): the switches for people, cars and police stay on
    static LIFE: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    let life = *LIFE.get_or_init(|| here().join("vdlc_life.txt").exists());
    if !life { for each_frame in [0x4BD_8960usize, 0x4BD_B5E0, 0x4BD_BD40, 0x4A9_08C0, 0x4A9_0FD0, 0x4A9_2990] { native(each_frame, &[0, 0]); } } // people, people at their places, walkers, parked cars, random cars, cars
    static KEYS: std::sync::OnceLock<Vec<u32>> = std::sync::OnceLock::new();
    for k in KEYS.get_or_init(|| std::fs::read_to_string(here().join("vdlc_keys.txt")).unwrap_or_default().lines().filter(|l| l.starts_with("INPUT_")).map(|l| joaat(l.trim())).collect()) { native(0x4BC_94F0, &[0, *k as u64, 1]); } // controls that do nothing
    // names on the pause map: the list of its labels is empty
    names::labels();
    static SEEN: AtomicUsize = AtomicUsize::new(0);
    if SEEN.load(Relaxed) == 0 && now > since + 12_000 { SEEN.store(1, Relaxed); if !reveal(50.0) { log("the map was not ready to be marked"); } }
    static SLOW: AtomicU64 = AtomicU64::new(0);
    if now > SLOW.load(Relaxed) + 2000 {
        SLOW.store(now, Relaxed);
        native(0x44C_2820, &[FOG.load(Relaxed) as u64]); // no fog over places not visited yet
        for no in [0x4A9_0F80usize, 0x4A9_0F30, 0x4BD_5F60] { if !life || no == 0x4A9_0F30 { native(no, &[0, 0]); } else if no == 0x4A9_0F80 { native(no, &[1, 0]); } } // trains, boats, police
    }
}
// ---- NO DEATH BEYOND THE BORDER, NO WEAR OF VEHICLES THERE, NO DEATH CAMERA (from the first project, plugin/vc2vi_map and vc2vi_death.luau; docs/NATIVE-MAP.md, LEVEL.md, DEATH-AND-CAMERAS.md) ----
// 0x4BC3070 goes through a list of effects on an entity; the border's has the kind 0x5595784F and kills after 61 s outside. Any other death goes on
static DEADLY_ON: AtomicUsize = AtomicUsize::new(0);
static BORDER_SEEN: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn deadly(a: usize, who: usize, list: usize) {
    let n = get::<u32>(list + 0x1C).unwrap_or(0) as usize;
    let border = (0..n.min(64)).any(|k| {
        let e = list + 0x20 + k * 0x78;
        get::<u32>(e + 0x1C) == Some(0x5595_784F) && get::<u8>(e + 0x70).is_some_and(|f| f & 1 != 0) && get::<usize>(e + 0x38).and_then(|d| get::<u8>(d + 0xC0)).is_some_and(|f| f & 4 != 0)
    });
    if here_study() { for k in 0..n.min(64) {
        let e = list + 0x20 + k * 0x78;
        if get::<u8>(e + 0x70).is_some_and(|f| f & 1 != 0) && get::<usize>(e + 0x38).and_then(|d| get::<u8>(d + 0xC0)).is_some_and(|f| f & 4 != 0) {
            log(&format!("DEADLY {} kind {:x} entry {k} of {n} def {:x?}", GetTickCount64() % 10_000_000, get::<u32>(e + 0x1C).unwrap_or(0), get::<usize>(e + 0x38).and_then(|d| get::<[u32; 6]>(d))));
        }
    } }
    if border { if BORDER_SEEN.fetch_add(1, Relaxed) == 0 { log("the border wanted to kill and was stopped"); } return; }
    let go: extern "system" fn(usize, usize, usize) = std::mem::transmute(DEADLY_ON.load(Relaxed));
    go(a, who, list)
}
// 0x10DAD80 starts an effect on a being and takes its health in the same step, before 0x4BC3070 is asked. +0x194 = kind. For beings that are not to be touched the game
// itself leaves here with 0; the border's effect does the same now
static EFFECT_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn effect(who: usize, a: usize, b: usize) -> f32 {
    let kind = get::<u32>(who + 0x194).unwrap_or(0);
    if here_study() { log(&format!("EFFECT {} kind {kind:x}", GetTickCount64() % 10_000_000)); }
    if kind == 0x5595_784F { if BORDER_SEEN.fetch_add(1, Relaxed) == 0 { log("the border's effect was not started"); } return 0.0; }
    let go: extern "system" fn(usize, usize, usize) -> f32 = std::mem::transmute(EFFECT_ON.load(Relaxed));
    go(who, a, b)
}
// STUDY (vdlc_deaths_log.txt): 0xB4AF30 writes the state of a being, 5 and 6 are dead. Who ordered it?
fn here_study() -> bool { static ON: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *ON.get_or_init(|| here().join("vdlc_deaths_log.txt").exists()) }
static STATE_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn state(id: u32, to: u8) -> usize {
    if to >= 5 {
        let mut f = [0usize; 24];
        let n = RtlCaptureStackBackTrace(0, 24, f.as_mut_ptr(), std::ptr::null_mut()) as usize;
        let from: Vec<usize> = f[..n].iter().map(|x| x.wrapping_sub(BASE.load(Relaxed))).filter(|x| *x < 0xC00_0000).collect();
        log(&format!("DEATH {} id {id:x} state {to} from {from:x?}", GetTickCount64() % 10_000_000));
    }
    let go: extern "system" fn(u32, u8) -> usize = std::mem::transmute(STATE_ON.load(Relaxed));
    go(id, to)
}
// 0x2529B0 turns an event into damage of one part of a vehicle; the border's event has these four values. Scale 0 is the function's own way for "no damage"
static WEAR_ON: AtomicUsize = AtomicUsize::new(0);
static WORN: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn wear(a: usize, scale: f32, event: usize, part: usize, out: usize) {
    let at = |o: usize| ((event + o) as *const u32).read_unaligned();
    let border = at(0x1328) == 0x402A_95E0 && at(0x180C) == 8 && at(0x1800) == 200f32.to_bits() && at(0x1804) == (-1f32).to_bits();
    if border && WORN.fetch_add(1, Relaxed) == 0 { log("the border wanted to break a vehicle and was stopped"); }
    let go: extern "system" fn(usize, f32, usize, usize, usize) = std::mem::transmute(WEAR_ON.load(Relaxed));
    go(a, if border { 0.0 } else { scale }, event, part, out)
}
// The game itself gets the player up at the same place after a death. Only the look of death goes: red picture, slow time, black screen.
// Waking the ped ourselves (RESURRECT_PED, NETWORK_RESURRECT_LOCAL_PLAYER) froze the game: both wait for the ped's movement and for the physics, which wait for the scripts
/// The plate with the name of the place above the minimap (Leonida's towns, its ocean): each name is a part of a script area (docs/NAME-PLATE.md). Type 9 is the plate; as type 3 it shows nothing
unsafe fn no_plates(now: u64) {
    static NEXT: AtomicU64 = AtomicU64::new(0);
    static ALL: AtomicUsize = AtomicUsize::new(0);
    let since = PLAYER.load(Relaxed);
    if since == 0 || now < NEXT.load(Relaxed) || !here().join("vdlc_quiet.txt").exists() { return; }
    NEXT.store(now + 5000, Relaxed);
    let base = BASE.load(Relaxed);
    let (Some(table), room) = (ptr(base + 0xAB5_D230), get::<u32>(base + 0xAB5_D228).unwrap_or(0) as usize) else { return };
    let mut n = 0;
    for k in 0..room.min(20_000) {
        let Some([id, area]) = get::<[usize; 2]>(table + 16 * k) else { break };
        if id as u32 == 0 || area < 0x1_0000 { continue; }
        let (Some(list), count) = (ptr(area + 0x28), get::<u32>(area + 0x24).unwrap_or(0) as usize) else { continue };
        for part in (0..count.min(64)).filter_map(|j| ptr(list + 8 * j)) {
            if get::<usize>(part) == Some(base + 0x653_F780) && get::<u32>(part + 0x20) == Some(9) && !get::<u32>(part + 8).is_some_and(names::ours) && writable(part + 0x20, 4) { *((part + 0x20) as *mut u32) = 3; n += 1; }
        }
    }
    if n > 0 { log(&format!("{} names of places above the minimap left out", ALL.fetch_add(n, Relaxed) + n)); }
}
static DEAD: AtomicU64 = AtomicU64::new(0); // last moment at which the player was seen dead
static CALM_AT: AtomicUsize = AtomicUsize::new(0);
static CALM_N: AtomicUsize = AtomicUsize::new(0);
static TICKS: AtomicUsize = AtomicUsize::new(0);
unsafe fn teleport(args: &[u64]) { doors::let_go(); timed(START_PLAYER_TELEPORT, args); }
unsafe fn timed(rva: usize, args: &[u64]) -> [u64; 16] { CALM_N.fetch_add(1, Relaxed); CALM_AT.store(rva, Relaxed); let r = native(rva, args); CALM_AT.store(0, Relaxed); r }
static BED: std::sync::Mutex<Option<([f32; 4], u64, u32, u8)>> = std::sync::Mutex::new(None); // the hospital the player is on the way to, next step at, orders given, step
/// vdlc_hospitals.txt, a line each: "x y z heading". After a death the player gets up at the nearest one
fn hospitals() -> &'static [[f32; 4]] {
    static H: std::sync::OnceLock<Vec<[f32; 4]>> = std::sync::OnceLock::new();
    H.get_or_init(|| std::fs::read_to_string(here().join("vdlc_hospitals.txt")).unwrap_or_default().lines()
        .filter_map(|l| l.split_whitespace().take(4).filter_map(|w| w.parse().ok()).collect::<Vec<f32>>().try_into().ok()).collect())
}
fn stations() -> &'static [[f32; 4]] {
    static H: std::sync::OnceLock<Vec<[f32; 4]>> = std::sync::OnceLock::new();
    H.get_or_init(|| std::fs::read_to_string(here().join("vdlc_stations.txt")).unwrap_or_default().lines()
        .filter_map(|l| l.split_whitespace().take(4).filter_map(|w| w.parse().ok()).collect::<Vec<f32>>().try_into().ok()).collect())
}
/// San Andreas' own borders of its cities (map.zon, moved to our place): 1 Los Santos, 2 San Fierro, 3 Las Venturas, 0 the country
fn city(x: f32, y: f32) -> u8 {
    const BOXES: [(f32, f32, f32, f32, u8); 6] = [(685.0, 476.1, 3000.0, 3000.0, 3), (-3000.0, -742.3, -1270.5, 1530.2, 2), (-1270.5, -402.5, -1038.4, 832.5, 2), (-1038.4, -145.5, -897.5, 376.6, 2), (480.0, -3000.0, 3000.0, -850.0, 1), (80.0, -2101.6, 1075.0, -1239.6, 1)];
    let (x, y) = (x - 1800.0, y - 5600.0);
    BOXES.iter().find(|b| x >= b.0 && x <= b.2 && y >= b.1 && y <= b.3).map_or(0, |b| b.4)
}
/// the place of the list one goes to: the nearest in the same city, and only outside of the cities simply the nearest
fn nearest(all: &'static [[f32; 4]], x: f32, y: f32) -> Option<(f32, &'static [f32; 4])> {
    let c = city(x, y);
    let far = |h: &[f32; 4]| (h[0] - x).hypot(h[1] - y) + if c != 0 && city(h[0], h[1]) != c { 1e6 } else { 0.0 };
    all.iter().map(|h| (far(h), h)).min_by(|a, b| a.0.total_cmp(&b.0))
}
unsafe fn calm(now: u64) {
    static NEXT: AtomicU64 = AtomicU64::new(0);
    static ON: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    static STATE: std::sync::Mutex<(u64, [u64; 2], u64, u64, bool)> = std::sync::Mutex::new((0, [0; 2], 0, 0, false)); // died at, place, heading, tidy until, camera to be put back
    let since = PLAYER.load(Relaxed);
    if since == 0 || now < since + 3000 { return; }
    if now < NEXT.load(Relaxed) || !*ON.get_or_init(|| here().join("vdlc_calm.txt").exists()) { return; }
    // only where a script stands in its own room, like hand(): called from another place, the first death froze the game
    let slots: usize;
    std::arch::asm!("mov {}, gs:[0x58]", out(reg) slots, options(nostack, readonly));
    let slot = *(slots as *const usize);
    if slot == 0 || get::<u32>(slot + 0x1454).map_or(true, |x| x == u32::MAX) { return; }
    let Ok(mut s) = STATE.try_lock() else { return };
    NEXT.store(now + 12, Relaxed);
    static WATCH: std::sync::Once = std::sync::Once::new();
    WATCH.call_once(|| { std::thread::spawn(|| { let mut old = (0, 0); loop {
        std::thread::sleep(std::time::Duration::from_millis(2500));
        let new = (CALM_N.load(Relaxed), TICKS.load(Relaxed));
        if new.1 == old.1 && new.1 != 0 { log(&format!("STANDS: inside {:x}, calls {} ticks {}", CALM_AT.load(Relaxed), new.0, new.1)); std::thread::sleep(std::time::Duration::from_secs(20)); }
        old = new;
    } }); });
    let me = timed(PLAYER_PED_ID, &[]);
    if me[0] == 0 && me[1] == 0 { return; } // the first cell alone may be 0
    let tidy = || { timed(0x3C1_7330, &[]); timed(0x3C0_66F0, &[]); timed(0x3E9_1720, &[1f32.to_bits() as u64]); }; // ANIMPOSTFX_STOP_ALL, CLEAR_TIMECYCLE_MODIFIER, SET_TIME_SCALE
    static STARS: std::sync::Once = std::sync::Once::new();
    STARS.call_once(|| { timed(0x3E9_0B70, &[6]); log("six stars allowed"); }); // SET_MAX_WANTED_LEVEL
    if !study_without("doors") { doors::doors(now, || { let p = timed(GET_ENTITY_COORDS, &[me[0], me[1], 1]); Some([f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)]) }); }
    { // GET_FINAL_RENDERED_CAM_COORD
        let of = |p: [u64; 16]| [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)];
        let at = of(timed(GET_ENTITY_COORDS, &[me[0], me[1], 1]));
        hop::hop([me[0], me[1]]);
        if !study_without("doors") { doors::aloft(now, [me[0], me[1]], at, timed(0x4BF_5E90, &[me[0], me[1], 0])[0] as u8 & 1 == 0); }
        let at = of(timed(GET_ENTITY_COORDS, &[me[0], me[1], 1]));
        if !study_without("portal") { portal::portals(now, of(timed(0x3CD_2F10, &[])), at); }
        if !study_without("eyes") { eyes::eyes(now, me, at); }
        if !study_without("gangs") { gangs::gangs(now, me, at); }
        if !study_without("plates") { plates::plates(now, me, at); }
        if !study_without("patrol") { patrol::patrol(now, me); }
        if !study_without("cheats") { cheats::cheats(now, me); }
        if !study_without("heights") { heights::heights(now, me); }
        if !study_without("trains") { trains::trains(now); }
        if !study_without("lakes") { lakes::lakes_calm(now, at); }
    }
    let dead = |me: &[u64; 16]| timed(0x4BD_0030, &[me[0], me[1], 1])[0] as u8 & 1 == 1; // IS_PED_DEAD_OR_DYING
    if dead(&me) {
        if s.0 == 0 {
            let at = timed(GET_ENTITY_COORDS, &[me[0], me[1], 0]);
            *s = (now, [at[0], at[1]], timed(0x3C0_9ED0, &[me[0], me[1]])[0] & 0xFFFF_FFFF, 0, false);
            log("the player died");
        }
        static TIDIED: AtomicU64 = AtomicU64::new(0);
        if now >= TIDIED.load(Relaxed) + 12 { TIDIED.store(now, Relaxed); tidy(); }
        DEAD.store(now, Relaxed);
        return;
    }
    if s.0 != 0 {
        log(&format!("up again after {} ms", now - s.0));
        let at = [f32::from_bits(s.1[0] as u32), f32::from_bits((s.1[0] >> 32) as u32)];
        if let Some((far, h)) = nearest(hospitals(), at[0], at[1]) {
            if let Ok(mut b) = BED.lock() { *b = Some((*h, now, 0, 0)); }
            log(&format!("died at {:.0} {:.0}: to the hospital at {:.0} {:.0}, {far:.0} m away", at[0], at[1], h[0], h[1]));
        }
        s.0 = 0; s.3 = now + 4000; s.4 = true;
    }
    { // arrested: when the game lets the player go, it is before the nearest station
        static HELD: AtomicU64 = AtomicU64::new(0); // since when
        let held = timed(0x3E8_BB00, &[me[0], me[1], 1])[0] as u8 & 1 == 1; // IS_PLAYER_BEING_ARRESTED
        if held && HELD.load(Relaxed) == 0 { HELD.store(now, Relaxed); log("the player is arrested"); }
        if !held && HELD.load(Relaxed) != 0 {
            HELD.store(0, Relaxed);
            let stars = timed(0x3E8_85A0, &[me[0], me[1]])[0] as i32;
            let at = timed(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
            let at = [f32::from_bits(at[0] as u32), f32::from_bits((at[0] >> 32) as u32)];
            log(&format!("no longer held, stars {stars}"));
            if stars <= 0 { if let Some((_, h)) = nearest(stations(), at[0], at[1]) {
                if let Ok(mut b) = BED.lock() { *b = Some((*h, now, 0, 0)); }
                s.3 = now + 4000; s.4 = true;
            } }
        }
    }
    // right after getting up the game does not take the order yet, so it is given until the player is there
    if let Ok(mut b) = BED.try_lock() { if let Some((h, next, tries, step)) = *b { if now >= next {
        let black = [0xFF00_0000u32; 4];
        let base = BASE.load(Relaxed);
        match step {
            0 => {
                let at = timed(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
                let far = (h[0] - f32::from_bits(at[0] as u32)).hypot(h[1] - f32::from_bits((at[0] >> 32) as u32));
                if tries == 0 { let close: extern "system" fn(i32, u32, *const u32, u32, u32) -> usize = std::mem::transmute(base + 0x3DD_C2B0); close(0, 1, black.as_ptr(), 2, 0); }
                if tries > 0 && (far < 15.0 || tries >= 10) { log(&format!("at the hospital after {tries} orders, {far:.0} m from its door")); *b = Some((h, now + 700, 0, 3)); }
                else { if tries == 0 || timed(0x450_3460, &[])[0] as u8 & 1 == 0 { let v = vector(h[0], h[1], h[2]); teleport(&[0, v[0], v[1], h[3].to_bits() as u64, 1, 1, 0, 0, 0, 0]); } *b = Some((h, now + 1200, tries + 1, 0)); }
            }
            3 => { // the game's own teleport stands the player on the ground when it is loaded; cut short after a long way, it let him fall through
                let at = timed(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
                let (high, busy) = (f32::from_bits(at[1] as u32) - h[2], timed(0x450_3460, &[])[0] as u8 & 1 == 1); // IS_PLAYER_TELEPORT_ACTIVE
                let ground = timed(0x3C0_CE60, &[me[0], me[1]])[0] as u8 & 1 == 1; // HAS_COLLISION_LOADED_AROUND_ENTITY
                if !busy && ground && high > 0.3 || tries >= 50 { log(&format!("on the ground after {} ms, {high:.1} m high", 700 + 300 * tries)); *b = Some((h, now + 500, tries, 1)); }
                else { if !busy && high <= 0.3 { let v = vector(h[0], h[1], h[2]); teleport(&[0, v[0], v[1], h[3].to_bits() as u64, 1, 1, 0, 0, 0, 0]); } *b = Some((h, now + 300, tries + 1, 3)); }
            }
            4 => { // a look every 0.3 s for 6 s: who falls all the same is put back
                let at = timed(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
                let (x, y, z) = (f32::from_bits(at[0] as u32), f32::from_bits((at[0] >> 32) as u32), f32::from_bits(at[1] as u32));
                if z < h[2] - 2.0 && (x - h[0]).hypot(y - h[1]) < 12.0 { log(&format!("fell to {z:.1} before the door, put back")); *b = Some((h, now, 0, 0)); }
                else { *b = if tries >= 20 { None } else { Some((h, now + 300, tries + 1, 4)) }; }
            }
            1 => { timed(0x446_2B40, &[]); timed(0x445_C750, &[]); *b = Some((h, now + 1000, tries, 2)); } // the picture of a long way goes (SHUTDOWN_LOADING_SCREEN, CLEAR_FOCUS)
            _ => {                                                                                         // and the curtain opens, as at a new game
                timed(0x3CD_6210, &[]);
                if timed(0x3CD_4910, &[])[0] as u32 & 1 == 1 { let open: extern "system" fn(i32, *const u32, u32, u32) -> usize = std::mem::transmute(base + 0x1D8_7EB0); open(700, black.as_ptr(), 2, 0); }
                timed(0x44B_CCC0, &[]);
                log("the hospital is to be seen");
                *b = Some((h, now + 300, 0, 4));
            }
        }
    } } }
    if s.4 && timed(0x3CD_4260, &[])[0] as u8 & 1 == 1 { timed(0x3CD_6210, &[]); s.4 = false; } // the usual camera is back: behind the player
    if now < s.3 { tidy(); }
}
/// The game's lock on its script functions, taken without waiting. Every function of the scripts takes it (4B40) and gives it back (4D9DAB0). The launcher's teleport holds it on another thread while the player's animation jobs end,
/// and those do not end while this thread waits: the game stood still for half a minute and closed. So a frame in which somebody else has it is left out. Under it our own calls only count it up.
struct Gate(usize);
static SKIPPED: AtomicUsize = AtomicUsize::new(0);
unsafe fn gate() -> Option<Gate> {
    const FREE: u64 = 0xFFFF_FFFF_0000_0000;
    let slots: usize;
    std::arch::asm!("mov {}, gs:[0x58]", out(reg) slots, options(nostack, readonly));
    let slot = *(slots as *const usize);
    if slot == 0 { return None; }
    let me = *((slot + 0x1454) as *const u32);
    if me == u32::MAX { return None; }
    let l = BASE.load(Relaxed) + 0xAAD_44E0;
    let (word, times) = (&*(l as *const AtomicU64), (l + 0x10) as *mut u32);
    if (word.load(Relaxed) >> 32) as u32 == me { *times += 1; return Some(Gate(l)); }
    if word.compare_exchange(FREE, (me as u64) << 32 | 1, std::sync::atomic::Ordering::SeqCst, Relaxed).is_ok() { *times = 1; return Some(Gate(l)); }
    let n = SKIPPED.fetch_add(1, Relaxed) + 1;
    if n.is_power_of_two() { log(&format!("the script functions are in use elsewhere: {n} times left out")); }
    None
}
impl Drop for Gate { fn drop(&mut self) { unsafe { let go: extern "system" fn(usize) = std::mem::transmute(BASE.load(Relaxed) + 0x4D9_DAB0); go(self.0) } } }
static TICK_ON: AtomicUsize = AtomicUsize::new(0);
static LAST: AtomicU64 = AtomicU64::new(0);
#[link(name = "kernel32")]
extern "system" { fn GetTickCount64() -> u64; fn GetCurrentThreadId() -> u32; }
unsafe extern "system" fn tick(thread: usize, b: usize, c: usize, d: usize) -> usize {
    ME.with(|m| m.set(get::<u32>(thread + 0xC).unwrap_or(0)));
    TICKS.fetch_add(1, Relaxed);
    let gate = if *((thread + 0x10) as *const u8) == 1 { gate() } else { None };
    if gate.is_some() { ours(thread); }
    drop(gate);
    let go: extern "system" fn(usize, usize, usize, usize) -> usize = std::mem::transmute(TICK_ON.load(Relaxed));
    go(thread, b, c, d)
}
unsafe fn ours(thread: usize) {
    let now = GetTickCount64();
    let last = LAST.load(Relaxed);
    if now > last + 200 && *((thread + 0x10) as *const u8) == 1 && LAST.compare_exchange(last, now, Relaxed, Relaxed).is_ok() {
        let slots: usize;
        std::arch::asm!("mov {}, gs:[0x58]", out(reg) slots, options(nostack, readonly));
        let slot = *(slots as *const usize);
        static SEEN: std::sync::Mutex<Vec<(u32, u32)>> = std::sync::Mutex::new(Vec::new());
        if here().join("vdlc_threads_log.txt").exists() { if let Ok(mut l) = SEEN.lock() {
            let me = (GetCurrentThreadId(), get::<u32>(thread + 0xC).unwrap_or(0));
            if !l.contains(&me) && l.len() < 400 { l.push(me); log(&format!("script {:x} (words {:x?}) on thread {}", me.1, get::<[u32; 8]>(thread + 8), me.0)); }
        } }
        if slot != 0 && get::<u32>(slot + 0x1454).map_or(false, |x| x != u32::MAX) { hand(); }
    }
    if *((thread + 0x10) as *const u8) == 1 {
        quiet(now);
        calm(now);
        no_plates(now);
        static NAMED: AtomicU64 = AtomicU64::new(0);
        if PLAYER.load(Relaxed) != 0 && now > NAMED.load(Relaxed) + 500 { NAMED.store(now, Relaxed); names::places(); static TILES: AtomicUsize = AtomicUsize::new(0); if TILES.load(Relaxed) == 0 && names::tiles() { TILES.store(1, Relaxed); } }
    }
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

const ROOM_FIRST: &[u8] = &[0x85, 0xD2, 0x74, 0x2A, 0x41, 0x89, 0xD2, 0x44];
const PUSHES_POOL: &[u8] = &[0x41, 0x57, 0x41, 0x56, 0x56, 0x57, 0x55, 0x53];
const ICON_FIRST: &[u8] = &[0x41, 0x56, 0x56, 0x57, 0x53];
const KEEP_FIRST: &[u8] = &[0x41, 0x57, 0x41, 0x56, 0x41, 0x54, 0x56, 0x57, 0x53, 0x48, 0x83, 0xEC, 0x28];
const PUSHES: &[u8] = &[0x41, 0x57, 0x41, 0x56, 0x41, 0x54, 0x56, 0x57];
const PUSHES3: &[u8] = &[0x41, 0x57, 0x41, 0x56, 0x41, 0x54];
const PUSHES4: &[u8] = &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54];
fn run() {
    let _ = std::fs::remove_file(here().join("vdlc.log"));
    let Some(base) = (0..2400).find_map(|_| find_game().or_else(|| { std::thread::sleep(std::time::Duration::from_millis(5)); None })) else { return log("the game was not found") };
    BASE.store(base, Relaxed);
    if here().join("vdlc_crash.txt").exists() { unsafe { AddVectoredExceptionHandler(1, fell as *const () as usize); } }
    unsafe {
        for (name, rva, first, to, on) in [
            ("room", 0x50C_EF40, ROOM_FIRST, room_for as *const () as usize, &ROOM_ON),
            ("pool", 0x16C_BE00, PUSHES_POOL, pool as *const () as usize, &POOL_ON),
            ("level", 0x535_25C0, KEEP_FIRST, keep_file as *const () as usize, &KEEP_ON),
            ("one more", 0x275_58A0, &[0x56, 0x57, 0x48, 0x83, 0xEC, 0x38], one_more as *const () as usize, &MORE_ON),
            ("package", 0xFC_2540usize, PUSHES, pack as *const () as usize, &PACK_ON),
            ("signature", 0x28C_E530, &[0x56, 0x48, 0x83, 0xEC, 0x20], signed as *const () as usize, &SIGNED_ON),
            ("rows", 0x3E5_BA20, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55], rows as *const () as usize, &ROWS_ON),
            ("list", 0x1E1_9350, PUSHES4, list as *const () as usize, &LIST_ON),
            ("add", 0x275_9E60, PUSHES4, add as *const () as usize, &ADD_ON),
            ("setup", 0x275_9710, PUSHES, setup as *const () as usize, &SETUP_ON),
            ("border", 0x4BC_3070, PUSHES3, deadly as *const () as usize, &DEADLY_ON),
            ("wear", 0x25_29B0, &[0x41, 0x57, 0x41, 0x56, 0x56, 0x57, 0x53], wear as *const () as usize, &WEAR_ON),
            ("people", 0x4BC8DC0, &[0x56, 0x57, 0x53, 0x48, 0x83, 0xEC, 0x70], people::asked0 as *const () as usize, &people::ASKED_ON[0]),
            ("people", 0x4BC8CF0, &[0x56, 0x57, 0x55, 0x53, 0x48, 0x81, 0xEC, 0x88, 0, 0, 0], people::asked1 as *const () as usize, &people::ASKED_ON[1]),
            ("people", 0x4BC8F60, &[0x41, 0x57, 0x41, 0x56, 0x56], people::asked2 as *const () as usize, &people::ASKED_ON[2]),
            ("people", 0x4BC9040, &[0x41, 0x57, 0x41, 0x56, 0x56], people::asked3 as *const () as usize, &people::ASKED_ON[3]),
            ("people", 0x192_D3C0, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55], people::promise as *const () as usize, &people::PROMISE_ON),
            ("bodies", 0x1D7_26D0, PUSHES4, people::waits as *const () as usize, &people::WAITS_ON),
            ("areas", 0xF1_27F0, &[0x56, 0x57, 0x53, 0x48, 0x83, 0xEC, 0x40], people::area as *const () as usize, &people::AREA_ON),
            ("reads", 0x1B7_ABE0, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x54, 0x56, 0x57], people::read as *const () as usize, &people::READ_ON),
            ("asks", PLAYER_PED_ID, &[0x56, 0x57, 0x53, 0x48, 0x83, 0xEC, 0x30], people::asks as *const () as usize, &people::ASKS_ON),
            ("tick", 0x3DE_2550, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55], tick as *const () as usize, &TICK_ON),
        ] {
            if name == "pool" { if !here().join("vdlc_pools_log.txt").exists() { continue; } std::thread::spawn(guard); }
            if name == "rows" && !study() { continue; } // only for study
            if name == "areas" { if !here().join("vdlc_areas_log.txt").exists() { continue; } std::thread::spawn(people::lists_watch); }
            if name == "reads" && !here().join("vdlc_areas_log.txt").exists() { continue; }
            if name == "people" && !here().join("vdlc_people_log.txt").exists() { continue; }
            let mut r = Err("");
            for _ in 0..400 {
                r = lead(base, rva, first, to, on);
                if r.is_ok() { break; }
                std::thread::sleep(std::time::Duration::from_millis(5));
            }
            log(&format!("watch {name}: {r:?}"));
        }
        off_all(base);
        sea::sea(base);
        cheats::listen();
        coords::show();
        if here().join("vdlc_messages.txt").exists() { tips::spy(); }
        if here().join("vdlc_icons.txt").exists() { log(&format!("icons: {:?}", lead(base, 0xC1_C150, ICON_FIRST, icon as *const () as usize, &ICON_ON))); }
        if here().join("vdlc_start.txt").exists() {
            let r = lead(base, 0x3C1_9150, &[0x56, 0x57, 0x48, 0x83, 0xEC, 0x28], scenes as *const () as usize, &SCENES_ON);
            log(&format!("no scenes at the start: {r:?}"));
            let r = lead(base, 0x3CD_5EE0, &[0x56, 0x57, 0x48, 0x83, 0xEC, 0x38], cams as *const () as usize, &CAMS_ON);
            log(&format!("no camera at the start: {r:?}"));
            for (rva, first, to, on) in [
                (0x446_07C0usize, &[0x56u8, 0x57, 0x48, 0x83, 0xEC, 0x48][..], view as *const () as usize, &VIEW_ON),
                (0x445_C750, &[0x56, 0x48, 0x83, 0xEC, 0x20][..], free as *const () as usize, &FREE_ON),
                (0x3CD_6350, &[0x56, 0x57, 0x48, 0x83, 0xEC, 0x28][..], light as *const () as usize, &LIGHT_ON),
            ] { log(&format!("start view: {:?}", lead(base, rva, first, to, on))); }
        }
        if here().join("vdlc_newgame_at.txt").exists() { log(&format!("new game: {:?}", lead(base, 0x3CD_38F0, &[0x56, 0x57, 0x48, 0x83, 0xEC, 0x48], dark as *const () as usize, &DARK_ON))); }
        if here().join("vdlc_calm.txt").exists() { log(&format!("curtain: {:?}", lead(base, 0x3DD_C2B0, &[0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xEC, 0x38], curtain as *const () as usize, &CURTAIN_ON))); }
        trains::start(base); plates::start(base);
        log(&format!("border effect: {:?}", lead(base, 0x10D_AD80, &[0x56, 0x57, 0x53, 0x48, 0x83, 0xEC, 0x20], effect as *const () as usize, &EFFECT_ON)));
        if here_study() { log(&format!("deaths: {:?}", lead(base, 0xB4_AF30, &[0x81, 0xE1, 0xFF, 0xFF, 0x01, 0x00], state as *const () as usize, &STATE_ON))); }
        if here().join("vdlc_newgame.txt").exists() { log(&format!("script starts: {:?}", lead(base, 0x3DD_F420, &[0x56, 0x48, 0x83, 0xEC, 0x30], starts as *const () as usize, &STARTS_ON))); }
        if here().join("vdlc_spy.txt").exists() { spy_all(base); }
    }
}
#[no_mangle]
pub extern "system" fn DllMain(_module: *mut c_void, reason: u32, _reserved: *mut c_void) -> i32 {
    if reason == 1 {
        std::thread::spawn(run);
    }
    1
}
