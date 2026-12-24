//! GTA V's textures in GTA VI's own texture pools (tools/make_pool.py), so that a tile only names a texture and the game loads
//! its sharp levels close by. No game file is changed: the pools are read through DirectStorage, and here a request for the index
//! of a pool gets the longer index, one behind the end of the file is led to our own file, opened with the
//! game's DirectStorage, so that ours are read as the game's are: many at once and without holding up the others. (A file mapped into memory did
//! that badly: on a hard disk every page was a wait of 17 ms in the middle of the queue, and streets stayed without a picture for a minute.)
//! The first level of every texture (k.low, tools/make_low.py) is kept in memory, so that nothing is ever quite without a picture.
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
    name: Vec<u16>,                                       // full path of k.bin
    own: AtomicUsize,                                     // k.bin as a file of the game's DirectStorage
    low: (std::collections::HashMap<u64, (u32, u32)>, Vec<u8>), // place in k.bin -> place and size in the data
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
static LOW: AtomicU64 = AtomicU64::new(0); // reads answered from the first levels in memory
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
        let mut low = (std::collections::HashMap::new(), Vec::new());
        if let Ok(b) = std::fs::read(folder.join(format!("{k}.low"))) {
            let n = b.get(4..8).map_or(0, |c| u32::from_le_bytes(c.try_into().unwrap()) as usize);
            let data = 8 + 16 * n;
            if b.get(..4) == Some(b"VCL1") && b.len() >= data {
                let rows = b[8..data].chunks_exact(16).map(|r| (u64::from_le_bytes(r[..8].try_into().unwrap()), u32::from_le_bytes(r[8..12].try_into().unwrap()), u32::from_le_bytes(r[12..].try_into().unwrap())));
                low.0 = rows.filter(|r| data + r.1 as usize + r.2 as usize <= b.len()).map(|r| (r.0, (data as u32 + r.1, r.2))).collect();
                low.1 = b;
            }
        }
        let name = folder.join(format!("{k}.bin")).to_string_lossy().replace('/', "\\").encode_utf16().chain([0]).collect();
        out.push(Pool {
            name, own: AtomicUsize::new(0), low,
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
            let mut own = 0;
            if q.own.load(Acquire) == 0 && way_on(factory, q.name.as_ptr(), id, &mut own) >= 0 {
                q.own.store(own, Release);
            }
            q.opened.store(unsafe { *out }, Release);
        }
    }
    r
}

extern "system" fn enqueue(queue: usize, r: *const Request) {
    let way_on: Enqueue = unsafe { std::mem::transmute(ENQUEUE_ON.load(Acquire)) };
    let mut mine = unsafe { *r };
    match answer(&mine) {
        Some(Answer::Memory(bytes)) => {
            mine.options = mine.options & !PACKED | FROM_MEMORY;
            (mine.source, mine.offset, mine.source_size, mine.middle) = (bytes, 0, mine.size, 0);
            way_on(queue, &mine);
        }
        Some(Answer::File(file, at)) => {
            (mine.source, mine.offset) = (file, at);
            way_on(queue, &mine);
        }
        None => way_on(queue, r),
    }
}

/// Our bytes for a request, if it is one for the index or the new data of a pool.
enum Answer {
    Memory(usize),
    File(usize, u64),
}
fn answer(r: &Request) -> Option<Answer> {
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
        return Some(Answer::Memory(p.head.as_ptr() as usize));
    }
    if r.offset == records && r.size as usize == p.records.len() {
        return Some(Answer::Memory(p.records.as_ptr() as usize));
    }
    if r.offset == keys && r.size as usize == p.keys.len() {
        p.served.store(unsafe { GetTickCount64() }, Release);
        return Some(Answer::Memory(p.keys.as_ptr() as usize));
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
        return Some(Answer::Memory(NOTHING.as_ptr() as usize));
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
    let at = at - p.gap;
    if let Some(l) = p.low.0.get(&at).filter(|l| r.size <= l.1) {
        LOW.fetch_add(1, Relaxed);
        return Some(Answer::Memory(p.low.1.as_ptr() as usize + l.0 as usize));
    }
    match p.own.load(Acquire) {
        0 => Some(Answer::Memory(p.data + at as usize)),
        file => Some(Answer::File(file, at)),
    }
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
            log(&dir, &format!("textures: {} in the pools, {} MB of ours, {} first levels in memory ({} MB)", l.iter().map(|p| p.count).sum::<u32>(), l.iter().map(|p| p.len).sum::<u64>() / 1_000_000, l.iter().map(|p| p.low.0.len()).sum::<usize>(), l.iter().map(|p| p.low.1.len()).sum::<usize>() >> 20));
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
        if dir.join("vc2vi_debug.txt").exists() && round % 5 == 0 {
            write_items(base, &dir);
            write_materials(&dir);
            write_wishes(&dir);
            write_records(&dir);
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
            let own = POOLS.get().map_or(0, |l| l.iter().filter(|p| p.own.load(Relaxed) != 0).count());
            log(&dir, &format!("{now} ({reads} reads, {} of them first levels; {own} of our files open)", LOW.load(Relaxed)));
            said = now;
        }
    }
}

// ---- Debugging: who asks for textures ----
// 0x2EAEB0 (handle, {keys, count}, wish 0-3, .., byte) makes an item of the game's texture manager. With vc2vi_debug.txt: vc2vi_items.log lists the callers
// (three levels), how many textures an item has and how many of the items hold textures of ours.
extern "system" {
    fn RtlCaptureStackBackTrace(skip: u32, count: u32, out: *mut usize, hash: *mut u32) -> u16;
}
pub const ITEM: (usize, &[u8]) = (0x2E_AEB0, &[0x41, 0x56, 0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xEC, 0x30]);
pub static ITEM_ON: AtomicUsize = AtomicUsize::new(0);
static OURS: OnceLock<std::collections::HashSet<u64>> = OnceLock::new();
type Who = ([usize; 3], u32, u8);
static WHO: Mutex<Option<std::collections::HashMap<Who, (u32, u32)>>> = Mutex::new(None);
pub unsafe extern "system" fn item(out: usize, list: *const (usize, u32), wish: usize, d: usize, e: usize) -> usize {
    let go: extern "system" fn(usize, *const (usize, u32), usize, usize, usize) -> usize = std::mem::transmute(ITEM_ON.load(Relaxed));
    let (keys, n) = *list;
    let mut from = [0usize; 3];
    RtlCaptureStackBackTrace(1, 3, from.as_mut_ptr(), std::ptr::null_mut());
    let ours = n > 0 && keys != 0 && OURS.get().is_some_and(|o| (0..n as usize).any(|k| o.contains(&*((keys + 8 * k) as *const u64))));
    if let Ok(mut w) = WHO.lock() {
        let v = w.get_or_insert_with(Default::default).entry((from, n.min(9), wish as u8)).or_default();
        *v = (v.0 + 1, v.1 + ours as u32);
    }
    go(out, list, wish, d, e)
}
fn write_items(base: usize, dir: &std::path::Path) {
    OURS.get_or_init(|| {
        let place = |p: &Pool, k: usize| (u32::from_le_bytes(p.records[16 * k + 8..16 * k + 12].try_into().unwrap()) & 0x1F_FFFF) as u64 * 4096;
        POOLS.get().map_or(Default::default(), |l| l.iter().flat_map(|p| (0..p.count as usize).filter(|k| place(p, *k) >= p.virt + p.gap).map(|k| u64::from_le_bytes(p.keys[8 * k..8 * k + 8].try_into().unwrap()))).collect())
    });
    let mut l: Vec<(Who, (u32, u32))> = WHO.lock().ok().and_then(|w| w.as_ref().map(|w| w.iter().map(|x| (*x.0, *x.1)).collect())).unwrap_or_default();
    l.sort_by_key(|x| std::cmp::Reverse(x.1 .0));
    let text: String = l.iter().map(|(w, n)| format!("{:x} < {:x} < {:x}  textures {} wish {}: {} items, {} with ours\n", w.0[0].wrapping_sub(base), w.0[1].wrapping_sub(base), w.0[2].wrapping_sub(base), w.1, w.2, n.0, n.1)).collect();
    let _ = std::fs::write(dir.join("vc2vi_items.log"), text);
}

// 0x52F42A0 ({u32, u32 count, u64 models}) puts the materials of models that were just loaded into the table at 0x7129080, by material key; a key that is there already is left as it is.
// With vc2vi_debug.txt: vc2vi_materials.log has a line per key and set of textures: how often it went in, how often its key was taken, how often the model was passed over.
pub const NEW: (usize, &[u8]) = (0x52F_42A0, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53]);
pub static NEW_ON: AtomicUsize = AtomicUsize::new(0);
static MATS: Mutex<Option<std::collections::HashMap<(u64, Vec<u64>), [u32; 4]>>> = Mutex::new(None);
pub unsafe extern "system" fn fresh(list: *const u32) -> usize {
    let go: extern "system" fn(*const u32) -> usize = std::mem::transmute(NEW_ON.load(Relaxed));
    let n = *list.add(1) as usize;
    let models: Vec<usize> = (0..n).map(|k| *(*(list.add(2) as *const *const usize)).add(k)).filter(|m| *m != 0).collect();
    let mats = |f: &mut dyn FnMut(usize, usize)| {
        for m in &models {
            let (count, at) = (*((m + 0x1C) as *const u32) as usize, *((m + 0x20) as *const usize));
            (0..count).for_each(|k| f(*m, at + 0x40 * k));
        }
    };
    let mut before = Vec::new();
    mats(&mut |_, x| before.push(*((x + 0x3D) as *const u8)));
    let back = go(list);
    if let Ok(mut w) = MATS.lock() {
        let w = w.get_or_insert_with(Default::default);
        let mut k = 0;
        mats(&mut |m, x| {
            let (t, keys) = (*((x + 4) as *const u32) as usize, *((x + 8) as *const usize));
            let names = if keys == 0 { vec![] } else { (0..t.min(16)).map(|i| *((keys + 8 * i) as *const u64)).collect() };
            let v = w.entry((*((x + 0x30) as *const u64), names)).or_default();
            let after = *((x + 0x3D) as *const u8);
            v[if before[k] == 1 { 3 } else if after == 1 { 0 } else if *((m + 0x70) as *const u32) & 0x1FFFF == 0x1FFFF { 2 } else { 1 }] += 1;
            k += 1;
        });
    }
    back
}
fn write_materials(dir: &std::path::Path) {
    let text: String = MATS.lock().ok().and_then(|w| w.as_ref().map(|w| w.iter().map(|((k, t), v)| format!("{k:x} in {} taken {} passed {} before {} textures {}\n", v[0], v[1], v[2], v[3], t.iter().map(|x| format!("{x:x}")).collect::<Vec<_>>().join(" "))).collect())).unwrap_or_default();
    let _ = std::fs::write(dir.join("vc2vi_materials.log"), text);
}

// 0x254250 works out the wish of one material of a map entity: (owner, view, material key, texture keys, their number, the entity's box {least, most} in its own space, density, texels, camera in that space, scale).
// 0x4FCAD50: limit = density * [view+0xC30] / (texels / 4), and 4 and 16 times that; 0x4F50520: squared distance to the box * scale against the three. Never above view+0x4C.
// With vc2vi_debug.txt: vc2vi_wishes.log has a line per material and view for what the last five seconds saw.
pub const WISH: (usize, &[u8]) = (0x25_4250, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53]);
pub static WISH_ON: AtomicUsize = AtomicUsize::new(0);
type Wish = extern "system" fn(usize, usize, u64, *const u64, usize, *const [f32; 8], f32, u32, *const [f32; 4], f32) -> usize;
struct Seen {
    calls: u32,
    nearest: f32,
    eye: [f32; 3],
    bounds: [f32; 8],
    density: f32,
    texels: u32,
    scale: f32,
    view: (u8, f32, f32),
    back: usize,
}
static SEEN_BY: Mutex<Option<std::collections::HashMap<(u64, u64, usize, usize), Seen>>> = Mutex::new(None);
#[allow(clippy::too_many_arguments)]
pub unsafe extern "system" fn wish(owner: usize, view: usize, key: u64, names: *const u64, n: usize, bounds: *const [f32; 8], density: f32, texels: u32, eye: *const [f32; 4], scale: f32) -> usize {
    let go: Wish = std::mem::transmute(WISH_ON.load(Relaxed));
    let back = go(owner, view, key, names, n, bounds, density, texels, eye, scale);
    if key != 0 && n as u32 > 0 && !names.is_null() {
        let (b, e) = (*bounds, *eye);
        let away = (0..3).map(|k| (((b[k] + b[k + 4]) / 2.0 - e[k]).abs() - (b[k + 4] - b[k]) / 2.0).max(0.0).powi(2)).sum::<f32>().sqrt();
        let seen = Seen { calls: 0, nearest: away, eye: [e[0], e[1], e[2]], bounds: b, density, texels, scale, view: (*((view + 0x4C) as *const u8), *((view + 0xC30) as *const f32), *((view + 0xC38) as *const f32)), back: back & 0xFFFF };
        if let Ok(mut w) = SEEN_BY.lock() {
            let v = w.get_or_insert_with(Default::default).entry((key, *names, view, owner)).or_insert(seen);
            v.calls += 1;
            v.nearest = v.nearest.min(away);
            v.back = back & 0xFFFF;
        }
    }
    back
}
fn write_wishes(dir: &std::path::Path) {
    let text: String = SEEN_BY.lock().ok().and_then(|mut w| w.as_mut().map(|w| w.drain().map(|((key, name, view, owner), v)| {
        let b = v.bounds;
        format!("{name:x} material {key:x} owner {owner:x} view {view:x} cap {} factor {} {} calls {} back {:x} nearest {:.1} density {:e} texels {} scale {} eye {:.1} {:.1} {:.1} box {:.1} {:.1} {:.1} .. {:.1} {:.1} {:.1}\n", v.view.0, v.view.1, v.view.2, v.calls, v.back, v.nearest, v.density, v.texels, v.scale, v.eye[0], v.eye[1], v.eye[2], b[0], b[1], b[2], b[4], b[5], b[6])
    }).collect())).unwrap_or_default();
    let _ = std::fs::write(dir.join("vc2vi_wishes.log"), text);
}

// 0x62B9E0 (record, view, flags) takes one record of the view: +0x70 handle of the entity, +0x76 kind, +0x77 sort, +0x1C number of materials.
// With vc2vi_debug.txt: vc2vi_records.log has a line per model box, kind and sort for what the last five seconds saw.
pub const RECORD: (usize, &[u8]) = (0x62_B9E0, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x56, 0x57, 0x55, 0x53]);
pub static RECORD_ON: AtomicUsize = AtomicUsize::new(0);
static GAME: AtomicUsize = AtomicUsize::new(0);
pub fn game_at(base: usize) {
    GAME.store(base, Relaxed);
}
type Came = ([u32; 4], u8, u8, u32);
static RECORDS: Mutex<Option<std::collections::HashMap<Came, [u32; 4]>>> = Mutex::new(None);
pub unsafe extern "system" fn record(rec: usize, view: usize, flags: usize) -> usize {
    let go: extern "system" fn(usize, usize, usize) -> usize = std::mem::transmute(RECORD_ON.load(Relaxed));
    let had = *((rec + 0x1C) as *const u32);
    let back = go(rec, view, flags);
    let handle = *((rec + 0x70) as *const u32) as usize;
    let pool = *((GAME.load(Relaxed) + 0xABB_E7C0 + 8 * (handle >> 17 & 31)) as *const usize);
    let mut ball = [0u32; 4];
    if handle & 0x1FFFF != 0x1FFFF && pool != 0 {
        let entity = *(pool as *const usize) + *((pool + 8) as *const u32) as usize * (handle & 0x1FFFF);
        let kind = *((entity + 0x28) as *const usize); // what it is made of; +8 the drawable, whose ball stands at +0x20
        let thing = if kind > 0xFFFF { *((kind + 8) as *const usize) } else { 0 };
        if thing > 0xFFFF {
            ball = *((thing + 0x20) as *const [u32; 4]);
        }
    }
    if let Ok(mut w) = RECORDS.lock() {
        let v = w.get_or_insert_with(Default::default).entry((ball, *((rec + 0x76) as *const u8), *((rec + 0x77) as *const u8), flags as u32)).or_default();
        *v = [v[0] + 1, v[1] + (had != 0) as u32, *((rec + 0x1C) as *const u32), v[3] + (back as u8 != 0) as u32];
    }
    back
}
fn write_records(dir: &std::path::Path) {
    let text: String = RECORDS.lock().ok().and_then(|mut w| w.as_mut().map(|w| w.drain().map(|((b, kind, sort, flags), v)| {
        let f = b.map(f32::from_bits);
        format!("ball {:.3} {:.3} {:.3} {:.3} kind {kind} sort {sort} flags {flags:x} calls {} had {} materials {} yes {}\n", f[0], f[1], f[2], f[3], v[0], v[1], v[2], v[3])
    }).collect())).unwrap_or_default();
    let _ = std::fs::write(dir.join("vc2vi_records.log"), text);
}
