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
const SCENERY_CENTRE: [f32; 3] = [3400.0, 5900.0, 0.0]; // the maps load by distance from here ...
const SCENERY_REACH: f32 = 6800.0; // ... up to this many metres: not in the city
const SCENERY_HALF: [i16; 3] = [9000, 9000, 6000]; // half size of the box the camera must be in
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

fn find_scenery(base: usize) -> Option<[usize; 3]> {
    let store = base + MAP_STORE;
    let count = get::<u32>(store + SLOT_COUNT)? as usize;
    let entries = ptr(store + ENTRIES)?;
    if !(1000..400_000).contains(&count) || !readable(entries, 0x30 * count) {
        return None;
    }
    let mut found = [usize::MAX; 3];
    for slot in 0..count {
        let name = unsafe { ((entries + 0x30 * slot + 0x18) as *const u64).read_unaligned() };
        if let Some(k) = SCENERY.iter().position(|n| *n == name) {
            found[k] = slot;
        }
        if let Some(k) = LIGHTS.iter().position(|n| *n == name) {
            LIGHT_SLOTS[k].store(slot, Relaxed);
        }
    }
    found.iter().all(|s| *s != usize::MAX).then_some(found)
}

/// Is this map one of ours: does it come from a loose file?
fn loose(base: usize, slot: usize) -> Option<bool> {
    let first = get::<u32>(base + MAP_STORE + 8)? as usize;
    let handle = get::<u32>(ptr(base + HANDLES)? + 4 * (first + slot))?;
    Some(handle != 0 && handle < 0x1_0000)
}

/// The store keeps the box and distance of the stock file: gives our maps theirs. Only while the map comes from a loose file.
fn apply_scenery(base: usize, slots: &[usize; 3]) -> usize {
    let one = |slot: usize| -> Option<()> {
        let store = base + MAP_STORE;
        if !loose(base, slot)? {
            return None;
        }
        let new = [0, SCENERY_HALF[0], 0, SCENERY_HALF[1], 0, SCENERY_HALF[2]];
        let at = ptr(store + 0xC8 + 0x40)? + 12 * slot;
        let reach = ptr(store + 0xC8 + 0x80)? + 4 * slot; // squared
        let flags = ptr(store + ENTRIES)? + 0x30 * slot + 0x24;
        let search = ptr(store + 0xC8 + ON_REQUEST_COLUMN)? + 2 * slot;
        let mark = get::<u16>(search)?;
        let mut centre = [0usize; 3];
        for k in 0..3 {
            centre[k] = ptr(store + 0xC8 + 0x50 + 0x10 * k)? + 4 * slot;
        }
        let want = SCENERY_REACH * SCENERY_REACH;
        let f = get::<u32>(flags)?;
        if get::<[i16; 6]>(at)? == new && get::<f32>(reach)? == want && f & ON_REQUEST == 0 && mark & 0x80 == 0 {
            return None;
        }
        if !writable(at, 12) || !writable(reach, 4) || !writable(flags, 4) || !writable(search, 2) || centre.iter().any(|p| !writable(*p, 4)) {
            return None;
        }
        unsafe {
            for k in 0..3 {
                (centre[k] as *mut f32).write_unaligned(SCENERY_CENTRE[k]);
            }
            (at as *mut [i16; 6]).write_unaligned(new);
            (reach as *mut f32).write_unaligned(want);
            (flags as *mut u32).write_unaligned(f & !ON_REQUEST);
            (search as *mut u16).write_unaligned(mark & !0x80);
        }
        Some(())
    };
    slots.iter().filter(|s| one(**s).is_some()).count()
}

// ---- Leonida out of sight ----
// The store holds, for every stock map file, the box of what is in it and the distance (squared, from the centre) up to which it is loaded.
// The maps that reach the ported area are what shows Leonida from there: their distance is cut to where that area begins. For whoever is in
// the city nothing changes; only pieces several kilometres away go.
const CULL: bool = true;
const SLOT_COUNT: usize = 0x9C; // store: number of map files
const PORTED: [f32; 4] = [1100.0, 3100.0, 5700.0, 8600.0]; // x y x y
fn apply_cull(base: usize, ours: &[usize; 3]) -> usize {
    let store = base + MAP_STORE;
    let Some(count) = get::<u32>(store + SLOT_COUNT).map(|n| n as usize).filter(|n| *n > 1000 && *n < 400_000) else { return 0 };
    let column = |o: usize| ptr(store + 0xC8 + o).filter(|p| writable(*p, 4 * count));
    let (Some(cx), Some(cy), Some(reach)) = (column(0x50), column(0x60), column(0x80)) else { return 0 };
    let mut n = 0;
    for slot in (0..count).filter(|s| !is_light(*s) && !ours.contains(s)) {
        let at = |p: usize| (p + 4 * slot) as *mut f32;
        let (x, y, r2) = unsafe { (at(cx).read_unaligned(), at(cy).read_unaligned(), at(reach).read_unaligned()) };
        let dx = (PORTED[0] - x).max(x - PORTED[2]).max(0.0);
        let dy = (PORTED[1] - y).max(y - PORTED[3]).max(0.0);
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
fn alone(base: usize, ours: &[usize; 3], kept: &mut Vec<(usize, f32)>) -> i64 {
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
        ON_OUR_MAP => return HERE_AT.store(GetTickCount64(), Relaxed),
        _ => {}
    }
    let go: extern "system" fn(*const *const u64) = std::mem::transmute(WAY_ON.load(Relaxed));
    go(call)
}
// Leads a function of the game through ours. first = its first whole instructions (5 bytes or more), none of which depends on its place.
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

// ---- NO DEADLY BORDER ----
// Effects on an entity: list + 0x1C = count, entries of 0x78 from +0x20, the definition at +0x38 of an entry (valid with bit 0 at +0x70); bit 2 at +0xC0 of it kills at once.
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
    match unsafe { lead(base, SET_HEALTH.0, SET_HEALTH.1, set_health as *const () as usize, &WAY_ON) } {
        Ok(()) => {
            log(&dir, "a death will not be slowed down");
            std::thread::spawn(move || keep_time(base));
        }
        Err(e) => log(&dir, &format!("slow motion of a death stays: {e}")),
    }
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
        // The label list can only be reached while the map is open, so look often. The words come first: no label
        // without its text.
        if scenery.is_none() {
            scenery = find_scenery(base);
            if let Some(s) = scenery {
                log(&dir, &format!("our scenery is in slots {s:?}, the lamps in {} and {}", LIGHT_SLOTS[0].load(Relaxed), LIGHT_SLOTS[1].load(Relaxed)));
            }
        }
        for _ in 0..20 {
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
            let n = apply_light_boxes(base);
            if n > 0 {
                log(&dir, &format!("{n} light map box(es) stretched over the ported map"));
            }
            if texts.is_some() {
                if let Some(n) = apply_labels(base, &names, &mut labels) {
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
