//! vc2vi_map: shows North Yankton in GTA VI's own 3D pause map.
//!
//! The map is a grid of cells, one drawable dictionary per layer and cell (minimap_n05e05_3d01_water_std ...). At start
//! the game looks every name up once; names that only a mod adds are registered later, so those cells stay empty.
//! Our land, roads and buildings are packed into the sea file of the same cell. This plugin gives the empty cells of the
//! layers terrain / routes / buildings listed in `vc2vi_map.txt` the file index of the sea cell:
//!     <row> <column> <layer> [layer...]      (row, column = floor(y / 1024), floor(x / 1024))
//! Names on the map: `vc2vi_labels.txt` holds lines
//!     <style> <x> <y> <z> <name>      (style: far, town, area, spot; # starts a comment)
//! The words go into free slots of the game's own text tables, and the game gets a longer copy of its label list
//! (stock labels first), so the names are drawn, scaled and faded exactly like the stock ones.
//! Distant lights: our lamps live in a stock pair of light maps (tools/make_lodlights.py). The game streams and culls a map by
//! the box in its own table, not by the one in the file, so the two boxes are stretched here until they hold the island.
//! A death runs in slow motion in the game; while our script says the player is dead, the time scales are held at 1 (see CALM DEATH).
//! Only cells without a file are written. Plain ASI for build 1.0.2.1 (checked by PE timestamp); log: vc2vi_map.log.
mod pool;
use std::ffi::c_void;
use std::fs::OpenOptions;
use std::io::Write;
use std::path::PathBuf;

const PE_TIMESTAMP: u32 = 0x6AF7_83D4; // game_scarlett_master.exe 1.0.2.1
const MAP_MANAGER: usize = 0x745_72B0; // pointer to the object that holds the layers of the 3D pause map
const CELLS: usize = 504; // every layer: 24 rows (north to south) x 21 columns (west to east) of 1024 m
const COLUMNS: usize = 21;
const ROW0: i32 = 12; // row and column of the cell whose south-west corner is 0 0
const COLUMN0: i32 = 14;
const NO_FILE: u32 = 0x3F_FFFF;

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
    fn AddVectoredExceptionHandler(first: u32, handler: extern "system" fn(*const Exception) -> i32) -> *mut c_void;
    fn VirtualAlloc(at: usize, size: usize, kind: u32, protect: u32) -> usize;
    fn VirtualProtect(at: usize, size: usize, protect: u32, old: *mut u32) -> i32;
    fn FlushInstructionCache(process: isize, at: usize, size: usize) -> i32;
    fn GetTickCount64() -> u64;
    fn GetModuleHandleExW(flags: u32, name: *const u16, module: *mut *mut c_void) -> i32;
}

// ---- Debugging: with a file vc2vi_debug.txt beside the plugin, faults are written to vc2vi_faults.log (nothing is handled or hidden) ----
#[repr(C)]
struct Exception {
    record: *const u32,
    context: *const u8,
}
static GAME: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
static FAULTS: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);
extern "system" fn on_fault(e: *const Exception) -> i32 {
    use std::sync::atomic::Ordering::Relaxed;
    unsafe {
        let code = *(*e).record;
        if code < 0xC000_0000 || code == 0xE06D_7363 || FAULTS.fetch_add(1, Relaxed) > 300 {
            return 0;
        }
        let q = |o: usize| ((*e).context.add(o) as *const usize).read_unaligned();
        let base = GAME.load(Relaxed);
        let name = |v: usize| if base != 0 && v > base && v < base + 0x1000_0000 { format!("game+{:x}", v - base) } else { format!("{v:x}") };
        let address = ((*e).record as *const usize).add(5).read_unaligned();
        let mut t = format!("{code:x} at {} address {address:x}", name(q(0xF8)));
        for (n, o) in [("rax", 0x78), ("rcx", 0x80), ("rdx", 0x88), ("rbx", 0x90), ("rsi", 0xA8), ("rdi", 0xB0), ("r8", 0xB8), ("r9", 0xC0), ("r10", 0xC8), ("r12", 0xD8), ("r14", 0xE8), ("r15", 0xF0)] {
            t += &format!(" {n}={}", name(q(o)));
        }
        t += " stack";
        let sp = q(0x98);
        for k in 0..160 {
            if let Some(v) = get::<usize>(sp + 8 * k).filter(|v| base != 0 && *v > base && *v < base + 0x1000_0000) {
                t += &format!(" {:x}", v - base);
            }
        }
        if let Ok(mut f) = OpenOptions::new().create(true).append(true).open(here().join("vc2vi_faults.log")) {
            let _ = writeln!(f, "{t}");
        }
    }
    0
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
    if let Ok(mut f) = OpenOptions::new().create(true).append(true).open(dir.join("vc2vi_map.log")) {
        let _ = writeln!(f, "{msg}");
    }
}

struct Cell {
    index: usize,
    layers: Vec<String>,
}

fn load_cells(dir: &PathBuf) -> Vec<Cell> {
    let text = std::fs::read_to_string(dir.join("vc2vi_map.txt")).unwrap_or_default();
    let mut out = Vec::new();
    for line in text.lines() {
        let mut f = line.split('#').next().unwrap_or("").split_whitespace();
        let (Some(row), Some(col)) = (f.next().and_then(|v| v.parse::<i32>().ok()), f.next().and_then(|v| v.parse::<i32>().ok())) else { continue };
        let index = (ROW0 - row) * COLUMNS as i32 + col + COLUMN0;
        if (0..CELLS as i32).contains(&index) {
            out.push(Cell { index: index as usize, layers: f.map(String::from).collect() });
        }
    }
    out
}

fn text(at: usize) -> String {
    (0..40).map_while(|i| get::<u8>(at + i).filter(|c| *c != 0)).map(char::from).collect()
}

/// Cell array of the layer "3d01_<name>_std". A layer: +0 cells, +8 count, +0xA capacity, +0x20 its settings (name at +8).
fn layer(manager: usize, name: &str) -> Option<usize> {
    let want = format!("3d01_{name}_std");
    (0..0x1000).step_by(8).map(|o| manager + o).find_map(|at| {
        if get::<u16>(at + 8)? as usize != CELLS || get::<u16>(at + 10)? as usize != CELLS {
            return None;
        }
        (text(ptr(ptr(at + 0x20)? + 8)?) == want).then(|| ptr(at)).flatten()
    })
}

/// Address of the file index of a cell, after checking that the object says it is that cell.
fn slot(cells: usize, index: usize) -> Option<usize> {
    let c = ptr(cells + 8 * index)?;
    let (row, col) = (get::<u16>(c + 0x28)? as usize, get::<u16>(c + 0x2A)? as usize);
    (row * COLUMNS + col == index).then_some(c + 0x20)
}

fn apply(base: usize, cells: &[Cell]) -> Option<usize> {
    let manager = ptr(base + MAP_MANAGER)?;
    let sea = layer(manager, "water")?;
    let mut done = 0;
    for name in ["terrain", "routes", "buildings"] {
        let Some(land) = layer(manager, name) else { continue };
        for c in cells.iter().filter(|c| c.layers.iter().any(|l| l == name)) {
            let (Some(from), Some(to)) = (slot(sea, c.index), slot(land, c.index)) else { continue };
            let (Some(file), Some(old)) = (get::<u32>(from), get::<u32>(to)) else { continue };
            if file & NO_FILE != NO_FILE && old & NO_FILE == NO_FILE && writable(to, 4) {
                unsafe { (to as *mut u32).write_volatile(file) };
                done += 1;
            }
        }
    }
    Some(done)
}

// ---- names on the map ----
const LABEL_ROOT: usize = 0x745_72D0; // +0x199D0 -> +0x20 -> settings of the map; +0x88 labels, +0x90 count, +0x92 capacity
const LABEL: usize = 0x40; // +0 two pointers to the resolved style, +0x10 text key, +0x14 style, +0x20 position (x y z x)
const TEXT_COUNT: usize = 0xAB4_449C; // loaded text groups: count, then at +4 the list of ids (u32 serial, u32 slot)
const TEXT_IDS: usize = 0xAB4_44A0;
const TEXT_GROUPS: usize = 0xAB4_4480; // slot -> group (+4 number of files, +8 files: u32 ?, u32 file)
const TEXT_POOL: usize = 0xAB4_4380; // +8 first file, +0x38 items, +0x40 item size, +0x44 item count, +0x60 used bits
const PROBE: u32 = 0xC688_1960; // text key of a stock map label: marks the tables that hold map names
const GROUP: usize = 0x110; // 16 control bytes, 16 x (u32 key, u32 0, pointer to the record {vtable, words})

struct Name {
    style: u32,
    at: [f32; 3],
    key: u32,
    record: usize, // {vtable, words}, made when the vtable is known; never freed
    words: usize,
}

fn joaat(s: &str) -> u32 {
    let mut h = 0u32;
    for b in s.bytes() {
        h = h.wrapping_add(b.to_ascii_lowercase() as u32);
        h = h.wrapping_add(h << 10);
        h ^= h >> 6;
    }
    h = h.wrapping_add(h << 3);
    h ^= h >> 11;
    h.wrapping_add(h << 15)
}

fn load_names(dir: &PathBuf) -> Vec<Name> {
    let text = std::fs::read_to_string(dir.join("vc2vi_labels.txt")).unwrap_or_default();
    let mut out: Vec<Name> = Vec::new();
    for line in text.lines() {
        let f: Vec<&str> = line.split('#').next().unwrap_or("").split_whitespace().collect();
        if f.len() < 5 {
            continue;
        }
        let style = match f[0] {
            "far" => 0x9A93_03E1,  // Vice-Dale
            "town" => 0x0E44_F290, // Ambrosia
            "area" => 0x345F_7FDE, // Washington Beach
            "spot" => 0x04B0_B62D, // Casanova Island
            _ => continue,
        };
        let (Ok(x), Ok(y), Ok(z)) = (f[1].parse(), f[2].parse(), f[3].parse()) else { continue };
        let words = f[4..].join(" ");
        let key = joaat(&format!("vc2vi_map_{words}"));
        if out.iter().any(|n| n.key == key) {
            continue; // the game keeps one label for each text key
        }
        let words = Box::leak(format!("{words}\0").into_bytes().into_boxed_slice()).as_ptr() as usize;
        out.push(Name { style, at: [x, y, z], key, record: 0, words });
    }
    out
}

/// Where the text `key` is in a table: the address of its slot.
fn find_text(groups: usize, count: u32, key: u32) -> Option<usize> {
    let mut g = key >> 7;
    for _ in 0..count.min(64) {
        g &= count - 1;
        let at = groups + g as usize * GROUP;
        let ctrl = get::<[u8; 16]>(at)?;
        for i in 0..16 {
            let slot = at + 16 + 16 * i;
            if ctrl[i] == (key & 0x7F) as u8 && get::<u32>(slot)? == key {
                return Some(slot);
            }
        }
        if ctrl.contains(&0x80) {
            return None;
        }
        g += 1;
    }
    None
}

fn add_text(groups: usize, count: u32, key: u32, record: usize) -> bool {
    let mut g = key >> 7;
    for _ in 0..8 {
        g &= count - 1;
        let at = groups + g as usize * GROUP;
        let Some(ctrl) = get::<[u8; 16]>(at) else { return false };
        // keep one slot free: a full group would send every later search on to the next one
        if let Some(i) = ctrl.iter().position(|c| *c == 0x80) {
            let slot = at + 16 + 16 * i;
            if !writable(at, GROUP) {
                return false;
            }
            unsafe {
                ((slot + 8) as *mut usize).write_volatile(record);
                (slot as *mut u64).write_volatile(key as u64);
                std::sync::atomic::fence(std::sync::atomic::Ordering::SeqCst);
                ((at + i) as *mut u8).write_volatile((key & 0x7F) as u8);
            }
            return true;
        }
        g += 1;
    }
    false
}

/// Text tables that are loaded now: (groups, number of groups).
fn text_tables(base: usize) -> Option<Vec<(usize, u32)>> {
    let pool = base + TEXT_POOL;
    let (first, items) = (get::<u32>(pool + 8)?, ptr(pool + 0x38)?);
    let (size, total, used) = (get::<u32>(pool + 0x40)? as usize, get::<u32>(pool + 0x44)?, ptr(pool + 0x60)?);
    let (ids, groups) = (ptr(base + TEXT_IDS)?, ptr(base + TEXT_GROUPS)?);
    let mut out = Vec::new();
    for i in 0..get::<u32>(base + TEXT_COUNT)?.min(256) as usize {
        let Some(group) = get::<u32>(ids + 8 * i + 4).and_then(|s| ptr(groups + 8 * s as usize)) else { continue };
        let (Some(n), Some(files)) = (get::<u32>(group + 4), ptr(group + 8)) else { continue };
        for k in 0..n.min(16) as usize {
            let Some(file) = get::<u32>(files + 8 * k + 4).filter(|f| !f & 0xFFF_FFFF != 0) else { continue };
            let item = file.wrapping_sub(first) & 0x3F_FFFF;
            if item >= total || get::<u8>(used + item as usize / 8).map_or(true, |b| b >> (item & 7) & 1 == 0) {
                continue;
            }
            let Some(table) = ptr(items + item as usize * size).and_then(ptr) else { continue };
            let (Some(count), Some(first_group)) = (get::<u32>(table), ptr(table + 8)) else { continue };
            if count.is_power_of_two() && count <= 0x10_0000 {
                out.push((first_group, count));
            }
        }
    }
    Some(out)
}

/// Puts the words into every table that holds map names. Returns how many were added; None while no table is there.
fn apply_texts(base: usize, names: &mut [Name]) -> Option<usize> {
    let (mut added, mut seen) = (0, false);
    for (groups, count) in text_tables(base)? {
        let Some(vtable) = find_text(groups, count, PROBE).and_then(|s| ptr(s + 8)).and_then(ptr) else { continue };
        seen = true;
        for n in names.iter_mut() {
            if n.record == 0 {
                n.record = Box::leak(Box::new([vtable, n.words])).as_ptr() as usize;
            }
            if find_text(groups, count, n.key).is_none() && add_text(groups, count, n.key, n.record) {
                added += 1;
            }
        }
    }
    seen.then_some(added)
}

/// Gives the game its label list with our names at the end.
fn apply_labels(base: usize, names: &[Name], mine: &mut usize) -> Option<usize> {
    let settings = ptr(ptr(ptr(base + LABEL_ROOT)? + 0x199D0)? + 0x20)?;
    let at = settings + 0x88;
    let (list, count) = (ptr(at)?, get::<u16>(at + 8)? as usize);
    if list == *mine || count == 0 || count > 1024 || !readable(list, count * LABEL) || !writable(at, 12) {
        return None;
    }
    let mut all = unsafe { std::slice::from_raw_parts(list as *const [u64; LABEL / 8], count) }.to_vec();
    for n in names {
        // a stock label of the same style, with its style already looked up by the game
        let model = all[..count].iter().find(|l| (l[2] >> 32) as u32 == n.style && l[0] != 0 && l[1] != 0)?;
        let mut l = *model;
        l[2] = n.key as u64 | (n.style as u64) << 32;
        let [x, y, z] = n.at.map(|v| v.to_bits() as u64);
        l[4] = x | y << 32;
        l[5] = z | x << 32;
        all.push(l);
    }
    let total = all.len();
    let new = Box::leak(all.into_boxed_slice()).as_ptr() as usize;
    unsafe {
        // the pointer first: the old count is right for both lists
        (at as *mut usize).write_volatile(new);
        ((at + 10) as *mut u16).write_volatile(total as u16);
        ((at + 8) as *mut u16).write_volatile(total as u16);
    }
    *mine = new;
    Some(names.len())
}

const MAP_STORE: usize = 0xA02_4230; // CMapDataStore: +8 first streaming index; the boxes start at +0xC8
const HANDLES: usize = 0xABC_C598; // streaming index -> file handle (below 0x10000: a loose file)
/// The two stock maps we replace for the lamps, by 64-bit name (distant lights, light on the ground), and their stock box (x y z: offset from the
/// centre, half size). Their slots are looked up: they move when packages of the level are left out.
const LIGHTS: [u64; 2] = [0x05ec314000e49508, 0xac2e165c8593e29a];
const LIGHT_BOX: [i16; 6] = [0, 5514, 0, 5692, 0, 41];
static LIGHT_SLOTS: [AtomicUsize; 2] = [AtomicUsize::new(usize::MAX), AtomicUsize::new(usize::MAX)];
fn is_light(slot: usize) -> bool {
    LIGHT_SLOTS.iter().any(|s| s.load(Relaxed) == slot)
}
// Our own scenery (tools/gen_map.py), found by 64-bit name: near, far and coarse level of detail. They only load when a script asks.
const ENTRIES: usize = 0x38; // store: records of 0x30 bytes, +0x18 = 64-bit name
const SCENERY: [u64; 3] = [0x5a2a4dbd728be8dc, 0xd3372bd3fc0eafd4, 0xa697c6e4b050a4a9];
// Where the ported map lies. plugins/vc2vi_where.txt, one line each: "scenery x y z reach" (the maps load by distance from that point, up to
// that many metres) and "ported x0 y0 x1 y1" (its box). Without the file: the north of San Andreas.
struct Where { centre: [f32; 3], reach: f32, ported: [f32; 4] }
fn read_where(text: &str) -> Where {
    let mut w = Where { centre: [3400.0, 5900.0, 0.0], reach: 6800.0, ported: [1100.0, 3100.0, 5700.0, 8600.0] };
    for l in text.lines() {
        let mut words = l.split_whitespace();
        let kind = words.next().unwrap_or("");
        let v: Vec<f32> = words.map_while(|q| q.parse().ok()).filter(|q: &f32| q.is_finite()).collect();
        match (kind, v.as_slice()) {
            ("scenery", [x, y, z, r]) if *r > 0.0 => { w.centre = [*x, *y, *z]; w.reach = *r }
            ("ported", [a, b, c, d]) if a < c && b < d => w.ported = [*a, *b, *c, *d],
            _ => {}
        }
    }
    w
}
fn place() -> &'static Where {
    static W: std::sync::OnceLock<Where> = std::sync::OnceLock::new();
    W.get_or_init(|| read_where(&std::fs::read_to_string(here().join("vc2vi_where.txt")).unwrap_or_default()))
}
const SCENERY_HALF: [i16; 3] = [9000, 9000, 6000]; // half size of the box the camera must be in
// A map of more than one region has a chain of files per region. plugins/vc2vi_maps.txt (tools/gen_map.py), one line per file:
// "map NAME64" (always loaded, like the three above) or "map NAME64 x y z hx hy hz reach" (only while the camera is in that box).
// Without the file: the three names above.
#[derive(Clone, PartialEq, Debug)]
struct MapFile { name: u64, centre: [f32; 3], half: [i16; 3], reach: f32 }
fn read_maps(text: &str, w: &Where) -> Vec<MapFile> {
    let whole = |name| MapFile { name, centre: w.centre, half: SCENERY_HALF, reach: w.reach };
    let mut all = Vec::new();
    for l in text.lines() {
        let words: Vec<&str> = l.split_whitespace().collect();
        if words.first() != Some(&"map") {
            continue;
        }
        let Some(name) = words.get(1).and_then(|n| u64::from_str_radix(n, 16).ok()) else { continue };
        let v: Vec<f32> = words[2..].iter().map_while(|q| q.parse().ok()).filter(|q: &f32| q.is_finite()).collect();
        match v.as_slice() {
            [] => all.push(whole(name)),
            [x, y, z, a, b, c, r] if *r > 0.0 => all.push(MapFile { name, centre: [*x, *y, *z], half: [*a, *b, *c].map(|h| h.clamp(1.0, 32000.0) as i16), reach: *r }),
            _ => {}
        }
    }
    if all.is_empty() { SCENERY.map(whole).to_vec() } else { all }
}
fn map_files() -> &'static Vec<MapFile> {
    static M: std::sync::OnceLock<Vec<MapFile>> = std::sync::OnceLock::new();
    M.get_or_init(|| read_maps(&std::fs::read_to_string(here().join("vc2vi_maps.txt")).unwrap_or_default(), place()))
}
const ON_REQUEST_COLUMN: usize = 0x18; // boxes: one u16 per map, 0x80 = left out of the search by distance
const ON_REQUEST: u32 = 0x100; // record +0x24: the map only loads when a script asks; without it, by distance like most others
const LIGHT_AREA: [[f32; 2]; 3] = [[-8824.0, 5600.0], [-8354.0, 7800.0], [-60.0, 860.0]]; // stock lamps and the ported maps, up to Paleto Bay
const LIGHT_REACH: f32 = 13500.0; // metres from the centre; stock 17973 and 11473

/// Stretches the boxes of our maps. Writes only while the map comes from a loose file and the box is the stock one.
fn apply_light_boxes(base: usize) -> usize {
    let one = |slot: usize, stock: [i16; 6]| -> Option<()> {
        let store = base + MAP_STORE;
        let first = get::<u32>(store + 8)? as usize;
        let handle = get::<u32>(ptr(base + HANDLES)? + 4 * (first + slot))?;
        if handle == 0 || handle >= 0x1_0000 {
            return None;
        }
        let at = ptr(store + 0xC8 + 0x40)? + 12 * slot;
        if get::<[i16; 6]>(at)? != stock || !writable(at, 12) {
            return None;
        }
        let mut new = [0i16; 6];
        for k in 0..3 {
            let centre = get::<f32>(ptr(store + 0xC8 + 0x50 + 0x10 * k)? + 4 * slot)?;
            let [low, high] = LIGHT_AREA[k];
            new[2 * k] = ((low + high) / 2.0 - centre).round() as i16;
            new[2 * k + 1] = ((high - low) / 2.0).ceil() as i16 + 1;
        }
        let reach = ptr(store + 0xC8 + 0x80)? + 4 * slot; // squared
        let far = get::<f32>(reach)?.max(LIGHT_REACH * LIGHT_REACH);
        if !writable(reach, 4) {
            return None;
        }
        unsafe {
            (at as *mut [i16; 6]).write_unaligned(new);
            (reach as *mut f32).write_unaligned(far);
        }
        Some(())
    };
    LIGHT_SLOTS.iter().filter(|s| s.load(Relaxed) != usize::MAX && one(s.load(Relaxed), LIGHT_BOX).is_some()).count()
}

fn find_scenery(base: usize) -> Option<Vec<usize>> {
    let store = base + MAP_STORE;
    let count = get::<u32>(store + SLOT_COUNT)? as usize;
    let entries = ptr(store + ENTRIES)?;
    if !(1000..400_000).contains(&count) || !readable(entries, 0x30 * count) {
        return None;
    }
    let maps = map_files();
    let mut found = vec![usize::MAX; maps.len()];
    for slot in 0..count {
        let name = unsafe { ((entries + 0x30 * slot + 0x18) as *const u64).read_unaligned() };
        if let Some(k) = maps.iter().position(|m| m.name == name) {
            found[k] = slot;
        }
        if let Some(k) = LIGHTS.iter().position(|n| *n == name) {
            LIGHT_SLOTS[k].store(slot, Relaxed);
        }
    }
    // Without the first there is nothing of ours. Another one missing (its package was left out of the level) leaves a hole, not an empty world.
    (found.first().is_some_and(|s| *s != usize::MAX)).then_some(found)
}

/// Is this map one of ours: does it come from a loose file?
fn loose(base: usize, slot: usize) -> Option<bool> {
    let first = get::<u32>(base + MAP_STORE + 8)? as usize;
    let handle = get::<u32>(ptr(base + HANDLES)? + 4 * (first + slot))?;
    Some(handle != 0 && handle < 0x1_0000)
}

const HAS_LISTS: u16 = 0x400;
/// The store keeps the box and distance of the stock file: gives our maps theirs. Only while the map comes from a loose file.
fn apply_scenery(base: usize, slots: &[usize]) -> usize {
    let one = |slot: usize, m: &MapFile| -> Option<()> {
        let store = base + MAP_STORE;
        if !loose(base, slot)? {
            return None;
        }
        let new = [0, m.half[0], 0, m.half[1], 0, m.half[2]];
        let at = ptr(store + 0xC8 + 0x40)? + 12 * slot;
        let reach = ptr(store + 0xC8 + 0x80)? + 4 * slot; // squared
        let flags = ptr(store + ENTRIES)? + 0x30 * slot + 0x24;
        let search = ptr(store + 0xC8 + ON_REQUEST_COLUMN)? + 2 * slot;
        let mark = get::<u16>(search)?;
        let content = flags + 4; // u16 like CMapData +0x84. A map with prop instance lists needs 0x400: without it the game drops the file after loading while its plants still point into it
        let has = get::<u16>(content)?;
        let mut centre = [0usize; 3];
        for k in 0..3 {
            centre[k] = ptr(store + 0xC8 + 0x50 + 0x10 * k)? + 4 * slot;
        }
        let want = m.reach * m.reach;
        let f = get::<u32>(flags)?;
        if get::<[i16; 6]>(at)? == new && get::<f32>(reach)? == want && f & ON_REQUEST == 0 && mark & 0x80 == 0 && has & HAS_LISTS != 0 {
            return None;
        }
        if !writable(at, 12) || !writable(reach, 4) || !writable(flags, 6) || !writable(search, 2) || centre.iter().any(|p| !writable(*p, 4)) {
            return None;
        }
        unsafe {
            for k in 0..3 {
                (centre[k] as *mut f32).write_unaligned(m.centre[k]);
            }
            (at as *mut [i16; 6]).write_unaligned(new);
            (reach as *mut f32).write_unaligned(want);
            (flags as *mut u32).write_unaligned(f & !ON_REQUEST);
            (search as *mut u16).write_unaligned(mark & !0x80);
            (content as *mut u16).write_unaligned(has | HAS_LISTS);
        }
        Some(())
    };
    slots.iter().zip(map_files()).filter(|(s, m)| **s != usize::MAX && one(**s, m).is_some()).count()
}

// ---- water ----
// The water of the world is one table, as in GTA V (CWaterQuad): rectangles and right triangles of one height in a grid of
// 512 m cells. The game draws it, people swim in it and boats float on it, at any height. vc2vi_waterquads.txt
// (tools/make_water.py): "hole x0 y0 x1 y1" takes the stock sea away, "quad ..." adds a piece.
const WATER_TABLE: usize = 0x92D_B3B0; // pointer to: +0 the pieces, +0x138 the cells: 60 columns x 68 rows of 12 bytes {f32 lowest, f32 highest height, i16 count, i16 first}
const WATER_CELLS: usize = 0x140; // count and first of cell 0; its heights are 8 bytes before
const WATER_SIDE: usize = 0xC158; // pointer to the side table: +0x10 one i16 per piece, -1 = none
const PIECE: usize = 0x2C; // i16 x0 y0 x1 y1, +8 four opacities, +0x10 slope and offset of a triangle, +0x18 height, +0x1C type, +0x20 02020202, +0x29 flags
type Piece = [u8; PIECE];
struct Water {
    holes: Vec<[i32; 4]>,
    pieces: Vec<Piece>,
}
fn area_of(p: &Piece) -> [i32; 4] {
    [0, 2, 4, 6].map(|k| i16::from_le_bytes([p[k], p[k + 1]]) as i32)
}
fn with_area(p: &Piece, a: [i32; 4]) -> Piece {
    let mut p = *p;
    for k in 0..4 {
        p[2 * k..2 * k + 2].copy_from_slice(&(a[k] as i16).to_le_bytes());
    }
    p
}
fn load_water(dir: &PathBuf) -> Water {
    let mut w = Water { holes: Vec::new(), pieces: Vec::new() };
    for line in std::fs::read_to_string(dir.join("vc2vi_waterquads.txt")).unwrap_or_default().lines() {
        let q: Vec<&str> = line.split_whitespace().collect();
        let v: Vec<f32> = q.iter().skip(1).filter_map(|t| t.parse().ok()).collect();
        match q.first() {
            Some(&"hole") if v.len() == 4 => w.holes.push([v[0] as i32, v[1] as i32, v[2] as i32, v[3] as i32]),
            Some(&"quad") if v.len() == 13 => {
                let mut p = with_area(&[0; PIECE], [v[0] as i32, v[1] as i32, v[2] as i32, v[3] as i32]);
                for k in 0..4 {
                    p[8 + k] = v[8 + k] as u8;
                }
                p[0x10..0x14].copy_from_slice(&v[5].to_le_bytes());
                p[0x14..0x18].copy_from_slice(&v[6].to_le_bytes());
                p[0x18..0x1C].copy_from_slice(&v[7].to_le_bytes());
                p[0x1C] = v[4] as u8;
                p[0x20..0x24].fill(2);
                p[0x29] = u8::from_str_radix(q[13], 16).unwrap_or(0x41);
                w.pieces.push(p);
            }
            _ => {}
        }
    }
    w
}
/// What is left of a stock piece when the rectangle `h` is cut out of it.
fn cut_out(p: &Piece, h: &[i32; 4]) -> Vec<Piece> {
    let a = area_of(p);
    let b = [a[0].max(h[0]), a[1].max(h[1]), a[2].min(h[2]), a[3].min(h[3])];
    if b[0] >= b[2] || b[1] >= b[3] {
        return vec![*p];
    }
    if p[0x1C] != 0 {
        return if b == a { vec![] } else { vec![*p] }; // a triangle goes only as a whole
    }
    [[a[0], a[1], b[0], a[3]], [b[2], a[1], a[2], a[3]], [b[0], a[1], b[2], b[1]], [b[0], b[3], b[2], a[3]]]
        .iter()
        .filter(|r| r[0] < r[2] && r[1] < r[3])
        .map(|r| with_area(p, *r))
        .collect()
}
const SEA_COLUMNS: usize = 4; // of 60: the open sea at the western edge of the world, some 20 km from the map
/// Gives the game its table with our water in it. `mine` is the list made last time. Returns the number of cells changed.
fn apply_water(base: usize, water: &Water, mine: &mut usize) -> Result<usize, u32> {
    let table = ptr(base + WATER_TABLE).ok_or(10u32)?;
    let (old, cells) = (ptr(table).ok_or(11u32)?, table + WATER_CELLS);
    if old == *mine {
        return Err(0);
    }
    if water.pieces.is_empty() || !readable(cells, 60 * 68 * 12) || !writable(table, 8) {
        return Err(1);
    }
    let cell = |c: usize| -> (i32, i32) { unsafe { (((cells + 12 * c) as *const i16).read_unaligned() as i32, ((cells + 12 * c + 2) as *const i16).read_unaligned() as i32) } };
    let total = (0..60 * 68).map(cell).filter(|c| c.0 > 0).map(|c| c.0 + c.1).max().ok_or(12u32)? as usize;
    if !(1000..30000).contains(&total) || !readable(old, total * PIECE) {
        return Err(2);
    }
    let mut all: Vec<Piece> = unsafe { std::slice::from_raw_parts(old as *const Piece, total) }.to_vec();
    let mut lists = Vec::new();
    for c in 0..60 * 68 {
        let (x, y) = ((c / 68) as i32 * 512 - 19456, (c % 68) as i32 * 512 - 17408);
        let ours: Vec<Piece> = water.pieces.iter().filter(|p| { let a = area_of(p); a[0] >= x && a[2] <= x + 512 && a[1] >= y && a[3] <= y + 512 }).copied().collect();
        let holed = water.holes.iter().any(|h| h[0] < x + 512 && h[2] > x && h[1] < y + 512 && h[3] > y);
        if !holed && ours.is_empty() {
            continue;
        }
        let (count, first) = cell(c);
        let mut left: Vec<Piece> = if count > 0 && first >= 0 { all[first as usize..(first + count) as usize].to_vec() } else { Vec::new() };
        for h in &water.holes {
            left = left.iter().flat_map(|p| cut_out(p, h)).collect();
        }
        left.extend(ours);
        lists.push((c, left));
    }
    // The game keeps one visibility bit per piece, for as many pieces as the stock table has: a piece with a higher number is drawn or not by
    // whatever lies behind that list, and the water blinks. So ours take over stock numbers: those of the cells we change, and if they are not
    // enough, those of the open sea at the western edge of the world (there only numbers without an entry in the side table, -1). A lake of the
    // stock game in a cell that we replace is gone, so its numbers are free too: their entries in the side table become -1, as open water has.
    let side = ptr(table + WATER_SIDE).ok_or(13u32)?;
    let side = ptr(side + 0x10).filter(|p| writable(*p, 2 * total)).ok_or(14u32)?;
    let plain = |n: usize| unsafe { ((side + 2 * n) as *const i16).read_unaligned() } == -1;
    let mut order: Vec<usize> = (0..lists.len()).collect();
    order.sort_by_key(|k| std::cmp::Reverse(lists[*k].1.len()));
    let numbers = |edge: &[usize]| -> Option<Vec<usize>> {
        let mut free = vec![false; total];
        for (c, replaced) in lists.iter().map(|l| (l.0, true)).chain(edge.iter().map(|c| (*c, false))) {
            let (count, first) = cell(c);
            if count > 0 && first >= 0 {
                (first as usize..(first + count) as usize).filter(|n| *n < total && (replaced || plain(*n))).for_each(|n| free[n] = true);
            }
        }
        let mut runs: Vec<(usize, usize)> = Vec::new(); // first, count
        for n in (0..total).filter(|n| free[*n]) {
            match runs.last_mut() {
                Some(r) if r.0 + r.1 == n => r.1 += 1,
                _ => runs.push((n, 1)),
            }
        }
        let mut at = vec![0; lists.len()];
        for k in &order {
            let need = lists[*k].1.len();
            if need > 0 {
                let r = runs.iter_mut().filter(|r| r.1 >= need).min_by_key(|r| r.1)?; // the smallest run it fits in
                at[*k] = r.0;
                *r = (r.0 + need, r.1 - need);
            }
        }
        Some(at)
    };
    let edge: Vec<usize> = (0..SEA_COLUMNS * 68).filter(|c| cell(*c).0 > 0 && !lists.iter().any(|l| l.0 == *c)).collect();
    let (given, places) = match numbers(&[]) {
        Some(at) => (Vec::new(), at),
        None => (edge.clone(), numbers(&edge).ok_or(15u32)?),
    };
    let mut numbered = Vec::new();
    let mut changed = Vec::new(); // cell, lowest and highest water in it, count, first
    for ((c, left), at) in lists.iter().zip(&places) {
        let at = *at;
        let z = |p: &Piece| f32::from_le_bytes([p[0x18], p[0x19], p[0x1A], p[0x1B]]);
        let (lo, hi) = if left.is_empty() { (9999.0, 0.0) } else { left.iter().map(z).fold((f32::MAX, f32::MIN), |a, z| (a.0.min(z), a.1.max(z))) };
        changed.push((*c, lo, hi, left.len() as i16, at as i16));
        all[at..at + left.len()].copy_from_slice(left);
        numbered.push((at, left.len()));
    }
    if (0..60 * 68).any(|c| !writable(cells - 8 + 12 * c, 12)) {
        return Err(3);
    }
    all.extend([[0; PIECE]; 16]);
    let new = Box::leak(all.into_boxed_slice()).as_ptr() as usize;
    let put = |c: usize, lo: f32, hi: f32, count: i16, first: i16| unsafe {
        let at = cells - 8 + 12 * c;
        (at as *mut f32).write_volatile(lo);
        ((at + 4) as *mut f32).write_volatile(hi);
        ((at + 8) as *mut u32).write_volatile(count as u16 as u32 | (first as u16 as u32) << 16);
    };
    for c in &given {
        put(*c, 9999.0, 0.0, 0, 0);
    }
    std::sync::atomic::fence(std::sync::atomic::Ordering::SeqCst);
    unsafe { (table as *mut usize).write_volatile(new) };
    std::sync::atomic::fence(std::sync::atomic::Ordering::SeqCst);
    for n in numbered.iter().flat_map(|r| r.0..r.0 + r.1) {
        unsafe { ((side + 2 * n) as *mut i16).write_volatile(-1) };
    }
    for (c, lo, hi, count, first) in &changed {
        put(*c, *lo, *hi, *count, *first);
    }
    *mine = new;
    Ok(changed.len())
}

// ---- Leonida out of sight ----
// The store holds, for every stock map file, the box of what is in it and the distance (squared, from the centre) up to which it is loaded.
// The maps that reach the ported area are what shows Leonida from there: their distance is cut to where that area begins. For whoever is in
// the city nothing changes; only pieces several kilometres away go.
const CULL: bool = true;
const SLOT_COUNT: usize = 0x9C; // store: number of map files
fn apply_cull(base: usize, ours: &[usize]) -> usize {
    let store = base + MAP_STORE;
    let ported = place().ported;
    let Some(count) = get::<u32>(store + SLOT_COUNT).map(|n| n as usize).filter(|n| *n > 1000 && *n < 400_000) else { return 0 };
    let column = |o: usize| ptr(store + 0xC8 + o).filter(|p| writable(*p, 4 * count));
    let (Some(cx), Some(cy), Some(reach)) = (column(0x50), column(0x60), column(0x80)) else { return 0 };
    let mut n = 0;
    for slot in (0..count).filter(|s| !is_light(*s) && !ours.contains(s)) {
        let at = |p: usize| (p + 4 * slot) as *mut f32;
        let (x, y, r2) = unsafe { (at(cx).read_unaligned(), at(cy).read_unaligned(), at(reach).read_unaligned()) };
        let dx = (ported[0] - x).max(x - ported[2]).max(0.0);
        let dy = (ported[1] - y).max(y - ported[3]).max(0.0);
        let near2 = dx * dx + dy * dy; // to the closest point of the area; next to 0 = lies in it (sea bed): left alone
        if r2.is_finite() && near2 > 100.0 && r2 > near2 {
            unsafe { at(reach).write_unaligned((near2.sqrt() - 5.0).powi(2)) };
            n += 1;
        }
    }
    n
}

// ---- ONLY OUR MAP ----
// While our script says that the player is on the ported map, no stock map file is loaded at all: every one but ours gets a reach of nothing.
// When the player leaves, all get their stock reach back. Changes memory only.
const ON_OUR_MAP: u32 = 0x5C2B_1001; // sent every half second
static HERE_AT: AtomicU64 = AtomicU64::new(0);
fn alone(base: usize, ours: &[usize], kept: &mut Vec<(usize, f32)>) -> i64 {
    let at = HERE_AT.load(Relaxed);
    let want = at != 0 && unsafe { GetTickCount64() }.saturating_sub(at) < 10_000;
    let store = base + MAP_STORE;
    let Some(count) = get::<u32>(store + SLOT_COUNT).map(|n| n as usize).filter(|n| *n > 1000 && *n < 400_000) else { return 0 };
    let Some(reach) = ptr(store + 0xC8 + 0x80).filter(|p| writable(*p, 4 * count)) else { return 0 };
    let cell = |slot: usize| (reach + 4 * slot) as *mut f32;
    if !want {
        let n = kept.len() as i64;
        for (slot, r2) in kept.drain(..) {
            if slot < count {
                unsafe { cell(slot).write_unaligned(r2) }
            }
        }
        return -n;
    }
    let mut n = 0;
    for slot in (0..count).filter(|s| !is_light(*s) && !ours.contains(s)) {
        let r2 = unsafe { cell(slot).read_unaligned() };
        if r2.is_finite() && r2 > 0.02 {
            kept.push((slot, r2));
            unsafe { cell(slot).write_unaligned(0.01) }
            n += 1;
        }
    }
    n
}

// ---- CALM DEATH: no slow motion ----
// Our main script tells the plugin that the player is dead through a native the plugin sees anyway: SET_ENTITY_HEALTH with an
// impossible value. That call never reaches the game; every other one goes on as if nothing were here.
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering::Relaxed};
const IS_DEAD: u32 = 0x5C2B_1002; // sent in every frame of a death
const SET_HEALTH: (usize, &[u8]) = (0x3C1_3BE0, &[0x56, 0x57, 0x48, 0x83, 0xEC, 0x58]); // its handler and first instructions, none of which depends on its place
const TIME_SCALES: usize = 0x6DD_88F0; // seven f32, the smallest rules: 0 = the death camera, 1 = scripts (SET_TIME_SCALE)
static WAY_ON: AtomicUsize = AtomicUsize::new(0);
static DEAD_AT: AtomicU64 = AtomicU64::new(0);
unsafe extern "system" fn set_health(call: *const *const u64) {
    match *(*call).add(2) as u32 {
        IS_DEAD => return DEAD_AT.store(GetTickCount64(), Relaxed),
        ON_OUR_MAP => {
            HERE_AT.store(GetTickCount64(), Relaxed);
            let t = std::time::Instant::now();
            make_areas();
            let areas = t.elapsed().as_millis();
            put_roads();
            let roads = t.elapsed().as_millis();
            put_ground();
            let all = t.elapsed().as_millis();
            if all > 50 {
                log(&here(), &format!("slow signal: areas {areas} ms, roads {} ms, collision {} ms", roads - areas, all - roads));
            }
            return;
        }
        _ => {}
    }
    let go: extern "system" fn(*const *const u64) = std::mem::transmute(WAY_ON.load(Relaxed));
    go(call)
}
// Leads a function of the game through ours. first = its first whole instructions (5 bytes or more), none of which depends on its place.
// ---- MORE LOOSE OPEN_FILES OPEN AT ONCE ----
// The streamer for loose files (RAW_STREAMER) keeps its open files in a table inside the object: +0x18 number of slots (400), +0x20 -> the slots, 0x18 bytes each, first word -1 = free.
// 0x9686D0 looks for a free one and stops the game (int3 at 0x968724) when there is none. The game itself has few loose files; all of our map is made of them, and while it loads
// 400 were not always enough. Every user reads size and place from the object, under the lock at 0x7BC7FA0, so a longer table takes its place under the same lock.
const FILE_SLOT: (usize, &[u8]) = (0x96_86D0, &[0x41, 0x57, 0x41, 0x56, 0x56, 0x57, 0x53]);
const FILE_LOCK: usize = 0x7BC_7FA0;
const LOCK: usize = 0x4B40;
const UNLOCK: usize = 0x4D9_DAB0;
const OPEN_FILES: usize = 4096;
fn more_files(base: usize, dir: &std::path::PathBuf) {
    if (0..FILE_SLOT.1.len()).any(|k| get::<u8>(base + FILE_SLOT.0 + k) != Some(FILE_SLOT.1[k])) {
        return log(dir, "loose files: 400 open at once as before, the function looks different");
    }
    for _ in 0..60_000 {
        let dev = get::<usize>(base + RAW_STREAMER).unwrap_or(0);
        if dev != 0 && get::<u32>(dev + 0x18) == Some(400) && get::<usize>(dev + 0x20) == Some(dev + 0x28) {
            unsafe {
                let new = VirtualAlloc(0, OPEN_FILES * 0x18, 0x3000, 4);
                if new == 0 {
                    return log(dir, "loose files: 400 open at once as before, no memory");
                }
                let lock: extern "system" fn(usize) = std::mem::transmute(base + LOCK);
                let unlock: extern "system" fn(usize) = std::mem::transmute(base + UNLOCK);
                lock(base + FILE_LOCK);
                std::ptr::copy_nonoverlapping((dev + 0x28) as *const u8, new as *mut u8, 400 * 0x18);
                for k in 400..OPEN_FILES {
                    ((new + k * 0x18) as *mut [i64; 3]).write([-1, 0, 0]);
                }
                (*((dev + 0x20) as *const AtomicUsize)).store(new, std::sync::atomic::Ordering::SeqCst); // the place first: 400 of the new ones are the old ones
                (*((dev + 0x18) as *const std::sync::atomic::AtomicU32)).store(OPEN_FILES as u32, std::sync::atomic::Ordering::SeqCst);
                unlock(base + FILE_LOCK);
            }
            return log(dir, &format!("loose files: {OPEN_FILES} may be open at once"));
        }
        std::thread::sleep(std::time::Duration::from_millis(5));
    }
    log(dir, "loose files: 400 open at once as before, the streamer was not found");
}

// ---- LOOSE FILES HAVE TEXTURES TOO ----
// The index of a package holds, for every model, the list of its streamed textures (attribute 0x97C27D974803FFEC). When a file is registered, 0x518C3E0 (handle, entry, device)
// sees whether there is one and sets the file's bit in the texture manager's table (0x98CC308: per module {bits, words, count}). From that bit the type gets +0x98 & 0x10 (0x50E6230),
// the node in the scene gets 0x40, and only then the manager (0x2200FC0) looks after a building's textures. A loose file (RawStreamer) has no index, so its bit is set here.
const LISTED: (usize, &[u8]) = (0x518_C3E0, &[0x41, 0x57, 0x41, 0x56, 0x56, 0x57, 0x53]);
static LISTED_ON: AtomicUsize = AtomicUsize::new(0);
static LISTED_AT: AtomicUsize = AtomicUsize::new(0);
static LISTED_N: AtomicUsize = AtomicUsize::new(0);
const RAW_STREAMER: usize = 0x7BC_7FC0; // -> the device of loose files
const MODULE_OF: usize = 0x4DA_2430; // (modules, count, handle) -> the module: +8 first handle, +0xC number
const MODULES: usize = 0xABC_D200; // -> modules, +8 u16 count
const HAS_TEXTURES: usize = 0x98C_C308;
unsafe extern "system" fn listed(handle: u32, entry: u32, device: usize) {
    let go: extern "system" fn(u32, u32, usize) = std::mem::transmute(LISTED_ON.load(Relaxed));
    go(handle, entry, device);
    let base = LISTED_AT.load(Relaxed);
    if handle & 0xFFF_FFFF == 0xFFF_FFFF || device == 0 || Some(device) != get::<usize>(base + RAW_STREAMER) {
        return;
    }
    let module_of: extern "system" fn(usize, u32, u32) -> usize = std::mem::transmute(base + MODULE_OF);
    let module = module_of(*((base + MODULES) as *const usize), *((base + MODULES + 8) as *const u16) as u32, handle);
    if module == 0 {
        return;
    }
    let (first, number) = (*((module + 8) as *const u32), *((module + 0xC) as *const i32));
    let row = base + HAS_TEXTURES + 16 * number as usize;
    let (bits, count) = (*(row as *const usize), *((row + 0xC) as *const u32));
    let k = handle.wrapping_sub(first) & 0x3F_FFFF;
    if bits != 0 && k < count {
        // only modules whose files can have textures own a row
        (*((bits + 4 * (k as usize / 32)) as *const std::sync::atomic::AtomicU32)).fetch_or(1 << (k % 32), Relaxed);
        LISTED_N.fetch_add(1, Relaxed);
    }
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

// ---- BIG MAPS ----
// When a map has loaded, the game sorts its entities into six lists by kind (0x5235D30: scene, entities, count, jobs, arena {next, left}) and adds each list to a tree of the scene (+0x40..+0x68).
// The arena is 256 KB for the whole map: 32,768 entities and plant lists together. When it is full the list has no place, and the first entity written to it stops the game (0x5235FD7).
// A map that needs more gets memory of its own. The jobs that fill the trees read it later, so it is not given back; the big map loads once.
const SORT: (usize, &[u8]) = (0x523_5D30, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55]);
static SORT_ON: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn sort_map(scene: usize, list: usize, count: u32, jobs: usize, arena: usize) {
    let go: extern "system" fn(usize, usize, u32, usize, usize) = std::mem::transmute(SORT_ON.load(Relaxed));
    let need = 8 * count as usize + 64;
    let left = get::<usize>(arena + 8).unwrap_or(usize::MAX);
    if need <= left {
        return go(scene, list, count, jobs, arena);
    }
    let size = (need + 0xFFFF) & !0xFFFF;
    let room = VirtualAlloc(0, size, 0x3000, 4);
    let mut own = [room, size];
    let trees = |_: ()| (0..6).map(|k| {
        let t = ptr(scene + 0x40 + 8 * k).unwrap_or(0);
        format!("{}/{}{}", get::<u16>(t + 0x4C).unwrap_or(0), get::<u16>(t + 0x2A).unwrap_or(0), if get::<u8>(t + 0x28).unwrap_or(0) & 1 != 0 { "" } else { "g" })
    }).collect::<Vec<_>>().join(" ");
    let before = trees(());
    go(scene, list, count, jobs, if room != 0 { own.as_mut_ptr() as usize } else { arena });
    log(&here(), &format!("big map: {count} entities, the game has room for {} more; {} KB of its own; trees {before} -> {}", left / 8, size >> 10, trees(())));
}

// ---- NO DEADLY BORDER ----
// Effects on an entity: list + 0x1C = count, entries of 0x78 from +0x20, the definition at +0x38 of an entry (valid with bit 0 at +0x70); bit 2 at +0xC0 of it kills at once.
// ---- the name plate above the minimap ----
// The game shows it by itself when the player enters a script area that has a name part of type 9. So each of our places
// becomes a script area, made with the game's own functions: one preset with the name part, one sphere, one area.
// vc2vi_areas.txt: x y z radius name. Where areas overlap, the smallest one gives the name.
const AREA_CREATE: usize = 0x3C1_8BB0; // handlers of MISC::_CREATE_SCRIPT_AREA (id, shape) and MISC::_APPLY_PRESET_TO_SCRIPT_AREA (id, preset)
const AREA_PRESET: usize = 0x3C1_8850;
const AREA_SHAPE: usize = 0x3C1_A860; // MISC::_SET_SCRIPT_AREA_SHAPE (id, shape)
const AREA_FIND: usize = 0x4F1_F810; // (id) -> area or 0
const PRESETS: usize = 0xAB5_D1F8; // u32 capacity (a power of two), u32 used, +8 slots {u32 key, u32, parts, u16 count, u16 capacity, u32}
const NAME_PART: usize = 0x653_F780; // its vtable; +8 text key of the name, +0xC of the description, +0x20 type
const DISTRICT: u32 = 9;
const SPHERE: u32 = 0xD6B1_6E1E;
#[repr(C, align(16))]
struct Area {
    // The game reads the centre with an aligned load, so the shape starts 8 bytes in.
    _pad: u64,
    shape: usize, // -> kind; the game takes the hash at +0x18 of what it points to
    centre: [f32; 4],
    radius: f32,
    _pad2: [u32; 3],
    kind: [u32; 8],
    part: [u64; 6],
    parts: usize, // the list of the preset: one part
    id: u32,
}
static AREAS: std::sync::OnceLock<(usize, Vec<&'static mut Area>)> = std::sync::OnceLock::new();
static AREAS_MADE: AtomicUsize = AtomicUsize::new(0);
static TEXTS_IN: AtomicUsize = AtomicUsize::new(0); // 1 when the words are in the game's text tables

/// The places of vc2vi_areas.txt. Their words are added to `names` (without a label on the map).
fn load_areas(dir: &PathBuf, base: usize, names: &mut Vec<Name>) -> Vec<&'static mut Area> {
    let mut out = Vec::new();
    for line in std::fs::read_to_string(dir.join("vc2vi_areas.txt")).unwrap_or_default().lines() {
        let f: Vec<&str> = line.split('#').next().unwrap_or("").split_whitespace().collect();
        if f.len() < 5 {
            continue;
        }
        let (Ok(x), Ok(y), Ok(z), Ok(radius)) = (f[0].parse(), f[1].parse(), f[2].parse(), f[3].parse()) else { continue };
        let words = f[4..].join(" ");
        let key = joaat(&format!("vc2vi_map_{words}"));
        if !names.iter().any(|n| n.key == key) {
            let words = Box::leak(format!("{words}\0").into_bytes().into_boxed_slice()).as_ptr() as usize;
            names.push(Name { style: 0, at: [x, y, z], key, record: 0, words });
        }
        let a = Box::leak(Box::new(Area {
            _pad: 0,
            shape: 0,
            centre: [x, y, z, 0.0],
            radius,
            _pad2: [0; 3],
            kind: [0, 0, 0, 0, 0, 0, SPHERE, 0],
            part: [(base + NAME_PART) as u64, key as u64, 0, 0, DISTRICT as u64, 0],
            parts: 0,
            id: joaat(&format!("vc2vi_area_{}", out.len())),
        }));
        a.shape = a.kind.as_ptr() as usize;
        a.parts = a.part.as_ptr() as usize;
        out.push(a);
    }
    out
}
/// Our preset in the game's table; true if it is there.
fn add_preset(base: usize, a: &Area) -> bool {
    add_preset_of(base, a.id, &a.parts as *const usize as usize, 1)
}
fn add_preset_of(base: usize, id: u32, list: usize, count: u16) -> bool {
    let (Some(cap), Some(used), Some(slots)) = (get::<u32>(base + PRESETS), get::<u32>(base + PRESETS + 4), ptr(base + PRESETS + 8)) else { return false };
    if !cap.is_power_of_two() || !(256..65536).contains(&cap) || used > cap / 4 * 3 || !writable(slots, 24) {
        return false;
    }
    let mut i = id & (cap - 1);
    loop {
        let at = slots + 24 * i as usize;
        match get::<u32>(at) {
            Some(k) if k == id => return true,
            Some(0) => {
                if !writable(at, 24) {
                    return false;
                }
                unsafe {
                    ((at + 8) as *mut usize).write_volatile(list);
                    ((at + 16) as *mut u64).write_volatile(count as u64 | (count as u64) << 16);
                    std::sync::atomic::fence(std::sync::atomic::Ordering::SeqCst);
                    (at as *mut u32).write_volatile(id);
                    ((base + PRESETS + 4) as *mut u32).write_volatile(used + 1);
                }
                return true;
            }
            Some(_) => i = (i + 1) & (cap - 1),
            None => return false,
        }
    }
}
/// Runs in the game's script thread, twice a second while the player is on our map. Areas that are there are left alone;
/// after a new session they are made again.
unsafe fn make_areas() {
    let Some((base, areas)) = AREAS.get() else { return };
    make_law(*base);
    if TEXTS_IN.load(Relaxed) == 0 {
        return;
    }
    let find: extern "system" fn(u32) -> usize = std::mem::transmute(base + AREA_FIND);
    let native = |rva: usize, args: [u64; 2]| -> u64 {
        let mut back = [0u64; 4];
        let call: (*const u64, *mut u64, u64) = (args.as_ptr(), back.as_mut_ptr(), 2);
        let raw = [call.0 as u64, call.1 as u64, call.2, 0];
        let go: extern "system" fn(*const u64) = std::mem::transmute(base + rva);
        go(raw.as_ptr());
        std::ptr::read_volatile(&back[0])
    };
    for a in areas.iter() {
        if find(a.id) != 0 || !add_preset(*base, a) {
            continue;
        }
        if native(AREA_CREATE, [a.id as u64, &a.shape as *const usize as u64]) as u32 == a.id && native(AREA_PRESET, [a.id as u64, a.id as u64]) & 1 == 1 {
            AREAS_MADE.fetch_add(1, Relaxed);
        }
    }
}

// ---- WHOSE LAND IT IS ----
// Police, traffic and people on foot all depend on the script area the player is in: a part of kind 0x67 names the police force
// (no such part: LAW::_GET_JURISDICTION_AT_COORDS gives 0 and a wanted level cannot even be set), 0x9B and 0x9C come with it in all 26 areas that have one.
// vc2vi_law.txt: "x y z radius id kind": a sphere over the ported map that gets the part `kind` of the stock area `id` (both hexadecimal).
// Without a kind the stock area itself moves here (MISC::_SET_SCRIPT_AREA_SHAPE), with its number: a police force is looked up by the number of its area.
// The game makes its own copy of a part. The file is read again while the game runs: new lines at its end are added.
struct Law {
    area: Box<Area>,
    from: u32,
    kind: u32,
    list: usize, // the preset's list: this one part
}
static LAW: std::sync::Mutex<Vec<Box<Law>>> = std::sync::Mutex::new(Vec::new());
static LAW_MADE: AtomicUsize = AtomicUsize::new(0);
fn load_law(dir: &PathBuf, out: &mut Vec<Box<Law>>) {
    let text = std::fs::read_to_string(dir.join("vc2vi_law.txt")).unwrap_or_default();
    for line in text.lines().filter(|l| !l.starts_with('#')).skip(out.len()) {
        let q: Vec<&str> = line.split_whitespace().collect();
        let v: Vec<f32> = q.iter().take(4).filter_map(|t| t.parse().ok()).collect();
        let hex = |k: usize| q.get(k).and_then(|t| u32::from_str_radix(t, 16).ok());
        let (4, Some(from)) = (v.len(), hex(4)) else { return };
        let kind = hex(5).unwrap_or(0);
        let mut a = Box::new(Area { _pad: 0, shape: 0, centre: [v[0], v[1], v[2], 0.0], radius: v[3], _pad2: [0; 3], kind: [0, 0, 0, 0, 0, 0, SPHERE, 0], part: [0; 6], parts: 0, id: 0x5C2B_2000 + out.len() as u32 });
        a.shape = a.kind.as_ptr() as usize;
        out.push(Box::new(Law { area: a, from, kind, list: 0 })); // boxed: the game keeps the address of `list`
    }
}
/// The number of a part's kind: what the function at +0x20 of its table returns (mov eax, kind).
fn kind_of(part: usize) -> Option<u32> {
    let mut f = get::<usize>(get::<usize>(part)? + 0x20)?;
    for _ in 0..4 {
        match get::<u8>(f)? {
            0xE9 => f = (f as i64 + 5 + get::<i32>(f + 1)? as i64) as usize,
            0xB8 => return get::<u32>(f + 1),
            _ => return None,
        }
    }
    None
}
unsafe fn make_law(base: usize) {
    let Ok(mut laws) = LAW.lock() else { return };
    let dir = here();
    load_law(&dir, &mut laws);
    let find: extern "system" fn(u32) -> usize = std::mem::transmute(base + AREA_FIND);
    for l in laws.iter_mut() {
        let stock = find(l.from);
        if stock == 0 {
            continue;
        }
        if l.kind == 0 {
            let at = |o: usize| ptr(stock + 0x18).and_then(|shape| get::<f32>(shape + o));
            if at(0x10) == Some(l.area.centre[0]) && at(0x14) == Some(l.area.centre[1]) && at(0x20) == Some(l.area.radius) {
                continue; // it is here
            }
            let args = [l.from as u64, &l.area.shape as *const usize as u64];
            let mut back = [0u64; 4];
            let raw = [args.as_ptr() as u64, back.as_mut_ptr() as u64, 2, 0];
            let go: extern "system" fn(*const u64) = std::mem::transmute(base + AREA_SHAPE);
            log(&dir, &format!("area {:08x} ...", l.from)); // before the call: a crash inside it leaves this as the last line
            if !writable(stock + 0x18, 8) {
                continue;
            }
            // The game frees the shape an area had. This one lies inside a file of the game and cannot be freed (that closes the game), so it is taken off first.
            ((stock + 0x18) as *mut usize).write_volatile(0);
            go(raw.as_ptr());
            log(&dir, "... moved to our land");
            continue;
        }
        if find(l.area.id) != 0 {
            continue;
        }
        if l.list == 0 {
            let (Some(n), Some(parts)) = (get::<u32>(stock + 0x24), ptr(stock + 0x28)) else { continue };
            l.list = (0..n.min(32) as usize).filter_map(|k| ptr(parts + 8 * k)).find(|p| kind_of(*p) == Some(l.kind)).unwrap_or(0);
        }
        if l.list == 0 || !add_preset_of(base, l.area.id, &l.list as *const usize as usize, 1) {
            continue;
        }
        log(&dir, &format!("part {:x} of area {:08x} ...", l.kind, l.from)); // written before the call: the last line of a crash names the part
        let native = |rva: usize, args: [u64; 2]| -> u64 {
            let mut back = [0u64; 4];
            let raw = [args.as_ptr() as u64, back.as_mut_ptr() as u64, 2, 0];
            let go: extern "system" fn(*const u64) = std::mem::transmute(base + rva);
            go(raw.as_ptr());
            std::ptr::read_volatile(&back[0])
        };
        let made = native(AREA_CREATE, [l.area.id as u64, &l.area.shape as *const usize as u64]) as u32 == l.area.id && native(AREA_PRESET, [l.area.id as u64, l.area.id as u64]) & 1 == 1;
        log(&dir, if made { "... given to our land" } else { "... refused" });
        LAW_MADE.fetch_add(made as usize, Relaxed);
    }
}

// ---- ROADS ----
// The network the game's own drivers, police, ambulances and GPS read: squares of 512 m ("regions"), found through one pointer each.
// The game loads and takes away only the regions in its list of files (made once, at the start); the numbers we use are taken out of that list,
// so ours stay. Leaving the whole package of road files out closes the game. vc2vi_roads.bin is written by tools/make_roads.py.
const ROADS: usize = 0xA9E_88C0; // pointer to the manager; its regions are at +0xC30
const REGION: usize = 0xC30;
const NODES_NEW: (usize, &[u8]) = (0x552_CFD0, &[0x41, 0x56, 0x56, 0x57, 0x55, 0x53]); // what the game calls for a region it has just loaded: (manager, nodes, count)
const REGION_NEW: (usize, &[u8]) = (0x170_24F0, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54]); // and then (manager, number)
static ROADS_IN: AtomicUsize = AtomicUsize::new(0);
static ROADS_TAKEN: AtomicUsize = AtomicUsize::new(0);
#[repr(C, align(16))]
struct Region {
    lists: [(usize, u16, u16, u32); 6], // nodes, links, and four that may be empty; in all 0x68 bytes
    rest: [usize; 2],
}
struct Road {
    id: u32,
    count: u16,
    region: Box<Region>,
}
static ROAD: std::sync::OnceLock<(usize, Vec<Road>)> = std::sync::OnceLock::new();
fn load_roads(base: usize, dir: &PathBuf) -> usize {
    let Ok(file) = std::fs::read(dir.join("vc2vi_roads.bin")) else { return 0 };
    let same = |f: (usize, &[u8])| (0..f.1.len()).all(|k| get::<u8>(base + f.0 + k) == Some(f.1[k]));
    if !same(NODES_NEW) || !same(REGION_NEW) {
        log(dir, "roads: the game's functions look different, left out");
        return 0;
    }
    let mut at = 4;
    let mut roads = Vec::new();
    let word = |at: usize| file.get(at..at + 4).map(|b| u32::from_le_bytes([b[0], b[1], b[2], b[3]]) as usize);
    let keep = |from: usize, len: usize| -> Option<usize> {
        let mut own = vec![0u128; len / 16 + 2].into_boxed_slice();
        unsafe { std::ptr::copy_nonoverlapping(file.get(from..from + len)?.as_ptr(), own.as_mut_ptr() as *mut u8, len) };
        Some(Box::leak(own).as_ptr() as usize)
    };
    for _ in 0..word(0).unwrap_or(0) {
        let (Some(id), Some(n), Some(l)) = (word(at), word(at + 4), word(at + 8)) else { break };
        let (Some(nodes), Some(links)) = (keep(at + 12, n * 0x34), keep(at + 12 + n * 0x34, l * 0x20)) else { break };
        at += 12 + n * 0x34 + l * 0x20;
        if id >= 4800 || n > 65000 || l > 65000 {
            break;
        }
        let mut region = Box::new(Region { lists: [(0, 0, 0, 0); 6], rest: [0; 2] });
        region.lists[0] = (nodes, n as u16, n as u16, 0);
        region.lists[1] = (links, l as u16, l as u16, 0);
        roads.push(Road { id: id as u32, count: n as u16, region });
    }
    let n = roads.len();
    let _ = ROAD.set((base, roads));
    n
}
const ROAD_FILE: usize = 0x12_B548; // per region the number of its file, NO_FILE without one
const ROAD_LIST: usize = 0x13_004C; // count, then at +4 a pointer to the entries (0x14 bytes, number of the region at +4)
unsafe fn free_roads(manager: usize, roads: &[Road]) -> usize {
    let (Some(n), Some(list)) = (get::<u32>(manager + ROAD_LIST), ptr(manager + ROAD_LIST + 4)) else { return 0 };
    let n = n as usize;
    if n == 0 || n > 4800 || !writable(list, n * 0x14) || !writable(manager + ROAD_FILE, 4 * 4800) {
        return 0;
    }
    let all = std::slice::from_raw_parts_mut(list as *mut [u32; 5], n);
    let mut kept = 0;
    for k in 0..n {
        let e = all[k];
        if roads.iter().any(|r| r.id == e[1]) {
            ((manager + ROAD_FILE + 4 * e[1] as usize) as *mut u32).write_volatile(NO_FILE);
        } else {
            all[kept] = e;
            kept += 1;
        }
    }
    ((manager + ROAD_LIST) as *mut u32).write_volatile(kept as u32);
    n - kept
}
/// While the game is still loading: our squares are taken off its list of road files as soon as that list is complete (the same length three
/// times in a row), so that it never loads its own roads where ours go. Returns the number taken off.
fn early_roads(seen: &mut (u32, u32)) -> Option<usize> {
    let (base, roads) = ROAD.get()?;
    let manager = ptr(base + ROADS)?;
    let n = get::<u32>(manager + ROAD_LIST).filter(|n| *n > 0 && *n <= 4800)?;
    *seen = if seen.0 == n { (n, seen.1 + 1) } else { (n, 0) };
    if seen.1 < 3 {
        return None;
    }
    let loaded = roads.iter().filter(|r| r.count > 0 && get::<usize>(manager + REGION + 8 * r.id as usize).is_some_and(|p| p != 0)).count();
    let freed = unsafe { free_roads(manager, roads) };
    log(&here(), &format!("{freed} of {n} road region(s) of the game taken off its list while loading; {loaded} of them loaded already"));
    Some(freed)
}
/// In the game's own thread, every half second on our map: every region of ours that is not in place is put there as the game does it.
unsafe fn put_roads() {
    let Some((base, roads)) = ROAD.get() else { return };
    let Some(manager) = ptr(base + ROADS) else { return };
    if !writable(manager + REGION, 8 * 4800) {
        return;
    }
    let freed = free_roads(manager, roads);
    if freed > 0 {
        log(&here(), &format!("{freed} road region(s) of the game taken off its list"));
    }
    let nodes_new: extern "system" fn(usize, usize, u32) = std::mem::transmute(base + NODES_NEW.0);
    let region_new: extern "system" fn(usize, i32) = std::mem::transmute(base + REGION_NEW.0);
    let mut new = Vec::new();
    if ROADS_IN.load(Relaxed) == 0 {
        log(&here(), "roads: the first ones go in ...");
    }
    for r in roads.iter() {
        let cell = (manager + REGION + 8 * r.id as usize) as *mut usize;
        let ours = &*r.region as *const Region as usize;
        let there = cell.read_volatile();
        if r.count == 0 {
            continue; // a square without a road of ours: only taken off the game's list. One that is loaded is in use; without it the game closes (0x35EE372)
        }
        if there == ours {
            continue;
        }
        if there != 0 {
            // The game's own region is loaded there and cars drive on it: they keep numbers of its links, and with ours in its place the game
            // closes (0x35EE372). So ours waits. early_roads() takes these regions off the list before the game loads them.
            ROADS_TAKEN.fetch_or(1 << (r.id % 60), Relaxed);
            continue;
        }
        cell.write_volatile(ours);
        nodes_new(manager, r.region.lists[0].0, r.count as u32);
        new.push(r.id);
    }
    for id in &new {
        region_new(manager, *id as i32); // after all are in place: roads lead from one into the next
    }
    ROADS_IN.fetch_add(new.len(), Relaxed);
}

// ---- Static collision. The game keeps a list of its collision files (store "Static Bounds") with a box and a reach for each, and loads
// what is near by itself. VISE opens our .zbn files but does not enter them (type 6 is left out), so we do that with the game's own function
// and fill in the box, as the game does for its own from the archive. `vc2vi_static.txt`: name, box (min x y z, max x y z).
const BOUNDS: usize = 0xAAD_3DA0; // +0x08 first streaming index, +0x9C slots, +0xC8 kinds (u16), +0xE0 half size, +0x100/110/120 centre, +0x130 squared reach
const FILES: usize = 0x98D_4B30; // the manager of open files; the first of its list holds the loose ones
const REGISTER: usize = 0x258_E220; // (out index, number of the file)
const REGISTER_AT: (usize, &[u8]) = (0x258_E22C, &[0x48, 0x83, 0xEC, 0x48, 0x49, 0x89, 0xCE]); // behind the start, which VISE has replaced
const KIND: u16 = 0; // bits 7-8: 0x80 = switched off; from bit 9 on the sort (0 = everything, always asked for)
const MARGIN: f32 = 450.0; // metres around the box. The game's own 150 are for Leonida's small files; a car without ground is frozen, and patrol cars start 400 m away
const REACH: usize = 0x1CC; // f32 in the store: these metres for files of sort 0 (then sort 1: 80, sort 2: 2000)
struct Ground {
    name: String,
    low: [f32; 3],
    high: [f32; 3],
}
static GROUND: std::sync::OnceLock<(usize, Vec<Ground>)> = std::sync::OnceLock::new();
static GROUND_NEXT: AtomicUsize = AtomicUsize::new(0); // file to look at next; usize::MAX when through
static GROUND_PUT: AtomicUsize = AtomicUsize::new(0);
static GROUND_FAILED: AtomicUsize = AtomicUsize::new(0);
const AT_ONCE: usize = 24; // files entered in one go, so no frame gets long
fn load_ground(base: usize, dir: &PathBuf) -> usize {
    let mut all = Vec::new();
    for line in std::fs::read_to_string(dir.join("vc2vi_static.txt")).unwrap_or_default().lines() {
        let w: Vec<&str> = line.split_whitespace().collect();
        let v: Vec<f32> = w.iter().skip(1).filter_map(|x| x.parse().ok()).collect();
        if w.len() == 7 && v.len() == 6 {
            all.push(Ground { name: w[0].to_lowercase(), low: [v[0], v[1], v[2]], high: [v[3], v[4], v[5]] });
        }
    }
    let n = all.len();
    if n > 0 && !(0..REGISTER_AT.1.len()).all(|k| get::<u8>(base + REGISTER_AT.0 + k) == Some(REGISTER_AT.1[k])) {
        log(dir, "collision: the game's function looks different, left out");
        return 0;
    }
    let _ = GROUND.set((base, all));
    n
}
/// In the game's own thread, a few files each time.
unsafe fn put_ground() {
    let Some((base, all)) = GROUND.get() else { return };
    let start = GROUND_NEXT.load(Relaxed);
    if all.is_empty() || start == usize::MAX {
        return;
    }
    let store = base + BOUNDS;
    let device = ptr(base + FILES).and_then(|m| ptr(m + 0x10)).and_then(ptr).and_then(|c| ptr(c + 8));
    let (Some(device), Some(first)) = (device, get::<u32>(store + 8)) else { return };
    GROUND_NEXT.store(usize::MAX, Relaxed); // if this goes wrong it is not tried again
    if start == 0 {
        if get::<f32>(store + REACH) == Some(150.0) && writable(store + REACH, 4) {
            ((store + REACH) as *mut f32).write_volatile(MARGIN);
        }
        log(&here(), "collision: the first ones go in ...");
    }
    let register: extern "system" fn(*mut u32, u32) = std::mem::transmute(base + REGISTER);
    let (mut put, mut failed, mut next) = (0, 0, usize::MAX);
    // Whether memory may be read is asked for once per block of 1024 files and once per name: every question costs time, and 65,000 files with a question
    // per letter made the game stand still for seconds.
    let by_name: std::collections::HashMap<&str, &_> = all.iter().map(|g| (g.name.as_str(), g)).collect();
    let (mut block, mut whole) = (0, false);
    let mut in_register = 0u128;
    // The last stretches of memory found readable, for this one call only: Windows walks through a whole stretch to answer, and the names lie side by side.
    let mut known: Vec<(usize, usize)> = Vec::new();
    let mut may_read = |at: usize, len: usize| {
        if known.iter().any(|(a, b)| at >= *a && at + len <= *b) {
            return true;
        }
        let ok = readable(at, len);
        if let Some(m) = query(at).filter(|_| ok) {
            if known.len() >= 64 {
                known.remove(0);
            }
            known.push((m.base, m.base + m.size));
        }
        ok
    };
    for i in start..0x1_0000usize {
        if put + failed == AT_ONCE {
            next = i;
            break;
        }
        if i == start || i & 0x3FF == 0 {
            let Some(b) = ptr(device + 0x25A8 + 8 * (i >> 10)) else { break };
            block = b;
            whole = readable(b, 0x30 * 0x400);
        }
        let entry = block + 0x30 * (i & 0x3FF);
        let kind = if whole { Some((entry as *const u64).read_unaligned()) } else { get::<u64>(entry) };
        if kind != Some(0x2F_3843_5352) {
            continue; // "RSC8", version 47: collision
        }
        let at = if whole { Some(((entry + 0x20) as *const usize).read_unaligned()).filter(|p| *p > 0x1_0000 && *p < 0x7FFF_FFFF_FFFF) } else { ptr(entry + 0x20) };
        let Some(at) = at else { continue };
        let path: String = if may_read(at, 260) {
            (0..260).map(|i| *((at + i) as *const u8)).take_while(|c| *c != 0).map(char::from).collect::<String>().to_lowercase()
        } else {
            (0..260).map_while(|i| get::<u8>(at + i).filter(|c| *c != 0)).map(char::from).collect::<String>().to_lowercase()
        };
        let name = path.rsplit('/').next().unwrap_or("").trim_end_matches(".zbn");
        let Some(g) = by_name.get(name) else { continue };
        let mut index = u32::MAX;
        let t = std::time::Instant::now();
        register(&mut index, i as u32);
        in_register += t.elapsed().as_micros();
        let slot = (index & 0x3F_FFFF).wrapping_sub(first & 0x3F_FFFF) as usize;
        let slots = get::<u32>(store + 0x9C).unwrap_or(0) as usize;
        let arrays: Vec<usize> = [0xC8, 0xE0, 0x100, 0x110, 0x120, 0x130].iter().filter_map(|o| ptr(store + o)).collect();
        if index & 0xFFF_FFFF == 0xFFF_FFFF || slot >= slots || arrays.len() != 6 || !arrays[1..].iter().all(|a| writable(a + 4 * slot, 4)) || !writable(arrays[0] + 2 * slot, 2) {
            failed += 1;
            continue;
        }
        let half: Vec<u32> = (0..3).map(|k| ((g.high[k] - g.low[k]) / 2.0).ceil() as u32 + 1).collect();
        ((arrays[0] + 2 * slot) as *mut u16).write_volatile(KIND);
        ((arrays[1] + 4 * slot) as *mut u32).write_volatile(half[0].min(0x7FF) | half[1].min(0x7FF) << 11 | half[2].min(0x3FF) << 22);
        for k in 0..3 {
            ((arrays[2 + k] + 4 * slot) as *mut f32).write_volatile((g.low[k] + g.high[k]) / 2.0);
        }
        let reach = (half[0] as f32).hypot(half[1] as f32) + MARGIN;
        ((arrays[5] + 4 * slot) as *mut f32).write_volatile(reach * reach);
        put += 1;
    }
    let put = GROUND_PUT.fetch_add(put, Relaxed) + put;
    let failed = GROUND_FAILED.fetch_add(failed, Relaxed) + failed;
    if next == usize::MAX {
        log(&here(), &format!("collision: {put} of {} file(s) of ours in the game's list, {failed} failed", all.len()));
    }
    if in_register > 50_000 {
        log(&here(), &format!("collision: the game's own registering took {} ms for {} file(s)", in_register / 1000, AT_ONCE));
    }
    GROUND_NEXT.store(next, Relaxed);
}

const BORDER: u32 = 0x5595_784F; // at +0x1C of the entry: what the border of the map sends after 61 s outside; any other death goes on
const DEADLY: (usize, &[u8]) = (0x4BC_3070, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x54]);
static DEADLY_ON: AtomicUsize = AtomicUsize::new(0);
static SEEN: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn deadly(a: usize, who: usize, list: usize) {
    let go: extern "system" fn(usize, usize, usize) = std::mem::transmute(DEADLY_ON.load(Relaxed));
    let n = get::<u32>(list + 0x1C).unwrap_or(0) as usize;
    let border = (0..n.min(64)).any(|k| {
        let entry = list + 0x20 + k * 0x78;
        get::<u32>(entry + 0x1C) == Some(BORDER)
            && get::<u8>(entry + 0x70).is_some_and(|f| f & 1 != 0)
            && get::<usize>(entry + 0x38).and_then(|def| get::<u8>(def + 0xC0)).is_some_and(|f| f & 4 != 0)
    });
    if border && SEEN.fetch_add(1, Relaxed) == 0 {
        log(&here(), "the border wanted to kill and was stopped");
    }
    if !border {
        go(a, who, list)
    }
}

// ---- THE BORDER DOES NOT BREAK VEHICLES ----
// 0x2529B0 turns a damage event into damage of one part: amount (event +0x1800) times scale. Outside its playable area the game keeps an event of kind 8, amount 200,
// source 0x402A95E0 on the vehicle: the engine dies within 5 s, then tank and body. With scale 0 the function itself goes its way for "no damage". Everything else is untouched.
const WEAR: (usize, &[u8]) = (0x25_29B0, &[0x41, 0x57, 0x41, 0x56, 0x56, 0x57, 0x53]);
static WEAR_ON: AtomicUsize = AtomicUsize::new(0);
static WORN: AtomicUsize = AtomicUsize::new(0);
static WEAR_SEEN: AtomicUsize = AtomicUsize::new(0); // with vc2vi_debug.txt: what the first damages are
unsafe extern "system" fn wear(a: usize, scale: f32, event: usize, part: usize, out: usize) {
    let go: extern "system" fn(usize, f32, usize, usize, usize) = std::mem::transmute(WEAR_ON.load(Relaxed));
    let at = |o: usize| ((event + o) as *const u32).read_unaligned(); // the function itself reads these fields next
    let border = at(0x1328) == 0x402A_95E0 && at(0x180C) == 8 && at(0x1800) == 200f32.to_bits() && at(0x1804) == (-1f32).to_bits();
    let amount = f32::from_bits(at(0x1800));
    if amount >= 5.0 && WEAR_SEEN.load(Relaxed) < 400 && here().join("vc2vi_debug.txt").exists() {
        WEAR_SEEN.fetch_add(1, Relaxed);
        log(&here(), &format!("wear: source {:08x} kind {} amount {amount} other {} scale {scale} part {part:x}\r\n", at(0x1328), at(0x180C), f32::from_bits(at(0x1804))));
    }
    if border && WORN.fetch_add(1, Relaxed) == 0 {
        log(&here(), "the border wanted to break a vehicle and was stopped");
    }
    go(a, if border { 0.0 } else { scale }, event, part, out)
}

// ---- LOOKING FOR A CAR ----
// 0x4BEBA70 decides for VEHICLE::GET_CLOSEST_VEHICLE whether a vehicle counts. It looks its object up by the id at +0x9C and reads on without asking whether there is one.
// A vehicle that is just being made or taken away has none: the native fails half way, and the game then ends itself (0x29E0880). Such a vehicle does not count now.
const COUNTS: (usize, &[u8]) = (0x4BE_BA70, &[0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xEC, 0x28]);
const OBJECT_OF: (usize, &[u8]) = (0x4DA_10F0, &[0x89, 0xC8, 0x25, 0x00, 0x00, 0x3E, 0x00]); // (id) -> object or 0
static COUNTS_ON: AtomicUsize = AtomicUsize::new(0);
static OBJECT_AT: AtomicUsize = AtomicUsize::new(0);
static EMPTY_CARS: AtomicUsize = AtomicUsize::new(0);
type Counts = extern "system" fn(usize, usize, usize, usize, usize, usize, usize, usize, usize, usize) -> usize;
#[allow(clippy::too_many_arguments)]
unsafe extern "system" fn counts(car: usize, b: usize, c: usize, d: usize, e: usize, f: usize, g: usize, h: usize, i: usize, j: usize) -> usize {
    if car != 0 && *((car + 0x30) as *const u8) == 3 {
        let object_of: extern "system" fn(u32) -> usize = std::mem::transmute(OBJECT_AT.load(Relaxed));
        if object_of(*((car + 0x9C) as *const u32)) == 0 {
            if EMPTY_CARS.fetch_add(1, Relaxed) == 0 {
                log(&here(), "a search met a vehicle without an object and passed it by");
            }
            return 0;
        }
    }
    let go: Counts = std::mem::transmute(COUNTS_ON.load(Relaxed));
    go(car, b, c, d, e, f, g, h, i, j)
}
// The same fault one level higher: 0x4AAD3A0 (vehicle, model, flags) looks up what belongs to the vehicle's id with 0x4EB3780 and reads +8 of it, also when there is nothing (0x4AAD563).
const SUITS: (usize, &[u8]) = (0x4AA_D3A0, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54]);
const RECORD_OF: (usize, &[u8]) = (0x4EB_3780, &[0xB8, 0x11, 0x05, 0x00, 0x00]); // (id) -> record or 0
static SUITS_ON: AtomicUsize = AtomicUsize::new(0);
static RECORD_AT: AtomicUsize = AtomicUsize::new(0);
unsafe extern "system" fn suits(car: usize, model: usize, flags: usize) -> usize {
    let record_of: extern "system" fn(u32) -> usize = std::mem::transmute(RECORD_AT.load(Relaxed));
    if car == 0 || record_of(*((car + 0x9C) as *const u32)) == 0 {
        if EMPTY_CARS.fetch_add(1, Relaxed) == 0 {
            log(&here(), "a search met a vehicle without a record and passed it by");
        }
        return 0;
    }
    let go: extern "system" fn(usize, usize, usize) -> usize = std::mem::transmute(SUITS_ON.load(Relaxed));
    go(car, model, flags)
}

fn keep_time(base: usize) {
    loop {
        let at = DEAD_AT.load(Relaxed);
        let dead = at != 0 && unsafe { GetTickCount64() }.saturating_sub(at) < 15000; // the way back to life is slowed down as well
        if dead {
            for slot in 0..2 {
                let at = base + TIME_SCALES + 4 * slot;
                if get::<f32>(at).is_some_and(|v| v < 1.0) && writable(at, 4) {
                    unsafe { (at as *mut f32).write(1.0) }
                }
            }
        }
        std::thread::sleep(std::time::Duration::from_millis(if dead { 1 } else { 15 }));
    }
}

// ---- OUR OWN LEVEL ----
// A level is a list of packages (vehicles, scripts, terrain ...) in its .meta file. For each one the game asks a function whether to keep it.
// vc2vi_level.txt holds one piece of a path per line: packages with it in their path are left out, as if the level did not have them. A line with ! in front keeps a package all the same.
const KEEP_FILE: (usize, &[u8]) = (0x535_25C0, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x54, 0x56, 0x57, 0x53, 0x48, 0x83, 0xEC, 0x28]);
static KEEP_ON: AtomicUsize = AtomicUsize::new(0);
static LEFT_OUT: AtomicUsize = AtomicUsize::new(0);
static ASKED: AtomicUsize = AtomicUsize::new(0);
static PACKAGES: std::sync::Mutex<Vec<String>> = std::sync::Mutex::new(Vec::new()); // with vc2vi_debug.txt: every package asked for
static LEAVE: std::sync::OnceLock<Vec<String>> = std::sync::OnceLock::new();

unsafe extern "system" fn keep_file(path: *const u8) -> u64 {
    ASKED.fetch_add(1, Relaxed);
    let mut n = 0;
    while n < 128 && *path.add(n) != 0 {
        n += 1;
    }
    let name = std::slice::from_raw_parts(path, n);
    let holds = |w: &str| name.windows(w.len()).any(|p| p.eq_ignore_ascii_case(w.as_bytes()));
    let leave = LEAVE.get().is_some_and(|l| l.iter().any(|w| !w.starts_with('!') && holds(w)) && !l.iter().any(|w| w.starts_with('!') && holds(&w[1..])));
    if GAME.load(Relaxed) != 0 {
        if let Ok(mut l) = PACKAGES.lock() {
            l.push(format!("{} {}", if leave { '-' } else { '+' }, String::from_utf8_lossy(name)));
        }
    }
    if leave {
        LEFT_OUT.fetch_add(1, Relaxed);
        return 0;
    }
    let way_on: unsafe extern "system" fn(*const u8) -> u64 = std::mem::transmute(KEEP_ON.load(Relaxed));
    way_on(path)
}

fn load_level(dir: &PathBuf) -> bool {
    let words: Vec<String> = std::fs::read_to_string(dir.join("vc2vi_level.txt")).unwrap_or_default().lines().map(|l| l.trim().to_string()).filter(|l| l.len() > 3 && !l.starts_with('#')).collect();
    let any = !words.is_empty();
    let _ = LEAVE.set(words);
    any
}

fn run() {
    let dir = here();
    let cells = load_cells(&dir);
    let mut names = load_names(&dir);
    let water = load_water(&dir);
    let mut water_list = 0;
    let mut water_not = 0;
    let mut labels = 0;
    let (mut scenery, mut culls) = (None, 0);
    let mut kept = Vec::new();
    log(&dir, &format!("vc2vi_map: started, {} cell(s), {} name(s)", cells.len(), names.len()));
    let own_level = load_level(&dir);
    let base = loop {
        if let Some(b) = find_game() {
            break b;
        }
        std::thread::sleep(std::time::Duration::from_millis(if own_level { 5 } else { 1000 }));
    };
    log(&dir, &format!("game image at {base:#x}"));
    let folder = dir.clone();
    std::thread::spawn(move || pool::start(base, folder));
    let on_map = names.len(); // the first ones are labels of the pause map, the others only words
    let places = load_areas(&dir, base, &mut names);
    let _ = AREAS.set((base, places));
    log(&dir, &format!("{} road region(s) read", load_roads(base, &dir)));
    log(&dir, &format!("{} collision file(s) named", load_ground(base, &dir)));
    let mut roads_in = 0;
    let mut areas = 0;
    if own_level {
        if dir.join("vc2vi_debug.txt").exists() {
            GAME.store(base, Relaxed);
        }
        match unsafe { lead(base, KEEP_FILE.0, KEEP_FILE.1, keep_file as *const () as usize, &KEEP_ON) } {
            Ok(()) => log(&dir, "our own level: packages will be left out"),
            Err(e) => log(&dir, &format!("the level stays as it is: {e}")),
        }
    }
    let mut left_out = 0;
    if dir.join("vc2vi_debug.txt").exists() {
        GAME.store(base, std::sync::atomic::Ordering::Relaxed);
        unsafe { AddVectoredExceptionHandler(1, on_fault) };
        log(&dir, "faults are written to vc2vi_faults.log");
    }
    match unsafe { lead(base, DEADLY.0, DEADLY.1, deadly as *const () as usize, &DEADLY_ON) } {
        Ok(()) => log(&dir, "the border of the map does not kill"),
        Err(e) => log(&dir, &format!("the border still kills: {e}")),
    }
    match unsafe { lead(base, WEAR.0, WEAR.1, wear as *const () as usize, &WEAR_ON) } {
        Ok(()) => log(&dir, "the border of the map does not break vehicles"),
        Err(e) => log(&dir, &format!("the border still breaks vehicles: {e}")),
    }
    if dir.join("vc2vi_debug.txt").exists() {
        let _ = unsafe { lead(base, pool::ITEM.0, pool::ITEM.1, pool::item as *const () as usize, &pool::ITEM_ON) };
        let _ = unsafe { lead(base, pool::NEW.0, pool::NEW.1, pool::fresh as *const () as usize, &pool::NEW_ON) };
        pool::game_at(base);
        let _ = unsafe { lead(base, pool::WISH.0, pool::WISH.1, pool::wish as *const () as usize, &pool::WISH_ON) };
        let _ = unsafe { lead(base, pool::RECORD.0, pool::RECORD.1, pool::record as *const () as usize, &pool::RECORD_ON) };
    }
    let here_too = dir.clone();
    std::thread::spawn(move || more_files(base, &here_too));
    match unsafe { lead(base, SORT.0, SORT.1, sort_map as *const () as usize, &SORT_ON) } {
        Ok(()) => log(&dir, "maps may have more than 32768 entities"),
        Err(e) => log(&dir, &format!("a map may have 32768 entities at most: {e}")),
    }
    LISTED_AT.store(base, Relaxed);
    match unsafe { lead(base, LISTED.0, LISTED.1, listed as *const () as usize, &LISTED_ON) } {
        Ok(()) => log(&dir, "loose models are known to have textures"),
        Err(e) => log(&dir, &format!("loose models get no textures of their own: {e}")),
    }
    RECORD_AT.store(base + RECORD_OF.0, Relaxed);
    if (0..RECORD_OF.1.len()).all(|k| get::<u8>(base + RECORD_OF.0 + k) == Some(RECORD_OF.1[k])) {
        if let Err(e) = unsafe { lead(base, SUITS.0, SUITS.1, suits as *const () as usize, &SUITS_ON) } {
            log(&dir, &format!("searches for cars, first check, as it was: {e}"));
        }
    }
    OBJECT_AT.store(base + OBJECT_OF.0, Relaxed);
    if (0..OBJECT_OF.1.len()).all(|k| get::<u8>(base + OBJECT_OF.0 + k) == Some(OBJECT_OF.1[k])) {
        match unsafe { lead(base, COUNTS.0, COUNTS.1, counts as *const () as usize, &COUNTS_ON) } {
            Ok(()) => log(&dir, "searches for cars pass by those without an object"),
            Err(e) => log(&dir, &format!("searches for cars are as they were: {e}")),
        }
    } else {
        log(&dir, "searches for cars are as they were: the function looks different");
    }
    match unsafe { lead(base, SET_HEALTH.0, SET_HEALTH.1, set_health as *const () as usize, &WAY_ON) } {
        Ok(()) => {
            log(&dir, "a death will not be slowed down");
            std::thread::spawn(move || keep_time(base));
        }
        Err(e) => log(&dir, &format!("slow motion of a death stays: {e}")),
    }
    let (mut early, mut road_list) = (false, (0u32, 0u32));
    // The grid can be made again (new session), so keep looking; a pass is a few hundred reads.
    loop {
        if LEFT_OUT.load(Relaxed) != left_out {
            left_out = LEFT_OUT.load(Relaxed);
            log(&dir, &format!("our own level: {left_out} of {} packages left out", ASKED.load(Relaxed)));
            if let Ok(l) = PACKAGES.lock().map(|l| l.join("\n")) {
                if !l.is_empty() {
                    let _ = std::fs::write(dir.join("vc2vi_packages.txt"), l);
                }
            }
        }
        if let Some(n) = apply(base, &cells).filter(|n| *n > 0) {
            log(&dir, &format!("{n} layer cell(s) given their file"));
        }
        let texts = apply_texts(base, &mut names);
        if let Some(n) = texts.filter(|n| *n > 0) {
            log(&dir, &format!("{n} text(s) added"));
        }
        if texts.is_some() {
            TEXTS_IN.store(1, Relaxed);
        }
        if ROADS_IN.load(Relaxed) != roads_in {
            roads_in = ROADS_IN.load(Relaxed);
            log(&dir, &format!("{roads_in} road region(s) put in place, columns with one of the game's own: {:x}", ROADS_TAKEN.load(Relaxed)));
        }
        if AREAS_MADE.load(Relaxed) != areas {
            areas = AREAS_MADE.load(Relaxed);
            log(&dir, &format!("{areas} named area(s) made"));
        }
        // The label list can only be reached while the map is open, so look often. The words come first: no label
        // without its text.
        if scenery.is_none() {
            scenery = find_scenery(base);
            if let Some(s) = &scenery {
                log(&dir, &format!("our scenery is {} map file(s), {} of them not in the game, the first in slot {}, the lamps in {} and {}", s.len(), s.iter().filter(|q| **q == usize::MAX).count(), s[0], LIGHT_SLOTS[0].load(Relaxed), LIGHT_SLOTS[1].load(Relaxed)));
            }
        }
        for _ in 0..20 {
            if !early {
                early = early_roads(&mut road_list).is_some();
            }
            if let Some(s) = &scenery {
                let n = apply_scenery(base, s);
                if n > 0 {
                    log(&dir, &format!("{n} scenery map(s) given their size"));
                }
                let ours = loose(base, s[0]) == Some(true);
                let n = if ours { alone(base, s, &mut kept) } else { 0 };
                if n > 50 || n < 0 {
                    log(&dir, &if n > 0 { format!("only our map: {n} stock maps are not loaded") } else { format!("{} stock maps are back", -n) });
                }
                let n = if CULL && ours && kept.is_empty() { apply_cull(base, s) } else { 0 };
                if n > 0 && culls < 8 {
                    culls += 1; // the game puts some back now and then: no need to tell every time
                    log(&dir, &format!("{n} stock map(s) kept out of the ported area"));
                }
            }
            // only with our map: without it the sea stays whole
            if scenery.as_ref().is_some_and(|s| loose(base, s[0]) == Some(true)) {
                match apply_water(base, &water, &mut water_list) {
                    Ok(n) => log(&dir, &format!("our water is in the game's table: {} piece(s), {n} cell(s) changed", water.pieces.len())),
                    Err(0) => {} // still there
                    Err(why) if why != water_not => {
                        water_not = why;
                        log(&dir, &format!("our water could not go in: reason {why} of apply_water, {} piece(s)", water.pieces.len()));
                    }
                    _ => {}
                }
            }
            let n = apply_light_boxes(base);
            if n > 0 {
                log(&dir, &format!("{n} light map box(es) stretched over the ported map"));
            }
            if texts.is_some() {
                if let Some(n) = apply_labels(base, &names[..on_map], &mut labels) {
                    log(&dir, &format!("{n} name(s) put on the map"));
                }
            }
            std::thread::sleep(std::time::Duration::from_millis(100));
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
