// namefor KEY [KEY...]: finds a 16 letter file name whose GTA VI asset key (MurmurHash3 x64 128, low half) is KEY.
// One 16 byte block and no tail: for every guess of the other half the block can be computed backwards.
use std::sync::atomic::{AtomicBool, Ordering};
const C1: u64 = 0x87C37B91114253D5; const C2: u64 = 0x4CF5AD432745937F;
fn inv(a: u64) -> u64 { let mut x = a; for _ in 0..6 { x = x.wrapping_mul(2u64.wrapping_sub(a.wrapping_mul(x))); } x }
fn fmix(mut k: u64) -> u64 { k ^= k >> 33; k = k.wrapping_mul(0xFF51AFD7ED558CCD); k ^= k >> 33; k = k.wrapping_mul(0xC4CEB9FE1A85EC53); k ^ (k >> 33) }
fn unfmix(mut k: u64, a: u64, b: u64) -> u64 { k ^= k >> 33; k = k.wrapping_mul(b); k ^= k >> 33; k = k.wrapping_mul(a); k ^ (k >> 33) }
fn mm3(d: &[u8; 16]) -> u64 {
    let k1 = u64::from_le_bytes(d[..8].try_into().unwrap()).wrapping_mul(C1).rotate_left(31).wrapping_mul(C2);
    let k2 = u64::from_le_bytes(d[8..].try_into().unwrap()).wrapping_mul(C2).rotate_left(33).wrapping_mul(C1);
    let mut h1 = k1.rotate_left(27).wrapping_mul(5).wrapping_add(0x52DCE729);
    let mut h2 = k2.rotate_left(31).wrapping_add(h1).wrapping_mul(5).wrapping_add(0x38495AB5);
    h1 ^= 16; h2 ^= 16; h1 = h1.wrapping_add(h2); h2 = h2.wrapping_add(h1); fmix(h1).wrapping_add(fmix(h2))
}
fn main() {
    let mut ok = [false; 256]; for c in b"abcdefghijklmnopqrstuvwxyz0123456789_-+=!@#$&'(),;[]{}~^" { ok[*c as usize] = true; }
    let (i5, ic1, ic2) = (inv(5), inv(C1), inv(C2)); let (ia, ib) = (inv(0xFF51AFD7ED558CCD), inv(0xC4CEB9FE1A85EC53));
    let n = (std::thread::available_parallelism().map(|x| x.get()).unwrap_or(4) / 2).max(1) as u64;
    for key in std::env::args().skip(1) {
        let want = u64::from_str_radix(&key, 16).unwrap(); let done = AtomicBool::new(false);
        let (done, ok) = (&done, &ok); std::thread::scope(|s| for t in 0..n { s.spawn(move || {
            let mut g = t; let mut c = 0u32;
            loop {
                // g = fmix(h2): h1 + h2 = want before the last sum, then undo every step
                let b = unfmix(g, ia, ib); let a = unfmix(want.wrapping_sub(g), ia, ib);
                let h2 = b.wrapping_sub(a); let h1 = a.wrapping_sub(h2) ^ 16; let h2 = h2 ^ 16;
                let k1 = h1.wrapping_sub(0x52DCE729).wrapping_mul(i5).rotate_right(27).wrapping_mul(ic2).rotate_right(31).wrapping_mul(ic1).to_le_bytes();
                if ok[k1[0] as usize] && ok[k1[1] as usize] && ok[k1[2] as usize] && k1.iter().all(|c| ok[*c as usize]) {
                    let k2 = h2.wrapping_sub(0x38495AB5).wrapping_mul(i5).wrapping_sub(h1).rotate_right(31).wrapping_mul(ic1).rotate_right(33).wrapping_mul(ic2).to_le_bytes();
                    if k2.iter().all(|c| ok[*c as usize]) { let mut d = [0u8; 16]; d[..8].copy_from_slice(&k1); d[8..].copy_from_slice(&k2);
                        if mm3(&d) == want && !done.swap(true, Ordering::Relaxed) { println!("{want:016x} {}", String::from_utf8_lossy(&d)); } return; }
                }
                g = g.wrapping_add(n); c += 1; if c & 0xFFFFF == 0 && done.load(Ordering::Relaxed) { return; }
            }
        }); });
    }
}
