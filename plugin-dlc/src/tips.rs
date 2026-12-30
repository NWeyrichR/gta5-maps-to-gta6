//! The boxes of text on the screen (docs/TIPS.md): any words, with icons, at any moment, for any time, by the game's own queue of messages.
use super::*;
const QUEUE: usize = 0x139_0610; // -> the queue of messages
const POST: usize = 0x1CA_1CD0; // (queue, type, message) -> number of the message
const POST_FIRST: &[u8] = &[0x56, 0x57, 0x55, 0x53, 0x48, 0x83, 0xEC, 0x38];
const ROOM: usize = 0x4F9_7130; // the game's own memory: (size)
const MESSAGE: usize = 0x58B_8960; // makes the common part: (message, type, values, class or 0)
const PLAIN: [usize; 2] = [0x61C_98A0, 0x61C_9638]; // a message with one text: +0x34 style, +0x4C seconds, +0x60 the text
const TEXT: usize = 0x375_89B0; // _CREATE_LOCALIZED_TEXT (table, key, nothing)
const TEXT_IN: usize = 0x100_B8B0; // the script's text (what stands at +0x18 of its object) -> the engine's
const TEXT_SET: usize = 0xC1_B970; // (place in the message, text)
static POST_ON: AtomicUsize = AtomicUsize::new(0);

unsafe extern "system" fn posted(queue: usize, kind: u32, m: usize) -> u32 {
    let go: extern "system" fn(usize, u32, usize) -> u32 = std::mem::transmute(POST_ON.load(Relaxed));
    let words: Vec<String> = (0..0x20).map(|i| format!("{:x}", get::<u64>(m + 8 * i).unwrap_or(0))).collect();
    let base = BASE.load(Relaxed);
    let v = get::<usize>(m).unwrap_or(0).wrapping_sub(base);
    let n = go(queue, kind, m);
    log(&format!("message {n}: type {kind} made as {v:x} style {:x} | {}", get::<u32>(m + 0x34).unwrap_or(0), words.join(" ")));
    n
}
pub unsafe fn spy() { log(&format!("messages: {:?}", lead(BASE.load(Relaxed), POST, POST_FIRST, posted as *const () as usize, &POST_ON))); }

/// one message with one text
pub unsafe fn show(kind: u32, style: u32, seconds: f32, key: u32) -> u32 {
    let base = BASE.load(Relaxed);
    let t = native(TEXT, &[0, key as u64, 0])[0] as usize;
    let Some(inner) = get::<usize>(t + 0x18).filter(|_| t != 0) else { log("tip: no text"); return 0 };
    let room: extern "system" fn(usize) -> usize = std::mem::transmute(base + ROOM);
    let make: extern "system" fn(usize, u32, *const usize, usize) -> usize = std::mem::transmute(base + MESSAGE);
    let text_in: extern "system" fn(usize) -> usize = std::mem::transmute(base + TEXT_IN);
    let set: extern "system" fn(usize, usize) -> usize = std::mem::transmute(base + TEXT_SET);
    let queue: extern "system" fn() -> usize = std::mem::transmute(base + QUEUE);
    let post: extern "system" fn(usize, u32, usize) -> u32 = std::mem::transmute(base + POST);
    let m = room(0x68);
    if m == 0 { return 0; }
    let none = [0usize; 2];
    make(m, kind, none.as_ptr(), 0);
    (m as *mut usize).write(base + PLAIN[0]);
    ((m + 0x10) as *mut usize).write(base + PLAIN[1]);
    ((m + 0x34) as *mut u32).write(style);
    ((m + 0x4C) as *mut f32).write(seconds);
    ((m + 0x58) as *mut u32).write(0);
    ((m + 0x5C) as *mut u32).write(0);
    ((m + 0x60) as *mut usize).write(0);
    set(m + 0x60, text_in(inner));
    let n = post(queue(), kind, m);
    log(&format!("tip: type {kind} style {style:x} {seconds} s key {key:x} -> {n}"));
    n
}

/// "tip type style seconds words": words with _ kept as they are, | for a new line
pub unsafe fn tip(kind: u32, style: u32, seconds: f32, words: &str) -> u32 {
    let key = joaat(&format!("vdlc_tip_{words}"));
    if !names::say(BASE.load(Relaxed), key, words) { log("tip: the texts are not loaded"); return 0; }
    show(kind, style, seconds, key)
}
