using System.Collections.Generic;
using BrumaPx.Data;
using BrumaPx.Player;
using BrumaPx.Save;
using BrumaPx.UI;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// Furniture that can be searched with the interact key: a chest, a wardrobe, a shelf, barrels, crates.
    /// What it holds is rolled from a loot table (MapWorld.RollLoot) with a seed taken from where it stands, so the
    /// same piece always holds the same; once emptied it stays empty for the rest of the session, even when its
    /// chunk is built again. What does not fit in the bag stays inside for later. A small window shows the result.
    /// </summary>
    public sealed class Searchable : MonoBehaviour
    {
        [Tooltip("Title of the loot window.")]
        public string displayName = "Arcon";
        [Tooltip("What the prompt says after the verb.")]
        public string what = "el arcon";
        [Tooltip("The verb of the prompt (the lake: \"Llenar el frasco con\").")]
        public string verb = "Revisar";
        [Tooltip("Loot table: cofre, armario, estante, despensa, botica, medico, barril, cajon, canasto, tumba.")]
        public string table = "barril";
        public float radius = 1.4f;
        [Tooltip("Fixed name for the saved state instead of where it stands (the Rey Sapo's remains: the body of the fight and the one laid down after loading are the same piece).")]
        public string keyOverride;
        [Header("Work (0: it opens at once)")]
        [Tooltip("Seconds of work before what is inside shows (digging up a grave).")]
        public float workSeconds;
        public float workNoise;
        public string workText = string.Empty, workSound = string.Empty;

        sealed class Left
        {
            public List<KeyValuePair<ItemDef, int>> items = new List<KeyValuePair<ItemDef, int>>();
            public ArmorDef armor;
        }

        static readonly List<Searchable> Active = new List<Searchable>();
        static readonly HashSet<string> Emptied = new HashSet<string>();
        static readonly Dictionary<string, Left> Leftovers = new Dictionary<string, Left>();
        static int _frame = -1;
        static int _targetFrame = -10;

        /// <summary>The hero stands next to something to search (this frame or the last): other interactions wait.</summary>
        public static bool HasTarget { get { return _targetFrame >= Time.frameCount - 1; } }

        string Key
        {
            get
            {
                if (!string.IsNullOrEmpty(keyOverride)) return table + ":" + keyOverride;
                Vector3 p = transform.position;
                return table + ":" + Mathf.RoundToInt(p.x * 4f) + "," + Mathf.RoundToInt(p.z * 4f);
            }
        }

        public bool IsEmptied { get { return Emptied.Contains(Key); } }

        /// <summary>The doctor's chest in his tent: the key of the woodcutter's shackles is in it (claude/capitulo-1-logica.md).</summary>
        public bool IsDoctorChest { get { return table == "cofre" && displayName != null && displayName.ToLowerInvariant().Contains("médico"); } }

        /// <summary>The key is still inside (the chest stays searchable for it even when empty otherwise).</summary>
        bool KeyInside { get { return IsDoctorChest && !ChapterState.Has(NpcFate.FlagLlave); } }

        /// <summary>Asked before searching: a reason not to (the doctor sees the hero at his chest), or null.</summary>
        public static System.Func<Searchable, string> Refusal;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { ResetAll(); }

        /// <summary>Every piece full again (a new game, or before a saved one is read).</summary>
        public static void ResetAll()
        {
            Emptied.Clear();
            Leftovers.Clear();
        }

        /// <summary>Writes which pieces are empty and what was left inside the rest.</summary>
        public static void WriteTo(SaveData d)
        {
            var e = new string[Emptied.Count];
            Emptied.CopyTo(e);
            d.emptied = e;
            var list = new List<Leftover>();
            foreach (var kv in Leftovers)
            {
                var lo = new Leftover { key = kv.Key, armor = kv.Value.armor != null ? kv.Value.armor.Id : string.Empty };
                lo.itemIds = new string[kv.Value.items.Count];
                lo.counts = new int[kv.Value.items.Count];
                for (int i = 0; i < kv.Value.items.Count; i++)
                {
                    lo.itemIds[i] = kv.Value.items[i].Key != null ? kv.Value.items[i].Key.Id : string.Empty;
                    lo.counts[i] = kv.Value.items[i].Value;
                }
                list.Add(lo);
            }
            d.leftovers = list.ToArray();
        }

        public static void ReadFrom(SaveData d)
        {
            ResetAll();
            if (d.emptied != null) foreach (var k in d.emptied) if (!string.IsNullOrEmpty(k)) Emptied.Add(k);
            var cat = SaveCatalog.Instance;
            if (d.leftovers == null || cat == null) return;
            foreach (var lo in d.leftovers)
            {
                if (lo == null || string.IsNullOrEmpty(lo.key)) continue;
                var left = new Left { armor = cat.Armor(lo.armor) };
                for (int i = 0; i < lo.itemIds.Length && i < lo.counts.Length; i++)
                {
                    ItemDef it = cat.Item(lo.itemIds[i]);
                    if (it != null && lo.counts[i] > 0) left.items.Add(new KeyValuePair<ItemDef, int>(it, lo.counts[i]));
                }
                Leftovers[lo.key] = left;
            }
        }

        void OnEnable() { Active.Add(this); }
        void OnDisable() { Active.Remove(this); }

        void Update()
        {
            // one of them picks the nearest piece for everybody, once a frame
            if (_frame == Time.frameCount) return;
            _frame = Time.frameCount;
            if (HeroTask.Busy) { _targetFrame = Time.frameCount; return; }
            var hero = DioramaHeroCache.Hero;
            if (hero == null) return;
            Searchable best = null;
            float bd = float.MaxValue;
            for (int i = 0; i < Active.Count; i++)
            {
                var s = Active[i];
                if (s == null || (s.IsEmptied && !s.KeyInside)) continue;
                Vector3 d = s.transform.position - hero.position;
                d.y = 0f;
                float dist = d.sqrMagnitude;
                if (dist < s.radius * s.radius && dist < bd) { bd = dist; best = s; }
            }
            if (best == null) return;
            _targetFrame = Time.frameCount;
            MapLoot.SetPrompt("[Interactuar] " + (string.IsNullOrEmpty(best.verb) ? "Revisar" : best.verb) + " " + best.what);
            if (!DioramaInput.InteractPressed()) return;
            if (best.workSeconds <= 0f) { best.Search(hero); return; }
            HeroTask.Begin(best.workText, best.workSeconds, best.workNoise, best.workSound, () => { if (best != null && hero != null) best.Search(hero); });
        }

        void Search(Transform hero)
        {
            if (Refusal != null)
            {
                string why = Refusal(this);
                if (why != null) { MapWorld.Banner(why, 3.5f); return; }
            }
            string key = Key;
            Left content;
            int coins = 0;
            if (IsEmptied) content = new Left();          // already emptied: only the doctor's key can still be in it
            else if (!Leftovers.TryGetValue(key, out content))
            {
                content = new Left();
                MapWorld.RollLoot(table, key.GetHashCode(), content.items, out content.armor);
                coins = MapWorld.RollCoins(table, key.GetHashCode());       // only the first time: they go to the purse
            }

            var inv = hero.GetComponent<Inventory>();
            var eq = hero.GetComponent<Equipment>();
            var shown = new List<LootWindow.Entry>();
            var left = new Left();

            if (coins > 0)
            {
                Purse.Add(coins, false);
                shown.Add(new LootWindow.Entry("Monedas", new Color32(0x9A, 0x96, 0x8C, 255), coins, false, "monedas"));
            }
            if (KeyInside)
            {
                var llave = Merchants.Item(NpcFate.KeyItem);
                if (llave != null && inv != null && inv.Add(llave, 1) == 0)
                {
                    shown.Add(new LootWindow.Entry(llave.DisplayName, llave.Tint, 1, false, llave.Id));
                    ChapterState.Set(NpcFate.FlagLlave);
                    Journal.Write("llave", "La llave",
                        "En el arcón del médico, entre papeles con anotaciones de dosis y fechas, había una llave chica de hierro. Es la de un candado.");
                }
                else if (llave != null) shown.Add(new LootWindow.Entry(llave.DisplayName, llave.Tint, 1, true, llave.Id));   // no room: it stays in the chest
            }

            if (content.armor != null)
            {
                bool ok = eq != null && eq.Add(content.armor);
                shown.Add(new LootWindow.Entry(string.IsNullOrEmpty(content.armor.DisplayName) ? content.armor.name : content.armor.DisplayName, new Color32(0x6B, 0x2A, 0x24, 255), 1, !ok, content.armor.Id));
                if (!ok) left.armor = content.armor;
            }
            foreach (var kv in content.items)
            {
                if (kv.Key == null || kv.Value <= 0) continue;
                int notFit = inv != null ? inv.Add(kv.Key, kv.Value) : kv.Value;
                int got = kv.Value - notFit;
                if (got > 0) shown.Add(new LootWindow.Entry(kv.Key.DisplayName, kv.Key.Tint, got, false, kv.Key.Id));
                if (notFit > 0)
                {
                    shown.Add(new LootWindow.Entry(kv.Key.DisplayName, kv.Key.Tint, notFit, true, kv.Key.Id));
                    left.items.Add(new KeyValuePair<ItemDef, int>(kv.Key, notFit));
                }
            }

            if (left.armor == null && left.items.Count == 0)
            {
                Emptied.Add(key);
                Leftovers.Remove(key);
            }
            else Leftovers[key] = left;

            LootWindow.Show(displayName, shown, transform.position);
        }
    }
}
