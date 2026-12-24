//! GTA V's textures in GTA VI's own texture pools (tools/make_pool.py), so that a tile only names a texture and the game loads
//! its sharp levels close by. No game file is changed: the pools are read through DirectStorage, and here a request for the index
//! of a pool gets the longer index, one behind the end of the file gets our data (a file mapped into memory: Windows reads the
//! pages that are asked for and may drop them again, so the size of the data does not matter for the memory).
//! The idea and the places of the game's tables come from VISE's vise-textures plugin, which holds its data in memory (1 GB at most).
//! `vc2vi_pool.txt` beside the plugin: the folder with 0.idx, 0.bin ... Without it nothing is hooked.
use super::*;
use std::sync::atomic::{AtomicBool, AtomicU64, AtomicUsize, Ordering::*};
use std::sync::{Mutex, OnceLock};

extern "system" {
    fn CreateFileMappingW(file: isize, security: usize, protect: u32, high: u32, low: u32, name: usize) -> isize;
    fn MapViewOfFile(map: isize, access: u32, high: u32, low: u32, size: usize) -> usize;
    fn ReadProcessMemory(process: isize, from: usize, to: *mut u8, size: usize, done: *mut usize) -> i32;
}
const GET_FACTORY: usize = 0x679_3FB8; // the game's import of DStorageGetFactory
const FACTORY_ID: [u32; 4] = [0x6295_9D11, 0x4884_D45F, 0x86F7_A3A0, 0xAE43_A22E];
const OPEN_FILE: usize = 4; // places in the tables of methods
const CREATE_QUEUE: usize = 10;
const ENQUEUE: usize = 3;
const PACKED: u64 = 1;
const FROM_MEMORY: u64 = 1 << 22;

#[repr(C)]
#[derive(Clone, Copy)]
struct Request {
    options: u64,
    destination: usize,
    page: u64,
    size: u32,
    _a: u32,
    source: usize,
    offset: u64,
    source_size: u32,
    middle: u32,
    tag: u64,
    name: usize,
}
struct Pool {
    path: String,
    file: u64,
    virt: u64,
    new_virt: u64,
    index: u64,
    stock_chunks: u32,
    count: u32,
    new_count: u32,
    gap: u64,
    head: Vec<u8>,
    records: Vec<u8>,
    keys: Vec<u8>,
    check: [u64; 4],
    chunks: Vec<u64>,
    data: usize,
    len: u64,
    opened: AtomicUsize,
    swapped: AtomicBool,
    served: AtomicU64,
    asked: AtomicU64,
    reads: AtomicU64,
}
static POOLS: OnceLock<Vec<Pool>> = OnceLock::new();
static OPEN_ON: AtomicUsize = AtomicUsize::new(0);
static ENQUEUE_ON: AtomicUsize = AtomicUsize::new(0);
static SWAP: Mutex<()> = Mutex::new(());
static STRANGE: AtomicU64 = AtomicU64::new(0);
static WATCH: AtomicBool = AtomicBool::new(false); // with vc2vi_debug.txt: every read of ours goes to vc2vi_reads.log (ms, pool, place in k.bin, bytes, where to), see tools/tex_reads.py
static SEEN: Mutex<Vec<String>> = Mutex::new(Vec::new());
static NOTHING: [u8; 65536] = [0; 65536];

fn load(folder: &std::path::Path) -> Result<Vec<Pool>, String> {
    use std::os::windows::io::AsRawHandle;
    let mut out = Vec::new();
    for k in 0..4 {
        let b = std::fs::read(folder.join(format!("{k}.idx"))).map_err(|e| format!("{k}.idx: {e}"))?;
        let mut at = 8;
        let mut take = |n: usize| -> Result<&[u8], String> {
            let r = b.get(at..at + n).ok_or("the index is cut off")?;
            at += n;
            Ok(r)
        };
        if b.get(..4) != Some(b"VCP1") {
            return Err(format!("{k}.idx is not an index"));
        }
        let q = |r: &[u8]| r.chunks_exact(8).map(|c| u64::from_le_bytes(c.try_into().unwrap())).collect::<Vec<u64>>();
        let path = String::from_utf8_lossy(take(u32::from_le_bytes(b[4..8].try_into().unwrap()) as usize)?).to_lowercase();
        let n = q(take(32)?);
        let m: Vec<u32> = take(16)?.chunks_exact(4).map(|c| u32::from_le_bytes(c.try_into().unwrap())).collect();
        let head = take(16)?.to_vec();
        let records = take(16 * m[1] as usize)?.to_vec();
        let keys = take(8 * m[1] as usize)?.to_vec();
        let c = q(take(32)?);
        let chunks = q(take(8 * m[2] as usize)?);
        let f = std::fs::File::open(folder.join(format!("{k}.bin"))).map_err(|e| format!("{k}.bin: {e}"))?;
        let len = f.metadata().map_err(|e| e.to_string())?.len();
        let data = if len == 0 { 0 } else { unsafe { MapViewOfFile(CreateFileMappingW(f.as_raw_handle() as isize, 0, 2, 0, 0, 0), 4, 0, 0, 0) } };
        if len != 0 && data == 0 || n[1] + m[3] as u64 + len != n[2] {
            return Err(format!("{k}.bin does not fit its index"));
        }
        let old = std::fs::read(folder.join(format!("{k}.new"))).ok().and_then(|b| b.get(..4).map(|b| u32::from_le_bytes(b.try_into().unwrap()))).unwrap_or(0);
        out.push(Pool {
            path, file: n[0], virt: n[1], new_virt: n[2], index: n[3], stock_chunks: m[0], count: m[1], new_count: old, gap: m[3] as u64, head, records, keys,
            check: [c[0], c[1], c[2], c[3]], chunks, data, len, opened: AtomicUsize::new(0), swapped: AtomicBool::new(false), served: AtomicU64::new(0), asked: AtomicU64::new(0), reads: AtomicU64::new(0),
        });
    }
    Ok(out)
}

type Open = extern "system" fn(usize, *const u16, *const u32, *mut usize) -> i32;
type Enqueue = extern "system" fn(usize, *const Request);

extern "system" fn open_file(factory: usize, path: *const u16, id: *const u32, out: *mut usize) -> i32 {
    let way_on: Open = unsafe { std::mem::transmute(OPEN_ON.load(Acquire)) };
    let r = way_on(factory, path, id, out);
    if r >= 0 && !path.is_null() && !out.is_null() {
        let n = (0..1024).take_while(|i| unsafe { *path.add(*i) } != 0).count();
        let p = String::from_utf16_lossy(unsafe { std::slice::from_raw_parts(path, n) }).to_lowercase().replace('/', "\\");
        if let Some(q) = POOLS.get().and_then(|l| l.iter().find(|q| p.ends_with(&q.path) && !p.contains("\\pack\\"))) {
            q.opened.store(unsafe { *out }, Release);
        }
    }
    r
}

extern "system" fn enqueue(queue: usize, r: *const Request) {
    let way_on: Enqueue = unsafe { std::mem::transmute(ENQUEUE_ON.load(Acquire)) };
    if let Some(bytes) = answer(unsafe { &*r }) {
        let mut mine = unsafe { *r };
        mine.options = mine.options & !PACKED | FROM_MEMORY;
        (mine.source, mine.offset, mine.source_size, mine.middle) = (bytes, 0, mine.size, 0);
        way_on(queue, &mine);
    } else {
        way_on(queue, r);
    }
}

/// Our bytes for a request, if it is one for the index or the new data of a pool.
fn answer(r: &Request) -> Option<usize> {
    if r.source == 0 || r.options & FROM_MEMORY != 0 {
        return None;
    }
    let p = POOLS.get()?.iter().find(|p| p.opened.load(Acquire) == r.source)?;
    p.asked.fetch_add(1, Relaxed);
    let records = p.index + 16;
    let keys = records + p.records.len() as u64;
    if r.offset == p.index && r.size == 16 {
        // the game has the table of pieces and is about to read the index: now the longer table
        swap_tables();
        return Some(p.head.as_ptr() as usize);
    }
    if r.offset == records && r.size as usize == p.records.len() {
        return Some(p.records.as_ptr() as usize);
    }
    if r.offset == keys && r.size as usize == p.keys.len() {
        p.served.store(unsafe { GetTickCount64() }, Release);
        return Some(p.keys.as_ptr() as usize);
    }
    if r.offset < p.file {
        return None;
    }
    let at = r.offset - p.file;
    if r.options & PACKED != 0 || r.source_size != r.size {
        STRANGE.fetch_add(1, Relaxed);
        return None;
    }
    if at + r.size as u64 <= p.gap {
        return Some(NOTHING.as_ptr() as usize);
    }
    if at < p.gap || at - p.gap + r.size as u64 > p.len {
        STRANGE.fetch_add(1, Relaxed);
        return None;
    }
    p.reads.fetch_add(1, Relaxed);
    if WATCH.load(Relaxed) {
        if let Ok(mut l) = SEEN.lock() {
            l.push(format!("{} {} {} {} {:x} {:x} {:x}\n", unsafe { GetTickCount64() }, p.path.as_bytes()[p.path.len() - 8] - b'0', at - p.gap, r.size, r.destination, r.page, r.options));
        }
    }
    Some(p.data + (at - p.gap) as usize)
}

/// The game's record of an open pool: its file object, +8 virtual size, +0x20 table of pieces, +0x28 their number. It lies somewhere in the heap.
fn swap_tables() -> usize {
    let _one = SWAP.lock();
    let Some(pools) = POOLS.get() else { return 0 };
    let mut want: Vec<&Pool> = pools.iter().filter(|p| !p.swapped.load(Relaxed) && p.opened.load(Acquire) != 0).collect();
    let mut buf = vec![0u8; 1 << 20];
    let (mut at, mine) = (0x1_0000, buf.as_ptr() as usize);
    while let (false, Some(m)) = (want.is_empty(), query(at)) {
        at = m.base + m.size;
        // private memory that can be written, not guarded, not the graphics card's
        if m.state != MEM_COMMIT || m.kind != 0x2_0000 || m.protect != 4 || (m.base..at).contains(&mine) && m.size <= buf.len() + 0x2000 {
            continue;
        }
        let mut from = m.base;
        while from < at && !want.is_empty() {
            let mut n = buf.len().min(at - from);
            if unsafe { ReadProcessMemory(-1, from, buf.as_mut_ptr(), n, &mut n) } != 0 {
                for i in (0..n.saturating_sub(47)).step_by(8) {
                    let v = usize::from_le_bytes(buf[i..i + 8].try_into().unwrap());
                    if v > 0x1_0000 {
                        want.retain(|p| !(v == p.opened.load(Relaxed) && swap_one(p, from + i).is_some()));
                    }
                }
            }
            from += buf.len();
        }
    }
    want.len()
}
fn swap_one(p: &Pool, record: usize) -> Option<()> {
    let table = ptr(record + 0x20)?;
    let n = p.stock_chunks as usize;
    if get::<u32>(record + 0x28)? != p.stock_chunks || !readable(table, 8 * n) || !writable(record, 0x30) {
        return None;
    }
    for (k, v) in [0, 1, n / 2, n - 1].into_iter().zip(p.check) {
        if get::<u64>(table + 8 * k)? != v {
            return None;
        }
    }
    unsafe {
        // the new table first, then the longer number: a reader in between sees the old number of the same pieces
        (*((record + 0x20) as *const AtomicUsize)).store(p.chunks.as_ptr() as usize, SeqCst);
        ((record + 0x28) as *mut u32).write_volatile(p.chunks.len() as u32);
        if get::<u64>(record + 8)? == p.virt {
            ((record + 8) as *mut u64).write_volatile(p.new_virt);
        }
    }
    p.swapped.store(true, Release);
    Some(())
}

unsafe fn put(place: usize, new: usize) -> bool {
    let mut old = 0;
    if VirtualProtect(place, 8, 4, &mut old) == 0 {
        return false;
    }
    (*(place as *const AtomicUsize)).store(new, SeqCst);
    VirtualProtect(place, 8, old, &mut old);
    true
}
unsafe fn hook(base: usize) -> Option<()> {
    let make: extern "system" fn(*const [u32; 4], *mut usize) -> i32 = std::mem::transmute(ptr(base + GET_FACTORY)?);
    let mut factory = 0;
    if !readable(make as usize, 1) || make(&FACTORY_ID, &mut factory) < 0 {
        return None;
    }
    let methods = ptr(factory)?;
    let name = b"vc2vi\0";
    let wish = [0u64, 16, name.as_ptr() as u64, 1]; // files, 16 places, normal priority
    let new: extern "system" fn(usize, *const u64, usize, *mut usize) -> i32 = std::mem::transmute(ptr(methods + 8 * CREATE_QUEUE)?);
    let mut queue = 0;
    if new(factory, wish.as_ptr(), 0, &mut queue) < 0 {
        return None;
    }
    let works = ptr(queue)?;
    ENQUEUE_ON.store(ptr(works + 8 * ENQUEUE)?, Release);
    OPEN_ON.store(ptr(methods + 8 * OPEN_FILE)?, Release);
    (put(methods + 8 * OPEN_FILE, open_file as *const () as usize) && put(works + 8 * ENQUEUE, enqueue as *const () as usize)).then_some(())
}

/// For the log: the game's own table of a pool (image + 0x929CF20, by pool; +0 a record of 8 bytes per texture: pages u32, pool u8, state u8, place number u16; +0x20 their number),
/// how many of ours are in it, how many are in use and what state they are in.
fn own_view(base: usize, p: &Pool) -> Option<String> {
    let n = get::<u32>(base + 0x929_CF18)?;
    let first = u64::from_le_bytes(p.keys[p.keys.len() - 8..].try_into().ok()?);
    for i in 0..n.min(256) as usize {
        let t = ptr(base + 0x929_CF20 + 8 * i)?;
        let count = get::<u32>(t + 0x20)? as usize;
        let keys = ptr(t + 0x10)?;
        if count == 0 || get::<u64>(keys + 8 * (count - 1)) != Some(first) {
            continue;
        }
        let stock = count - (p.new_count as usize).min(count);
        let list = ptr(t)?;
        if !readable(list, 8 * count) {
            return None;
        }
        // asked once for the whole list: a question to Windows per texture took minutes
        let list = unsafe { std::slice::from_raw_parts(list as *const u64, count) };
        let (mut used, mut states, mut example) = (0, [0u32; 256], String::new());
        for k in stock..count {
            let v = list[k];
            states[(v >> 40 & 255) as usize] += 1;
            if v >> 48 != 0 {
                used += 1;
                if example.is_empty() {
                    example = format!("{k}: {v:016x}");
                }
            }
        }
        let stock_used = list[..stock].iter().filter(|v| **v >> 48 != 0).count();
        let states = states.iter().enumerate().filter(|x| *x.1 > 0).map(|(s, n)| format!("{s:x}x{n}")).collect::<Vec<_>>().join(" ");
        return Some(format!("pool {i}: {count} textures, ours in use {used} (states {states}; {example}), stock in use {stock_used}"));
    }
    Some(format!("not among the game's {n} pools"))
}

pub fn start(base: usize, dir: PathBuf) {
    let Ok(folder) = std::fs::read_to_string(dir.join("vc2vi_pool.txt")) else { return };
    match load(std::path::Path::new(folder.trim())) {
        Ok(l) => {
            log(&dir, &format!("textures: {} in the pools, {} MB of ours", l.iter().map(|p| p.count).sum::<u32>(), l.iter().map(|p| p.len).sum::<u64>() / 1_000_000));
            let _ = POOLS.set(l);
        }
        Err(e) => return log(&dir, &format!("textures left out: {e}")),
    }
    for t in 0.. {
        if unsafe { hook(base) }.is_some() {
            break;
        }
        if t > 6000 {
            return log(&dir, "textures left out: DirectStorage was not found");
        }
        std::thread::sleep(std::time::Duration::from_millis(20));
    }
    log(&dir, "textures: watching DirectStorage");
    let (mut said, mut tries, mut round) = (String::new(), 0, 0);
    loop {
        round += 1;
        WATCH.store(dir.join("vc2vi_debug.txt").exists(), Relaxed);
        let seen = SEEN.lock().map(|mut l| std::mem::take(&mut *l)).unwrap_or_default();
        if !seen.is_empty() {
            use std::io::Write;
            if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(dir.join("vc2vi_reads.log")) {
                let _ = f.write_all(seen.concat().as_bytes());
            }
        }
        if dir.join("vc2vi_debug.txt").exists() && round % 15 == 0 {
            for p in POOLS.get().unwrap() {
                log(&dir, &format!("textures: {} asked {} times, new data {}; {}", p.path, p.asked.load(Relaxed), p.reads.load(Relaxed), own_view(base, p).unwrap_or_default()));
            }
        }
        std::thread::sleep(std::time::Duration::from_secs(2));
        let l = POOLS.get().unwrap();
        if tries < 30 && l.iter().any(|p| !p.swapped.load(Relaxed) && p.served.load(Relaxed) != 0) {
            tries += 1;
            swap_tables();
        }
        let now = l.iter().map(|p| format!("{}{}", if p.served.load(Relaxed) != 0 { "index " } else { "" }, if p.swapped.load(Relaxed) { "table" } else { "-" })).collect::<Vec<_>>().join(", ");
        let reads: u64 = l.iter().map(|p| p.reads.load(Relaxed)).sum();
        let now = format!("textures: {now}; {}, strange {}", if reads > 0 { "read" } else { "not read yet" }, STRANGE.load(Relaxed));
        if now != said {
            log(&dir, &format!("{now} ({reads} reads)"));
            said = now;
        }
    }
}
