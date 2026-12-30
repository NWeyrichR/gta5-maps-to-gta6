//! Calm lakes (docs/WATER.md). All water of GTA VI moves with one sea, whose height follows the wind (the Beaufort scale). A lake of San Andreas is flat: near one, the game's own order
//! for the wind over water says 0; away from it the weather decides again.
use super::*;
const WIND: usize = 0x4A8_C360; // _SET_OVERRIDE_BEAUFORT_SCALE (level, on)
const IN: f32 = 260.0;
const OUT: f32 = 340.0;
fn lakes() -> &'static [[f32; 5]] {
    static L: std::sync::OnceLock<Vec<[f32; 5]>> = std::sync::OnceLock::new();
    L.get_or_init(|| std::fs::read_to_string(here().join("vdlc_water.txt")).unwrap_or_default().lines().filter_map(|l| {
        let w: Vec<&str> = l.split_whitespace().collect();
        if w.first() != Some(&"quad") { return None; }
        let f = |i: usize| w.get(i)?.parse::<f32>().ok();
        Some([f(1)?, f(2)?, f(3)?, f(4)?, f(8)?])
    }).collect())
}
pub unsafe fn lakes_calm(now: u64, at: [f32; 3]) {
    static S: std::sync::Mutex<(u64, bool, u64)> = std::sync::Mutex::new((0, false, 0));
    let Ok(mut s) = S.try_lock() else { return };
    if now < s.0 { return; }
    s.0 = now + 500;
    let d = lakes().iter().map(|q| (q[0] - at[0]).max(at[0] - q[2]).max(0.0).hypot((q[1] - at[1]).max(at[1] - q[3]).max(0.0))).fold(f32::MAX, f32::min);
    let on = d < if s.1 { OUT } else { IN };
    if on != s.1 { log(&format!("lakes: {} at {d:.0} m", if on { "calm" } else { "the weather's" })); if !on { timed(WIND, &[0, 0]); } }
    // the weather may set its own again, so the order is given once in a while
    if on && (on != s.1 || now > s.2) { timed(WIND, &[0, 1]); s.2 = now + 5_000; }
    s.1 = on;
}
