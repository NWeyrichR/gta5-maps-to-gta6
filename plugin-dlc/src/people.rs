//! People made by the name of their record, the way a script of the game does it: hold a request for the model, wait until it is there, create the person.
//! A script keeps such requests in its own list; this plugin has no script, so it keeps the request object itself. Order: "person <key, hex> <east> <north> <heading>", places counted from the player
use super::*;
const REQUEST: usize = 0x16F_7450; // (object, key, options) makes a request for a model
const HELD: usize = 0x207_8B00; // (object + 0x38) -> does it point at a model
const START: usize = 0x3B2_5430; // (u16 object + 0x48, u8 object + 0x4C) starts the loading
const LOADED: usize = 0x446_95E0; // HAS_MODEL_LOADED
const CREATE: usize = 0x4BC_8DC0; // _CREATE_PED_OUTFIT
const HANDLER: usize = 0xA5_4D90; // -> what the running script keeps its people and requests in; null for scripts without
const MODEL: usize = 0xB_F810; // (key, out u32, 0) -> the entry of a model; kind = +0x99 & 7: 5 a person's record, 6 one outfit of it
const OUTFIT: usize = 0x1B9_5ED0; // (i16 record + 0x3C8, out u32, out key) -> bool
const PROMISE: usize = 0xABC_5520; // the general promise, parent of every "promise of ..."
const LEAVE: usize = 0x3C1_2F70; // SET_PED_AS_NO_LONGER_NEEDED (address of the identity): from then on the person belongs to the game, which lets it walk and react
struct Wanted { place: Option<usize>, player: bool, wear: u32, keep: bool, key: u64, by: [f32; 3], object: usize, since: u64, made: u64, promise: usize, id: [u64; 2] }
static PEOPLE: std::sync::Mutex<Vec<Wanted>> = std::sync::Mutex::new(Vec::new());
/// "<key> <east> <north> <heading> [keep]"; for the player: "<key> <name of the outfit, hex>": the person stays who it is for the scripts and the saves, only what it wears changes
pub fn want(rest: &str, player: bool) {
    let w: Vec<&str> = rest.split_whitespace().collect();
    let n = |k: usize| w.get(k).and_then(|x| x.parse::<f32>().ok()).unwrap_or(0.0);
    let Some(Ok(key)) = w.first().map(|k| u64::from_str_radix(k, 16)) else { return log(&format!("no person: {rest}")) };
    if let Ok(mut l) = PEOPLE.lock() { l.push(Wanted { place: None, player, wear: w.get(1).and_then(|x| u32::from_str_radix(x, 16).ok()).unwrap_or(0), keep: w.get(4) == Some(&"keep"), key, by: [n(1), n(2), n(3)], object: 0, since: 0, made: 0, promise: 0, id: [0; 2] }); }
}
/// The key of the outfit that the game takes for a person's record.
unsafe fn outfit(base: usize, key: u64) -> Option<(u8, u64)> {
    let model: extern "system" fn(u64, *mut u32, usize) -> usize = std::mem::transmute(base + MODEL);
    let outfit: extern "system" fn(i16, *mut u32, *mut u64) -> bool = std::mem::transmute(base + OUTFIT);
    let (mut n, mut k) = (0x3F_FFFFu32, 0u64);
    let e = model(key, &mut n, 0);
    let kind = get::<u8>(e + 0x99)? & 7;
    if kind != 5 { return Some((kind, key)); }
    n = 0x3F_FFFF;
    if !outfit(get::<i16>(e + 0x3C8)?, &mut n, &mut k) { return None; }
    n = 0x3F_FFFF;
    let e = model(k, &mut n, 0);
    Some((get::<u8>(e + 0x99)? & 7, get::<u64>(e + 0x60)?))
}
/// The script gets back a promise, and it says itself of which type: the last cell of the call is the number of the type. A type that is too small breaks the memory of the scripts.
/// An identity has 16 bytes, so this looks in the type tables of the running script for the promises with room for 16.
unsafe fn promises() -> Vec<(u32, u64, u64)> {
    let base = BASE.load(Relaxed) as u64;
    let slots: usize;
    std::arch::asm!("mov {}, gs:[0x58]", out(reg) slots, options(nostack, readonly));
    let mut found = Vec::new();
    let Some(script) = get::<usize>(*(slots as *const usize) + 0x1478).filter(|x| *x != 0) else { return found };
    let types: extern "system" fn(usize) -> usize = std::mem::transmute(*((*(script as *const usize) + 0x20) as *const usize));
    let t = types(script);
    let (n, l) = (get::<u32>(t + 0x144).unwrap_or(0) as usize, get::<usize>(t + 0x148).unwrap_or(0));
    for m in 0..n.min(4000) {
        let (Some(module), Some([first, end])) = (get::<usize>(l + m * 24), get::<[u32; 2]>(l + m * 24 + 0x10)) else { continue };
        let Some(rows) = get::<usize>(module + 0x30) else { continue };
        for i in 0..end.saturating_sub(first).min(200_000) {
            let r = rows + i as usize * 0x88;
            // +8 is what the collector sizes the object by; not every row has it yet
            let Some(parent) = get::<u64>(r + 0x20) else { break };
            if parent == base + PROMISE as u64 && get::<u32>(r + 0x70) == Some(0x3_0020) && get::<u32>(r + 8).unwrap_or(0) & 0xFFF == 0x25 { found.push((first + i, get::<u64>(r + 8).unwrap_or(0), get::<u64>(r + 0xA8).unwrap_or(0).wrapping_sub(base))); }
        }
        if found.len() > 60 { break; }
    }
    log(&format!("{n} modules of types, promises of 16 bytes: {found:x?}"));
    found
}
const FIND: usize = 0x75_E940; // (out 12 bytes, number of a model, name of one of its outfits) -> a hold of that outfit
const DRESS: usize = 0x279_7AE0; // (out, person, 2, hold, 0, 16 bytes of zero): loads the outfit, then puts it on; the game does the same at 0x21096D2
const SIZE: usize = 0x4E7_26B0; // a person's number -> their part with the size: +0x30 the factor, from +0x1CC of their line in the list of people
pub const JASON: usize = 0xAB5_6E38; // -> the player's person
const WORN: usize = 0x3E8_55A0; // _GET_EQUIPPED_OUTFIT_FOR_PED (identity) -> the name of the outfit
const MODEL_OF: usize = 0x3C0_A460; // GET_ENTITY_MODEL
/// vdlc_player.txt: "<key of the player's person> <key of the person to look like> <name of its outfit>". Looked at once a second, so it also holds after a death, a load or a change
/// of clothes by a script; the other player keeps her looks
/// The game makes the player as Jason; until CJ is on, for a few seconds after a load, a death or an arrest, nobody is to be seen instead of a Jason inside CJ.
/// Whatever happens, after 15 s the player is shown.
unsafe fn veil(me: [u64; 2], who: u64, name: u32, now: u64) {
    static S: std::sync::Mutex<(u64, u64, u64, u64)> = std::sync::Mutex::new((0, 0, 0, 0)); // the person hidden, since, dressed since, next look
    let Ok(mut s) = S.try_lock() else { return };
    if me[0] == 0 || now < s.3 { return; }
    s.3 = now + 50;
    let worn = native(WORN, &me)[0] as u32;
    let jason = native(MODEL_OF, &me)[0] == who && worn != name;
    if s.0 != me[1] || s.1 == u64::MAX && jason { // a new person, or the same one that was dressed again
        if !jason { return; }
        *s = (me[1], now, 0, s.3);
        native(VISIBLE, &[me[0], me[1], 0]);
        log(&format!("veil: the player is hidden, wears {worn:x}"));
    }
    if s.1 >= u64::MAX - 1 { return; } // shown already; MAX - 1: still a Jason, but time was up
    if jason { s.2 = 0 } else if s.2 == 0 { s.2 = now }
    if s.2 != 0 && now > s.2 + 400 || now > s.1 + 15_000 {
        native(VISIBLE, &[me[0], me[1], 1]);
        log(&format!("veil: shown after {} ms, wears {worn:x}", now - s.1));
        s.1 = if jason { u64::MAX - 1 } else { u64::MAX };
    }
}
const VISIBLE: usize = 0x3C1_4F80; // SET_ENTITY_VISIBLE (identity, yes or no)
unsafe fn looks(me: [u64; 2], l: &mut Vec<Wanted>) {
    if study_without("looks") { return; }
    static FILE: std::sync::OnceLock<Option<(u64, u64, u32)>> = std::sync::OnceLock::new();
    let Some((who, like, name)) = *FILE.get_or_init(|| {
        let t = std::fs::read_to_string(here().join("vdlc_player.txt")).ok()?;
        let w: Vec<&str> = t.split_whitespace().collect();
        Some((u64::from_str_radix(w.first()?, 16).ok()?, u64::from_str_radix(w.get(1)?, 16).ok()?, u32::from_str_radix(w.get(2)?, 16).ok()?))
    }) else { return };
    static NEXT: AtomicU64 = AtomicU64::new(0);
    let now = GetTickCount64();
    veil(me, who, name, now);
    if now < NEXT.load(Relaxed) || me[0] == 0 || l.iter().any(|p| p.player && p.made == 0) { return; }
    NEXT.store(now + 1000, Relaxed);
    let (model, worn) = (native(MODEL_OF, &me)[0], native(WORN, &me)[0] as u32);
    static BARE: AtomicU64 = AtomicU64::new(0);
    if worn != 0 { BARE.store(0, Relaxed); }
    if model != who || worn == name { return; }
    if worn == 0 { // the game is still making the player (after an arrest): dressed in that moment, it fell over its own memory
        if BARE.load(Relaxed) == 0 { BARE.store(now, Relaxed); }
        if now < BARE.load(Relaxed) + 6000 { return; }
    }
    log(&format!("the player {model:x} wears {worn:x}"));
    NEXT.store(now + 5000, Relaxed);
    match l.iter_mut().find(|p| p.player && p.key == like) { // the request made once keeps the person loaded
        Some(p) => { p.since = now; p.made = 0 }
        None => l.push(Wanted { place: None, player: true, wear: name, keep: true, key: like, by: [0.0; 3], object: 0, since: 0, made: 0, promise: 0, id: [0; 2] }),
    }
}
/// A script asks for the player's person: PLAYER_PED_ID, called all the time. People are made inside such a call, as the game's own scripts do it.
pub static ASKS_ON: AtomicUsize = AtomicUsize::new(0);
pub unsafe extern "system" fn asks(c: usize) {
    if PLAYER.load(Relaxed) != 0 && !OURS.with(|o| o.get()) { tick(ME.with(|m| m.get())); }
    let go: extern "system" fn(usize) = std::mem::transmute(ASKS_ON.load(Relaxed));
    go(c)
}
const EXISTS: usize = 0x3C0_7510; // DOES_ENTITY_EXIST
const WANDER: usize = 0x44C_A610; // TASK_WANDER_IN_AREA (identity, x y z, radius, shortest way, pause, 0)
struct Place { key: u64, at: [f32; 3], heading: f32, radius: f32 }
/// vdlc_people.txt, a line each: "<key of a person> <x> <y> <z> <heading> <radius to walk about in>"
fn places() -> &'static [Place] {
    static P: std::sync::OnceLock<Vec<Place>> = std::sync::OnceLock::new();
    P.get_or_init(|| std::fs::read_to_string(here().join("vdlc_people.txt")).unwrap_or_default().lines().filter_map(|l| {
        let w: Vec<&str> = l.split_whitespace().collect();
        let n: Vec<f32> = w.iter().skip(1).filter_map(|x| x.parse().ok()).collect();
        if n.len() < 5 { return None; }
        Some(Place { key: u64::from_str_radix(w[0], 16).ok()?, at: [n[0], n[1], n[2]], heading: n[3], radius: n[4] })
    }).collect())
}
/// People with a place of their own: made when the player comes near, given back to the game when the player is far away again. One that dies stays dead until then
unsafe fn settle(at: [f32; 3], l: &mut Vec<Wanted>) {
    static NEXT: AtomicU64 = AtomicU64::new(0);
    let now = GetTickCount64();
    if places().is_empty() || now < NEXT.load(Relaxed) { return; }
    NEXT.store(now + 2000, Relaxed);
    for (k, q) in places().iter().enumerate() {
        let far = ((at[0] - q.at[0]).powi(2) + (at[1] - q.at[1]).powi(2)).sqrt();
        match l.iter_mut().find(|p| p.place == Some(k)) {
            None if far < 90.0 => l.push(Wanted { place: Some(k), player: false, wear: 0, keep: true, key: q.key, by: [0.0, 0.0, q.heading], object: 0, since: 0, made: 0, promise: 0, id: [0; 2] }),
            Some(p) if p.made == 2 => {
                let here = native(EXISTS, &p.id)[0] & 1 == 1;
                if here && far > 160.0 { let mut id = p.id; native(LEAVE, &[id.as_mut_ptr() as u64]); }
                if !here || far > 160.0 { p.made = 4; }
            }
            Some(p) if p.made == 4 && far < 90.0 => { p.made = 0; p.since = now }
            _ => {}
        }
    }
}
/// Called inside a running script of the game. A person belongs to the script that makes it, so only a script that can keep people will do.
pub unsafe fn tick(script: u32) {
    let Ok(mut l) = PEOPLE.try_lock() else { return };
    let base = BASE.load(Relaxed);
    static LAST: AtomicU64 = AtomicU64::new(0);
    if GetTickCount64() < LAST.load(Relaxed) + 100 { return; }
    LAST.store(GetTickCount64(), Relaxed);
    let handler: extern "system" fn() -> usize = std::mem::transmute(base + HANDLER);
    if handler() == 0 { return; }
    patrol::crews(|| promises().first().map_or(0, |x| x.0));
    cheats::gifts(|| promises().first().map_or(0, |x| x.0));
    let me = native(PLAYER_PED_ID, &[]);
    looks([me[0], me[1]], &mut l);
    let p = native(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
    let at = [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)];
    settle(at, &mut l);
    for p in l.iter_mut().filter(|p| p.made == 0) {
        if p.object == 0 {
            p.object = Box::leak(Box::new([0u64; 16])).as_ptr() as usize; // stays for the whole session: as long as it lives the model stays
            p.since = GetTickCount64();
            let make: extern "system" fn(usize, u64, u32) -> usize = std::mem::transmute(base + REQUEST);
            let held: extern "system" fn(usize) -> bool = std::mem::transmute(base + HELD);
            let start: extern "system" fn(u16, u8) -> u32 = std::mem::transmute(base + START);
            make(p.object, p.key, 0);
            let ok = held(p.object + 0x38);
            log(&format!("person {:x}: request {}, started {}", p.key, ok, if ok { start(get(p.object + 0x48).unwrap_or(0), get(p.object + 0x4C).unwrap_or(0)) } else { 99 }));
            if !ok { p.made = 9; }
            continue;
        }
        if native(LOADED, &[p.key])[0] as u8 == 0 { continue; }
        if p.player { // the game knows an outfit only while the record that brings it is loaded
            let model: extern "system" fn(u64, *mut u32, usize) -> usize = std::mem::transmute(base + MODEL);
            let find: extern "system" fn(*mut u32, u32, u32) -> usize = std::mem::transmute(base + FIND);
            let dress: extern "system" fn(*mut u64, usize, u8, *mut u32, u8, *mut u64) -> usize = std::mem::transmute(base + DRESS);
            let (mut n, mut hold, mut out, mut none) = (0x3F_FFFFu32, [0u32; 4], [0u64; 4], [0u64; 2]);
            model(p.key, &mut n, 0);
            find(hold.as_mut_ptr(), n, p.wear);
            let me = get::<usize>(base + JASON).unwrap_or(0);
            let ok = hold[0] != 0 && me != 0;
            // Jason's line in the list of people says 1.027 times as tall, 1.87 m; CJ is 1.82 m in San Andreas, as our body is with 1
            let size: extern "system" fn(u32) -> usize = std::mem::transmute(base + SIZE);
            if let Some(kind) = get::<usize>(me + 0x20) { if writable(kind + 0x1CC, 4) { *((kind + 0x1CC) as *mut f32) = 1.0; } }
            if let Some(now) = get::<u32>(me + 0x9C).map(|e| size(e)) { if writable(now + 0x30, 4) { *((now + 0x30) as *mut f32) = 1.0; } }
            if ok { dress(out.as_mut_ptr(), me, 2, hold.as_mut_ptr(), 0, none.as_mut_ptr()); }
            p.made = 3;
            log(&format!("the player wears {:x} of {:x}: {ok} (model {n:x}, {hold:x?}, {out:x?}), after {} ms", p.wear, p.key, GetTickCount64() - p.since));
            continue;
        }
        let v = p.place.map_or([at[0] + p.by[0], at[1] + p.by[1], at[2]], |k| places()[k].at).map(f32::to_bits).map(|x| x as u64);
        let Some((kind, key)) = outfit(base, p.key) else { p.made = 9; log("no outfit for this person"); continue };
        let kind_of = promises().first().map_or(0, |x| x.0); // every time anew: each script has a table of its own, and the number of another script means some other type there
        if kind_of == 0 { continue; } // not in this script: the next one that asks
        let r = native(CREATE, &[key, v[0] | v[1] << 32, v[2], p.by[2].to_bits() as u64, 0, 0, 0, 0, 0, 0, 0, 0, kind_of as u64]);
        p.made = 1;
        p.promise = r[0] as usize;
        log(&format!("person {:x}: loaded after {} ms, kind {kind} outfit {key:x}, promise {:x} {:x?} of type {kind_of:x}, in script {script:x}", p.key, GetTickCount64() - p.since, r[0], get::<[u64; 8]>(p.promise)));
    }
    for p in l.iter_mut().filter(|p| p.made == 1) {
        let state = get::<u8>(p.promise + 0x12).unwrap_or(0);
        if state < 5 && GetTickCount64() < p.since + 20_000 { continue; }
        p.id = get(p.promise + 0x28).unwrap_or([0; 2]);
        p.made = 2;
        if native(EXISTS, &p.id)[0] & 1 == 0 { log(&format!("person {:x}: not there, state {state}", p.key)); if p.place.is_some() { p.made = 4; } continue; }
        if let Some(q) = p.place.map(|k| &places()[k]) {
            let v = q.at.map(|x| x.to_bits() as u64);
            native(WANDER, &[p.id[0], p.id[1], v[0] | v[1] << 32, v[2], q.radius.to_bits() as u64, 2f32.to_bits() as u64, 6f32.to_bits() as u64, 0]);
        }
        if state == 5 && !p.keep { let mut id = p.id; native(LEAVE, &[id.as_mut_ptr() as u64]); }
        log(&format!("person {:x}: promise ended in state {state} after {} ms: {:x?}, exists {:x} (player {:x} {:x})", p.key, GetTickCount64() - p.since, p.id, native(EXISTS, &p.id)[0], me[0], me[1]));
    }
}

// STUDY (vdlc_people_log.txt): the people that the game's own scripts make, with every cell of the call. The last cell is the type of the object that the script gets back
pub static ASKED_ON: [AtomicUsize; 4] = [const { AtomicUsize::new(0) }; 4];
unsafe fn asked(k: usize, ctx: usize) {
    static N: AtomicUsize = AtomicUsize::new(0);
    if N.fetch_add(1, Relaxed) < 400 {
        let (a, n) = (get::<usize>(ctx).unwrap_or(0), get::<u32>(ctx + 0x10).unwrap_or(0));
        let c: Vec<String> = (0..18).map(|i| format!("{:x}", get::<u64>(a + 8 * i).unwrap_or(0))).collect();
        log(&format!("ASKED {k} by script {:x}, {n:x} cells: {}", ME.with(|m| m.get()), c.join(" ")));
    }
    let go: extern "system" fn(usize) = std::mem::transmute(ASKED_ON[k].load(Relaxed));
    go(ctx);
    if N.load(Relaxed) < 400 { let r = get::<usize>(ctx + 8).unwrap_or(0); let o = get::<usize>(r).unwrap_or(0); log(&format!("  -> {o:x}: {:x?}", get::<[u64; 8]>(o))); }
}
pub unsafe extern "system" fn asked0(c: usize) { asked(0, c) }
pub unsafe extern "system" fn asked1(c: usize) { asked(1, c) }
pub unsafe extern "system" fn asked2(c: usize) { asked(2, c) }
pub unsafe extern "system" fn asked3(c: usize) { asked(3, c) }

// STUDY: 0x192D3C0 makes the object that a script waits on (a promise) from the number of its type. Which types are there, and how much room for a result does each have?
pub static PROMISE_ON: AtomicUsize = AtomicUsize::new(0);
pub unsafe extern "system" fn promise(out: usize, name: usize, kind: u32, d: usize) -> usize {
    let go: extern "system" fn(usize, usize, u32, usize) -> usize = std::mem::transmute(PROMISE_ON.load(Relaxed));
    let r = go(out, name, kind, d);
    static SEEN: std::sync::Mutex<Vec<(u32, u32)>> = std::sync::Mutex::new(Vec::new());
    let me = (ME.with(|m| m.get()), kind);
    if let Ok(mut l) = SEEN.lock() { if !l.contains(&me) && l.len() < 300 {
        l.push(me);
        let o = get::<usize>(out).unwrap_or(0);
        let t = get::<usize>(o).unwrap_or(0);
        log(&format!("PROMISE type {kind:x} in script {:x}: object {o:x} {:x?}, type at +60 {:x?}", me.0, get::<[u64; 6]>(o), get::<[u32; 8]>(t + 0x60)));
    } }
    r
}

// 0x1D726D0 (list or 0): waits for the data files that are being read, [0x7528CE8] array of tasks, [0x7528CE4] how many, and puts the claim on each file's room in the list. A list of bodies
// (METAPED_ASSETS) has such a claim. At its start the game waits with its list (0x57273D9), but after a pack's list of bodies without one (0x58EE0DE), and stops there with int3.
// So a pack can't bring bodies; with the game's own list for this call too it can.
const CLAIMS: usize = 0x78A_9780;
pub static WAITS_ON: AtomicUsize = AtomicUsize::new(0);
pub unsafe extern "system" fn waits(to: usize) -> usize {
    let base = BASE.load(Relaxed);
    let n = get::<u32>(base + 0x752_8CE4).unwrap_or(0);
    log(&format!("WAITS for {n} data files, list {}", if to == 0 { "none".into() } else { format!("{:x}", to - base) }));
    if to == 0 && n > 0 { log(&format!("{n} data files of packs are waited for with the game's list")); }
    let go: extern "system" fn(usize) -> usize = std::mem::transmute(WAITS_ON.load(Relaxed));
    go(if to == 0 && n > 0 { base + CLAIMS } else { to })
}

// STUDY (vdlc_areas_log.txt): 0xF127F0 (entry, area) makes an entry of a spawner area ready: it looks for its list (+48) and for what its kind is (+50); +60 = 1 switches it off.
pub static AREA_ON: AtomicUsize = AtomicUsize::new(0);
pub unsafe extern "system" fn area(e: usize, a: usize) -> usize {
    let go: extern "system" fn(usize, usize) -> usize = std::mem::transmute(AREA_ON.load(Relaxed));
    let before = get::<[u64; 13]>(e).unwrap_or([0; 13]);
    let r = go(e, a);
    static SEEN: std::sync::Mutex<Vec<(u64, u8)>> = std::sync::Mutex::new(Vec::new());
    let now = get::<[u64; 13]>(e).unwrap_or([0; 13]);
    let me = (now[0], now[12] as u8);
    if let Ok(mut l) = SEEN.lock() { if !l.contains(&me) && l.len() < 4000 {
        l.push(me);
        log(&format!("AREA entry {:x} kind {:x} list {:x}: found list {:x} kind {:x} model part {:x} off {} | far2 {:?} | before {:x?} | area {:x?}", now[0], now[1] as u32, now[1] >> 32, now[9], now[10], now[11], me.1,
            get::<f32>(a + 0x84), &before[2..9], get::<[u64; 18]>(a)));
    } }
    r
}

// STUDY (vdlc_areas_log.txt): when are the lists of wished people put together, and when are they barred? One line for every change of the tables: [+19C] tables, [+1A0] (groups, address)
pub fn lists_watch() {
    let base = BASE.load(Relaxed);
    // 0xBF810 (64-bit name, place for the number, 0): is this model known?
    let find: extern "system" fn(u64, *mut u32, u8) -> usize = unsafe { std::mem::transmute(base + 0xB_F810) };
    let mut known = [false; 2];
    let (mut last, start) = (String::new(), std::time::Instant::now());
    while start.elapsed().as_secs() < 200 {
        std::thread::sleep(std::time::Duration::from_millis(4));
        let m = get::<usize>(base + 0x927_F7A8).unwrap_or(0);
        for (i, k) in [0xb829_b6f9_4cbe_b681u64, 0x948d4ef78b460e0].into_iter().enumerate() {
            let mut at = 0x3F_FFFFu32;
            if !known[i] && get::<usize>(base + 0x76D_5CDC).unwrap_or(0) != 0 { find(k, &mut at, 0); if at & 0x3F_FFFF != 0x3F_FFFF { known[i] = true; log(&format!("KNOWN: {} ({at:x}), files being read {}", ["a person of the game", "a person of ours"][i], get::<u32>(base + 0x752_8CE4).unwrap_or(0))); } }
        }
        if m < 0x10000 { continue; }
        let (n, t) = (get::<u32>(m + 0x19C).unwrap_or(0), get::<usize>(m + 0x1A0).unwrap_or(0));
        let mut s = format!("{n} tables");
        for i in 0..(n as usize).min(4) {
            let (c, p) = (get::<u32>(t + 16 * i).unwrap_or(0) as usize, get::<usize>(t + 16 * i + 8).unwrap_or(0));
            let (mut all, mut barred, mut made) = (0, 0, 0);
            for g in 0..c.min(256) {
                let Some(b) = get::<[u8; 0x710]>(p + g * 0x710) else { break };
                for k in 0..16 { if b[k] & 0x80 == 0 {
                    let a = &b[16 + k * 0x70..];
                    all += 1; barred += (a[0x68] & 1) as u32; made += (a[0x50..0x60].iter().any(|x| *x != 0)) as u32;
                } }
            }
            s += &format!("; {all} lists, {barred} barred, {made} made");
        }
        if s != last { log(&format!("LISTS {s}")); last = s; }
    }
}

// STUDY (vdlc_areas_log.txt): 0x1B7ABE0 asks for a data file to be read in the background: who asks, and for what?
pub static READ_ON: AtomicUsize = AtomicUsize::new(0);
pub unsafe extern "system" fn read(a: usize, b: usize, c: usize, d: usize, e: usize, f: usize) -> usize {
    static N: AtomicUsize = AtomicUsize::new(0);
    if N.fetch_add(1, Relaxed) < 260 {
        let base = BASE.load(Relaxed);
        let mut at = [0usize; 10];
        let n = RtlCaptureStackBackTrace(1, 10, at.as_mut_ptr(), std::ptr::null_mut()) as usize;
        log(&format!("READ {:x?} | {:x?} '{}' '{}' | by {}", get::<[u64; 3]>(a), get::<[u64; 2]>(b), cstr(b), cstr(get::<usize>(b).unwrap_or(0)), at[..n].iter().map(|x| format!("{:x}", x.wrapping_sub(base))).collect::<Vec<_>>().join(" ")));
    }
    let go: extern "system" fn(usize, usize, usize, usize, usize, usize) -> usize = std::mem::transmute(READ_ON.load(Relaxed));
    go(a, b, c, d, e, f)
}
