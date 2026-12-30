//! San Andreas' cheats (docs/CHEATS.md), typed on the keyboard or pressed on a controller. As there, no word is kept: the last 6 to 29 letters, read backwards, give a CRC-32, and that number is looked for in San Andreas' own
//! table. So all words that open the same cheat work, the published pairs and any other. The controller's codes are those of the PlayStation 2.
use super::*;
include!("cheats_table.rs");
include!("cheats_cars.rs");
const HEALTH: usize = 0x3C1_3BE0; // SET_ENTITY_HEALTH
const MOST: usize = 0x3C0_A3E0; // GET_ENTITY_MAX_HEALTH
const ARMOUR: usize = 0x4BD_7A70;
const MOST_STARS: usize = 0x3E9_0B70;
const NO_STARS: usize = 0x3E8_3400;
const LEVEL: usize = 0x3E8_85A0;
const WEATHER: usize = 0x3E9_20D0; // SET_WEATHER_TYPE (name, 0, 1, change slowly, seconds, 0, 0)
const PACE: usize = 0x3E9_1720; // SET_TIME_SCALE
const AMMO: usize = 0x4A9_0B70;
const CLIP: usize = 0x4A9_0C30;
const EXPLODE: usize = 0x4A8_1600;
const TRAFFIC: usize = 0x4A9_28F0; // the most the traffic may be
const PARKED: usize = 0x4A9_0870;
const PEOPLE: usize = 0x4BD_8960; // for one frame
const HOUR: usize = 0x3CD_0E10;
const JUMPING: usize = 0x4BD_0EA0;
const PUSH: usize = 0x3C1_4F10; // SET_ENTITY_VELOCITY
const PULL: usize = 0x3C0_AAB0; // GET_ENTITY_VELOCITY
const RIDES: usize = 0x4BF_5E90;
const RIDE: usize = 0x4BF_5050; // GET_VEHICLE_PED_IS_USING
const BREATH: usize = 0x4BD_9A50;
const STAMINA: usize = 0x4BD_B850; // how fast it goes
const BOX: u32 = 0xEDE1_1BCF;
#[link(name = "user32")]
extern "system" { fn GetAsyncKeyState(k: i32) -> i16; fn GetForegroundWindow() -> usize; fn GetWindowThreadProcessId(w: usize, p: *mut u32) -> u32; }
#[link(name = "kernel32")]
extern "system" { fn LoadLibraryA(n: *const u8) -> usize; fn GetProcAddress(m: usize, n: *const u8) -> usize; }
/// San Andreas' three sets with GTA VI's nearest: how much ammunition (0: a thing without) and the weapon
const KITS: [(&str, &[(u32, u32)]); 3] = [
    // knuckles, bat, Molotov cocktails, 9 mm, pump shotgun, Micro Uzi, AK-47, rocket launcher
    ("weapons1", &[(0, 0xE957_8D10), (0, 0x29E4_8687), (10, 0x517A_B3F0), (180, 0x5875_B5DC), (50, 0xF238_661C), (300, 0x241C_85A2), (300, 0x5DD5_E66D), (10, 0x1FEF_3CBD)]),
    // knife, Desert Eagle, sawn-off, Tec-9, M4, sniper rifle, grenades
    ("weapons2", &[(0, 0x4969_611C), (100, 0x29EB_8AE0), (50, 0xDD26_FA33), (300, 0x817F_229B), (300, 0x298D_4E30), (50, 0x13A8_DC79), (10, 0xC24E_18BF)]),
    // hammer (no chainsaw), a second pistol, combat shotgun, MP5, M4, rocket launcher, satchel charges
    ("weapons3", &[(0, 0x573F_E73A), (180, 0x6370_1876), (60, 0xA4C5_1AAE), (300, 0x9B87_7501), (300, 0x298D_4E30), (10, 0x1FEF_3CBD), (10, 0x25EA_E03C)]),
];
/// GIVE_WEAPON_TO_PED_WITH_OPTIONS (person, order, nothing, type of the promise): how VI's own scripts arm a main character, whose things are kept apart from other people's (their number is C00000xx; kits are refused for it).
/// The order, 48 bytes: +10 the weapon, +14 or its build, +18 how the ammunition is counted (0 full magazines, 1 rounds), +1C how many, +20 the place it goes to, +24 flags
const GIVE: usize = 0x4A8_7F20;
static TRIES: std::sync::Mutex<Vec<[u32; 6]>> = std::sync::Mutex::new(Vec::new());
pub fn weapon(k: [u32; 6]) { if let Ok(mut l) = TRIES.lock() { l.push(k); } }
/// San Andreas' vehicle codes and what GTA VI has nearest
const CARS: [(&str, u64); 17] = [
    ("rhino", 0x833f_7939_ecb6_a4e3), ("hydra", 0x6c00_88be_0b14_40a1), ("hunter", 0x8be7_2b31_90f3_264e), ("rancher", 0xfdf0_d712_cd97_f52c), ("bloodring", 0x606b_3275_2096_2239),
    ("hotring1", 0x5416_13f9_417c_82ba), ("hotring2", 0xa7f6_af9f_0637_077c), ("romero", 0x8db3_b5e2_06ea_ca67), ("stretch", 0xd97c_b42a_0c5c_c67d), ("trash", 0xb961_de72_c18e_df77),
    ("caddy", 0x3cbd_42c5_0f14_6e14), ("quad", 0xfda9_bea1_d416_f987), ("tanker", 0xa2d9_8d0b_ff75_babb), ("dozer", 0xc5d7_b9cd_1ca9_d5de), ("stunt", 0xa10b_b1f7_eda7_d841), ("vortex", 0x1088_0fec_5b24_5c35), ("monster", 0xae4c_6db4_025a_b2fe),
];
/// _CREATE_VEHICLE_FROM_SETUP_ASYNC (setup, owner, type of the promise). The setup, 0x60 bytes: +0 model (64 bits), +8 its build, +20 place, +30 heading, +38.. switches (as VI's own simpler maker 4AB96F0 fills them)
const MAKE: usize = 0x4A8_0260;
const AHEAD: usize = 0x3C0_BD10; // GET_OFFSET_FROM_ENTITY_IN_WORLD_COORDS
static WANTED: std::sync::Mutex<Vec<u64>> = std::sync::Mutex::new(Vec::new());
pub fn vehicle(m: u64) { if let Ok(mut l) = WANTED.lock() { l.push(m); } }
unsafe fn bring(m: u64, kind: u32) {
    let me = native(0x450_4480, &[]);
    let far = if [0x6c00_88be_0b14_40a1, 0x8be7_2b31_90f3_264e, 0xa10b_b1f7_eda7_d841, 0x833f_7939_ecb6_a4e3].contains(&m) { 9f32 } else { 5.0 };
    let p = native(AHEAD, &[me[0], me[1], (far.to_bits() as u64) << 32, 0]);
    let h = f32::from_bits(native(0x3C0_9ED0, &[me[0], me[1]])[0] as u32);
    let mut c = [0u64; 14];
    c[0] = m;
    c[3] = 0xFFFF_FFFF_0000_0000;
    c[4] = p[0];
    c[5] = (f32::from_bits(p[1] as u32) + 0.6).to_bits() as u64;
    c[6] = ((h + std::f32::consts::FRAC_PI_2) % std::f32::consts::TAU).to_bits() as u64;
    c[7] = 0xFFFF_FFFF_0001_0001;
    c[8] = 0;
    c[9] = 1;
    c[10] = 0x4040_0000_0000_0000;
    c[13] = kind as u64;
    let r = native(MAKE, &c)[0];
    log(&format!("vehicle {m:x} asked for at {:.1} {:.1} {:.1}: promise {r:x}", f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)));
}
/// from a script that keeps people, for a weapon comes as a promise: one at a time
/// one vehicle blows up
pub unsafe fn blow(c: [u64; 2]) { timed(EXPLODE, &[c[0], c[1], 1, 0, 0, 0]); }
pub unsafe fn gifts(kind: impl FnOnce() -> u32) {
    let Ok(mut l) = TRIES.try_lock() else { return };
    let Ok(mut w) = WANTED.try_lock() else { return };
    let Ok(mut a) = mayhem::ARMS.try_lock() else { return };
    let joins: Vec<_> = mayhem::JOIN.try_lock().map(|mut j| j.drain(..).collect()).unwrap_or_default();
    for e in joins { gangs::adopt(native(0x450_4480, &[]), e); }
    if l.is_empty() && w.is_empty() && a.is_empty() { return; }
    let t = kind();
    if t == 0 { return; }
    if !w.is_empty() { bring(w.remove(0), t); return; }
    if l.is_empty() {
        let (e, k) = a.remove(0);
        if native(0x3C0_7510, &e)[0] & 1 == 0 { return; } // DOES_ENTITY_EXIST
        let p = native(GIVE, &[e[0], e[1], 0, 0, (k as u64) << 32 >> 32, 1 | 200 << 32, 0, 0, 0, t as u64])[0];
        native(0x4A8_ECA0, &[e[0], e[1], k as u64, 1, 0, 0, 0, 0]); // SET_CURRENT_PED_WEAPON
        log(&format!("{:x} gets {k:x}: promise {p:x}", e[0]));
        return;
    }
    let k = l.remove(0);
    let me = native(0x450_4480, &[]);
    let p = native(GIVE, &[me[0], me[1], 0, 0, k[0] as u64 | (k[1] as u64) << 32, k[2] as u64 | (k[3] as u64) << 32, k[4] as u64 | (k[5] as u64) << 32, 0, 0, t as u64])[0];
    log(&format!("weapon {k:x?} given: promise {p:x}"));
}
static ASKED: std::sync::Mutex<Vec<&'static str>> = std::sync::Mutex::new(Vec::new());
/// San Andreas' number of a word: CRC-32 of the letters from the last to the first, without the final xor
fn next(mut c: u32, b: u8) -> u32 { c ^= b as u32; for _ in 0..8 { c = if c & 1 == 1 { c >> 1 ^ 0xEDB8_8320 } else { c >> 1 }; } c }
fn typed(last: &[u8]) -> Option<&'static str> { // last: newest letter at the end
    let mut c = !0u32;
    for (i, b) in last.iter().rev().take(29).enumerate() {
        c = next(c, *b);
        if i >= 5 { if let Some(k) = KEYS.iter().find(|k| k.1 == c) { return Some(k.0); } }
    }
    None
}
fn ask(e: &'static str) { if let Ok(mut l) = ASKED.lock() { l.push(e); } }
/// for tests and for the order `cheat WORD`
pub fn word(w: &str) { match typed(w.to_uppercase().as_bytes()) { Some(e) => ask(e), None => match KEYS.iter().find(|k| k.0 == w) { Some(k) => ask(k.0), None => log("no such cheat") } } }
pub fn listen() {
    std::thread::spawn(|| unsafe {
        let (mut letters, mut buttons): (Vec<u8>, Vec<u8>) = (Vec::new(), Vec::new());
        let (mut down, mut held, mut wait) = ([false; 256], 0u16, 0u32);
        let lib = LoadLibraryA(b"xinput1_4.dll\0".as_ptr());
        let state = if lib != 0 { GetProcAddress(lib, b"XInputGetState\0".as_ptr()) } else { 0 };
        loop {
            std::thread::sleep(std::time::Duration::from_millis(5));
            let mut p = 0;
            GetWindowThreadProcessId(GetForegroundWindow(), &mut p);
            let ours = p == std::process::id();
            for k in (0x30..=0x39).chain(0x41..=0x5A) {
                let on = ours && GetAsyncKeyState(k) < 0;
                if on && !down[k as usize] {
                    letters.push(k as u8);
                    if letters.len() > 60 { letters.drain(..30); }
                    if let Some(e) = typed(&letters) { ask(e); letters.clear(); }
                }
                down[k as usize] = on;
            }
            if state == 0 || !ours { continue; }
            if wait > 0 { wait -= 1; continue; } // no controller: asked again every two seconds, a call without one is slow
            let get_state: extern "system" fn(u32, *mut u8) -> u32 = std::mem::transmute(state);
            let mut s = [0u8; 16];
            if get_state(0, s.as_mut_ptr()) != 0 { wait = 400; continue; }
            let w = u16::from_le_bytes([s[4], s[5]]);
            // order of the table: up down left right L1 R1 L2 R2 cross circle square triangle
            let bits = [w & 1 != 0, w & 2 != 0, w & 4 != 0, w & 8 != 0, w & 0x100 != 0, w & 0x200 != 0, s[6] > 60, s[7] > 60, w & 0x1000 != 0, w & 0x2000 != 0, w & 0x4000 != 0, w & 0x8000 != 0];
            let now = bits.iter().enumerate().fold(0u16, |a, (i, b)| a | (*b as u16) << i);
            for i in 0..12u8 {
                if now >> i & 1 == 1 && held >> i & 1 == 0 {
                    buttons.push(i);
                    if buttons.len() > 40 { buttons.drain(..20); }
                    if let Some(e) = PADS.iter().filter(|c| buttons.ends_with(c.1)).max_by_key(|c| c.1.len()) { ask(e.0); buttons.clear(); }
                }
            }
            held = now;
        }
    });
}
#[derive(Default)]
struct State { on: std::collections::HashSet<&'static str>, pace: i32, next: u64, clock: u64, up: bool, hour: Option<u64>, calm: u64 }
static STATE: std::sync::Mutex<Option<State>> = std::sync::Mutex::new(None);
unsafe fn say(on: bool) { tips::tip(4, BOX, 3.0, if on { "Cheat activated" } else { "Cheat deactivated" }); }
unsafe fn weather(name: u32) { timed(WEATHER, &[name as u64, 0, 1, 1, 8f32.to_bits() as u64, 0, 0]); }
/// every frame, from the game's thread
pub unsafe fn cheats(now: u64, me: [u64; 16]) {
    let Ok(mut g) = STATE.try_lock() else { return };
    let s = g.get_or_insert_with(State::default);
    let asked: Vec<&'static str> = ASKED.try_lock().map(|mut l| l.drain(..).collect()).unwrap_or_default();
    for e in asked {
        let mut on = true;
        let mut known = true;
        match e {
            "health" => {
                let most = timed(MOST, &[me[0], me[1], 0])[0] as u32 as u64;
                timed(HEALTH, &[me[0], me[1], most, 0, 0, 0, 0]);
                timed(ARMOUR, &[me[0], me[1], 100]);
                let car = timed(RIDE, &[me[0], me[1], 0]);
                if car[1] != 0 { timed(0x4A9_3300, &[car[0], car[1]]); } // the car is repaired as well
            }
            "weapons1" | "weapons2" | "weapons3" => if let Some(k) = KITS.iter().find(|k| k.0 == e) { for (n, w) in k.1 { weapon([*w, 0, (*n > 0) as u32, *n, 0, 0]); } },
            "stars_up" => eyes::stars(((timed(LEVEL, &[me[0], me[1]])[0] as u32).min(6) as usize + 2).min(6)),
            "six_stars" => eyes::stars(6),
            "stars_clear" => { timed(NO_STARS, &[me[0], me[1]]); }
            "suicide" => { timed(HEALTH, &[me[0], me[1], 0, 0, 0, 0, 0]); }
            "sunny" => weather(0x614A_1F91),
            "hot" => weather(0xF5A8_7B65),
            "overcast" => weather(0xBB89_8D2D),
            "rain" => weather(0x54A6_9840),
            "thunder" => weather(0xB677_829F),
            "fog" => weather(0x5974_E8E5),
            "fast" | "slow" => {
                s.pace = (s.pace + if e == "fast" { 1 } else { -1 }).clamp(-2, 2);
                timed(PACE, &[[0.25f32, 0.5, 1.0, 1.5, 2.0][(s.pace + 2) as usize].to_bits() as u64]);
            }
            "boom" => for c in plates::cars(me) { timed(EXPLODE, &[c[0], c[1], 1, 0, 0, 0]); },
            "never_wanted" | "invincible" | "ammo" | "fast_clock" | "midnight" | "evening" | "empty_streets" | "jump" | "bunny" | "oxygen" | "stamina" => {
                on = !s.on.remove(e);
                if on { s.on.insert(e); }
                let b = on as u64;
                match e {
                    "never_wanted" => { if on { timed(NO_STARS, &[me[0], me[1]]); } timed(MOST_STARS, &[if on { 0 } else { 6 }]); }
                    "ammo" => { timed(AMMO, &[me[0], me[1], b, 0]); timed(CLIP, &[me[0], me[1], b]); }
                    "invincible" if !on => { timed(0x3C1_4370, &[me[0], me[1], 0]); }
                    "midnight" => { s.on.remove("evening"); s.hour = on.then_some(0); }
                    "evening" => { s.on.remove("midnight"); s.hour = on.then_some(21); }
                    "empty_streets" => { let v = (if on { 0f32 } else { 1.0 }).to_bits() as u64; timed(TRAFFIC, &[v]); timed(PARKED, &[v]); }
                    "oxygen" => { timed(BREATH, &[me[0], me[1], (if on { 1e6f32 } else { 30.0 }).to_bits() as u64]); }
                    "stamina" => { timed(STAMINA, &[me[0], me[1], (if on { 0f32 } else { 1.0 }).to_bits() as u64]); }
                    _ => {}
                }
            }
            "parachute" => weapon([0xFBAB_5776, 0, 1, 1, 0, 0]),
            "adrenaline" => { s.calm = now + 30_000; timed(PACE, &[0.5f32.to_bits() as u64]); mayhem::switched("punch", true, me); }
            "rich_cars" | "poor_cars" => {
                on = !s.on.remove(e);
                for o in ["rich_cars", "poor_cars"] { s.on.remove(o); }
                if on { s.on.insert(e); }
                for (l, away) in [(&RICH[..], on && e == "poor_cars"), (&POOR[..], on && e == "rich_cars")] { for m in l { timed(0x4A9_3E50, &[*m, away as u64]); } } // SET_VEHICLE_MODEL_IS_SUPPRESSED
            }
            "respect" => { on = !s.on.remove(e); if on { s.on.insert(e); } mayhem::RESPECT.store(on, Relaxed); }
            _ if mayhem::LASTING.contains(&e) => {
                on = !s.on.remove(e);
                // of those that say what people do, and of the three that recruit, only the last one counts
                for set in [&["riot", "riot_fight", "peds_attack", "bounty"][..], &["recruit_pistol", "recruit_ak", "recruit_rocket"][..]] { if set.contains(&e) { s.on.retain(|o| !set.contains(o)); } }
                if on { s.on.insert(e); }
                mayhem::switched(e, on, me);
            }
            _ => match CARS.iter().find(|k| k.0 == e) { Some(k) => vehicle(k.1), None => known = false },
        }
        log(&format!("cheat {e}: {}", if !known { "known, but it does nothing yet" } else if on { "on" } else { "off" }));
        if known { say(on); }
    }
    if s.calm != 0 && now > s.calm { s.calm = 0; timed(PACE, &[[0.25f32, 0.5, 1.0, 1.5, 2.0][(s.pace + 2) as usize].to_bits() as u64]); if !s.on.contains("punch") { mayhem::switched("punch", false, me); } }
    mayhem::frame(now, me, &s.on);
    if s.on.contains("empty_streets") { timed(PEOPLE, &[0]); }
    // jumps: much higher, as in San Andreas; the push comes once for each jump
    let up = (s.on.contains("jump") && timed(JUMPING, &[me[0], me[1]])[0] & 1 == 1) || (s.on.contains("bunny") && timed(RIDES, &[me[0], me[1], 0, 0, 0])[0] & 1 == 1 && gangs::key(0x20));
    if up && !s.up {
        let ride = timed(RIDE, &[me[0], me[1], 0]);
        let e = if ride[1] != 0 { [ride[0], ride[1]] } else { [me[0], me[1]] };
        let v = timed(PULL, &[e[0], e[1], 0]);
        timed(PUSH, &[e[0], e[1], v[0], (if ride[1] != 0 { 9f32 } else { 13.0 }).to_bits() as u64]);
    }
    s.up = up;
    if now < s.next { return; }
    s.next = now + 1000;
    if s.on.contains("invincible") { timed(0x3C1_4370, &[me[0], me[1], 1]); }
    if s.on.contains("never_wanted") && timed(LEVEL, &[me[0], me[1]])[0] as u32 != 0 { timed(NO_STARS, &[me[0], me[1]]); }
    if let Some(h) = s.hour { timed(SET_CLOCK_TIME, &[h, 0, 0, 0]); }
    else if s.on.contains("fast_clock") && now > s.clock { s.clock = now + 2500; let h = timed(HOUR, &[])[0] as u32; timed(SET_CLOCK_TIME, &[((h + 1) % 24) as u64, 0, 0, 0]); }
}
