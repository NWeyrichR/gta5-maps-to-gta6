// Tiles a linear mip chain (mip 0 first, tightly packed elements) into the console layout,
// using VODKA's texture layout module (texture.rs, not included: licence not confirmed).
#[allow(dead_code)]
mod texture;
use texture::*;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let num = |s: &str| if let Some(h) = s.strip_prefix("0x") { u32::from_str_radix(h, 16).unwrap() } else { s.parse().unwrap() };
    if a[1] == "size" {
        // size w h fmt mips swizzle
        let d = TextureDesc { dimension: Dimension::Tex2d, width: num(&a[2]), height: num(&a[3]), depth_or_array: 1, mips: num(&a[5]), format: num(&a[4]), samples: 1, swizzle: Swizzle(num(&a[6])) };
        let t = Texture::new(&d).unwrap();
        let l = &t.planes[0].layout;
        println!("size {:#x} align {:#x}", t.size, t.alignment);
        for m in 0..d.mips { println!("  mip {} offset {:?}", m, l.offset(m, 0, 0, 0)); }
        return;
    }
    // tile in.bin w h fmt mips swizzle out.bin
    let (w, h, fmt, mips, sw) = (num(&a[3]), num(&a[4]), num(&a[5]), num(&a[6]), num(&a[7]));
    let lin = std::fs::read(&a[2]).unwrap();
    let d = TextureDesc { dimension: Dimension::Tex2d, width: w, height: h, depth_or_array: 1, mips, format: fmt, samples: 1, swizzle: Swizzle(sw) };
    let t = Texture::new(&d).unwrap();
    let l = &t.planes[0].layout;
    let f = format(fmt).unwrap();
    let mut out = vec![0u8; t.size as usize];
    let mut at = 0usize;
    for m in 0..mips {
        let ew = ((w >> m).max(1)).div_ceil(f.block) as usize;
        let eh = ((h >> m).max(1)).div_ceil(f.block) as usize;
        let pitch = ew * f.bytes as usize;
        let n = pitch * eh;
        l.tile(&mut out, m, 0, &lin[at..at + n], pitch, n).unwrap();
        at += n;
    }
    std::fs::write(&a[8], &out).unwrap();
    println!("tiled {}x{} fmt {} mips {} swizzle {} -> {:#x} bytes", w, h, fmt, mips, sw, out.len());
}
