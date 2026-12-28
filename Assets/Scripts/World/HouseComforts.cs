using System.Collections;
using System.Collections.Generic;
using BrumaPx.Atmosphere;
using BrumaPx.Combat;
using BrumaPx.Menu;
using BrumaPx.Player;
using UnityEngine;
using UnityEngine.UI;

namespace BrumaPx.World
{
    /// <summary>
    /// What the furniture of a house is good for (claude/edificios.md, "Muebles con función", Francis 2026-12-25):
    /// - Beds (<see cref="RestBed"/>): "Acostarse un rato". An hour goes by behind a short fade and the stamina comes
    ///   back. It does not heal and does not save (that is the refuges' job), and nobody lies down with enemies near.
    /// - Lit hearths (<see cref="Warmth"/>): standing by a fire the stamina comes back faster. The fire of a
    ///   boarded-up house is out.
    /// - The well of Cenizal (<see cref="WashWell"/>): "Lavarse las heridas". Clean water on one open wound: it is
    ///   left cleaned, ready for the bandage, but the Bruma already in it stays.
    /// </summary>
    public static class HouseComforts
    {
        // beds in the local space of each building prefab (already at the importer's scale: 1.6 the houses, 1.4 the
        // cabin): centre x, z.
        // From tools/blender/casa_build.py interior() and cabana_lenador_build.py bed().
        static readonly Dictionary<string, Vector2[]> Beds = new Dictionary<string, Vector2[]>
        {
            { "CasaPiedra", new[] { new Vector2(-3.70f, 3.25f) } },
            { "CasaEntramado", new[] { new Vector2(-5.22f, 3.65f), new Vector2(-5.99f, -2.87f) } },
            { "CabanaLenador", new[] { new Vector2(-3.33f, -1.44f) } },
        };

        /// <summary>MapWorld.SpawnBuilding calls this for every building it puts in the world.</summary>
        public static void Furnish(GameObject building, string id)
        {
            Vector2[] beds;
            if (building == null || id == null || !Beds.TryGetValue(id, out beds)) return;
            Transform cabin = building.transform.Find("Cabin");
            if (cabin == null) cabin = building.transform;
            for (int i = 0; i < beds.Length; i++)
            {
                var go = new GameObject("Cama " + i);
                go.transform.SetParent(cabin, false);
                go.transform.position = building.transform.TransformPoint(new Vector3(beds[i].x, 0f, beds[i].y));
                go.AddComponent<RestBed>();
            }
        }

        /// <summary>A house nobody lives in any more (boarded up): its hearth is out, no embers, no light.</summary>
        public static void PutOutHearth(GameObject building)
        {
            if (building == null) return;
            Transform cabin = building.transform.Find("Cabin");
            if (cabin == null) return;
            var glow = cabin.Find("glow");
            if (glow != null) glow.gameObject.SetActive(false);
            foreach (var l in cabin.GetComponentsInChildren<PixelLight>(true))
                if (l.transform.parent == cabin && l.gameObject.name == "Light") l.gameObject.SetActive(false);
        }

        /// <summary>Is any enemy close and awake enough to keep the hero from lying down?</summary>
        public static bool EnemiesNear(Vector3 p)
        {
            foreach (var e in EnemyBrain.All)
            {
                if (e == null || e.Dormant || !e.isActiveAndEnabled) continue;
                var s = e.Current;
                if (s == EnemyBrain.State.Dead) continue;
                float d = (e.transform.position - p).sqrMagnitude;
                bool alert = s == EnemyBrain.State.Chase || s == EnemyBrain.State.Attack || s == EnemyBrain.State.Investigate
                             || s == EnemyBrain.State.Search || s == EnemyBrain.State.Special;
                if (d < 9f * 9f || (alert && d < 24f * 24f)) return true;
            }
            return false;
        }

        /// <summary>Can the hero use a piece of furniture this frame (no talk, no window, nothing more urgent)?</summary>
        internal static bool HeroFree(Transform hero)
        {
            if (hero == null || Inventory.MenuOpen || TimeJump.Running || BedNap.Running) return false;
            if (Searchable.HasTarget) return false;                 // something to search right here comes first
            var dh = hero.GetComponent<DioramaHero>();
            if (dh != null && (dh.PromptNpc != null || (dh.dialogue != null && dh.dialogue.IsOpen))) return false;
            var h = hero.GetComponent<Health>();
            return h == null || !h.IsDead;
        }
    }

    /// <summary>A bed: "[Interactuar] Acostarse un rato" (see HouseComforts).</summary>
    public sealed class RestBed : MonoBehaviour
    {
        public float radius = 1.75f;

        static readonly List<RestBed> Active = new List<RestBed>();
        Building _house;

        void Awake() { _house = GetComponentInParent<Building>(); }
        static int _frame = -1;
        static float _cooldown;

        void OnEnable() { Active.Add(this); }
        void OnDisable() { Active.Remove(this); }

        void Update()
        {
            if (_frame == Time.frameCount) return;          // one of them picks the nearest bed for all
            _frame = Time.frameCount;
            var hero = DioramaHeroCache.Hero;
            if (!HouseComforts.HeroFree(hero) || Refuge.At(hero.position) != null) return;
            RestBed best = null;
            float bd = float.MaxValue;
            for (int i = 0; i < Active.Count; i++)
            {
                var b = Active[i];
                if (b == null || (b._house != null && !b._house.Contains(hero.position))) continue;   // not through the wall
                Vector3 d = b.transform.position - hero.position;
                d.y = 0f;
                if (d.sqrMagnitude < b.radius * b.radius && d.sqrMagnitude < bd) { bd = d.sqrMagnitude; best = b; }
            }
            if (best == null) return;
            MapLoot.SetPrompt("[Interactuar] Acostarse un rato");
            if (Time.unscaledTime < _cooldown || !DioramaInput.InteractPressed()) return;
            _cooldown = Time.unscaledTime + 1f;
            if (HouseComforts.EnemiesNear(hero.position)) { MapWorld.Banner("No puedes acostarte con enemigos cerca.", 3f); return; }
            BedNap.Begin();
        }
    }

    /// <summary>
    /// The nap of a bed: the picture goes to black in Bayer steps, an hour goes by on the day clock (the chapter
    /// clock counts it by itself), the stamina comes back, the picture returns. No healing, no saving.
    /// </summary>
    public sealed class BedNap : MonoBehaviour
    {
        public static bool Running { get; private set; }
        /// <summary>The hero lay down (sound listens).</summary>
        public static event System.Action<Vector3> Napped;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Running = false; }

        static readonly Color32 Black = PixelCanvas.Hex("141210");
        static readonly Color32 TextOn = PixelCanvas.Hex("9a968c");

        PixelCanvas _canvas;
        PixelFont _font;

        public static void Begin()
        {
            if (Running) return;
            Running = true;
            new GameObject("Siesta").AddComponent<BedNap>();
        }

        void Start()
        {
            _canvas = new PixelCanvas();
            _font = new PixelFont(Resources.Load<Texture2D>("Menu/menu_font"), Resources.Load<TextAsset>("Menu/menu_font"));
            var cv = gameObject.AddComponent<Canvas>();
            cv.renderMode = RenderMode.ScreenSpaceOverlay;
            cv.sortingOrder = 880;
            var img = new GameObject("Imagen").AddComponent<RawImage>();
            img.transform.SetParent(transform, false);
            var rt = img.rectTransform;
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = rt.offsetMax = Vector2.zero;
            img.texture = _canvas.Texture;
            img.raycastTarget = false;
            var fit = img.gameObject.AddComponent<AspectRatioFitter>();
            fit.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
            fit.aspectRatio = (float)PixelCanvas.W / PixelCanvas.H;
            StartCoroutine(Run());
        }

        IEnumerator Run()
        {
            var hero = FindFirstObjectByType<DioramaHero>();
            var combat = hero != null ? hero.GetComponent<HeroCombat>() : null;
            var health = hero != null ? hero.GetComponent<Health>() : null;
            Lock(hero, combat, health, true);
            if (Napped != null && hero != null) Napped(hero.transform.position);

            yield return Fade(0.9f, true);
            var sky = FindFirstObjectByType<DayNightWeather>();
            if (sky != null) sky.timeOfDay = Mathf.Repeat(sky.timeOfDay + 1f, 24f);
            if (combat != null) combat.RestoreStamina(9999f);
            const string line = "Pasa una hora.";
            for (float t = 0f; t < 1.4f; t += Time.unscaledDeltaTime)
            {
                _canvas.Fill(0, 0, PixelCanvas.W, PixelCanvas.H, Black);
                if (t > 0.3f) _font.Draw(_canvas, line, PixelCanvas.W / 2 - _font.Measure(line) / 2, PixelCanvas.H / 2 - 6, TextOn);
                _canvas.Apply();
                yield return null;
            }
            yield return Fade(0.9f, false);
            Lock(hero, combat, health, false);
            MapWorld.Banner("Te levantas descansado. No es lo mismo que dormir en un refugio.", 3.5f);
            Running = false;
            Destroy(gameObject);
        }

        static void Lock(DioramaHero hero, HeroCombat combat, Health health, bool on)
        {
            if (hero != null) hero.MovementLocked = on;
            if (combat != null) combat.InputLocked = on;
            if (health != null) health.Invulnerable = on;
        }

        IEnumerator Fade(float seconds, bool toBlack)
        {
            for (float t = 0f; t <= seconds; t += Time.unscaledDeltaTime)
            {
                float k = Mathf.Floor(t / seconds * 8f) / 8f;
                float cover = toBlack ? k : 1f - k;
                for (int y = 0; y < PixelCanvas.H; y++)
                    for (int x = 0; x < PixelCanvas.W; x++)
                        _canvas.Buf[_canvas.Index(x, y)] = PixelCanvas.BayerAbove(x, y, 1f - cover) ? new Color32(0, 0, 0, 0) : Black;
                _canvas.Apply();
                yield return null;
            }
            for (int i = 0; i < _canvas.Buf.Length; i++) _canvas.Buf[i] = toBlack ? Black : new Color32(0, 0, 0, 0);
            _canvas.Apply();
        }
    }

    /// <summary>
    /// The warmth of a lit fire: the hearths of the houses and refuges (warm flickering PixelLights that hang from a
    /// Building or a Refuge). HeroCombat asks At() every frame for its stamina.
    /// </summary>
    public static class Warmth
    {
        /// <summary>How close to the flame (metres) the hero has to stand to feel it.</summary>
        public const float Reach = 3.2f;

        static readonly Dictionary<int, bool> IsFire = new Dictionary<int, bool>();
        static bool _said;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { IsFire.Clear(); _said = false; }

        /// <summary>Is there a lit fire within reach of this point?</summary>
        public static bool At(Vector3 p)
        {
            var all = PixelLight.All;
            for (int i = 0; i < all.Count; i++)
            {
                var l = all[i];
                if (l == null || l.intensity <= 0f || !Fire(l)) continue;
                Vector3 d = l.WorldPosition - p;
                d.y = 0f;
                if (d.sqrMagnitude < Reach * Reach) return true;
            }
            return false;
        }

        /// <summary>HeroCombat: the hero stands by a fire this frame (the first time, a line says what it does).</summary>
        public static bool HeroWarm(Vector3 p)
        {
            bool warm = At(p);
            if (warm && !_said)
            {
                _said = true;
                MapWorld.Banner("El fuego te calienta: el aguante vuelve antes.", 3.5f);
            }
            return warm;
        }

        static bool Fire(PixelLight l)
        {
            bool f;
            int id = l.GetInstanceID();
            if (IsFire.TryGetValue(id, out f)) return f;
            Color c = l.color;
            bool warmColour = c.r >= 0.9f && c.b <= 0.45f && c.g < c.r;
            bool inPlace = l.GetComponentInParent<Building>() != null || l.GetComponentInParent<Refuge>() != null;
            f = warmColour && inPlace && l.flicker >= 0.3f && l.radius >= 2.8f;
            IsFire[id] = f;
            return f;
        }
    }

    /// <summary>The well of Cenizal: "[Interactuar] Lavarse las heridas" (see HouseComforts).</summary>
    public sealed class WashWell : MonoBehaviour
    {
        public float radius = 3.3f;          // the trough stands to one side of the ring
        float _cooldown;

        void Update()
        {
            var hero = DioramaHeroCache.Hero;
            if (!HouseComforts.HeroFree(hero)) return;
            Vector3 d = transform.position - hero.position;
            d.y = 0f;
            if (d.sqrMagnitude > radius * radius) return;
            MapLoot.SetPrompt("[Interactuar] Lavarse las heridas");
            if (Time.unscaledTime < _cooldown || !DioramaInput.InteractPressed()) return;
            _cooldown = Time.unscaledTime + 1f;
            var body = hero.GetComponent<HeroBody>();
            string zone = body != null ? body.WashOneWound() : null;
            if (zone == null)
            {
                MapWorld.Banner(body != null && body.HasOpenWound ? "Tus heridas ya están limpias: falta vendarlas." : "No tienes heridas abiertas que lavar.", 3f);
                return;
            }
            if (Washed != null) Washed(transform.position);      // HeroBody already says which wound and what is left
        }

        /// <summary>The hero washed a wound (sound listens).</summary>
        public static event System.Action<Vector3> Washed;
    }
}
