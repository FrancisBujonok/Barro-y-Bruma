using System.Collections.Generic;
using BrumaPx.Atmosphere;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// A boss lair dug into a mountain. When a boss marker ("jefe") sits on a mountain or cliff cell, the map gets a
    /// wide chamber carved around it and a tunnel to the nearest open ground; the carved cells become "cueva"
    /// (walkable, dark wet stone). From outside a mound of rocks covers the cave, so it reads as a hole in the
    /// mountain; once the hero walks in, the mound is hidden and the light drops (DayNightWeather.CaveDarkness).
    /// The rocks around the chamber come from the usual mountain edge, so the walls need nothing extra.
    /// Since 2026-11-29 the lair is a great hall (about 30 x 24 m) with a dark pool beside the king's nest, a side
    /// chamber where he keeps what is left of his victims, reached by a short passage, and a mouth modelled in
    /// Blender (a rock arch with roots, slime and darkness inside, skulls on stakes at the threshold). Inside:
    /// stalagmites along the walls, pillars, the nest, the hoard (searchable), bones, toad spawn and violet Bruma
    /// mushrooms that give the only light.
    /// </summary>
    public sealed class CaveLair : MonoBehaviour
    {
        public sealed class Data
        {
            public string markerId;
            public Vector2 center;          // the boss marker (the lair inside)
            public readonly List<Vector2Int> cells = new List<Vector2Int>();
            public readonly HashSet<Vector2Int> mouthCells = new HashSet<Vector2Int>();
            public Vector2 mouth;           // last cave cell before open ground
            public Vector2 opening;         // first open cell outside
            public Vector2 outward;         // unit direction from the cave towards the outside
            public Vector2 nightSpot;       // where the boss waits at night, out on open ground
            public int cMin, cMax, rMin, rMax;
            public Vector2 larder;          // the side chamber, if the mountain had room for it
            public bool hasLarder;
            public readonly List<Vector2Int> pool = new List<Vector2Int>();
        }

        public static readonly List<Data> Lairs = new List<Data>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Lairs.Clear(); _insideCount = 0; }

        const float ChamberX = 15f, ChamberZ = 12f;   // half sizes of the great hall in metres (about 30 x 24 m)
        static readonly Vector2 ChamberShift = new Vector2(-3f, 0.5f); // the boss rests a little off the middle
        // the side chamber (the larder), north-west of the hall, and the passage to it
        static readonly Vector2 LarderShift = new Vector2(-19f, 12f);
        const float LarderX = 6f, LarderZ = 5f, PassageRadius = 2.1f;
        // the pool beside the nest
        static readonly Vector2 PoolShift = new Vector2(-7.5f, 5f);
        const float PoolX = 4.6f, PoolZ = 3.2f;
        static readonly Vector2 ToCamera = new Vector2(-0.7071f, -0.7071f); // the diorama camera looks north-east

        public static Data For(string markerId)
        {
            for (int i = 0; i < Lairs.Count; i++) if (Lairs[i].markerId == markerId) return Lairs[i];
            return null;
        }

        // ------------------------------------------------------------------------------------------ carving

        /// <summary>Carves every lair. Call after MapGrid.Load and before the ground texture is built.</summary>
        public static void CarveAll(MapFile file)
        {
            Lairs.Clear();
            if (file == null || file.markers == null) return;
            foreach (var m in file.markers)
                if (m.type == "jefe" && MapGrid.BlockedAt(m.x, m.z)) Carve(m);
        }

        static bool Rock(int c, int r)
        {
            byte id = MapGrid.IdAt(c, r);
            return MapGrid.InBounds(c, r) && (id == 7 || id == 8);   // cliffs and mountains, never water
        }

        static void Dig(Data d, int c, int r)
        {
            if (!Rock(c, r)) return;
            MapGrid.SetId(c, r, MapGrid.CaveId);
            d.cells.Add(new Vector2Int(c, r));
        }

        // Rooms keep at least two cells of rock between them and the outside, so a bigger hall never breaks
        // through the side of the mountain (only the tunnel does, on purpose).
        static void DigRoom(Data d, int c, int r)
        {
            for (int dr = -2; dr <= 2; dr++)
                for (int dc = -2; dc <= 2; dc++)
                {
                    int cc = c + dc, rr = r + dr;
                    if (!MapGrid.InBounds(cc, rr)) return;
                    byte id = MapGrid.IdAt(cc, rr);
                    if (id != 7 && id != 8 && id != MapGrid.CaveId) return;
                }
            Dig(d, c, r);
        }

        static void DigEllipse(Data d, float cx, float cz, float hx, float hz, float seed)
        {
            int c0 = MapGrid.ColOf(cx - hx - 2f), c1 = MapGrid.ColOf(cx + hx + 2f);
            int r0 = MapGrid.RowOf(cz + hz + 2f), r1 = MapGrid.RowOf(cz - hz - 2f);
            for (int r = r0; r <= r1; r++)
                for (int c = c0; c <= c1; c++)
                {
                    float dx = (MapGrid.CellX(c) - cx) / hx, dz = (MapGrid.CellZ(r) - cz) / hz;
                    // a lumpy outline, the same every time
                    float wobble = (Mathf.PerlinNoise(c * 0.37f + seed, r * 0.37f + 7.7f) - 0.5f) * 0.45f;
                    if (dx * dx + dz * dz <= 1f + wobble) DigRoom(d, c, r);
                }
        }

        static void DigPassage(Data d, Vector2 a, Vector2 b, float radius)
        {
            int c0 = MapGrid.ColOf(Mathf.Min(a.x, b.x) - radius - 2f), c1 = MapGrid.ColOf(Mathf.Max(a.x, b.x) + radius + 2f);
            int r0 = MapGrid.RowOf(Mathf.Max(a.y, b.y) + radius + 2f), r1 = MapGrid.RowOf(Mathf.Min(a.y, b.y) - radius - 2f);
            Vector2 ab = b - a;
            float len2 = Mathf.Max(0.01f, ab.sqrMagnitude);
            for (int r = r0; r <= r1; r++)
                for (int c = c0; c <= c1; c++)
                {
                    Vector2 p = new Vector2(MapGrid.CellX(c), MapGrid.CellZ(r));
                    float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / len2);
                    if (Vector2.Distance(p, a + ab * t) <= radius) DigRoom(d, c, r);
                }
        }

        static void Carve(MapMarker m)
        {
            var d = new Data { markerId = m.id, center = new Vector2(m.x, m.z) };
            float mx = m.x + ChamberShift.x, mz = m.z + ChamberShift.y;
            DigEllipse(d, mx, mz, ChamberX, ChamberZ, 3.1f);
            if (d.cells.Count == 0) return;
            // the larder and the passage to it (only where the mountain is thick enough)
            Vector2 larder = new Vector2(m.x + LarderShift.x, m.z + LarderShift.y);
            int before = d.cells.Count;
            DigEllipse(d, larder.x, larder.y, LarderX, LarderZ, 11.3f);
            if (d.cells.Count > before)
            {
                DigPassage(d, new Vector2(mx, mz), larder, PassageRadius);
                d.larder = larder;
                d.hasLarder = true;
            }

            // Tunnel: the shortest way through rock from the chamber to open ground.
            var start = new List<Vector2Int>(d.cells);
            var parent = new Dictionary<Vector2Int, Vector2Int>();
            var seen = new HashSet<Vector2Int>(start);
            var queue = new Queue<Vector2Int>(start);
            var depth = new Dictionary<Vector2Int, int>();
            foreach (var c in start) depth[c] = 0;
            Vector2Int goal = new Vector2Int(-1, -1);
            float bestScore = float.MaxValue;
            var steps = new[] { new Vector2Int(1, 0), new Vector2Int(-1, 0), new Vector2Int(0, 1), new Vector2Int(0, -1) };
            // Every way out within 14 cells is a candidate; short ones that face the camera win, so the opening
            // can be seen from the diorama's point of view.
            while (queue.Count > 0)
            {
                var p = queue.Dequeue();
                int dp = depth[p];
                foreach (var s in steps)
                {
                    var n = p + s;
                    if (seen.Contains(n) || !MapGrid.InBounds(n.x, n.y)) continue;
                    seen.Add(n);
                    byte id = MapGrid.IdAt(n.x, n.y);
                    if (!MapGrid.IsBlockedId(id) && id != MapGrid.CaveId)
                    {
                        Vector2 dir = new Vector2(MapGrid.CellX(n.x) - mx, MapGrid.CellZ(n.y) - mz).normalized;
                        float score = dp + 1 - 6f * Vector2.Dot(dir, ToCamera);
                        if (score < bestScore) { bestScore = score; goal = n; parent[n] = p; }
                        continue;
                    }
                    if (!Rock(n.x, n.y) || dp >= 14) continue;
                    parent[n] = p;
                    depth[n] = dp + 1;
                    queue.Enqueue(n);
                }
            }

            Vector2Int last = d.cells[0];
            if (goal.x >= 0)
            {
                var path = new List<Vector2Int>();
                var cur = parent[goal];
                while (parent.ContainsKey(cur)) { path.Add(cur); cur = parent[cur]; }
                last = path.Count > 0 ? path[0] : cur;
                // three cells wide (about 6 m): room for the boss and for a fight at the mouth
                foreach (var p in path)
                {
                    Dig(d, p.x, p.y);
                    foreach (var s in steps) Dig(d, p.x + s.x, p.y + s.y);
                }
                // the cells right at the opening (no roof over them)
                foreach (var s in steps)
                {
                    var q = goal + s;
                    if (MapGrid.IdAt(q.x, q.y) == MapGrid.CaveId) d.mouthCells.Add(q);
                }
                d.mouthCells.Add(last);
                Vector2 open = new Vector2(MapGrid.CellX(goal.x), MapGrid.CellZ(goal.y));
                d.opening = open;
                d.mouth = new Vector2(MapGrid.CellX(last.x), MapGrid.CellZ(last.y));
                d.outward = (open - d.center).normalized;
                // night: out on open ground, up to 12 m beyond the opening
                Vector2 spot = open;
                for (float t = 2f; t <= 12f; t += 1f)
                {
                    Vector2 q = open + d.outward * t;
                    if (MapGrid.BlockedAt(q.x, q.y) || MapGrid.IdAtWorld(q.x, q.y) == MapGrid.CaveId) break;
                    spot = q;
                }
                d.nightSpot = spot;
            }
            else
            {
                d.mouth = d.center;
                d.opening = d.center;
                d.outward = Vector2.right;
                d.nightSpot = d.center;
            }

            d.cMin = d.rMin = int.MaxValue;
            d.cMax = d.rMax = int.MinValue;
            foreach (var c in d.cells)
            {
                d.cMin = Mathf.Min(d.cMin, c.x); d.cMax = Mathf.Max(d.cMax, c.x);
                d.rMin = Mathf.Min(d.rMin, c.y); d.rMax = Mathf.Max(d.rMax, c.y);
            }
            // the pool: hall cells beside the nest become dark water (well inside, away from the tunnel)
            float px = m.x + PoolShift.x, pz = m.z + PoolShift.y;
            foreach (var c in d.cells)
            {
                float x = MapGrid.CellX(c.x), z = MapGrid.CellZ(c.y);
                float dx = (x - px) / PoolX, dz = (z - pz) / PoolZ;
                float wobble = (Mathf.PerlinNoise(c.x * 0.5f + 1.7f, c.y * 0.5f + 4.2f) - 0.5f) * 0.5f;
                if (dx * dx + dz * dz > 1f + wobble) continue;
                if (Vector2.Distance(new Vector2(x, z), d.mouth) < 8f) continue;
                if (Vector2.Distance(new Vector2(x, z), d.center) < 4f) continue;
                d.pool.Add(c);
            }
            foreach (var c in d.pool) MapGrid.SetId(c.x, c.y, 4);
            Lairs.Add(d);
        }

        // ------------------------------------------------------------------------------------------ the mound and the darkness

        public Data data;
        public MapWorld world;

        readonly List<GameObject> _roof = new List<GameObject>();
        static int _insideCount;
        Transform _hero;
        bool _inside, _built;

        public static CaveLair Create(MapWorld world, Data d)
        {
            var go = new GameObject("Cueva " + d.markerId);
            go.transform.SetParent(world.transform, false);
            go.transform.position = new Vector3(d.center.x, 0f, d.center.y);
            var lair = go.AddComponent<CaveLair>();
            lair.data = d;
            lair.world = world;
            return lair;
        }

        bool _arch;

        void Start()
        {
            _arch = world.HasProp("BocaCueva");
            BuildRoof();
            if (_arch) BuildDressing();
            else BuildGlows();
        }

        // A mound of the same rocks as the mountains, over every cave cell but the opening.
        void BuildRoof()
        {
            var rng = new System.Random(data.markerId.GetHashCode() ^ 7177);
            foreach (var c in data.cells)
            {
                if (data.mouthCells.Contains(c)) continue;
                // leave the last stretch of the tunnel uncovered: from outside it reads as a dark notch in the rock
                if (Vector2.Distance(new Vector2(MapGrid.CellX(c.x), MapGrid.CellZ(c.y)), data.mouth) < (_arch ? 2.5f : 4.5f)) continue;
                float x = MapGrid.CellX(c.x) + ((float)rng.NextDouble() - 0.5f) * 0.8f;
                float z = MapGrid.CellZ(c.y) + ((float)rng.NextDouble() - 0.5f) * 0.8f;
                // higher towards the middle of the chamber
                float dist = Vector2.Distance(new Vector2(x, z), data.center);
                float scale = Mathf.Lerp(3.2f, 2.3f, Mathf.Clamp01(dist / 9f)) + (float)rng.NextDouble() * 0.5f;
                var rock = world.SpawnProp("RockBig", new Vector3(x, 0f, z), (float)rng.NextDouble() * 360f, scale, transform);
                if (rock == null) continue;
                rock.name = "Techo";
                foreach (var o in rock.GetComponentsInChildren<WorldObstacle>(true)) Destroy(o);
                rock.transform.position += Vector3.up * Mathf.Lerp(0.9f, 0.3f, Mathf.Clamp01(dist / 9f));
                _roof.Add(rock);
            }
            if (!_arch) BuildMouth();
            _built = true;
        }

        // The opening: a long rock laid across it as a lintel, and darkness behind, facing the camera, so from
        // outside it reads as a hole into the mountain.
        void BuildMouth()
        {
            Vector2 o = data.outward;
            Vector2 side = new Vector2(-o.y, o.x);
            Vector3 m = new Vector3(data.mouth.x, 0f, data.mouth.y);
            var lintel = world.SpawnProp("RockBig", m - new Vector3(o.x, 0f, o.y) * 0.6f + Vector3.up * 1.9f,
                                         Mathf.Atan2(side.x, side.y) * Mathf.Rad2Deg + 90f, 1f, transform);
            if (lintel != null)
            {
                lintel.name = "Dintel";
                foreach (var ob in lintel.GetComponentsInChildren<WorldObstacle>(true)) Destroy(ob);
                lintel.transform.localScale = new Vector3(3.6f, 1.5f, 1.8f);
                _roof.Add(lintel);
            }

            var hole = GameObject.CreatePrimitive(PrimitiveType.Quad);
            hole.name = "Oscuridad de la cueva";
            Destroy(hole.GetComponent<Collider>());
            hole.transform.SetParent(transform, false);
            var cam = Camera.main;
            Vector3 toCam = cam != null ? -cam.transform.forward : new Vector3(-0.6f, 0.5f, -0.6f);
            Vector3 flat = new Vector3(toCam.x, 0f, toCam.z).normalized;
            hole.transform.position = m - new Vector3(o.x, 0f, o.y) * 1.4f + Vector3.up * 1.25f;
            hole.transform.rotation = Quaternion.LookRotation(-flat, Vector3.up);
            hole.transform.localScale = new Vector3(4.2f, 2.6f, 1f);
            // same toon shader as the rocks (so it fades with the island and the fog like everything else), almost black
            Material mat = null;
            var toon = Shader.Find("BrumaPx/Diorama/PPToon");
            if (toon != null)
            {
                mat = new Material(toon);
                if (mat.HasProperty("_OutlineTexels")) mat.SetFloat("_OutlineTexels", 0f);
                if (mat.HasProperty("_CastShadow")) mat.SetFloat("_CastShadow", 0f);
            }
            else
            {
                var sh = Shader.Find("Universal Render Pipeline/Unlit");
                if (sh != null) mat = new Material(sh);
            }
            if (mat != null)
            {
                mat.SetColor("_BaseColor", new Color(0.055f, 0.045f, 0.04f, 1f));
                hole.GetComponent<MeshRenderer>().sharedMaterial = mat;
            }
            hole.GetComponent<MeshRenderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            _roof.Add(hole);
        }

        // A few dim violet glows (Bruma pustules on the walls), the only light inside besides the hero's own.
        void BuildGlows()
        {
            var rng = new System.Random(data.markerId.GetHashCode() ^ 3301);
            int made = 0;
            for (int i = 0; i < data.cells.Count && made < 4; i++)
            {
                var c = data.cells[(i * 7 + 3) % data.cells.Count];
                if (data.mouthCells.Contains(c)) continue;
                // only cells against the wall
                if (!MapGrid.IsBlockedId(MapGrid.IdAt(c.x + 1, c.y)) && !MapGrid.IsBlockedId(MapGrid.IdAt(c.x - 1, c.y))
                    && !MapGrid.IsBlockedId(MapGrid.IdAt(c.x, c.y + 1)) && !MapGrid.IsBlockedId(MapGrid.IdAt(c.x, c.y - 1))) continue;
                if (rng.NextDouble() < 0.35) continue;
                var g = new GameObject("Brillo de Bruma");
                g.transform.SetParent(transform, false);
                g.transform.position = new Vector3(MapGrid.CellX(c.x), 0f, MapGrid.CellZ(c.y));
                var l = g.AddComponent<PixelLight>();
                l.offset = new Vector3(0f, 0.6f, 0f);
                l.radius = 3.2f;
                l.color = new Color(0.55f, 0.42f, 0.85f, 1f);
                l.intensity = 0.8f;
                l.flicker = 0.15f;
                l.countsForVisibility = false;
                if (world.glow != null)
                {
                    var bulb = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                    Destroy(bulb.GetComponent<Collider>());
                    bulb.transform.SetParent(g.transform, false);
                    bulb.transform.localPosition = new Vector3(0f, 0.35f, 0f);
                    bulb.transform.localScale = new Vector3(0.35f, 0.28f, 0.35f);
                    bulb.GetComponent<MeshRenderer>().sharedMaterial = world.glow;
                }
                made++;
            }
        }

        // ------------------------------------------------------------------------------------------ the dressing

        static bool CaveAt(float x, float z) { return MapGrid.IdAtWorld(x, z) == MapGrid.CaveId; }

        // Every sample of a ring of radius r around p (and p itself) stands on a cave cell.
        static bool Room(Vector2 p, float r)
        {
            if (!CaveAt(p.x, p.y)) return false;
            for (int k = 0; k < 8; k++)
            {
                float a = k * Mathf.PI * 0.25f;
                if (!CaveAt(p.x + Mathf.Cos(a) * r, p.y + Mathf.Sin(a) * r)) return false;
            }
            return true;
        }

        static bool AgainstWall(Vector2Int c)
        {
            return MapGrid.IsBlockedId(MapGrid.IdAt(c.x + 1, c.y)) || MapGrid.IsBlockedId(MapGrid.IdAt(c.x - 1, c.y))
                || MapGrid.IsBlockedId(MapGrid.IdAt(c.x, c.y + 1)) || MapGrid.IsBlockedId(MapGrid.IdAt(c.x, c.y - 1));
        }

        static bool NextToPool(Vector2Int c)
        {
            return MapGrid.IdAt(c.x + 1, c.y) == 4 || MapGrid.IdAt(c.x - 1, c.y) == 4 || MapGrid.IdAt(c.x, c.y + 1) == 4 || MapGrid.IdAt(c.x, c.y - 1) == 4;
        }

        readonly List<Vector2> _taken = new List<Vector2>();

        bool Free(Vector2 p, float r)
        {
            for (int i = 0; i < _taken.Count; i++) if ((_taken[i] - p).sqrMagnitude < r * r) return false;
            return true;
        }

        GameObject Put(string key, Vector2 p, float yaw, float scale, bool roof = false)
        {
            var go = world.SpawnProp(key, new Vector3(p.x, 0f, p.y), yaw, scale, transform);
            if (go == null) return null;
            _taken.Add(p);
            if (roof) _roof.Add(go);
            return go;
        }

        PixelLight Light(Transform t, float y, float radius, Color c, float intensity, float flicker)
        {
            var l = t.gameObject.AddComponent<PixelLight>();
            l.offset = new Vector3(0f, y, 0f);
            l.radius = radius;
            l.color = c;
            l.intensity = intensity;
            l.flicker = flicker;
            l.countsForVisibility = false;
            return l;
        }

        void BuildDressing()
        {
            var rng = new System.Random(data.markerId.GetHashCode() ^ 5113);
            Vector2 o = data.outward, side = new Vector2(-o.y, o.x);
            float outYaw = Mathf.Atan2(-o.x, -o.y) * Mathf.Rad2Deg;     // the props' fronts (-Z) look out of the cave
            Vector2 centre = data.center;
            Vector2 mouth = data.mouth;

            // the mouth and its threshold (the arch hides with the mound once the hero is inside)
            Put("BocaCueva", mouth, outYaw, 1f, true);
            Vector2 op = data.opening + o * 1.5f;
            for (int s = -1; s <= 1; s += 2)
            {
                Vector2 q = op + side * (4.6f * s);
                if (!MapGrid.BlockedAt(q.x, q.y)) Put("Empalados", q, outYaw + rng.Next(-15, 15), 1f);
            }
            Vector2 b1 = op + o * 1.5f + side * 1.4f, b2 = op + o * 4.5f - side * 2.2f;
            if (!MapGrid.BlockedAt(b1.x, b1.y)) Put("HuesosMonton", b1, rng.Next(0, 360), 1f);
            if (!MapGrid.BlockedAt(b2.x, b2.y)) Put("Restos", b2, outYaw + 160f, 1f);

            // the king's nest where he rests, his hoard behind it (away from the mouth), spawn at the pool's edge
            Put("NidoSapo", centre, rng.Next(0, 360), 1f);
            _taken.Add(centre);
            for (int k = 0; k < 10; k++)
            {
                float a = (k % 2 == 0 ? 1 : -1) * (k / 2) * 25f * Mathf.Deg2Rad;
                Vector2 dir = new Vector2(-o.x * Mathf.Cos(a) + o.y * Mathf.Sin(a), -o.y * Mathf.Cos(a) - o.x * Mathf.Sin(a));
                Vector2 q = centre + dir * 4.8f;
                if (!Room(q, 1.8f) || !Free(q, 3.5f)) continue;
                var hoard = Put("Botin", q, outYaw + rng.Next(-20, 20), 1f);
                if (hoard != null)
                {
                    var sr = hoard.AddComponent<Searchable>();
                    sr.displayName = "Botín del Rey Sapo";
                    sr.what = "el botín";
                    sr.table = "cofre";
                    sr.radius = 2.0f;
                    Light(hoard.transform, 0.8f, 2.4f, new Color(0.85f, 0.7f, 0.4f, 1f), 0.35f, 0.1f);
                }
                break;
            }
            int eggs = 0;
            foreach (var c in data.cells)
            {
                if (eggs >= 3) break;
                if (MapGrid.IdAt(c.x, c.y) != MapGrid.CaveId || !NextToPool(c)) continue;
                Vector2 q = new Vector2(MapGrid.CellX(c.x), MapGrid.CellZ(c.y));
                if (!Free(q, 4f)) continue;
                var g = Put("Huevos", q, rng.Next(0, 360), 0.9f + (float)rng.NextDouble() * 0.3f);
                if (g != null) { Light(g.transform, 0.3f, 1.6f, new Color(0.5f, 0.75f, 0.35f, 1f), 0.35f, 0.2f); eggs++; }
            }

            // pillars in the open middle of the hall, stalagmites and Bruma mushrooms along the walls
            var cells = new List<Vector2Int>(data.cells);
            for (int i = cells.Count - 1; i > 0; i--) { int j = rng.Next(i + 1); var t = cells[i]; cells[i] = cells[j]; cells[j] = t; }
            int pillars = 0, stal = 0, shrooms = 0, bones = 0, remains = 0;
            foreach (var c in cells)
            {
                if (MapGrid.IdAt(c.x, c.y) != MapGrid.CaveId || data.mouthCells.Contains(c)) continue;
                Vector2 q = new Vector2(MapGrid.CellX(c.x), MapGrid.CellZ(c.y));
                float dMouth = Vector2.Distance(q, mouth);
                bool wall = AgainstWall(c);
                if (!wall && pillars < 3 && dMouth > 9f && Vector2.Distance(q, centre) > 6f && Room(q, 2.6f) && Free(q, 7f))
                {
                    Put("Columna", q, rng.Next(0, 360), 0.85f + (float)rng.NextDouble() * 0.3f);
                    pillars++;
                    continue;
                }
                if (wall && stal < 10 && dMouth > 6f && Free(q, 4f))
                {
                    Put("Estalagmitas", q, rng.Next(0, 360), 0.8f + (float)rng.NextDouble() * 0.5f);
                    stal++;
                    continue;
                }
                if (wall && shrooms < 9 && dMouth > 5f && Free(q, 3f))
                {
                    var g = Put("HongosBruma", q, rng.Next(0, 360), 1f + (float)rng.NextDouble() * 0.5f);
                    if (g != null)
                    {
                        Light(g.transform, 0.5f, 3.4f, new Color(0.55f, 0.42f, 0.85f, 1f), 0.8f, 0.15f);
                        shrooms++;
                    }
                    continue;
                }
            }
            // bones and remains: most of them in the larder, a few in the hall and the tunnel
            foreach (var c in cells)
            {
                if (bones >= 9 && remains >= 5) break;
                if (MapGrid.IdAt(c.x, c.y) != MapGrid.CaveId || data.mouthCells.Contains(c)) continue;
                Vector2 q = new Vector2(MapGrid.CellX(c.x), MapGrid.CellZ(c.y)) + new Vector2((float)rng.NextDouble() - 0.5f, (float)rng.NextDouble() - 0.5f);
                bool inLarder = data.hasLarder && Vector2.Distance(q, data.larder) < LarderX;
                if (!inLarder && rng.NextDouble() < 0.6) continue;
                if (!Room(q, 1f) || !Free(q, 2.2f)) continue;
                if (bones < 9 && (remains >= 5 || rng.NextDouble() < 0.6)) { Put("HuesosMonton", q, rng.Next(0, 360), 0.9f + (float)rng.NextDouble() * 0.4f); bones++; }
                else if (remains < 5) { Put("Restos", q, rng.Next(0, 360), 1f); remains++; }
            }
        }

        public bool Contains(Vector3 p) { return Inside(data, p); }

        /// <summary>True when the point falls inside the bounds of any lair (for the scatter: no reeds in the cave pool).</summary>
        public static bool InAnyLair(float x, float z)
        {
            int c = MapGrid.ColOf(x), r = MapGrid.RowOf(z);
            for (int i = 0; i < Lairs.Count; i++)
            {
                var d = Lairs[i];
                if (c >= d.cMin && c <= d.cMax && r >= d.rMin && r <= d.rMax) return true;
            }
            return false;
        }

        /// <summary>True when the point stands on a cell of this lair.</summary>
        public static bool Inside(Data d, Vector3 p)
        {
            if (d == null) return false;
            int c = MapGrid.ColOf(p.x), r = MapGrid.RowOf(p.z);
            return c >= d.cMin && c <= d.cMax && r >= d.rMin && r <= d.rMax && MapGrid.IdAt(c, r) == MapGrid.CaveId;
        }

        // The roof fades instead of popping (session of 2026-12-16): on the threshold it turns half see-through, so
        // the arch and the mound never hide the hero in the tunnel, and inside it dissolves over a fraction of a
        // second before it is switched off. Crossing the edge of a cell back and forth no longer flickers it: the
        // inside state only changes once the new answer has held for a moment.
        const float ThresholdReach = 3.5f, ThresholdCut = 0.55f, FadeSpeed = 3.5f, SettleTime = 0.15f;
        static readonly int CutId = Shader.PropertyToID("_Cut");
        bool _raw;
        float _rawTime, _fade, _applied = -1f;
        readonly List<Renderer> _roofRenderers = new List<Renderer>();
        readonly List<WorldProp> _roofProps = new List<WorldProp>();
        MaterialPropertyBlock _block;

        void CollectRoof()
        {
            _roofRenderers.Clear();
            _roofProps.Clear();
            foreach (var go in _roof)
            {
                if (go == null) continue;
                var prop = go.GetComponentInChildren<WorldProp>(true);
                if (prop != null) { _roofProps.Add(prop); continue; }      // a prop fades itself (ExternalCut)
                _roofRenderers.AddRange(go.GetComponentsInChildren<Renderer>(true));
            }
        }

        void ApplyRoof(float f)
        {
            if (Mathf.Abs(f - _applied) < 0.001f) return;
            _applied = f;
            bool show = f < 0.999f;
            for (int i = 0; i < _roof.Count; i++)
                if (_roof[i] != null && _roof[i].activeSelf != show) _roof[i].SetActive(show);
            if (!show) return;
            for (int i = 0; i < _roofProps.Count; i++) if (_roofProps[i] != null) _roofProps[i].ExternalCut = f;
            if (_block == null) _block = new MaterialPropertyBlock();
            for (int i = 0; i < _roofRenderers.Count; i++)
            {
                var r = _roofRenderers[i];
                if (r == null) continue;
                r.GetPropertyBlock(_block);
                _block.SetFloat(CutId, f);
                r.SetPropertyBlock(_block);
            }
        }

        /// <summary>
        /// Inside for the hero: his cell, or one within <paramref name="margin"/> of him, is a cell of the lair. The
        /// invisible wall stands half a metre into the blocked cells, so along the cave walls the hero's centre
        /// can be on a rock cell while he is plainly inside; the strict cell test then made the roof come back.
        /// </summary>
        static bool InsideLoose(Data d, Vector3 p, float margin)
        {
            if (Inside(d, p)) return true;
            for (int k = 0; k < 8; k++)
            {
                float a = k * Mathf.PI / 4f;
                if (Inside(d, p + new Vector3(Mathf.Cos(a) * margin, 0f, Mathf.Sin(a) * margin))) return true;
            }
            return false;
        }

        void Update()
        {
            if (!_built) return;
            if (_hero == null)
            {
                var h = DioramaHeroCache.Hero;
                if (h == null) return;
                _hero = h;
                CollectRoof();
            }
            bool raw = InsideLoose(data, _hero.position, 0.6f);
            if (raw != _raw) { _raw = raw; _rawTime = 0f; }
            else _rawTime += Time.deltaTime;
            if (_raw != _inside && _rawTime >= SettleTime)
            {
                _inside = _raw;
                _insideCount += _inside ? 1 : -1;
            }
            float near = Vector2.Distance(new Vector2(_hero.position.x, _hero.position.z), data.mouth);
            float target = _inside ? 1f : (near < ThresholdReach ? ThresholdCut : 0f);
            _fade = Mathf.MoveTowards(_fade, target, Time.deltaTime * FadeSpeed);
            ApplyRoof(_fade);
            DayNightWeather.CaveDarknessTarget = _insideCount > 0 ? 1f : 0f;
        }
    }
}
