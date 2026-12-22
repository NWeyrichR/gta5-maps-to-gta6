// Finds a file name whose GTA VI 64-bit asset id (MurmurHash3 x64 128, low half, seed 0) is a wanted value.
// Name = 16-character prefix + 16 found characters. Usage: hashname <threads> <hex id>...
use std::sync::atomic::{AtomicBool, Ordering};
const C1: u64 = 0x87C37B91114253D5;
const C2: u64 = 0x4CF5AD432745937F;
const PRE: &[u8; 16] = b"vc2vi_maptile3d_";
fn fmix(mut k: u64) -> u64 { k ^= k >> 33; k = k.wrapping_mul(0xFF51AFD7ED558CCD); k ^= k >> 33; k = k.wrapping_mul(0xC4CEB9FE1A85EC53); k ^ (k >> 33) }
fn inv(a: u64) -> u64 { let mut x = a; for _ in 0..6 { x = x.wrapping_mul(2u64.wrapping_sub(a.wrapping_mul(x))); } x }
fn mix1(k: u64) -> u64 { k.wrapping_mul(C1).rotate_left(31).wrapping_mul(C2) }
fn mix2(k: u64) -> u64 { k.wrapping_mul(C2).rotate_left(33).wrapping_mul(C1) }
fn block(h1: &mut u64, h2: &mut u64, k1: u64, k2: u64) {
    *h1 ^= mix1(k1); *h1 = h1.rotate_left(27).wrapping_add(*h2).wrapping_mul(5).wrapping_add(0x52DCE729);
    *h2 ^= mix2(k2); *h2 = h2.rotate_left(31).wrapping_add(*h1).wrapping_mul(5).wrapping_add(0x38495AB5);
}
fn hash32(d: &[u8]) -> u64 {
    let (mut a, mut b) = (0, 0);
    for c in d.chunks(16) { block(&mut a, &mut b, u64::from_le_bytes(c[..8].try_into().unwrap()), u64::from_le_bytes(c[8..].try_into().unwrap())); }
    a ^= 32; b ^= 32; a = a.wrapping_add(b); b = b.wrapping_add(a); fmix(a).wrapping_add(fmix(b))
}
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let n: u64 = a[1].parse().unwrap();
    let mut ok = [false; 256];
    for c in b"abcdefghijklmnopqrstuvwxyz0123456789_-+=!#$&'(),;@[]^`{}~" { ok[*c as usize] = true; }
    let (i1, i2, i5) = (inv(C1), inv(C2), inv(5));
    let (m1, m2) = (inv(0xFF51AFD7ED558CCD), inv(0xC4CEB9FE1A85EC53));
    let unfmix = move |mut k: u64| { k ^= k >> 33; k = k.wrapping_mul(m2); k ^= k >> 33; k = k.wrapping_mul(m1); k ^ (k >> 33) };
    let (mut p1, mut p2) = (0, 0);
    block(&mut p1, &mut p2, u64::from_le_bytes(PRE[..8].try_into().unwrap()), u64::from_le_bytes(PRE[8..].try_into().unwrap()));
    for t in &a[2..] {
        let want = u64::from_str_radix(t.trim_start_matches("0x"), 16).unwrap();
        let done = AtomicBool::new(false);
        std::thread::scope(|s| for th in 0..n { let (ok, done) = (&ok, &done); s.spawn(move || {
            let good = |k: u64| k.to_le_bytes().iter().all(|c| ok[*c as usize]);
            let mut x = th;
            while x & 0xFFFFF > n || !done.load(Ordering::Relaxed) {
                // final: a2 = a+b, b2 = b+a2, id = fmix(a2)+fmix(b2); choose fmix(a2), the rest follows
                let y = x.wrapping_mul(0x9E3779B97F4A7C15); x += n;
                let a2 = unfmix(y); let b2 = unfmix(want.wrapping_sub(y));
                let b = b2.wrapping_sub(a2); let h1 = a2.wrapping_sub(b) ^ 32; let h2 = b ^ 32;
                let q = h1.wrapping_sub(0x52DCE729).wrapping_mul(i5).wrapping_sub(p2).rotate_right(27) ^ p1;
                let k1 = q.wrapping_mul(i2).rotate_right(31).wrapping_mul(i1);
                if !good(k1) { continue }
                let q = h2.wrapping_sub(0x38495AB5).wrapping_mul(i5).wrapping_sub(h1).rotate_right(31) ^ p2;
                let k2 = q.wrapping_mul(i1).rotate_right(33).wrapping_mul(i2);
                if !good(k2) { continue }
                let mut name = PRE.to_vec(); name.extend(k1.to_le_bytes()); name.extend(k2.to_le_bytes());
                assert_eq!(hash32(&name), want);
                if !done.swap(true, Ordering::Relaxed) { println!("{} {}", t, String::from_utf8(name).unwrap()); }
            }
        }); });
    }
}
