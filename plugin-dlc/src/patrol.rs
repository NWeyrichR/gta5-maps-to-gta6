//! Police on patrol. The patrol car and the police motorcycle stand in the lists of the ordinary traffic (tools/cars.py), so the game puts them on the road where and when it puts any car; a driver of the traffic sits in them.
//! Here such a driver gives way to a crew from the game's own sets of people (uniform, weapons and side come with them), which drives on with the game's own task.
//! vdlc_patrol.txt (tools/patrol.py) tells how much police a district wants: "x y z crew(hash) people", many points in tourist streets, few in poor ones and the country. The points are only counted; nothing appears at them.
use super::*;
const CREATE: usize = 0x4BC_8E80; // _CREATE_PED_POPULATION_SET (set, place, heading, .., type of the promise)
const SEAT: usize = 0x4BF_A240; // TASK_WARP_PED_INTO_VEHICLE: by the person's own tasks, which let the animation end. SET_PED_INTO_VEHICLE (4BF8EA0) tears them out of it at once
pub const FREE: usize = 0x4A8_A720; // IS_VEHICLE_SEAT_FREE
pub const DRIVE: usize = 0x44C_9430; // TASK_VEHICLE_DRIVE_WANDER (person, vehicle, m/s, how, 0)
const OURS: usize = 0x3C1_2F00; // SET_ENTITY_AS_MISSION_ENTITY
const AWAY: usize = 0x4A8_0530; // DELETE_VEHICLE (address of the identity)
const USING: usize = 0x4BF_5050; // GET_VEHICLE_PED_IS_USING
const ENTER: usize = 0x4BF_A020; // TASK_ENTER_VEHICLE (person, vehicle, ms, seat, pace, how)
const SPEED: usize = 0x3C0_A900;
const DEAD: usize = 0x3C0_DDB0;
const FIGHTS: usize = 0x3CD_46A0; // IS_PED_IN_COMBAT (person, 0)
const LEVEL: usize = 0x3E8_85A0;
const INSIDE: usize = 0x4BF_5E90; // IS_PED_IN_ANY_VEHICLE
const GONE: usize = 0x3C0_6FF0; // DELETE_ENTITY (address of the identity)
const DRIVER: usize = 0x4A8_5110; // GET_PED_IN_VEHICLE_SEAT (vehicle, seat)
const SEEN: usize = 0x3C0_E320; // IS_ENTITY_ON_SCREEN
const EXISTS: usize = 0x3C0_7510;
const LEAVE: usize = 0x3C1_2F70;
const MODEL_OF: usize = 0x3C0_A460;
const CARS: [u64; 2] = [0xbf0a_70c5_2349_c98f, 0x9e72_6dff_c8d2_2dec]; // the patrol car, the police motorcycle
struct Point { at: [f32; 3], crew: u32, people: u8 }
struct Seat { car: [u64; 2], seat: i32, crew: u32, promise: usize, who: [u64; 2], since: u64, done: bool, asked: u64 }
/// one officer of ours at work: `since` when last seen in a vehicle, `sent` when told to get in again, `slow` since when the vehicle stands
struct Officer { who: [u64; 2], car: [u64; 2], seat: i32, since: u64, sent: u64, slow: u64, tries: u8 }
#[derive(Default)]
struct State { next: u64, seen: std::collections::HashSet<u64>, seats: Vec<Seat>, thin: Vec<[u64; 2]>, thinned: u32, out: Vec<Officer>, look: u64, stood: u32, back: u32, gone: u32, made: u32, failed: u32, removed: u32, said: u32 }
static STATE: std::sync::Mutex<Option<State>> = std::sync::Mutex::new(None);
fn points() -> &'static Vec<Point> {
    static P: std::sync::OnceLock<Vec<Point>> = std::sync::OnceLock::new();
    P.get_or_init(|| std::fs::read_to_string(here().join("vdlc_patrol.txt")).unwrap_or_default().lines().filter_map(|l| {
        let w: Vec<&str> = l.split_whitespace().collect();
        let f = |i: usize| w.get(i)?.parse::<f32>().ok();
        Some(Point { at: [f(0)?, f(1)?, f(2)?], crew: u32::from_str_radix(w.get(3)?, 16).ok()?, people: w.get(4)?.parse().ok()? })
    }).collect())
}
fn far(a: &[f32; 3], b: &[f32; 3]) -> f32 { (0..3).map(|i| (a[i] - b[i]).powi(2)).sum::<f32>().sqrt() }
/// for study: every vehicle around, its speed, distance and who drives
pub unsafe fn riders() {
    let me = timed(0x450_4480, &[]);
    let mut m16 = [0u64; 16];
    m16[0] = me[0]; m16[1] = me[1];
    let p = timed(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
    let mine = [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)];
    for e in plates::cars(m16) {
        let p = timed(GET_ENTITY_COORDS, &[e[0], e[1], 1]);
        let at = [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)];
        let d = timed(DRIVER, &[e[0], e[1], -1i32 as u32 as u64]);
        let there = d[1] != 0 && timed(EXISTS, &[d[0], d[1]])[0] & 1 == 1;
        log(&format!("rider {:x} speed {:.1} far {:.0} driver {} free {} number {:x} at {:.1} {:.1}", timed(MODEL_OF, &[e[0], e[1]])[0], f32::from_bits(timed(SPEED, &[e[0], e[1]])[0] as u32), far(&mine, &at), there as u8, timed(FREE, &[e[0], e[1], -1i32 as u32 as u64])[0] & 1, e[1], at[0], at[1]));
    }
}
/// San Andreas' and our own people of the law: a car with one of them in it was sent by the dispatch or has its crew
fn law(model: u64) -> bool { static L: std::sync::OnceLock<Vec<u64>> = std::sync::OnceLock::new(); L.get_or_init(|| models("vdlc_law.txt")).contains(&model) }
/// motorcycles, quads and bicycles
fn open(model: u64) -> bool { static L: std::sync::OnceLock<Vec<u64>> = std::sync::OnceLock::new(); L.get_or_init(|| models("vdlc_open.txt")).contains(&model) }
fn models(file: &str) -> Vec<u64> { std::fs::read_to_string(here().join(file)).unwrap_or_default().split_whitespace().filter_map(|w| u64::from_str_radix(w, 16).ok()).collect() }
const ANYBODY: u32 = 0xc2d7fae7; // the set sa_anybody
/// every quarter of a second, from the game's thread: police vehicles new in the traffic ask for their crew, or go where the district has enough
pub unsafe fn patrol(now: u64, me: [u64; 16]) {
    if points().is_empty() { return; }
    let Ok(mut g) = STATE.try_lock() else { return };
    let s = g.get_or_insert_with(Default::default);
    if now < s.next { return; }
    s.next = now + 250;
    if s.seen.len() > 4000 { s.seen.clear(); }
    let p = timed(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
    let here_ = [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)];
    let stars = timed(LEVEL, &[me[0], me[1]])[0] as u32;
    for e in plates::cars(me) {
        let model = timed(MODEL_OF, &[e[0], e[1]])[0];
        if s.seen.contains(&e[1]) || !(CARS.contains(&model) || open(model)) { continue; }
        let who = timed(DRIVER, &[e[0], e[1], -1i32 as u32 as u64]);
        let driven = who[1] != 0 && timed(EXISTS, &[who[0], who[1]])[0] & 1 == 1;
        // the game makes the driver of a car of the traffic only when it comes near (20 to 40 m). Behind glass nobody sees that, but a motorcycle runs along with nobody on it
        if !driven && f32::from_bits(timed(SPEED, &[e[0], e[1]])[0] as u32) < 1.0 { continue; } // parked
        if !CARS.contains(&model) {
            s.seen.insert(e[1]);
            if !driven { s.seats.push(Seat { car: e, seat: -1, crew: ANYBODY, promise: 0, who: [0; 2], since: now, done: false, asked: 0 }); }
            continue;
        }
        let p = timed(GET_ENTITY_COORDS, &[e[0], e[1], 1]);
        let at = [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)];
        // sometimes the game itself seats one officer, of any force. With stars such a car was sent by the dispatch and stays as it is
        if who[1] == me[1] && driven || (stars > 0 && driven && law(timed(MODEL_OF, &[who[0], who[1]])[0])) { s.seen.insert(e[1]); continue; }
        let hidden = far(&here_, &at) > 60.0 || timed(SEEN, &[e[0], e[1]])[0] & 1 == 0;
        if !hidden && driven { continue; } // nobody changes seats before the player's eyes; later, then
        s.seen.insert(e[1]);
        let around = points().iter().filter(|q| far(&q.at, &at) < 250.0).count();
        let bike = model == CARS[1];
        let Some(q) = points().iter().filter(|q| (q.people == 1) == bike).min_by(|a, b| far(&a.at, &at).total_cmp(&far(&b.at, &at))) else { continue };
        // as many as the district wants: all of them where fifteen points or more are around, one in twenty where there is none
        let luck = (e[1].wrapping_mul(0x9E37_79B9_7F4A_7C15) >> 40) as f32 / (1u64 << 24) as f32;
        if luck > (around as f32 / 15.0).clamp(0.05, 1.0) { s.thin.push(e); continue; }
        for k in 0..q.people as i32 { s.seats.push(Seat { car: e, seat: k - 1, crew: q.crew, promise: 0, who: [0; 2], since: now, done: false, asked: 0 }); }
    }
}
unsafe fn erase(who: [u64; 2]) {
    if native(EXISTS, &who)[0] & 1 == 0 { return; }
    native(OURS, &[who[0], who[1], 1, 1]);
    let mut id = who;
    native(GONE, &[id.as_mut_ptr() as u64]);
}
/// who sat in it goes; the player and those of `keep` stay
unsafe fn clear(car: [u64; 2], seats: &[i32], keep: &[u64]) {
    let me = native(0x450_4480, &[]);
    for k in seats {
        let w = native(DRIVER, &[car[0], car[1], *k as u32 as u64]);
        if w[1] != 0 && w[1] != me[1] && native(EXISTS, &[w[0], w[1]])[0] & 1 == 1 && !keep.contains(&w[1]) { erase([w[0], w[1]]); }
    }
}
unsafe fn drive(who: &[u64; 2], car: &[u64; 2]) { native(DRIVE, &[who[0], who[1], car[0], car[1], 10f32.to_bits() as u64, 0x10_4083, 0]); }
/// Far away, or out of sight and not near: only then may something of ours go. The user saw vehicles vanish beside them (2026-12-30)
unsafe fn unseen(e: &[u64; 2]) -> bool {
    let me = native(0x450_4480, &[]);
    let at = |e: &[u64]| { let p = native(GET_ENTITY_COORDS, &[e[0], e[1], 1]); [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)] };
    let d = far(&at(&me[..2]), &at(e));
    d > 180.0 || d > 90.0 && native(SEEN, &[e[0], e[1]])[0] & 1 == 0
}
/// vehicles that should go but could be seen: they stay until nobody can
static LATER: std::sync::Mutex<Vec<[u64; 2]>> = std::sync::Mutex::new(Vec::new());
/// a person of ours who is not wanted any more: out of sight they go, else they belong to the game, which lets them walk away
unsafe fn dismiss(who: &[u64; 2]) {
    let mut id = *who;
    native(if unseen(who) { GONE } else { LEAVE }, &[id.as_mut_ptr() as u64]);
}
/// a vehicle whose driver could not be made would stand in the lane: it goes, unless somebody (the player, say) sits in it or gets in
unsafe fn remove(car: [u64; 2]) -> bool {
    let me = native(0x450_4480, &[]);
    if native(EXISTS, &car)[0] & 1 == 0 { return false; }
    if !unseen(&car) { if let Ok(mut l) = LATER.lock() { if l.len() < 64 && !l.contains(&car) { l.push(car); } } return false; }
    if native(USING, &[me[0], me[1], 0])[1] != car[1] { clear(car, &[-1, 0, 1, 2], &[]); }
    if native(EXISTS, &car)[0] & 1 == 0 || native(FREE, &[car[0], car[1], -1i32 as u32 as u64])[0] & 1 == 0 || native(USING, &[me[0], me[1], 0])[1] == car[1] { return false; }
    native(OURS, &[car[0], car[1], 1, 1]);
    let mut id = car;
    native(AWAY, &[id.as_mut_ptr() as u64]);
    true
}
/// from a script that keeps people: makes the crew and seats it
pub unsafe fn crews(kind: impl FnOnce() -> u32) {
    let Ok(mut g) = STATE.try_lock() else { return };
    let Some(s) = g.as_mut() else { return };
    let now = GetTickCount64();
    for car in std::mem::take(&mut s.thin) { if remove(car) { s.thinned += 1; } }
    if now > s.look {
        s.look = now + 1_000;
        let wait = LATER.lock().map(|mut l| std::mem::take(&mut *l)).unwrap_or_default();
        for car in wait { if remove(car) { s.removed += 1; } }
        let me = native(0x450_4480, &[]);
        let calm = native(LEVEL, &[me[0], me[1]])[0] as u32 == 0; // with stars they leave their cars for good reasons
        let (mut stood, mut back, mut gone) = (0, 0, 0);
        let mut empty = Vec::new();
        s.out.retain_mut(|o| {
            if native(EXISTS, &o.who)[0] & 1 == 0 { return false; }
            if native(DEAD, &o.who)[0] & 1 == 1 { return false; }
            if native(INSIDE, &[o.who[0], o.who[1], 0, 0, 0])[0] & 1 == 1 {
                o.since = now;
                if o.sent != 0 { o.sent = 0; back += 1; if o.seat == -1 { drive(&o.who, &o.car); } }
                // a driver who stands for half a minute (longer than any red light) has lost the task
                if o.seat == -1 && calm {
                    if f32::from_bits(native(SPEED, &o.car)[0] as u32) > 1.0 || o.slow == 0 { o.slow = now; }
                    if now > o.slow + 30_000 { o.slow = now; drive(&o.who, &o.car); }
                }
                return true;
            }
            if !calm || native(FIGHTS, &[o.who[0], o.who[1], 0, 0])[0] & 1 == 1 { o.since = now; o.sent = 0; return true; }
            let car = native(EXISTS, &o.car)[0] & 1 == 1;
            // the game takes a car away when it wants, but not the people we made: those would stand where it was for ever
            if !car && now > o.since + 4_000 || now > o.since + 45_000 {
                native(OURS, &[o.who[0], o.who[1], 1, 1]);
                dismiss(&o.who);
                stood += 1;
                if car && o.seat == -1 { empty.push(o.car); }
                return false;
            }
            if car && now > o.since + 4_000 && (o.sent == 0 || now > o.sent + 12_000) && o.tries < 6 {
                o.sent = now;
                o.tries += 1;
                native(ENTER, &[o.who[0], o.who[1], o.car[0], o.car[1], 10_000, o.seat as u32 as u64, 1f32.to_bits() as u64, 1]);
            }
            true
        });
        for c in empty { if remove(c) { gone += 1; } }
        if stood + back + gone > 0 { s.stood += stood; s.back += back; s.gone += gone; log(&format!("patrols: {} officers back in their vehicles, {} left behind taken away, {} empty vehicles taken away", s.back, s.stood, s.gone)); }
    }
    if s.seats.is_empty() { return; }
    let mut n = 0;
    let mut kind_of = None;
    let mut kind = Some(kind);
    let ours: Vec<u64> = s.seats.iter().map(|q| q.who[1]).chain(s.out.iter().map(|o| o.who[1])).filter(|w| *w != 0).collect();
    for q in s.seats.iter_mut() {
        if native(EXISTS, &q.car)[0] & 1 == 0 {
            if q.promise != 0 && q.who == [0; 2] && get::<u8>(q.promise + 0x12).unwrap_or(0) < 5 && now < q.since + 15_000 { continue; } // still being made
            q.done = true;
            let id: [u64; 2] = if q.who != [0; 2] { q.who } else if q.promise != 0 { get(q.promise + 0x28).unwrap_or([0; 2]) } else { [0; 2] };
            if native(EXISTS, &id)[0] & 1 == 1 { dismiss(&id); }
            continue;
        }
        if q.promise == 0 && now > q.since + 15_000 { q.done = true; s.failed += 1; if q.seat == -1 && remove(q.car) { s.removed += 1; } continue; }
        if q.promise == 0 {
            if n == 2 { continue; }
            n += 1;
            let t = *kind_of.get_or_insert_with(|| (kind.take().unwrap())());
            if t == 0 { return; }
            let p = native(GET_ENTITY_COORDS, &[q.car[0], q.car[1], 1]);
            let up = (f32::from_bits(p[1] as u32) + 4.0 + 2.0 * (q.seat + 1) as f32).to_bits() as u64;
            q.promise = native(CREATE, &[q.crew as u64, p[0], up, 0, 0, 0, 0, 0, 0, 0, 0, t as u64])[0] as usize;
            q.since = now;
            if q.promise == 0 { q.done = true; s.failed += 1; if q.seat == -1 && remove(q.car) { s.removed += 1; } }
            continue;
        }
        if q.who == [0; 2] {
            let state = get::<u8>(q.promise + 0x12).unwrap_or(0);
            if state < 5 && now < q.since + 15_000 { continue; }
            q.who = get(q.promise + 0x28).unwrap_or([0; 2]);
            q.since = now;
            if native(EXISTS, &q.who)[0] & 1 == 0 { q.done = true; s.failed += 1; if q.seat == -1 && remove(q.car) { s.removed += 1; } continue; }
        }
        // the seat is not always taken at the first call; the officer is ours until it is, or they would stand in a heap where they were made
        let mut id = q.who;
        if native(EXISTS, &id)[0] & 1 == 0 { q.done = true; s.failed += 1; continue; }
        if native(INSIDE, &[id[0], id[1], 0, 0, 0])[0] & 1 == 0 {
            if now > q.since + 5_000 {
                q.done = true;
                s.failed += 1;
                dismiss(&id);
                if q.seat == -1 && remove(q.car) { s.removed += 1; }
                continue;
            }
            if q.seat == -1 {
                clear(q.car, &[-1, 0, 1, 2], &ours);
            }
            // whoever was erased still sits there for a moment. Two in one seat: the game falls over their animations soon after (2026-12-30)
            if native(FREE, &[q.car[0], q.car[1], q.seat as u32 as u64])[0] & 1 == 0 { continue; }
            if now > q.asked + 700 { q.asked = now; native(SEAT, &[id[0], id[1], q.car[0], q.car[1], q.seat as u32 as u64]); }
            continue;
        }
        q.done = true;
        if q.seat == -1 { drive(&id, &q.car); }
        s.out.push(Officer { who: id, car: q.car, seat: q.seat, since: now, sent: 0, slow: 0, tries: 0 });
        native(LEAVE, &[id.as_mut_ptr() as u64]);
        s.made += 1;
    }
    s.seats.retain(|q| !q.done);
    if s.made + s.failed > s.said { s.said = s.made + s.failed; log(&format!("patrols: {} officers in their vehicles, {} not made, {} vehicles taken away, {} too many for their district", s.made, s.failed, s.removed, s.thinned)); }
}
