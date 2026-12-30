//! A room is drawn only as far as it is seen through its doorway (docs/INTERIORS.md). The room stands in the same world as the street, so people, shots, lights and collisions need nothing;
//! what this does each frame is to cut the room's triangles along the lines from the camera to the sides of the opening. The camera inside: nothing is cut. The engine keeps a copy of
//! every model of its own and draws from that one, so the cut is written there; the game's own memory stays as the file is.
use super::*;
use std::sync::Mutex;
const DRAWABLES: usize = 0xA92_E7D0; // "DrawableStore": +0x38 the loaded ones, +0x80 entries {u64 name, u32 slot, u32 next}, +0x90 buckets, +0x98 how many
const REACH: f32 = 130.0; // metres from the camera: farther rooms are not drawn at all by their distance
const NONE: u32 = 0xFFE0_0000; // a triangle keeps the number of its group, its three corners become one
#[derive(Clone, Copy, PartialEq)]
enum Show { All, Nothing, Through }
struct Stream { at: usize, size: usize, kind: u8 }
struct Mesh {
    words: usize, groups: usize, vertices: usize, // places in the game's memory: triangles, their groups, the vertex data
    streams: Vec<Stream>, origin: [f32; 3], step: [f32; 3], axes: [usize; 3],
    tris: Vec<([u16; 3], u32)>, free: Vec<usize>, // free: numbers of the spare triangles
    points: Vec<[f32; 3]>, data: Vec<u8>, now: Vec<u32>, spare_groups: Vec<(usize, Vec<u16>)>,
}
struct Model { key: u64, geometries: Vec<usize>, object: usize, meshes: Vec<Mesh>, bad: u64, back: bool }
struct Room { at: [f32; 3], sin: f32, cos: f32, hole: [f32; 3], lo: [f32; 3], hi: [f32; 3], models: Vec<Model>, shown: Option<Show>, eye: [f32; 3], inside: bool, fresh: u64 }
struct State { read: bool, rooms: Vec<Room>, table: usize, search: u64, eye: [f32; 3], told: u64, spent: (u64, u64, u64) }
static STATE: Mutex<State> = Mutex::new(State { read: false, rooms: Vec::new(), table: 0, search: 0, eye: [0.0; 3], told: 0, spent: (0, 0, 0) });
fn bytes(at: usize, n: usize) -> Option<Vec<u8>> {
    let (mut v, mut got) = (vec![0u8; n], 0usize);
    unsafe { (ReadProcessMemory(-1, at, v.as_mut_ptr() as *mut c_void, n, &mut got) != 0 && got == n).then_some(v) }
}
fn u32_of(b: &[u8], at: usize) -> u32 { u32::from_le_bytes([b[at], b[at + 1], b[at + 2], b[at + 3]]) }
fn f32_of(b: &[u8], at: usize) -> f32 { f32::from_bits(u32_of(b, at)) }
/// vdlc_portals.txt: "room x y z degrees  x0 x1 top  lowest(3) highest(3)", then its models: "model" or "back" (dark, only seen from outside), "key(hex) place of each mesh in the file (hex)..."
fn read() -> Vec<Room> {
    let mut o: Vec<Room> = Vec::new();
    for l in std::fs::read_to_string(here().join("vdlc_portals.txt")).unwrap_or_default().lines() {
        let w: Vec<&str> = l.split_whitespace().collect();
        match w.first() {
            Some(&"room") => {
                let v: Vec<f32> = w[1..].iter().filter_map(|x| x.parse().ok()).collect();
                if v.len() != 13 { return Vec::new(); }
                let (sin, cos) = v[3].to_radians().sin_cos();
                o.push(Room { at: [v[0], v[1], v[2]], sin, cos, hole: [v[4], v[5], v[6]], lo: [v[7], v[8], v[9]], hi: [v[10], v[11], v[12]], models: Vec::new(), shown: None, eye: [0.0; 3], inside: false, fresh: 0 });
            }
            Some(&"model") | Some(&"back") => if let (Some(r), Some(Ok(key))) = (o.last_mut(), w.get(1).map(|x| u64::from_str_radix(x, 16))) {
                r.models.push(Model { key, geometries: w[2..].iter().filter_map(|x| usize::from_str_radix(x, 16).ok()).collect(), object: 0, meshes: Vec::new(), bad: 0, back: w[0] == "back" });
            },
            _ => {}
        }
    }
    o
}
fn object(base: usize, key: u64) -> Option<usize> {
    let s = base + DRAWABLES;
    let (entries, buckets, n) = (ptr(s + 0x80)?, ptr(s + 0x90)?, get::<u32>(s + 0x98)?);
    if n == 0 { return None; }
    let mut i = get::<u32>(buckets + 4 * (key % n as u64) as usize)?;
    for _ in 0..200 {
        if i == u32::MAX { return None; }
        let e = entries + 16 * i as usize;
        if get::<u64>(e)? == key { return ptr(ptr(s + 0x38)? + 8 * (get::<u32>(e + 8)? & 0x3F_FFFF) as usize); }
        i = get::<u32>(e + 12)?;
    }
    None
}
#[repr(C)]
struct Region { base: usize, whole: usize, whole_protect: u32, part: u32, size: usize, state: u32, protect: u32, kind: u32, pad: u32 }
extern "system" { fn VirtualQuery(at: usize, r: *mut Region, n: usize) -> usize; }
/// the engine's list {page of 64 KB of the game -> its copy}: the only one in which this page's copy holds the same bytes
fn table(at: usize) -> Option<usize> {
    let want = bytes(at, 64)?;
    let mut tried = 0;
    let mut test = |b: usize| {
        tried += 1;
        let c = get::<usize>(b + 8 * (at >> 16)).filter(|c| *c & 0xFFFF == 0 && *c > 0x1_0000 && *c < 0x7FF0_0000_0000)?;
        (bytes(c + (at & 0xFFFF), 64).as_ref() == Some(&want)).then_some(b)
    };
    // the list is mostly holes: first the starts of the pieces of memory, then every round address that could be its start
    for all in [false, true] {
        let mut a = 0x1_0000usize;
        while a < 0x7FF0_0000_0000 {
            let mut r = Region { base: 0, whole: 0, whole_protect: 0, part: 0, size: 0, state: 0, protect: 0, kind: 0, pad: 0 };
            if unsafe { VirtualQuery(a, &mut r, std::mem::size_of::<Region>()) } == 0 { break; }
            if r.state == 0x1000 && r.protect & 0x100 == 0 && r.protect & 0x44 != 0 && r.kind == 0x2_0000 {
                let found = if !all { test(r.base) } else {
                    let first = (r.base.saturating_sub(8 * (at >> 16)) + 0xFFFF) & !0xFFFF;
                    (0..r.size >> 16).find_map(|k| test(first + (k << 16)))
                };
                if let Some(b) = found { log(&format!("portal: the engine's copies are listed at {b:x}")); return Some(b); }
            }
            a = r.base + r.size.max(0x1000);
        }
    }
    log(&format!("portal: the engine's list was not found, {tried} places looked at"));
    None
}
/// where the engine keeps its copy of a place in the game's memory
struct Copies { table: usize, page: usize, copy: usize }
impl Copies {
    fn of(&mut self, at: usize) -> Option<usize> {
        if at >> 16 != self.page { self.copy = get::<usize>(self.table + 8 * (at >> 16)).filter(|c| *c & 0xFFFF == 0 && *c > 0x1_0000 && *c < 0x7FF0_0000_0000)?; self.page = at >> 16; }
        Some(self.copy + (at & 0xFFFF))
    }
    unsafe fn put(&mut self, at: usize, b: &[u8]) -> Option<()> {
        for (i, c) in b.chunks(4).enumerate() { let p = self.of(at + 4 * i)?; std::ptr::copy_nonoverlapping(c.as_ptr(), p as *mut u8, c.len()); }
        Some(())
    }
}
fn mesh(geometry: usize) -> Option<Mesh> {
    let (view, buffer) = (ptr(geometry + 0x40)?, ptr(geometry + 8)?);
    let list = ptr(ptr(view)? + 0x18)?;
    let h = bytes(list, 12)?;
    let (n, t, r) = ((u32_of(&h, 0) & 0xFFFF) as usize, u32_of(&h, 4) as usize, u32_of(&h, 8) as usize);
    if u32_of(&h, 0) >> 16 != 0x8000 || n > 2048 || t > 65535 || r > 65535 { return None; }
    let body = bytes(list + 12, 16 * n + 4 * t + 2 * r)?;
    let size = 4 * get::<u32>(buffer + 8)? as usize;
    let (vertices, declaration) = (ptr(buffer + 0x18)?, ptr(buffer + 0x40)?);
    let data = bytes(vertices, size)?;
    if size < 0x80 || u32_of(&data, 0x5C) != 0x200 { return None; }
    let count = (get::<u64>(declaration + 0x138)? >> 10) as usize;
    let sizes = bytes(declaration + 0xD0, 52)?;
    const CHANNEL: [usize; 20] = [0, 24, 4, 28, 29, 8, 16, 17, 20, 21, 12, 9, 25, 26, 30, 31, 32, 33, 10, 11];
    let streams: Vec<Stream> = (0..20).filter(|k| u32_of(&data, 4 * k) != 0).map(|k| { let w = u32_of(&data, 4 * k); Stream { at: 2 * (w >> 8) as usize, size: sizes[CHANNEL[k]] as usize, kind: w as u8 } }).collect();
    if streams.first()?.kind != 0x42 || streams.iter().any(|s| s.size == 0 || s.at + s.size * count > size) { return None; }
    let origin = [0, 1, 2].map(|k| f32_of(&data, 0x60 + 4 * k));
    let step = [0, 1, 2].map(|k| f32_of(&data, 0x70 + 4 * k));
    let axes = *[[2, 1, 0], [2, 0, 1], [0, 1, 2]].get(u32_of(&data, 0x6C) as usize)?;
    let p0 = streams[0].at;
    let points: Vec<[f32; 3]> = (0..count).map(|i| {
        let (a, b) = (u32_of(&data, p0 + 8 * i), u32_of(&data, p0 + 8 * i + 4));
        let q = [a >> 8, (b & 0xFFFF) << 8 | a & 0xFF, b >> 16];
        let mut p = [0f32; 3];
        for l in 0..3 { p[axes[l]] = origin[l] + q[l] as f32 * step[l]; }
        p
    }).collect();
    let (mut tris, mut free, mut spare_groups) = (Vec::with_capacity(t), Vec::new(), Vec::new());
    let mut remap = 0usize;
    for g in 0..n {
        let w = u32_of(&body, 16 * g);
        let (nv, nt) = ((w & 0x7F) as usize + 1, (w >> 7 & 0x7F) as usize + 1);
        let entry = |k: usize| { let o = 16 * n + 4 * t + 2 * (remap + k); u16::from_le_bytes([body[o], body[o + 1]]) };
        if remap + nv > r || tris.len() + nt > t { return None; }
        let mut has = false;
        for _ in 0..nt {
            let w = u32_of(&body, 16 * n + 4 * tris.len());
            let c = [w & 0x7F, w >> 7 & 0x7F, w >> 14 & 0x7F].map(|k| k as usize);
            if c.iter().any(|k| *k >= nv) { return None; }
            let v = c.map(entry);
            if v.iter().any(|x| *x as usize >= count) { return None; }
            let [a, b, d] = v.map(|x| points[x as usize]);
            let far = |p: [f32; 3], q: [f32; 3]| (0..3).map(|k| (p[k] - q[k]).abs()).fold(0.0, f32::max);
            if far(a, b) < 0.0012 && far(a, d) < 0.0012 { free.push(tris.len()); has = true; }
            tris.push((v, w));
        }
        if has { spare_groups.push((g, (0..nv).map(entry).collect())); }
        remap += nv;
    }
    let now = tris.iter().map(|t| t.1).collect();
    Some(Mesh { words: list + 12 + 16 * n, groups: list + 12, vertices, streams, origin, step, axes, tris, free, points, data, now, spare_groups })
}
fn half(x: f32) -> u32 { // f16, rounded up; for 0.001 to 60000
    let b = x.max(0.001).to_bits();
    let h = ((b >> 23) as i32 - 112) << 10 | (b >> 13 & 0x3FF) as i32;
    (h + 1) as u32
}
impl Mesh {
    /// the cut: planes are {x, y, z, w}, inside is where x*a + y*b + z*c + w <= 0
    unsafe fn cut(&mut self, copies: &mut Copies, planes: &[[f32; 4]; 5], show: Show, all: bool) -> Option<usize> {
        let (mut next, mut used, mut wrote) = (0usize, 0usize, 0usize);
        let mut words: Vec<u32> = Vec::with_capacity(self.tris.len());
        let mut placed: Vec<(u16, [f32; 3])> = Vec::new();
        let mut is_free = 0;
        for (k, (v, w)) in self.tris.iter().enumerate() {
            if is_free < self.free.len() && self.free[is_free] == k { is_free += 1; words.push(w & NONE); continue; }
            if show == Show::Nothing { words.push(w & NONE); continue; }
            let p = v.map(|i| self.points[i as usize]);
            let mut d = [[0f32; 5]; 3];
            for c in 0..3 { for (j, q) in planes.iter().enumerate() { d[c][j] = p[c][0] * q[0] + p[c][1] * q[1] + p[c][2] * q[2] + q[3]; } }
            if (0..5).any(|j| d[0][j] > 0.0 && d[1][j] > 0.0 && d[2][j] > 0.0) { words.push(w & NONE); continue; }
            if (0..5).all(|j| d[0][j] <= 0.0 && d[1][j] <= 0.0 && d[2][j] <= 0.0) { words.push(*w); continue; }
            words.push(w & NONE);
            // what is left of it: corners as shares of the three old ones
            let mut poly: Vec<[f32; 3]> = vec![[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]];
            for j in 0..5 {
                let at = |s: &[f32; 3]| s[0] * d[0][j] + s[1] * d[1][j] + s[2] * d[2][j];
                let mut o = Vec::with_capacity(8);
                for i in 0..poly.len() {
                    let (a, b) = (poly[i], poly[(i + 1) % poly.len()]);
                    let (x, y) = (at(&a), at(&b));
                    if x <= 0.0 { o.push(a); }
                    if (x <= 0.0) != (y <= 0.0) { let f = x / (x - y); o.push([0, 1, 2].map(|k| a[k] + (b[k] - a[k]) * f)); }
                }
                poly = o;
                if poly.len() < 3 { break; }
            }
            if poly.len() < 3 { continue; }
            for i in 1..poly.len() - 1 {
                let Some(&f) = self.free.get(next) else { break }; // none left: that bit is missing rather than out in the street
                next += 1;
                let (fv, _) = self.tris[f];
                for (c, s) in [(0, poly[0]), (1, poly[i]), (2, poly[i + 1])] {
                    let to = fv[c] as usize;
                    let most = if s[0] >= s[1] && s[0] >= s[2] { 0 } else if s[1] >= s[2] { 1 } else { 2 };
                    let q = [0, 1, 2].map(|k| s[0] * p[0][k] + s[1] * p[1][k] + s[2] * p[2][k]);
                    placed.push((to as u16, q));
                    for (nth, st) in self.streams.iter().enumerate() {
                        let old = |c: usize| st.at + st.size * v[c] as usize;
                        let mut b = [0u8; 16];
                        match st.kind {
                            // the same kind stands for the place (the first stream, whole numbers) and for texture coordinates (two f32)
                            0x42 if nth > 0 => for k in 0..2 { let g = |c: usize| f32_of(&self.data, old(c) + 4 * k); b[4 * k..4 * k + 4].copy_from_slice(&(s[0] * g(0) + s[1] * g(1) + s[2] * g(2)).to_le_bytes()); },
                            0x42 => {
                                let l = [0, 1, 2].map(|l| (((q[self.axes[l]] - self.origin[l]) as f64 / (self.step[l] as f64).max(1e-30)).round().clamp(0.0, if l == 2 { 65535.0 } else { 16777215.0 })) as u32);
                                b[..4].copy_from_slice(&(l[0] << 8 | l[1] & 0xFF).to_le_bytes()); b[4..8].copy_from_slice(&(l[1] >> 8 | l[2] << 16).to_le_bytes());
                            }
                            0x28 => for k in 0..2 { let g = |c: usize| i16::from_le_bytes([self.data[old(c) + 2 * k], self.data[old(c) + 2 * k + 1]]) as f32; let x = (s[0] * g(0) + s[1] * g(1) + s[2] * g(2)).round() as i16; b[2 * k..2 * k + 2].copy_from_slice(&x.to_le_bytes()); },
                            0x26 => for k in 0..4 { let g = |c: usize| self.data[old(c) + k] as f32; b[k] = (s[0] * g(0) + s[1] * g(1) + s[2] * g(2)).round() as u8; },
                            _ => { let n = st.size.min(16); b[..n].copy_from_slice(&self.data[old(most)..old(most) + n]); }
                        }
                        copies.put(self.vertices + st.at + st.size * to, &b[..st.size.min(16)])?;
                    }
                }
                used += 1;
            }
        }
        for &f in &self.free[..next] { words[f] = self.tris[f].1; }
        // the groups with spare triangles are left out by the ball around them, so it has to fit
        if used > 0 {
            for (g, vs) in &self.spare_groups {
                let (mut lo, mut hi) = ([f32::MAX; 3], [f32::MIN; 3]);
                let place = |v: u16| placed.iter().find(|p| p.0 == v).map(|p| p.1);
                let mut any = Vec::with_capacity(vs.len());
                for v in vs { if let Some(p) = place(*v).or_else(|| (!self.free.iter().any(|f| self.tris[*f].0.contains(v))).then(|| self.points[*v as usize])) { any.push(p); for k in 0..3 { lo[k] = lo[k].min(p[k]); hi[k] = hi[k].max(p[k]); } } }
                if any.is_empty() { continue; }
                let c = [0, 1, 2].map(|k| (lo[k] + hi[k]) / 2.0);
                let mut e = 0;
                while e < 15 && c.iter().any(|x| { let f = 2048.0 + (x * 2f32.powi(4 - e)).floor(); !(0.0..=4095.0).contains(&f) }) { e += 1; }
                let f = c.map(|x| (2048.0 + (x * 2f32.powi(4 - e)).floor()) as u32);
                let m = f.map(|x| (x as f32 - 2048.0) * 2f32.powi(e - 4));
                let r = any.iter().map(|p| (0..3).map(|k| (p[k] - m[k]).powi(2)).sum::<f32>().sqrt()).fold(0.0, f32::max);
                let at = self.groups + 16 * g;
                copies.put(at + 2, &(half(r + 0.02) as u16).to_le_bytes())?;
                copies.put(at + 8, &(f[0] | f[1] << 12 | (e as u32) << 28).to_le_bytes())?;
                copies.put(at + 12, &f[2].to_le_bytes())?;
            }
        }
        for (k, w) in words.iter().enumerate() { if all || self.now[k] != *w { copies.put(self.words + 4 * k, &w.to_le_bytes())?; wrote += 1; } }
        self.now = words;
        Some(wrote)
    }
}
/// eye: the camera's place; me: the player's. Every frame
pub unsafe fn portals(now: u64, eye: [f32; 3], me: [f32; 3]) {
    let Ok(mut s) = STATE.try_lock() else { return };
    if !s.read { s.read = true; s.rooms = read(); if !s.rooms.is_empty() { log(&format!("portal: {} rooms", s.rooms.len())); } }
    if s.rooms.is_empty() { return; }
    let base = BASE.load(Relaxed);
    let began = std::time::Instant::now();
    // the picture is drawn a little later than this: the camera goes on as it went
    let jump = (0..3).map(|k| (eye[k] - s.eye[k]).abs()).fold(0.0, f32::max) > 2.0;
    let ahead = if jump { eye } else { [0, 1, 2].map(|k| eye[k] + (eye[k] - s.eye[k])) };
    s.eye = eye;
    let State { rooms, table: list, search, .. } = &mut *s;
    let (mut wrote, mut busy) = (0, false);
    let mut camera_in = 0usize;
    // two places of one room share its models: the nearer one has them
    let far: Vec<f32> = rooms.iter().map(|r| (r.at[0] - ahead[0]).hypot(r.at[1] - ahead[1])).collect();
    let first: Vec<u64> = rooms.iter().map(|r| r.models.first().map_or(0, |m| m.key)).collect();
    for (n, r) in rooms.iter_mut().enumerate() {
        let second = far[n] < REACH + 60.0 && (0..far.len()).any(|k| k != n && first[k] == first[n] && (far[k], k) < (far[n], n));
        let up = if far[n] < REACH + 60.0 { doors::height(r.at) } else { 0.0 }; // the room stands so high above its picture; seen from there and from here it is the same
        let above = up > 0.0 && ahead[2] - r.at[2] > up / 2.0;
        let space = |p: [f32; 3]| { let (x, y) = (p[0] - r.at[0], p[1] - r.at[1]); let z = p[2] - r.at[2]; [x * r.cos + y * r.sin, y * r.cos - x * r.sin, if up > 0.0 && z > up / 2.0 { z - up } else { z }] };
        let e = space(ahead);
        if second || far[n] > REACH + 60.0 { if r.shown.is_some() { r.shown = None; for m in &mut r.models { m.object = 0; m.meshes.clear(); } } continue; }
        busy = true;
        let within = |p: [f32; 3]| (0..3).all(|k| p[k] > r.lo[k] - 0.4 && p[k] < r.hi[k] + 0.4);
        let p = space(me);
        // the camera is in the room when the player is in it too, or when it looks at the player through the doorway from there; a player beside the house, in the same place as the room, is outside
        let (item, player_in) = doors::behind(r.at).unwrap_or((0, false));
        let through = {
            let f = if (e[1] - p[1]).abs() < 1e-3 { 0.0 } else { p[1] / (p[1] - e[1]) }; // where the line from the player to the camera meets the wall
            let (x, z) = (p[0] + (e[0] - p[0]) * f, p[2] + 0.5 + (e[2] - p[2] - 0.5) * f);
            let hole = |x: f32, z: f32, more: f32| x > r.hole[0] - more && x < r.hole[1] + more && z > -0.5 && z < r.hole[2] + more;
            (p[1] >= 0.0 && hole(x, z, 0.15)) || (p[1].abs() < 0.6 && hole(p[0], p[2], 0.35))
        };
        let aside = e[1] > 0.0 && e[0].abs() > 2.6 && r.hi[1] > 0.5; // some rooms reach beyond their doorway's plane to the left and right of it
        // a room aloft: at the door the camera is only in its picture when it follows someone who has just gone out
        r.inside = (up == 0.0 || above || (through && p[1] >= 0.0)) && within(e) && if e[1] <= 0.0 || aside { player_in || (through && !aside) } else { false };
        if r.inside { camera_in = item; }
        let show = if r.inside { Show::All } else if e[1] <= 0.03 { Show::Nothing } else { Show::Through };
        let [x0, x1, top] = [r.hole[0] - 0.08, r.hole[1] + 0.08, r.hole[2] + 0.2]; // a little into the wall, which hides it: no bright line at the edges
        let (q, bottom) = (e[1], -0.03);
        let planes = if show == Show::All { [[0.0, 0.0, 0.0, -1.0]; 5] } else { [ // x at the wall: ex + (px - ex) * ey / (ey - py), and the same for z
            [q, x1 - e[0], 0.0, -e[0] * q - (x1 - e[0]) * q], [-q, e[0] - x0, 0.0, e[0] * q + (x0 - e[0]) * q],
            [0.0, top - e[2], q, -e[2] * q - (top - e[2]) * q], [0.0, e[2] - bottom, -q, e[2] * q + (bottom - e[2]) * q], [0.0, 1.0, 0.0, -0.01]] };
        let moved = (0..3).any(|k| (e[k] - r.eye[k]).abs() > (0.0004 * far[n]).max(0.0005)); // far away the same step changes less
        let all = now >= r.fresh;
        if all { r.fresh = now + 1500 + (n as u64 * 397) % 700; } // not all in one frame
        let mut done = true;
        for m in r.models.iter_mut() {
            let o = object(base, m.key).unwrap_or(0);
            let mut new = false;
            if o != m.object || (m.bad != 0 && now >= m.bad) {
                m.object = o; m.meshes.clear(); m.bad = 0; new = true;
                if o != 0 {
                    for g in &m.geometries { match mesh(o + g) { Some(x) => m.meshes.push(x), None => m.bad = now + 500 } }
                    if m.bad != 0 { log(&format!("portal: model {:x} at {o:x} is not as expected", m.key)); m.meshes.clear(); }
                }
            }
            if m.meshes.is_empty() { continue; }
            if *list == 0 {
                if now < *search { done = false; continue; }
                *search = now + 10000;
                match table(m.meshes[0].groups - 12) { Some(t) => *list = t, None => { done = false; continue; } }
            }
            if !(new || all || moved || r.shown != Some(show)) || (show != Show::Through && r.shown == Some(show) && !new && !all) { continue; }
            let mut c = Copies { table: *list, page: 0, copy: 0 };
            for x in m.meshes.iter_mut() {
                // the copy must be this model's: its head and one group are never changed here
                let same = c.of(x.groups - 12).and_then(|p| get::<[u32; 3]>(p)) == get::<[u32; 3]>(x.groups - 12);
                if !same { done = false; m.object = 0; break; }
                match x.cut(&mut c, &planes, if m.back && show == Show::All { Show::Nothing } else { show }, new || all) { Some(n) => wrote += n, None => { done = false; } }
            }
        }
        if moved || all || r.shown != Some(show) { r.eye = e; }
        if r.shown != Some(show) { log(&format!("portal: room {n} {}", match show { Show::All => "inside", Show::Nothing => "from behind", _ => "through its door" })); }
        r.shown = if done { Some(show) } else { None };
    }
    if busy { doors::camera(camera_in); }
    if busy {
        let t = began.elapsed().as_micros() as u64;
        s.spent = (s.spent.0 + t, s.spent.1 + 1, s.spent.2.max(t));
        if now >= s.told { let (a, n, w) = s.spent; log(&format!("portal: {} us a frame, worst {} us, {} frames, {} words now", a / n.max(1), w, n, wrote)); s.spent = (0, 0, 0); s.told = now + 10000; }
    }
}
