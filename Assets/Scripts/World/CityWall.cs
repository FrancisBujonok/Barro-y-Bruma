using System.Collections.Generic;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// The wall of the city, seen from outside (claude/edificios.md, "Muralla", Francis 2026-12-28: where the map cannot
    /// be crossed, the wall has to be seen). The cells 'u' of the map say where it stands and block the way; this lays
    /// the Blender stretches over the sides of those cells that look at walkable ground to the south or to the west (the
    /// two sides the camera sees), with round towers between them, a tower in the inner corner, broken ends where it
    /// meets the cliffs, and the great gate, shut, beside the marker that ends the chapter.
    /// It does not go with the chunks: it is long, and past the edge of the fog its material still shows as a dark shape
    /// (_Far in PPToonTex), so it is kept a little further than they are.
    /// </summary>
    public static class CityWall
    {
        sealed class Stretch
        {
            public string prop;
            public Vector3 at;
            public float yaw;
            public Vector3 scale = Vector3.one;
            public GameObject go;
        }

        const float Near = 40f, Far = 52f, Module = 8f, GateHalf = 8f;
        const int TowerEvery = 4;
        /// <summary>The face of the wall stands where MapGrid stops the hero: half a metre inside the blocked cell.</summary>
        const float Inset = 0.5f;

        static readonly List<Stretch> All = new List<Stretch>();
        static readonly List<Vector3> Clear = new List<Vector3>();
        static readonly Dictionary<string, GameObject> Prefabs = new Dictionary<string, GameObject>();
        static Transform _root;
        static float _lookAt;

        /// <summary>x, z, radius: where the scatter of the map stays away (the foot of the wall and the forecourt).</summary>
        public static List<Vector3> Clearings { get { return Clear; } }

        /// <summary>Where the gate stands, on its threshold (zero without a wall).</summary>
        public static Vector3 GateAt { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            All.Clear();
            Clear.Clear();
            Prefabs.Clear();
            _root = null;
            _lookAt = 0f;
            GateAt = Vector3.zero;
        }

        /// <summary>The paved street: from the south entrance of Cenizal through the square to the gate.</summary>
        public static bool Paved(float x, float z, byte id)
        {
            if (id == 5) return x > 230f && z > 110f;
            // the square itself, around the well, out of round
            float dx = (x - 240f) / 9.5f, dz = (z - 128f) / 7.5f;
            float d = dx * dx + dz * dz;
            if (d < 1f) return true;
            // between the gateway and the square, and up to where the road goes on
            return x > 236f && x < 248f && z > 118f && z < 135f;
        }

        // ------------------------------------------------------------------------------------------ the plan

        static bool Wall(int c, int r) { return MapGrid.InBounds(c, r) && MapGrid.IdAt(c, r) == MapGrid.WallId; }
        static bool Open(int c, int r) { return MapGrid.InBounds(c, r) && !MapGrid.IsBlockedId(MapGrid.IdAt(c, r)); }

        /// <summary>Reads the wall cells of the loaded map and works out every stretch (MapWorld.Awake).</summary>
        public static void Plan(MapWorld world)
        {
            ResetStatics();
            _root = new GameObject("Muralla").transform;
            _root.SetParent(world.transform, false);

            MapMarker end = null;
            foreach (var m in MapGrid.File.markers)
                if (m.type == "salida" && m.label != null && m.label.ToLowerInvariant().Contains("mite")) end = m;

            // runs of faces: towards the west (one column, going north to south) and towards the south (one row)
            var runs = new List<Vector4>();      // kind (0 west, 1 south), plane, from, to  (along z or x, from < to)
            for (int c = 0; c < MapGrid.Cols; c++)
                for (int r = 0; r < MapGrid.Rows; r++)
                {
                    if (!Wall(c, r) || !Open(c - 1, r)) continue;
                    int r1 = r;
                    while (Wall(c, r1 + 1) && Open(c - 1, r1 + 1)) r1++;
                    runs.Add(new Vector4(0f, MapGrid.XMin + c * MapGrid.Cell + Inset, MapGrid.CellZ(r1) - 1f, MapGrid.CellZ(r) + 1f));
                    r = r1;
                }
            for (int r = 0; r < MapGrid.Rows; r++)
                for (int c = 0; c < MapGrid.Cols; c++)
                {
                    if (!Wall(c, r) || !Open(c, r + 1)) continue;
                    int c1 = c;
                    while (Wall(c1 + 1, r) && Open(c1 + 1, r + 1)) c1++;
                    runs.Add(new Vector4(1f, MapGrid.ZMax - (r + 1) * MapGrid.Cell + Inset, MapGrid.CellX(c) - 1f, MapGrid.CellX(c1) + 1f));
                    c = c1;
                }
            if (runs.Count == 0) return;

            // the gate goes on the run closest to the marker of the end of the chapter
            int gateRun = -1;
            float gateAlong = 0f, best = 14f;
            if (end != null)
                for (int i = 0; i < runs.Count; i++)
                {
                    bool west = runs[i].x < 0.5f;
                    float along = west ? end.z : end.x, off = Mathf.Abs((west ? end.x : end.z) - runs[i].y);
                    if (along < runs[i].z + GateHalf || along > runs[i].w - GateHalf || off > best) continue;
                    best = off;
                    gateRun = i;
                    gateAlong = along;
                }

            for (int i = 0; i < runs.Count; i++)
            {
                bool west = runs[i].x < 0.5f;
                float plane = runs[i].y, a = runs[i].z, b = runs[i].w;
                bool cornerA = Corner(west, plane, a, true), cornerB = Corner(west, plane, b, false);
                // the run ends against the other arm of the wall, or against the cliffs, where it breaks off
                if (cornerA) a -= Inset; else { Broken(west, plane, a, true); a += Module; }
                if (cornerB) b += Inset; else { Broken(west, plane, b, false); b -= Module; }
                if (i == gateRun)
                {
                    Put("MurallaPuerta", west, plane, gateAlong, 1f);
                    GateAt = west ? new Vector3(plane, 0f, gateAlong) : new Vector3(gateAlong, 0f, plane);
                    Vector3 front = west ? Vector3.left : Vector3.back;
                    Vector3 q = GateAt + front * 5f;
                    Clear.Add(new Vector3(q.x, q.z, 8f));
                    Fill(west, plane, a, gateAlong - GateHalf, i * 31);
                    Fill(west, plane, gateAlong + GateHalf, b, i * 31 + 7);
                }
                else Fill(west, plane, a, b, i * 31);
                if (west && cornerB)
                {
                    // round tower in the inner corner, where the two arms meet
                    foreach (var o in runs)
                        if (o.x > 0.5f && Mathf.Abs(o.w - plane) < 2f)
                            All.Add(new Stretch { prop = "MurallaTorre", at = new Vector3(plane - 0.2f, 0f, o.y - 1.5f), yaw = 0f });
                }
                for (float s = runs[i].z; s <= runs[i].w; s += 3f)
                    Clear.Add(west ? new Vector3(plane, s, 3.4f) : new Vector3(s, plane, 3.4f));
            }
        }

        // does the run end against the other arm of the wall?
        static bool Corner(bool west, float plane, float end, bool low)
        {
            float beyond = end + (low ? -1f : 1f);
            // one cell out from the face, past the end: wall there means an inner corner
            float x = west ? plane - 1.5f : beyond, z = west ? beyond : plane - 1.5f;
            return MapGrid.IdAtWorld(x, z) == MapGrid.WallId;
        }

        static void Put(string prop, bool west, float plane, float along, float stretch)
        {
            // the props look south (-z) and run along x; turned 90 degrees they look west and their +x runs to the south
            All.Add(new Stretch
            {
                prop = prop,
                at = west ? new Vector3(plane, 0f, along) : new Vector3(along, 0f, plane),
                yaw = west ? 90f : 0f,
                scale = new Vector3(stretch, 1f, 1f)
            });
        }

        // a ruined end: the model comes down on its -x side
        static void Broken(bool west, float plane, float end, bool low)
        {
            float along = end + (low ? Module * 0.5f : -Module * 0.5f);
            bool down = west ? !low : low;             // is the free end on the model's -x?
            Put("MurallaFin", west, plane, along, down ? 1f : -1f);
        }

        static void Fill(bool west, float plane, float a, float b, int seed)
        {
            float len = b - a;
            if (len < 1f) return;
            int n = Mathf.Max(1, Mathf.RoundToInt(len / Module));
            float step = len / n;
            string last = "";
            for (int k = 0; k < n; k++)
            {
                float along = a + (k + 0.5f) * step;
                float h = Mathf.Abs(Mathf.Sin((along + seed) * 12.9898f + plane * 78.233f)) * 43758.5453f;
                h -= Mathf.Floor(h);
                string kind = h < 0.45f ? "MurallaTramoA" : (h < 0.72f ? "MurallaTramoB" : "MurallaTramoC");
                if (kind == last && kind != "MurallaTramoA") kind = "MurallaTramoA";
                last = kind;
                Put(kind, west, plane, along, step / Module);
                if (k > 0 && k % TowerEvery == 2 && k < n - 1)
                {
                    float t = a + k * step;
                    All.Add(new Stretch { prop = "MurallaTorre", at = west ? new Vector3(plane, 0f, t) : new Vector3(t, 0f, plane), yaw = west ? 90f : 0f });
                }
            }
        }

        // ------------------------------------------------------------------------------------------ streaming

        /// <summary>Builds what comes near the hero and puts away what is left behind (MapWorld.Update).</summary>
        public static void Stream(Vector3 hero, bool wide)
        {
            if (All.Count == 0 || _root == null || Time.unscaledTime < _lookAt) return;
            _lookAt = Time.unscaledTime + 0.3f;
            for (int i = 0; i < All.Count; i++)
            {
                var s = All[i];
                float dx = s.at.x - hero.x, dz = s.at.z - hero.z, d = Mathf.Sqrt(dx * dx + dz * dz);
                if (s.go == null)
                {
                    if (d < Near + (wide ? 20f : 0f)) s.go = Build(s);
                    continue;
                }
                bool on = d < Far + (wide ? 20f : 0f);
                if (s.go.activeSelf != on) s.go.SetActive(on);
            }
        }

        static GameObject Build(Stretch s)
        {
            GameObject prefab;
            if (!Prefabs.TryGetValue(s.prop, out prefab)) { prefab = Resources.Load<GameObject>("Props/" + s.prop); Prefabs[s.prop] = prefab; }
            if (prefab == null) return null;
            var go = Object.Instantiate(prefab, s.at, Quaternion.Euler(0f, s.yaw, 0f), _root);
            go.name = s.prop;
            go.transform.localScale = s.scale;
            // hitboxes are square to the map: turned with the piece, and as wide as it was stretched
            bool turned = Mathf.Abs(Mathf.Sin(s.yaw * Mathf.Deg2Rad)) > 0.7f;
            foreach (var o in go.GetComponentsInChildren<WorldObstacle>(true))
                if (o.kind == WorldObstacle.Kind.Box)
                {
                    var h = new Vector2(o.halfSize.x * Mathf.Abs(s.scale.x), o.halfSize.y);
                    o.halfSize = turned ? new Vector2(h.y, h.x) : h;
                }
            return go;
        }
    }
}
