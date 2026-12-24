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
        if (a[0] == "hitex")
        {   // hitex <game> <list: name width height> <outdir>: the largest copy of each texture in every .ytd (also the "+hi" ones the game loads close by)
            var known = new System.Collections.Generic.Dictionary<string, int>();
            foreach (var l in File.ReadAllLines(a[2])) { var p = l.Split(' '); if (p.Length > 2) known[p[0].ToLowerInvariant()] = int.Parse(p[1]) * int.Parse(p[2]); }
            Directory.CreateDirectory(a[3]); var best = new System.Collections.Generic.Dictionary<string, string>(); int hi = 0, bad = 0;
            var ys = all.Where(x => x.NameLower.EndsWith(".ytd") && x.NameLower.Contains("+hi")).ToList(); Console.WriteLine($"hi dictionaries {ys.Count} of {all.Count(x => x.NameLower.EndsWith(".ytd"))}");
            foreach (var y in ys)
            {
                try
                {
                    var d = RpfFile.GetFile<YtdFile>(y)?.TextureDict; if (d?.Textures?.data_items == null) { bad++; continue; }
                    foreach (var t in d.Textures.data_items)
                    {
                        hi++; var n = (t.Name ?? "").ToLowerInvariant(); if (!known.TryGetValue(n, out var px) || t.Width * t.Height <= px || t.Data?.FullData == null) continue;
                        known[n] = t.Width * t.Height; File.WriteAllBytes(Path.Combine(a[3], n + ".bin"), t.Data.FullData);
                        best[n] = $"{n} {t.Width} {t.Height} {t.Levels} {(int)t.G9_Format} {t.Format} {t.Stride} {t.Data.FullData.Length} {y.Path}";
                    }
                }
                catch { bad++; }
            }
            File.WriteAllLines(Path.Combine(a[3], "textures.txt"), best.Values); Console.WriteLine($"textures in them {hi}, larger than ours {best.Count}, unread {bad}"); return 0;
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
        {   // cwx raw <gta> <path-ending> <out>: one file as it is; the last archive that has it wins
            var e = all.Last(x => x.Path.ToLowerInvariant().Replace('/', '\\').EndsWith(a[2].ToLowerInvariant().Replace('/', '\\'))); File.WriteAllBytes(a[3], e.File.ExtractFile(e)); Console.WriteLine(e.Path); return 0;
        }
        if (a[0] == "bounds")
        {
            // cwx bounds <gta> <x0,y0,x1,y1> <out.bin>: GTA V's own static collision (.ybn, world space) in a box. Per triangle 48 bytes: 9 floats, u32 file number, u32 composite flags, u16 material flags (1 = stairs), u8 surface, u8 kind (0 mesh, 1 box, 2 capsule / cylinder). File names: <out.bin>.txt
            var inv = System.Globalization.CultureInfo.InvariantCulture; var q = a[2].Split(',').Select(z => float.Parse(z, inv)).ToArray(); var last = new System.Collections.Generic.Dictionary<string, RpfFileEntry>();
            foreach (var x in all.Where(x => x.NameLower.EndsWith(".ybn")))
            {   // the newest copy, unless a patch emptied it (dt1_03_0.ybn: 565 KB, 8 KB in patchday2ng): then the one before
                if (last.TryGetValue(x.NameLower, out var o) && o.FileSize > 12000 && x.FileSize * 3 < o.FileSize) { Console.WriteLine($"emptied {x.Path} {x.FileSize}, taken {o.Path} {o.FileSize}"); continue; }
                last[x.NameLower] = x;
            }
            using var w = new BinaryWriter(new BufferedStream(File.Create(a[3]), 1 << 20)); var names = new System.Collections.Generic.List<string>(); long bad = 0; var bo = new BoundsOut { w = w, q = q };
            foreach (var x in last.Values)
            {
                YbnFile y = null; try { y = RpfFile.GetFile<YbnFile>(x); } catch { } if (y?.Bounds == null) { bad++; continue; }
                var rb = y.Bounds; if (rb.BoxMax.X < q[0] || rb.BoxMin.X > q[2] || rb.BoxMax.Y < q[1] || rb.BoxMin.Y > q[3]) continue;
                bo.file = (uint)names.Count; long n0 = bo.n;
                bo.Go(rb, SharpDX.Matrix.Identity, 0); names.Add($"{x.NameLower} {bo.n - n0} {x.Path}");
            }
            File.WriteAllLines(a[3] + ".txt", names); Console.WriteLine($"{names.Count} files, {bo.n} triangles, {bad} unreadable of {last.Count}"); return 0;
        }
        if (a[0] == "propbounds")
        {
            // cwx propbounds <gta> <@maps.txt> <x0,y0,x1,y1> <out.bin>: the collision that comes inside models (props, trees, fragments) and of interiors, at every place of the maps. Records as in "bounds"; file number = model
            var inv = System.Globalization.CultureInfo.InvariantCulture; var q = a[3].Split(',').Select(z => float.Parse(z, inv)).ToArray(); using var w = new BinaryWriter(new BufferedStream(File.Create(a[4]), 1 << 20)); var bo = new BoundsOut { w = w, q = q };
            var by = new System.Collections.Generic.Dictionary<string, System.Collections.Generic.Dictionary<uint, RpfFileEntry>>(); foreach (var e in new[] { ".ydr", ".yft", ".ydd", ".ybn", ".ymap" }) by[e] = new System.Collections.Generic.Dictionary<uint, RpfFileEntry>();
            foreach (var x in all) if (by.TryGetValue(Path.GetExtension(x.NameLower), out var d0)) d0[JenkHash.GenHash(Path.GetFileNameWithoutExtension(x.NameLower))] = x;
            var arch = new System.Collections.Generic.Dictionary<uint, Archetype>(); foreach (var x in all.Where(x => x.NameLower.EndsWith(".ytyp"))) try { foreach (var ar in RpfFile.GetFile<YtypFile>(x)?.AllArchetypes ?? new Archetype[0]) arch[ar.Hash] = ar; } catch { }
            var cache = new System.Collections.Generic.Dictionary<uint, Bounds[]>(); var names = new System.Collections.Generic.List<string>(); var num = new System.Collections.Generic.Dictionary<uint, uint>(); var count = new System.Collections.Generic.Dictionary<uint, int>(); int places = 0;
            Bounds[] Of(uint h)
            {
                if (cache.TryGetValue(h, out var r)) return r; var o = new System.Collections.Generic.List<Bounds>(); arch.TryGetValue(h, out var ar);
                try
                {
                    if (ar is MloArchetype) { foreach (var pre in new[] { "", "hi@" }) if (by[".ybn"].TryGetValue(JenkHash.GenHash(pre + ar.Name.ToLowerInvariant()), out var ye)) { var yb = RpfFile.GetFile<YbnFile>(ye); if (yb?.Bounds != null) o.Add(yb.Bounds); } }
                    else if (by[".yft"].TryGetValue(h, out var fe)) { var b = RpfFile.GetFile<YftFile>(fe)?.Fragment?.PhysicsLODGroup?.PhysicsLOD1?.Bound; if (b != null) o.Add(b); }
                    else if (by[".ydr"].TryGetValue(h, out var de)) { var b = RpfFile.GetFile<YdrFile>(de)?.Drawable?.Bound; if (b != null) o.Add(b); }
                    else if (ar != null && ar.DrawableDict != 0 && by[".ydd"].TryGetValue(ar.DrawableDict, out var dd)) { Drawable dw = null; RpfFile.GetFile<YddFile>(dd)?.Dict?.TryGetValue(h, out dw); if (dw?.Bound != null) o.Add(dw.Bound); }
                }
                catch (Exception ex) { Console.WriteLine($"{ar?.Name}: {ex.Message}"); }
                return cache[h] = o.ToArray();
            }
            void Put(CEntityDef d, SharpDX.Matrix up, int deep)
            {
                uint h = d.archetypeName; var qq = new SharpDX.Quaternion(d.rotation.X, d.rotation.Y, d.rotation.Z, d.rotation.W); if (deep == 0) { arch.TryGetValue(h, out var a0); if (!(a0 is MloArchetype)) qq.Invert(); } else qq.Invert();
                var tm = SharpDX.Matrix.Scaling(d.scaleXY, d.scaleXY, d.scaleZ) * SharpDX.Matrix.RotationQuaternion(qq) * SharpDX.Matrix.Translation(d.position) * up; var bs = Of(h); arch.TryGetValue(h, out var ar);
                if (bs.Length > 0) { if (!num.TryGetValue(h, out var no)) { num[h] = no = (uint)names.Count; names.Add(ar?.Name ?? h.ToString()); } bo.file = no; places++; count[h] = (count.TryGetValue(h, out var c1) ? c1 : 0) + 1; foreach (var b in bs) bo.Go(b, tm, 0); }
                if (deep == 0 && ar is MloArchetype m1) foreach (var c in m1.entities ?? new MCEntityDef[0]) Put(c._Data, tm, 1);
            }
            foreach (var mn in File.ReadAllLines(a[2].Substring(1)).Select(z => z.Trim().ToLowerInvariant()).Where(z => z != "").Distinct())
            {
                if (!by[".ymap"].TryGetValue(JenkHash.GenHash(Path.GetFileNameWithoutExtension(mn)), out var me)) continue; YmapFile ym = null; try { ym = RpfFile.GetFile<YmapFile>(me); } catch { continue; }
                foreach (var en in ym?.AllEntities ?? new YmapEntityDef[0]) { var d = en.CEntityDef; if (d.lodLevel != rage__eLodType.LODTYPES_DEPTH_HD && d.lodLevel != rage__eLodType.LODTYPES_DEPTH_ORPHANHD) continue; Put(d, SharpDX.Matrix.Identity, 0); }
            }
            File.WriteAllLines(a[4] + ".txt", names.Select(z => $"{z} {(count.TryGetValue(JenkHash.GenHash(z.ToLowerInvariant()), out var c2) ? c2 : 0)}")); Console.WriteLine($"{names.Count} models, {places} places, {bo.n} triangles"); return 0;
        }
        if (a[0] == "ladders")
        {
            // cwx ladders <gta> <@maps.txt> <out.txt>: every ladder extension (of an archetype or of one placement) in world space: model, bottom, top, normal, material, template, can get off at top / bottom
            var inv = System.Globalization.CultureInfo.InvariantCulture; var arch = new System.Collections.Generic.Dictionary<uint, Archetype>(); var sb = new System.Text.StringBuilder();
            foreach (var x in all.Where(x => x.NameLower.EndsWith(".ytyp"))) try { foreach (var ar in RpfFile.GetFile<YtypFile>(x)?.AllArchetypes ?? new Archetype[0]) arch[ar.Hash] = ar; } catch { }
            var byN = new System.Collections.Generic.Dictionary<string, RpfFileEntry>(); foreach (var x in all.Where(x => x.NameLower.EndsWith(".ymap"))) byN[x.NameLower] = x;
            foreach (var mn in File.ReadAllLines(a[2].Substring(1)).Select(z => z.Trim()).Where(z => z != "").Distinct())
            {
                if (!byN.TryGetValue(mn, out var me)) continue; YmapFile ym = null; try { ym = RpfFile.GetFile<YmapFile>(me); } catch { continue; }
                foreach (var en in ym?.AllEntities ?? new YmapEntityDef[0])
                {
                    var q = en.CEntityDef.rotation; var rot = new SharpDX.Quaternion(q.X, q.Y, q.Z, q.W); rot.Invert(); var pos = en.CEntityDef.position; arch.TryGetValue(en.CEntityDef.archetypeName, out var ar);
                    foreach (var w in (ar?.Extensions ?? new MetaWrapper[0]).Concat(en.Extensions ?? new MetaWrapper[0]))
                        if (w is MCExtensionDefLadder l)
                        {
                            SharpDX.Vector3 W(SharpDX.Vector3 v) => SharpDX.Vector3.Transform(v, rot) + pos; var d = l._Data; var b = W(d.bottom); var t = W(d.top); // offsetPosition is the same as top, not something to add
                            var n = SharpDX.Vector3.Transform(d.normal, rot);
                            sb.AppendLine(string.Format(inv, "{0} {1:F3} {2:F3} {3:F3} {4:F3} {5:F3} {6:F3} {7:F4} {8:F4} {9:F4} {10} {11} {12} {13} {14}", en.CEntityDef.archetypeName, b.X, b.Y, b.Z, t.X, t.Y, t.Z, n.X, n.Y, n.Z, d.materialType, d.template, d.canGetOffAtTop, d.canGetOffAtBottom, mn));
                        }
                }
            }
            File.WriteAllText(a[3], sb.ToString()); Console.WriteLine("ladders " + sb.ToString().Count(c => c == '\n')); return 0;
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
            int ents = 0, miss = 0; long tv = 0; bool wantLod = a[5] == "lod";
            var levels = new System.Collections.Generic.Dictionary<string, int>();
            var sb = new StreamWriter(Path.Combine(a[3], "mesh.txt"));
            // CWX_PROPS=<regex>: only these models, each once in its own space (props.txt: where they stand; "b" = bone of a vertex, "k"/"c"/"j" lines: bones, parts and groups of GTA V's physics)
            var wantP = Environment.GetEnvironmentVariable("CWX_PROPS"); var rxP = wantP == null ? null : new System.Text.RegularExpressions.Regex(wantP); var doneP = new System.Collections.Generic.HashSet<string>(); var places = new System.Text.StringBuilder();
            foreach (var mapName in (a[2].StartsWith("@") ? string.Join(",", File.ReadAllLines(a[2].Substring(1)).Select(z => z.Trim()).Where(z => z != "").Distinct()) : a[2]).Split(','))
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
                if (inside.Contains(en) ? wantLod : wantLod ? en.CEntityDef.lodLevel != rage__eLodType.LODTYPES_DEPTH_LOD : !isHd) continue;
                if (rxP != null)
                {
                    if (!rxP.IsMatch(nm)) continue;
                    var pp = inside.Contains(en) ? en.Position : en.CEntityDef.position; var pr = en.CEntityDef.rotation; var pq = new SharpDX.Quaternion(pr.X, pr.Y, pr.Z, pr.W); pq.Invert(); if (inside.Contains(en)) pq = en.Orientation;
                    places.AppendLine(string.Format(inv, "{0} {1:F4} {2:F4} {3:F4} {4:F6} {5:F6} {6:F6} {7:F6} {8:F4} {9:F4} {10} {11} {12}", nm, pp.X, pp.Y, pp.Z, pq.X, pq.Y, pq.Z, pq.W, en.CEntityDef.scaleXY, en.CEntityDef.scaleZ, en.CEntityDef.flags, inside.Contains(en) ? "int" : "out", mapName));
                    if (!doneP.Add(nm)) continue;
                }
                curModel = blown ? JenkHash.GenHash(nm) : (uint)en.CEntityDef.archetypeName; LightAttributes[] la = null;
                DrawableBase dr = null; FragType frag = null;
                try {
                    if (byName.TryGetValue(nm + ".ydr", out var ye)) { var dd = RpfFile.GetFile<YdrFile>(ye)?.Drawable; dr = dd; la = dd?.LightAttributes?.data_items; }
                    else if (byName.TryGetValue(nm + ".yft", out var fe)) { var fr = RpfFile.GetFile<YftFile>(fe)?.Fragment; frag = fr; dr = fr?.Drawable; la = fr?.LightAttributes?.data_items; }
                    else if (dddOf.TryGetValue(curModel, out var dh) && dh != 0 && yddBy.TryGetValue(dh, out var de)) { var dy = RpfFile.GetFile<YddFile>(de); if (dy?.Dict != null && dy.Dict.TryGetValue(curModel, out var d1)) dr = d1; }
                } catch { }
                if (dr == null) { miss++; Console.WriteLine("missing " + nm); continue; }
                ents++;
                var pos = en.CEntityDef.position; var q = en.CEntityDef.rotation;
                var rot = new SharpDX.Quaternion(q.X, q.Y, q.Z, q.W); rot.Invert();  // ymap stores the inverse
                if (inside.Contains(en)) { pos = en.Position; rot = en.Orientation; }
                if (rxP != null) { pos = SharpDX.Vector3.Zero; rot = SharpDX.Quaternion.Identity; }
                var sc = new SharpDX.Vector3(en.CEntityDef.scaleXY, en.CEntityDef.scaleXY, en.CEntityDef.scaleZ);
                if (rxP != null) sc = SharpDX.Vector3.One;
                foreach (var L in la ?? new LightAttributes[0])
                {
                    var l0 = L.Position; var d0 = L.Direction;  // both belong to a bone of the model (cemetery lamp: the bone is at the top of the pole)
                    if (dr.Skeleton?.BonesMap != null && dr.Skeleton.BonesMap.TryGetValue(L.BoneId, out var bone)) { l0 = SharpDX.Vector3.TransformCoordinate(l0, bone.AbsTransform); d0 = SharpDX.Vector3.TransformNormal(d0, bone.AbsTransform); }
                    var lp = SharpDX.Vector3.Transform(l0 * sc, rot) + pos; var ld = SharpDX.Vector3.Transform(d0, rot);
                    lights.AppendLine(string.Format(inv, "{0} {1:F2} {2:F2} {3:F2} {4:F3} {5:F3} {6:F3} {7} {8} {9} {10:F2} {11:F2} {12:F1} {13} {14:F1} {15:F1} {16} {17} {18}", nm, lp.X, lp.Y, lp.Z, ld.X, ld.Y, ld.Z, L.ColorR, L.ColorG, L.ColorB, L.Intensity, L.Falloff, L.FalloffExponent, L.Type, L.ConeInnerAngle, L.ConeOuterAngle, L.Flags, L.TimeFlags, L.Flashiness));
                }
                sb.WriteLine("e " + nm + (inside.Contains(en) ? " int" : "") + " " + mapName);
                if (Environment.GetEnvironmentVariable("CWX_LIGHTS") == "1") continue;  // lamps only
                if (rxP != null)
                {
                    foreach (var bo in dr.Skeleton?.Bones?.Items ?? new Bone[0]) { var bt = bo.AbsTransform.TranslationVector; sb.WriteLine(string.Format(inv, "k {0} {1} {2} {3} {4:F4} {5:F4} {6:F4}", bo.Index, bo.ParentIndex, bo.Tag, bo.Name, bt.X, bt.Y, bt.Z)); }
                    void Bnd(string head, Bounds bn, SharpDX.Matrix tm) { if (bn is BoundComposite bc2) { var nn = 0; foreach (var cb in bc2.Children?.data_items ?? new Bounds[0]) { if (cb != null) Bnd(head + " " + nn, cb, cb.Transform); nn++; } return; }
                        if (bn != null) sb.WriteLine(string.Format(inv, "{0} {1} mat {2} box {3:F4} {4:F4} {5:F4} {6:F4} {7:F4} {8:F4} at {9:F4} {10:F4} {11:F4} axes {12:F4} {13:F4} {14:F4} {15:F4} {16:F4} {17:F4} {18:F4} {19:F4} {20:F4}", head, bn.Type, bn.MaterialIndex, bn.BoxMin.X, bn.BoxMin.Y, bn.BoxMin.Z, bn.BoxMax.X, bn.BoxMax.Y, bn.BoxMax.Z, tm.M41, tm.M42, tm.M43, tm.M11, tm.M12, tm.M13, tm.M21, tm.M22, tm.M23, tm.M31, tm.M32, tm.M33)); }
                    var l1 = frag?.PhysicsLODGroup?.PhysicsLOD1;
                    if (l1 != null)
                    {
                        foreach (var gr in l1.Groups?.data_items ?? new FragPhysTypeGroup[0]) sb.WriteLine($"j {gr?.Name} parent {gr?.ParentIndex} first {gr?.ChildIndex} count {gr?.ChildCount}");
                        foreach (var ch in l1.Children?.data_items ?? new FragPhysTypeChild[0]) sb.WriteLine(string.Format(inv, "c {0} {1} {2:F3}", ch.GroupIndex, ch.BoneTag, ch.PristineMass));
                        try { Bnd("h", l1.Bound, SharpDX.Matrix.Identity); } catch (Exception ex) { sb.WriteLine("h? " + ex.Message); }
                    }
                    else if (dr is Drawable d9 && d9.Bound != null) try { Bnd("h", d9.Bound, SharpDX.Matrix.Identity); } catch (Exception ex) { sb.WriteLine("h? " + ex.Message); }
                }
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
                    sb.WriteLine($"g {g.Shader?.Name} {dif} {nrm} {g.Shader?.RenderBucket}");
                    if (pl != null && (g.Shader?.Name.ToString() ?? "").StartsWith("terrain"))
                    {
                        var ls = new System.Collections.Generic.List<string>();
                        for (int i = 0; i < pl.Count; i++)
                            if (pl.Parameters[i].Data is TextureBase tb) { var t = FindTex(tb, dr); if (t != null) { SaveTex(t); ls.Add(pl.Hashes[i].ToString() + "=" + t.Name); } }
                        sb.WriteLine("l " + string.Join(" ", ls));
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
                        int bone = -1;
                        if (rxP != null)
                        {
                            var bs = dr.Skeleton?.Bones?.Items;
                            if (mdl.HasSkin != 0) { if (info.GetComponentType(2) == VertexComponentType.Colour || info.GetComponentType(2) == VertexComponentType.UByte4) { var bi = vd.GetColour(i, 2); var bw = vd.GetColour(i, 1); var ws = new[] { bw.R, bw.G, bw.B, bw.A }; var bs4 = new[] { bi.R, bi.G, bi.B, bi.A }; bone = bs4[Array.IndexOf(ws, ws.Max())]; if (g.BoneIds != null && bone < g.BoneIds.Length) bone = g.BoneIds[bone]; } }
                            else if (bs != null && mdl.BoneIndex < bs.Length) { bone = mdl.BoneIndex; p = SharpDX.Vector3.TransformCoordinate(p, bs[bone].AbsTransform); n = SharpDX.Vector3.TransformNormal(n, bs[bone].AbsTransform); }
                        }
                        var wp = SharpDX.Vector3.Transform(p * sc, rot) + pos;
                        var wn = SharpDX.Vector3.Transform(n, rot);
                        sb.WriteLine(string.Format(inv, "v {0:F4} {1:F4} {2:F4} {3:F3} {4:F3} {5:F3} {6:F5} {7:F5} {8} {9}{10}", wp.X, wp.Y, wp.Z, wn.X, wn.Y, wn.Z, u, w, Col(vd, info, i, 4), Col(vd, info, i, 5), Uv1(vd, info, i, g) + (rxP != null ? " b" + bone : "")));
                    }
                    var ix = g.IndexBuffer.Indices;
                    for (int i = 0; i + 2 < ix.Length; i += 3) sb.WriteLine($"f {ix[i]} {ix[i + 1]} {ix[i + 2]}");
                    tv += vd.VertexCount;
                }
            }
            }
            sb.Close(); File.WriteAllText(Path.Combine(a[3], "lights.txt"), lights.ToString()); if (rxP != null) File.WriteAllText(Path.Combine(a[3], "props.txt"), places.ToString());
            foreach (var kv in levels) Console.WriteLine($"level {kv.Key} {kv.Value}");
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
        // cwx scn <gta> <outdir>: every scenario region (.ymt) as XML
        if (a[0] == "scn")
        {
            Directory.CreateDirectory(a[2]); var done = new System.Collections.Generic.HashSet<string>();
            foreach (var x in all.Where(x => x.NameLower.EndsWith(".ymt") && x.Path.ToLowerInvariant().Contains("scenario")).OrderByDescending(x => x.Path.Length))
            {
                Console.WriteLine(x.Path);
                if (!done.Add(x.NameLower)) continue;
                try { File.WriteAllText(Path.Combine(a[2], x.NameLower + ".xml"), MetaXml.GetXml(x, x.File.ExtractFile(x), out var fn2)); } catch (Exception e) { Console.WriteLine("  " + e.Message); }
            }
            return 0;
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

class BoundsOut
{
    public BinaryWriter w; public float[] q; public uint file; public long n;
    void Single(Bounds b, SharpDX.Matrix tm, uint fl)
    {   // a box, sphere, capsule, disc or cylinder on its own: as a box (sphere, capsule: slightly smaller)
        var c = (b.BoxMin + b.BoxMax) / 2; var h = (b.BoxMax - b.BoxMin) / 2; if (b is BoundSphere || b is BoundCapsule) { h.X *= .85f; if (b is BoundSphere) h.Y *= .85f; h.Z *= .85f; }
        var p = new SharpDX.Vector3[8]; for (int i = 0; i < 8; i++) p[i] = SharpDX.Vector3.TransformCoordinate(c + new SharpDX.Vector3((i & 1) != 0 ? h.X : -h.X, (i & 2) != 0 ? h.Y : -h.Y, (i & 4) != 0 ? h.Z : -h.Z), tm);
        foreach (var f in new[] { new[] { 0, 2, 3, 1 }, new[] { 4, 5, 7, 6 }, new[] { 0, 1, 5, 4 }, new[] { 2, 6, 7, 3 }, new[] { 0, 4, 6, 2 }, new[] { 1, 3, 7, 5 } })
            foreach (var t in new[] { new[] { f[0], f[1], f[2] }, new[] { f[0], f[2], f[3] } }) Out(p[t[0]], p[t[1]], p[t[2]], fl, 0, b.MaterialIndex, 1);
    }
    void Out(SharpDX.Vector3 p, SharpDX.Vector3 r, SharpDX.Vector3 s, uint fl, ushort mf, byte mat, byte kind)
    {
        if (Math.Max(p.X, Math.Max(r.X, s.X)) < q[0] || Math.Min(p.X, Math.Min(r.X, s.X)) > q[2] || Math.Max(p.Y, Math.Max(r.Y, s.Y)) < q[1] || Math.Min(p.Y, Math.Min(r.Y, s.Y)) > q[3]) return;
        foreach (var v in new[] { p, r, s }) { w.Write(v.X); w.Write(v.Y); w.Write(v.Z); } w.Write(file); w.Write(fl); w.Write(mf); w.Write(mat); w.Write(kind); n++;
    }
    public void Go(Bounds b, SharpDX.Matrix tm, uint fl)
    {
        if (b is BoundComposite c) { foreach (var k in c.Children?.data_items ?? new Bounds[0]) if (k != null) Go(k, k.Transform * tm, (uint)k.CompositeFlags1.Flags1); return; }
        if (!(b is BoundGeometry g)) { Single(b, tm, fl); return; } if (g.Polygons == null) return;
        SharpDX.Vector3 V(int i) => SharpDX.Vector3.TransformCoordinate(g.GetVertexPos(i), tm);
        for (int i = 0; i < g.Polygons.Length; i++)
        {
            var mt = g.GetMaterial(i);
            void T(SharpDX.Vector3 p, SharpDX.Vector3 r, SharpDX.Vector3 s, byte kind) => Out(p, r, s, fl, (ushort)mt.Flags, (byte)mt.Type.Index, kind);
            void Prism(SharpDX.Vector3 p, SharpDX.Vector3 r, float rad, int m) { var ax = r - p; if (ax.LengthSquared() < 1e-8f) return; ax.Normalize(); var u = SharpDX.Vector3.Normalize(SharpDX.Vector3.Cross(ax, Math.Abs(ax.Z) < .9f ? SharpDX.Vector3.UnitZ : SharpDX.Vector3.UnitX)); var o = SharpDX.Vector3.Cross(ax, u); SharpDX.Vector3 C(int k) => (u * (float)Math.Cos(k * 2 * Math.PI / m) + o * (float)Math.Sin(k * 2 * Math.PI / m)) * rad;
                for (int k = 0; k < m; k++) { T(p + C(k), p + C(k + 1), r + C(k + 1), 2); T(p + C(k), r + C(k + 1), r + C(k), 2); T(p, p + C(k + 1), p + C(k), 2); T(r, r + C(k), r + C(k + 1), 2); } }
            switch (g.Polygons[i])
            {
                case BoundPolygonTriangle t: T(V(t.vertIndex1), V(t.vertIndex2), V(t.vertIndex3), 0); break;
                case BoundPolygonBox t:
                    var c0 = V(t.boxIndex1); var c1 = V(t.boxIndex2); var c2 = V(t.boxIndex3); var c3 = V(t.boxIndex4); var mid = (c0 + c1 + c2 + c3) / 4; // four alternate corners
                    var o0 = 2 * mid - c0; var o1 = 2 * mid - c1; var o2 = 2 * mid - c2; var o3 = 2 * mid - c3;
                    foreach (var f in new[] { new[] { c0, o3, c1, o2 }, new[] { c0, o1, c2, o3 }, new[] { c0, o2, c3, o1 }, new[] { c1, o3, c2, o0 }, new[] { c1, o0, c3, o2 }, new[] { c2, o1, c3, o0 } })
                    { var nn = SharpDX.Vector3.Cross(f[1] - f[0], f[2] - f[0]); if (SharpDX.Vector3.Dot(nn, f[0] - mid) > 0) { T(f[0], f[1], f[2], 1); T(f[0], f[2], f[3], 1); } else { T(f[0], f[2], f[1], 1); T(f[0], f[3], f[2], 1); } }
                    break;
                case BoundPolygonCapsule t: Prism(V(t.capsuleIndex1), V(t.capsuleIndex2), t.capsuleRadius, 6); break;
                case BoundPolygonCylinder t: Prism(V(t.cylinderIndex1), V(t.cylinderIndex2), t.cylinderRadius, 8); break;
            }
        }
    }
}
