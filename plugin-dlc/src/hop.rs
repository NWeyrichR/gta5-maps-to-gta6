//! Order "hop x y z": the player goes that far away between two frames, still walking; then, frame by frame, where the camera stands from the player. Tells whether a doorway can lead to another place unseen.
use super::*;
use std::sync::Mutex;
static WANT: Mutex<Option<([f32; 3], u32)>> = Mutex::new(None);
pub fn ask(d: [f32; 3]) { if let Ok(mut w) = WANT.lock() { *w = Some((d, 0)); } }
fn place(p: [u64; 2]) -> [f32; 3] { [f32::from_bits(p[0] as u32), f32::from_bits((p[0] >> 32) as u32), f32::from_bits(p[1] as u32)] }
/// Called every frame where a script stands
pub unsafe fn hop(me: [u64; 2]) {
    let Ok(mut w) = WANT.try_lock() else { return };
    let Some((d, n)) = w.as_mut() else { return };
    let at = |f: usize, a: &[u64]| { let r = timed(f, a); place([r[0], r[1]]) };
    let p = at(GET_ENTITY_COORDS, &[me[0], me[1], 1]);
    let c = at(0x3CD_1E40, &[]); // GET_GAMEPLAY_CAM_COORD
    let r = at(0x3CD_2F10, &[]); // the camera that is drawn
    log(&format!("hop {n}: player {:.2} {:.2} {:.2} camera from him {:.3} {:.3} {:.3} drawn {:.3} {:.3} {:.3}", p[0], p[1], p[2], c[0] - p[0], c[1] - p[1], c[2] - p[2], r[0] - p[0], r[1] - p[1], r[2] - p[2]));
    if *n == 4 { let v = [((p[1] + d[1]).to_bits() as u64) << 32 | (p[0] + d[0]).to_bits() as u64, (p[2] + d[2]).to_bits() as u64]; timed(SET_ENTITY_COORDS_NO_OFFSET, &[me[0], me[1], v[0], v[1], 1, 1, 1, 0]); }
    *n += 1;
    if *n > 30 { *w = None; }
}
