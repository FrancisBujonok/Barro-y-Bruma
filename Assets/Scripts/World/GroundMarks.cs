using System.Collections.Generic;
using BrumaPx.Atmosphere;
using BrumaPx.Combat;
using BrumaPx.Dialogue;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace BrumaPx.World
{
    /// <summary>
    /// Marks on the ground of the overworld, all in one dynamic mesh drawn with PPMark (claude/retratos-huellas-marcas.md):
    /// - footprints of the hero, the enemies and the NPCs on marsh and road cells (dark holes with a wet rim in the
    ///   marsh, dark mud on the roads); they thin out on their own, twice as fast in the rain;
    /// - a splash of blood (Bruma for the infected, the bloated and the taken) thrown the way the blow went;
    /// - a pool that spreads under the dead and lasts as long as the body (Corpse).
    /// Hounds (Sabueso) that are not chasing pick up a fresh trail of the hero and follow it print by print, so a
    /// muddy road is a risk and grass is a way to lose them. Crows come down to the bodies (CrowFlock).
    /// - The hunter (BackgroundSkill.Rastro) also sees the prints of the enemies on any ground, and for longer.
    /// - Rain (claude/ambiente-vivo.md): once the puddles fill (DayNightWeather.Puddles) the prints hold water, the
    ///   fields and the village take prints too, and a foot that lands in a puddle throws a ring of splashes instead.
    /// </summary>
    public sealed class GroundMarks : MonoBehaviour
    {
        public static GroundMarks Instance { get; private set; }

        const int Max = 420;
        const float Lift = 0.015f;

        public enum Kind { Boot = 0, Paw = 1, Splash = 2, Pool = 3, Ripple = 4 }

        struct Mark
        {
            public bool alive;
            public Kind kind;
            public Vector3 pos;
            public float yaw, halfW, halfL, age, life, grow, wash, seed, dryAt;
            public Color core, edge, coreDry, edgeDry;
            public bool dry;
            public Color printCore;     // a print's own colour, while it holds no water
            public bool wet;
        }

        // palette (sRGB hex of the 24 colours), kept in linear for the vertex colours
        static Color L(string hex)
        {
            return new Color(System.Convert.ToInt32(hex.Substring(0, 2), 16) / 255f, System.Convert.ToInt32(hex.Substring(2, 2), 16) / 255f,
                             System.Convert.ToInt32(hex.Substring(4, 2), 16) / 255f, 1f).linear;
        }

        static readonly Color k0 = L("141210"), k1 = L("2a2420"), k2 = L("3d332b"), k3 = L("594a3c"), g6 = L("3f3e3b"),
            g7 = L("6e6c66"), s0 = L("2f3436"), r0 = L("3e1a18"), r1 = L("6b2a24"), v0 = L("2c2738"), v1 = L("5b5170"),
            m1 = L("6f6a45"), s1 = L("4f5a5c"), g8 = L("9a968c"), g9 = L("c4bfb2");

        // the prints hold water while the puddles are full enough (with a little hysteresis)
        static bool _wetGround;

        readonly Mark[] _m = new Mark[Max];
        int _next;
        Mesh _mesh;
        readonly Vector3[] _v = new Vector3[Max * 4];
        readonly Vector4[] _uv0 = new Vector4[Max * 4];
        readonly Vector4[] _uv1 = new Vector4[Max * 4];
        readonly Color[] _col = new Color[Max * 4];
        readonly List<Vector4> _uvList = new List<Vector4>(Max * 4);
        bool _geoDirty = true, _uvDirty = true;

        // walkers: anything that leaves prints
        sealed class Walker
        {
            public Transform t;
            public Vector3 last;
            public float dist, seen;
            public bool left, paw, valid;
            public float scale = 1f;
        }

        readonly Dictionary<int, Walker> _walkers = new Dictionary<int, Walker>();
        readonly List<int> _drop = new List<int>();

        // the hero's trail, newest last, for the hounds
        struct TrailPoint { public Vector3 pos; public float time; public int seq; }
        readonly List<TrailPoint> _trail = new List<TrailPoint>();
        int _trailSeq;
        bool _sweeps;                                  // walking with Skill.BarrerConLaCola: he leaves none
        BrumaPx.Player.DioramaHero _heroLegs;
        readonly Dictionary<int, int> _houndLast = new Dictionary<int, int>();
        float _houndTick;

        // ------------------------------------------------------------------------------------------ boot

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            SceneManager.sceneLoaded -= OnLoaded;
            SceneManager.sceneLoaded += OnLoaded;
            TryCreate();
        }

        static void OnLoaded(Scene s, LoadSceneMode m) { TryCreate(); }

        static void TryCreate()
        {
            if (Instance != null || FindFirstObjectByType<MapWorld>() == null) return;
            new GameObject("Ground Marks").AddComponent<GroundMarks>();
        }

        void Awake()
        {
            Instance = this;
            var mat = Resources.Load<Material>("Marks/PP_Mark");
            if (mat == null)
            {
                var sh = Shader.Find("BrumaPx/Diorama/PPMark");
                if (sh != null) mat = new Material(sh) { name = "PP_Mark (runtime)" };
            }
            if (mat == null) { Debug.LogWarning("GroundMarks: falta el shader PPMark"); enabled = false; return; }

            _mesh = new Mesh { name = "Ground Marks" };
            _mesh.MarkDynamic();
            var tri = new int[Max * 6];
            for (int i = 0; i < Max; i++)
            {
                int v = i * 4, t = i * 6;
                tri[t] = v; tri[t + 1] = v + 2; tri[t + 2] = v + 1; tri[t + 3] = v; tri[t + 4] = v + 3; tri[t + 5] = v + 2;
            }
            _mesh.vertices = _v;
            _mesh.triangles = tri;
            _mesh.bounds = new Bounds(Vector3.zero, new Vector3(20000f, 400f, 20000f));
            gameObject.AddComponent<MeshFilter>().sharedMesh = _mesh;
            var r = gameObject.AddComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            transform.position = Vector3.zero;
            transform.rotation = Quaternion.identity;
            Health.AnyDamaged += OnHit;
        }

        void OnDestroy()
        {
            Health.AnyDamaged -= OnHit;
            if (Instance == this) Instance = null;
            if (_mesh != null) Destroy(_mesh);
        }

        // ------------------------------------------------------------------------------------------ marks

        /// <summary>Lays a mark. yaw: degrees, the mark's +y (its toes, the throw of a splash) points that way.</summary>
        public void Add(Kind kind, Vector3 pos, float yaw, float halfW, float halfL, float life, Color core, Color edge,
                        float grow = 0f, float dryAt = -1f, Color coreDry = default(Color), Color edgeDry = default(Color), float wash = 1f)
        {
            if (_mesh == null) return;
            int i = _next;
            _next = (_next + 1) % Max;
            _m[i] = new Mark
            {
                alive = true, kind = kind, pos = pos, yaw = yaw, halfW = halfW, halfL = halfL, age = 0f, life = life,
                grow = grow, wash = wash, seed = Random.Range(0f, 64f), dryAt = dryAt, core = core, edge = edge,
                coreDry = coreDry, edgeDry = edgeDry, dry = false, printCore = core,
                wet = false
            };
            WriteQuad(i, grow > 0f ? 0.15f : 1f);
            _uvDirty = true;
        }

        void WriteQuad(int i, float scale)
        {
            var m = _m[i];
            float a = m.yaw * Mathf.Deg2Rad;
            var f = new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)) * (m.halfL * scale);
            var r = new Vector3(Mathf.Cos(a), 0f, -Mathf.Sin(a)) * (m.halfW * scale);
            var c = new Vector3(m.pos.x, m.pos.y + Lift, m.pos.z);
            int v = i * 4;
            _v[v] = c - r - f; _v[v + 1] = c + r - f; _v[v + 2] = c + r + f; _v[v + 3] = c - r + f;
            _uv0[v] = new Vector4(-1f, -1f, m.seed, 0f); _uv0[v + 1] = new Vector4(1f, -1f, m.seed, 0f);
            _uv0[v + 2] = new Vector4(1f, 1f, m.seed, 0f); _uv0[v + 3] = new Vector4(-1f, 1f, m.seed, 0f);
            _geoDirty = true;
        }

        void LateUpdate()
        {
            if (_mesh == null) return;
            float dt = Time.deltaTime;
            float rain = Mathf.Clamp01(Shader.GetGlobalVector("_PP_Weather").z);

            float fill = DayNightWeather.Puddles;
            if (fill > 0.3f) _wetGround = true;
            else if (fill < 0.2f) _wetGround = false;

            Walkers();
            HoundsFollow(dt);
            CrowFlock.Tick(dt);
            PerchedCrows.Tick(dt);

            for (int i = 0; i < Max; i++)
            {
                if (!_m[i].alive) { int v0 = i * 4; for (int k = 0; k < 4; k++) _col[v0 + k].a = 0f; continue; }
                var m = _m[i];
                m.age += dt * (1f + rain * m.wash);
                if (m.age >= m.life) { m.alive = false; _m[i] = m; continue; }
                if (m.grow > 0f && m.age < m.grow + 0.2f) WriteQuadScaled(i, m);
                if (m.dryAt > 0f && !m.dry && m.age > m.dryAt) { m.dry = true; m.core = m.coreDry; m.edge = m.edgeDry; _uvDirty = true; }
                if ((m.kind == Kind.Boot || m.kind == Kind.Paw) && m.wet != _wetGround)
                {
                    m.wet = _wetGround;
                    m.core = m.wet ? s1 : m.printCore;     // water fills the print, its rim stays mud
                }
                float fadeFrom = m.life * (m.kind == Kind.Pool ? 0.9f : 0.62f);
                float density = m.age < fadeFrom ? 1f : 1f - (m.age - fadeFrom) / Mathf.Max(0.01f, m.life - fadeFrom);
                if (m.age < 0.12f && m.kind == Kind.Splash) density = Mathf.Min(density, m.age / 0.12f + 0.35f);
                int v = i * 4;
                var c = new Color(m.core.r, m.core.g, m.core.b, density);
                _col[v] = c; _col[v + 1] = c; _col[v + 2] = c; _col[v + 3] = c;
                if (_uvDirty)
                {
                    var e = new Vector4(m.edge.r, m.edge.g, m.edge.b, (float)m.kind);
                    _uv1[v] = e; _uv1[v + 1] = e; _uv1[v + 2] = e; _uv1[v + 3] = e;
                }
                _m[i] = m;
            }

            if (_geoDirty) { _mesh.vertices = _v; _uvList.Clear(); _uvList.AddRange(_uv0); _mesh.SetUVs(0, _uvList); _geoDirty = false; }
            if (_uvDirty) { _uvList.Clear(); _uvList.AddRange(_uv1); _mesh.SetUVs(1, _uvList); _uvDirty = false; }
            _mesh.colors = _col;
        }

        void WriteQuadScaled(int i, Mark m)
        {
            float k = Mathf.Clamp01(m.age / m.grow);
            k = 1f - (1f - k) * (1f - k);
            float s = 0.15f + 0.85f * k;
            float st = Mathf.Round(s * 8f) / 8f;                           // grows in steps, like the pixel look
            _m[i] = m;
            WriteQuad(i, st);
        }

        // ------------------------------------------------------------------------------------------ footprints

        // marsh and road always; in the rain the fields and the village too
        static bool Muddy(byte id) { return id == 3 || id == 5 || (_wetGround && (id == 6 || id == 10)); }

        void Walkers()
        {
            float now = Time.time;
            bool hunter = BrumaPx.Player.HeroOrigin.Has(BrumaPx.Data.BackgroundSkill.Rastro);
            var hero = DioramaHeroCache.Hero;
            if (hero != null)
            {
                if (_heroLegs == null) _heroLegs = hero.GetComponent<BrumaPx.Player.DioramaHero>();
                _sweeps = BrumaPx.Player.HeroSkills.Has(BrumaPx.Player.Skill.BarrerConLaCola) && _heroLegs != null && !_heroLegs.IsRunning;
                Track(hero, false, 1f, true, now);
            }
            for (int i = 0; i < EnemyBrain.All.Count; i++)
            {
                var e = EnemyBrain.All[i];
                if (e == null || !e.isActiveAndEnabled || e.Current == EnemyBrain.State.Dead) continue;
                string n = e.gameObject.name;
                if (n.Contains("Sapo")) continue;
                Track(e.transform, n.StartsWith("Sabueso"), n.StartsWith("Hinchado") ? 1.25f : 1f, false, now, hunter);
            }
            for (int i = 0; i < TalkableNpc.All.Count; i++)
                if (TalkableNpc.All[i] != null) Track(TalkableNpc.All[i].transform, false, 1f, false, now);

            if (Time.frameCount % 120 == 0)
            {
                _drop.Clear();
                foreach (var kv in _walkers) if (kv.Value.t == null || now - kv.Value.seen > 2f) _drop.Add(kv.Key);
                for (int i = 0; i < _drop.Count; i++) _walkers.Remove(_drop[i]);
            }
        }

        void Track(Transform t, bool paw, float scale, bool hero, float now, bool prey = false)
        {
            int id = t.GetInstanceID();
            Walker w;
            if (!_walkers.TryGetValue(id, out w)) { w = new Walker { t = t, last = t.position, paw = paw, scale = scale }; _walkers[id] = w; }
            w.seen = now;
            Vector3 p = t.position;
            // prints only on the open ground of the overworld (cellars and caves have their own floors)
            if (Mathf.Abs(p.y) > 0.3f) { w.last = p; w.dist = 0f; return; }
            Vector3 d = p - w.last;
            d.y = 0f;
            float step = d.magnitude;
            w.last = p;
            if (step > 2.5f) { w.dist = 0f; return; }          // a teleport, a respawn
            if (step < 1e-4f) return;
            w.dist += step;
            float stride = (paw ? 0.42f : 0.62f) * scale;
            if (w.dist < stride) return;
            w.dist -= stride;
            w.left = !w.left;
            Vector3 fwd = d / step;
            Vector3 side = new Vector3(fwd.z, 0f, -fwd.x);
            Vector3 at = p + side * ((w.left ? -1f : 1f) * (paw ? 0.07f : 0.11f) * scale);
            byte cell = MapGrid.IdAtWorld(at.x, at.z);
            if (PuddleAt(at, cell))
            {
                // a foot in the water: a ring of splashes and no print; a hound loses the trail there
                Ripple(at, paw ? 0.75f * scale : scale);
                return;
            }
            if (hero && _sweeps) return;               // the fox sweeps its tracks: no print, and nothing for the hounds
            if (!Muddy(cell) && !prey) return;
            float yaw = Mathf.Atan2(fwd.x, fwd.z) * Mathf.Rad2Deg + Random.Range(-6f, 6f) + (paw ? 0f : (w.left ? -5f : 5f));
            bool marsh = cell == 3;
            // marsh: dark holes with a wet slate rim (its own light tones are close to slate); road: dark mud
            Color core = marsh ? k0 : k1, edge = marsh ? s0 : k2;
            float keep = prey ? 4f : 1f;           // a hunter reads a print long after the others stop seeing it
            if (prey) { core = k0; edge = g8; }    // and it stands out for him on grass and dead leaves
            if (paw) Add(Kind.Paw, at, yaw, 0.1f * scale, 0.1f * scale, (marsh ? 24f : 18f) * keep, core, edge, 0f, -1f, default(Color), default(Color), 1f);
            else Add(Kind.Boot, at, yaw, 0.1f * scale, 0.17f * scale, (marsh ? 26f : 20f) * keep, core, edge, 0f, -1f, default(Color), default(Color), 1f);
            if (hero)
            {
                _trail.Add(new TrailPoint { pos = at, time = now, seq = ++_trailSeq });
                if (_trail.Count > 96) _trail.RemoveAt(0);
            }
        }

        // ------------------------------------------------------------------------------------------ puddles

        /// <summary>A ring of splashes where something lands in water (a foot in a puddle).</summary>
        public void Ripple(Vector3 at, float size = 1f)
        {
            Add(Kind.Ripple, at, Random.Range(0f, 360f), 0.42f * size, 0.42f * size, 0.7f, g8, g9, 0.4f, -1f, default(Color), default(Color), 0f);
        }

        /// <summary>
        /// True if the point is in water you can stand in: a rain puddle (roads, fields, the village, the marsh) or a
        /// pool of the marsh. Mirrors Puddle() and the marsh pools of PPMapGround with the same noise, so the splashes
        /// land where the water is drawn (near the edges the two can disagree by a pixel or so).
        /// </summary>
        public static bool PuddleAt(Vector3 p) { return MapGrid.Loaded && Mathf.Abs(p.y) < 0.3f && PuddleAt(p, MapGrid.IdAtWorld(p.x, p.z)); }

        static bool PuddleAt(Vector3 at, byte id)
        {
            float fill = DayNightWeather.Puddles;
            Vector2 q = new Vector2(at.x, at.z);
            if (id == 3 && Fbm(q * 0.33f + new Vector2(40f, 40f)) > Mathf.Lerp(0.60f, 0.555f, fill) + 0.025f) return true;
            if (fill <= 0.02f || !(id == 3 || id == 5 || id == 6 || id == 10)) return false;
            float thr = Mathf.Lerp(0.84f, id == 3 ? 0.55f : PuddleFull, fill);
            return Fbm(q * 0.42f + new Vector2(91f, 91f)) > thr + 0.02f;
        }

        /// <summary>Noise threshold of the rain puddles on roads, fields and the village when they are full (PPMapGround).</summary>
        public const float PuddleFull = 0.64f;

        // PP_Hash, PP_Noise and PP_Fbm of PPCommon.hlsl
        static float Frac(float x) { return x - Mathf.Floor(x); }

        static float Hash(Vector2 p)
        {
            float x = Frac(p.x * 123.34f), y = Frac(p.y * 456.21f);
            float d = x * (x + 45.32f) + y * (y + 45.32f);
            x += d; y += d;
            return Frac(x * y);
        }

        static float Noise(Vector2 p)
        {
            float ix = Mathf.Floor(p.x), iy = Mathf.Floor(p.y);
            float fx = p.x - ix, fy = p.y - iy;
            fx = fx * fx * (3f - 2f * fx);
            fy = fy * fy * (3f - 2f * fy);
            float a = Hash(new Vector2(ix, iy)), b = Hash(new Vector2(ix + 1f, iy));
            float c = Hash(new Vector2(ix, iy + 1f)), d = Hash(new Vector2(ix + 1f, iy + 1f));
            return Mathf.Lerp(Mathf.Lerp(a, b, fx), Mathf.Lerp(c, d, fx), fy);
        }

        static float Fbm(Vector2 p)
        {
            float v = 0f, a = 0.5f;
            for (int k = 0; k < 4; k++)
            {
                v += a * Noise(p);
                p = p * 2.03f + new Vector2(17.1f, 17.1f);
                a *= 0.5f;
            }
            return v;
        }

        // ------------------------------------------------------------------------------------------ hounds on the trail

        const float TrailFresh = 20f, TrailReach = 4.5f;

        void HoundsFollow(float dt)
        {
            _houndTick -= dt;
            if (_houndTick > 0f || _trail.Count == 0) return;
            _houndTick = 0.35f;
            float now = Time.time;
            for (int i = 0; i < EnemyBrain.All.Count; i++)
            {
                var e = EnemyBrain.All[i];
                if (e == null || !e.isActiveAndEnabled || !e.gameObject.name.StartsWith("Sabueso")) continue;
                var s = e.Current;
                if (s != EnemyBrain.State.Idle && s != EnemyBrain.State.Search && s != EnemyBrain.State.Investigate) continue;
                int id = e.GetInstanceID();
                int last;
                _houndLast.TryGetValue(id, out last);
                // a hound back home and calm forgets the trail it had
                if (s == EnemyBrain.State.Idle && last > 0 && _trail[_trail.Count - 1].seq - last > 40) last = 0;
                Vector3 hp = e.transform.position;
                int best = -1;
                for (int k = _trail.Count - 1; k >= 0; k--)
                {
                    var tp = _trail[k];
                    if (now - tp.time > TrailFresh) break;
                    if (tp.seq <= last) break;
                    Vector3 d = tp.pos - hp;
                    d.y = 0f;
                    if (d.sqrMagnitude <= TrailReach * TrailReach) { best = k; break; }
                }
                if (best < 0) continue;
                // aim a few prints ahead along the trail, the way the hero went
                int aim = Mathf.Min(_trail.Count - 1, best + 2);
                if (e.FollowTrack(_trail[aim].pos)) _houndLast[id] = _trail[aim].seq;
            }
        }

        // ------------------------------------------------------------------------------------------ blood and Bruma

        static void Fluid(Health h, out Color core, out Color edge, out Color coreDry, out Color edgeDry)
        {
            string n = h.gameObject.name;
            if (h.team != 0 && (n.StartsWith("Infectado") || n.StartsWith("Hinchado") || n.StartsWith("Tomado")))
            { core = v1; edge = v0; coreDry = v0; edgeDry = k0; return; }
            if (h.team != 0 && n.StartsWith("Emboscador"))
            { core = g7; edge = g6; coreDry = g6; edgeDry = k1; return; }
            if (h.team != 0 && n.Contains("Sapo"))
            { core = m1; edge = v1; coreDry = v1; edgeDry = v0; return; }
            core = r1; edge = r0; coreDry = r0; edgeDry = k1;
        }

        void OnHit(Health h, float amount, Vector2 dir)
        {
            if (h == null || amount < 1.5f) return;
            Vector3 p = h.transform.position;
            Color core, edge, coreDry, edgeDry;
            Fluid(h, out core, out edge, out coreDry, out edgeDry);
            if (dir.sqrMagnitude < 1e-4f) dir = Random.insideUnitCircle.normalized;
            dir.Normalize();
            float s = Mathf.Lerp(0.38f, 0.8f, Mathf.Clamp01(amount / 40f));
            float yaw = Mathf.Atan2(dir.x, dir.y) * Mathf.Rad2Deg + Random.Range(-12f, 12f);
            Vector3 at = p + new Vector3(dir.x, 0f, dir.y) * (s * 0.55f);
            Add(Kind.Splash, at, yaw, s, s * 1.15f, 55f, core, edge, 0f, 14f, coreDry, edgeDry, 0.6f);

            bool killed = h.Current <= 0f;
            if (killed && h.team != 0)
            {
                bool hound = h.gameObject.name.StartsWith("Sabueso");
                float r = hound ? 0.62f : 0.85f;
                // the pool spreads where the body falls: a little along the blow
                Vector3 c = p + new Vector3(dir.x, 0f, dir.y) * 0.35f;
                Add(Kind.Pool, c, Random.Range(0f, 360f), r, r * 0.85f, Corpse.Linger + Corpse.FadeTime, edge, core, 2.6f, 18f, edgeDry, coreDry, 0.3f);
            }
        }
    }
}
