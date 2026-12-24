// VC2VI: headless GTA V Enhanced reader on CodeWalker.Core.
//   cwx stats <gtafolder>            count map files
//   cwx ymap  <gtafolder> <name> <out.xml>   export one ymap/ytyp to XML by name
//   cwx mesh  <gtafolder> <name.ydr> <out.txt>  highest-LOD mesh: "v x y z nx ny nz u v" / "f a b c" (0-based)
using System;
using System.IO;
using System.Linq;
using CodeWalker.GameFiles;

static class P
{
    static RpfManager Open(string folder)
    {
        GTA5Keys.LoadFromPath(folder, true, null);
        var m = new RpfManager();
        m.Init(folder, true, s => { }, e => Console.Error.WriteLine("err: " + e));
        return m;
    }

    static int Main(string[] a)
    {
        var m = Open(a[1]);
        var all = m.AllRpfs.SelectMany(r => r.AllEntries ?? new System.Collections.Generic.List<RpfEntry>()).OfType<RpfFileEntry>().ToList();
        if (a[0] == "stats")
        {
            Console.WriteLine($"rpfs {m.AllRpfs.Count} files {all.Count}");
            foreach (var ext in new[] { ".ymap", ".ytyp", ".ydr", ".ydd", ".yft", ".ytd", ".ybn" })
                Console.WriteLine($"{ext} {all.Count(e => e.NameLower.EndsWith(ext))}");
            return 0;
        }
        if (a[0] == "notdrawn")
        {   // notdrawn <game> <@maps.txt> <out.txt>: models whose entities are only for shadows (0x800000), reflections (0x2000000), water reflections (0x8000000) or mirrors (0x20000000), and how many of the same model are drawn as usual
            const uint only = 0x800000 | 0x2000000 | 0x8000000 | 0x20000000; var nm = new System.Collections.Generic.Dictionary<uint, string>(); var c = new System.Collections.Generic.Dictionary<uint, int[]>(); var want = new System.Collections.Generic.HashSet<string>(File.ReadAllLines(a[2].Substring(1)).Select(z => z.Trim().ToLowerInvariant()).Where(z => z != ""));
            foreach (var x in all.Where(x => x.NameLower.EndsWith(".ytyp"))) try { foreach (var ar in RpfFile.GetFile<YtypFile>(x)?.AllArchetypes ?? new Archetype[0]) nm[ar.Hash] = ar.Name; } catch { }
            void Add(uint h, uint f) { if (!c.TryGetValue(h, out var v)) c[h] = v = new int[33]; if ((f & only) == 0) v[32]++; else for (int i = 0; i < 32; i++) if ((f & only & (1u << i)) != 0) v[i]++; }
            foreach (var x in all.Where(x => want.Contains(x.NameLower))) { YmapFile y = null; try { y = RpfFile.GetFile<YmapFile>(x); } catch { } foreach (var e in y?.AllEntities ?? new YmapEntityDef[0]) Add(e.CEntityDef.archetypeName, e.CEntityDef.flags); }
            var ls = c.Where(q => q.Value.Take(32).Sum() > 0).Select(q => $"{(nm.TryGetValue(q.Key, out var n) ? n : q.Key.ToString()).ToLowerInvariant()} shadow {q.Value[23]} reflection {q.Value[25]} water {q.Value[27]} mirror {q.Value[29]} drawn {q.Value[32]}").OrderBy(q => q, StringComparer.Ordinal).ToArray();
            File.WriteAllLines(a[3], ls); Console.WriteLine($"{want.Count} maps, {c.Count} models, {ls.Length} with such a flag"); return 0;
        }
        if (a[0] == "ladders")
        {   // ladders <game> <@maps.txt> <out.txt>: every ladder of the placed models: model, bottom, top (GTA V's coordinates), normal, material, template, off at top, off at bottom, map
            var inv = System.Globalization.CultureInfo.InvariantCulture; var lad = new System.Collections.Generic.Dictionary<uint, System.Collections.Generic.List<CExtensionDefLadder>>(); var nm = new System.Collections.Generic.Dictionary<uint, string>();
            var want = new System.Collections.Generic.HashSet<string>(File.ReadAllLines(a[2].Substring(1)).Select(z => z.Trim().ToLowerInvariant()).Where(z => z != ""));
            foreach (var x in all.Where(x => x.NameLower.EndsWith(".ytyp"))) try { foreach (var ar in RpfFile.GetFile<YtypFile>(x)?.AllArchetypes ?? new Archetype[0]) { var l = (ar.Extensions ?? new MetaWrapper[0]).OfType<MCExtensionDefLadder>().Select(z => z.Data).ToList(); if (l.Count > 0 && !lad.ContainsKey(ar.Hash)) { lad[ar.Hash] = l; nm[ar.Hash] = ar.Name; } } } catch { }
            int n = 0; using var w = new StreamWriter(a[3]);
            foreach (var x in all.Where(x => want.Contains(x.NameLower)))
            {
                YmapFile y = null; try { y = RpfFile.GetFile<YmapFile>(x); } catch { }
                foreach (var e in y?.AllEntities ?? new YmapEntityDef[0])
                {
                    if (!lad.TryGetValue(e.CEntityDef.archetypeName, out var l)) continue;
                    foreach (var d in l)
                    {
                        var o = d.offsetPosition; SharpDX.Vector3 At(SharpDX.Vector3 v) => e.Position + SharpDX.Vector3.Transform(v * e.Scale, e.Orientation); var b = At(d.bottom); var t = At(d.top); var r = SharpDX.Vector3.Transform(d.normal, e.Orientation);
                        n++; w.WriteLine(string.Format(inv, "{0} {1:F3} {2:F3} {3:F3} {4:F3} {5:F3} {6:F3} {7:F4} {8:F4} {9:F4} {10} {11} {12} {13} {14}", nm[e.CEntityDef.archetypeName], b.X, b.Y, b.Z, t.X, t.Y, t.Z, r.X, r.Y, r.Z, d.materialType, d.template, d.canGetOffAtTop, d.canGetOffAtBottom, x.Name));
                    }
                }
            }
            Console.WriteLine($"{lad.Count} models with ladders, {n} ladders"); return 0;
        }
        if (a[0] == "ymap")
        {
            var e = all.First(x => x.NameLower == a[2].ToLowerInvariant());
            Console.WriteLine("found " + e.Path);
            var data = e.File.ExtractFile(e);
            var xml = MetaXml.GetXml(e, data, out var fn);
            File.WriteAllText(a[3], xml);
            Console.WriteLine($"wrote {a[3]} ({xml.Length} chars)");
            return 0;
        }
        if (a[0] == "find")
        {
            foreach (var x in all.Where(x => x.NameLower.Contains(a[2].ToLowerInvariant())).Take(40)) Console.WriteLine(x.Path);
            return 0;
        }
        if (a[0] == "hash")
        {   // cwx hash <gta> <hex,hex>: files and archetypes behind joaat hashes
            var hs = new System.Collections.Generic.HashSet<uint>(a[2].Split(',').Select(z => Convert.ToUInt32(z, 16)));
            foreach (var x in all) if (hs.Contains(JenkHash.GenHash(x.NameLower.Split('.')[0]))) Console.WriteLine("file " + x.Path);
            foreach (var x in all.Where(x => x.NameLower.EndsWith(".ytyp")))
                try { foreach (var ar in RpfFile.GetFile<YtypFile>(x)?.AllArchetypes ?? new Archetype[0]) if (hs.Contains(ar.Hash)) Console.WriteLine($"archetype {ar.Hash:x} in {x.Path} asset {ar.AssetName} txd {ar.TextureDict} box {ar.BBMin} {ar.BBMax}"); } catch { }
            return 0;
        }
        if (a[0] == "inv")
        {
            // cwx inv <gta> <path-substring> <out.txt>: every file whose path contains it, with size; counts per extension
            var hit = all.Where(x => x.Path.ToLowerInvariant().Contains(a[2].ToLowerInvariant())).ToList();
            File.WriteAllLines(a[3], hit.Select(x => $"{x.Path}\t{x.FileSize}"));
            foreach (var g in hit.GroupBy(x => Path.GetExtension(x.NameLower)).OrderByDescending(g => g.Count()))
                Console.WriteLine($"{g.Key} {g.Count()} files {g.Sum(x => (long)x.FileSize) / 1048576.0:F1} MB");
            return 0;
        }
        if (a[0] == "raw")
        {   // cwx raw <gta> <file name> <outdir>: every copy of a file, unpacked
            int k = 0; foreach (var x in all.Where(x => x.NameLower == a[2].ToLowerInvariant())) { var d = x.File.ExtractFile(x); File.WriteAllBytes(Path.Combine(a[3], (k++) + "_" + x.Name), d); Console.WriteLine($"{k - 1} {x.Path} {d.Length}"); }
            return 0;
        }
        if (a[0] == "region")
        {   // cwx region <gta> <x0,y0,x1,y1> <out.txt>: every map with an entity in the box: path, flags, entities per level in the box
            var bx = a[2].Split(',').Select(z => float.Parse(z, System.Globalization.CultureInfo.InvariantCulture)).ToArray(); var o = new System.Collections.Concurrent.ConcurrentBag<string>();
            System.Threading.Tasks.Parallel.ForEach(all.Where(x => x.NameLower.EndsWith(".ymap")), new System.Threading.Tasks.ParallelOptions { MaxDegreeOfParallelism = int.Parse(Environment.GetEnvironmentVariable("CWX_JOBS") ?? "6") }, x =>
            {
                try
                {
                    var y = RpfFile.GetFile<YmapFile>(x); var es = (y?.AllEntities ?? new YmapEntityDef[0]).Where(e => { var p = e.CEntityDef.position; return p.X >= bx[0] && p.X < bx[2] && p.Y >= bx[1] && p.Y < bx[3]; }).ToList();
                    int gr = y?.GrassInstanceBatches?.Length ?? 0; int cg = y?.CarGenerators?.Length ?? 0; if (es.Count == 0) return;
                    o.Add($"{x.NameLower} {x.Path} flags {y._CMapData.flags} content {y._CMapData.contentFlags} parent {y._CMapData.parent} n {es.Count} grass {gr} cars {cg} " + string.Join(" ", es.GroupBy(e => e.CEntityDef.lodLevel.ToString().Replace("LODTYPES_DEPTH_", "")).Select(g => g.Key + "=" + g.Count())));
                }
                catch (Exception ex) { o.Add($"ERR {x.Path} {ex.Message}"); }
            });
            File.WriteAllLines(a[3], o.OrderBy(z => z)); Console.WriteLine(o.Count + " maps"); return 0;
        }
        if (a[0] == "world2")
        {
            // cwx world2 <gta> <a.ymap,b.ymap,...> <outdir> <pathfilter> <hd|lod>: many maps at once; textures through each model's own dictionary and its parents; lights.txt.
            // as world: every entity's high-LOD mesh in world space.
            // mesh.txt: "e name" / "g shader diffuse normal" / "v x y z nx ny nz u v" / "f a b c" (indices local to the g block)
            // textures: <outdir>/tex/<name>.bin + textures.txt (first dictionary that has it)
            var filt = a.Length > 4 ? a[4].ToLowerInvariant() : "_prologue";
            var inv = System.Globalization.CultureInfo.InvariantCulture;
            var byName = new System.Collections.Generic.Dictionary<string, RpfFileEntry>();
            foreach (var x in all) if (!byName.ContainsKey(x.NameLower)) byName[x.NameLower] = x;
            var ytds = all.Where(x => x.NameLower.EndsWith(".ytd") && x.Path.ToLowerInvariant().Contains(filt)).ToList();
            var texDir = Path.Combine(a[3], "tex"); Directory.CreateDirectory(texDir);
            var have = new System.Collections.Generic.HashSet<string>();
            var dictCache = new System.Collections.Generic.List<TextureDictionary>();
            foreach (var y in ytds) { try { var f = RpfFile.GetFile<YtdFile>(y); if (f?.TextureDict != null) dictCache.Add(f.TextureDict); } catch { } }
            Console.WriteLine($"ytds {dictCache.Count}");
            var mloOf = new System.Collections.Generic.Dictionary<uint, Archetype>(); var txdOf = new System.Collections.Generic.Dictionary<uint, uint>(); var dddOf = new System.Collections.Generic.Dictionary<uint, uint>();
            foreach (var x in all.Where(x => x.NameLower.EndsWith(".ytyp")))
                try { var yt = RpfFile.GetFile<YtypFile>(x); foreach (var ar in yt?.AllArchetypes ?? new Archetype[0]) { uint h0 = ar.Hash; if (ar is MloArchetype) mloOf[h0] = ar; if (!txdOf.ContainsKey(h0)) { txdOf[h0] = ar.TextureDict; dddOf[h0] = ar.DrawableDict; } } } catch { }
            var parent = new System.Collections.Generic.Dictionary<uint, uint>();
            foreach (var x in all.Where(x => x.NameLower == "gtxd.ymt" || x.NameLower == "gtxd.meta" || x.NameLower.EndsWith("_gtxd.meta") || x.NameLower.EndsWith("mph4_gtxd.ymt")))
                try { var gt = RpfFile.GetFile<GtxdFile>(x); if (gt?.TxdRelationships != null) foreach (var kv in gt.TxdRelationships) parent[JenkHash.GenHash(kv.Key.ToLowerInvariant())] = JenkHash.GenHash(kv.Value.ToLowerInvariant()); } catch { }
            var ytdBy = new System.Collections.Generic.Dictionary<uint, RpfFileEntry>(); var yddBy = new System.Collections.Generic.Dictionary<uint, RpfFileEntry>();
            foreach (var x in all) { var h0 = JenkHash.GenHash(Path.GetFileNameWithoutExtension(x.NameLower)); if (x.NameLower.EndsWith(".ytd")) { if (!ytdBy.ContainsKey(h0)) ytdBy[h0] = x; } else if (x.NameLower.EndsWith(".ydd") && !yddBy.ContainsKey(h0)) yddBy[h0] = x; }
            var ytdC = new System.Collections.Generic.Dictionary<uint, TextureDictionary>(); uint curModel = 0;
            Console.WriteLine($"archetypes {txdOf.Count} parents {parent.Count}");
            Texture ViaTxd(uint h)
            {
                if (!txdOf.TryGetValue(curModel, out var td)) return null;
                for (int n = 0; n < 8 && td != 0; n++)
                {
                    if (!ytdC.TryGetValue(td, out var d)) { d = null; try { if (ytdBy.TryGetValue(td, out var ye)) d = RpfFile.GetFile<YtdFile>(ye)?.TextureDict; } catch { } ytdC[td] = d; }
                    var t = d?.Lookup(h); if (t?.Data?.FullData != null) return t;
                    if (!parent.TryGetValue(td, out td)) break;
                }
                return null;
            }
            var lostT = new System.Collections.Generic.HashSet<string>(); var lights = new System.Text.StringBuilder();
            Texture FindTex(TextureBase tb, DrawableBase dr)
            {
                if (tb is Texture t0 && t0.Data?.FullData != null) return t0;
                var h = JenkHash.GenHash((tb.Name ?? "").ToLowerInvariant());
                var em = dr.ShaderGroup?.TextureDictionary?.Lookup(h); if (em?.Data?.FullData != null) return em;
                var vt = ViaTxd(h); if (vt != null) return vt;
                foreach (var d in dictCache) { var t = d.Lookup(h); if (t?.Data?.FullData != null) return t; }
                lostT.Add(tb.Name ?? "?"); return null;
            }
            void SaveTex(Texture t)
            {
                if (t == null || !have.Add(t.Name)) return;
                File.WriteAllBytes(Path.Combine(texDir, t.Name + ".bin"), t.Data.FullData);
                File.AppendAllText(Path.Combine(texDir, "textures.txt"), $"{t.Name} {t.Width} {t.Height} {t.Levels} {(int)t.G9_Format} {t.Format} {t.Stride} {t.Data.FullData.Length}\n");
            }
            string Uv1(VertexData vd, VertexDeclaration info, int i, DrawableGeometry g)
            {   // terrain only: second UV set, places the layer mask (lookupsampler)
                if (!(g.Shader?.Name.ToString() ?? "").StartsWith("terrain")) return "";
                var ct = info.GetComponentType(7);
                if (ct == VertexComponentType.Float2) { var t = vd.GetVector2(i, 7); return string.Format(inv, " {0:F5} {1:F5}", t.X, t.Y); }
                if (ct == VertexComponentType.Half2) { var t = vd.GetHalf2(i, 7); return string.Format(inv, " {0:F5} {1:F5}", (float)t.X, (float)t.Y); }
                return "";
            }
            string Col(VertexData vd, VertexDeclaration info, int i, int slot)
            {   // vertex colours as r,g,b,a
                var ct = info.GetComponentType(slot); if (ct != VertexComponentType.Colour) return "-";
                var c = vd.GetColour(i, slot); return $"{c.R},{c.G},{c.B},{c.A}";
            }
            // CWX_BOX x0,y0,x1,y1: only entities placed in this box (GTA V coordinates); CWX_SHIFT dx,dy,dz: moves everything
            float[] Env(string k, string d) => (Environment.GetEnvironmentVariable(k) ?? d).Split(',').Select(z => float.Parse(z, inv)).ToArray();
            var box = Env("CWX_BOX", "-99999,-99999,99999,99999"); var sh = Env("CWX_SHIFT", "0,0,0"); var shift = new SharpDX.Vector3(sh[0], sh[1], sh[2]);
            // CWX_RAMP y0,y1,dz: from y0 to y1 (GTA V coordinates) everything rises smoothly by dz: two water levels on one sea
            var rp = Env("CWX_RAMP", "0,1,0"); float Lift(float y) { var t = Math.Max(0f, Math.Min(1f, (y - shift.Y - rp[0]) / (rp[1] - rp[0]))); return rp[2] * t * t * (3 - 2 * t); }
            var veg = new System.Text.RegularExpressions.Regex("^prop_(bush|tree|veg|plant|cactus|grass|desert_iron|skunk|palm|pine|joshua|agave|aloe|yucca|fern|log|weed|rock|creosote|s_pine|w_r_cedar|cat_tail|reed|dandy|dryweed|thindesert|coral)|_tree|bush_|_veg|_rocks?_|_roks"); var vegSeen = new System.Collections.Generic.HashSet<string>();
            var drC = new System.Collections.Generic.Dictionary<string, (DrawableBase, LightAttributes[])>();
            int ents = 0, miss = 0; long tv = 0; bool wantLod = a[5] == "lod" || a[5] == "slod"; var wantLevel = a[5] == "slod" ? rage__eLodType.LODTYPES_DEPTH_SLOD1 : rage__eLodType.LODTYPES_DEPTH_LOD;
            var levels = new System.Collections.Generic.Dictionary<string, int>();
            var sb = new StreamWriter(Path.Combine(a[3], "mesh.txt"), false, new System.Text.UTF8Encoding(false), 1 << 20);
            // CWX_TILES x0,y0,x1,y1 (tile numbers): writes <outdir>/tiles/<x>_<y>.txt (200 m) in place of mesh.txt; a block that crosses tiles goes to each
            var tl = Environment.GetEnvironmentVariable("CWX_TILES")?.Split(',').Select(int.Parse).ToArray(); var tw = new System.Collections.Generic.Dictionary<(int, int), StreamWriter>();
            if (tl != null) Directory.CreateDirectory(Path.Combine(a[3], "tiles")); var weight = new System.Collections.Generic.Dictionary<(int, int, string), long>();
            void Put(string head, System.Text.StringBuilder gb, float[] X, float[] Y, ushort[] ix, string what)
            {
                if (tl == null) { sb.Write(gb.ToString()); return; }
                var ts = new System.Collections.Generic.HashSet<(int, int)>();
                for (int i = 0; i + 2 < ix.Length; i += 3) ts.Add(((int)Math.Floor((X[ix[i]] + X[ix[i + 1]] + X[ix[i + 2]]) / 600), (int)Math.Floor((Y[ix[i]] + Y[ix[i + 1]] + Y[ix[i + 2]]) / 600)));
                string txt = null;
                foreach (var t in ts)
                {
                    if (t.Item1 < tl[0] || t.Item2 < tl[1] || t.Item1 > tl[2] || t.Item2 > tl[3]) continue;
                    if (!tw.TryGetValue(t, out var w)) tw[t] = w = new StreamWriter(Path.Combine(a[3], "tiles", t.Item1 + "_" + t.Item2 + ".txt"), false, new System.Text.UTF8Encoding(false), 1 << 19);
                    w.Write(head); w.Write(txt ?? (txt = gb.ToString())); var k = (t.Item1, t.Item2, what); weight[k] = (weight.TryGetValue(k, out var o) ? o : 0) + X.Length / ts.Count;
                }
            }
            var boned = new System.Collections.Generic.HashSet<string>();
            foreach (var mapName in a[2].StartsWith("@") ? File.ReadAllLines(a[2].Substring(1)) : a[2].Split(','))
            {
            var ym = all.FirstOrDefault(x => x.NameLower == mapName); if (ym == null) { Console.WriteLine("no map " + mapName); continue; }
            var ymap = RpfFile.GetFile<YmapFile>(ym);
            var todo = new System.Collections.Generic.List<YmapEntityDef>(ymap.AllEntities ?? new YmapEntityDef[0]); var inside = new System.Collections.Generic.HashSet<YmapEntityDef>();
            for (int ti = 0; ti < todo.Count; ti++)
            {
                var en = todo[ti];
                if (!inside.Contains(en) && mloOf.TryGetValue(en.CEntityDef.archetypeName, out var mar))
                {   // an interior: its own entities, put in the world
                    en.SetArchetype(mar); var mi = en.MloInstance;
                    Console.WriteLine($"interior {mar.Name} in {mapName} at {en.Position} {en.Orientation} entities {mi?.Entities?.Length} sets {string.Join(",", (mi?.EntitySets ?? new MloInstanceEntitySet[0]).Select(z => z?.EntitySet?.ToString() + ":" + z?.Entities?.Count))}");
                    var ma = (MloArchetype)mar; foreach (var rm in ma.rooms ?? new MCMloRoomDef[0]) Console.WriteLine($"  room {rm.RoomName} {rm._Data.bbMin} {rm._Data.bbMax}");
                    foreach (var ch in mi?.Entities ?? new YmapEntityDef[0]) { todo.Add(ch); inside.Add(ch); }
                    foreach (var es in mi?.EntitySets ?? new MloInstanceEntitySet[0]) foreach (var ch in es?.Entities ?? new System.Collections.Generic.List<YmapEntityDef>()) { todo.Add(ch); inside.Add(ch); }
                    continue;
                }
                var nm = en.CEntityDef.archetypeName.ToString().ToLowerInvariant();
                bool blown = nm == "des_prologue_door"; if (blown) nm = "des_plog_door_end";  // destructible: state after the blast
                var lk = en.CEntityDef.lodLevel.ToString(); levels[lk] = levels.TryGetValue(lk, out var lc) ? lc + 1 : 1;
                bool isHd = en.CEntityDef.lodLevel == rage__eLodType.LODTYPES_DEPTH_HD || en.CEntityDef.lodLevel == rage__eLodType.LODTYPES_DEPTH_ORPHANHD;
                if (inside.Contains(en) ? wantLod : wantLod ? en.CEntityDef.lodLevel != wantLevel : !isHd) continue;
                { var ep = inside.Contains(en) ? en.Position : en.CEntityDef.position; if (ep.X < box[0] || ep.X >= box[2] || ep.Y < box[1] || ep.Y >= box[3]) continue; }
                if (!inside.Contains(en) && (en.CEntityDef.flags & (0x800000 | 0x2000000 | 0x8000000 | 0x20000000)) != 0) { Console.WriteLine("not drawn " + nm); continue; }   // only in shadows, reflections or mirrors
                curModel = blown ? JenkHash.GenHash(nm) : (uint)en.CEntityDef.archetypeName; LightAttributes[] la = null;
                DrawableBase dr = null;
                bool cached = drC.TryGetValue(nm, out var dc); if (cached) { dr = dc.Item1; la = dc.Item2; }
                if (!cached) try {
                    if (byName.TryGetValue(nm + ".ydr", out var ye)) { var dd = RpfFile.GetFile<YdrFile>(ye)?.Drawable; dr = dd; la = dd?.LightAttributes?.data_items; }
                    else if (byName.TryGetValue(nm + ".yft", out var fe)) { var fr = RpfFile.GetFile<YftFile>(fe)?.Fragment; dr = fr?.Drawable; la = fr?.LightAttributes?.data_items; }
                    else if (dddOf.TryGetValue(curModel, out var dh) && dh != 0 && yddBy.TryGetValue(dh, out var de)) { var dy = RpfFile.GetFile<YddFile>(de); if (dy?.Dict != null && dy.Dict.TryGetValue(curModel, out var d1)) dr = d1; }
                } catch { }
                if (!cached) { if (drC.Count > 1500) drC.Clear(); drC[nm] = (dr, la); }
                if (dr == null) { miss++; Console.WriteLine("missing " + nm); continue; }
                ents++;
                var pos = en.CEntityDef.position; var q = en.CEntityDef.rotation;
                var rot = new SharpDX.Quaternion(q.X, q.Y, q.Z, q.W); rot.Invert();  // ymap stores the inverse
                if (inside.Contains(en)) { pos = en.Position; rot = en.Orientation; }
                pos += shift;
                var sc = new SharpDX.Vector3(en.CEntityDef.scaleXY, en.CEntityDef.scaleXY, en.CEntityDef.scaleZ);
                foreach (var L in la ?? new LightAttributes[0])
                {
                    var l0 = L.Position; var d0 = L.Direction;  // both belong to a bone of the model (cemetery lamp: the bone is at the top of the pole)
                    if (dr.Skeleton?.BonesMap != null && dr.Skeleton.BonesMap.TryGetValue(L.BoneId, out var bone)) { l0 = SharpDX.Vector3.TransformCoordinate(l0, bone.AbsTransform); d0 = SharpDX.Vector3.TransformNormal(d0, bone.AbsTransform); }
                    var lp = SharpDX.Vector3.Transform(l0 * sc, rot) + pos; var ld = SharpDX.Vector3.Transform(d0, rot); lp.Z += Lift(lp.Y);
                    lights.AppendLine(string.Format(inv, "{0} {1:F2} {2:F2} {3:F2} {4:F3} {5:F3} {6:F3} {7} {8} {9} {10:F2} {11:F2} {12:F1} {13} {14:F1} {15:F1} {16} {17} {18}", nm, lp.X, lp.Y, lp.Z, ld.X, ld.Y, ld.Z, L.ColorR, L.ColorG, L.ColorB, L.Intensity, L.Falloff, L.FalloffExponent, L.Type, L.ConeInnerAngle, L.ConeOuterAngle, L.Flags, L.TimeFlags, L.Flashiness));
                }
                var head = "e " + nm + (inside.Contains(en) ? " int" : "") + " " + mapName + "\r\n"; if (tl == null) sb.Write(head);
                if (Environment.GetEnvironmentVariable("CWX_LIGHTS") == "1") continue;  // lamps only
                var models = dr.DrawableModels?.High ?? dr.AllModels;
                if (veg.IsMatch(nm))
                {   // plants: the medium model (the low one when that is still heavy); they are more than half of all vertices here
                    int Vc(DrawableModel[] m) => m == null || m.Length == 0 ? 0 : m.Sum(z => z.Geometries.Sum(g => g.VerticesCount));
                    var dm = dr.DrawableModels; int hv = Vc(models), mv = Vc(dm?.Med), lv = Vc(dm?.Low);
                    if (hv > 250 && mv > 0) { models = dm.Med; if (mv > 2500 && lv > 0) models = dm.Low; } else if (hv > 2500 && lv > 0) models = dm.Low;
                    if (vegSeen.Add(nm)) Console.WriteLine($"plant {nm} {hv} {mv} {lv} -> {Vc(models)}");
                }
                foreach (var mdl in models)
                foreach (var g in mdl.Geometries)
                {
                    var vd = g.VertexData; var info = vd.Info;
                    string dif = "-", nrm = "-";
                    var pl = g.Shader?.ParametersList;
                    if (pl != null)
                        for (int i = 0; i < pl.Count; i++)
                        {
                            if (!(pl.Parameters[i].Data is TextureBase tb)) continue;
                            var pn = pl.Hashes[i].ToString().ToLowerInvariant();
                            var t = FindTex(tb, dr);
                            if (t == null) continue;
                            if (pn == "diffusesampler" && dif == "-") { dif = t.Name; SaveTex(t); }
                            else if (pn == "bumpsampler" && nrm == "-") { nrm = t.Name; SaveTex(t); }
                        }
                    if (dif == "-" && pl != null)  // terrain: first colour layer
                        for (int i = 0; i < pl.Count && dif == "-"; i++)
                        {
                            var pn = pl.Hashes[i].ToString().ToLowerInvariant();
                            if (pl.Parameters[i].Data is TextureBase tb && pn.Contains("texturesampler") && !pn.Contains("bump") && !pn.Contains("lookup"))
                            { var t = FindTex(tb, dr); if (t != null) { dif = t.Name; SaveTex(t); } }
                        }
                    var gb = new System.Text.StringBuilder(vd.VertexCount * 90); var X = new float[vd.VertexCount]; var Y = new float[vd.VertexCount];
                    gb.AppendLine($"g {g.Shader?.Name} {dif} {nrm} {g.Shader?.RenderBucket}");
                    if (pl != null && (g.Shader?.Name.ToString() ?? "").StartsWith("terrain"))
                    {
                        var ls = new System.Collections.Generic.List<string>();
                        for (int i = 0; i < pl.Count; i++)
                            if (pl.Parameters[i].Data is TextureBase tb) { var t = FindTex(tb, dr); if (t != null) { SaveTex(t); ls.Add(pl.Hashes[i].ToString() + "=" + t.Name); } }
                        gb.AppendLine("l " + string.Join(" ", ls));
                    }
                    for (int i = 0; i < vd.VertexCount; i++)
                    {
                        var p = vd.GetVector3(i, 0);
                        SharpDX.Vector3 n = SharpDX.Vector3.UnitZ;
                        var nt = info.GetComponentType(3);
                        if (nt == VertexComponentType.Float3) n = vd.GetVector3(i, 3);
                        else if (nt == VertexComponentType.RGBA8SNorm) { var qq = vd.GetRGBA8SNorm(i, 3); n = new SharpDX.Vector3(qq.X, qq.Y, qq.Z); }
                        else if (nt == VertexComponentType.Colour) { var c = vd.GetColour(i, 3); n = new SharpDX.Vector3(c.R / 127.5f - 1, c.G / 127.5f - 1, c.B / 127.5f - 1); }
                        float u = 0, w = 0;
                        var tt = info.GetComponentType(6);
                        if (tt == VertexComponentType.Float2) { var t = vd.GetVector2(i, 6); u = t.X; w = t.Y; }
                        else if (tt == VertexComponentType.Half2) { var t = vd.GetHalf2(i, 6); u = (float)t.X; w = (float)t.Y; }
                        // a stiff part hangs on a bone of the model (arm of a lamp post, lights of a signal): without it every part ends up at the foot
                        if (mdl.HasSkin == 0 && dr.Skeleton?.Bones?.Items is Bone[] bs && mdl.BoneIndex < bs.Length) { var bm = bs[mdl.BoneIndex].AbsTransform; p = SharpDX.Vector3.TransformCoordinate(p, bm); n = SharpDX.Vector3.TransformNormal(n, bm); if (i == 0 && !bm.IsIdentity) boned.Add(nm); }
                        var wp = SharpDX.Vector3.Transform(p * sc, rot) + pos;
                        var wn = SharpDX.Vector3.Transform(n, rot);
                        wp.Z += Lift(wp.Y); X[i] = wp.X; Y[i] = wp.Y;
                        gb.AppendLine(string.Format(inv, "v {0:F4} {1:F4} {2:F4} {3:F3} {4:F3} {5:F3} {6:F5} {7:F5} {8} {9}{10}", wp.X, wp.Y, wp.Z, wn.X, wn.Y, wn.Z, u, w, Col(vd, info, i, 4), Col(vd, info, i, 5), Uv1(vd, info, i, g)));
                    }
                    var ix = g.IndexBuffer.Indices;
                    for (int i = 0; i + 2 < ix.Length; i += 3) gb.AppendLine($"f {ix[i]} {ix[i + 1]} {ix[i + 2]}");
                    Put(head, gb, X, Y, ix, inside.Contains(en) ? "int:" + mapName : nm);
                    tv += vd.VertexCount;
                }
            }
            }
            sb.Close(); foreach (var w in tw.Values) w.Close();
            File.WriteAllLines(Path.Combine(a[3], "weight.txt"), weight.Select(z => $"{z.Key.Item1} {z.Key.Item2} {z.Key.Item3} {z.Value}")); File.WriteAllText(Path.Combine(a[3], "lights.txt"), lights.ToString());
            foreach (var kv in levels) Console.WriteLine($"level {kv.Key} {kv.Value}");
            File.WriteAllLines(Path.Combine(a[3], "boned.txt"), boned.OrderBy(z => z));
            Console.WriteLine("textures not found: " + string.Join(" ", lostT));
            Console.WriteLine($"entities {ents} missing {miss} verts {tv} textures {have.Count}");
            return 0;
        }
        if (a[0] == "world")
        {
            // cwx world <gta> <map.ymap> <outdir> [pathfilter]: every entity's high-LOD mesh in world space.
            // mesh.txt: "e name" / "g shader diffuse normal" / "v x y z nx ny nz u v" / "f a b c" (indices local to the g block)
            // textures: <outdir>/tex/<name>.bin + textures.txt (first dictionary that has it)
            var filt = a.Length > 4 ? a[4].ToLowerInvariant() : "_prologue";
            var inv = System.Globalization.CultureInfo.InvariantCulture;
            var ym = all.First(x => x.NameLower == a[2].ToLowerInvariant());
            var ymap = RpfFile.GetFile<YmapFile>(ym);
            var byName = new System.Collections.Generic.Dictionary<string, RpfFileEntry>();
            foreach (var x in all) if (!byName.ContainsKey(x.NameLower)) byName[x.NameLower] = x;
            var ytds = all.Where(x => x.NameLower.EndsWith(".ytd") && x.Path.ToLowerInvariant().Contains(filt)).ToList();
            var texDir = Path.Combine(a[3], "tex"); Directory.CreateDirectory(texDir);
            var have = new System.Collections.Generic.HashSet<string>();
            var dictCache = new System.Collections.Generic.List<TextureDictionary>();
            foreach (var y in ytds) { try { var f = RpfFile.GetFile<YtdFile>(y); if (f?.TextureDict != null) dictCache.Add(f.TextureDict); } catch { } }
            Console.WriteLine($"ytds {dictCache.Count}");
            Texture FindTex(TextureBase tb, DrawableBase dr)
            {
                if (tb is Texture t0 && t0.Data?.FullData != null) return t0;
                var h = JenkHash.GenHash((tb.Name ?? "").ToLowerInvariant());
                var em = dr.ShaderGroup?.TextureDictionary?.Lookup(h); if (em?.Data?.FullData != null) return em;
                foreach (var d in dictCache) { var t = d.Lookup(h); if (t?.Data?.FullData != null) return t; }
                return null;
            }
            void SaveTex(Texture t)
            {
                if (t == null || !have.Add(t.Name)) return;
                File.WriteAllBytes(Path.Combine(texDir, t.Name + ".bin"), t.Data.FullData);
                File.AppendAllText(Path.Combine(texDir, "textures.txt"), $"{t.Name} {t.Width} {t.Height} {t.Levels} {(int)t.G9_Format} {t.Format} {t.Stride} {t.Data.FullData.Length}\n");
            }
            var sb = new System.Text.StringBuilder(); int ents = 0, miss = 0; long tv = 0;
            foreach (var en in ymap.AllEntities ?? new YmapEntityDef[0])
            {
                var nm = en.CEntityDef.archetypeName.ToString().ToLowerInvariant();
                if (en.CEntityDef.lodLevel != rage__eLodType.LODTYPES_DEPTH_HD && en.CEntityDef.lodLevel != rage__eLodType.LODTYPES_DEPTH_ORPHANHD) continue;
                DrawableBase dr = null;
                try {
                    if (byName.TryGetValue(nm + ".ydr", out var ye)) dr = RpfFile.GetFile<YdrFile>(ye)?.Drawable;
                    else if (byName.TryGetValue(nm + ".yft", out var fe)) dr = RpfFile.GetFile<YftFile>(fe)?.Fragment?.Drawable;
                } catch { }
                if (dr == null) { miss++; Console.WriteLine("missing " + nm); continue; }
                ents++;
                var pos = en.CEntityDef.position; var q = en.CEntityDef.rotation;
                var rot = new SharpDX.Quaternion(q.X, q.Y, q.Z, q.W); rot.Invert();  // ymap stores the inverse
                var sc = new SharpDX.Vector3(en.CEntityDef.scaleXY, en.CEntityDef.scaleXY, en.CEntityDef.scaleZ);
                sb.AppendLine("e " + nm);
                var models = dr.DrawableModels?.High ?? dr.AllModels;
                foreach (var mdl in models)
                foreach (var g in mdl.Geometries)
                {
                    var vd = g.VertexData; var info = vd.Info;
                    string dif = "-", nrm = "-";
                    var pl = g.Shader?.ParametersList;
                    if (pl != null)
                        for (int i = 0; i < pl.Count; i++)
                        {
                            if (!(pl.Parameters[i].Data is TextureBase tb)) continue;
                            var pn = pl.Hashes[i].ToString().ToLowerInvariant();
                            var t = FindTex(tb, dr);
                            if (t == null) continue;
                            if (pn == "diffusesampler" && dif == "-") { dif = t.Name; SaveTex(t); }
                            else if (pn == "bumpsampler" && nrm == "-") { nrm = t.Name; SaveTex(t); }
                        }
                    if (dif == "-" && pl != null)  // terrain: first colour layer
                        for (int i = 0; i < pl.Count && dif == "-"; i++)
                        {
                            var pn = pl.Hashes[i].ToString().ToLowerInvariant();
                            if (pl.Parameters[i].Data is TextureBase tb && pn.Contains("texturesampler") && !pn.Contains("bump") && !pn.Contains("lookup"))
                            { var t = FindTex(tb, dr); if (t != null) { dif = t.Name; SaveTex(t); } }
                        }
                    sb.AppendLine($"g {g.Shader?.Name} {dif} {nrm}");
                    for (int i = 0; i < vd.VertexCount; i++)
                    {
                        var p = vd.GetVector3(i, 0);
                        SharpDX.Vector3 n = SharpDX.Vector3.UnitZ;
                        var nt = info.GetComponentType(3);
                        if (nt == VertexComponentType.Float3) n = vd.GetVector3(i, 3);
                        else if (nt == VertexComponentType.RGBA8SNorm) { var qq = vd.GetRGBA8SNorm(i, 3); n = new SharpDX.Vector3(qq.X, qq.Y, qq.Z); }
                        else if (nt == VertexComponentType.Colour) { var c = vd.GetColour(i, 3); n = new SharpDX.Vector3(c.R / 127.5f - 1, c.G / 127.5f - 1, c.B / 127.5f - 1); }
                        float u = 0, w = 0;
                        var tt = info.GetComponentType(6);
                        if (tt == VertexComponentType.Float2) { var t = vd.GetVector2(i, 6); u = t.X; w = t.Y; }
                        else if (tt == VertexComponentType.Half2) { var t = vd.GetHalf2(i, 6); u = (float)t.X; w = (float)t.Y; }
                        var wp = SharpDX.Vector3.Transform(p * sc, rot) + pos;
                        var wn = SharpDX.Vector3.Transform(n, rot);
                        sb.AppendLine(string.Format(inv, "v {0:F4} {1:F4} {2:F4} {3:F3} {4:F3} {5:F3} {6:F5} {7:F5}", wp.X, wp.Y, wp.Z, wn.X, wn.Y, wn.Z, u, w));
                    }
                    var ix = g.IndexBuffer.Indices;
                    for (int i = 0; i + 2 < ix.Length; i += 3) sb.AppendLine($"f {ix[i]} {ix[i + 1]} {ix[i + 2]}");
                    tv += vd.VertexCount;
                }
            }
            File.WriteAllText(Path.Combine(a[3], "mesh.txt"), sb.ToString());
            Console.WriteLine($"entities {ents} missing {miss} verts {tv} textures {have.Count}");
            return 0;
        }
        // cwx nodes <gta> <out.txt> <x0> <y0> <x1> <y1>: road nodes (GTA V .ynd) in a box: n area id x y z flags0-4 speed / l area id area2 id2 fwd back flags
        if (a[0] == "paths")
        {   // cwx paths <gta> <out.txt> <x0> <y0> <x1> <y1>: GTA V's navigation mesh: "p flags0 flags1 x y z x y z ..." per polygon (flags0: 4 pavement, 64 steep, 128 water; flags1: 64 inside, 1024 road, 4096 rails)
            float F(int i) => float.Parse(a[i], System.Globalization.CultureInfo.InvariantCulture); var last = new System.Collections.Generic.Dictionary<string, RpfFileEntry>();
            foreach (var x in all.Where(x => x.NameLower.EndsWith(".ynv"))) last[x.NameLower] = x;
            using var w = new StreamWriter(a[2]); int n = 0, bad = 0;
            foreach (var x in last.Values)
            {
                YnvFile y = null; try { y = RpfFile.GetFile<YnvFile>(x); } catch { } if (y?.Polys == null) { bad++; continue; }
                foreach (var q in y.Polys)
                {
                    var v = q.Vertices; if (v == null || v.Length < 3 || v[0].X < F(3) || v[0].Y < F(4) || v[0].X > F(5) || v[0].Y > F(6)) continue;
                    n++; w.WriteLine($"p {q._RawData.PolyFlags0} {q._RawData.PolyFlags1} " + string.Join(" ", v.Select(z => FormattableString.Invariant($"{z.X:F2} {z.Y:F2} {z.Z:F2}"))));
                }
            }
            Console.WriteLine($"{n} polygons, {bad} files unread of {last.Count}"); return 0;
        }
        if (a[0] == "nodes")
        {
            float F(int i) => float.Parse(a[i], System.Globalization.CultureInfo.InvariantCulture);
            var w = new StreamWriter(a[2]); int n = 0; var seen = new System.Collections.Generic.HashSet<string>();
            foreach (var x in all.Where(x => x.NameLower.EndsWith(".ynd")).OrderByDescending(x => x.Path.Length))
            {
                YndFile y = null; try { y = RpfFile.GetFile<YndFile>(x); } catch { }
                foreach (var d in y?.Nodes ?? new YndNode[0])
                {
                    if (d.Position.X < F(3) || d.Position.X > F(5) || d.Position.Y < F(4) || d.Position.Y > F(6) || !seen.Add(d.AreaID + "_" + d.NodeID)) continue;
                    n++; w.WriteLine(FormattableString.Invariant($"n {d.AreaID} {d.NodeID} {d.Position.X} {d.Position.Y} {d.Position.Z} {d.Flags0.Value} {d.Flags1.Value} {d.Flags2.Value} {d.Flags3.Value} {d.Flags4.Value} {x.Path}"));
                    for (int k = 0; k < d.LinkCount; k++) { var l = y.NodeDictionary.Links[d.LinkID + k]; w.WriteLine(FormattableString.Invariant($"l {d.AreaID} {d.NodeID} {l.AreaID} {l.NodeID} {l.Flags0.Value} {l.Flags1.Value} {l.Flags2.Value}")); }
                }
            }
            w.Close(); Console.WriteLine($"{n} nodes"); return 0;
        }
        if (a[0] == "tex")
        {
            // cwx tex <gta> <model.ydr|yft> <outdir>: textures used by the high LOD shaders.
            // Writes <name>.bin (FullData as stored, mip 0 first) and lists "param name w h levels g9fmt fmt stride bytes".
            var e = all.First(x => x.NameLower == a[2].ToLowerInvariant());
            DrawableBase dr = e.NameLower.EndsWith(".yft") ? (DrawableBase)RpfFile.GetFile<YftFile>(e).Fragment.Drawable : RpfFile.GetFile<YdrFile>(e).Drawable;
            var stem = Path.GetFileNameWithoutExtension(e.NameLower);
            var dicts = new System.Collections.Generic.List<TextureDictionary>();
            if (dr.ShaderGroup?.TextureDictionary != null) dicts.Add(dr.ShaderGroup.TextureDictionary);
            foreach (var y in all.Where(x => x.NameLower.EndsWith(".ytd") && x.NameLower.StartsWith(stem)))
            {
                var ytd = RpfFile.GetFile<YtdFile>(y);
                Console.WriteLine("ytd " + y.Path);
                if (ytd?.TextureDict != null) dicts.Add(ytd.TextureDict);
            }
            Directory.CreateDirectory(a[3]);
            var done = new System.Collections.Generic.HashSet<string>();
            var models = dr.DrawableModels?.High ?? dr.AllModels;
            foreach (var mdl in models)
            foreach (var g in mdl.Geometries)
            {
                var pl = g.Shader?.ParametersList;
                if (pl == null) continue;
                for (int i = 0; i < pl.Count; i++)
                {
                    if (!(pl.Parameters[i].Data is TextureBase tb)) continue;
                    var nm = tb.Name ?? "";
                    Texture t = tb as Texture;
                    if (t?.Data?.FullData == null)
                        foreach (var dct in dicts) { t = dct.Lookup(JenkHash.GenHash(nm.ToLowerInvariant())); if (t?.Data?.FullData != null) break; }
                    var have = t?.Data?.FullData != null;
                    Console.WriteLine($"shader {g.Shader.Name} param {pl.Hashes[i]} tex {nm} {(have ? $"{t.Width}x{t.Height} levels {t.Levels} g9 {(int)t.G9_Format} fmt {t.Format} stride {t.Stride} bytes {t.Data.FullData.Length}" : "MISSING")}");
                    if (have && done.Add(nm))
                    {
                        File.WriteAllBytes(Path.Combine(a[3], nm + ".bin"), t.Data.FullData);
                        File.AppendAllText(Path.Combine(a[3], "textures.txt"), $"{nm} {t.Width} {t.Height} {t.Levels} {(int)t.G9_Format} {t.Format} {t.Stride} {t.Data.FullData.Length}\n");
                    }
                }
            }
            return 0;
        }
        if (a[0] == "mesh")
        {
            var e = all.First(x => x.NameLower == a[2].ToLowerInvariant());
            Console.WriteLine("found " + e.Path);
            DrawableBase dr = e.NameLower.EndsWith(".yft") ? (DrawableBase)RpfFile.GetFile<YftFile>(e).Fragment.Drawable : RpfFile.GetFile<YdrFile>(e).Drawable;
            var models = dr.DrawableModels?.High ?? dr.AllModels;
            var sb = new System.Text.StringBuilder();
            int baseV = 0, tris = 0;
            var inv = System.Globalization.CultureInfo.InvariantCulture;
            foreach (var mdl in models)
            foreach (var g in mdl.Geometries)
            {
                var vd = g.VertexData; var info = vd.Info;
                Console.WriteLine($"  geom verts {vd.VertexCount} stride {info.Stride} flags {info.Flags:X} types {info.Types:X} shader {g.Shader?.Name}");
                string texs = "";
                var gpl = g.Shader?.ParametersList;
                if (gpl != null)
                    for (int i = 0; i < gpl.Count; i++)
                        if (gpl.Parameters[i].Data is TextureBase gtb) texs += $" {gpl.Hashes[i]}={gtb.Name}";
                sb.AppendLine($"g {g.Shader?.Name}{texs}");
                Console.WriteLine($"    textures:{texs}");
                for (int i = 0; i < vd.VertexCount; i++)
                {
                    var p = vd.GetVector3(i, 0);
                    SharpDX.Vector3 n = SharpDX.Vector3.UnitZ;
                    var nt = info.GetComponentType(3);
                    if (nt == VertexComponentType.Float3) n = vd.GetVector3(i, 3);
                    else if (nt == VertexComponentType.RGBA8SNorm) { var q = vd.GetRGBA8SNorm(i, 3); n = new SharpDX.Vector3(q.X, q.Y, q.Z); }
                    else if (nt == VertexComponentType.Colour) { var c = vd.GetColour(i, 3); n = new SharpDX.Vector3(c.R / 127.5f - 1, c.G / 127.5f - 1, c.B / 127.5f - 1); }
                    float u = 0, w = 0;
                    var tt = info.GetComponentType(6);
                    if (tt == VertexComponentType.Float2) { var t = vd.GetVector2(i, 6); u = t.X; w = t.Y; }
                    else if (tt == VertexComponentType.Half2) { var t = vd.GetHalf2(i, 6); u = (float)t.X; w = (float)t.Y; }
                    sb.AppendLine(string.Format(inv, "v {0} {1} {2} {3} {4} {5} {6} {7}", p.X, p.Y, p.Z, n.X, n.Y, n.Z, u, w));
                }
                var ix = g.IndexBuffer.Indices;
                for (int i = 0; i + 2 < ix.Length; i += 3) { sb.AppendLine($"f {ix[i] + baseV} {ix[i + 1] + baseV} {ix[i + 2] + baseV}"); tris++; }
                baseV += vd.VertexCount;
            }
            File.WriteAllText(a[3], sb.ToString());
            Console.WriteLine($"wrote {a[3]}: {baseV} verts {tris} tris");
            return 0;
        }
        return 1;
    }
}
