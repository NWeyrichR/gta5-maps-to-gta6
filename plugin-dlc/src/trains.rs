//! The trains of San Andreas (docs/TRAINS.md). Rails, timetable and trains are data in the game's own form (tools/roadnet.py, tools/trains.py); in VI a script brings each
//! of its trains to life with _CREATE_PERSISTENT_CHARACTER, and the game does the rest. Here is that script's part.
use super::*;
use std::sync::Mutex;
const CREATE: usize = 0x4BC_9120; // _CREATE_PERSISTENT_CHARACTER (name) -> the character
const LET_GO: usize = 0x4BC_6700; // _ALLOW_PERSCHAR_AMBIENT_CONTROL: from here on the game leads it, not the script
const PLACE: usize = 0x4BC_E0B0; // _GET_PERSCHAR_POSITION
const SPAWNED: usize = 0x4BD_1F30; // _IS_PERSISTENT_CHARACTER_SPAWNED
const TRAIN: u32 = 0x80B3_8DE4; // SA_METRO_TRAIN
const AHEAD: usize = 0x499_C970; // (the driver's task of a train, train, speed) -> did it brake for something in front?
const WHOLE: usize = 0x383_94A0; // what _SET_TRAIN_DESTRUCTION_ENABLED does: (train, may it be torn off the rails?), for every carriage
static AHEAD_ON: AtomicUsize = AtomicUsize::new(0);
/// The trains of San Andreas do not brake for what stands on the rails. This is the function's own way out for a train without a feeler:
/// nobody is in the way, no time was lost waiting. Stations, signals and the end of the line are looked at before it, in another place.
unsafe extern "system" fn nothing_ahead(task: usize, _train: usize, _speed: usize) -> u64 {
    *((task + 0x57C) as *mut u32) = 0x1_FFFF;
    *((task + 0x580) as *mut u32) = 0;
    0
}
const MEASURE: usize = 0x383_94F0; // (carriage) after each physics step: the speed its body really has along the rails becomes its speed
const MOVES: usize = 0x5E_F460; // number of an entity -> how it moves on the rails, +1A4 speed
const HANGS: usize = 0x113_C280; // number of an entity -> how it hangs on the rails, +10 torn off
static MEASURE_ON: AtomicUsize = AtomicUsize::new(0);
/// In San Andreas a hit takes nothing from a train, it has endless mass. In VI a car wedged under it takes all its speed and it stands there for ever.
/// More than the brakes can take in one step (3 m/s in a tenth of a second) was a hit: the speed stays.
unsafe extern "system" fn measure(train: usize) -> u64 {
    let base = BASE.load(Relaxed);
    let part = |f: usize| { let g: extern "system" fn(u32) -> usize = std::mem::transmute(base + f); g(get::<u32>(train + 0x9C).unwrap_or(0)) };
    let on: extern "system" fn(usize) -> u64 = std::mem::transmute(MEASURE_ON.load(Relaxed));
    let moves = part(MOVES);
    let before = if moves != 0 { *((moves + 0x1A4) as *const f32) } else { 0. };
    let r = on(train);
    if before > 3. {
        let hangs = part(HANGS);
        let now = (moves + 0x1A4) as *mut f32;
        if hangs != 0 && *((hangs + 0x10) as *const u32) == 0 && *now < before - 0.5 {
            HITS.fetch_add(1, Relaxed);
            *now = before - 0.02;
        }
    }
    r
}
static HITS: AtomicUsize = AtomicUsize::new(0);
pub unsafe fn start(base: usize) {
    if !here().join("vdlc_life.txt").exists() { return; }
    match lead(base, AHEAD, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x54], nothing_ahead as usize, &AHEAD_ON) { Ok(()) => log("trains: they do not brake for obstacles"), Err(e) => log(&format!("trains: obstacles: {e}")) }
    match lead(base, MEASURE, &[0x41, 0x57, 0x41, 0x56, 0x41, 0x54], measure as usize, &MEASURE_ON) { Ok(()) => log("trains: a hit takes no speed from them"), Err(e) => log(&format!("trains: hits: {e}")) }
}
/// the real trains: a persistent character's entry -> the character -> its body -> its vehicle
unsafe fn bodies() -> Vec<usize> {
    let f: extern "system" fn(u32) -> usize = std::mem::transmute(BASE.load(Relaxed) + 0x4FC_D1C0);
    names().iter().filter_map(|n| {
        let mut p = f(*n);
        for o in [0x180, 0x40, 0xB0] { p = get::<usize>(p + o).filter(|x| *x > 0xFFFF)?; }
        (get::<u8>(p + 0xFA) == Some(0xD)).then_some(p)
    }).collect()
}
#[derive(Default)]
struct State { next: u64, all: Vec<(u32, [u64; 2])>, told: u64, whole: Vec<(usize, u32)> }
static STATE: Mutex<State> = Mutex::new(State { next: 0, all: Vec::new(), told: 0, whole: Vec::new() });
/// the names of the trains: the first is the entry itself, the others hang on it
unsafe fn names() -> Vec<u32> {
    let f: extern "system" fn(u32) -> usize = std::mem::transmute(BASE.load(Relaxed) + 0x4FC_D1C0); // the entry of a persistent character
    let d = f(TRAIN);
    if d == 0 { return Vec::new(); }
    let (list, n) = (*((d + 0x130) as *const usize), *((d + 0x138) as *const u16) as usize);
    let mut o = vec![TRAIN];
    for i in 0..n.min(15) { let c = *((list + 8 * i) as *const usize); if c != 0 { o.push(*(c as *const u32)); } }
    o
}
pub unsafe fn trains(now: u64) {
    static ON: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    if !*ON.get_or_init(|| here().join("vdlc_life.txt").exists()) { return; }
    let Ok(mut s) = STATE.try_lock() else { return };
    if now < s.next { return; }
    if s.all.is_empty() {
        if !gangs::handler() { return; } // a character belongs to the script that made it
        for n in names() { let c = timed(CREATE, &[n as u64]); timed(LET_GO, &[c[0], c[1]]); s.all.push((n, [c[0], c[1]])); }
        log(&format!("trains: {:x?}", s.all));
        s.next = now + if s.all.is_empty() { 5000 } else { 2000 };
        return;
    }
    s.next = now + 1000;
    // a train that meets a car stays on the rails, as in San Andreas
    let real: Vec<(usize, u32)> = bodies().into_iter().map(|p| (p, get::<u32>(p + 0x9C).unwrap_or(0))).collect();
    for t in &real {
        if s.whole.contains(t) { continue; }
        let f: extern "system" fn(usize, u32) = std::mem::transmute(BASE.load(Relaxed) + WHOLE);
        f(t.0, 0);
        log(&format!("trains: {:x} cannot be torn off the rails", t.0));
    }
    s.whole = real;
    if now > s.told + 4000 && here().join("vdlc_trains_log.txt").exists() {
        s.told = now;
        log(&format!("trains: {} steps with a hit", HITS.load(Relaxed)));
        for (n, c) in &s.all {
            let p = timed(PLACE, c);
            log(&format!("train {n:x}: there {} at {:.0} {:.0} {:.0}", timed(SPAWNED, c)[0] as u8 & 1, f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)));
        }
    }
}
