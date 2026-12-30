//! Lakes, ponds and pools of the map, put into the game's own water table (docs/WATER.md): people swim in them, they have waves and reflections.
use super::*;
fn readable(at: usize, len: usize) -> bool {
    let (mut p, end) = (at, at.saturating_add(len));
    while p < end {
        let Some(m) = query(p) else { return false };
        if m.state != 0x1000 || m.protect & 0x101 != 0 || m.protect == 0 { return false; }
        p = m.base + m.size;
    }
    true
}
fn writable(at: usize, len: usize) -> bool { readable(at, len) && query(at).is_some_and(|m| m.protect & 0xCC != 0) }
const WATER_TABLE: usize = 0x92D_B3B0; // pointer to: +0 the pieces, +0x138 the cells: 60 columns x 68 rows of 12 bytes {f32 lowest, f32 highest height, i16 count, i16 first}
const WATER_CELLS: usize = 0x140; // count and first of cell 0; its heights are 8 bytes before
const WATER_SIDE: usize = 0xC158; // pointer to the side table: +0x10 one i16 per piece, -1 = none
const PIECE: usize = 0x2C; // i16 x0 y0 x1 y1, +8 four opacities, +0x10 slope and offset of a triangle, +0x18 height, +0x1C type, +0x20 02020202, +0x29 flags
type Piece = [u8; PIECE];
struct Water {
    holes: Vec<[i32; 4]>,
    pieces: Vec<Piece>,
}
fn area_of(p: &Piece) -> [i32; 4] {
    [0, 2, 4, 6].map(|k| i16::from_le_bytes([p[k], p[k + 1]]) as i32)
}
fn with_area(p: &Piece, a: [i32; 4]) -> Piece {
    let mut p = *p;
    for k in 0..4 {
        p[2 * k..2 * k + 2].copy_from_slice(&(a[k] as i16).to_le_bytes());
    }
    p
}
fn load_water() -> Water {
    let mut w = Water { holes: Vec::new(), pieces: Vec::new() };
    for line in std::fs::read_to_string(here().join("vdlc_water.txt")).unwrap_or_default().lines() {
        let q: Vec<&str> = line.split_whitespace().collect();
        let v: Vec<f32> = q.iter().skip(1).filter_map(|t| t.parse().ok()).collect();
        match q.first() {
            Some(&"hole") if v.len() == 4 => w.holes.push([v[0] as i32, v[1] as i32, v[2] as i32, v[3] as i32]),
            Some(&"quad") if v.len() == 13 => {
                let mut p = with_area(&[0; PIECE], [v[0] as i32, v[1] as i32, v[2] as i32, v[3] as i32]);
                for k in 0..4 {
                    p[8 + k] = v[8 + k] as u8;
                }
                p[0x10..0x14].copy_from_slice(&v[5].to_le_bytes());
                p[0x14..0x18].copy_from_slice(&v[6].to_le_bytes());
                p[0x18..0x1C].copy_from_slice(&v[7].to_le_bytes());
                p[0x1C] = v[4] as u8;
                p[0x20..0x24].fill(2);
                p[0x29] = u8::from_str_radix(q[13], 16).unwrap_or(0x41);
                w.pieces.push(p);
            }
            _ => {}
        }
    }
    w
}
/// What is left of a stock piece when the rectangle `h` is cut out of it.
fn cut_out(p: &Piece, h: &[i32; 4]) -> Vec<Piece> {
    let a = area_of(p);
    let b = [a[0].max(h[0]), a[1].max(h[1]), a[2].min(h[2]), a[3].min(h[3])];
    if b[0] >= b[2] || b[1] >= b[3] {
        return vec![*p];
    }
    if p[0x1C] != 0 {
        return if b == a { vec![] } else { vec![*p] }; // a triangle goes only as a whole
    }
    [[a[0], a[1], b[0], a[3]], [b[2], a[1], a[2], a[3]], [b[0], a[1], b[2], b[1]], [b[0], b[3], b[2], a[3]]]
        .iter()
        .filter(|r| r[0] < r[2] && r[1] < r[3])
        .map(|r| with_area(p, *r))
        .collect()
}
const SEA_COLUMNS: usize = 4; // of 60: the open sea at the western edge of the world, some 20 km from the map
/// Gives the game its table with our water in it. `mine` is the list made last time. Returns the number of cells changed.
fn apply_water(base: usize, water: &Water, mine: &mut usize) -> Result<usize, u32> {
    let table = ptr(base + WATER_TABLE).ok_or(10u32)?;
    let (old, cells) = (ptr(table).ok_or(11u32)?, table + WATER_CELLS);
    if old == *mine {
        return Err(0);
    }
    if water.pieces.is_empty() || !readable(cells, 60 * 68 * 12) || !writable(table, 8) {
        return Err(1);
    }
    let cell = |c: usize| -> (i32, i32) { unsafe { (((cells + 12 * c) as *const i16).read_unaligned() as i32, ((cells + 12 * c + 2) as *const i16).read_unaligned() as i32) } };
    let total = (0..60 * 68).map(cell).filter(|c| c.0 > 0).map(|c| c.0 + c.1).max().ok_or(12u32)? as usize;
    if !(1000..30000).contains(&total) || !readable(old, total * PIECE) {
        return Err(2);
    }
    let mut all: Vec<Piece> = unsafe { std::slice::from_raw_parts(old as *const Piece, total) }.to_vec();
    let mut lists = Vec::new();
    for c in 0..60 * 68 {
        let (x, y) = ((c / 68) as i32 * 512 - 19456, (c % 68) as i32 * 512 - 17408);
        let ours: Vec<Piece> = water.pieces.iter().filter(|p| { let a = area_of(p); a[0] >= x && a[2] <= x + 512 && a[1] >= y && a[3] <= y + 512 }).copied().collect();
        let holed = water.holes.iter().any(|h| h[0] < x + 512 && h[2] > x && h[1] < y + 512 && h[3] > y);
        if !holed && ours.is_empty() {
            continue;
        }
        let (count, first) = cell(c);
        let mut left: Vec<Piece> = if count > 0 && first >= 0 { all[first as usize..(first + count) as usize].to_vec() } else { Vec::new() };
        for h in &water.holes {
            left = left.iter().flat_map(|p| cut_out(p, h)).collect();
        }
        // no sea under a lake: asked for the height of the water the game may take the sea's, and one falls through the lake
        for q in &ours {
            left = left.iter().flat_map(|p| cut_out(p, &area_of(q))).collect();
        }
        left.extend(ours);
        lists.push((c, left));
    }
    // The game keeps one visibility bit per piece, for as many pieces as the stock table has: a piece with a higher number is drawn or not by
    // whatever lies behind that list, and the water blinks. So ours take over stock numbers: those of the cells we change, and if they are not
    // enough, those of the open sea at the western edge of the world (there only numbers without an entry in the side table, -1). A lake of the
    // stock game in a cell that we replace is gone, so its numbers are free too: their entries in the side table become -1, as open water has.
    let side = ptr(table + WATER_SIDE).ok_or(13u32)?;
    let side = ptr(side + 0x10).filter(|p| writable(*p, 2 * total)).ok_or(14u32)?;
    let plain = |n: usize| unsafe { ((side + 2 * n) as *const i16).read_unaligned() } == -1;
    let mut order: Vec<usize> = (0..lists.len()).collect();
    order.sort_by_key(|k| std::cmp::Reverse(lists[*k].1.len()));
    let numbers = |edge: &[usize]| -> Option<Vec<usize>> {
        let mut free = vec![false; total];
        for (c, replaced) in lists.iter().map(|l| (l.0, true)).chain(edge.iter().map(|c| (*c, false))) {
            let (count, first) = cell(c);
            if count > 0 && first >= 0 {
                (first as usize..(first + count) as usize).filter(|n| *n < total && (replaced || plain(*n))).for_each(|n| free[n] = true);
            }
        }
        let mut runs: Vec<(usize, usize)> = Vec::new(); // first, count
        for n in (0..total).filter(|n| free[*n]) {
            match runs.last_mut() {
                Some(r) if r.0 + r.1 == n => r.1 += 1,
                _ => runs.push((n, 1)),
            }
        }
        let mut at = vec![0; lists.len()];
        for k in &order {
            let need = lists[*k].1.len();
            if need > 0 {
                let r = runs.iter_mut().filter(|r| r.1 >= need).min_by_key(|r| r.1)?; // the smallest run it fits in
                at[*k] = r.0;
                *r = (r.0 + need, r.1 - need);
            }
        }
        Some(at)
    };
    let edge: Vec<usize> = (0..SEA_COLUMNS * 68).filter(|c| cell(*c).0 > 0 && !lists.iter().any(|l| l.0 == *c)).collect();
    let (given, places) = match numbers(&[]) {
        Some(at) => (Vec::new(), at),
        None => (edge.clone(), numbers(&edge).ok_or(15u32)?),
    };
    let mut numbered = Vec::new();
    let mut changed = Vec::new(); // cell, lowest and highest water in it, count, first
    for ((c, left), at) in lists.iter().zip(&places) {
        let at = *at;
        let z = |p: &Piece| f32::from_le_bytes([p[0x18], p[0x19], p[0x1A], p[0x1B]]);
        let (lo, hi) = if left.is_empty() { (9999.0, 0.0) } else { left.iter().map(z).fold((f32::MAX, f32::MIN), |a, z| (a.0.min(z), a.1.max(z))) };
        changed.push((*c, lo, hi, left.len() as i16, at as i16));
        all[at..at + left.len()].copy_from_slice(left);
        numbered.push((at, left.len()));
    }
    if !writable(cells - 8, 60 * 68 * 12) {
        return Err(3);
    }
    all.extend([[0; PIECE]; 16]);
    let new = Box::leak(all.into_boxed_slice()).as_ptr() as usize;
    let put = |c: usize, lo: f32, hi: f32, count: i16, first: i16| unsafe {
        let at = cells - 8 + 12 * c;
        (at as *mut f32).write_volatile(lo);
        ((at + 4) as *mut f32).write_volatile(hi);
        ((at + 8) as *mut u32).write_volatile(count as u16 as u32 | (first as u16 as u32) << 16);
    };
    for c in &given {
        put(*c, 9999.0, 0.0, 0, 0);
    }
    std::sync::atomic::fence(std::sync::atomic::Ordering::SeqCst);
    unsafe { (table as *mut usize).write_volatile(new) };
    std::sync::atomic::fence(std::sync::atomic::Ordering::SeqCst);
    for n in numbered.iter().flat_map(|r| r.0..r.0 + r.1) {
        unsafe { ((side + 2 * n) as *mut i16).write_volatile(-1) };
    }
    for (c, lo, hi, count, first) in &changed {
        put(*c, *lo, *hi, *count, *first);
    }
    *mine = new;
    Ok(changed.len())
}

/// Called from the game's own thread: gives a new table of the game our water, once.
pub fn keep() {
    static STATE: std::sync::Mutex<Option<(Water, usize, u64, u32)>> = std::sync::Mutex::new(None);
    let mut s = STATE.lock().unwrap();
    let (water, mine, next, tries) = s.get_or_insert_with(|| (load_water(), 0, 0, 0));
    if water.pieces.is_empty() { return; }
    let Some(now) = ptr(BASE.load(Relaxed) + WATER_TABLE).and_then(ptr) else { return };
    if now == *mine || unsafe { GetTickCount64() } < *next { return; }
    match apply_water(BASE.load(Relaxed), water, mine) {
        Ok(n) => log(&format!("water of the map: {} pieces, {n} cells changed", water.pieces.len())),
        Err(e) => { *next = unsafe { GetTickCount64() } + 3000; *tries += 1; if *tries < 4 || *tries % 50 == 0 { log(&format!("water of the map not put in: reason {e}, try {tries}")) } }
    }
}
