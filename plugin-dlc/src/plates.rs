//! Number plates by region (docs/PLATES.md). A plate is a part of a car in GTA VI, as at the workshop: slot A239AC32. A car that appears gets one here, drawn by lot with the shares of the place
//! where the player is; one that is there already keeps its own.
use super::*;
const ADD: usize = 0x4A7_E390; // (vehicle, part): puts a part on; the one in its slot goes
const IN_SLOT: usize = 0x4A8_4490; // _GET_MOD_ITEMS_IN_SLOT_ON_VEHICLE (vehicle, slot, list)
const SLOT: u64 = 0xA239_AC32;
const NEAR: usize = 0x4BC_B6A0; // the vehicles round somebody
pub unsafe fn cars(me: [u64; 16]) -> Vec<[u64; 2]> {
    let list = room() + 0x5000;
    std::ptr::write_bytes(list as *mut u8, 0, 0x1000);
    timed(NEAR, &[me[0], me[1], list as u64, u64::MAX]);
    let l = get::<usize>(list).unwrap_or(0);
    let n = get::<u32>(l + 8).unwrap_or(0).min(200) as usize;
    (0..n).filter_map(|i| get::<[u64; 2]>(l + 0x28 + 16 * i)).collect()
}
const IS_LAW: usize = 0x506_C670; // (line in the list of vehicles, number of the entity), what _IS_LAW_ENFORCEMENT_VEHICLE asks
const GIVE: usize = 0x129_42B0; // (plate, body, entity, name of the plate's record, letters): every vehicle's plate is made here
static GIVE_ON: AtomicUsize = AtomicUsize::new(0);
static HERE: AtomicUsize = AtomicUsize::new(4); // the plate of the place where the player is
/// A police vehicle has no part for its plate, it comes with the model. So it is chosen here, when the vehicle is made: always that of the place
unsafe extern "system" fn give(plate: usize, body: usize, e: usize, mut name: u32, letters: usize) -> u8 {
    let go: extern "system" fn(usize, usize, usize, u32, usize) -> u8 = std::mem::transmute(GIVE_ON.load(Relaxed));
    if let (Some(line), Some(n)) = (get::<usize>(e + 0x20), get::<u32>(e + 0x9C)) {
        let law: extern "system" fn(usize, u32) -> u8 = std::mem::transmute(BASE.load(Relaxed) + IS_LAW);
        if name != 0 && get::<usize>(line).is_some() && law(line, n) & 1 == 1 {
            let old = name;
            name = PICTURES[HERE.load(Relaxed)].0;
            let r = go(plate, body, e, name, letters);
            static N: AtomicUsize = AtomicUsize::new(0);
            if N.fetch_add(1, Relaxed) < 12 { log(&format!("police plate: {old:x} -> {name:x}: {r}")); }
            if r & 1 == 1 { return r; }
            name = old;
        }
    }
    go(plate, body, e, name, letters)
}
pub unsafe fn start(base: usize) {
    match lead(base, GIVE, &[0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xEC, 0x28], give as usize, &GIVE_ON) { Ok(()) => log("plates: the police gets those of the place"), Err(e) => log(&format!("plates: police: {e}")) }
}
const HEADING: usize = 0x3C0_9ED0;
const SPEED: usize = 0x3C0_A900;
const ON: usize = 0x4A8_44F0; // _GET_MOD_ITEMS_ON_VEHICLE (vehicle, list)
/// the parts a car has, by name
unsafe fn parts(e: [u64; 2]) -> Vec<u32> {
    let list = room() + 0x6000;
    std::ptr::write_bytes(list as *mut u8, 0, 0x400);
    timed(ON, &[e[0], e[1], list as u64]);
    let l = get::<usize>(list).unwrap_or(0);
    let n = get::<u32>(l + 8).unwrap_or(0).min(400) as usize;
    (0..n).filter_map(|i| get::<u32>(l + 0x28 + 4 * i)).collect()
}
/// order "plate x": the part x on every car near, for study
pub unsafe fn study(me: [u64; 16], part: u64) {
    for e in cars(me).into_iter().take(80) {
        let a = parts(e);
        if part != 0 { timed(ADD, &[e[0], e[1], part]); }
        let b = parts(e);
        let p = timed(GET_ENTITY_COORDS, &[e[0], e[1], 1]);
        let f = |v: u64| f32::from_bits(v as u32);
        log(&format!("plate {:x}: gone {:x?} new {:x?} of {} at {:.1} {:.1} {:.1} {:.0} speed {:.1}", e[1], a.iter().filter(|x| !b.contains(x)).collect::<Vec<_>>(), b.iter().filter(|x| !a.contains(x)).collect::<Vec<_>>(), b.len(),
            f(p[0]), f(p[0] >> 32), f(p[1]), f(timed(HEADING, &[e[0], e[1]])[0]), f(timed(SPEED, &[e[0], e[1]])[0])));
    }
}

/// a plate's part on the cars' set of parts and on the motorcycles'. The first five are plates of Leonida that the game hardly uses: `pictures` gives them other pictures
const PLATES: [(u32, u32); 12] = [
    (0xB3D7_0467, 0xEE3E_CD0D), // 0 Las Venturas
    (0xF393_96B1, 0x58A8_D6C3), // 1 San Fierro
    (0xD9C4_FA94, 0xBFDA_E213), // 2 San Andreas with the gold lines
    (0xD6EF_CA98, 0xC313_F6B4), // 3 San Andreas, blue, of the seventies and eighties
    (0x5A68_7841, 0x4B9E_E456), // 4 San Andreas in red script
    (0x5305_3264, 0x1788_9928), // 5 San Andreas of today
    (0xF37E_8423, 0x97A0_FFA7), // 6 New Austin
    (0xC50B_CB75, 0x3A2D_DA3F), // 7 Liberty City
    (0xFB4F_AD78, 0x8920_5935), // 8 Alderney
    (0x51E5_10E0, 0x4C6C_3B50), // 9 Gloriana
    (0x1116_D187, 0x7592_1307), // 10 North Yankton
    (0xF6F1_0845, 0xC56E_03B4), // 11 Leonida
];
/// the shares in thousandths, in the order above
fn shares(at: [f32; 3]) -> [u32; 12] {
    let (x, y) = (at[0] - 1800.0, at[1] - 5600.0); // San Andreas' own places
    if x > 869.0 && y > 596.0 { [640, 25, 90, 75, 80, 10, 35, 12, 6, 8, 9, 10] } // Las Venturas
    else if x < -1213.0 && y > -1115.0 && y < 1659.0 && !(x < -2997.0) { [30, 430, 160, 130, 160, 20, 25, 13, 7, 8, 7, 10] } // San Fierro
    else if y > 596.0 { [330, 40, 200, 170, 180, 10, 35, 9, 5, 7, 6, 8] } // the desert
    else { [60, 60, 280, 230, 260, 30, 30, 17, 8, 8, 7, 10] } // Los Santos and the country round it
}
/// the plate that belongs to a place, for the police: Las Venturas, San Fierro, and San Andreas for Los Santos and all the rest
fn place(x: f32, y: f32) -> usize { match city(x, y) { 3 => 0, 2 => 1, _ => 4 }
}
/// a plate's record -> its new picture. Las Venturas and San Fierro are ours (tools/plates.py, in the people's pack); the other three are San Andreas plates that the game has and no record uses
const PICTURES: [(u32, u64); 5] = [
    (0x9B65_D293, 0xDF58_34B0_81FF_0A74), (0xB666_0A8A, 0x4C73_7434_1D5E_439A), (0xD507_EF20, 0xD3FD_5C96_02AF_0591), (0x8120_1E08, 0x85FB_ECEB_94B9_D787), (0xCAE9_3BAD, 0xDAEB_4F1A_28ED_FA9B),
];
const RECORDS: usize = 0x908_F7F0; // the list of plate records: +0x14 how many, +0x18 offsets from the store
const STORE: usize = 0xAB8_3EC0;
const PARTS: usize = 0xAB8_3EB8; // the list of all parts of cars, of the same make
/// points five records at their new pictures, in memory only. None while the list is not there yet
unsafe fn pictures() -> Option<usize> {
    let base = BASE.load(Relaxed);
    let (t, store) = (get::<usize>(base + RECORDS)?, get::<usize>(base + STORE)?);
    let (n, a) = (get::<u32>(t + 0x14)?, get::<usize>(t + 0x18)?);
    if n == 0 || n > 500 { return None; }
    let mut done = 0;
    let mut old = [0u64; 5];
    for i in 0..n as usize {
        let item = store + get::<u32>(a + 4 * i)? as usize;
        let (name, rec) = (get::<u32>(item + 0x20)?, get::<usize>(item + 0x10)?);
        let Some(k) = PICTURES.iter().position(|p| p.0 == name) else { continue };
        if get::<u32>(rec + 8)? != name { continue; }
        old[k] = get(rec + 0x38)?;
        ((rec + 0x38) as *mut u64).write_unaligned(PICTURES[k].1);
        done += 1;
    }
    // a part also has a list of the pictures to load for it (+0x38 how many, +0x40 where); without this the plate stays white
    let t = get::<usize>(base + PARTS)?;
    let (n, a) = (get::<u32>(t + 0x14)?, get::<usize>(t + 0x18)?);
    for i in 0..n as usize {
        let part = store + get::<u32>(a + 4 * i)? as usize;
        let name = get::<u32>(part + 0x20)?;
        let Some(k) = PLATES[..5].iter().position(|p| p.0 == name || p.1 == name) else { continue };
        let (c, l) = (get::<u32>(part + 0x38)?.min(16) as usize, get::<usize>(part + 0x40)?);
        for j in 0..c {
            if get::<u64>(l + 8 * j)? == old[k] { ((l + 8 * j) as *mut u64).write_unaligned(PICTURES[k].1); done += 100; }
        }
    }
    Some(done)
}
#[derive(Default)]
struct State { next: u64, seen: std::collections::HashSet<u64>, dice: u64, said: [u32; 12], ready: bool }
static STATE: std::sync::Mutex<Option<State>> = std::sync::Mutex::new(None);
/// every half second: a plate for each car that is new here. Police vehicles get the plate of their place; what else has another set of parts (army, boats) is left alone
pub unsafe fn plates(now: u64, me: [u64; 16], at: [f32; 3]) {
    static OFF: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    if *OFF.get_or_init(|| here().join("vdlc_noplates.txt").exists()) { return; } // study: without them
    let Ok(mut g) = STATE.try_lock() else { return };
    let s = g.get_or_insert_with(|| State { dice: now | 1, ..Default::default() });
    if now < s.next { return; }
    s.next = now + 500;
    HERE.store(place(at[0], at[1]), Relaxed);
    if !s.ready { // before the first plate: a car copies its picture's key when it gets the plate
        let Some(n) = pictures() else { return };
        log(&format!("plates: {} records and {} parts with San Andreas' pictures", n % 100, n / 100));
        s.ready = true;
    }
    if s.seen.len() > 4000 { s.seen.clear(); }
    let mut n = 0;
    for e in cars(me) {
        if n == 8 { break; }
        if !s.seen.insert(e[1]) { continue; }
        n += 1;
        let list = room() + 0x6000;
        std::ptr::write_bytes(list as *mut u8, 0, 0x400);
        timed(IN_SLOT, &[e[0], e[1], SLOT, list as u64]);
        let l = get::<usize>(list).unwrap_or(0);
        let c = get::<u32>(l + 8).unwrap_or(0).min(400) as usize;
        let has = |p: u32| (0..c).any(|i| get::<u32>(l + 0x28 + 4 * i) == Some(p));
        let bike = if has(PLATES[5].0) { false } else if has(PLATES[5].1) { true } else { continue };
        s.dice ^= s.dice << 13; s.dice ^= s.dice >> 7; s.dice ^= s.dice << 17;
        let w = shares(at);
        let mut r = (s.dice % w.iter().sum::<u32>() as u64) as u32;
        let k = w.iter().position(|x| if r < *x { true } else { r -= x; false }).unwrap_or(2);
        timed(ADD, &[e[0], e[1], if bike { PLATES[k].1 } else { PLATES[k].0 } as u64]);
        s.said[k] += 1;
        if s.said.iter().sum::<u32>() % 50 == 0 { log(&format!("plates given: {:?}", s.said)); }
    }
}
