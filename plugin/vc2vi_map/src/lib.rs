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
const LIGHT_MAPS: [usize; 2] = [53228, 53816]; // slots of the stock pair we replace: distant lights, light on the ground
const STOCK_BOX: [i16; 6] = [0, 5514, 0, 5692, 0, 41]; // x y z: offset from the centre, half size
const LIGHT_AREA: [[f32; 2]; 3] = [[-8824.0, 5600.0], [-8354.0, 5600.0], [-60.0, 260.0]]; // stock lamps and North Yankton
const LIGHT_REACH: f32 = 13500.0; // metres from the centre; stock 17973 and 11473

/// Stretches the boxes of our two light maps. Writes only while the map comes from a loose file and the box is the stock one.
fn apply_light_boxes(base: usize) -> usize {
    let one = |slot: usize| -> Option<()> {
        let store = base + MAP_STORE;
        let first = get::<u32>(store + 8)? as usize;
        let handle = get::<u32>(ptr(base + HANDLES)? + 4 * (first + slot))?;
        if handle == 0 || handle >= 0x1_0000 {
            return None;
        }
        let at = ptr(store + 0xC8 + 0x40)? + 12 * slot;
        if get::<[i16; 6]>(at)? != STOCK_BOX || !writable(at, 12) {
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
    LIGHT_MAPS.iter().filter(|s| one(**s).is_some()).count()
}

fn run() {
    let dir = here();
    let cells = load_cells(&dir);
    let mut names = load_names(&dir);
    let mut labels = 0;
    log(&dir, &format!("vc2vi_map: started, {} cell(s), {} name(s)", cells.len(), names.len()));
    let base = loop {
        if let Some(b) = find_game() {
            break b;
        }
        std::thread::sleep(std::time::Duration::from_secs(1));
    };
    log(&dir, &format!("game image at {base:#x}"));
    // The grid can be made again (new session), so keep looking; a pass is a few hundred reads.
    loop {
        if let Some(n) = apply(base, &cells).filter(|n| *n > 0) {
            log(&dir, &format!("{n} layer cell(s) given their file"));
        }
        let texts = apply_texts(base, &mut names);
        if let Some(n) = texts.filter(|n| *n > 0) {
            log(&dir, &format!("{n} text(s) added"));
        }
        // The label list can only be reached while the map is open, so look often. The words come first: no label
        // without its text.
        for _ in 0..20 {
            let n = apply_light_boxes(base);
            if n > 0 {
                log(&dir, &format!("{n} light map box(es) stretched over North Yankton"));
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
