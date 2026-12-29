//! Rooms that are seen and entered through their doorway only, and may be larger than the house they are in (docs/INTERIORS.md). A room and the street behind the wall lie in the same place, so
//! only one of the two is solid at a time: the room while the player is in it or right before its door, the street's part ("patch") otherwise. The same goes for "which room is this place in".
use super::*;
use std::sync::Mutex;
const BOUNDS: usize = 0xAAD_3DA0; // the store of still collision: +8 its first streaming number, +0x80 entries {u64 name, u32 slot, u32 next}, +0x90 buckets, +0x98 how many
const BOXES: usize = BOUNDS + 0xB0; // the boxes they are loaded by: +0x4C count, +0x50 f32 x of the middles, +0x60 y, +0x70 z
const INTERIORS: usize = 0x9E5_76C8; // pool of the interiors: +0 items of 0x150 bytes, +0xC how many: +0x20 place, +0xA4 slot of the collision
const VOLUMES: [usize; 2] = [0x76D_4EC0, 0x856_2698]; // {u32 room, u32 count, rows of 24 bytes {interior, volume, u8 leave it out}}
const AWAY: f32 = 20000.0; // so far a collision's box goes when it is not to be loaded
const FRONT: f32 = 7.0; // metres before the door from where the room is ready
struct Door { at: [f32; 3], sin: f32, cos: f32, half: f32, high: f32, lo: [f32; 3], hi: [f32; 3], patch: Vec<u64>, on: bool, inside: bool, item: usize, slot: u32 }
struct Part { slot: u32, x: f32, off: Option<bool> }
#[derive(Default)]
struct State { read: bool, next: u64, look: u64, doors: Vec<Door>, parts: Vec<Part> }
static STATE: Mutex<State> = Mutex::new(State { read: false, next: 0, look: 0, doors: Vec::new(), parts: Vec::new() });
/// vdlc_doors.txt, a line each: x y z of the sill, the way the doorway looks in degrees, half its width, its height, the room's box in the doorway's space (x right, y out, z up): 3 lowest, 3 highest, the patch's key (hex) or 0
fn read() -> Vec<Door> {
    std::fs::read_to_string(here().join("vdlc_doors.txt")).unwrap_or_default().lines().filter(|l| !l.starts_with('#')).filter_map(|l| {
        let w: Vec<&str> = l.split_whitespace().collect();
        if w.len() != 13 { return None; }
        let v: Vec<f32> = w[..12].iter().filter_map(|x| x.parse().ok()).collect();
        if v.len() != 12 { return None; }
        let (sin, cos) = v[3].to_radians().sin_cos();
        Some(Door { at: [v[0], v[1], v[2]], sin, cos, half: v[4], high: v[5], lo: [v[6], v[7], v[8]], hi: [v[9], v[10], v[11]], patch: w[12].split(',').filter_map(|x| u64::from_str_radix(x, 16).ok()).filter(|x| *x != 0).collect(), on: false, inside: false, item: 0, slot: u32::MAX })
    }).collect()
}
fn slot_of(base: usize, key: u64) -> Option<u32> {
    let (entries, buckets, n) = (ptr(base + BOUNDS + 0x80)?, ptr(base + BOUNDS + 0x90)?, get::<u32>(base + BOUNDS + 0x98)?);
    if n == 0 { return None; }
    let mut i = get::<u32>(buckets + 4 * (key % n as u64) as usize)?;
    for _ in 0..200 {
        if i == u32::MAX { return None; }
        let e = entries + 16 * i as usize;
        if get::<u64>(e)? == key { return Some(get::<u32>(e + 8)? & 0x3F_FFFF).filter(|s| *s != 0x3F_FFFF); }
        i = get::<u32>(e + 12)?;
    }
    None
}
/// a collision comes or goes the game's own way: its box says whether it is wanted, and what is loaded already is given back
unsafe fn solid(base: usize, p: &mut Part, on: bool) {
    let want = Some(!on);
    if p.off == want || p.slot == u32::MAX { return; }
    let Some(xs) = ptr(base + BOXES + 0x50) else { return };
    let at = xs + 4 * p.slot as usize;
    let Some(x) = get::<f32>(at) else { return };
    if p.off.is_none() { p.x = x; }
    *(at as *mut f32) = if on { p.x } else { p.x + AWAY };
    if !on {
        let number: extern "system" fn(u32, *mut u32, u32) -> usize = std::mem::transmute(base + 0x4D9_EDB0);
        let give_back: extern "system" fn(u32) -> usize = std::mem::transmute(base + 0x4F6_65E0);
        let mut n = 0u32;
        number(get::<u32>(base + BOUNDS + 8).unwrap_or(0), &mut n, p.slot);
        give_back(n);
    }
    p.off = want;
}
/// me: the player's place. Called every frame where a script stands
pub unsafe fn doors(now: u64, me: impl Fn() -> Option<[f32; 3]>) {
    let Ok(mut s) = STATE.try_lock() else { return };
    if now < s.next { return; }
    s.next = now + 60;
    if !s.read { s.read = true; s.doors = read(); if !s.doors.is_empty() { log(&format!("doors: {}", s.doors.len())); } }
    if s.doors.is_empty() { return; }
    let base = BASE.load(Relaxed);
    if now >= s.look { // which interior and which patch belong to each door; they are there once the packs are
        s.look = now + 3000;
        let Some(pool) = ptr(base + INTERIORS) else { return };
        let (Some(items), n) = (ptr(pool), get::<u32>(pool + 0xC).unwrap_or(0).min(4096)) else { return };
        let mut new = 0;
        for d in s.doors.iter_mut().filter(|d| d.slot == u32::MAX) {
            for k in 0..n as usize {
                let it = items + 0x150 * k;
                let Some(p) = get::<[f32; 3]>(it + 0x20) else { continue };
                let c = get::<u32>(it + 0xA4).unwrap_or(u32::MAX) & 0x3F_FFFF;
                if c != 0x3F_FFFF && (0..3).all(|i| (p[i] - d.at[i]).abs() < 0.3) { d.item = it; d.slot = c; new += 1; break; }
            }
        }
        if new > 0 {
            let mut slots: Vec<u32> = Vec::new();
            for d in &s.doors { slots.push(d.slot); for h in &d.patch { if let Some(p) = slot_of(base, *h) { slots.push(p); } } }
            for x in slots { if x != u32::MAX && !s.parts.iter().any(|p| p.slot == x) { s.parts.push(Part { slot: x, x: 0.0, off: None }); } }
            log(&format!("doors: {} of {} have their room, {} collisions to switch", s.doors.iter().filter(|d| d.slot != u32::MAX).count(), s.doors.len(), s.parts.len()));
        }
    }
    let Some(me) = me() else { return };
    for d in s.doors.iter_mut() {
        let (x, y, z) = (me[0] - d.at[0], me[1] - d.at[1], me[2] - d.at[2]);
        let (u, v) = (x * d.cos + y * d.sin, y * d.cos - x * d.sin); // to the right, out
        let within = u > d.lo[0] - 0.6 && u < d.hi[0] + 0.6 && v > d.lo[1] - 0.6 && v < d.hi[1].max(0.3) && z > d.lo[2] - 1.5 && z < d.hi[2] + 1.0;
        let before = v > -0.15 && v < FRONT && u.abs() < d.half + 5.0 && z > -3.0 && z < d.high + 2.0;
        // in through the doorway only; out through it, or by any other way (a fall, a jump)
        let inside = if d.inside { within && !(v > 0.3 && u.abs() < 2.6) } else { d.on && within && v <= -0.15 && v > -3.0 && u.abs() < d.half + 0.35 };
        let on = inside || before;
        if (inside, on) != (d.inside, d.on) { log(&format!("door {:.0} {:.0}: {}", d.at[0], d.at[1], if inside { "inside" } else if on { "before it" } else { "away" })); }
        (d.inside, d.on) = (inside, on);
    }
    let rooms: Vec<(u32, bool, Vec<u32>)> = s.doors.iter().map(|d| (d.slot, d.on, d.patch.iter().filter_map(|h| slot_of(base, *h)).collect())).collect();
    for p in s.parts.iter_mut() {
        let on = rooms.iter().any(|r| r.0 == p.slot && r.1) || rooms.iter().any(|r| r.2.contains(&p.slot)) && !rooms.iter().any(|r| r.1 && r.2.contains(&p.slot));
        solid(base, p, on);
    }
    // a place counts as in the room only while the player is in it: large rooms reach out into the street beside the doorway
    for list in VOLUMES {
        let (n, Some(rows)) = (get::<u32>(base + list + 4).unwrap_or(0).min(512), ptr(base + list + 8)) else { continue };
        for k in 0..n as usize {
            let row = rows + 24 * k;
            let Some(it) = get::<usize>(row) else { continue };
            if let Some(d) = s.doors.iter().find(|d| d.item == it && it != 0) { *((row + 0x10) as *mut u8) = !d.inside as u8; }
        }
    }
}
