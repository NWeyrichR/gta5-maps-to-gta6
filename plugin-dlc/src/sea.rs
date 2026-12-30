//! The noise of the sea. GTA VI's ambience is loaded by the name of the map (function 2A5270): zones, emitters, and ShoreLineList, the coast lines along which waves are heard.
//! San Andreas stands where Leonida's coast runs, so waves broke in the middle of its streets. The list is looked for by its name and may be missing: with another name none is loaded.
use super::*;
const NAMES: [(usize, &[u8]); 2] = [(0x677_9BE4, b"ShoreLineList\0"), (0x677_CACF, b"ShoreLineList_%s\0")];
pub unsafe fn sea(base: usize) {
    if here().join("vdlc_sea.txt").exists() { log("sea: Leonida's coast is left on (vdlc_sea.txt)"); return; }
    for (rva, name) in NAMES {
        let at = base + rva;
        if (0..name.len()).any(|i| *((at + i) as *const u8) != name[i]) { log(&format!("sea: another text at {rva:x}, left alone")); continue; }
        let mut old = 0;
        if VirtualProtect(at, 1, 4, &mut old) == 0 { log("sea: cannot be written"); continue; }
        *(at as *mut u8) = b'x';
        VirtualProtect(at, 1, old, &mut old);
        log(&format!("sea: no coast of Leonida ({rva:x})"));
    }
}
