//! San Andreas' names of places, by the game's own means: labels of the pause map and script areas with a name for the plate above the minimap
//! (docs/PAUSE-MAP.md and NAME-PLATE.md). vdlc_names.txt: `label far|town|area|spot x y z name`, `area x y z radius name`. The game's own names are left out.
use super::*;
const LABEL_ROOT: usize = 0x745_72D0; // +0x199D0 -> +0x20 -> settings of the map; +0x88 labels, +0x90 count, +0x92 capacity
const LABEL: usize = 0x40; // +0 two pointers to the resolved style, +0x10 text key, +0x14 style, +0x20 position (x y z x)
const TEXT_COUNT: usize = 0xAB4_449C; // loaded text groups: count, then at +4 the list of ids (u32 serial, u32 slot)
const TEXT_IDS: usize = 0xAB4_44A0;
const TEXT_GROUPS: usize = 0xAB4_4480; // slot -> group (+4 number of files, +8 files: u32 ?, u32 file)
const TEXT_POOL: usize = 0xAB4_4380; // +8 first file, +0x38 items, +0x40 item size, +0x44 item count, +0x60 used bits
const PROBE: u32 = 0xC688_1960; // text key of a stock map label: marks the tables that hold map names
const GROUP: usize = 0x110; // 16 control bytes, 16 x (u32 key, u32 0, pointer to the record {vtable, words})

struct Name { style: u32, at: [f32; 3], key: u32, record: usize, words: usize, label: bool }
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
    preset: u32,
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

/// An icon of the map: the game's safehouse style, the only one that draws everywhere, with another picture
struct Icon { sprite: u32, at: [f32; 3], key: u32 }
struct Places { icons: Vec<Icon>, names: Vec<Name>, areas: Vec<&'static mut Area> }
static PLACES: std::sync::Mutex<Option<Places>> = std::sync::Mutex::new(None);
static MINE: AtomicUsize = AtomicUsize::new(0); // our list of labels
static KEYS: std::sync::OnceLock<Vec<u32>> = std::sync::OnceLock::new();
pub fn ours(key: u32) -> bool { KEYS.get().is_some_and(|k| k.contains(&key)) }
fn load(base: usize) -> Places {
    let mut icons = Vec::new();
    let (mut names, mut areas): (Vec<Name>, Vec<&'static mut Area>) = (Vec::new(), Vec::new());
    for line in std::fs::read_to_string(here().join("vdlc_names.txt")).unwrap_or_default().lines() {
        let f: Vec<&str> = line.split_whitespace().collect();
        if f.len() < 6 { continue; }
        let label = f[0] == "label";
        let style = if !label { 0 } else { match f[1] { "far" => 0x9A93_03E1, "town" => 0x0E44_F290, "area" => 0x345F_7FDE, _ => 0x04B0_B62D } };
        let v: Vec<f32> = f[if label || f[0] == "icon" { 2..5 } else { 1..5 }].iter().filter_map(|x| x.parse().ok()).collect();
        if v.len() < 3 { continue; }
        let words = f[5..].join(" ");
        let key = joaat(&format!("vdlc_name_{words}"));
        let icon = f[0] == "icon";
        if icon { let Ok(sprite) = u32::from_str_radix(f[1], 16) else { continue }; icons.push(Icon { sprite, at: [v[0], v[1], v[2]], key }); }
        match names.iter_mut().find(|n| n.key == key) {
            Some(n) => if label { n.label = true; n.style = style; n.at = [v[0], v[1], v[2]]; },
            None => { let w = Box::leak(format!("{words}\0").into_bytes().into_boxed_slice()).as_ptr() as usize; names.push(Name { style, at: [v[0], v[1], v[2]], key, record: 0, words: w, label }); }
        }
        if f[0] == "area" && v.len() == 4 {
            let a = Box::leak(Box::new(Area { _pad: 0, shape: 0, centre: [v[0], v[1], v[2], 0.0], radius: v[3], _pad2: [0; 3], kind: [0, 0, 0, 0, 0, 0, SPHERE, 0],
                part: [(base + NAME_PART) as u64, key as u64, 0, 0, DISTRICT as u64, 0], parts: 0, id: joaat(&format!("vdlc_area_{}", areas.len())), preset: key }));
            a.shape = a.kind.as_ptr() as usize;
            a.parts = a.part.as_ptr() as usize;
            areas.push(a);
        }
    }
    let _ = KEYS.set(names.iter().map(|n| n.key).collect());
    log(&format!("{} names of places read, {} areas", names.len(), areas.len()));
    Places { icons, names, areas }
}
/// The words and the areas; in a script of the game, twice a second
pub unsafe fn places() {
    let base = BASE.load(Relaxed);
    let Ok(mut l) = PLACES.try_lock() else { return };
    let p = l.get_or_insert_with(|| load(base));
    let Some(n) = apply_texts(base, &mut p.names) else { return };
    if n > 0 { log(&format!("{n} words added to the game's texts")); }
    let find: extern "system" fn(u32) -> usize = std::mem::transmute(base + AREA_FIND);
    let mut made = 0;
    for a in p.areas.iter() {
        if find(a.id) != 0 || !add_preset_of(base, a.preset, &a.parts as *const usize as usize, 1) { continue; }
        if native(AREA_CREATE, &[a.id as u64, &a.shape as *const usize as u64])[0] as u32 == a.id && native(AREA_PRESET, &[a.id as u64, a.preset as u64])[0] & 1 == 1 { made += 1; }
        if made == 40 { break; } // the rest next time
    }
    if made > 0 { log(&format!("{made} areas with a name made")); }
    static ICONS: AtomicU64 = AtomicU64::new(0); // for which session (PLAYER) they were made. No question to the game: DOES_BLIP_EXIST needs a script
    let session = PLAYER.load(Relaxed);
    if made == 0 && !p.icons.is_empty() && session != 0 && ICONS.swap(session, Relaxed) != session {
        let mut n = 0;
        for i in &p.icons {
            let v = vector(i.at[0], i.at[1], i.at[2]);
            // 0x29E9930 (result, style, place) makes the icon; the native then enters it as the calling script's own (0xD3B910), and we are no script
            let make: extern "system" fn(*mut u64, *const u32, *const u64) -> usize = std::mem::transmute(BASE.load(Relaxed) + 0x29E_9930);
            let (mut out, style, at) = (Cells([0; 16]), 0xFA79_D23Fu32, Cells([v[0], v[1], 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]));
            make(out.0.as_mut_ptr(), &style, at.0.as_ptr());
            let id = out.0[2] as u32 as u64;
            if n == 0 { log(&format!("first icon: {id:x}")); }
            if id == 0 || id == u32::MAX as u64 { continue; }
            native(0x44C_29C0, &[id, i.sprite as u64, 0]);
            native(0x44B_C690, &[id, i.key as u64]);
            n += 1;
        }
        log(&format!("{n} icons of {} put on the map", p.icons.len()));
    }
}
/// The labels of the pause map: only ours. The game builds its list anew, so look often
pub unsafe fn labels() {
    let Some(at) = ptr(BASE.load(Relaxed) + LABEL_ROOT).and_then(|p| ptr(p + 0x1_99D0)).and_then(|p| ptr(p + 0x20)).map(|p| p + 0x88) else { return };
    let (Some(list), Some(count)) = (ptr(at), get::<u16>(at + 8)) else { return };
    if count == 0 || count > 4096 || list == MINE.load(Relaxed) || !writable(at, 12) { return; }
    let stock: Vec<[u64; LABEL / 8]> = (0..count as usize).filter_map(|k| get(list + k * LABEL)).collect();
    let mut all: Vec<[u64; LABEL / 8]> = Vec::new();
    if let Ok(l) = PLACES.try_lock() { if let Some(p) = l.as_ref() { for n in p.names.iter().filter(|n| n.label && n.record != 0) {
        let Some(mut l) = stock.iter().find(|l| (l[2] >> 32) as u32 == n.style && l[0] != 0 && l[1] != 0).copied() else { continue };
        l[2] = n.key as u64 | (n.style as u64) << 32;
        let [x, y, z] = n.at.map(|v| v.to_bits() as u64);
        l[4] = x | y << 32;
        l[5] = z | x << 32;
        all.push(l);
    } } }
    let total = all.len() as u16;
    if total == 0 { *((at + 8) as *mut u16) = 0; log(&format!("{count} names of the pause map left out, none of ours yet")); return; }
    let new = Box::leak(all.into_boxed_slice()).as_ptr() as usize;
    *((at + 8) as *mut u16) = 0; // first none, so that neither list is read too far
    (at as *mut usize).write_volatile(new);
    *((at + 10) as *mut u16) = total;
    *((at + 8) as *mut u16) = total;
    MINE.store(new, Relaxed);
    log(&format!("{count} names of the pause map left out, {total} of ours put there"));
}

/// The grid of the pause map looks its files up once, by name, before our pack is open (0x168BD30). So ask again for each cell without a file, in the game's own way:
/// 0x4F66800 (2, name) -> key, second function of the cell (cell, key). True when it is done
pub unsafe fn tiles() -> bool {
    let base = BASE.load(Relaxed);
    let Some(manager) = ptr(base + 0x745_72B0) else { return false };
    let key_of: extern "system" fn(u32, *const u8) -> u64 = std::mem::transmute(base + 0x4F6_6800);
    let (mut found, mut asked, mut layers) = (0, 0, 0);
    for o in (0..0x1000).step_by(8) {
        let at = manager + o;
        if get::<[u16; 2]>(at + 8) != Some([504, 504]) { continue; }
        let (Some(cells), Some(name)) = (ptr(at), ptr(at + 0x20).and_then(|s| ptr(s + 8))) else { continue };
        let name = cstr(name);
        if !["3d01_terrain_std", "3d01_routes_std", "3d01_buildings_std"].contains(&name.as_str()) { continue; }
        layers += 1;
        for k in 0..504 {
            let Some(cell) = ptr(cells + 8 * k) else { continue };
            let (row, column) = (get::<u16>(cell + 0x28).unwrap_or(99) as i32, get::<u16>(cell + 0x2A).unwrap_or(99) as i32);
            if row * 21 + column != k as i32 || get::<u32>(cell + 0x20).map_or(true, |f| f & 0x3F_FFFF != 0x3F_FFFF) { continue; }
            let (y, x) = (12 - row, column - 14);
            let side = |v: i32, plus: char, minus: char| if v >= 0 { format!("{plus}{:02}", v + 1) } else { format!("{minus}{:02}", -v) };
            let words = format!("minimap_{}{}_{name}\0", side(y, 'n', 's'), side(x, 'e', 'w'));
            let Some(set) = ptr(cell).and_then(|t| ptr(t + 8)) else { continue };
            let set: extern "system" fn(usize, u64) -> usize = std::mem::transmute(set);
            set(cell, key_of(2, words.as_ptr()));
            asked += 1;
            if get::<u32>(cell + 0x20).is_some_and(|f| f & 0x3F_FFFF != 0x3F_FFFF) { found += 1; }
        }
    }
    if layers > 0 { log(&format!("pause map: {found} of {asked} empty cells have a file now")); }
    layers > 0
}

/// Our words under a key, in every table of map names that is loaded. A key once added stays: the same words are not added twice.
pub fn say(base: usize, key: u32, words: &str) -> bool {
    let w = Box::leak(format!("{words}\0").into_bytes().into_boxed_slice()).as_ptr() as usize;
    let mut n = [Name { style: 0, at: [0.0; 3], key, record: 0, words: w, label: false }];
    apply_texts(base, &mut n).is_some()
}
/// For study: the game's own texts that hold `part`
pub fn find_words(base: usize, part: &str) {
    let mut n = 0;
    for (groups, count) in text_tables(base).unwrap_or_default() {
        for g in 0..count as usize {
            let at = groups + g * GROUP;
            let Some(ctrl) = get::<[u8; 16]>(at) else { break };
            for i in (0..16).filter(|i| ctrl[*i] < 0x80) {
                let slot = at + 16 + 16 * i;
                let Some(w) = ptr(slot + 8).and_then(|r| ptr(r + 8)) else { continue };
                let t: Vec<u8> = (0..400).map_while(|k| get::<u8>(w + k).filter(|c| *c != 0)).collect();
                let t = String::from_utf8_lossy(&t);
                if t.contains(part) { n += 1; if n < 60 { log(&format!("  text {:08x}: {t}", get::<u32>(slot).unwrap_or(0))); } }
            }
        }
    }
    log(&format!("{n} texts with '{part}'"));
}
