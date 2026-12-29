using System.Collections.Generic;
using BrumaPx.Characters;
using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Save;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Player
{
    /// <summary>
    /// The background of the hero in the game being played (claude/trasfondos.md), and the one place that says what
    /// it changes: every system asks here for its own number. With no background every number is 1 and no skill is
    /// there, so the game is the plain hero with the test gear of the scene.
    /// A new game takes the one given to Choose (the page of "Nueva partida", OriginWindow); in the editor, when the
    /// chapter starts without going through that page, the one picked in BrumaPx > Trasfondo. A saved game keeps its id.
    /// </summary>
    public static class HeroOrigin
    {
        /// <summary>EditorPrefs key of the background picked in the editor menu.</summary>
        public const string EditorKey = "BrumaPx.Trasfondo";
        public const int PlainBag = 12;

        const float Step = 0.05f;            // what each point away from 3 changes
        const float PriceStep = 0.1f;        // the same, for prices

        public static BackgroundDef Current { get; private set; }

        static string _chosen;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            Current = null;
            _chosen = null;
        }

        // ------------------------------------------------------------------------------------------ which one

        /// <summary>The next new game starts with this background (its id; null or empty for none).</summary>
        public static void Choose(string id) { _chosen = id ?? string.Empty; }

        /// <summary>No background (SaveGame clears the world before a new game or before reading one).</summary>
        public static void Clear() { Current = null; }

        /// <summary>A new game starts: the chosen background becomes the current one. False when there is none.</summary>
        public static bool Begin()
        {
            string id = _chosen;
            _chosen = null;
#if UNITY_EDITOR
            if (id == null) id = UnityEditor.EditorPrefs.GetString(EditorKey, string.Empty);
#endif
            Current = Find(id);
            return Current != null;
        }

        static BackgroundDef Find(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            var cat = SaveCatalog.Instance;
            var def = cat != null ? cat.Background(id) : null;
            if (def == null) Debug.LogWarning("HeroOrigin: no existe el trasfondo '" + id + "'. Se juega sin trasfondo.");
            return def;
        }

        public static void WriteTo(SaveData d) { d.background = Current != null ? Current.Id : string.Empty; }

        public static void ReadFrom(SaveData d) { Current = Find(d != null ? d.background : null); }

        // ------------------------------------------------------------------------------------------ what it changes

        /// <summary>The hero has this background (by id). For the answers only he has (DialogueNode.Own).</summary>
        public static bool Is(string id) { return Current != null && Current.Id == id; }

        public static bool Has(BackgroundSkill skill) { return Current != null && Current.Skill == skill; }

        /// <summary>The stat as it is now: the background's plus what he raised after sleeping (HeroGrowth).</summary>
        public static int Stat(HeroStat stat)
        {
            return Mathf.Min(HeroGrowth.StatMax, BaseStat(stat) + HeroGrowth.Raised(stat));
        }

        /// <summary>The stat he came with.</summary>
        public static int BaseStat(HeroStat stat) { return Current != null ? Current.Stat(stat) : HeroStatInfo.Average; }

        static float Up(HeroStat stat) { return 1f + Step * (Stat(stat) - HeroStatInfo.Average); }
        static float Down(HeroStat stat) { return 1f - Step * (Stat(stat) - HeroStatInfo.Average); }

        /// <summary>Multiplier on one of the numbers of the body (HeroBody multiplies it in with the clothes).</summary>
        public static float BodyMult(BodyStat stat)
        {
            switch (stat)
            {
                case BodyStat.MeleeDamage: return Up(HeroStat.Fuerza);
                case BodyStat.MaxHealth: return Up(HeroStat.Vigor);
                case BodyStat.StaminaRegen: return Up(HeroStat.Agilidad);
                case BodyStat.DodgeCost: return Down(HeroStat.Agilidad);
                case BodyStat.VisionRange: return Up(HeroStat.Percepcion);
                case BodyStat.ItemSpeed: return Down(HeroStat.Saber);
                case BodyStat.ParryWindow: return Has(BackgroundSkill.Instruccion) ? 1.25f : 1f;
                default: return 1f;
            }
        }

        /// <summary>Resistance lost to the Bruma (Vigor).</summary>
        public static float ExposureCost { get { return Down(HeroStat.Vigor); } }

        /// <summary>Stamina a blocked blow costs (Fuerza, and the deserter's drill).</summary>
        public static float GuardCost { get { return Down(HeroStat.Fuerza) * (Has(BackgroundSkill.Instruccion) ? 0.8f : 1f); } }

        /// <summary>How far his steps are heard (Agilidad).</summary>
        public static float StepNoise { get { return Down(HeroStat.Agilidad); } }

        /// <summary>Chance of finding something when searching (Percepción).</summary>
        public static float Luck { get { return Up(HeroStat.Percepcion); } }

        /// <summary>How much a remedy does in his hands (Saber, and the surgeon's bandages).</summary>
        public static float RemedyPower(ItemDef item)
        {
            return Up(HeroStat.Saber) * (item != null && item.ClosesWound && Has(BackgroundSkill.PulsoFirme) ? 1.4f : 1f);
        }

        /// <summary>What he pays (Labia, and the pedlar's eye).</summary>
        public static float BuyFactor
        {
            get { return (1f - PriceStep * (Stat(HeroStat.Labia) - HeroStatInfo.Average)) * (Has(BackgroundSkill.OjoDeFeria) ? 0.9f : 1f); }
        }

        /// <summary>What he is paid (Labia).</summary>
        public static float SellFactor { get { return 1f + PriceStep * (Stat(HeroStat.Labia) - HeroStatInfo.Average); } }

        /// <summary>Share of what the Bruma of a zone takes away that he feels (the penitent, half).</summary>
        public static float BrumaPenalty { get { return Has(BackgroundSkill.Mortificacion) ? 0.5f : 1f; } }

        /// <summary>How far an enemy that has not noticed him yet sees him (the hunter, less).</summary>
        public static float NoticeRange { get { return Has(BackgroundSkill.Rastro) ? 0.8f : 1f; } }

        /// <summary>Spaces of the bag.</summary>
        public static int BagCapacity { get { return Current != null ? Current.BagCapacity : PlainBag; } }

        /// <summary>For the test line (F1).</summary>
        public static string DebugText
        {
            get
            {
                if (Current == null) return "sin trasfondo";
                return Current.DisplayName + " F" + Stat(HeroStat.Fuerza) + " V" + Stat(HeroStat.Vigor) + " A" + Stat(HeroStat.Agilidad)
                    + " P" + Stat(HeroStat.Percepcion) + " S" + Stat(HeroStat.Saber) + " L" + Stat(HeroStat.Labia);
            }
        }

        /// <summary>The coat of whoever has no background: the red cape.</summary>
        public static ArmorDef PlainCoat
        {
            get { var cat = SaveCatalog.Instance; return cat != null ? cat.Armor(ArmorSlotInfo.PlainCoat) : null; }
        }

        /// <summary>The coat he came with (the background's, or the plain one).</summary>
        public static ArmorDef StartingCoat
        {
            get
            {
                if (Current != null)
                    foreach (var a in Current.Clothes) if (a != null && a.Slot == ArmorSlot.Abrigo) return a;
                return PlainCoat;
            }
        }

        // ------------------------------------------------------------------------------------------ the start

        /// <summary>Replaces the test gear of the scene with what the background brings (a new game, once).</summary>
        public static void Dress(DioramaHero hero)
        {
            var bg = Current;
            if (bg == null || hero == null) return;

            var inv = hero.GetComponent<Inventory>();
            if (inv != null)
            {
                inv.SetCapacity(bg.BagCapacity);
                inv.Restore(null, null);
                foreach (var s in bg.Items) if (s != null && s.item != null) inv.Add(s.item, s.count);
            }

            var eq = hero.GetComponent<Equipment>();
            if (eq != null)
            {
                var worn = new ArmorDef[ArmorSlotInfo.Count];
                foreach (var a in bg.Clothes) if (a != null) worn[(int)a.Slot] = a;
                eq.Restore(new List<ArmorDef>(bg.Clothes), worn);
            }

            var arm = hero.GetComponent<Armament>();
            if (arm != null) arm.Restore(null, bg.Weapon, bg.Shield);

            Purse.Add(bg.Coins, false);

            var body = hero.GetComponent<HeroBody>();
            if (body != null)
            {
                if (!string.IsNullOrEmpty(bg.BrumaZone)) body.StartWithBruma(body.IndexOf(bg.BrumaZone), bg.BrumaLevel);
                body.SyncMaxHealth();
            }
            var health = hero.GetComponent<Health>();
            if (health != null) health.ResetFull();
        }
    }
}
