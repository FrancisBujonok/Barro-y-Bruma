using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using BrumaPx.Atmosphere;
using BrumaPx.Characters;
using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Menu;
using BrumaPx.Player;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Save
{
    /// <summary>
    /// The one saved game. It is written when the hero rests at a refuge (RefugeRest) and read when the menu's
    /// "Continuar" loads the chapter: MapWorld calls Apply once the scene has started, and the hero wakes up at
    /// that refuge with what he had then. "Nueva partida" deletes it. File: partida.json in persistentDataPath.
    /// </summary>
    public static class SaveGame
    {
        const string FileName = "partida.json";

        /// <summary>The next chapter scene that starts must load the saved game (set by the menu's "Continuar").</summary>
        public static bool PendingLoad;

        /// <summary>The last save written or read in this run (tests read it).</summary>
        public static SaveData Last { get; private set; }

        /// <summary>A save was just written (the HUD can show it).</summary>
        public static event Action Saved;

        static float _sessionStart;
        static float _carriedSeconds;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            PendingLoad = false;
            Last = null;
            Saved = null;
            _sessionStart = 0f;
            _carriedSeconds = 0f;
        }

        public static string FilePath { get { return Path.Combine(Application.persistentDataPath, FileName); } }

        public static bool Exists { get { return File.Exists(FilePath); } }

        /// <summary>Forgets the saved game and everything the world remembers (a new game).</summary>
        public static void StartNew()
        {
            if (Exists) File.Delete(FilePath);
            PendingLoad = false;
            Last = null;
            _carriedSeconds = 0f;
            _sessionStart = Time.realtimeSinceStartup;
            ClearWorld();
        }

        static void ClearWorld()
        {
            WorldState.Clear();
            Searchable.ResetAll();
            PlagueLedger.Clear();
            ChapterState.Clear();
            Journal.Clear();
            Purse.Clear();
            Merchants.Clear();
            HeroOrigin.Clear();
            HeroGrowth.Clear();
            HeroSkills.Clear();
        }

        // ------------------------------------------------------------------------------------------ write

        /// <summary>Saves the game as it stands now. The hero must be at the refuge he rested at.</summary>
        public static bool Save(string refugeName) { return Write(refugeName, 0); }

        /// <summary>
        /// The chapter is over: saves what the hero carries and what he did, marked for the next chapter (the menu
        /// reads it). The place is kept too, though the next chapter will start where it starts.
        /// </summary>
        public static bool SaveChapterEnd(int nextChapter) { return Write(string.Empty, nextChapter); }

        static bool Write(string refugeName, int chapter)
        {
            var hero = UnityEngine.Object.FindFirstObjectByType<DioramaHero>();
            if (hero == null) return false;
            try
            {
                SaveData d = Capture(hero, refugeName);
                if (chapter > 0) d.chapter = chapter;
                string json = JsonUtility.ToJson(d, true);
                string tmp = FilePath + ".tmp";
                File.WriteAllText(tmp, json);
                if (File.Exists(FilePath)) File.Delete(FilePath);
                File.Move(tmp, FilePath);
                Last = d;
                GameProgress.MarkSaved(d.chapter);
                if (Saved != null) Saved();
                return true;
            }
            catch (Exception e)
            {
                Debug.LogError("SaveGame: no se pudo guardar la partida: " + e.Message);
                return false;
            }
        }

        static SaveData Capture(DioramaHero hero, string refugeName)
        {
            var d = new SaveData();
            d.version = 2;
            d.chapter = GameProgress.CurrentChapter;
            d.savedAt = DateTime.Now.ToString("yyyy-MM-dd HH:mm");
            d.refuge = refugeName ?? string.Empty;
            d.playSeconds = PlaySeconds;

            Transform t = hero.transform;
            d.x = t.position.x;
            d.z = t.position.z;
            d.yaw = t.eulerAngles.y;

            var sky = UnityEngine.Object.FindFirstObjectByType<DayNightWeather>();
            if (sky != null)
            {
                d.timeOfDay = sky.timeOfDay;
                d.weather = (int)sky.weather;
                d.autoWeather = sky.autoWeather;
            }

            var inv = hero.GetComponent<Inventory>();
            if (inv != null)
            {
                var belt = new string[Inventory.BeltSize];
                var beltN = new int[Inventory.BeltSize];
                for (int i = 0; i < Inventory.BeltSize; i++)
                {
                    ItemStack s = inv.GetBelt(i);
                    belt[i] = s != null && s.item != null ? s.item.Id : string.Empty;
                    beltN[i] = s != null ? s.count : 0;
                }
                d.beltIds = belt;
                d.beltCounts = beltN;
                var bagIds = new List<string>();
                var bagN = new List<int>();
                foreach (ItemStack s in inv.Bag)
                {
                    if (s == null || s.item == null || s.count <= 0) continue;
                    bagIds.Add(s.item.Id);
                    bagN.Add(s.count);
                }
                d.bagIds = bagIds.ToArray();
                d.bagCounts = bagN.ToArray();
            }

            var eq = hero.GetComponent<Equipment>();
            if (eq != null)
            {
                var w = new List<string>();
                foreach (ArmorDef a in eq.Wardrobe) if (a != null) w.Add(a.Id);
                d.wardrobe = w.ToArray();
                d.worn = new string[ArmorSlotInfo.Count];
                for (int s = 0; s < ArmorSlotInfo.Count; s++)
                {
                    ArmorDef a = eq.Worn((ArmorSlot)s);
                    d.worn[s] = a != null ? a.Id : string.Empty;
                }
            }

            var arm = hero.GetComponent<Armament>();
            if (arm != null)
            {
                d.weapon = arm.Weapon != null ? arm.Weapon.Id : string.Empty;
                // the shield is kept even under a two-handed weapon: it comes back when a light one is taken
                WeaponDef sh = arm.OwnedShield;
                d.shield = sh != null ? sh.Id : string.Empty;
                var owned = new List<string>();
                foreach (WeaponDef w in arm.Owned) if (w != null) owned.Add(w.Id);
                d.arsenal = owned.ToArray();
            }

            var body = hero.GetComponent<HeroBody>();
            if (body != null) body.WriteTo(d);

            var prog = hero.GetComponent<HeroProgress>();
            if (prog != null)
            {
                d.points = prog.Points;
                d.learned = new List<string>(prog.Learned).ToArray();
            }

            d.killed = ToArray(WorldState.Killed);
            d.lootTaken = ToArray(WorldState.LootTaken);
            d.doorsBroken = ToArray(WorldState.DoorsBroken);
            d.doorsUnlocked = ToArray(WorldState.DoorsUnlocked);
            d.wardrobesOpened = ToArray(WorldState.WardrobesOpened);
            Searchable.WriteTo(d);

            var ids = new List<string>();
            var states = new List<int>();
            foreach (var kv in PlagueLedger.Entries)
            {
                ids.Add(kv.Key);
                states.Add((int)kv.Value);
            }
            d.plagueIds = ids.ToArray();
            d.plagueStates = states.ToArray();
            ChapterState.WriteTo(d);
            Journal.WriteTo(d);
            Purse.WriteTo(d);
            Merchants.WriteTo(d);
            HeroOrigin.WriteTo(d);
            HeroGrowth.WriteTo(d);
            HeroSkills.WriteTo(d);
            return d;
        }

        static string[] ToArray(HashSet<string> set)
        {
            var a = new string[set.Count];
            set.CopyTo(a);
            return a;
        }

        /// <summary>Seconds played across sessions (only counted inside a chapter).</summary>
        public static float PlaySeconds
        {
            get { return _carriedSeconds + Mathf.Max(0f, Time.realtimeSinceStartup - _sessionStart); }
        }

        // ------------------------------------------------------------------------------------------ read

        /// <summary>Reads the saved game, or null when there is none (or it cannot be read).</summary>
        public static SaveData Read()
        {
            if (!Exists) return null;
            try
            {
                return JsonUtility.FromJson<SaveData>(File.ReadAllText(FilePath));
            }
            catch (Exception e)
            {
                Debug.LogError("SaveGame: no se pudo leer la partida: " + e.Message);
                return null;
            }
        }

        /// <summary>
        /// Called by MapWorld when a chapter scene starts. Fills the world memory at once (the first chunks are
        /// built on the next Update and must already know who is dead), then waits a frame so the hero's own
        /// Start (starting items and clothes) has run, and puts the hero back as he was.
        /// </summary>
        public static IEnumerator ApplyOnStart()
        {
            _sessionStart = Time.realtimeSinceStartup;
            if (!PendingLoad)
            {
                // a new game (or Play straight from the chapter scene in the editor)
                _carriedSeconds = 0f;
                // his background is known before the first chunk is built (the gravedigger's graves), and what he
                // brings replaces the test gear of the scene once the hero's own Start has run
                if (!HeroOrigin.Begin()) yield break;
                yield return null;
                HeroOrigin.Dress(UnityEngine.Object.FindFirstObjectByType<DioramaHero>());
                yield break;
            }
            PendingLoad = false;
            SaveData d = Read();
            if (d == null) yield break;
            Last = d;
            _carriedSeconds = d.playSeconds;

            ClearWorld();
            Fill(WorldState.Killed, d.killed);
            Fill(WorldState.LootTaken, d.lootTaken);
            Fill(WorldState.DoorsBroken, d.doorsBroken);
            Fill(WorldState.DoorsUnlocked, d.doorsUnlocked);
            Fill(WorldState.WardrobesOpened, d.wardrobesOpened);
            Searchable.ReadFrom(d);
            for (int i = 0; i < d.plagueIds.Length && i < d.plagueStates.Length; i++)
                PlagueLedger.Set(d.plagueIds[i], (NpcPlagueState)d.plagueStates[i]);
            ChapterState.ReadFrom(d);
            Journal.ReadFrom(d);
            Purse.ReadFrom(d);
            Merchants.ReadFrom(d);
            HeroOrigin.ReadFrom(d);
            HeroGrowth.ReadFrom(d);
            HeroSkills.ReadFrom(d);

            var hero = UnityEngine.Object.FindFirstObjectByType<DioramaHero>();
            if (hero == null) yield break;
            PlaceHero(hero, d);

            yield return null;
            RestoreHero(hero, d);
            if (!string.IsNullOrEmpty(d.refuge)) MapWorld.Banner("Despiertas en " + d.refuge + ".", 4f);
        }

        static void Fill(HashSet<string> set, string[] values)
        {
            if (values == null) return;
            for (int i = 0; i < values.Length; i++) if (!string.IsNullOrEmpty(values[i])) set.Add(values[i]);
        }

        static void PlaceHero(DioramaHero hero, SaveData d)
        {
            var pos = new Vector3(d.x, 0f, d.z);
            var rot = Quaternion.Euler(0f, d.yaw, 0f);
            hero.transform.SetPositionAndRotation(pos, rot);
            var combat = hero.GetComponent<HeroCombat>();
            if (combat != null) combat.SetCheckpoint(pos, rot);

            var sky = UnityEngine.Object.FindFirstObjectByType<DayNightWeather>();
            if (sky != null)
            {
                sky.timeOfDay = Mathf.Repeat(d.timeOfDay, 24f);
                sky.autoWeather = d.autoWeather;
                sky.weather = (WeatherType)Mathf.Clamp(d.weather, 0, 3);
            }
        }

        static void RestoreHero(DioramaHero hero, SaveData d)
        {
            var cat = SaveCatalog.Instance;
            if (cat == null) Debug.LogError("SaveGame: falta Resources/Save/SaveCatalog; los objetos no se pueden recuperar.");

            var inv = hero.GetComponent<Inventory>();
            if (inv != null && cat != null)
            {
                var belt = new ItemStack[Inventory.BeltSize];
                for (int i = 0; i < belt.Length && i < d.beltIds.Length; i++)
                {
                    ItemDef it = cat.Item(d.beltIds[i]);
                    int n = i < d.beltCounts.Length ? d.beltCounts[i] : 0;
                    if (it != null && n > 0) belt[i] = new ItemStack { item = it, count = n };
                }
                var bag = new List<ItemStack>();
                for (int i = 0; i < d.bagIds.Length; i++)
                {
                    ItemDef it = cat.Item(d.bagIds[i]);
                    int n = i < d.bagCounts.Length ? d.bagCounts[i] : 0;
                    if (it != null && n > 0) bag.Add(new ItemStack { item = it, count = n });
                }
                inv.SetCapacity(HeroOrigin.BagCapacity);
                inv.Restore(belt, bag);
            }

            var eq = hero.GetComponent<Equipment>();
            if (eq != null && cat != null)
            {
                var wardrobe = new List<ArmorDef>();
                for (int i = 0; i < d.wardrobe.Length; i++)
                {
                    ArmorDef a = cat.Armor(d.wardrobe[i]);
                    if (a != null) wardrobe.Add(a);
                }
                var worn = new ArmorDef[ArmorSlotInfo.Count];
                for (int s = 0; s < worn.Length && s < d.worn.Length; s++) worn[s] = cat.Armor(d.worn[s]);
                eq.Restore(wardrobe, worn);
                // a game saved before coats existed: he gets the one of his background
                if (d.worn.Length <= (int)ArmorSlot.Abrigo) eq.WearCoat(HeroOrigin.StartingCoat);
            }

            var arm = hero.GetComponent<Armament>();
            if (arm != null && cat != null)
            {
                var owned = new List<WeaponDef>();
                if (d.arsenal != null) foreach (string id in d.arsenal) owned.Add(cat.Weapon(id));
                arm.Restore(owned, cat.Weapon(d.weapon), cat.Weapon(d.shield));
            }

            var body = hero.GetComponent<HeroBody>();
            if (body != null)
            {
                body.ReadFrom(d);
                body.SyncMaxHealth();
            }

            var prog = hero.GetComponent<HeroProgress>();
            // a game saved before levels gave notes: it gets the ones of the levels it had settled
            if (prog != null) prog.Restore(d.points + (d.version < 2 ? HeroGrowth.Settled - 1 : 0), d.learned);

            // he rested before saving: full health and stamina
            var health = hero.GetComponent<Health>();
            if (health != null) health.ResetFull();
            var combat = hero.GetComponent<HeroCombat>();
            if (combat != null) combat.RestoreStamina(9999f);
        }
    }
}
