// memscan (read only): looks for a counter in the running game's memory.
//   memscan <pid> first <lo> <hi> <file>      every aligned u32 between lo and hi -> file (address, value)
//   memscan <pid> grow <file> <lo> <hi>       keep those that grew by lo..hi since then (values are renewed)
//   memscan <pid> same <file>                 keep those that did not change
//   memscan <pid> moved <file> <lo> <hi>      keep those now between lo and hi and different from before
// "f" in front of a number (f0.5) = compare as f32
use std::{env, fs, io::Write};
#[repr(C)] #[derive(Default)] struct Info { base: usize, abase: usize, ap: u32, part: u16, pad: u16, size: usize, state: u32, protect: u32, kind: u32, pad2: u32 }
extern "system" {
    fn OpenProcess(a: u32, b: i32, c: u32) -> isize;
    fn ReadProcessMemory(h: isize, at: usize, to: *mut u8, n: usize, got: *mut usize) -> i32;
    fn K32QueryWorkingSetEx(h: isize, p: *mut [usize; 2], n: u32) -> i32;
    fn VirtualQueryEx(h: isize, at: usize, i: *mut Info, n: usize) -> usize;
}
fn num(s: &str) -> (f64, bool) { if let Some(x) = s.strip_prefix('f') { (x.parse().unwrap(), true) } else { (s.parse().unwrap(), false) } }
fn val(v: u32, f: bool) -> f64 { if f { f32::from_bits(v) as f64 } else { v as i32 as f64 } }
fn main() {
    let a: Vec<String> = env::args().collect();
    let h = unsafe { OpenProcess(0x410, 0, a[1].parse().unwrap()) };
    let read = |at: usize, b: &mut [u8]| { let mut g = 0; unsafe { ReadProcessMemory(h, at, b.as_mut_ptr(), b.len(), &mut g) != 0 } };
    let mut out: Vec<(u64, u32)> = vec![];
    if a[2] == "first" {
        let ((lo, f), (hi, _)) = (num(&a[3]), num(&a[4])); let (lo2, hi2) = if a.len() > 7 { (num(&a[6]).0, num(&a[7]).0) } else { (1.0, 0.0) }; let mut p = 0x10000usize; let mut i = Info::default(); let mut b = vec![0u8; 1 << 22]; let mut total = 0usize;
        while unsafe { VirtualQueryEx(h, p, &mut i, 48) } != 0 {
            if i.state == 0x1000 && i.protect & 0xCC != 0 && i.protect & 0x700 == 0 && i.kind != 0x40000 {
                let mut o = 0;
                while o < i.size {
                    let n = (i.size - o).min(b.len()); let np = n / 4096;
                    let mut w: Vec<[usize; 2]> = (0..np).map(|k| [i.base + o + 4096 * k, 0]).collect();
                    unsafe { K32QueryWorkingSetEx(h, w.as_mut_ptr(), (16 * np) as u32); }
                    let mut k = 0; // only what is in physical memory: a counter in use always is, and the rest would have to be fetched from disk
                    while k < np {
                        if w[k][1] & 1 == 0 { k += 1; continue; }
                        let s0 = k; while k < np && w[k][1] & 1 == 1 { k += 1; }
                        let (at, len) = (i.base + o + 4096 * s0, 4096 * (k - s0));
                        if read(at, &mut b[..len]) {
                            total += len;
                            for (q, c) in b[..len].chunks_exact(4).enumerate() { let v = u32::from_le_bytes(c.try_into().unwrap()); let x = val(v, f); if (x >= lo && x <= hi) || (x >= lo2 && x <= hi2) { out.push(((at + 4 * q) as u64, v)); } }
                        }
                    }
                    o += n;
                }
            }
            p = i.base + i.size; if p >= 0x7FFF_FFFF_0000 { break; }
        }
        eprintln!("read {} MB", total >> 20);
        save(&a[5], &out);
    } else {
        let raw = fs::read(&a[3]).unwrap(); let (lo, hi, f) = if a.len() > 5 { let (l, f) = num(&a[4]); (l, num(&a[5]).0, f) } else { (0.0, 0.0, false) };
        let (mut page, mut b, mut good) = (usize::MAX, vec![0u8; 4096], false);
        for c in raw.chunks_exact(12) {
            let at = u64::from_le_bytes(c[..8].try_into().unwrap()) as usize; let old = u32::from_le_bytes(c[8..].try_into().unwrap());
            if at & !4095 != page { page = at & !4095; good = read(page, &mut b); }
            if !good { continue; }
            let v = u32::from_le_bytes(b[at & 4095..(at & 4095) + 4].try_into().unwrap());
            let keep = match a[2].as_str() { "grow" => { let d = val(v, f) - val(old, f); d >= lo && d <= hi } "same" => v == old, _ => v != old && val(v, f) >= lo && val(v, f) <= hi };
            if keep { out.push((at as u64, v)); }
        }
        save(&a[3], &out);
    }
    println!("{} left", out.len());
    for (p, v) in out.iter().take(24) { println!("{p:x} = {} = {}", *v as i32, f32::from_bits(*v)); }
}
fn save(f: &str, l: &[(u64, u32)]) { let mut b = Vec::with_capacity(l.len() * 12); for (p, v) in l { b.extend(p.to_le_bytes()); b.extend(v.to_le_bytes()); } fs::File::create(f).unwrap().write_all(&b).unwrap(); }
