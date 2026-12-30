//! Who sees the player on guarded ground (docs/LAW.md). The ground itself is GTA VI's own: script areas with a guard and a rule (tools/bases.py), and the game says whether the player may be there.
//! Being there is not enough: a camera has to have the player in its view, or a soldier has to look their way, and nothing may stand between. Then the law is told of the trespass.
use super::*;
use std::sync::Mutex;
const TRESPASSING: usize = 0x4BD_2410; // _IS_TRESPASSING_IN_ANY_AREA (ped, kinds: 1, 2, 4)
const REPORT_CRIME: usize = 0x3E8_F370; // (report): +0x18 place, +0x28 crime, +0x2C who did it, +0x8C -1 as in the scripts
const SEES: usize = 0x3C0_D220; // HAS_ENTITY_CLEAR_LOS_TO_COORD (entity, place, 1, 1)
/// crimes of VI's of the kind "trespass" (data/ai/wanted/crimeinformation), 200 points to 50
const CRIMES: [u32; 5] = [0xBA43_73BD, 0xED68_B0D1, 0x55C7_0507, 0x5C17_2FE7, 0xAEDE_8E35];
struct Camera { at: [f32; 3], turn: f32 }
#[derive(Default)]
struct State { read: bool, next: u64, due: u64, cameras: Vec<Camera>, seen: f32, quiet: u64, there: bool }
static STATE: Mutex<State> = Mutex::new(State { read: false, next: 0, due: 0, cameras: Vec::new(), seen: 0.0, quiet: 0, there: false });
const HIGH: f32 = 4.6; // of a camera's eye over the ground
const FAR: f32 = 45.0;
const STARS: usize = 5; // as San Andreas gives in its bases

/// That many stars for the crime just reported. The law opens its case a moment after the report; points given before that leave the case at one star and nobody comes. So the wish waits for `eyes`, which raises the
/// case itself (0x3E91DB0, as the scripts do) once it stands
pub fn stars(n: usize) { WISH.store(n as u32, Relaxed); }
static WISH: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);
unsafe fn wish(s: &mut State, now: u64, me: [u64; 16]) {
    let n = WISH.load(Relaxed);
    if n == 0 { s.due = 0; return; }
    if s.due == 0 { s.due = now + 1500; return; }
    if now < s.due { return; }
    timed(0x3E9_1DB0, &[me[0], me[1], n as u64]);
    sighted(me);
    WISH.store(0, Relaxed);
    s.due = 0;
    log(&format!("stars wished {n}, now {}", timed(0x3E8_85A0, &[me[0], me[1]])[0] as i32));
}
/// The streets empty as the stars rise, as in San Andreas. It is not only for the look: the law's vehicles take their places from the same store as the traffic, and in a full street one car of them came in a minute
unsafe fn streets(me: [u64; 16]) {
    static LAST: AtomicUsize = AtomicUsize::new(0);
    let n = (timed(0x3E8_85A0, &[me[0], me[1]])[0] as u32 as usize).min(6);
    if LAST.swap(n, Relaxed) == n { return; }
    let most = [1.0f32, 0.9, 0.7, 0.5, 0.35, 0.2, 0.1][n];
    timed(0x4A9_28F0, &[most.to_bits() as u64]); // the most the density of the moving traffic may be
    log(&format!("{n} stars: traffic at most {most}"));
}
/// Tells the law of a crime of the player's
pub unsafe fn crime(me: [u64; 16], at: [f32; 3], what: u32, set: &[usize]) {
    #[repr(C, align(16))]
    struct Report([u8; 0x100]);
    let mut r = Report([0; 0x100]);
    let p = r.0.as_mut_ptr().add(8); // what follows its first 8 bytes is read 16 at a time and has to be even
    for (i, v) in at.iter().enumerate() { (p.add(0x18 + 4 * i) as *mut f32).write_unaligned(*v); }
    (p.add(0x28) as *mut u32).write_unaligned(what);
    (p.add(0x2C) as *mut [u64; 2]).write_unaligned([me[0], me[1]]);
    (p.add(0x8C) as *mut i32).write_unaligned(-1);
    for o in set { *p.add(8 + o) = 1; }
    timed(REPORT_CRIME, &[p as u64]);
}
/// The law learns where the player is now. Without it the stars blink: the police know of a crime, but neither who nor where, and nobody finds the player
pub unsafe fn sighted(me: [u64; 16]) { timed(0x3E8_F3C0, &[me[0], me[1], 0]); } // REPORT_POLICE_SPOTTED_PLAYER
pub fn kinds(k: usize) -> u32 { CRIMES[k.min(CRIMES.len() - 1)] }
fn off(a: f32, b: f32) -> f32 { ((a - b + 540.0).rem_euclid(360.0) - 180.0).abs() }

pub unsafe fn eyes(now: u64, me: [u64; 16], at: [f32; 3]) {
    let Ok(mut s) = STATE.try_lock() else { return };
    if now < s.next { return; }
    s.next = now + 200;
    wish(&mut s, now, me);
    streets(me);
    if !s.read {
        s.read = true;
        s.cameras = std::fs::read_to_string(here().join("vdlc_cameras.txt")).unwrap_or_default().lines().filter_map(|l| {
            let v: Vec<f32> = l.split_whitespace().filter_map(|w| w.parse().ok()).collect();
            (v.len() >= 4).then(|| Camera { at: [v[0], v[1], v[2] + HIGH], turn: v[3] })
        }).collect();
        log(&format!("{} cameras watch", s.cameras.len()));
    }
    if s.cameras.is_empty() { return; }
    let there = timed(TRESPASSING, &[me[0], me[1], 7])[0] as u8 & 1 == 1;
    if there != s.there { s.there = there; log(if there { "on guarded ground" } else { "off guarded ground" }); }
    if !there { s.seen = 0.0; return; }
    let mut by = None;
    for (i, c) in s.cameras.iter().enumerate() {
        let (dx, dy) = (at[0] - c.at[0], at[1] - c.at[1]);
        if dx.hypot(dy) > FAR { continue; }
        // it turns 35 degrees to either side, once there and back in 14 seconds; the turn is given as in a circle of mathematics
        let turn = c.turn + 35.0 * ((now % 14000) as f32 / 14000.0 * std::f32::consts::TAU + i as f32).sin();
        if off(dy.atan2(dx).to_degrees(), turn) > 32.0 { continue; }
        let out = 1.3 / dx.hypot(dy).max(1.3); // the lens is in front of its pole, or the pole itself would hide everybody
        let v = vector(c.at[0] + dx * out, c.at[1] + dy * out, c.at[2]);
        if timed(SEES, &[me[0], me[1], v[0], v[1], 1, 1])[0] as u8 & 1 == 1 { by = Some(format!("camera {i}")); break; }
    }
    if by.is_none() {
        let list = room() + 0x6000;
        std::ptr::write_bytes(list as *mut u8, 0, 0x1000);
        timed(0x4BC_B640, &[me[0], me[1], list as u64, u64::MAX]);
        let l = get::<usize>(list).unwrap_or(0);
        for i in 0..(get::<u32>(l + 8).unwrap_or(0) as usize).min(32) {
            let Some(e) = get::<[u64; 2]>(l + 0x28 + 16 * i) else { break };
            if timed(0x3C0_A460, &[e[0], e[1]])[0] != SOLDIER { continue; }
            if timed(0x4BD_0030, &[e[0], e[1], 1])[0] as u8 & 1 == 1 { continue; }
            let p = timed(GET_ENTITY_COORDS, &[e[0], e[1], 1]);
            let q = [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)];
            let (dx, dy) = (at[0] - q[0], at[1] - q[1]);
            let far = dx.hypot(dy);
            if far > 32.0 { continue; }
            let faces = f32::from_bits(timed(0x3C0_9ED0, &[e[0], e[1]])[0] as u32).to_degrees(); // radians
            if far > 3.0 && off((-dx).atan2(dy).to_degrees(), faces) > 75.0 { continue; }
            let v = vector(q[0], q[1], q[2] + 0.65);
            if timed(SEES, &[me[0], me[1], v[0], v[1], 1, 1])[0] as u8 & 1 == 1 { by = Some(format!("soldier at {far:.0} m")); break; }
        }
    }
    let Some(by) = by else { s.seen = (s.seen - 0.1).max(0.0); return };
    if timed(0x3E8_85A0, &[me[0], me[1]])[0] as i32 >= STARS as i32 { // wanted already: whoever sees the player says where they are, once a second
        s.next = now + 1000;
        sighted(me);
        return;
    }
    if now < s.quiet { s.seen = 0.0; return; }
    if s.seen == 0.0 { log(&format!("in the view of {by}")); }
    s.seen += 0.2;
    if s.seen < 1.2 { return; }
    s.seen = 0.0;
    s.quiet = now + 8000;
    crime(me, at, CRIMES[0], &[0x8F]); // 0x8F: the law knows of it at once, and who it was
    let had = timed(0x3E8_85A0, &[me[0], me[1]])[0] as i32;
    if had < STARS as i32 { log(&format!("seen by {by}")); stars(STARS); }
    sighted(me);
}
const SOLDIER: u64 = 0x8E56_118D_0FDD_776D; // the model sa_army
