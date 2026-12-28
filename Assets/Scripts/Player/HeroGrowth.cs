using System;
using BrumaPx.Data;
using BrumaPx.Save;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Player
{
    /// <summary>
    /// How the hero grows (Francis 2026-12-25, claude/trasfondos.md "Subir de nivel"). He earns experience by killing
    /// (EnemyProfile.Experience, once per enemy: the dead do not come back) and by what he writes in the notebook
    /// (Journal). Reaching a level gives nothing by itself: what he learned settles when he sleeps (TimeJump), and
    /// only then each level becomes a point to raise one stat in the notebook (page "Quién soy"). So sleeping, which
    /// makes the world move on, is the price of getting better. Lying down for a while in a bed or resting at a
    /// refuge is not sleeping.
    /// HeroOrigin adds what was raised here to the stats of the background. Saved with the game.
    /// </summary>
    public static class HeroGrowth
    {
        /// <summary>No stat goes over this (they start from 1 to 5).</summary>
        public const int StatMax = 7;
        /// <summary>Experience of each thing written in the notebook.</summary>
        public const int Discovery = 10;
        /// <summary>What the second level costs, and how much more each one after it.</summary>
        const int FirstLevel = 50, LevelStep = 25;

        static readonly int[] Added = new int[HeroStatInfo.Count];

        public static int Experience { get; private set; }
        /// <summary>The level he had the last time he slept: the levels after it have not settled yet.</summary>
        public static int Settled { get; private set; }
        /// <summary>Points to raise stats.</summary>
        public static int Points { get; private set; }
        /// <summary>Points came with the last sleep and the notebook has not shown them yet.</summary>
        public static bool Fresh { get; set; }

        /// <summary>Something to say on screen (PixelHud).</summary>
        public static event Action<string> Announce;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            Clear();
            Announce = null;
        }

        public static void Clear()
        {
            Experience = 0;
            Settled = 1;
            Points = 0;
            Fresh = false;
            for (int i = 0; i < Added.Length; i++) Added[i] = 0;
        }

        // ------------------------------------------------------------------------------------------ levels

        /// <summary>Experience at which a level starts (level 1: 0).</summary>
        public static int StartOf(int level)
        {
            int n = Mathf.Max(0, level - 1);
            return n * FirstLevel + LevelStep * n * (n - 1) / 2;
        }

        public static int Level
        {
            get
            {
                int l = 1;
                while (Experience >= StartOf(l + 1)) l++;
                return l;
            }
        }

        /// <summary>Levels reached since he last slept.</summary>
        public static int Pending { get { return Mathf.Max(0, Level - Settled); } }

        /// <summary>How far he is into his level (0 to 1).</summary>
        public static float Progress01
        {
            get
            {
                int l = Level, a = StartOf(l), b = StartOf(l + 1);
                return Mathf.Clamp01((Experience - a) / (float)(b - a));
            }
        }

        /// <summary>quiet: no line about the level (what he dreams settles the same night).</summary>
        public static void Gain(int amount, bool quiet = false)
        {
            if (amount <= 0) return;
            int before = Level;
            Experience += amount;
            if (Level > before && !quiet) Say("Subes al nivel " + Level + ". Se asienta cuando duermas en un refugio.");
        }

        /// <summary>He sleeps: the levels that were waiting become points. Returns how many.</summary>
        public static int Sleep()
        {
            int n = Pending;
            Settled = Level;
            Points += n;
            if (n > 0) Fresh = true;
            return n;
        }

        // ------------------------------------------------------------------------------------------ stats

        /// <summary>What was raised over the stat of the background.</summary>
        public static int Raised(HeroStat stat) { return Added[(int)stat]; }

        public static bool CanRaise(HeroStat stat) { return Points > 0 && HeroOrigin.Stat(stat) < StatMax; }

        public static bool Raise(HeroStat stat)
        {
            if (!CanRaise(stat)) return false;
            Points--;
            Added[(int)stat]++;
            var hero = DioramaHeroCache.Hero;
            var body = hero != null ? hero.GetComponent<HeroBody>() : null;
            if (body != null) body.SyncMaxHealth();        // Vigor shows at once
            return true;
        }

        internal static void Say(string text) { if (Announce != null) Announce(text); }

        // ------------------------------------------------------------------------------------------ save

        public static void WriteTo(SaveData d)
        {
            d.experience = Experience;
            d.settledLevel = Settled;
            d.statPoints = Points;
            d.statsRaised = (int[])Added.Clone();
        }

        public static void ReadFrom(SaveData d)
        {
            Clear();
            if (d == null) return;
            Experience = Mathf.Max(0, d.experience);
            Settled = Mathf.Clamp(d.settledLevel, 1, Level);
            Points = Mathf.Max(0, d.statPoints);
            if (d.statsRaised != null)
                for (int i = 0; i < Added.Length && i < d.statsRaised.Length; i++) Added[i] = Mathf.Clamp(d.statsRaised[i], 0, StatMax);
        }
    }
}
