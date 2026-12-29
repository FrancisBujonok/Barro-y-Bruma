using System;
using System.Collections.Generic;
using System.Reflection;
using BrumaPx.Characters;
using BrumaPx.Data;
using BrumaPx.Dialogue;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// Builds the chapter world from the map JSON while the game runs: the ground shader reads the terrain, and each
    /// 16 m chunk is generated the first time the hero gets near (trees, rocks and ruins by terrain type, then the
    /// things the markers ask for: enemies, loot, refuges, NPCs, points of interest). Chunks far from the hero are
    /// switched off, like the old ChunkStreamer did. Prototype: everything is placeholder art.
    /// </summary>
    public sealed class MapWorld : MonoBehaviour
    {
        [Serializable]
        public sealed class Entry
        {
            public string key;
            public GameObject prefab;
        }

        public TextAsset mapJson;
        public Transform chunkRoot;
        public float activateRadius = 26f;
        public Entry[] prefabs;
        public Material wood, woodDark, glow, stone;
        public ItemDef[] items;
        public ArmorDef[] armors;

        const float ChunkSize = 16f;

        readonly Dictionary<string, GameObject> _prefabs = new Dictionary<string, GameObject>();
        readonly Dictionary<Vector2Int, Transform> _chunks = new Dictionary<Vector2Int, Transform>();
        readonly List<ChunkInfo> _chunkList = new List<ChunkInfo>();
        readonly Dictionary<Vector2Int, List<MapMarker>> _byChunk = new Dictionary<Vector2Int, List<MapMarker>>();
        readonly List<Vector3> _clear = new List<Vector3>();   // x, z, radius where scatter must stay away
        readonly List<Vector3> _big = new List<Vector3>();     // big props already placed
        readonly List<Vector2> _signs = new List<Vector2>();   // milestones and signposts already placed
        readonly List<MapMarker> _zones = new List<MapMarker>();
        readonly List<MapMarker> _exits = new List<MapMarker>();
        readonly Dictionary<string, int> _prendaIndex = new Dictionary<string, int>();

        Transform _hero;
        Texture2D _tex;
        string _zoneName = string.Empty;
        bool _first = true;
        int _chunkMinX, _chunkMaxX, _chunkMinZ, _chunkMaxZ;

        // Temporary test switch (F8): no fog island, so the whole screen can be looked at. Not for the final game.
        public static bool FreeView;
        const float FreeViewRadius = 34f;
        Transform _mistLow, _mistHigh;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetFreeView() { FreeView = false; }

        void HandleFreeViewKey()
        {
            if (!BrumaPx.Player.DioramaInput.TestKey(UnityEngine.InputSystem.Key.F8)) return;   // test key: editor and development builds only
            FreeView = !FreeView;
            BrumaPx.Rendering.PixelDioramaRig.NoIsland = FreeView;
            if (_mistLow == null) { var g = GameObject.Find("Mist Low"); if (g != null) _mistLow = g.transform; }
            if (_mistHigh == null) { var g = GameObject.Find("Mist High"); if (g != null) _mistHigh = g.transform; }
            if (_mistLow != null) _mistLow.gameObject.SetActive(!FreeView);
            if (_mistHigh != null) _mistHigh.gameObject.SetActive(!FreeView);
            Banner(FreeView ? "Vista libre: niebla apagada (F8)" : "Niebla activada (F8)", 2.5f);
        }

        static string _banner = string.Empty;
        static float _bannerUntil;

        /// <summary>The banner while it is shown (the pixel HUD turns it into a notice), else empty.</summary>
        /// <summary>Where the hero stands and how many chunks are on (F1 in the editor and development builds).</summary>
        public static string DebugLine = string.Empty;

        public static string BannerText { get { return Time.unscaledTime < _bannerUntil ? _banner : string.Empty; } }
        /// <summary>The name of the place the hero is in (empty until he reaches one).</summary>
        public static string ZoneName { get { return Current != null ? Current._zoneName : string.Empty; } }

        /// <summary>The world being played (for loot rolls from furniture).</summary>
        public static MapWorld Current { get; private set; }

        // One of the coats of the other backgrounds (never the one he came with).
        static ArmorDef AnyCoat(System.Random rng)
        {
            var cat = Save.SaveCatalog.Instance;
            if (cat == null) return null;
            var own = HeroOrigin.StartingCoat;
            var coats = new List<ArmorDef>();
            foreach (var a in cat.armors) if (a != null && a.Slot == ArmorSlot.Abrigo && a != own) coats.Add(a);
            coats.Sort((a, b) => string.CompareOrdinal(a.Id, b.Id));
            return coats.Count > 0 ? coats[rng.Next(coats.Count)] : null;
        }

        /// <summary>
        /// What a piece of furniture holds, by loot table; the seed comes from where it stands, so it is always the
        /// same. Tables: cofre, armario, estante, despensa, botica, medico, tumba, and barril / cajon / canasto (the
        /// rest). The hero's Percepción makes every chance a little better or worse (HeroOrigin.Luck).
        /// </summary>
        public static void RollLoot(string table, int seed, List<KeyValuePair<ItemDef, int>> items, out ArmorDef armor)
        {
            armor = null;
            var w = Current;
            if (w == null || w.items == null) return;
            var rng = new System.Random(seed);
            double r = rng.NextDouble() / HeroOrigin.Luck;
            System.Action<string, int> add = (n, c) => { var it = w.Item(n); if (it != null && c > 0) items.Add(new KeyValuePair<ItemDef, int>(it, c)); };
            string[] healing = { "Venda", "Unguento", "Tonico", "Tintura", "HierbaSeca" };
            switch (table)
            {
                case "cofre":
                    add(healing[rng.Next(healing.Length)], 1);
                    add(healing[rng.Next(healing.Length)], 1 + rng.Next(2));
                    if (r < 0.12 && w.armors != null && w.armors.Length > 0) armor = w.armors[rng.Next(w.armors.Length)];
                    break;
                case "armario":
                    if (r < 0.35 && w.armors != null && w.armors.Length > 0) armor = w.armors[rng.Next(w.armors.Length)];
                    else if (r < 0.7) add("Venda", 1);
                    else if (r < 0.9) armor = AnyCoat(rng);
                    break;
                case "estante":
                    if (r < 0.55) { int k = rng.Next(3); add(k == 0 ? "Tintura" : (k == 1 ? "HierbaSeca" : "Unguento"), k == 1 ? 2 : 1); }
                    break;
                case "despensa":
                    if (r < 0.6) add("HierbaSeca", 1 + rng.Next(2));
                    break;
                case "botica":
                    if (r < 0.8) { int k = rng.Next(3); add(k == 0 ? "Tintura" : (k == 1 ? "Unguento" : "HierbaSeca"), k == 2 ? 2 : 1); }
                    if (r < 0.3) add("Tonico", 1);
                    break;
                case "medico":
                    add("Tintura", 1);
                    add("Tonico", 1);
                    break;
                case "agua_lago":
                    // the doctor's flask filled at the Lago Hondo (the empty one is used up by Stage6)
                    {
                        var it = Merchants.Item("agua_lago");
                        if (it != null) items.Add(new KeyValuePair<ItemDef, int>(it, 1));
                    }
                    break;
                case "reysapo":
                    // the remains of the Rey Sapo (stage 5): its gland, for the healer, and its hide, for a smith
                    foreach (var id in new[] { "glandula_sapo", "cuero_sapo" })
                    {
                        var it = Merchants.Item(id);
                        if (it != null) items.Add(new KeyValuePair<ItemDef, int>(it, 1));
                    }
                    break;
                case "comerciante":
                    add("Venda", 1 + rng.Next(2));
                    add(healing[rng.Next(healing.Length)], 1);
                    break;
                case "ofrendas":
                    if (r < 0.5) add("Tintura", 1);
                    else if (r < 0.7) add("HierbaSeca", 2);
                    break;
                case "tumba":
                    // what was buried with them, or left on top
                    if (r < 0.2) add("Tintura", 1);
                    else if (r < 0.45) add("HierbaSeca", 1 + rng.Next(2));
                    break;
                case "saqueador":
                    if (r < 0.3) add("Venda", 1);
                    else if (r < 0.45) add("HierbaSeca", 1);
                    break;
                case "ballestero":
                    if (r < 0.2) add("Tonico", 1);
                    else if (r < 0.4) add("Venda", 1);
                    break;
                default:
                    if (r < 0.4) { if (rng.Next(2) == 0) add("HierbaSeca", 1 + rng.Next(2)); else add("Venda", 1); }
                    break;
            }
            // the same item twice (a chest) becomes one stack
            for (int i = items.Count - 1; i > 0; i--)
                for (int j = 0; j < i; j++)
                    if (items[j].Key == items[i].Key)
                    {
                        items[j] = new KeyValuePair<ItemDef, int>(items[j].Key, items[j].Value + items[i].Value);
                        items.RemoveAt(i);
                        break;
                    }
        }

        /// <summary>
        /// Coins in a piece of furniture or on a body, from the same seed as its loot (claude/capitulo-1-logica.md):
        /// a chest often, a wardrobe or shelf now and then, barrels and crates seldom, looters and crossbowmen
        /// most of the time. The doctor's table holds none.
        /// </summary>
        public static int RollCoins(string table, int seed)
        {
            var rng = new System.Random(seed ^ 0x5bd1e995);
            double r = rng.NextDouble() / HeroOrigin.Luck;
            switch (table)
            {
                case "cofre": return r < 0.6 ? 5 + rng.Next(10) : 0;
                case "armario": return r < 0.3 ? 2 + rng.Next(5) : 0;
                case "estante": return r < 0.2 ? 1 + rng.Next(4) : 0;
                case "botica": return r < 0.15 ? 2 + rng.Next(4) : 0;
                case "despensa": return r < 0.1 ? 1 + rng.Next(3) : 0;
                case "comerciante": return r < 0.7 ? 6 + rng.Next(10) : 0;
                case "ofrendas": return r < 0.5 ? 3 + rng.Next(6) : 0;
                case "tumba": return r < 0.6 ? 3 + rng.Next(7) : 0;
                case "saqueador": return r < 0.75 ? 3 + rng.Next(8) : 0;
                case "ballestero": return r < 0.75 ? 4 + rng.Next(9) : 0;
                case "medico": return 0;
                case "reysapo": return 10 + rng.Next(15);      // what its victims carried
                case "agua_lago": return 0;
                default: return r < 0.12 ? 1 + rng.Next(3) : 0;
            }
        }

        public static void Banner(string text, float seconds)
        {
            _banner = text;
            _bannerUntil = Time.unscaledTime + seconds;
        }

        // ------------------------------------------------------------------------------------------ setup

        void Awake()
        {
            Current = this;
            if (mapJson == null || !MapGrid.Load(mapJson.text))
            {
                Debug.LogError("MapWorld: no se pudo leer el mapa.");
                enabled = false;
                return;
            }

            foreach (var e in prefabs) if (e != null && e.prefab != null) _prefabs[e.key] = e.prefab;
            LoadRocks();
            LoadPlants();
            StartFireflies();

            // Boss lairs inside mountains are carved before the ground texture is made.
            CaveLair.CarveAll(MapGrid.File);
            // keep the boulders of the mountain edge (and trees) away from the openings, so they can be seen
            foreach (var lair in CaveLair.Lairs)
            {
                _clear.Add(new Vector3(lair.mouth.x, lair.mouth.y, 3.2f));
                _clear.Add(new Vector3(lair.opening.x, lair.opening.y, 3.6f));
            }
            MarkWaterDecks();
            MapGrid.Paved = CityWall.Paved;
            _tex = MapGrid.BuildTexture();
            Shader.SetGlobalTexture("_PP_MapTex", _tex);
            Shader.SetGlobalVector("_PP_MapInfo", new Vector4(MapGrid.XMin, MapGrid.ZMin, MapGrid.Cols, MapGrid.Rows));

            for (int i = chunkRoot.childCount - 1; i >= 0; i--) Destroy(chunkRoot.GetChild(i).gameObject);

            _chunkMinX = Mathf.RoundToInt(MapGrid.XMin / ChunkSize) + 1 - 1;
            _chunkMaxX = Mathf.RoundToInt(MapGrid.XMax / ChunkSize) - 1 + 1;
            _chunkMinZ = Mathf.RoundToInt(MapGrid.ZMin / ChunkSize);
            _chunkMaxZ = Mathf.RoundToInt(MapGrid.ZMax / ChunkSize);
            _chunkMinX = Mathf.FloorToInt((MapGrid.XMin + 8f) / ChunkSize);
            _chunkMaxX = Mathf.FloorToInt((MapGrid.XMax - 8f) / ChunkSize);
            _chunkMinZ = Mathf.FloorToInt((MapGrid.ZMin + 8f) / ChunkSize);
            _chunkMaxZ = Mathf.FloorToInt((MapGrid.ZMax - 8f) / ChunkSize);

            CityWall.Plan(this);          // the wall of the city along the 'u' cells (claude/edificios.md, "Muralla")
            foreach (var c in CityWall.Clearings) _clear.Add(c);

            int prenda = 0;
            var markers = new List<MapMarker>(MapGrid.File.markers);
            markers.AddRange(VillageHouses(MapGrid.File.markers));
            markers.AddRange(VillageThings());
            foreach (var m in markers)
            {
                var key = ChunkOf(m.x, m.z);
                List<MapMarker> list;
                if (!_byChunk.TryGetValue(key, out list)) { list = new List<MapMarker>(); _byChunk[key] = list; }
                list.Add(m);

                float r = ClearRadius(m);
                if (r > 0f) _clear.Add(new Vector3(m.x, m.z, r));
                // the graveyards of the two chapels run south of them: keep the trees out of the graves too
                string ll = (m.label ?? string.Empty).ToLowerInvariant();
                if (ll.Contains("capilla") && m.type == "poi") _clear.Add(new Vector3(m.x, m.z - 11f, 9.5f));
                if (ll.Contains("capilla") && m.type == "refugio") _clear.Add(new Vector3(m.x - 4f, m.z - 6.5f, 8f));
                // the rockslide stands where the road meets the cliffs: no edge boulders or trees over it
                Vector3 slide;
                if (ll.Contains("derrumbe") && m.type == "poi" && DerrumbeSpot(m, out slide)) _clear.Add(new Vector3(slide.x - 3f, slide.z, 8.5f));
                if (m.type == "zona") _zones.Add(m);
                if (m.type == "salida") _exits.Add(m);
                if (m.type == "prenda") _prendaIndex[m.id] = prenda++;
            }
        }

        // Cenizal's houses (Blender buildings), laid out around the square of the village marker. Encoded as
        // markers of type "casa" with label "Prefab|yaw|locked" so they stream with the chunks like the rest.
        static readonly string[] CenizalHouses =
        {
            // 2026-12-28: homes at 1.6 (stone 11.7 x 9.2 m, half-timbered 14.4 x 9.6 m), spaced again around the square
            "CasaEntramado|0|",          "0,12.5",
            "CasaPiedra|0|",             "-13,-1",
            "CasaPiedra|90|",            "17.4,6.5",
            "CasaEntramado|90|",         "17.4,-8.8",
            "CasaPiedra|0|locked",       "-17.8,-12",
            "CasaEntramado|0|",          "-29,-1",
            "CasaPiedra|0|locked",       "-31,12.5",
            "CasaEntramado|0|locked",    "-15.7,12.5",
        };

        // What stands about Cenizal (Blender props, tools/blender/cenizal_build.py): prefab, x, z, yaw. The square with
        // what is left of a market, the yards, and the strip along the wall where people wait for the gate to open.
        // Markers of type "cosa", so they stream with the chunks like the rest.
        static readonly string[] CenizalThings =
        {
            // the square
            "Farol,233.6,136.4,200", "Farol,248.7,130.5,180", "Farol,230.6,123.2,20",
            "Puesto,247.0,126.2,80", "Carro,231.9,127.4,95", "Bultos,234.2,134.6,20",
            "Avisos,245.9,122.6,40",
            // the yards
            "Tendedero,231.0,137.0,8", "Lenera,216.4,137.4,0", "Abrevadero,227.2,120.6,95",
            "Valla,206.5,122.6,0", "Valla,202.3,122.4,0", "VallaRota,198.2,125.0,80",
            "Valla,199.0,137.4,90", "Valla,214.2,150.4,0", "VallaRota,218.5,150.6,4", "Valla,232.0,150.4,0", "Valla,236.3,150.5,0",
            "Lenera,203.6,137.0,0", "CarroVacio,229.4,137.8,300",
            // along the road to the gate
            "Farol,243.0,150.6,330", "Farol,251.6,153.6,150", "Bultos,253.4,149.6,30", "Farol,257.2,164.6,320",
            // the lane under the wall
            "Carpa,262.6,146.2,30", "Bultos,260.4,148.6,70", "Brasero,260.6,143.4,0", "Carpa,263.2,139.6,60",
            "CarroVacio,261.6,133.6,75", "Bultos,263.6,131.4,10", "Tendedero,262.8,125.4,90", "Carpa,262.8,118.4,40",
            "Brasero,260.3,121.0,0", "Lenera,262.8,111.6,90", "VallaRota,259.6,108.6,10",
            // before the gate
            "Avisos,260.0,155.6,45", "Carro,257.4,168.6,130", "Bultos,260.8,169.8,20", "Brasero,262.9,157.0,0", "Brasero,262.9,169.0,0",
        };

        static List<MapMarker> VillageThings()
        {
            var list = new List<MapMarker>();
            var inv = System.Globalization.CultureInfo.InvariantCulture;
            for (int i = 0; i < CenizalThings.Length; i++)
            {
                var b = CenizalThings[i].Split(',');
                list.Add(new MapMarker { id = "cosa" + i, type = "cosa", x = float.Parse(b[1], inv), z = float.Parse(b[2], inv), label = b[0] + "|" + b[3], note = string.Empty });
            }
            return list;
        }

        static List<MapMarker> VillageHouses(IEnumerable<MapMarker> markers)
        {
            var list = new List<MapMarker>();
            foreach (var m in markers)
            {
                if (m.type != "aldea" || m.label == null || !m.label.ToLowerInvariant().Contains("cenizal")) continue;
                for (int i = 0; i < CenizalHouses.Length; i += 2)
                {
                    var o = CenizalHouses[i + 1].Split(',');
                    list.Add(new MapMarker
                    {
                        id = m.id + "_casa" + (i / 2 + 1),
                        type = "casa",
                        x = m.x + float.Parse(o[0], System.Globalization.CultureInfo.InvariantCulture),
                        z = m.z + float.Parse(o[1], System.Globalization.CultureInfo.InvariantCulture),
                        label = CenizalHouses[i],
                        note = string.Empty
                    });
                }
            }
            return list;
        }

        void SpawnHouse(Transform parent, MapMarker m, Vector3 p)
        {
            var bits = m.label.Split('|');
            float yaw = bits.Length > 1 ? float.Parse(bits[1], System.Globalization.CultureInfo.InvariantCulture) : 0f;
            var g = SpawnBuilding(bits[0], p, yaw, parent);
            if (g == null) { Spawn("Hut", p, yaw, 1f, parent); return; }
            g.name = bits[0] + " " + m.id;
            var b = g.GetComponent<Building>();
            // three more houses are boarded up at the second jump, the plague inside (Jump2Scenery)
            bool locked = (bits.Length > 2 && bits[2] == "locked") || Jump2Scenery.Plagued(m.id);
            if (b != null && b.door != null) b.door.SetLocked(locked);
            // nobody lives in the boarded-up houses: no smoke out of their chimneys
            if (locked)
            {
                foreach (var pe in g.GetComponentsInChildren<PuffEmitter>(true)) pe.gameObject.SetActive(false);
                HouseComforts.PutOutHearth(g);     // and the hearth inside is cold: no embers, no light, no warmth
            }
        }

        static float ClearRadius(MapMarker m)
        {
            switch (m.type)
            {
                case "casa": return 9f;
                case "cosa": return 2.4f;
                case "start": return 4f;
                case "carruaje": return 3f;
                case "aldea": return 7f;
                case "salida": return IsChapterLimit(m) ? 7f : 5.5f;
                case "jefe": return 4f;
                case "refugio":
                {
                    string l = m.label == null ? string.Empty : m.label.ToLowerInvariant();
                    if (l.Contains("curandera")) return 14f;        // the healer's hut and garden need a clearing
                    if (l.Contains("posada")) return 12f;
                    if (l.Contains("capilla")) return 12f;          // the chapel and its graveyard
                    if (l.Contains("molino")) return 11f;           // with its flume, store, cart and fence (2026-12-23)
                    if (RefugeBuilding(l) != null) return 10f;      // the yards grew: porch, sheds, fences
                    return 6f;
                }
                case "poi":
                {
                    string l = m.label == null ? string.Empty : m.label.ToLowerInvariant();
                    // the woodcutter's cabin is a big building: clear the trees in front of its door too
                    if (l.Contains("caba") && (l.Contains("leñador") || l.Contains("lenador"))) return 8f;
                    if (l.Contains("establo")) return 14f;        // with its corral and the burnt wagon
                    if (l.Contains("granja")) return 14f;         // the farm, its pantry and the wheat field to the south
                    if (l.Contains("altar")) return 10.5f;        // the totem ring and the path of candles
                    if (l.Contains("carreta")) return 9.5f;       // the ox, the felled tree, the goods strewn about
                    if (l.Contains("torre")) return 9f;
                    if (l.Contains("capilla")) return 14f;          // the graveyard runs 14 m south of the chapel
                    if (l.Contains("campamento")) return 10f;
                    return 5.5f;
                }
                case "npc": return 2.5f;
                case "cofre": case "hierbas": case "venda": case "prenda": return 1.6f;
                case "zona": return 0f;
                default: return 2.6f;   // enemies
            }
        }

        static Vector2Int ChunkOf(float x, float z)
        {
            return new Vector2Int(Mathf.RoundToInt(x / ChunkSize), Mathf.RoundToInt(z / ChunkSize));
        }

        void Start()
        {
            var h = FindFirstObjectByType<DioramaHero>();
            if (h == null) return;
            _hero = h.transform;
            h.worldLimit = 1000f;

            var pin = MapGrid.File.player;
            float px = pin != null ? pin.x : -184f;
            float pz = pin != null ? pin.z : -18f;
            _hero.position = new Vector3(px, 0f, pz);
            _hero.rotation = Quaternion.Euler(0f, 90f, 0f);

            foreach (var lair in CaveLair.Lairs) CaveLair.Create(this, lair);
            // "Continuar" in the menu: the hero wakes up where he last rested, and the world remembers
            StartCoroutine(BrumaPx.Save.SaveGame.ApplyOnStart());
        }

        /// <summary>True when the map has a prop with this key (CaveLair falls back to the old mouth without it).</summary>
        public bool HasProp(string key) { return _prefabs.ContainsKey(key); }

        /// <summary>Instantiates one of the map props by key (for CaveLair and other builders).</summary>
        public GameObject SpawnProp(string key, Vector3 pos, float yaw, float scale, Transform parent)
        {
            return Spawn(key, pos, yaw, scale, parent);
        }

        // ------------------------------------------------------------------------------------------ streaming

        void Update()
        {
            if (_hero == null) return;
            HandleFreeViewKey();

            Vector3 f = _hero.position;
            float radius = FreeView ? FreeViewRadius : activateRadius * Mathf.Max(1f, HeroBody.VisionScale);
            int span = Mathf.CeilToInt(radius / ChunkSize) + 1;
            Vector2Int cc = ChunkOf(f.x, f.z);
            int budget = _first ? 200 : 3;
            _first = false;

            for (int cz = cc.y - span; cz <= cc.y + span; cz++)
            {
                for (int cx = cc.x - span; cx <= cc.x + span; cx++)
                {
                    if (cx < _chunkMinX || cx > _chunkMaxX || cz < _chunkMinZ || cz > _chunkMaxZ) continue;
                    var key = new Vector2Int(cx, cz);
                    if (_chunks.ContainsKey(key)) continue;
                    float dx = cx * ChunkSize - f.x, dz = cz * ChunkSize - f.z;
                    if (Mathf.Sqrt(dx * dx + dz * dz) > radius) continue;
                    if (budget-- <= 0) break;
                    Generate(cx, cz);
                }
            }

            int active = 0;
            for (int i = 0; i < _chunkList.Count; i++)
            {
                Vector3 d = _chunkList[i].center - f;
                d.y = 0f;
                bool on = d.magnitude <= radius;
                if (_chunkList[i].gameObject.activeSelf != on) _chunkList[i].gameObject.SetActive(on);
                if (on) active++;
            }

            CityWall.Stream(f, FreeView);
            TrackPlaces(f);

            // F1 (test key) shows it on the pixel HUD
            DebugLine = "x " + Mathf.RoundToInt(f.x) + "  z " + Mathf.RoundToInt(f.z) + "  " + TerrainName(MapGrid.IdAtWorld(f.x, f.z))
                + "   chunks " + active + "/" + _chunkList.Count;
        }

        static string TerrainName(byte id)
        {
            string[] n = { "llanura", "bosque", "bosque muerto", "pantano", "agua", "camino", "campo", "escarpado", "montana", "ruinas", "aldea", "cueva", "sobre el agua", "muralla" };
            return id < n.Length ? n[id] : "?";
        }

        void TrackPlaces(Vector3 f)
        {
            MapMarker best = null;
            float bestD = float.MaxValue;
            for (int i = 0; i < _zones.Count; i++)
            {
                float dx = _zones[i].x - f.x, dz = _zones[i].z - f.z;
                float d = Mathf.Sqrt(dx * dx + dz * dz);
                if (d < bestD) { bestD = d; best = _zones[i]; }
            }
            if (best != null && bestD < 85f && best.label != _zoneName)
            {
                _zoneName = best.label;
                Banner(best.label, 3.5f);
            }

            // the end of the chapter is ChapterExit's (on the "Límite del capítulo" marker); other exits are gates
        }

        /// <summary>The marker that closes the chapter (type salida, "Límite del capítulo").</summary>
        static bool IsChapterLimit(MapMarker m)
        {
            string l = (m.label ?? string.Empty).ToLowerInvariant();
            return m.type == "salida" && (l.Contains("límite") || l.Contains("limite"));
        }

        /// <summary>
        /// Where the rockslide model stands: the east face of the blocked cells that close the road near the
        /// marker, centred on the road. False when there is no road running into blocked cells there.
        /// </summary>
        static bool DerrumbeSpot(MapMarker m, out Vector3 at)
        {
            at = Vector3.zero;
            float sumZ = 0f, minX = float.MaxValue;
            int n = 0;
            for (float z = m.z - 10f; z <= m.z + 10f; z += 1f)
            {
                if (!MapGrid.BlockedAt(m.x, z)) continue;
                for (float x = m.x; x <= m.x + 24f; x += 0.5f)
                {
                    if (MapGrid.BlockedAt(x, z)) continue;
                    if (MapGrid.IdAtWorld(x + 1f, z) == 5)
                    {
                        sumZ += z;
                        n++;
                        if (x < minX) minX = x;
                    }
                    break;
                }
            }
            if (n == 0) return false;
            at = new Vector3(minX - 0.25f, 0f, sumZ / n);
            return true;
        }

        // ------------------------------------------------------------------------------------------ chunk generation

        void Generate(int cx, int cz)
        {
            var key = new Vector2Int(cx, cz);
            var go = new GameObject("Chunk " + cx + "," + cz);
            go.transform.SetParent(chunkRoot, false);
            var info = go.AddComponent<ChunkInfo>();
            info.center = new Vector3(cx * ChunkSize, 0f, cz * ChunkSize);
            _chunks[key] = go.transform;
            _chunkList.Add(info);

            var rng = new System.Random(cx * 73856093 ^ cz * 19349663 ^ 20261115);

            List<MapMarker> ms;
            if (_byChunk.TryGetValue(key, out ms))
            {
                // buildings first, so the people who live inside them (the woodcutter in his basement) find them
                for (int i = 0; i < ms.Count; i++) if (IsPlace(ms[i])) SpawnMarker(go.transform, ms[i], rng);
                for (int i = 0; i < ms.Count; i++) if (!IsPlace(ms[i])) SpawnMarker(go.transform, ms[i], rng);
            }

            Scatter(go.transform, cx, cz, rng);
        }

        static bool IsPlace(MapMarker m) { return m.type == "poi" || m.type == "refugio" || m.type == "aldea" || m.type == "casa"; }

        float R(System.Random rng) { return (float)rng.NextDouble(); }

        /// <summary>A building made in Blender (Assets/Resources/Buildings/&lt;id&gt;, built by BuildingImporter).</summary>
        public GameObject SpawnBuilding(string id, Vector3 pos, float yaw, Transform parent)
        {
            var prefab = Resources.Load<GameObject>("Buildings/" + id);
            if (prefab == null) return null;
            var go = Instantiate(prefab, pos, Quaternion.Euler(0f, yaw, 0f), parent);
            go.name = id;
            HouseComforts.Furnish(go, id);        // beds to lie down on (claude/edificios.md)
            Graves.AtChapel(go, id);              // only for the gravedigger (claude/trasfondos.md)
            return go;
        }

        void Scatter(Transform parent, int cx, int cz, System.Random rng)
        {
            int c0 = Mathf.RoundToInt((cx * ChunkSize - 8f - MapGrid.XMin) / MapGrid.Cell);
            int r0 = Mathf.RoundToInt((MapGrid.ZMax - (cz * ChunkSize + 8f)) / MapGrid.Cell);
            int cells = Mathf.RoundToInt(ChunkSize / MapGrid.Cell);

            for (int r = r0; r < r0 + cells; r++)
            {
                for (int c = c0; c < c0 + cells; c++)
                {
                    if (!MapGrid.InBounds(c, r)) continue;
                    byte id = MapGrid.IdAt(c, r);
                    float x = MapGrid.XMin + c * MapGrid.Cell;
                    float zTop = MapGrid.ZMax - r * MapGrid.Cell;

                    if (id == 7 || id == 8) { Barrier(parent, rng, c, r, x, zTop); continue; }
                    if (id == 4) { if (!CaveLair.InAnyLair(x, zTop)) WaterDecor(parent, rng, c, r, x, zTop); continue; }
                    if (id == 5) { RoadMarks(parent, c, r); continue; }
                    if (id == MapGrid.WaterDeckId || id == MapGrid.WallId) continue;

                    switch (id)
                    {
                        case 0:
                            Roll(parent, rng, "Tree", 0.025f, x, zTop, 0.9f, 0.9f, 1.3f, true);
                            Roll(parent, rng, "RockMid", 0.035f, x, zTop, 0.7f, 0.7f, 1.2f, true);
                            Roll(parent, rng, "Arbusto", NearRoad(c, r) ? 0.09f : 0.03f, x, zTop, 0.6f, 0.8f, 1.25f, true);
                            Roll(parent, rng, "Matorral", 0.012f, x, zTop, 0.7f, 0.8f, 1.2f, true);
                            Roll(parent, rng, "Cross", 0.004f, x, zTop, 1.4f, 1f, 1f, true);
                            Roll(parent, rng, "Pastizal", 0.10f, x, zTop, 0.3f, 0.8f, 1.3f, true);
                            Roll(parent, rng, "Piedritas", 0.03f, x, zTop, 0.3f, 0.8f, 1.3f, true);
                            Roll(parent, rng, "Hongos", 0.005f, x, zTop, 0.3f, 0.8f, 1.2f, true);
                            Roll(parent, rng, "TroncoCaido", 0.004f, x, zTop, 1.4f, 0.8f, 1.05f, true);
                            break;
                        case 1:
                            Roll(parent, rng, "Tree", 0.21f, x, zTop, 0.9f, 0.9f, 1.5f, true);
                            Roll(parent, rng, "Arbusto", NearRoad(c, r) ? 0.14f : 0.09f, x, zTop, 0.6f, 0.8f, 1.3f, true);
                            Roll(parent, rng, "RockSmall", 0.02f, x, zTop, 0.5f, 0.8f, 1.2f, false);
                            Roll(parent, rng, "Helecho", 0.12f, x, zTop, 0.4f, 0.8f, 1.3f, true);
                            Roll(parent, rng, "Hongos", 0.035f, x, zTop, 0.3f, 0.8f, 1.3f, true);
                            Roll(parent, rng, "Pastizal", 0.03f, x, zTop, 0.3f, 0.8f, 1.2f, true);
                            Roll(parent, rng, "Piedritas", 0.015f, x, zTop, 0.3f, 0.8f, 1.2f, true);
                            Roll(parent, rng, "TroncoCaido", 0.022f, x, zTop, 1.4f, 0.8f, 1.15f, true);
                            break;
                        case 2:
                            Roll(parent, rng, "Tree", 0.16f, x, zTop, 0.9f, 0.8f, 1.2f, true);
                            Roll(parent, rng, "Matorral", 0.05f, x, zTop, 0.7f, 0.8f, 1.3f, true);
                            Roll(parent, rng, "RockMid", 0.03f, x, zTop, 0.7f, 0.7f, 1.1f, true);
                            Roll(parent, rng, "Cross", 0.004f, x, zTop, 1.4f, 1f, 1f, true);
                            Roll(parent, rng, "TroncoPodrido", 0.02f, x, zTop, 1.4f, 0.8f, 1.1f, true);
                            Roll(parent, rng, "Piedritas", 0.03f, x, zTop, 0.3f, 0.8f, 1.3f, true);
                            Roll(parent, rng, "Hongos", 0.012f, x, zTop, 0.3f, 0.7f, 1.0f, true);
                            break;
                        case 3:
                            Roll(parent, rng, "Tree", 0.07f, x, zTop, 0.9f, 0.8f, 1.2f, true);
                            Roll(parent, rng, "Matorral", 0.02f, x, zTop, 0.7f, 0.7f, 1.1f, true);
                            Roll(parent, rng, "RockSmall", 0.02f, x, zTop, 0.5f, 0.8f, 1.1f, false);
                            Roll(parent, rng, "Charco", 0.012f, x, zTop, 1.4f, 1f, 1f, false);
                            Roll(parent, rng, "Foco", 0.004f, x, zTop, 3.5f, 1f, 1f, false);
                            Roll(parent, rng, "Juncos", 0.06f, x, zTop, 0.4f, 0.6f, 0.95f, true);
                            Roll(parent, rng, "Totoras", 0.03f, x, zTop, 0.4f, 0.6f, 0.95f, true);
                            Roll(parent, rng, "Pastizal", 0.05f, x, zTop, 0.3f, 0.8f, 1.3f, true);
                            Roll(parent, rng, "TroncoPodrido", 0.022f, x, zTop, 1.4f, 0.8f, 1.15f, true);
                            Roll(parent, rng, "Hongos", 0.01f, x, zTop, 0.3f, 0.7f, 1.0f, true);
                            break;
                        case 6:
                            Roll(parent, rng, "Fence", 0.04f, x, zTop, 2.0f, 1f, 1f, true);
                            Roll(parent, rng, "Tree", 0.008f, x, zTop, 0.9f, 0.8f, 1.1f, true);
                            Roll(parent, rng, "Arbusto", NearRoad(c, r) ? 0.05f : 0.015f, x, zTop, 0.6f, 0.8f, 1.2f, true);
                            Roll(parent, rng, "Pastizal", NearRoad(c, r) ? 0.08f : 0.03f, x, zTop, 0.3f, 0.8f, 1.2f, true);
                            Roll(parent, rng, "Piedritas", 0.02f, x, zTop, 0.3f, 0.8f, 1.2f, true);
                            break;
                        case 9:
                            Roll(parent, rng, "RuinedHut", 0.05f, x, zTop, 3.6f, 1f, 1f, true);   // a ruin never blocks a road
                            Roll(parent, rng, "StoneA", 0.12f, x, zTop, 0.8f, 0.8f, 1.1f, false);
                            Roll(parent, rng, "RockMid", 0.08f, x, zTop, 0.8f, 0.7f, 1.1f, false);
                            Roll(parent, rng, "Cross", 0.05f, x, zTop, 1.4f, 1f, 1f, false);
                            break;
                        case MapGrid.CaveId:
                            // stalagmites, puddles and what is left of those who came in before
                            Roll(parent, rng, "RockSmall", 0.10f, x, zTop, 0.5f, 0.7f, 1.3f, false);
                            Roll(parent, rng, "RockMid", 0.03f, x, zTop, 0.7f, 0.6f, 0.9f, false);
                            Roll(parent, rng, "Charco", 0.04f, x, zTop, 1.4f, 1f, 1f, false);
                            Roll(parent, rng, "Cadaver", 0.012f, x, zTop, 1.2f, 1f, 1f, false);
                            break;
                        case 10:
                            // the houses of a village are placed by hand (Cenizal); here only odds and ends
                            Roll(parent, rng, "Fence", 0.02f, x, zTop, 2.0f, 1f, 1f, true);
                            R(rng);         // (the odd lantern of before: the lamps of Cenizal are placed by hand now)
                            Roll(parent, rng, "Arbusto", 0.02f, x, zTop, 0.6f, 0.8f, 1.1f, true);
                            Roll(parent, rng, "StoneA", 0.02f, x, zTop, 0.8f, 0.8f, 1f, false);
                            Roll(parent, rng, "Pastizal", 0.03f, x, zTop, 0.3f, 0.7f, 1.1f, true);
                            Roll(parent, rng, "Piedritas", 0.02f, x, zTop, 0.3f, 0.8f, 1.2f, true);
                            break;
                    }
                }
            }
        }

        // ------------------------------------------------------------------------------------------ rocks

        // The big rocks made in Blender (Resources/Props/Roca*). The old sphere rocks RockBig and RockMid are swapped
        // for one of them wherever they are asked for; the choice depends on the position, so it is the same rock
        // every time the chunk is built.
        static readonly string[] RockNames = { "RocaPena", "RocaPartida", "RocaLosa", "RocaMonton", "RocaAguja" };
        static readonly int[] RockWeights = { 30, 20, 20, 15, 15 };
        readonly List<string> _rocks = new List<string>();
        int _rockWeightSum;

        void LoadRocks()
        {
            _rockWeightSum = 0;
            for (int i = 0; i < RockNames.Length; i++)
            {
                var g = Resources.Load<GameObject>("Props/" + RockNames[i]);
                if (g == null) continue;
                _prefabs[RockNames[i]] = g;
                _rocks.Add(RockNames[i]);
                _rockWeightSum += RockWeights[i];
            }
        }

        static float Hash01(float x, float z, float salt)
        {
            float h = Mathf.Abs(Mathf.Sin(x * 12.9898f + z * 78.233f + salt * 37.719f)) * 43758.5453f;
            return h - Mathf.Floor(h);
        }

        string PickRock(float x, float z, float salt)
        {
            int roll = (int)(Hash01(x, z, salt) * _rockWeightSum);
            for (int i = 0; i < RockNames.Length; i++)
            {
                if (!_prefabs.ContainsKey(RockNames[i])) continue;
                roll -= RockWeights[i];
                if (roll < 0) return RockNames[i];
            }
            return _rocks[0];
        }

        // ------------------------------------------------------------------------------------------ decks over water

        // The bridge over the Rio Ceniza and the pier on the Lago Hondo stand over water. Their cells become
        // MapGrid.WaterDeckId: walkable, with water drawn under them; the prefab is placed over those cells.
        sealed class Deck
        {
            public string markerId, prefab;
            public Vector3 pos;
            public float yaw;
        }
        readonly List<Deck> _decks = new List<Deck>();

        void MarkWaterDecks()
        {
            foreach (var m in MapGrid.File.markers)
            {
                if (m.type != "poi" || string.IsNullOrEmpty(m.label)) continue;
                string l = m.label.ToLowerInvariant();
                if (l.Contains("puente")) MarkBridge(m);
                else if (l.Contains("embarcadero")) MarkPier(m);
            }
        }

        static bool WaterCell(int c, int r) { byte id = MapGrid.IdAt(c, r); return id == 4 || id == MapGrid.WaterDeckId; }

        // A road crossing the river: road cells with water a few cells away on both sides of one axis.
        void MarkBridge(MapMarker m)
        {
            int mc = MapGrid.ColOf(m.x), mr = MapGrid.RowOf(m.z);
            const int reach = 7, gap = 5;
            var cells = new List<Vector2Int>();
            bool riverNS = true;
            for (int r = mr - reach; r <= mr + reach; r++)
                for (int c = mc - reach; c <= mc + reach; c++)
                {
                    if (MapGrid.IdAt(c, r) != 5) continue;
                    bool n = false, so = false, e = false, w = false;
                    for (int k = 1; k <= gap; k++)
                    {
                        n |= MapGrid.IdAt(c, r - k) == 4;
                        so |= MapGrid.IdAt(c, r + k) == 4;
                        e |= MapGrid.IdAt(c + k, r) == 4;
                        w |= MapGrid.IdAt(c - k, r) == 4;
                    }
                    if (n && so) { cells.Add(new Vector2Int(c, r)); riverNS = true; }
                    else if (e && w) { cells.Add(new Vector2Int(c, r)); riverNS = false; }
                }
            if (cells.Count == 0) return;
            float x0 = float.MaxValue, x1 = float.MinValue, z0 = float.MaxValue, z1 = float.MinValue;
            foreach (var v in cells)
            {
                MapGrid.SetId(v.x, v.y, MapGrid.WaterDeckId);
                x0 = Mathf.Min(x0, MapGrid.CellX(v.x) - 1f); x1 = Mathf.Max(x1, MapGrid.CellX(v.x) + 1f);
                z0 = Mathf.Min(z0, MapGrid.CellZ(v.y) - 1f); z1 = Mathf.Max(z1, MapGrid.CellZ(v.y) + 1f);
            }
            var centre = new Vector3((x0 + x1) * 0.5f, 0f, (z0 + z1) * 0.5f);
            // the bridge runs across the river: east-west over a river that flows north-south
            _decks.Add(new Deck { markerId = m.id, prefab = "PuentePiedra", pos = centre, yaw = riverNS ? 0f : 90f });
            _clear.Add(new Vector3(centre.x - 6.5f, centre.z, 3.5f));
            _clear.Add(new Vector3(centre.x + 6.5f, centre.z, 3.5f));
        }

        // A pier from the shore into the water nearest to the marker: a walkway of five cells and a landing of two.
        void MarkPier(MapMarker m)
        {
            int mc = MapGrid.ColOf(m.x), mr = MapGrid.RowOf(m.z);
            Vector2Int[] dirs = { new Vector2Int(1, 0), new Vector2Int(0, -1), new Vector2Int(-1, 0), new Vector2Int(0, 1) };
            int best = -1, bestK = 99;
            for (int i = 0; i < 4; i++)
                for (int k = 0; k <= 4; k++)
                    if (MapGrid.IdAt(mc + dirs[i].x * k, mr + dirs[i].y * k) == 4) { if (k < bestK) { bestK = k; best = i; } break; }
            if (best < 0) return;
            var d = dirs[best];                                   // in cells: x = column, y = row (row - 1 is north)
            var side = new Vector2Int(d.y, -d.x);                 // to the left of the walkway, seen walking out
            int sc = mc + d.x * bestK, sr = mr + d.y * bestK;
            for (int a = 0; a < 5; a++)
                for (int b = 0; b < 2; b++)
                {
                    if (b == 1 && a < 3) continue;
                    int c = sc + d.x * a + side.x * b, r = sr + d.y * a + side.y * b;
                    if (MapGrid.IdAt(c, r) == 4) MapGrid.SetId(c, r, MapGrid.WaterDeckId);
                }
            var dirW = new Vector3(d.x, 0f, -d.y);
            var start = new Vector3(MapGrid.CellX(sc), 0f, MapGrid.CellZ(sr)) - dirW * (MapGrid.Cell * 0.5f);
            float yaw = Mathf.Atan2(-dirW.z, dirW.x) * Mathf.Rad2Deg;     // turns the model's +x onto the walkway
            _decks.Add(new Deck { markerId = m.id, prefab = "Embarcadero", pos = start, yaw = yaw });
            _clear.Add(new Vector3(start.x - dirW.x * 3.5f, start.z - dirW.z * 3.5f, 4.5f));
        }

        GameObject SpawnDeck(MapMarker m, Transform parent)
        {
            foreach (var d in _decks)
                if (d.markerId == m.id) return SpawnBuilding(d.prefab, d.pos, d.yaw, parent);
            return null;
        }

        // Reeds along the banks (standing in the water, at the foot of the bank) and lily pads on open water.
        void WaterDecor(Transform parent, System.Random rng, int c, int r, float x, float zTop)
        {
            if (!_plants) return;
            float cell = MapGrid.Cell;
            Vector3 centre = new Vector3(x + cell * 0.5f, -MapGrid.WaterDepth, zTop - cell * 0.5f);
            bool e = !WaterCell(c + 1, r), w = !WaterCell(c - 1, r), n = !WaterCell(c, r - 1), so = !WaterCell(c, r + 1);
            if (e || w || n || so)
            {
                if (R(rng) > 0.4f) return;
                Vector3 land = new Vector3((e ? 1f : 0f) - (w ? 1f : 0f), 0f, (n ? 1f : 0f) - (so ? 1f : 0f));
                if (land.sqrMagnitude > 0.01f) land.Normalize();
                Vector3 pos = centre + land * (0.45f + R(rng) * 0.35f) + new Vector3((R(rng) - 0.5f) * 0.8f, 0f, (R(rng) - 0.5f) * 0.8f);
                if (InClear(pos.x, pos.z, 0.5f)) return;
                Spawn(R(rng) < 0.35f ? "Totoras" : "Juncos", pos, R(rng) * 360f, 0.8f + R(rng) * 0.45f, parent);
                return;
            }
            // open water: all around is water for a few cells
            for (int k = 2; k <= 3; k++)
                if (!WaterCell(c + k, r) || !WaterCell(c - k, r) || !WaterCell(c, r + k) || !WaterCell(c, r - k)) return;
            if (R(rng) < 0.05f)
            {
                Vector3 pos = centre + new Vector3((R(rng) - 0.5f) * 1.2f, 0.01f, (R(rng) - 0.5f) * 1.2f);
                Spawn("Nenufares", pos, R(rng) * 360f, 0.8f + R(rng) * 0.4f, parent);
            }
        }

        // ------------------------------------------------------------------------------------------ trees and bushes

        // Leafy trees and bushes made in Blender (Resources/Props). The old bare tree (prefab Tree) stays in the
        // swamp and the dead forest; anywhere else a "Tree" becomes one of these, picked by terrain and position.
        static readonly string[] TreeNames = { "Roble", "Pino", "Abedul", "ArbolOtono", "Arbolito" };
        static readonly int[] TreesForest = { 30, 30, 10, 15, 15 };
        static readonly int[] TreesPlain = { 35, 0, 25, 15, 25 };
        static readonly int[] TreesFarm = { 30, 0, 10, 25, 35 };
        bool _plants;

        void LoadPlants()
        {
            string[] names = { "Roble", "Pino", "Abedul", "ArbolOtono", "Arbolito", "Arbusto", "ArbustoBayas", "Matorral" };
            foreach (var n in new[] { "Juncos", "Totoras", "Nenufares", "Helecho", "Hongos", "Piedritas", "Pastizal",
                                      "TroncoCaido", "TroncoPodrido", "Mojon", "Cartel",
                                      "BocaCueva", "Empalados", "Estalagmitas", "Columna", "NidoSapo", "Botin",
                                      "HuesosMonton", "Restos", "HongosBruma", "Huevos",
                                      "RuinaMuros", "RuinaChimenea", "RuinaChoza",
                                      "Pozo", "PozoSeco", "Carro", "CarroVacio", "Farol", "Valla", "VallaRota", "Tendedero", "Lenera",
                                      "Puesto", "Carpa", "Brasero", "EntradaCenizal", "Bultos", "Avisos", "Abrevadero" })
            {
                var g = Resources.Load<GameObject>("Props/" + n);
                if (g != null) _prefabs[n] = g;
            }
            int found = 0;
            foreach (var n in names)
            {
                var g = Resources.Load<GameObject>("Props/" + n);
                if (g == null) continue;
                _prefabs[n] = g;
                found++;
            }
            _plants = found == names.Length;
        }

        string PickTree(byte terrain, float x, float z)
        {
            int[] w = terrain == 1 ? TreesForest : (terrain == 0 ? TreesPlain : TreesFarm);
            int sum = 0;
            for (int i = 0; i < w.Length; i++) sum += w[i];
            int roll = (int)(Hash01(x, z, 3f) * sum);
            for (int i = 0; i < w.Length; i++)
            {
                roll -= w[i];
                if (roll < 0) return TreeNames[i];
            }
            return TreeNames[0];
        }

        void StartFireflies()
        {
            var sh = Shader.Find("BrumaPx/Diorama/PPPuff");
            if (sh == null) return;
            var ff = gameObject.AddComponent<Fireflies>();
            ff.material = new Material(sh) { name = "PP_Firefly" };
        }

        // ------------------------------------------------------------------------------------------ road marks

        static bool RoadCell(int c, int r) { return MapGrid.InBounds(c, r) && MapGrid.IdAt(c, r) == 5; }

        // On road cells: a signpost where roads meet, a milestone now and then on a straight stretch. Each stands
        // on the first walkable cell beside the road, never near another one.
        void RoadMarks(Transform parent, int c, int r)
        {
            int dirs = 0;
            if (RoadCell(c + 3, r)) dirs++;
            if (RoadCell(c - 3, r)) dirs++;
            if (RoadCell(c, r + 3)) dirs++;
            if (RoadCell(c, r - 3)) dirs++;
            float x = MapGrid.XMin + (c + 0.5f) * MapGrid.Cell, z = MapGrid.ZMax - (r + 0.5f) * MapGrid.Cell;
            string key;
            float spacing;
            // a crossing of narrow roads, not a wide stretch or a square (there the diagonals are road too)
            int diag = (RoadCell(c + 3, r + 3) ? 1 : 0) + (RoadCell(c - 3, r + 3) ? 1 : 0) + (RoadCell(c + 3, r - 3) ? 1 : 0) + (RoadCell(c - 3, r - 3) ? 1 : 0);
            if (dirs >= 3 && diag <= 1) { key = "Cartel"; spacing = 22f; }
            else if (dirs == 2 && Hash01(x, z, 13f) < 0.018f) { key = "Mojon"; spacing = 30f; }
            else return;
            if (!_prefabs.ContainsKey(key)) return;
            for (int i = 0; i < _signs.Count; i++)
                if ((_signs[i] - new Vector2(x, z)).sqrMagnitude < spacing * spacing) return;
            // the nearest walkable cell off the road, looking out in eight directions
            for (int k = 1; k <= 4; k++)
            {
                for (int d = 0; d < 8; d++)
                {
                    int dc = d == 0 || d == 1 || d == 7 ? k : (d == 3 || d == 4 || d == 5 ? -k : 0);
                    int dr = d == 1 || d == 2 || d == 3 ? k : (d == 5 || d == 6 || d == 7 ? -k : 0);
                    int cc = c + dc, rr = r + dr;
                    if (!MapGrid.InBounds(cc, rr)) continue;
                    byte id = MapGrid.IdAt(cc, rr);
                    if (id == 5 || MapGrid.IsBlockedId(id) || id == MapGrid.WaterDeckId) continue;
                    // just off the road: the side of that cell that faces the road
                    float px = MapGrid.XMin + (cc + 0.5f - Mathf.Sign(dc) * 0.3f) * MapGrid.Cell;
                    float pz = MapGrid.ZMax - (rr + 0.5f - Mathf.Sign(dr) * 0.3f) * MapGrid.Cell;
                    if (InClear(px, pz, 1f) || !Walkable(px, pz, 0.4f, true)) continue;
                    _signs.Add(new Vector2(x, z));
                    // the milestone keeps its carved face (south) towards the camera
                    float yaw = key == "Cartel" ? Hash01(x, z, 17f) * 360f : (Hash01(x, z, 19f) - 0.5f) * 50f;
                    Spawn(key, new Vector3(px, 0f, pz), yaw, 1f, parent);
                    return;
                }
            }
        }

        static bool NearRoad(int c, int r)
        {
            return MapGrid.IdAt(c + 1, r) == 5 || MapGrid.IdAt(c - 1, r) == 5 || MapGrid.IdAt(c, r + 1) == 5 || MapGrid.IdAt(c, r - 1) == 5;
        }

        // Cliffs and mountains block the hero by whole cells (MapGrid.Resolve: the invisible wall sits Inset inside
        // the blocked cell). Each edge cell gets one rock laid along that wall, its near face on the wall, so what
        // stops the hero is the stone he sees. Further in, an odd rock now and then.
        void Barrier(Transform parent, System.Random rng, int c, int r, float x, float zTop)
        {
            bool e = !MapMath.IsBlocked(c + 1, r), w = !MapMath.IsBlocked(c - 1, r);
            bool n = !MapMath.IsBlocked(c, r - 1), so = !MapMath.IsBlocked(c, r + 1);   // row - 1 is north
            bool edge = e || w || n || so;
            float cell = MapGrid.Cell;
            Vector3 centre = new Vector3(x + cell * 0.5f, 0f, zTop - cell * 0.5f);
            if (_rocks.Count == 0)
            {
                float px = x + R(rng) * cell, pz = zTop - R(rng) * cell;
                if (edge && R(rng) < 0.95f) PlaceBarrier(parent, "RockBig", px, pz, 1.4f + R(rng) * 0.9f, rng);
                else if (!edge && R(rng) < 0.05f) PlaceBarrier(parent, "RockMid", px, pz, 1.6f + R(rng) * 1.0f, rng);
                return;
            }
            if (!edge)
            {
                if (R(rng) < 0.04f)
                {
                    var p = new Vector3(x + R(rng) * cell, 0f, zTop - R(rng) * cell);
                    PlaceBarrier(parent, PickRock(p.x, p.z, 1f), p.x, p.z, 0.9f + R(rng) * 0.5f, rng);
                }
                return;
            }
            if (InClear(centre.x, centre.z, 1f)) return;

            Vector3 open = new Vector3((e ? 1f : 0f) - (w ? 1f : 0f), 0f, (n ? 1f : 0f) - (so ? 1f : 0f));
            string key = PickRock(centre.x, centre.z, 0f);
            GameObject prefab;
            if (!_prefabs.TryGetValue(key, out prefab)) return;
            var info = prefab.GetComponent<WorldProp>();
            float halfLength = info != null ? info.halfLength : 1.5f;

            // long enough to cover the side of the cell, with some overlap with the neighbours
            float s = Mathf.Clamp(cell * (1.15f + R(rng) * 0.4f) / (2f * halfLength), 0.6f, 1.25f);
            float yaw;
            Vector3 d = Vector3.zero;
            if (open.sqrMagnitude < 0.01f)
            {
                // a wall one cell thick, open on both sides: the rock fills the cell
                yaw = R(rng) * 360f;
                s = Mathf.Min(s, cell * 0.5f / Mathf.Max(info != null ? info.halfWidth : 1f, 0.1f));
            }
            else
            {
                d = open.normalized;
                Vector3 t = new Vector3(-d.z, 0f, d.x);                 // along the wall
                float wallYaw = Mathf.Atan2(-t.z, t.x) * Mathf.Rad2Deg;  // yaw that turns local +x onto t
                yaw = wallYaw - (info != null ? info.axisYaw : 0f) + (R(rng) - 0.5f) * 36f + (R(rng) < 0.5f ? 180f : 0f);
            }
            var rock = Spawn(key, centre, yaw, s, parent);
            if (rock == null) return;
            foreach (var o in rock.GetComponentsInChildren<WorldObstacle>(true)) Destroy(o);
            if (d != Vector3.zero)
            {
                var prop = rock.GetComponent<WorldProp>();
                float reach = prop != null ? prop.Reach(d) : halfLength * s * 0.7f;
                Vector3 t = new Vector3(-d.z, 0f, d.x);
                float wall = cell * 0.5f - WallInset;                   // the invisible wall, from the cell centre
                rock.transform.position = centre + d * (wall - reach * 0.92f) + t * ((R(rng) - 0.5f) * 0.5f);
            }
        }

        // Same as MapGrid's Inset: how far inside a blocked cell the invisible wall stands.
        const float WallInset = 0.5f;

        void PlaceBarrier(Transform parent, string key, float x, float z, float scale, System.Random rng)
        {
            if (InClear(x, z, 1f)) return;
            var rock = Spawn(key, new Vector3(x, 0f, z), R(rng) * 360f, scale, parent);
            // The cell grid already blocks the walls; a rock-sized collider would stick out into the walkable side.
            if (rock != null)
                foreach (var o in rock.GetComponentsInChildren<WorldObstacle>(true)) Destroy(o);
        }

        void Roll(Transform parent, System.Random rng, string key, float chance, float x, float zTop, float radius, float sMin, float sMax, bool avoidRoad)
        {
            if (R(rng) >= chance) return;
            float px = x + R(rng) * MapGrid.Cell, pz = zTop - R(rng) * MapGrid.Cell;
            float s = sMin + R(rng) * (sMax - sMin);
            float rr = radius * s;
            if (!Walkable(px, pz, Mathf.Min(rr, 1.2f), avoidRoad) || InClear(px, pz, rr)) return;
            if (radius >= 1.4f)
            {
                for (int i = 0; i < _big.Count; i++)
                {
                    float dx = px - _big[i].x, dz = pz - _big[i].y;
                    if (dx * dx + dz * dz < (_big[i].z + rr) * (_big[i].z + rr)) return;
                }
                _big.Add(new Vector3(px, pz, rr));
            }
            float yaw = key == "Fence" ? Mathf.Round(R(rng) * 4f) * 45f : R(rng) * 360f;
            // a stretch of fence is 4 m long: it may not reach over a road, a wall or the water
            if (key == "Fence")
                for (float a = -2f; a <= 2f; a += 1f)
                {
                    Vector3 q = new Vector3(px, 0f, pz) + Quaternion.Euler(0f, yaw, 0f) * new Vector3(a, 0f, 0f);
                    byte on = MapGrid.IdAtWorld(q.x, q.z);
                    if (on == 5 || on == MapGrid.WaterDeckId || MapGrid.IsBlockedId(on) || InClear(q.x, q.z, 0.3f)) return;
                }
            Spawn(key, new Vector3(px, 0f, pz), yaw, s, parent);
        }

        bool Walkable(float x, float z, float r, bool avoidRoad)
        {
            byte id = MapGrid.IdAtWorld(x, z);
            if (MapGrid.IsBlockedId(id) || (avoidRoad && id == 5)) return false;
            if (MapGrid.BlockedAt(x + r, z) || MapGrid.BlockedAt(x - r, z) || MapGrid.BlockedAt(x, z + r) || MapGrid.BlockedAt(x, z - r)) return false;
            return true;
        }

        bool InClear(float x, float z, float r)
        {
            for (int i = 0; i < _clear.Count; i++)
            {
                float dx = x - _clear[i].x, dz = z - _clear[i].y;
                float m = _clear[i].z + r;
                if (dx * dx + dz * dz < m * m) return true;
            }
            return false;
        }

        // ------------------------------------------------------------------------------------------ spawning

        GameObject Spawn(string key, Vector3 pos, float yaw, float scale, Transform parent)
        {
            // the old sphere rocks become one of the Blender rocks, at about the same size
            if (_rocks.Count > 0 && (key == "RockBig" || key == "RockMid"))
            {
                scale *= key == "RockBig" ? 0.62f : 0.33f;
                key = PickRock(pos.x, pos.z, 2f);
            }
            // leafy trees outside the swamp and the dead forest (a few bare ones stay in the forest, for the mood)
            if (_plants && key == "Tree")
            {
                byte id = MapGrid.IdAtWorld(pos.x, pos.z);
                if (id != 2 && id != 3 && !(id == 1 && Hash01(pos.x, pos.z, 5f) < 0.08f))
                {
                    key = PickTree(id, pos.x, pos.z);
                    scale = Mathf.Lerp(0.85f, 1.12f, Mathf.InverseLerp(0.8f, 1.5f, scale));
                }
            }
            if (_plants && key == "Arbusto" && Hash01(pos.x, pos.z, 7f) < 0.25f) key = "ArbustoBayas";
            // the old ruined hut box becomes one of the three Blender ruins (the place picks which, always the same)
            if (key == "RuinedHut" && _prefabs.ContainsKey("RuinaMuros") && _prefabs.ContainsKey("RuinaChimenea") && _prefabs.ContainsKey("RuinaChoza"))
            {
                float h = Hash01(pos.x, pos.z, 11f);
                key = h < 0.4f ? "RuinaMuros" : (h < 0.7f ? "RuinaChimenea" : "RuinaChoza");
                scale = 1f;
            }
            // the old box-and-cylinder well, cart, lantern and fence are Blender props now (2026-12-28)
            string kind = key;
            if (key == "Well" && _prefabs.ContainsKey("Pozo")) key = "Pozo";
            else if (key == "Cart" && _prefabs.ContainsKey("Carro")) key = Hash01(pos.x, pos.z, 23f) < 0.55f ? "CarroVacio" : "Carro";
            else if (key == "Lantern" && _prefabs.ContainsKey("Farol")) key = "Farol";
            else if (key == "Fence" && _prefabs.ContainsKey("Valla")) key = Hash01(pos.x, pos.z, 29f) < 0.4f ? "VallaRota" : "Valla";
            if (key == "Farol" || key == "Pozo" || key == "PozoSeco") kind = key == "Farol" ? "Lantern" : "Well";
            else if (key == "Carro" || key == "CarroVacio") kind = "Cart";
            else if (key == "Valla" || key == "VallaRota") kind = "Fence";
            GameObject prefab;
            if (!_prefabs.TryGetValue(key, out prefab)) return null;

            var go = Instantiate(prefab, pos, Quaternion.Euler(0f, yaw, 0f), parent);
            go.name = key;
            go.transform.localScale = Vector3.one * scale;
            WindSway.Apply(go, key);     // plants and trees bend with the wind (claude/ambiente-vivo.md)
            CrowPerch.AddTo(go, kind);   // and crows sit on posts, signs, lanterns, wells, carts and bare trees
            if (Mathf.Approximately(scale, 1f)) return go;

            bool quarter = Mathf.Abs(Mathf.DeltaAngle(yaw, Mathf.Round(yaw / 90f) * 90f)) < 0.5f;
            foreach (var o in go.GetComponentsInChildren<WorldObstacle>(true))
            {
                if (o.kind == WorldObstacle.Kind.Circle) o.radius *= scale;
                else if (quarter)
                {
                    bool swap = Mathf.Abs(Mathf.Round(yaw / 90f)) % 2 == 1;
                    Vector2 h = o.halfSize * scale;
                    o.halfSize = swap ? new Vector2(h.y, h.x) : h;
                }
                else
                {
                    o.kind = WorldObstacle.Kind.Circle;
                    o.radius = Mathf.Max(o.halfSize.x, o.halfSize.y) * scale;
                }
            }
            return go;
        }

        static Vector3 Ring(Vector3 c, float radius, int i, int n, float phase)
        {
            float a = phase + i * Mathf.PI * 2f / Mathf.Max(1, n);
            return c + new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * radius;
        }

        ItemDef Item(string name)
        {
            for (int i = 0; i < items.Length; i++) if (items[i] != null && items[i].name == name) return items[i];
            return null;
        }

        void SpawnMarker(Transform parent, MapMarker m, System.Random rng)
        {
            Vector3 p = new Vector3(m.x, 0f, m.z);
            switch (m.type)
            {
                case "start":
                    Spawn("Lantern", p + new Vector3(1.6f, 0f, 0.6f), 0f, 1f, parent);
                    if (HasProp("Cartel")) Spawn("Cartel", p + new Vector3(-0.4f, 0f, 0.5f), 200f, 1.15f, parent);
                    break;
                case "carruaje":
                    // the coach of the start menu, on its side in the ditch
                    if (SpawnBuilding("CarruajeRoto", p, 0f, parent) == null) Spawn("Cart", p, 40f, 1.2f, parent);
                    break;
                case "aldea":
                {
                    // the well of the square: its water is clean, the wounds can be washed in it (HouseComforts)
                    var well = Spawn("Well", p + new Vector3(3f, 0f, -3f), 0f, 1f, parent);
                    if (well != null) well.AddComponent<WashWell>();
                }
                    // the rest of the square is in CenizalThings
                    break;
                case "cosa":
                {
                    var bits = m.label.Split('|');
                    Spawn(bits[0], p, float.Parse(bits[1], System.Globalization.CultureInfo.InvariantCulture), 1f, parent);
                    break;
                }
                case "casa":
                    SpawnHouse(parent, m, p);
                    break;
                case "salida":
                    if (!IsChapterLimit(m))
                    {
                        // the south entrance of Cenizal: a timber gateway over the road, with its lamps
                        if (HasProp("EntradaCenizal")) { Spawn("EntradaCenizal", p, 0f, 1f, parent); break; }
                        Spawn("Lantern", p + new Vector3(-2.4f, 0f, 0f), 0f, 1f, parent);
                        Spawn("Lantern", p + new Vector3(2.4f, 0f, 0f), 0f, 1f, parent);
                    }
                    else
                    {
                        // the end of the chapter, at the foot of the great gate (CityWall puts the gate by this marker)
                        var exit = new GameObject("Fin del capitulo " + m.id);
                        exit.transform.SetParent(parent, false);
                        exit.transform.position = p;
                        exit.AddComponent<ChapterExit>().chapter = 1;
                    }
                    break;
                case "refugio":
                    SpawnRefuge(parent, m, p);
                    break;
                case "jefe":
                    SpawnBoss(parent, m, p);
                    break;
                case "poi":
                    Decor(parent, m, p, rng);
                    break;
                case "npc":
                    SpawnNpc(parent, m, p);
                    break;
                case "infectado": SpawnEnemies(parent, m, p, "Infectado", rng); break;
                case "hinchado": SpawnEnemies(parent, m, p, "Hinchado", rng); break;
                case "sabueso": SpawnEnemies(parent, m, p, "Sabueso", rng); break;
                case "saqueador": SpawnEnemies(parent, m, p, "Saqueador", rng); break;
                case "ballestero": SpawnEnemies(parent, m, p, "Ballestero", rng); break;
                case "emboscador": SpawnEnemies(parent, m, p, "Emboscador", rng); break;
                case "tomado": SpawnEnemies(parent, m, p, "Tomado", rng); break;
                case "cofre":
                case "hierbas":
                case "venda":
                case "prenda":
                    SpawnLoot(parent, m, p, rng);
                    break;
            }
        }

void SpawnRefuge(Transform parent, MapMarker m, Vector3 p)
        {
            var g = Spawn("Refugio", p, 0f, 1f, parent);
            if (g == null) return;
            var refuge = g.GetComponent<Refuge>();
            if (refuge != null)
            {
                var f = typeof(Refuge).GetField("displayName", BindingFlags.NonPublic | BindingFlags.Instance);
                if (f != null) f.SetValue(refuge, m.label);
                if (g.GetComponent<RefugeRest>() == null) g.AddComponent<RefugeRest>();
            }

            // What stands around the fire depends on the name given in the map.
            string l = m.label == null ? string.Empty : m.label.ToLowerInvariant();
            if (l.Contains("curandera"))
            {
                // the healer's hut: the rest point moves inside, by her fire pit, and the ring of the camp fire hides
                var hut = SpawnBuilding("ChozaCurandera", p + HealerHutOffset, 0f, parent);
                if (hut != null)
                {
                    var rest = hut.transform.Find("Cabin/Rest");
                    if (rest != null) g.transform.position = rest.position;
                    foreach (var r in g.GetComponentsInChildren<Renderer>(true)) r.enabled = false;
                    Spawn("Lantern", hut.transform.TransformPoint(new Vector3(-1.75f, 0f, -3.2f)), 0f, 1f, parent);
                    return;
                }
            }
            // the other refuges with a building of their own: the rest point goes inside, by its fire
            string own = RefugeBuilding(l);
            if (own != null)
            {
                float yaw = 0f;
                Vector3 at = p;
                if (own == "Molino") PlaceMill(p, ref at, ref yaw);
                // the river runs 6 m east of the Capilla del rio: the chapel steps back from it
                if (own == "CapillaRio") at = p + new Vector3(-3f, 0f, 0f);
                var b = SpawnBuilding(own, at, yaw, parent);
                if (b != null)
                {
                    var rest = b.transform.Find("Cabin/Rest");
                    if (rest != null) g.transform.position = rest.position;
                    foreach (var r in g.GetComponentsInChildren<Renderer>(true)) r.enabled = false;
                    var bd = b.GetComponent<Building>();
                    if (bd != null && bd.door != null)
                        Spawn("Lantern", bd.door.transform.position + b.transform.TransformDirection(new Vector3(-2.2f, 0f, -1.1f)), 0f, 1f, parent);
                    return;
                }
            }
            if (l.Contains("caba")) Spawn("Hut", p + new Vector3(4.6f, 0f, 3.2f), 0f, 1f, parent);
            else if (l.Contains("capilla"))
            {
                Spawn("RuinedHut", p + new Vector3(4.4f, 0f, 3.4f), 0f, 1.1f, parent);
                Spawn("Cross", p + new Vector3(-3.2f, 0f, -2.4f), 12f, 1f, parent);
                Spawn("Cross", p + new Vector3(-4.2f, 0f, -1.2f), -9f, 1f, parent);
            }
            else if (l.Contains("campamento"))
            {
                Spawn("Cart", p + new Vector3(3.8f, 0f, 2.2f), 70f, 1f, parent);
                Spawn("Fence", p + new Vector3(-4.2f, 0f, 2.6f), 0f, 1f, parent);
                Spawn("Fence", p + new Vector3(-4.2f, 0f, -0.6f), 0f, 1f, parent);
            }
            else if (l.Contains("fogata"))
            {
                for (int i = 0; i < 4; i++) Spawn("RockMid", Ring(p, 2.9f, i, 4, 0.5f), 0f, 0.9f, parent);
            }
            else Spawn("RuinedHut", p + new Vector3(4.2f, 0f, 3.2f), 0f, 1f, parent);
            Spawn("Lantern", p + new Vector3(-1.8f, 0f, 1.2f), 0f, 1f, parent);
        }

        static string RefugeBuilding(string l)
        {
            if (l.Contains("cazador")) return "CabanaCazador";
            if (l.Contains("soto")) return "CabanaSoto";
            if (l.Contains("marisme")) return "CabanaMarisma";
            if (l.Contains("posada")) return "Posada";
            if (l.Contains("molino")) return "Molino";
            if (l.Contains("capilla")) return "CapillaRio";
            return null;
        }

        // The water mill turns its wheel side (local +x) to nearby water, so that the wheel stands in it, while its
        // door (local -z) faces dry land and the mill itself stands on dry land. Tries the four directions.
        void PlaceMill(Vector3 p, ref Vector3 at, ref float yaw)
        {
            int mc = MapGrid.ColOf(p.x), mr = MapGrid.RowOf(p.z);
            Vector2Int[] dirs = { new Vector2Int(1, 0), new Vector2Int(0, -1), new Vector2Int(-1, 0), new Vector2Int(0, 1) };
            const float S = 1.4f, HalfAlong = 2.5f * S, HalfAcross = 2.1f * S, WheelOut = 3.45f * S;
            float bestK = float.MaxValue;
            for (int i = 0; i < 4; i++)
            {
                int k = 1;
                for (; k <= 7; k++) if (MapGrid.IdAt(mc + dirs[i].x * k, mr + dirs[i].y * k) == 4) break;
                if (k > 7) continue;
                var w = new Vector3(dirs[i].x, 0f, -dirs[i].y);          // towards the water, world space
                var door = new Vector3(w.z, 0f, -w.x);                    // where the door looks
                var cellC = new Vector3(MapGrid.CellX(mc + dirs[i].x * k), 0f, MapGrid.CellZ(mr + dirs[i].y * k));
                float edge = Vector3.Dot(cellC, w) - MapGrid.Cell * 0.5f;
                var c = p + w * (edge - Vector3.Dot(p, w) - (WheelOut - 0.6f));
                // the mill on dry land, and dry land in front of its door
                bool ok = true;
                var side = new Vector3(-w.z, 0f, w.x);
                for (float u = -HalfAlong; u <= HalfAlong + 0.01f && ok; u += HalfAlong / 2f)
                    for (float v = -HalfAcross; v <= HalfAcross + 0.01f && ok; v += HalfAcross / 2f)
                    {
                        var q = c + w * u + side * v;
                        if (MapGrid.BlockedAt(q.x, q.z)) ok = false;
                    }
                var front = c + door * (HalfAcross + 1.6f);
                if (MapGrid.BlockedAt(front.x, front.z)) ok = false;
                if (!ok || k >= bestK) continue;
                bestK = k;
                at = c;
                yaw = Mathf.Atan2(-w.z, w.x) * Mathf.Rad2Deg;
            }
        }

        // The healer's hut stands north-east of her refuge marker: clear of the road on the west, garden to the east.
        static readonly Vector3 HealerHutOffset = new Vector3(3f, 0f, 2.6f);

        static Building NearestBuilding(string name, Vector3 p, float range)
        {
            Building best = null;
            float bd = range * range;
            foreach (var b in FindObjectsByType<Building>(FindObjectsSortMode.None))
            {
                if (b.name != name) continue;
                float d = (b.transform.position - p).sqrMagnitude;
                if (d < bd) { bd = d; best = b; }
            }
            return best;
        }

        void SpawnBoss(Transform parent, MapMarker m, Vector3 p)
        {
            if (BrumaPx.Save.WorldState.Killed.Contains("Jefe " + m.label)) return;   // already slain
            var g = Spawn("ReySapo", p, 330f, 1f, parent);
            if (g == null) return;
            g.name = "Jefe " + m.label;
            var b = g.GetComponent<BossMarker>();
            if (b != null && !string.IsNullOrEmpty(m.label)) b.title = m.label;
            ActorSpriteDriver.Attach(g, "ReySapo", ActorSpriteDriver.Mode.Boss);
            BrumaPx.Combat.ReySapoBoss.Attach(g);      // second phase: roar, hop slam, tongue
            var lair = CaveLair.For(m.id);
            if (lair != null)
            {
                // A boss with a lair walks between the cave and the outside: it must not switch off with its chunk.
                g.transform.SetParent(transform, true);
                BossLair.Attach(g, lair);
            }
        }

        void SpawnNpc(Transform parent, MapMarker m, Vector3 p)
        {
            // what the first jump did to the coachman and the boy of the tower (NpcFate, claude/capitulo-1-logica.md)
            switch (NpcFate.Decide(m))
            {
                case NpcFate.Fate.Gone:
                case NpcFate.Fate.Moved: return;
                case NpcFate.Fate.Taken: SpawnTakenAt(parent, m, p); return;
            }
            var g = MakeNpc(parent, m, p, 200f);
            if (g == null) return;
            string id = NpcSpriteId(m.label);

            // The woodcutter lives chained in the basement of his cabin: he only exists down there.
            if (id == "Lenador")
            {
                var home = Building.WithBasementNear(p, 30f);
                if (home != null)
                {
                    g.transform.SetParent(home.occupantAnchor.parent, true);
                    g.transform.position = home.occupantAnchor.position;
                    g.transform.rotation = home.occupantAnchor.rotation;
                }
            }
            // The healer attends from behind the counter of her hut; the survivor shelters inside the broken tower;
            // the plague doctor works behind his alchemist's table.
            string home2 = id == "Curandera" ? "ChozaCurandera" : id == "Superviviente" ? "TorreDerruida" : id == "MedicoPeste" ? "CampamentoMedico" : null;
            if (home2 != null)
            {
                var hut = NearestBuilding(home2, p, 30f);
                if (hut != null && hut.occupantAnchor != null)
                {
                    g.transform.SetParent(hut.occupantAnchor.parent, true);
                    g.transform.position = hut.occupantAnchor.position;
                    g.transform.rotation = hut.occupantAnchor.rotation;
                }
            }
        }

        // the NPC itself: name, lines (the note of the marker), sprite, portrait and, for the story people, the talk
        GameObject MakeNpc(Transform parent, MapMarker m, Vector3 p, float yaw)
        {
            var g = Spawn("Npc", p, yaw, 1f, parent);
            if (g == null) return null;
            g.name = "NPC " + m.label;
            var t = g.GetComponent<TalkableNpc>();
            if (t != null)
            {
                t.displayName = m.label;
                t.lines = new[] { string.IsNullOrEmpty(m.note) ? "..." : m.note };
            }
            string id = NpcSpriteId(m.label);
            if (id != null) ActorSpriteDriver.Attach(g, id, ActorSpriteDriver.Mode.Npc);
            if (t != null && id != null) t.portraitId = PortraitId(id);
            NpcFate.Dress(t, m);
            return g;
        }

        /// <summary>
        /// An NPC of the marker standing somewhere else than his marker (the coachman who made it to Cenizal). It
        /// hangs from the map itself, not from a chunk: whoever spawns it takes it away again.
        /// </summary>
        public GameObject SpawnNpcAt(MapMarker m, Vector3 at, float yaw)
        {
            if (m == null) return null;
            at.y = 0f;
            return MakeNpc(transform, m, at, yaw);
        }

        /// <summary>
        /// One item lying on a floor, outside the markers (the key the doctor dropped in the hidden room of the cabin,
        /// claude/capitulo-1-logica.md, stage 4). Picked up like any loot; saved as taken by where it lies.
        /// </summary>
        public GameObject SpawnPickup(Transform parent, Vector3 at, ItemDef item, string title)
        {
            return SpawnPickup(parent, at, item, title, "llave");
        }

        /// <summary>One item lying on the ground, drawn by style: "llave", "raiz" (a tangle of black roots) or "musgo"
        /// (a low mound). The doctor's ingredients use the last two (claude/capitulo-1-logica.md).</summary>
        public GameObject SpawnPickup(Transform parent, Vector3 at, ItemDef item, string title, string style)
        {
            if (item == null) return null;
            var go = new GameObject("Loot " + title);
            go.transform.SetParent(parent != null ? parent : transform, true);
            go.transform.position = at;
            var loot = go.AddComponent<MapLoot>();
            var vis = new GameObject("Visual").transform;
            vis.SetParent(go.transform, false);
            loot.visual = vis.gameObject;
            loot.title = title;
            loot.items = new[] { item };
            loot.counts = new[] { 1 };
            loot.radius = 1.2f;
            switch (style)
            {
                case "raiz":
                    // black roots pulled out of the peat, in a tangle
                    Box(vis, new Vector3(0f, 0.04f, 0f), new Vector3(0.5f, 0.06f, 0.06f), woodDark);
                    Box(vis, new Vector3(0.05f, 0.05f, 0.08f), new Vector3(0.06f, 0.06f, 0.42f), woodDark);
                    Box(vis, new Vector3(-0.12f, 0.06f, -0.06f), new Vector3(0.3f, 0.05f, 0.05f), woodDark);
                    break;
                case "musgo":
                    // a low mound of moss over a stone
                    Box(vis, new Vector3(0f, 0.06f, 0f), new Vector3(0.5f, 0.12f, 0.4f), stone);
                    Box(vis, new Vector3(0.04f, 0.13f, 0.02f), new Vector3(0.36f, 0.05f, 0.3f), woodDark);
                    break;
                default:
                    // an iron key on the boards (shank, bow and bit; drawn big enough to read at diorama scale)
                    Box(vis, new Vector3(0f, 0.02f, 0f), new Vector3(0.34f, 0.04f, 0.06f), stone);
                    Box(vis, new Vector3(-0.2f, 0.02f, 0f), new Vector3(0.12f, 0.04f, 0.14f), stone);
                    Box(vis, new Vector3(0.15f, 0.02f, 0.06f), new Vector3(0.05f, 0.04f, 0.08f), stone);
                    break;
            }
            // and the floating mark every loot has
            Box(vis, new Vector3(0f, 0.8f, 0f), new Vector3(0.1f, 0.1f, 0.1f), glow);
            return go;
        }

        /// <summary>
        /// The NPC of the marker after the Bruma took him: a Taken (the coachman keeps his top hat and is tougher).
        /// Saved as killed under "Tomado &lt;marker id&gt;", like any enemy of a marker.
        /// </summary>
        public GameObject SpawnTakenAt(Transform parent, MapMarker m, Vector3 p)
        {
            string name = "Tomado " + m.id;
            if (BrumaPx.Save.WorldState.Killed.Contains(name)) return null;
            if (parent == null) parent = transform;
            p.y = 0f;
            var g = Spawn("Tomado", p, 200f, 1f, parent);
            if (g == null) return null;
            g.name = name;
            if (ActorSpriteDriver.Attach(g, NpcFate.TakenSprite(m), ActorSpriteDriver.Mode.Enemy) == null)
                ActorSpriteDriver.Attach(g, "Tomado", ActorSpriteDriver.Mode.Enemy);
            var brain = g.GetComponent<BrumaPx.Combat.EnemyBrain>();
            if (brain != null) brain.healthScale = NpcFate.TakenHealth(m);
            return g;
        }

        // NPCs with a sprite of their own, found by the label of the marker. The rest keep the hooded figure.
        /// <summary>Sprite id -> key of its dialogue portraits (Resources/Retratos/&lt;key&gt;_&lt;mood&gt;.png).</summary>
        static string PortraitId(string spriteId)
        {
            switch (spriteId)
            {
                case "MedicoPeste": return "medico";
                case "Lenador": return "lenador";
                case "Curandera": return "curandera";
                case "Superviviente": return "superviviente";
                case "Guardia": return "guardia";
                case "Cochero": return "cochero";
            }
            return null;
        }

        static string NpcSpriteId(string label)
        {
            if (string.IsNullOrEmpty(label)) return null;
            string l = label.ToLowerInvariant();
            if (l.Contains("médico") || l.Contains("medico") || l.Contains("peste")) return "MedicoPeste";
            if (l.Contains("leñador") || l.Contains("lenador")) return "Lenador";
            if (l.Contains("curandera")) return "Curandera";
            if (l.Contains("superviviente")) return "Superviviente";
            if (l.Contains("guardia")) return "Guardia";
            if (l.Contains("cochero")) return "Cochero";
            return null;
        }

        bool _phaseSpawn;

        /// <summary>
        /// The enemies of a marker that comes with a jump (phase 1 or 2 in the map tool), under their own root, in
        /// the same places every time. Stage5 calls it when the hero comes near and the jump has happened.
        /// </summary>
        public GameObject SpawnPhaseGroup(MapMarker m)
        {
            string key = EnemyKey(m.type);
            if (key == null) return null;
            var root = new GameObject("Fase " + m.id);
            root.transform.SetParent(transform, false);
            _phaseSpawn = true;
            try { SpawnEnemies(root.transform, m, new Vector3(m.x, 0f, m.z), key, new System.Random(m.id.GetHashCode() ^ 0x5A17)); }
            finally { _phaseSpawn = false; }
            return root;
        }

        /// <summary>The prefab of an enemy marker type, or null if the type is not an enemy.</summary>
        public static string EnemyKey(string type)
        {
            switch (type)
            {
                case "infectado": return "Infectado";
                case "hinchado": return "Hinchado";
                case "sabueso": return "Sabueso";
                case "saqueador": return "Saqueador";
                case "ballestero": return "Ballestero";
                case "emboscador": return "Emboscador";
                case "tomado": return "Tomado";
                default: return null;
            }
        }

        /// <summary>The material of the Bruma clouds (the one the bloated infected leave), for clouds made elsewhere.</summary>
        public Material BrumaCloudMaterial
        {
            get
            {
                GameObject p;
                if (!_prefabs.TryGetValue("Hinchado", out p) || p == null) return null;
                var t = p.GetComponent<BrumaPx.Combat.EnemyTraits>();
                return t != null ? t.cloudMaterial : null;
            }
        }

        void SpawnEnemies(Transform parent, MapMarker m, Vector3 p, string key, System.Random rng)
        {
            int n = Mathf.Max(1, m.n);
            for (int i = 0; i < n; i++)
            {
                Vector3 pos = n == 1 ? p : Ring(p, 1.8f, i, n, R(rng) * 6f);
                if (MapGrid.BlockedAt(pos.x, pos.z)) pos = p;
                float yaw = Mathf.Round(R(rng) * 8f) * 45f;
                float pick = key == "Infectado" ? R(rng) : 0f;   // drawn even for the dead, so the rest of the chunk stays the same
                string name = key + " " + m.id + (n > 1 ? "." + (i + 1) : string.Empty);
                // a group that comes with a jump (the phase of its marker) is not the chunk's: Stage5 brings it when
                // the jump has happened (claude/capitulo-1-logica.md, stage 5); the draws above still happen
                if (m.phase > 0 && !_phaseSpawn) continue;
                if (BrumaPx.Save.WorldState.Killed.Contains(name)) continue;   // died in an earlier session
                var g = Spawn(key, pos, yaw, 1f, parent);
                if (g == null) continue;
                g.name = name;
                // Blender sprite of the enemy; the infected come in three villagers, picked at random.
                string sprite = key == "Infectado" ? "Infectado" + (1 + (int)(pick * 2.999f)) : key;
                // one who was somebody of Cenizal keeps his looks (the farmhand, Missables)
                string own = Missables.SpriteFor(m.id);
                if (own == null || ActorSpriteDriver.Attach(g, own, ActorSpriteDriver.Mode.Enemy) == null)
                    ActorSpriteDriver.Attach(g, sprite, ActorSpriteDriver.Mode.Enemy);
            }
        }

        /// <summary>
        /// One infected of the story, with the look asked for (1 bald man, 2 woman with a red scarf, 3 farmhand). It
        /// hangs from the map: whoever puts it there takes it away. Saved as killed under its name.
        /// </summary>
        public GameObject SpawnInfected(string name, Vector3 at, float yaw, int look)
        {
            if (BrumaPx.Save.WorldState.Killed.Contains(name)) return null;
            at.y = 0f;
            var g = Spawn("Infectado", at, yaw, 1f, transform);
            if (g == null) return null;
            g.name = name;
            ActorSpriteDriver.Attach(g, "Infectado" + Mathf.Clamp(look, 1, 3), ActorSpriteDriver.Mode.Enemy);
            return g;
        }

        // ------------------------------------------------------------------------------------------ loot

        void SpawnLoot(Transform parent, MapMarker m, Vector3 p, System.Random rng)
        {
            // the cargo of the coach (k41) lies in the burst trunk of the coach model: no box of its own
            // and the pantry of the farm (k49) is the open crate in the farm's stone store
            string ll = (m.label ?? string.Empty).ToLowerInvariant();
            bool inCoach = m.type == "cofre"
                           && ((ll.Contains("carruaje") && Resources.Load<GameObject>("Buildings/CarruajeRoto") != null)
                               || (ll.Contains("granja") && Resources.Load<GameObject>("Buildings/GranjaSaqueada") != null));
            var go = new GameObject("Loot " + m.type + " " + m.id);
            go.transform.SetParent(parent, false);
            go.transform.position = p;
            var loot = go.AddComponent<MapLoot>();
            var vis = new GameObject("Visual").transform;
            vis.SetParent(go.transform, false);
            loot.visual = vis.gameObject;

            switch (m.type)
            {
                case "cofre":
                    loot.title = "Cofre";
                    Box(vis, new Vector3(0f, 0.2f, 0f), new Vector3(0.74f, 0.4f, 0.48f), wood);
                    Box(vis, new Vector3(0f, 0.46f, 0f), new Vector3(0.78f, 0.16f, 0.52f), woodDark);
                    Box(vis, new Vector3(0f, 0.34f, 0.26f), new Vector3(0.1f, 0.12f, 0.04f), glow);
                    int roll = Mathf.Abs(m.id.GetHashCode()) % 5;
                    switch (roll)
                    {
                        case 0: loot.items = new[] { Item("Venda"), Item("Unguento") }; loot.counts = new[] { 1, 1 }; break;
                        case 1: loot.items = new[] { Item("Tonico") }; loot.counts = new[] { 1 }; break;
                        case 2: loot.items = new[] { Item("Tintura"), Item("HierbaSeca") }; loot.counts = new[] { 1, 2 }; break;
                        case 3: loot.items = new[] { Item("Unguento") }; loot.counts = new[] { 1 }; break;
                        default: loot.items = new[] { Item("Venda") }; loot.counts = new[] { 2 }; break;
                    }
                    break;
                case "hierbas":
                    loot.title = "Hierbas";
                    for (int i = 0; i < 4; i++)
                        Box(vis, new Vector3(Mathf.Cos(i * 1.6f) * 0.18f, 0.16f, Mathf.Sin(i * 1.6f) * 0.18f), new Vector3(0.05f, 0.32f, 0.05f), stone);
                    loot.items = new[] { Item("HierbaSeca") };
                    loot.counts = new[] { 2 + rng.Next(2) };
                    break;
                case "venda":
                    loot.title = "Vendas";
                    Box(vis, new Vector3(0f, 0.08f, 0f), new Vector3(0.3f, 0.14f, 0.2f), stone);
                    loot.items = new[] { Item("Venda") };
                    loot.counts = new[] { 1 + rng.Next(2) };
                    break;
                default:
                    loot.title = "Prenda";
                    Box(vis, new Vector3(0f, 0.06f, 0f), new Vector3(0.5f, 0.1f, 0.4f), woodDark);
                    int idx;
                    if (_prendaIndex.TryGetValue(m.id, out idx) && armors != null && armors.Length > 0)
                        loot.armor = armors[idx % armors.Length];
                    break;
            }
            Box(vis, new Vector3(0f, 0.95f, 0f), new Vector3(0.1f, 0.1f, 0.1f), glow);
            if (inCoach)
            {
                for (int i = vis.childCount - 1; i >= 0; i--) Destroy(vis.GetChild(i).gameObject);
                loot.title = m.label;
                loot.radius = 1.4f;
            }
        }

        static void Box(Transform parent, Vector3 lpos, Vector3 size, Material mat)
        {
            var c = GameObject.CreatePrimitive(PrimitiveType.Cube);
            Destroy(c.GetComponent<Collider>());
            c.transform.SetParent(parent, false);
            c.transform.localPosition = lpos;
            c.transform.localScale = size;
            if (mat != null) c.GetComponent<MeshRenderer>().sharedMaterial = mat;
        }

        // ------------------------------------------------------------------------------------------ points of interest

        void Decor(Transform parent, MapMarker m, Vector3 p, System.Random rng)
        {
            string l = (m.label ?? string.Empty).ToLowerInvariant();
            if (l.Contains("puente"))
            {
                if (SpawnDeck(m, parent) == null)
                    for (int i = 0; i < 4; i++) Spawn("RockSmall", Ring(p, 2.6f, i, 4, 0.8f), 0f, 1f, parent);
            }
            else if (l.Contains("torre"))
            {
                if (SpawnBuilding("TorreDerruida", p, 0f, parent) == null)
                {
                    Spawn("RuinedHut", p, 0f, 1.2f, parent);
                    for (int i = 0; i < 3; i++) Spawn("RockBig", Ring(p, 4.2f, i, 3, 0.3f), 0f, 1f, parent);
                }
            }
            else if (l.Contains("capilla"))
            {
                // the chapel stands a little south of the marker, so that its medkit (k43) lies inside the walls;
                // the graveyard runs south of it, with an old dead tree at its corner
                if (SpawnBuilding("CapillaRuinas", p + new Vector3(0f, 0f, -2.2f), 0f, parent) != null)
                    Spawn("Tree", p + new Vector3(7.6f, 0f, -14.5f), 40f, 1.3f, parent);
                else
                {
                    Spawn("RuinedHut", p, 0f, 1.1f, parent);
                    Spawn("Cross", p + new Vector3(4f, 0f, 0f), 15f, 1f, parent);
                    Spawn("Cross", p + new Vector3(-4f, 0f, 1f), -10f, 1f, parent);
                    Spawn("StoneA", p + new Vector3(0f, 0f, -4f), 0f, 1f, parent);
                }
            }
            else if (l.Contains("campamento"))
            {
                // the plague doctor's camp on the bank of the Rio Ceniza: the marker stands at the water's edge
                // (turned over once he fled, at the second jump: Jump2Scenery)
                if (SpawnBuilding(Jump2Scenery.CampBuilding, p, 0f, parent) == null && SpawnBuilding("CampamentoMedico", p, 0f, parent) == null)
                    Spawn("StoneA", p, 0f, 1f, parent);
            }
            else if (l.Contains("colgados"))
            {
                for (int i = 0; i < 3; i++) Spawn("Tree", Ring(p, 2.6f, i, 3, 0.5f), R(rng) * 360f, 1.4f, parent);
                Spawn("Cadaver", p + new Vector3(0.6f, 0f, 0.3f), 0f, 1f, parent);
            }
            else if (l.Contains("granja"))
            {
                // the looted farm: house, pantry, pigsty, haystack and the field of dead wheat
                if (SpawnBuilding("GranjaSaqueada", p, 0f, parent) != null) return;
                Spawn("RuinedHut", p + new Vector3(0f, 0f, 3.5f), 0f, 1f, parent);
                Spawn("Cart", p + new Vector3(-3.5f, 0f, -2f), 70f, 1f, parent);
                for (int i = 0; i < 4; i++) Spawn("Fence", Ring(p, 5.6f, i, 4, 0.8f), i % 2 == 0 ? 0f : 90f, 1f, parent);
            }
            else if (l.Contains("cueva"))
            {
                for (int i = 0; i < 7; i++)
                    if (i != 2) Spawn("RockBig", Ring(p, 4.2f, i, 7, 0.2f), R(rng) * 360f, 1.5f + R(rng) * 0.6f, parent);
                Spawn("Foco", p, 0f, 1f, parent);
            }
            else if (l.Contains("derrumbe"))
            {
                Vector3 at;
                GameObject slide = DerrumbeSpot(m, out at) ? SpawnBuilding("Derrumbe", at, 0f, parent) : null;
                if (slide != null)
                {
                    var note = slide.AddComponent<PlaceNotice>();
                    note.radius = 9f;
                    note.text = "El derrumbe tapó el paso por donde llegó el carruaje: no hay vuelta atrás.";
                    return;
                }
                for (int i = 0; i < 6; i++)
                    Spawn("RockBig", p + new Vector3((R(rng) - 0.5f) * 3f, 0f, (i - 2.5f) * 1.9f), R(rng) * 360f, 1.9f, parent);
            }
            else if (l.Contains("fosa"))
            {
                for (int i = 0; i < 5; i++) Spawn("Cross", Ring(p, 3.2f, i, 5, 0.4f), R(rng) * 40f - 20f, 1f, parent);
                Spawn("Cadaver", p + new Vector3(0.5f, 0f, 0f), 0f, 1f, parent);
                Spawn("Cadaver", p + new Vector3(-1.2f, 0f, 1f), 0f, 1f, parent);
                Graves.AtPit(parent, p);
            }
            else if (l.Contains("cantera"))
            {
                for (int i = 0; i < 4; i++) Spawn("RockBig", Ring(p, 3.8f, i, 4, 0.6f), R(rng) * 360f, 1.4f, parent);
                Spawn("Cart", p + new Vector3(1f, 0f, -1f), 20f, 1f, parent);
            }
            else if (l.Contains("fuego"))
            {
                Spawn("Foco", p, 0f, 1f, parent);
            }
            else if (l.Contains("caba") && (l.Contains("leñador") || l.Contains("lenador")))
            {
                if (SpawnBuilding("CabanaLenador", p, 0f, parent) == null) Spawn("Hut", p, 0f, 1f, parent);
            }
            else if (l.Contains("caba"))
            {
                Spawn("Hut", p, 0f, 1f, parent);
            }
            else if (l.Contains("carreta"))
            {
                if (SpawnBuilding("CarretaVolcada", p, 20f, parent) == null) Spawn("Cart", p, 120f, 1f, parent);
            }
            else if (l.Contains("pozo"))
            {
                // the dry well: somebody is down there (Chapter1Missables)
                var well = Spawn(HasProp("PozoSeco") ? "PozoSeco" : "Well", p, 0f, 1f, parent);
                if (well != null) well.AddComponent<DryWell>();
            }
            else if (l.Contains("embarcadero"))
            {
                if (SpawnDeck(m, parent) == null)
                    for (int i = 0; i < 3; i++) Spawn("Fence", p + new Vector3(0f, 0f, (i - 1) * 2.2f), 90f, 1f, parent);
            }
            else if (l.Contains("altar"))
            {
                if (SpawnBuilding("AltarTorcido", p, 0f, parent) == null)
                {
                    Spawn("StoneB", p, 0f, 1.5f, parent);
                    Spawn("Cross", p + new Vector3(2.4f, 0f, 0f), 25f, 1f, parent);
                }
            }
            else if (l.Contains("establo"))
            {
                if (SpawnBuilding("EstabloQuemado", p, 0f, parent) == null)
                {
                    Spawn("RuinedHut", p, 0f, 1.1f, parent);
                    Spawn("Fence", p + new Vector3(4.5f, 0f, 1f), 0f, 1f, parent);
                    Spawn("Fence", p + new Vector3(4.5f, 0f, -2f), 0f, 1f, parent);
                }
            }
            else
            {
                Spawn("StoneA", p, 0f, 1f, parent);
            }
        }

        // (2026-12-25: the old OnGUI banner, boss bar and prompt were removed; the pixel HUD draws them.)
    }

    static class MapMath
    {
        public static bool IsBlocked(int c, int r) { return MapGrid.IsBlockedId(MapGrid.IdAt(c, r)); }
    }
}
