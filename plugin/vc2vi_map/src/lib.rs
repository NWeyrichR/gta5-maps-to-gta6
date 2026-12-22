//! vc2vi_map: shows North Yankton in GTA VI's own 3D pause map.
//!
//! The map is a grid of cells, one drawable dictionary per layer and cell (minimap_n05e05_3d01_water_std ...). At start
//! the game looks every name up once; names that only a mod adds are registered later, so those cells stay empty.
//! Our land, roads and buildings are packed into the sea file of the same cell. This plugin gives the empty cells of the
//! layers terrain / routes / buildings listed in `vc2vi_map.txt` the file index of the sea cell:
//!     <row> <column> <layer> [layer...]      (row, column = floor(y / 1024), floor(x / 1024))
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

fn run() {
    let dir = here();
    let cells = load_cells(&dir);
    log(&dir, &format!("vc2vi_map: started, {} cell(s)", cells.len()));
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
        std::thread::sleep(std::time::Duration::from_secs(2));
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
