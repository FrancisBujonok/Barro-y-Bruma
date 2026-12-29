using System;
using System.Collections.Generic;
using UnityEngine;

namespace BrumaPx.Characters
{
    /// <summary>
    /// The Blender hero split into layers (body, coat, armour, weapons, shield), stacked into
    /// one sheet per animation for what he wears. The files come from tools/blender/hero_stack.py and live in
    /// Resources/HeroCapas: they are read only while stacking and let go afterwards, so the layers of the pieces he
    /// does not wear never take memory.
    /// Each layer keeps, per final pixel, the vote of its 4 x 4 block of the 512 render: top colour, covered
    /// sub-pixels, sub-pixels of the top colour and how many of the base's top colour it hides; the optional
    /// layers also keep a depth. Stacking redoes the vote of the whole picture (front to back, the base always
    /// last because the other layers were rendered with the base cutting them), cleans isolated pixels and draws
    /// the outline. The arithmetic is in integers and matches compose_packed in hero_layers.py bit for bit.
    /// </summary>
    public sealed class HeroLayerStack
    {
        public const string DefaultFolder = "HeroCapas";
        const int Sub = 16;                  // sub-pixels per final pixel
        const ushort NoDepth = 65535;

        // The 24 colours of the palette, in the order of hero_render.PAL_HEX (the files store indices).
        static readonly string[] PaletteHex =
        {
            "141210", "2a2420", "3d332b", "594a3c", "7a6650", "9c8a70", "3f3e3b", "6e6c66", "9a968c", "c4bfb2",
            "2f3436", "4f5a5c", "7d8584", "3e1a18", "6b2a24", "8f4a36", "b08a6a", "d2ac88", "e6e2d4", "2c2738",
            "5b5170", "4e4b34", "6f6a45", "b24a36"
        };
        static readonly Color32[] Pal = BuildPalette();

        // item: what has to be worn or held for the layer to show; several ids joined by '|' mean any of them (the hollow
        // of the hood is the same for every hooded coat). zones: the layer brings its own body zones (the coats).
        [Serializable] internal sealed class MetaLayer { public string id; public string item; public bool zones; }
        [Serializable] internal sealed class MetaClip
        {
            public string name; public int frames; public int w; public int h; public int feetX; public int feetY;
            public string[] layers;
            public int hitFrom; public int hitTo;      // attacks: frames [hitFrom, hitTo) are the blow (0, 0 = none)
        }
        [Serializable] internal sealed class Meta { public int views; public string[] zones; public MetaLayer[] layers; public MetaClip[] clips; }

        /// <summary>One stacked animation: colour and body zones, cell size and feet.</summary>
        public sealed class Result
        {
            public Texture2D sheet;
            public Texture2D zones;
            public Vector2Int size;
            public Vector2 feet;
            public float milliseconds;

            public void Destroy()
            {
                if (sheet != null) UnityEngine.Object.Destroy(sheet);
                if (zones != null) UnityEngine.Object.Destroy(zones);
                sheet = null;
                zones = null;
            }
        }

        readonly string _folder;
        readonly Meta _meta;
        readonly Dictionary<string, MetaClip> _clips = new Dictionary<string, MetaClip>();
        readonly Dictionary<string, string[]> _wornBy = new Dictionary<string, string[]>();
        readonly HashSet<string> _withZones = new HashSet<string>();
        const string Shade = "_sombra";      // a coat's second layer: the body where the coat darkens it

        HeroLayerStack(string folder, Meta meta)
        {
            _folder = folder;
            _meta = meta;
            foreach (var c in meta.clips) _clips[c.name] = c;
            foreach (var l in meta.layers)
            {
                if (!string.IsNullOrEmpty(l.item)) _wornBy[l.id] = l.item.Split('|');
                if (l.zones) _withZones.Add(l.id);
            }
        }

        /// <summary>Reads Resources/&lt;folder&gt;/_meta.json. Null when the files are not there.</summary>
        public static HeroLayerStack Load(string folder = DefaultFolder)
        {
            var text = Resources.Load<TextAsset>(folder + "/_meta");
            if (text == null) return null;
            var meta = JsonUtility.FromJson<Meta>(text.text);
            Resources.UnloadAsset(text);
            if (meta == null || meta.clips == null || meta.layers == null) return null;
            return new HeroLayerStack(folder, meta);
        }

        public int Views { get { return _meta.views; } }
        public bool HasClip(string clip) { return _clips.ContainsKey(clip); }

        /// <summary>Every animation in the files (the sword's, the axe's _h, the shield's _e, ...).</summary>
        public IEnumerable<string> ClipNames { get { return _clips.Keys; } }

        /// <summary>Frames, cell size, feet and blow frames of an animation in the files.</summary>
        public bool ClipInfo(string clip, out int frames, out Vector2Int size, out Vector2 feet, out int hitFrom, out int hitTo)
        {
            MetaClip c;
            if (!_clips.TryGetValue(clip, out c))
            {
                frames = hitFrom = hitTo = 0;
                size = Vector2Int.zero;
                feet = Vector2.zero;
                return false;
            }
            frames = c.frames;
            size = new Vector2Int(c.w, c.h);
            feet = new Vector2(c.feetX, c.feetY);
            hitFrom = c.hitFrom;
            hitTo = c.hitTo;
            return true;
        }

        /// <summary>The layers to draw for what is worn and held: the base, then every layer of those items.</summary>
        public void LayersFor(IList<string> itemIds, List<string> into)
        {
            into.Clear();
            for (int i = 0; i < _meta.layers.Length; i++)
            {
                var l = _meta.layers[i];
                if (string.IsNullOrEmpty(l.item) || Worn(l.id, itemIds)) into.Add(l.id);
            }
        }

        bool Worn(string layer, IList<string> itemIds)
        {
            if (itemIds == null) return false;
            foreach (var id in _wornBy[layer]) if (itemIds.Contains(id)) return true;
            return false;
        }

        /// <summary>A stacking under way: the files read (main thread), the vote (any thread), the textures (main).</summary>
        public sealed class Job
        {
            internal string clip;
            internal MetaClip meta;
            internal int W, H, L;
            internal Color32[][] data;
            internal ushort[][] depth;
            internal Color32[][] zones;        // per layer: the body zones to show where that layer is on top (or null)
            internal bool[] shade;             // per layer: it is the body in the shade of a coat, with the base's zones
            internal Color32[] outC, outZ;
            internal float t0;
            internal List<Part> parts;
            internal bool failed;
            public bool Loaded { get; internal set; }
            public bool Voted { get; internal set; }
        }

        // One file of a job: the data of a layer (kind 0), its depth (1) or its body zones (2).
        internal sealed class Part { public string path; public int layer; public int kind; }

        /// <summary>Stacks one animation at once. <paramref name="readable"/> keeps a CPU copy (tests that save PNGs).</summary>
        public Result Compose(string clip, IList<string> layerIds, bool readable = false)
        {
            var job = Prepare(clip, layerIds);
            if (job == null) return null;
            Vote(job);
            return Finish(job, readable);
        }

        /// <summary>Reads every file of a clip at once (main thread). Null when the clip or a file is missing.</summary>
        public Job Prepare(string clip, IList<string> layerIds)
        {
            var job = Begin(clip, layerIds);
            if (job == null) return null;
            foreach (var part in job.parts)
            {
                Store(job, part, Resources.Load<TextAsset>(_folder + "/" + part.path));
                if (job.failed) return null;
            }
            job.Loaded = true;
            return job;
        }

        /// <summary>Reads the files of a job one per frame, loading them asynchronously, so the game never stalls
        /// (in the editor a single Resources.Load can take tens of milliseconds). Iterate it from a coroutine;
        /// afterwards job.Loaded says whether everything was read.</summary>
        public System.Collections.IEnumerator LoadAsync(Job job)
        {
            foreach (var part in job.parts)
            {
                var req = Resources.LoadAsync<TextAsset>(_folder + "/" + part.path);
                yield return req;
                Store(job, part, req.asset as TextAsset);
                if (job.failed) yield break;
                yield return null;          // the decoding (a few ms) of the next file goes on the next frame
            }
            job.Loaded = true;
        }

        /// <summary>Sets up a stacking: which layers of the clip are worn and which files to read. Reads nothing.</summary>
        public Job Begin(string clip, IList<string> layerIds)
        {
            MetaClip mc;
            if (!_clips.TryGetValue(clip, out mc)) return null;
            float t0 = Time.realtimeSinceStartup;
            int W = mc.frames * mc.w, H = _meta.views * mc.h;

            // The layers of this clip that are worn, base first, in the order of the meta.
            var ids = new List<string>();
            for (int i = 0; i < mc.layers.Length; i++)
                if (mc.layers[i] == "base" || layerIds.Contains(mc.layers[i])) ids.Add(mc.layers[i]);
            if (ids.Count == 0 || ids[0] != "base") return null;
            int L = ids.Count;

            var parts = new List<Part>();
            for (int k = 0; k < L; k++)
            {
                parts.Add(new Part { path = ids[k] + "/" + clip, layer = k, kind = 0 });
                if (k > 0) parts.Add(new Part { path = ids[k] + "/" + clip + "_prof", layer = k, kind = 1 });
                if (k == 0 || _withZones.Contains(ids[k])) parts.Add(new Part { path = ids[k] + "/" + clip + "_zonas", layer = k, kind = 2 });
            }
            var shade = new bool[L];
            for (int k = 1; k < L; k++)
                shade[k] = ids[k].EndsWith(Shade, StringComparison.Ordinal) && _withZones.Contains(ids[k].Substring(0, ids[k].Length - Shade.Length));
            return new Job { clip = clip, meta = mc, W = W, H = H, L = L, data = new Color32[L][], depth = new ushort[L][],
                             zones = new Color32[L][], shade = shade, t0 = t0, parts = parts };
        }

        // Decodes one file into the job. A missing or wrong data or depth file fails the job; missing zones do not.
        void Store(Job job, Part part, TextAsset asset)
        {
            var px = Decode(asset, part.path, job.W, job.H);
            if (px == null)
            {
                if (part.kind != 2) job.failed = true;
                return;
            }
            if (part.kind == 0) job.data[part.layer] = px;
            else if (part.kind == 2) job.zones[part.layer] = px;
            else
            {
                int N = job.W * job.H;
                var d = new ushort[N];
                for (int p = 0; p < N; p++) d[p] = (ushort)((px[p].r << 8) | px[p].g);
                job.depth[part.layer] = d;
            }
        }

        /// <summary>The vote, the clean-up and the outline. Touches no Unity object, so it can run on a worker thread.</summary>
        public static void Vote(Job job)
        {
            if (!job.Loaded) return;
            int W = job.W, H = job.H, N = W * H, L = job.L;
            var data = job.data;
            var depth = job.depth;
            var zones = job.zones;
            for (int k = 1; k < L; k++) if (job.shade[k]) zones[k] = zones[0];

            // Vote, front to back.
            long Dn = 1;
            for (int k = 0; k < L; k++) Dn *= Sub;
            var col = new int[N];
            var owner = new int[N];
            var order = new int[L];
            for (int p = 0; p < N; p++)
            {
                // optional layers by depth (nearest first; ties keep the layer order), the base last
                int m = 0;
                for (int k = 1; k < L; k++)
                {
                    ushort dk = depth[k][p];
                    int j = m - 1;
                    while (j >= 0 && depth[order[j]][p] > dk) { order[j + 1] = order[j]; j--; }
                    order[j + 1] = k;
                    m++;
                }
                order[L - 1] = 0;
                int hidden = 0;
                for (int k = 1; k < L; k++) hidden += data[k][p].a;

                long left = Dn, covered = 0, best = 0;
                int c = -1, o = -1;
                for (int r = 0; r < L; r++)
                {
                    int k = order[r];
                    Color32 v = data[k][p];
                    int top = v.r - 1, cov = v.g, cnt = v.b;
                    long score = k == 0 ? Math.Max(cnt - hidden, 0) * Dn : cnt * left;
                    if (top >= 0 && score > best) { best = score; c = top; o = k; }
                    covered += cov * left;
                    left = left * (Sub - cov) / Sub;
                }
                if (covered * 2 < Sub * Dn) { c = -1; o = -1; }
                col[p] = c;
                owner[p] = o;
            }

            // Isolated pixels: one whose 4 neighbours hold 3 or more of one other colour takes it.
            var clean = (int[])col.Clone();
            for (int y = 0; y < H; y++)
                for (int x = 0; x < W; x++)
                {
                    int p = y * W + x, here = col[p];
                    if (here < 0) continue;
                    int a = y > 0 ? col[p - W] : -1, b = y < H - 1 ? col[p + W] : -1;
                    int l = x > 0 ? col[p - 1] : -1, rr = x < W - 1 ? col[p + 1] : -1;
                    int win = Majority(a, b, l, rr);
                    if (win >= 0 && win != here) clean[p] = win;
                }

            // Colour, outline (4-neighbour ring around the figure) and zones (where the body or a coat shows).
            var pal = Pal;
            var outC = new Color32[N];
            var outZ = new Color32[N];
            var clear = new Color32(0, 0, 0, 0);
            for (int y = 0; y < H; y++)
                for (int x = 0; x < W; x++)
                {
                    int p = y * W + x, c = clean[p];
                    if (c >= 0)
                    {
                        outC[p] = pal[c];
                        var z = owner[p] >= 0 ? zones[owner[p]] : null;
                        outZ[p] = z != null ? z[p] : clear;
                        continue;
                    }
                    bool ring = (y > 0 && clean[p - W] >= 0) || (y < H - 1 && clean[p + W] >= 0) ||
                                (x > 0 && clean[p - 1] >= 0) || (x < W - 1 && clean[p + 1] >= 0);
                    outC[p] = ring ? pal[0] : clear;
                    outZ[p] = clear;
                }
            job.outC = outC;
            job.outZ = outZ;
            job.data = null;
            job.depth = null;
            job.zones = null;
            job.Voted = true;
        }

        /// <summary>Makes the textures of a voted job (main thread).</summary>
        public static Result Finish(Job job, bool readable = false)
        {
            if (job == null || !job.Voted) return null;
            var mc = job.meta;
            var res = new Result
            {
                sheet = MakeTexture(job.W, job.H, job.outC, false, readable, "Hero " + job.clip),
                zones = MakeTexture(job.W, job.H, job.outZ, true, readable, "Hero zones " + job.clip),
                size = new Vector2Int(mc.w, mc.h),
                feet = new Vector2(mc.feetX, mc.feetY),
            };
            job.outC = null;
            job.outZ = null;
            res.milliseconds = (Time.realtimeSinceStartup - job.t0) * 1000f;
            return res;
        }

        // The colour that 3 or 4 of the neighbours share, or -1. (Same rule as hero_render.pixelize.)
        static int Majority(int a, int b, int c, int d)
        {
            if (a >= 0 && ((a == b ? 1 : 0) + (a == c ? 1 : 0) + (a == d ? 1 : 0)) >= 2) return a;
            if (b >= 0 && ((b == c ? 1 : 0) + (b == d ? 1 : 0)) >= 2) return b;
            return -1;
        }

        Color32[] Decode(TextAsset asset, string path, int w, int h)
        {
            if (asset == null) { Debug.LogError("HeroLayerStack: falta " + _folder + "/" + path); return null; }
            var tex = new Texture2D(2, 2, TextureFormat.RGBA32, false, true);
            bool ok = ImageConversion.LoadImage(tex, asset.bytes, false);
            Color32[] px = null;
            if (ok && tex.width == w && tex.height == h) px = tex.GetPixels32();
            else Debug.LogError("HeroLayerStack: " + path + " no se pudo leer o no mide " + w + " x " + h);
            UnityEngine.Object.Destroy(tex);
            Resources.UnloadAsset(asset);
            return px;
        }

        static Texture2D MakeTexture(int w, int h, Color32[] px, bool linear, bool readable, string name)
        {
            var t = new Texture2D(w, h, TextureFormat.RGBA32, false, linear)
            {
                name = name,
                filterMode = FilterMode.Point,
                wrapMode = TextureWrapMode.Clamp,
                hideFlags = HideFlags.DontSave
            };
            t.SetPixels32(px);
            t.Apply(false, !readable);
            return t;
        }

        static Color32[] BuildPalette()
        {
            var pal = new Color32[PaletteHex.Length];
            for (int i = 0; i < PaletteHex.Length; i++)
            {
                string h = PaletteHex[i];
                pal[i] = new Color32(Convert.ToByte(h.Substring(0, 2), 16), Convert.ToByte(h.Substring(2, 2), 16),
                                     Convert.ToByte(h.Substring(4, 2), 16), 255);
            }
            return pal;
        }
    }
}
