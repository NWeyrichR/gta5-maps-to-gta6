//! clipmake <mould.bin> <order.json> <out.bin>: a clip dictionary of GTA VI (its virtual section, unpacked) with one animation replaced, its clips and the dictionary itself given new names.
//! order: {"dictionary": name, "animation": place, "frames": n, "tracks": [{"bone": name hash, "track": "boneRotation"|"boneTranslation", "values": [[x,y,z,w], ...]}], "clips": [names, by place]}
//! The writing is openRAGE's (replace_animation, rename_clip); this only calls it.
use or_io::container::rpf::{Rpf9Form, Rpf9Sections};
use or_io::gta6::anim::{read, rename_clip, replace_animation, track_label, AnimAt, AnimResource, ReplaceTrack, Replacement};
use or_io::gta6::hash::name_hash32;
use std::sync::Arc;

fn section(r: &AnimResource) -> &[u8] {
    &r.sections.as_ref().unwrap().virtual_section
}
/// Every clip of the root's map (+0x48 buckets, +0x50 how many) has the dictionary's key as the high half of its own: the new one put in, each entry in the bucket its key now asks for.
fn rekey(b: &mut [u8], was: u32, is: u32) {
    let u = |b: &[u8], at: usize| u64::from_le_bytes(b[at..at + 8].try_into().unwrap());
    let off = |w: u64| (w & 0x0FFF_FFFF) as usize;
    let (buckets, slots) = (off(u(b, 0x48)), (u(b, 0x50) & 0xFFFF_FFFF) as usize);
    let mut entries = Vec::new();
    for i in 0..slots {
        let mut next = u(b, buckets + 8 * i);
        while next != 0 {
            entries.push(next);
            next = u(b, off(next) + 0x10);
        }
        b[buckets + 8 * i..buckets + 8 * i + 8].fill(0);
    }
    for e in entries {
        let mut key = u(b, off(e));
        if (key >> 32) as u32 == was {
            key = u64::from(is) << 32 | key & 0xFFFF_FFFF;
        }
        let clip = off(u(b, off(e) + 8));
        b[off(e)..off(e) + 8].copy_from_slice(&key.to_le_bytes());
        b[clip + 0x58..clip + 0x60].copy_from_slice(&key.to_le_bytes());
        let slot = buckets + 8 * (key % slots as u64) as usize;
        let head = u(b, slot);
        b[off(e) + 0x10..off(e) + 0x18].copy_from_slice(&head.to_le_bytes());
        b[slot..slot + 8].copy_from_slice(&e.to_le_bytes());
    }
}
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let bytes = std::fs::read(&a[1]).expect("mould");
    if a.len() == 2 {
        // clipmake <file>: what the dictionary holds
        let r = read(&bytes).expect("reads");
        println!("{:?} clips {:?}", r.name, r.clips.iter().map(|c| &c.name).collect::<Vec<_>>());
        for c in &r.clips {
            println!("{c:?}");
        }
        for (i, x) in r.sets[0].animations.iter().enumerate() {
            println!("animation {i}: {} frames", x.frames);
            for (k, d) in x.dofs.iter().enumerate() {
                let n = f32::from(x.frames.max(2) - 1) / 30.0;
                let at: Vec<_> = (0..5).map(|j| x.sample(k, n * j as f32 / 4.0).ok()).collect();
                println!("  {:08x} {} ({}) kind {} {at:?}", d.id, track_label(d.track), d.track, d.kind);
            }
        }
        return;
    }
    let o: serde_json::Value = serde_json::from_slice(&std::fs::read(&a[2]).expect("order")).expect("json");
    let mut r = read(&bytes).expect("reads");
    r.sections = Some(Arc::new(Rpf9Sections { form: Rpf9Form::BlockMapped, virtual_section: bytes, physical: Vec::new() }));
    let at = AnimAt { set: 0, animation: o["animation"].as_u64().unwrap() as usize };
    let known: Vec<(String, u32)> = r.sets[0].animations.iter().flat_map(|x| x.dofs.iter().map(|d| (track_label(d.track), d.track))).collect();
    // running lights: a mould has only the direction it uses itself
    let known = [known, vec![("shaderSlideU".into(), 375099845), ("shaderSlideV".into(), 549987994)]].concat();
    let tracks = o["tracks"].as_array().unwrap().iter().map(|t| ReplaceTrack {
        id: t["bone"].as_u64().unwrap() as u32,
        track: known.iter().find(|k| k.0 == t["track"].as_str().unwrap()).expect("a track the mould has").1,
        values: t["values"].as_array().unwrap().iter().map(|v| std::array::from_fn(|i| v.get(i).and_then(|x| x.as_f64()).unwrap_or(0.0) as f32)).collect(),
    }).collect();
    let (mut r, done) = replace_animation(&r, at, &Replacement { frames: o["frames"].as_u64().unwrap() as u16, tracks, add_tracks: true, tolerance: 2e-4 }).expect("replaces");
    eprintln!("{done:?}");
    // the order names them by their place in the mould; a new name may move a clip to another place
    let first: Vec<String> = r.clips.iter().map(|c| c.name.clone()).collect();
    for (was, n) in first.iter().zip(o["clips"].as_array().unwrap()) {
        let i = r.clips.iter().position(|c| c.name == *was).expect("the clip");
        r = rename_clip(&r, i, n.as_str().unwrap()).expect("renames");
    }
    // the dictionary's own name and its hash: a new name no longer than the old one
    let (old, new) = (r.name.clone(), o["dictionary"].as_str().unwrap().to_string());
    assert!(new.len() <= old.len(), "the new name is longer than {old}");
    let mut b = section(&r).to_vec();
    let mut word = old.clone().into_bytes();
    word.push(0);
    let places: Vec<usize> = (0..b.len() - word.len()).filter(|i| b[*i..].starts_with(&word) && (*i == 0 || b[*i - 1] == 0)).collect();
    assert_eq!(places.len(), 1, "the name stands once");
    b[places[0]..places[0] + old.len()].fill(0);
    b[places[0]..places[0] + new.len()].copy_from_slice(new.as_bytes());
    let (was, is) = (name_hash32(old.as_bytes()).to_le_bytes(), name_hash32(new.as_bytes()).to_le_bytes());
    let keys: Vec<usize> = (0..0xB0 / 4).map(|i| 4 * i).filter(|i| b[*i..*i + 4] == was).collect();
    eprintln!("name at {:#x}, key at {:x?}", places[0], keys);
    assert_eq!(keys.len(), 1, "the key stands once in the root");
    b[keys[0]..keys[0] + 4].copy_from_slice(&is);
    rekey(&mut b, u32::from_le_bytes(was), u32::from_le_bytes(is));
    let again = read(&b).expect("reads again");
    eprintln!("{:?} clips {:?}", again.name, again.clips.iter().map(|c| &c.name).collect::<Vec<_>>());
    std::fs::write(&a[3], b).unwrap();
}
