using System.Collections.Generic;
using BrumaPx.Atmosphere;
using BrumaPx.Combat;
using BrumaPx.UI;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Audio
{
    /// <summary>
    /// Sounds of the world. AudioManager adds it; it watches what the world scripts already do.
    /// - Doors open and close (creak and latch), take blows (wood, and the padlock rattling) and break.
    /// - The trapdoor to the basement, the wardrobe that slides aside.
    /// - Searching furniture (chest, wardrobe, barrel or crate, shelf, basket, cloth) and the loot window: found
    ///   something, nothing, or it did not fit. Taking loot from the ground. Resting at a refuge.
    /// - Positional loops: every fire (hearths and campfires: warm lights that flicker hard) crackles, cauldrons
    ///   bubble, the mill wheel splashes and groans. Loops far from the hero are paused.
    /// </summary>
    public sealed class WorldAudio : MonoBehaviour
    {
        sealed class DoorState { public BuildingDoor door; public bool open, broken; }

        readonly List<DoorState> _doors = new List<DoorState>();
        readonly List<BuildingWardrobe> _wardrobes = new List<BuildingWardrobe>();
        readonly HashSet<BuildingWardrobe> _wardrobeOpen = new HashSet<BuildingWardrobe>();
        readonly List<AudioSource> _loops = new List<AudioSource>();
        static readonly HashSet<Health> DoorHealths = new HashSet<Health>();

        float _scan, _loopCheck;
        bool _wasBusy;

        AudioManager Am { get { return AudioManager.Instance; } }

        /// <summary>True when this Health is the lock of a door (its blows are wood, not flesh).</summary>
        public static bool IsDoor(Health h) { return h != null && DoorHealths.Contains(h); }

        void OnEnable()
        {
            Health.AnyDamaged += OnAnyDamaged;
            LootWindow.Shown += OnLoot;
            MapLoot.Picked += OnPicked;
            RefugeRest.Rested += OnRested;
            BedNap.Napped += OnNapped;
            WashWell.Washed += OnWashed;
        }

        void OnDisable()
        {
            Health.AnyDamaged -= OnAnyDamaged;
            LootWindow.Shown -= OnLoot;
            MapLoot.Picked -= OnPicked;
            RefugeRest.Rested -= OnRested;
            BedNap.Napped -= OnNapped;
            WashWell.Washed -= OnWashed;
        }

        void Update()
        {
            if (Am == null) return;
            _scan -= Time.unscaledDeltaTime;
            if (_scan <= 0f) { _scan = Underground.Current != null ? 0.25f : 1f; Scan(); }

            // doors: open, close, break
            for (int i = _doors.Count - 1; i >= 0; i--)
            {
                var d = _doors[i];
                if (d.door == null) { _doors.RemoveAt(i); continue; }
                bool broken = d.door.IsBroken;
                bool open = d.door.IsOpen && !broken;
                Vector3 at = d.door.transform.position + Vector3.up;
                if (broken && !d.broken) Am.Play("sfx_puerta_rompe", at, 1f, AudioChannel.Efectos, 0.03f, 0f);
                else if (!broken && open != d.open) Am.Play(open ? "sfx_puerta_abrir" : "sfx_puerta_cerrar", at, 0.85f, AudioChannel.Efectos, 0.06f, 0.1f);
                d.open = open;
                d.broken = broken;
            }

            // trapdoor: going down or coming up
            bool busy = Underground.Busy;
            if (busy && !_wasBusy)
            {
                var hero = DioramaHeroCache.Hero;
                Am.Play("sfx_trampilla", hero != null ? hero.position + Vector3.up : (Vector3?)null, 0.9f, AudioChannel.Efectos, 0.04f, 0f);
            }
            _wasBusy = busy;

            // the wardrobe that hides the passage
            for (int i = 0; i < _wardrobes.Count; i++)
            {
                var w = _wardrobes[i];
                if (w == null || !w.Opened || _wardrobeOpen.Contains(w)) continue;
                _wardrobeOpen.Add(w);
                Am.Play("sfx_armario", w.transform.position + Vector3.up, 1f, AudioChannel.Efectos, 0.02f, 0f);
            }

            _loopCheck -= Time.unscaledDeltaTime;
            if (_loopCheck <= 0f) { _loopCheck = 0.5f; ManageLoops(); }
        }

        // ------------------------------------------------------------------------------------------ finding things

        void Scan()
        {
            var known = new HashSet<BuildingDoor>();
            foreach (var d in _doors) if (d.door != null) known.Add(d.door);
            foreach (var door in FindObjectsByType<BuildingDoor>(FindObjectsSortMode.None))
            {
                if (door.health != null) DoorHealths.Add(door.health);
                if (known.Contains(door)) continue;
                _doors.Add(new DoorState { door = door, open = door.IsOpen && !door.IsBroken, broken = door.IsBroken });
            }

            // the wardrobe is always rebuilt closed, so one first seen open has just been pushed: Update plays it
            _wardrobes.Clear();
            foreach (var w in FindObjectsByType<BuildingWardrobe>(FindObjectsSortMode.None)) _wardrobes.Add(w);

            // fires: warm lights that flicker hard (hearths, campfires); lanterns flicker less and stay silent
            var lights = PixelLight.All;
            for (int i = 0; i < lights.Count; i++)
            {
                var l = lights[i];
                if (l == null || !IsFire(l)) continue;
                Attach(l.transform, "loop_fuego", l.offset - Vector3.up * 1.2f, 0.6f, 1.5f, 9f);
            }
            foreach (var p in FindObjectsByType<PuffEmitter>(FindObjectsSortMode.None))
                if (p.kind == PuffEmitter.Kind.Bubbles) Attach(p.transform, "loop_caldero", Vector3.zero, 0.55f, 1.5f, 7f);
            foreach (var s in FindObjectsByType<Spinner>(FindObjectsSortMode.None))
                Attach(s.transform, "loop_molino", Vector3.zero, 0.85f, 4f, 26f);
        }

        static bool IsFire(PixelLight l)
        {
            Color c = l.color;
            return l.flicker >= 0.4f && c.r > 0.9f && c.g > 0.45f && c.g < 0.75f && c.b < 0.45f;
        }

        void Attach(Transform parent, string key, Vector3 local, float volume, float min, float max)
        {
            if (parent.Find("Loop " + key) != null) return;
            var s = Am.CreateLoop(key, AudioChannel.Efectos, parent, true);
            s.transform.localPosition = local;
            s.minDistance = min;
            s.maxDistance = max;
            s.volume = volume;
            if (s.clip == null) { Destroy(s.gameObject); return; }
            s.Play();
            s.time = Random.Range(0f, s.clip.length * 0.95f);
            _loops.Add(s);
        }

        void ManageLoops()
        {
            Vector3 ear = Am.ListenerPosition;
            for (int i = _loops.Count - 1; i >= 0; i--)
            {
                var s = _loops[i];
                if (s == null) { _loops.RemoveAt(i); continue; }
                bool near = (s.transform.position - ear).sqrMagnitude < (s.maxDistance + 4f) * (s.maxDistance + 4f);
                if (near && !s.isPlaying && s.gameObject.activeInHierarchy) s.UnPause();
                else if (!near && s.isPlaying) s.Pause();
            }
        }

        // ------------------------------------------------------------------------------------------ events

        void OnAnyDamaged(Health victim, float amount, Vector2 dir)
        {
            if (Am == null || !IsDoor(victim)) return;
            Am.Play("sfx_puerta_golpe", victim.transform.position + Vector3.up, 0.95f, AudioChannel.Efectos, 0.06f, 0.1f);
        }

        void OnLoot(string title, int got, int notFit, Vector3 origin)
        {
            if (Am == null) return;
            Am.Play("sfx_registrar_" + SearchKind(origin), origin + Vector3.up * 0.6f, 0.9f, AudioChannel.Efectos, 0.05f, 0.1f);
            string ui = got > 0 ? "ui_botin" : (notFit > 0 ? "ui_no_cabe" : "ui_nada");
            StartCoroutine(Later(0.55f, ui));
        }

        System.Collections.IEnumerator Later(float seconds, string key)
        {
            yield return new WaitForSecondsRealtime(seconds);
            if (Am != null) Am.Play(key, null, 0.8f, AudioChannel.Interfaz, 0.02f, 0f);
        }

        /// <summary>What kind of furniture is at this point, by its loot table.</summary>
        static string SearchKind(Vector3 at)
        {
            Searchable best = null;
            float bd = 2f * 2f;
            foreach (var s in FindObjectsByType<Searchable>(FindObjectsSortMode.None))
            {
                float d = (s.transform.position - at).sqrMagnitude;
                if (d < bd) { bd = d; best = s; }
            }
            string t = best != null ? (best.table ?? "") : "";
            switch (t)
            {
                case "cofre": return "cofre";
                case "armario": return "armario";
                case "estante": case "botica": case "despensa": case "mesa": return "estante";
                case "canasto": return "mimbre";
                case "comerciante": case "ofrendas": case "saqueador": case "ballestero": case "tumba": return "tela";
                default: return "madera";      // barril, cajón
            }
        }

        void OnPicked(Vector3 at, bool ok)
        {
            if (Am == null) return;
            if (ok) Am.Play("sfx_recoger", at + Vector3.up * 0.4f, 0.8f, AudioChannel.Efectos, 0.05f, 0.1f);
            Am.Play(ok ? "ui_botin" : "ui_no_cabe", null, 0.75f, AudioChannel.Interfaz, 0.02f, 0f);
        }

        void OnRested(Vector3 at)
        {
            if (Am != null) Am.Play("sfx_descanso", null, 0.85f, AudioChannel.Efectos, 0f, 0f);
        }

        // a nap in a bed: the rest sound, softer (HouseComforts)
        void OnNapped(Vector3 at)
        {
            if (Am != null) Am.Play("sfx_descanso", null, 0.55f, AudioChannel.Efectos, 0.03f, 0f);
        }

        // washing a wound at the well of Cenizal: the bucket in the water
        void OnWashed(Vector3 at)
        {
            if (Am != null) Am.Play("sfx_chapoteo", at + Vector3.up * 0.6f, 0.9f, AudioChannel.Efectos, 0.06f, 0.1f);
        }
    }
}
