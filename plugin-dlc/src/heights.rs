//! For study: measures people's heights. The difference itself is data (tools/people.py, the field for it in VI's list of people); only where that gives none does this set it.
//! People of different heights (docs/PEOPLE.md). San Andreas' bodies are all 1.82 m; the game keeps a factor of size for each person, so each one gets their own when they appear, the same for as long as they live.
use super::*;
const NEARBY: usize = 0x4BC_B640; // GET_PED_NEARBY_PEDS (person, list, ignore)
const HUMAN: usize = 0x4BD_0A10;
const OBJECT: usize = 0x526_E340; // (address of an identity) -> the object
const SIZE: usize = 0x4E7_26B0; // (an object's number, +0x9C) -> its part with the size, +0x30 the factor
const LEAST: f32 = 0.94; // 1.71 m
const MOST: f32 = 1.06; // 1.93 m
#[derive(Default)]
struct State { next: u64, seen: std::collections::HashSet<u64>, set: u32, own: u32, told: u32, said: u64 }
static STATE: std::sync::Mutex<Option<State>> = std::sync::Mutex::new(None);
/// from the game's thread
pub unsafe fn heights(now: u64, me: [u64; 16]) {
    let Ok(mut g) = STATE.try_lock() else { return };
    let s = g.get_or_insert_with(Default::default);
    if now < s.next { return; }
    s.next = now + 120;
    if s.seen.len() > 6000 { s.seen.clear(); }
    let base = BASE.load(Relaxed);
    let object: extern "system" fn(*const u64) -> usize = std::mem::transmute(base + OBJECT);
    let size: extern "system" fn(u32) -> usize = std::mem::transmute(base + SIZE);
    let list = room() + 0x4000;
    std::ptr::write_bytes(list as *mut u8, 0, 0x1000);
    timed(NEARBY, &[me[0], me[1], list as u64, u64::MAX]);
    let l = get::<usize>(list).unwrap_or(0);
    let n = (get::<u32>(l + 8).unwrap_or(0) as usize).min(200);
    for i in 0..n {
        let Some(e) = get::<[u64; 2]>(l + 0x28 + 16 * i) else { break };
        if e[1] == me[1] || s.seen.contains(&e[1]) || timed(HUMAN, &[e[0], e[1]])[0] & 1 == 0 { continue; }
        let o = object(e.as_ptr());
        let Some(part) = get::<u32>(o + 0x9C).filter(|_| o != 0).map(|k| size(k)).filter(|p| *p != 0) else { continue };
        s.seen.insert(e[1]);
        if !get::<f32>(part + 0x30).is_some_and(|v| (0.9..1.1).contains(&v)) || !writable(part + 0x30, 4) { continue; }
        let own = get::<f32>(part + 0x30).unwrap_or(1.0);
        if s.told < 12 { s.told += 1; log(&format!("height of {:x}: {own:.3}", timed(0x3C0_A460, &[e[0], e[1]])[0])); }
        if (own - 1.0).abs() > 0.0005 { s.own += 1; continue; }
        // the sum of two throws: most people near the middle, few very tall or very short
        let h = e[1].wrapping_mul(0x9E37_79B9_7F4A_7C15);
        let t = ((h >> 48) as f32 + (h >> 32 & 0xFFFF) as f32) / 131_070.0;
        ((part + 0x30) as *mut f32).write(LEAST + (MOST - LEAST) * t);
        s.set += 1;
    }
    if now > s.said + 30_000 { s.said = now; log(&format!("heights: {} people by the data, {} by the plugin", s.own, s.set)); }
}
