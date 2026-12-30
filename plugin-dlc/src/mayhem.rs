//! The second half of San Andreas' codes (docs/CHEATS.md): what people, drivers and cars do while a code is on. Everything here is asked of the game by its own script functions.
use super::*;
use std::collections::{HashMap, HashSet};
use std::sync::{atomic::AtomicBool, Mutex};
pub const LASTING: [&str; 17] = ["riot", "riot_fight", "peds_attack", "bounty", "all_armed", "mad_drivers", "bubble", "smash", "nitro", "handling", "driver", "cars_fly", "boats_fly", "punch", "recruit_pistol", "recruit_ak", "recruit_rocket"];
pub static RESPECT: AtomicBool = AtomicBool::new(false); // no rival gang harasses the player
const HAND: u32 = 0x5875_B5DC;
const GUNS: [u32; 6] = [HAND, 0x241C_85A2, 0x817F_229B, 0xF238_661C, 0x5DD5_E66D, 0x29E4_8687]; // K17, Micro Uzi, Tec-9, pump shotgun, AK, bat
const RIDE: usize = 0x4BF_5050;
const PULL: usize = 0x3C0_AAB0; // GET_ENTITY_VELOCITY
const PUSH: usize = 0x3C1_4F10; // SET_ENTITY_VELOCITY
const FORWARD: usize = 0x3C0_9E60;
const HEADING: usize = 0x3C0_9ED0;
const TURN: usize = 0x3C1_3B80;
const LIFT: usize = 0x4A9_34E0; // SET_VEHICLE_GRAVITY
const POWER: usize = 0x4A9_2630; // _SET_VEHICLE_CHEAT_POWER_INCREASE, for this frame
const SEAT: usize = 0x4A8_5110; // GET_PED_IN_VEHICLE_SEAT
const FIGHT: usize = 0x44C_4990; // TASK_COMBAT_PED
/// weapons for others than the player, and those who follow the player from now on: both need a script that keeps people (cheats::gifts)
pub static ARMS: Mutex<Vec<([u64; 2], u32)>> = Mutex::new(Vec::new());
pub static JOIN: Mutex<Vec<[u64; 2]>> = Mutex::new(Vec::new());
#[derive(Default)]
struct State { next: u64, seen: HashSet<u64>, busy: HashMap<u64, u64>, g: bool, hit: u64 }
static STATE: Mutex<Option<State>> = Mutex::new(None);
unsafe fn v3(p: [u64; 16]) -> [f32; 3] { [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)] }
unsafe fn push(e: [u64; 2], v: [f32; 3]) { timed(PUSH, &[e[0], e[1], v[0].to_bits() as u64 | (v[1].to_bits() as u64) << 32, v[2].to_bits() as u64]); }
unsafe fn place(e: [u64; 2]) -> [f32; 3] { v3(timed(GET_ENTITY_COORDS, &[e[0], e[1], 1])) }
fn far(a: [f32; 3], b: [f32; 3]) -> f32 { ((a[0] - b[0]).powi(2) + (a[1] - b[1]).powi(2) + (a[2] - b[2]).powi(2)).sqrt() }
unsafe fn yes(f: usize, a: &[u64]) -> bool { timed(f, a)[0] as u8 & 1 == 1 }
/// living people on foot or in cars round the player, the nearest first
unsafe fn people(me: [u64; 16]) -> Vec<([u64; 2], f32)> {
    let list = room() + 0x7000;
    std::ptr::write_bytes(list as *mut u8, 0, 0x800);
    timed(0x4BC_B640, &[me[0], me[1], list as u64, u64::MAX]);
    let l = get::<usize>(list).unwrap_or(0);
    let n = get::<u32>(l + 8).unwrap_or(0).min(100) as usize;
    let at = place([me[0], me[1]]);
    let mut o: Vec<_> = (0..n).filter_map(|i| get::<[u64; 2]>(l + 0x28 + 16 * i)).filter(|e| e[1] != 0 && yes(0x4BD_0A10, e) && !yes(0x4BD_0030, &[e[0], e[1], 1])).map(|e| (e, far(place(e), at))).collect();
    o.sort_by(|a, b| a.1.total_cmp(&b.1));
    o
}
/// a code was switched
pub unsafe fn switched(e: &str, on: bool, me: [u64; 16]) {
    if e == "punch" { for g in [0xA00F_C1E4u64, 0xD493_21D4] { timed(0x4BD_6040, &[me[0], me[1], g, (if on { 20f32 } else { 1.0 }).to_bits() as u64]); } } // bare hands and what is swung
    if !on && ["riot", "riot_fight", "peds_attack", "bounty"].contains(&e) { for (p, _) in people(me) { if !yes(0x4BD_0840, &[p[0], p[1], 0, 0, 0]) { timed(0x44B_D630, &[p[0], p[1], 1, 0]); } } }
    if let Ok(mut g) = STATE.try_lock() { *g = Some(State::default()); }
}
pub unsafe fn frame(now: u64, me: [u64; 16], on: &HashSet<&'static str>) {
    if !on.iter().any(|e| LASTING.contains(e)) { return; }
    let Ok(mut g) = STATE.try_lock() else { return };
    let s = g.get_or_insert_with(State::default);
    let has = |e: &str| on.contains(e);
    let ride = timed(RIDE, &[me[0], me[1], 0]);
    if ride[1] != 0 {
        let car = [ride[0], ride[1]];
        if has("nitro") && (gangs::key(1) || gangs::key(0x11)) { timed(POWER, &[car[0], car[1], 8f32.to_bits() as u64]); }
        let model = timed(0x3C0_A460, &car)[0];
        let mut v = v3(timed(PULL, &[car[0], car[1], 0]));
        let speed = far(v, [0.0; 3]);
        let ground = yes(0x4A8_A420, &car);
        if (has("handling") || has("driver")) && ground && speed > 6.0 { v[2] -= 0.35; push(car, v); } // twice its weight on the wheels: it holds the road
        let boat = yes(0x4A8_97E0, &[model]);
        if (has("boats_fly") && boat) || (has("cars_fly") && !boat && !yes(0x4A8_9900, &[model]) && !yes(0x4A8_9960, &[model])) {
            let climb = gangs::key(0x26) as i32 - gangs::key(0x28) as i32; // arrows up and down
            if speed > 14.0 && (climb > 0 || !ground) {
                let f = v3(timed(FORWARD, &car));
                let turn = gangs::key(0x41) as i32 - gangs::key(0x44) as i32; // A and D
                let h = f32::from_bits(timed(HEADING, &car)[0] as u32);
                if turn != 0 { timed(TURN, &[car[0], car[1], (h + turn as f32 * 0.025).rem_euclid(std::f32::consts::TAU).to_bits() as u64]); }
                let n = f[0].hypot(f[1]).max(0.01);
                let go = (v[0].hypot(v[1]) + if gangs::key(0x57) { 0.35 } else if gangs::key(0x53) { -0.5 } else { -0.02 }).clamp(0.0, 70.0);
                push(car, [f[0] / n * go, f[1] / n * go, v[2] + ((climb as f32 * 14.0) - v[2]) * 0.12]);
            }
        }
        if (has("smash") || has("bubble")) && now > s.hit && yes(0x3C0_D360, &car) {
            let at = place(car);
            if let Some(c) = plates::cars(me).into_iter().filter(|c| *c != car).map(|c| (c, far(place(c), at))).filter(|c| c.1 < 6.5).min_by(|a, b| a.1.total_cmp(&b.1)) {
                s.hit = now + 400;
                if has("smash") { cheats::blow(c.0); } else { timed(LIFT, &[c.0[0], c.0[1], 0]); let u = v3(timed(PULL, &[c.0[0], c.0[1], 0])); push(c.0, [u[0], u[1], u[2] + 2.5]); }
            }
        }
    }
    // G at somebody in the sights: they join the player with the weapon of the code
    let gun = if has("recruit_rocket") { 0x1FEF_3CBD } else if has("recruit_ak") { 0x5DD5_E66D } else if has("recruit_pistol") { HAND } else { 0 };
    let down = gun != 0 && gangs::key(0x47);
    if down && !s.g {
        let mut c = Cells([0; 16]);
        if yes(0x44F_F1E0, &[0, c.0.as_mut_ptr() as u64]) && c.0[1] != 0 && yes(0x4BD_0A10, &[c.0[0], c.0[1]]) {
            let e = [c.0[0], c.0[1]];
            if let (Ok(mut j), Ok(mut a)) = (JOIN.lock(), ARMS.lock()) { j.push(e); a.push((e, gun)); }
        }
    }
    s.g = down;
    if now < s.next { return; }
    s.next = now + 1500;
    if has("mad_drivers") {
        for c in plates::cars(me) {
            if c[0] == ride[0] && c[1] == ride[1] { continue; }
            let d = timed(SEAT, &[c[0], c[1], u32::MAX as u64]);
            if d[1] == 0 || !s.seen.insert(d[1] ^ d[0]) { continue; }
            timed(0x4BD_6800, &[d[0], d[1], 1f32.to_bits() as u64]); // SET_DRIVER_AGGRESSIVENESS
            timed(0x44C_2D50, &[d[0], d[1], 38f32.to_bits() as u64]); // SET_DRIVE_TASK_CRUISE_SPEED
        }
    }
    let (riot, clubs, hunt) = (has("riot"), has("riot_fight"), has("peds_attack") || has("bounty"));
    if !(riot || clubs || hunt || has("all_armed")) { return; }
    let l = people(me);
    for (i, (e, d)) in l.iter().enumerate().take(24) {
        if *d > 60.0 { break; }
        let id = e[0] ^ e[1];
        if s.seen.insert(id) {
            if let Ok(mut a) = ARMS.lock() { a.push((*e, if clubs { 0x29E4_8687 } else { GUNS[(id % GUNS.len() as u64) as usize] })); }
            for (k, v) in [(5, 1), (46, 1), (17, 0)] { timed(0x3CD_7A40, &[e[0], e[1], k, v]); } // fights armed ones, never runs
            timed(0x4BD_8D60, &[e[0], e[1], 0, 0]);
        }
        if s.busy.get(&id).copied().unwrap_or(0) > now || !(riot || clubs || hunt) { continue; }
        // in a riot each takes the nearest other one; the hunted player is everybody's
        let at = place(*e);
        let t = if hunt { Some([me[0], me[1]]) } else { l.iter().enumerate().filter(|(j, _)| *j != i).map(|(_, x)| (x.0, far(place(x.0), at))).min_by(|a, b| a.1.total_cmp(&b.1)).map(|x| x.0) };
        if let Some(t) = t { timed(FIGHT, &[e[0], e[1], t[0], t[1], 0, 0, 0, 16]); s.busy.insert(id, now + 12_000); }
    }
}
