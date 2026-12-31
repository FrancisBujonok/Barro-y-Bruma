using BrumaPx.Data;
using BrumaPx.Player;
using BrumaPx.Save;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// Something lying on the ground that the hero picks up with the interact key: a chest, herbs, a bandage or a
    /// piece of clothing. Prototype visuals; the contents come from the map markers.
    /// </summary>
    public sealed class MapLoot : MonoBehaviour
    {
        public string title = "Cofre";
        public ItemDef[] items;
        public int[] counts;
        public ArmorDef armor;
        public float radius = 1.7f;
        public GameObject visual;

        static MapLoot _near;
        static int _nearFrame = -1;
        /// <summary>The hero tried to take loot from the ground: where, and whether anything fit (sound listens).</summary>
        public static event System.Action<Vector3, bool> Picked;

        bool _taken;

        // Play in the editor keeps statics between runs: a prompt left from the last run (with a frame number
        // from that run, higher than this one's) would stay on screen until something else asked for one.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            _near = null;
            _nearFrame = -1;
            _extra = string.Empty;
            _extraFrame = -1;
        }

        string Key { get { return WorldState.PlaceKey("suelo", transform.position); } }

        void Start()
        {
            // picked up in an earlier session: nothing is left on the ground
            if (!WorldState.LootTaken.Contains(Key)) return;
            _taken = true;
            if (visual != null) visual.SetActive(false);
        }

        void Update()
        {
            if (_taken) return;
            var hero = DioramaHeroCache.Hero;
            if (hero == null) return;
            Vector3 d = transform.position - hero.position;
            d.y = 0f;
            if (d.sqrMagnitude > radius * radius) return;

            _near = this;
            _nearFrame = Time.frameCount;

            if (DioramaInput.InteractPressed()) Take(hero);
        }

        void Take(Transform hero)
        {
            string got = string.Empty;
            var inv = hero.GetComponent<Inventory>();
            var eq = hero.GetComponent<Equipment>();

            if (armor != null && eq != null && eq.Add(armor)) got += armor.name + ", ";
            if (items != null && inv != null)
            {
                for (int i = 0; i < items.Length; i++)
                {
                    if (items[i] == null) continue;
                    int n = counts != null && i < counts.Length ? counts[i] : 1;
                    int left = inv.Add(items[i], n);
                    if (n - left > 0) got += items[i].DisplayName + " x" + (n - left) + ", ";
                }
            }

            if (Picked != null) Picked(transform.position, got.Length > 0);
            if (got.Length == 0) { MapWorld.Banner("No te cabe nada mas", 2f); return; }
            _taken = true;
            WorldState.LootTaken.Add(Key);
            if (visual != null) visual.SetActive(false);
            MapWorld.Banner(title + ": " + got.TrimEnd(',', ' '), 3f);
        }

        /// <summary>The prompt line for the loot the hero stands next to (empty when none).</summary>
public static string Prompt()
        {
            if (_near != null && _nearFrame >= Time.frameCount - 1 && !_near._taken) return "[Interactuar] " + _near.title;
            if (_extra.Length > 0 && _extraFrame >= Time.frameCount - 1) return _extra;
            return string.Empty;
        }

        static string _extra = string.Empty;
        static int _extraFrame = -1;

        /// <summary>The hero stands next to loot he can pick up: the interact key is for that.</summary>
        public static bool HasTarget { get { return _near != null && _nearFrame >= Time.frameCount - 1 && !_near._taken; } }

        /// <summary>Something already answers to the interact key this frame.</summary>
        public static bool PromptTaken { get { return HasTarget || _extraFrame == Time.frameCount; } }

        /// <summary>Another world object (a refuge) asks for its prompt line this frame.</summary>
        public static void SetPrompt(string text)
        {
            _extra = text;
            _extraFrame = Time.frameCount;
        }
    }

    /// <summary>Finds the hero once; props do not need a reference wired in the scene.</summary>
    public static class DioramaHeroCache
    {
        static Transform _hero;

        public static Transform Hero
        {
            get
            {
                if (_hero == null)
                {
                    var h = Object.FindFirstObjectByType<DioramaHero>();
                    if (h != null) _hero = h.transform;
                }
                return _hero;
            }
        }
    }
}
