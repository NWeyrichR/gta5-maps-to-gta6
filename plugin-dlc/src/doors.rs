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
struct Door { at: [f32; 3], sin: f32, cos: f32, half: f32, high: f32, lo: [f32; 3], hi: [f32; 3], patch: Vec<u64>, on: bool, inside: bool, item: usize, slot: u32, up: f32, last: f32, asked: Option<(bool, u64)>, ready: bool, held: bool, picture: usize }
struct Part { slot: u32, x: f32, off: Option<bool> }
#[derive(Default)]
struct State { read: bool, next: u64, look: u64, doors: Vec<Door>, parts: Vec<Part> }
static STATE: Mutex<State> = Mutex::new(State { read: false, next: 0, look: 0, doors: Vec::new(), parts: Vec::new() });
/// vdlc_doors.txt, a line each: x y z of the sill, the way the doorway looks in degrees, half its width, its height, the room's box in the doorway's space (x right, y out, z up): 3 lowest, 3 highest, the patch's key (hex) or 0
fn read() -> Vec<Door> {
    std::fs::read_to_string(here().join("vdlc_doors.txt")).unwrap_or_default().lines().filter(|l| !l.starts_with('#')).filter_map(|l| {
        let w: Vec<&str> = l.split_whitespace().collect();
        if w.len() < 13 { return None; }
        let v: Vec<f32> = w[..12].iter().filter_map(|x| x.parse().ok()).collect();
        if v.len() != 12 { return None; }
        let (sin, cos) = v[3].to_radians().sin_cos();
        Some(Door { at: [v[0], v[1], v[2]], sin, cos, half: v[4], high: v[5], lo: [v[6], v[7], v[8]], hi: [v[9], v[10], v[11]], patch: w[12].split(',').filter_map(|x| u64::from_str_radix(x, 16).ok()).filter(|x| *x != 0).collect(), on: false, inside: false, item: 0, slot: u32::MAX , up: w.get(13).and_then(|x| x.parse().ok()).unwrap_or(0.0), last: 9.0, asked: None, ready: false, held: false, picture: 0 })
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
        for d in s.doors.iter_mut().filter(|d| d.slot == u32::MAX || (d.up > 0.0 && d.picture == 0)) {
            for k in 0..n as usize {
                let it = items + 0x150 * k;
                let Some(p) = get::<[f32; 3]>(it + 0x20) else { continue };
                if d.up > 0.0 && (0..3).all(|i| (p[i] - d.at[i]).abs() < 0.3) { d.picture = it; continue; }
                let c = get::<u32>(it + 0xA4).unwrap_or(u32::MAX) & 0x3F_FFFF;
                if c != 0x3F_FFFF && (0..3).all(|i| (p[i] - d.at[i] - if i == 2 { d.up } else { 0.0 }).abs() < 0.3) { if d.slot == u32::MAX { new += 1; } d.item = it; d.slot = c; if d.up == 0.0 { break; } }
            }
        }
        if new > 0 {
            let mut slots: Vec<u32> = Vec::new();
            for d in s.doors.iter().filter(|d| d.up == 0.0) { slots.push(d.slot); for h in &d.patch { if let Some(p) = slot_of(base, *h) { slots.push(p); } } }
            for x in slots { if x != u32::MAX && !s.parts.iter().any(|p| p.slot == x) { s.parts.push(Part { slot: x, x: 0.0, off: None }); } }
            log(&format!("doors: {} of {} have their room, {} collisions to switch", s.doors.iter().filter(|d| d.slot != u32::MAX).count(), s.doors.len(), s.parts.len()));
        }
    }
    let Some(me) = me() else { return };
    for d in s.doors.iter_mut().filter(|d| d.up == 0.0) {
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
    let rooms: Vec<(u32, bool, Vec<u32>)> = s.doors.iter().filter(|d| d.up == 0.0).map(|d| (d.slot, d.on, d.patch.iter().filter_map(|h| slot_of(base, *h)).collect())).collect();
    for p in s.parts.iter_mut() {
        let on = rooms.iter().any(|r| r.0 == p.slot && r.1) || rooms.iter().any(|r| r.2.contains(&p.slot)) && !rooms.iter().any(|r| r.1 && r.2.contains(&p.slot));
        solid(base, p, on);
    }
    rows(base, &s.doors);
}
static CAMERA: AtomicUsize = AtomicUsize::new(0); // the interior the camera is in
/// a place counts as in the room only while the player or the camera is in it: large rooms reach out into the street beside the doorway
unsafe fn rows(base: usize, doors: &[Door]) {
    let camera = CAMERA.load(Relaxed);
    for list in VOLUMES {
        let (n, Some(rows)) = (get::<u32>(base + list + 4).unwrap_or(0).min(512), ptr(base + list + 8)) else { continue };
        for k in 0..n as usize {
            let row = rows + 24 * k;
            let Some(it) = get::<usize>(row) else { continue };
            if let Some(d) = doors.iter().find(|d| d.item == it && it != 0) { *((row + 0x10) as *mut u8) = !(d.inside || it == camera) as u8; }
        }
    }
}
/// the interior behind the door at this place, and whether the player is in it
pub fn behind(at: [f32; 3]) -> Option<(usize, bool)> {
    let s = STATE.try_lock().ok()?;
    s.doors.iter().find(|d| d.item != 0 && (0..3).all(|k| (d.at[k] - at[k]).abs() < 0.3)).map(|d| (d.item, d.inside))
}
/// Everyone, and the view too, has a tracker that says which interior they are in: +0x50 the interior (0 = outside), +0x58 the room, +0x68 bit 0x20 = look again by the place. It changes when a doorway is
/// crossed. A camera goes into a room through its door and out through the wall, or the other way round: then the game goes on drawing the wrong world. So it is told to look again when it is wrong.
pub unsafe fn look_again(tracker: usize) { *((tracker + 0x68) as *mut u8) |= 0x20; }
pub unsafe fn camera(wanted: usize) {
    let base = BASE.load(Relaxed);
    let Some(t) = ptr(base + 0xA02_CF00).and_then(|v| ptr(v + 0x7B0)) else { return };
    let new = CAMERA.swap(wanted, Relaxed) != wanted;
    let now = get::<usize>(t + 0x50).unwrap_or(0);
    if now == wanted && !new { return; }
    let Ok(s) = STATE.try_lock() else { return };
    if now != 0 && !s.doors.iter().any(|d| d.item == now) { return; } // one of the game's own
    if new { rows(base, &s.doors); }
    if now != wanted { look_again(t); }
    static TOLD: AtomicUsize = AtomicUsize::new(1);
    if TOLD.swap(now ^ wanted << 1, Relaxed) != now ^ wanted << 1 { log(&format!("doors: the camera is in {now:x}, should be in {wanted:x}")); }
}
/// order "rooms": where the game thinks the camera and the people are
pub unsafe fn told() {
    let base = BASE.load(Relaxed);
    let say = |who: &str, t: usize| { let q = |o| get::<usize>(t + o).unwrap_or(0); let p = get::<[f32; 3]>(t + 0x30).unwrap_or([0.0; 3]); log(&format!("rooms: {who} interior {:x} room {:x} flags {:x} at {:.1} {:.1} {:.1}", q(0x50), q(0x58) as u32, q(0x68) as u32, p[0], p[1], p[2])); };
    if let Some(t) = ptr(base + 0xA02_CF00).and_then(|v| ptr(v + 0x7B0)) { say("camera", t); }
    if let Ok(s) = STATE.try_lock() { for d in s.doors.iter().filter(|d| d.on || d.inside) { log(&format!("rooms: door {:.0} {:.0} item {:x} inside {}", d.at[0], d.at[1], d.item, d.inside)); } }
}

/// Rooms that stand aloft (tools/aloft.py): `up` metres over their door, where nothing of the street is. At the door is only their picture, and up there a still copy of the street. Who goes over the
/// sill goes on in the same step at the other place, and the camera with them: it keeps its place from the player (measured: within 6 mm). Called every frame, before anything looks at places.
unsafe fn hold(d: &mut Door, wish: u8) { for it in [d.item, d.picture] { if it != 0 { *((it + 0xBF) as *mut u8) = wish; } } d.held = wish != 1; }
static WAITED: AtomicUsize = AtomicUsize::new(0);
/// Is a piece of the person's animation still to be reckoned in this frame? Moving them waits for it without end (95F180), and if it is only started after the scripts nothing ever goes on: seen on the way out
/// of a room. We ride on whatever script comes along, and some of them run that late. +0x19..+0x1D of the person's animation: five numbers of jobs (0x1E none), one set for each of the two turns
unsafe fn at_work(ped: [u64; 2]) -> bool {
    let base = BASE.load(Relaxed);
    let object: extern "system" fn(*const u64) -> usize = std::mem::transmute(base + 0x526_E340);
    let anim_of: extern "system" fn(u32) -> usize = std::mem::transmute(base + 0x4D9_FA40);
    let o = object(ped.as_ptr());
    if o == 0 { return false; }
    let Some(n) = get::<u32>(o + 0x9C) else { return false };
    let a = anim_of(n);
    if a == 0 { return false; }
    let turn = get::<u8>(base + 0x9E4_0E88).unwrap_or(0) as usize;
    (0x19..0x1E).any(|k| match get::<u8>(a + 6 * turn + k) {
        Some(j) if j != 0x1E => get::<usize>(a + 8 * j as usize + 0xA0).filter(|p| *p != 0).and_then(|p| get::<u8>(p + 0x38 + 0xC6)).map_or(false, |b| b != 0),
        _ => false,
    })
}
const AHEAD: f32 = 14.0; // metres from the door
const LOAD_SCENE_START_SPHERE: usize = 0x446_0840;
const LOAD_SCENE_STOP: usize = 0x446_08B0;
const IS_LOAD_SCENE_ACTIVE: usize = 0x445_FA10;
const IS_LOAD_SCENE_LOADED: usize = 0x445_FA60;
pub unsafe fn aloft(now: u64, ped: [u64; 2], me: [f32; 3], on_foot: bool) {
    if timed(0x450_3460, &[])[0] as u8 & 1 == 1 { return; } // IS_PLAYER_TELEPORT_ACTIVE: moved by us as well, the game waits for ever
    let Ok(mut s) = STATE.try_lock() else { return };
    for d in s.doors.iter_mut().filter(|d| d.up > 0.0) {
        let (x, y) = (me[0] - d.at[0], me[1] - d.at[1]);
        if x.hypot(y) > 80.0 { d.last = 9.0; d.inside = false; if d.held { hold(d, 1); } if d.asked.take().is_some() { d.ready = false; timed(LOAD_SCENE_STOP, &[]); } continue; }
        let above = me[2] - d.at[2] > d.up / 2.0;
        let z = me[2] - d.at[2] - if above { d.up } else { 0.0 };
        let (u, v) = (x * d.cos + y * d.sin, y * d.cos - x * d.sin); // to the right, out
        // the other side is loaded before anyone goes there: up there nothing of it is within its distance until the camera is
        let near = v < AHEAD && u.abs() < AHEAD;
        let asked = d.asked.map(|a| a.0) == Some(above);
        if near && (!asked || (now % 500 < 40 && timed(IS_LOAD_SCENE_ACTIVE, &[])[0] as u8 & 1 == 0)) { // the game gives it up by itself after some seconds
            let to = [d.at[0], d.at[1], d.at[2] + 1.0 + if above { 0.0 } else { d.up }];
            let cell = |p: [f32; 3]| [(p[1].to_bits() as u64) << 32 | p[0].to_bits() as u64, p[2].to_bits() as u64];
            let q = cell(to);
            timed(LOAD_SCENE_START_SPHERE, &[q[0], q[1], 60f32.to_bits() as u64, 0]);
            if !asked { d.asked = Some((above, now)); d.ready = false; }
        } else if !near && !above && d.asked.take().is_some() { d.ready = false; timed(LOAD_SCENE_STOP, &[]); }
        if let Some((_, since)) = d.asked { if !d.ready && ((timed(IS_LOAD_SCENE_LOADED, &[])[0] as u8 & 1 == 1 && get::<u8>(if above { d.picture } else { d.item } + 0xC1) == Some(4)) || now > since + 6000) {
            d.ready = true; log(&format!("door aloft: the other side is ready after {} ms", now - since)); // it is held as long as someone is near: given up, the room goes in 0.3 s
        } }
        // fourteen parts of the game each have a wish how far an interior is loaded (+0xB2.., 1 not at all to 0x10 whole); the highest counts (4EBADD0). The last one is ours
        // held are the room and its picture at the door
        if near || above { hold(d, 0x10); } else if d.held { hold(d, 1); }
        if near && d.item != 0 { // how far the room is loaded: 4 = whole
            static STATE_OF: AtomicUsize = AtomicUsize::new(99);
            let st = get::<u8>(d.item + 0xC1).unwrap_or(98) as usize;
            if STATE_OF.swap(st, Relaxed) != st { log(&format!("door aloft: the room's state {st} at {now} height {:.0}", me[2])); }
        }
        let hole = u.abs() < d.half + 0.3 && z > -0.8 && z < d.high + 0.5;
        let last = std::mem::replace(&mut d.last, v);
        let go = if !above { (on_foot && hole && v < -0.05 && v > -1.0 && last > -0.4).then_some(d.up) }
            else if hole && v > 0.1 && v < 3.0 { Some(-d.up) }
            else { None };
        d.inside = above;
        if let Some(h) = go {
            if at_work(ped) { WAITED.fetch_add(1, Relaxed); d.last = last; continue; }
            if !d.ready && v > -0.6 && v < 0.8 { continue; } // a step or two of time are left
            if h > 0.0 && d.slot == u32::MAX { log("door aloft: its room is not there yet"); continue; }
            let to = [((me[1]).to_bits() as u64) << 32 | me[0].to_bits() as u64, (me[2] + h).to_bits() as u64];
            timed(SET_ENTITY_COORDS_NO_OFFSET, &[ped[0], ped[1], to[0], to[1], 1, 1, 1, 0]);
            d.inside = h > 0.0;
            log(&format!("door {:.0} {:.0}: {}, put off {} times", d.at[0], d.at[1], if d.inside { "up into the room" } else { "down to the street" }, WAITED.swap(0, Relaxed)));
            return;
        }
        if above && (z < d.lo[2] - 4.0) && !at_work(ped) { // out of the room by some other way: before the door
            let (a, b) = (d.at[0] - 1.2 * d.sin, d.at[1] + 1.2 * d.cos);
            timed(SET_ENTITY_COORDS_NO_OFFSET, &[ped[0], ped[1], (b.to_bits() as u64) << 32 | a.to_bits() as u64, (d.at[2] + 1.0).to_bits() as u64, 1, 1, 1, 0]);
            d.inside = false; log("door aloft: fell, back before the door"); return;
        }
    }
}
/// how high over this doorway its room stands; 0: at the door
pub fn height(at: [f32; 3]) -> f32 { STATE.try_lock().ok().and_then(|s| s.doors.iter().find(|d| (0..3).all(|k| (d.at[k] - at[k]).abs() < 0.3)).map(|d| d.up)).unwrap_or(0.0) }
/// before a teleport of the game: it loads its place with the same loader, and never ends if that is ours
pub unsafe fn let_go() {
    if let Ok(mut s) = STATE.lock() { let mut any = false; for d in s.doors.iter_mut() { any |= d.asked.take().is_some(); d.ready = false; } if any { native(LOAD_SCENE_STOP, &[]); } }
}
