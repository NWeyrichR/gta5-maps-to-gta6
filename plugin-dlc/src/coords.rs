//! Where the player is, always on the screen, for pictures of faults: x, y, z and heading under the counter of frames. A window of our own over the game's (it lets the mouse through), so any picture of the screen has it.
//! mods/vdlc_coords.txt switches it on; without the file nothing is shown.
use super::*;
use std::sync::atomic::{AtomicBool, AtomicU32};
#[repr(C)] struct Class { size: u32, style: u32, procedure: usize, extra: [i32; 2], module: usize, icon: usize, cursor: usize, back: usize, menu: usize, name: *const u16, small: usize }
#[repr(C)] #[derive(Default, Clone, Copy, PartialEq)] struct Rect { l: i32, t: i32, r: i32, b: i32 }
#[link(name = "user32")]
extern "system" {
    fn RegisterClassExW(c: *const Class) -> u16;
    fn CreateWindowExW(ex: u32, class: *const u16, title: *const u16, style: u32, x: i32, y: i32, w: i32, h: i32, parent: usize, menu: usize, module: usize, param: usize) -> usize;
    fn DefWindowProcW(w: usize, m: u32, a: usize, b: isize) -> isize;
    fn SetLayeredWindowAttributes(w: usize, key: u32, alpha: u8, flags: u32) -> i32;
    fn ShowWindow(w: usize, how: i32) -> i32;
    fn SetWindowPos(w: usize, after: isize, x: i32, y: i32, cx: i32, cy: i32, flags: u32) -> i32;
    fn PeekMessageW(m: *mut [usize; 8], w: usize, a: u32, b: u32, take: u32) -> i32;
    fn DispatchMessageW(m: *const [usize; 8]) -> isize;
    fn GetForegroundWindow() -> usize;
    fn GetWindowThreadProcessId(w: usize, p: *mut u32) -> u32;
    fn GetWindowRect(w: usize, r: *mut Rect) -> i32;
    fn GetDC(w: usize) -> usize;
    fn ReleaseDC(w: usize, dc: usize) -> i32;
    fn FillRect(dc: usize, r: *const Rect, brush: usize) -> i32;
    fn DrawTextW(dc: usize, s: *const u16, n: i32, r: *mut Rect, how: u32) -> i32;
    fn SetThreadDpiAwarenessContext(c: isize) -> isize;
}
#[link(name = "gdi32")]
extern "system" {
    fn CreateSolidBrush(c: u32) -> usize;
    fn CreateFontW(h: i32, w: i32, e: i32, o: i32, weight: i32, i: u32, u: u32, s: u32, set: u32, out: u32, clip: u32, quality: u32, pitch: u32, face: *const u16) -> usize;
    fn SelectObject(dc: usize, o: usize) -> usize;
    fn DeleteObject(o: usize) -> i32;
    fn SetTextColor(dc: usize, c: u32) -> u32;
    fn SetBkMode(dc: usize, m: i32) -> i32;
}
extern "system" { fn GetCurrentProcessId() -> u32; }
static AT: [AtomicU32; 4] = [const { AtomicU32::new(0) }; 4];
static THERE: AtomicBool = AtomicBool::new(false);
/// from the game's thread, every frame
pub unsafe fn here_is(p: [f32; 3], me: [u64; 2]) {
    let faces = f32::from_bits(native(0x3C0_9ED0, &[me[0], me[1]])[0] as u32).to_degrees().rem_euclid(360.0); // GET_ENTITY_HEADING answers in radians
    for (a, v) in AT.iter().zip([p[0], p[1], p[2], faces]) { a.store(v.to_bits(), Relaxed); }
    THERE.store(true, Relaxed);
}
pub fn show() { if here().join("vdlc_coords.txt").exists() { std::thread::spawn(|| unsafe { run() }); } }
unsafe fn run() {
    SetThreadDpiAwarenessContext(-4);
    let w = |s: &str| s.encode_utf16().chain([0]).collect::<Vec<u16>>();
    let (name, face, module) = (w("vdlc_coords"), w("Consolas"), GetModuleHandleW(std::ptr::null()));
    let c = Class { size: std::mem::size_of::<Class>() as u32, style: 0, procedure: DefWindowProcW as *const () as usize, extra: [0; 2], module, icon: 0, cursor: 0, back: 0, menu: 0, name: name.as_ptr(), small: 0 };
    RegisterClassExW(&c);
    // over everything, never in front, the mouse goes through, not in the task bar
    // an owner that is never seen: without one it would pass for the game's main window
    let owner = CreateWindowExW(0x80, name.as_ptr(), name.as_ptr(), 0x8000_0000, 0, 0, 1, 1, 0, 0, module, 0);
    let win = CreateWindowExW(0x0808_00A8, name.as_ptr(), name.as_ptr(), 0x8000_0000, 0, 0, 10, 10, owner, 0, module, 0);
    if win == 0 { log("coordinates: no window"); return; }
    SetLayeredWindowAttributes(win, 0, 215, 2);
    let black = CreateSolidBrush(0x0014_1010);
    let (mut font, mut tall, mut shown, mut was, mut last) = (0usize, 0, false, String::new(), Rect::default());
    loop {
        std::thread::sleep(std::time::Duration::from_millis(100));
        let mut m = [0usize; 8];
        while PeekMessageW(&mut m, 0, 0, 0, 1) != 0 { DispatchMessageW(&m); }
        let (front, mut p, mut r) = (GetForegroundWindow(), 0u32, Rect::default());
        GetWindowThreadProcessId(front, &mut p);
        if p != GetCurrentProcessId() || !THERE.load(Relaxed) || GetWindowRect(front, &mut r) == 0 {
            if shown { ShowWindow(win, 0); shown = false; }
            continue;
        }
        let h = ((r.b - r.t) / 45).max(14);
        if h != tall { if font != 0 { DeleteObject(font); } font = CreateFontW(-h, 0, 0, 0, 700, 0, 0, 0, 0, 0, 0, 4, 0, face.as_ptr()); tall = h; }
        let place = Rect { l: r.l + h / 2, t: r.t + h * 9 / 4, r: h * 13 / 2, b: h * 5 };
        if !shown || place != last { SetWindowPos(win, -1, place.l, place.t, place.r, place.b, 0x50); last = place; was.clear(); shown = true; }
        let v: Vec<f32> = AT.iter().map(|a| f32::from_bits(a.load(Relaxed))).collect();
        let s = format!("X {:.1}\nY {:.1}\nZ {:.1}\nH {:.0}", v[0], v[1], v[2], v[3]);
        if s == was { continue; }
        let dc = GetDC(win);
        let old = SelectObject(dc, font);
        FillRect(dc, &Rect { l: 0, t: 0, r: place.r, b: place.b }, black);
        SetBkMode(dc, 1);
        SetTextColor(dc, 0x00FF_FFFF);
        let t = w(&s);
        DrawTextW(dc, t.as_ptr(), -1, &mut Rect { l: h / 3, t: h / 6, r: place.r, b: place.b }, 0);
        SelectObject(dc, old);
        ReleaseDC(win, dc);
        was = s;
    }
}
