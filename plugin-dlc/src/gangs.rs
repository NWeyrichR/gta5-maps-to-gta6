//! The gangs of San Andreas (docs/GANGS.md). Who they are and what they carry is data: sets of people and profiles with VI's own weapon kits (tools/pop.py).
//! Here is what the scripts of a game do: each gang gets a relationship group, enemies hate each other, and the player leads up to seven of the Families: G calls one, H lets all go.
use super::*;
use std::sync::Mutex;
const PEOPLE: usize = 0x4BC_B640; // the people around a person, a list as `near` reads it
const ADD_GROUP: usize = 0x4BC_66A0; // ADD_RELATIONSHIP_GROUP (name, out)
const BETWEEN: usize = 0x4BD_B410; // SET_RELATIONSHIP_BETWEEN_GROUPS (relation, one, the other): 1 respect, 5 hate
const GROUP_OF: usize = 0x4BC_D6A0; // GET_PED_RELATIONSHIP_GROUP_HASH
const PUT_IN: usize = 0x4BD_A5D0; // SET_PED_RELATIONSHIP_GROUP_HASH
const DEAD_: usize = 0x4BD_0030;
const MOST: usize = 7;
/// models sa_<name>, in the order of San Andreas' own table of gangs
const GANGS: [&[u64]; 8] = [
    &[0xE3C524B3854CDECA, 0xDCCB845B71D7089E, 0x1F99E8667349E667],                     // Ballas
    &[0xBB618699F641EA97, 0xE27E88267B6D5563, 0x05D8014359D0875C],                     // Grove Street Families
    &[0xF10C70E6B799442A, 0xA079F1F19E085AFA, 0x7754AC9793268A81],                     // Los Santos Vagos
    &[0xCFFD0D2192221EBB, 0x96418CB84D925E46, 0xBB9B261C58DBC9BB],                     // San Fierro Rifa
    &[0x2D415EDFA98F7AEF, 0x6F204A716D90CCD7, 0xB51969F6BE9E6F03],                     // Da Nang Boys
    &[0xD3922675F588FCDC, 0x3777380D63B7DE10, 0xFF491351D031900A, 0x044EFCF5179C7813], // Mafia
    &[0x3EA6E8C4EAF1D9A9, 0x18BA0DCDA9B4D783],                                         // Triads
    &[0x3BAC0A8349004488, 0x202953166D4B1FB7, 0x8517A32BEEC42F9C],                     // Varrios Los Aztecas
];
const FAMILIES: usize = 1;
const HATE: [(usize, usize); 8] = [(0, 1), (1, 2), (2, 7), (0, 7), (3, 7), (4, 6), (5, 6), (3, 6)];
fn name(g: usize) -> u32 { 0x5A60_0001 + g as u32 } // names of our own
#[derive(Default)]
struct State { next: u64, ready: bool, mates: Vec<[u64; 2]>, keys: [bool; 2], want: [u64; 2] } // want: until when an order waits for a script that may carry it out
static STATE: Mutex<State> = Mutex::new(State { next: 0, ready: false, mates: Vec::new(), keys: [false; 2], want: [0; 2] });
#[link(name = "user32")]
extern "system" { fn GetAsyncKeyState(key: i32) -> i16; fn GetForegroundWindow() -> usize; fn GetWindowThreadProcessId(w: usize, p: *mut u32) -> u32; }
fn key(k: i32) -> bool { unsafe { let mut p = 0; GetWindowThreadProcessId(GetForegroundWindow(), &mut p); p == std::process::id() && (GetAsyncKeyState(k) as u16) & 0x8000 != 0 } }
unsafe fn yes(f: usize, a: &[u64]) -> bool { timed(f, a)[0] as u8 & 1 == 1 }
unsafe fn place(e: [u64; 2]) -> [f32; 3] { let p = timed(GET_ENTITY_COORDS, &[e[0], e[1], 1]); [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)] }

/// Groups and mission entities belong to a script: only one with a handler of its own can make them (without one CREATE_GROUP reads address 48)
pub unsafe fn handler() -> bool { let f: extern "system" fn() -> usize = std::mem::transmute(BASE.load(Relaxed) + 0xA5_4D90); f() != 0 }
/// the group the player leads, made if there is none
unsafe fn lead(me: [u64; 16]) -> [u64; 2] {
    let g = timed(0x4BC_C890, &[me[0], me[1]]); // GET_PED_GROUP_INDEX
    if g[0] != 0 || g[1] != 0 { return [g[0], g[1]]; } // the game made one for the player, number 0 of kind 5: the first cell alone may be 0
    let g = timed(0x4BC_8C20, &[0]); // CREATE_GROUP
    timed(0x4BD_7AF0, &[me[0], me[1], g[0], g[1], 0]); // SET_PED_AS_GROUP_LEADER
    log(&format!("a group for the player: {:x} {:x}, made by script {:x}", g[0], g[1], ME.with(|m| m.get())));
    [g[0], g[1]]
}
pub unsafe fn join(me: [u64; 16], e: [u64; 2]) {
    let g = lead(me);
    timed(0x3C1_2F00, &[e[0], e[1], 1, 1]); // SET_ENTITY_AS_MISSION_ENTITY
    timed(0x4BD_7B80, &[e[0], e[1], g[0], g[1]]); // SET_PED_AS_GROUP_MEMBER
    timed(0x4BD_70A0, &[g[0], g[1], 60f32.to_bits() as u64]); // SET_GROUP_SEPARATION_RANGE
    timed(0x4BD_8430, &[e[0], e[1], g[0], g[1], 1]); // SET_PED_CAN_TELEPORT_TO_GROUP_LEADER
    for (k, on) in [(5, 1), (46, 1), (0, 1), (3, 1)] { timed(0x3CD_7A40, &[e[0], e[1], k, on]); } // SET_PED_COMBAT_ATTRIBUTES: fights armed ones, does not run, takes cover, leaves vehicles
    timed(0x3CD_79C0, &[e[0], e[1], 1]); // SET_PED_COMBAT_ABILITY
    log(&format!("one of the Families joins: member {}", yes(0x4BD_0840, &[e[0], e[1], g[0], g[1], 0]))); // IS_PED_GROUP_MEMBER
}
unsafe fn leave(e: [u64; 2]) {
    timed(0x4BD_43F0, &[e[0], e[1]]); // REMOVE_PED_FROM_GROUP
    let mut c = Cells([0; 16]);
    c.0[0] = e[0]; c.0[1] = e[1];
    timed(0x3C1_2F70, &[c.0.as_mut_ptr() as u64]); // SET_PED_AS_NO_LONGER_NEEDED
}

pub unsafe fn gangs(now: u64, me: [u64; 16], at: [f32; 3]) {
    let Ok(mut s) = STATE.try_lock() else { return };
    let k = [key(0x47), key(0x48)];
    for i in 0..2 { if k[i] && !s.keys[i] { s.want[i] = now + 1500; } }
    s.keys = k;
    if !handler() { return; } // groups of people, too, are registered in the name of a script
    let hit = [now < s.want[0], now < s.want[1]];
    if now < s.next && !hit[0] && !hit[1] { return; }
    s.next = now + 700;
    let mine = timed(GROUP_OF, &[me[0], me[1]])[0] as u32;
    if !s.ready {
        s.ready = true;
        for g in 0..GANGS.len() { let mut out = Cells([0; 16]); timed(ADD_GROUP, &[name(g) as u64, out.0.as_mut_ptr() as u64]); }
        let both = |r: u64, a: u32, b: u32| { timed(BETWEEN, &[r, a as u64, b as u64]); timed(BETWEEN, &[r, b as u64, a as u64]); };
        for g in 0..GANGS.len() { timed(BETWEEN, &[1, name(g) as u64, name(g) as u64]); }
        for (a, b) in HATE { both(5, name(a), name(b)); }
        both(1, name(FAMILIES), mine);
        for g in [0, 2] { timed(BETWEEN, &[5, name(g) as u64, mine as u64]); } // Ballas and Vagos go for the player, as in San Andreas
        log(&format!("eight gangs; the player's group is {mine:x}"));
    }
    s.mates.retain(|e| { let gone = !yes(0x3C0_7510, &[e[0], e[1]]) || yes(DEAD_, &[e[0], e[1], 1]); if gone { leave(*e); log("one of the player's men is lost"); } !gone });
    if hit[1] { s.want[1] = 0; }
    if hit[1] && !s.mates.is_empty() { log(&format!("{} men let go", s.mates.len())); for e in std::mem::take(&mut s.mates) { leave(e); } }
    let list = room() + 0x7000;
    std::ptr::write_bytes(list as *mut u8, 0, 0x800);
    timed(PEOPLE, &[me[0], me[1], list as u64, u64::MAX]);
    let l = get::<usize>(list).unwrap_or(0);
    let faces = f32::from_bits(timed(0x3C0_9ED0, &[me[0], me[1]])[0] as u32); // GET_ENTITY_HEADING
    let mut best: Option<(f32, [u64; 2])> = None;
    for i in 0..(get::<u32>(l + 8).unwrap_or(0) as usize).min(48) {
        let Some(e) = get::<[u64; 2]>(l + 0x28 + 16 * i) else { break };
        let model = timed(0x3C0_A460, &[e[0], e[1]])[0];
        let Some(g) = GANGS.iter().position(|m| m.contains(&model)) else { continue };
        if timed(GROUP_OF, &[e[0], e[1]])[0] as u32 != name(g) { timed(PUT_IN, &[e[0], e[1], name(g) as u64]); }
        if !hit[0] || g != FAMILIES || s.mates.contains(&e) || yes(DEAD_, &[e[0], e[1], 1]) { continue; }
        let p = place(e);
        let (dx, dy) = (p[0] - at[0], p[1] - at[1]);
        let far = dx.hypot(dy);
        let off = (((-dx).atan2(dy).to_degrees() - faces + 540.0).rem_euclid(360.0) - 180.0).abs();
        let aimed = yes(0x450_30C0, &[0, e[0], e[1]]); // IS_PLAYER_FREE_AIMING_AT_ENTITY
        let far = if aimed { far * 0.2 } else if off < 60.0 { far * 0.6 } else { far }; // aimed at first, then those in front, then anybody close
        if far < 10.0 && best.map_or(true, |b| far < b.0) { best = Some((far, e)); }
    }
    if hit[0] && best.is_none() { log("G: none of the Families within 10 m"); s.want[0] = 0; }
    if let Some((_, e)) = best { if s.mates.len() < MOST { join(me, e); s.mates.push(e); s.want[0] = 0; } }
}
