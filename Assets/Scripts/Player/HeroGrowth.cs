using System;
using BrumaPx.Data;
using BrumaPx.Save;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Player
{
    /// <summary>
    /// How the hero grows (Francis 2026-12-25, claude/trasfondos.md "Subir de nivel"). He earns experience by killing
    /// (EnemyProfile.Experience, once per enemy: the dead do not come back), by what he writes in the notebook
    /// (Journal), by finding a place (Discoveries) and by helping someone. Reaching a level gives nothing by itself:
    /// what he learned settles when he sleeps (TimeJump), one level a night, and only then the level becomes a point to
    /// raise one stat (page "Quién soy") and a note to write in one of the branches (HeroProgress). So sleeping, which
    /// makes the world move on, is the price of getting better. Lying down for a while in a bed or resting at a
    /// refuge is not sleeping.
    /// All of it is the build of the character and goes from one chapter to the next, so it is slow on purpose
    /// (Francis 2026-12-31, claude/habilidades.md): about three levels a chapter.
    /// HeroOrigin adds what was raised here to the stats of the background. Saved with the game.
    /// </summary>
    public static class HeroGrowth
    {
        /// <summary>No stat goes over this (they start from 1 to 5).</summary>
        public const int StatMax = 7;
        /// <summary>Experience of each thing written in the notebook.</summary>
        public const int Discovery = 10;
        /// <summary>Experience of finding a place of the map, and of helping someone for good.</summary>
        public const int Place = 5, Help = 25;
        /// <summary>What the second level costs, and how much more each one after it.</summary>
        const int FirstLevel = 150, LevelStep = 100;
        /// <summary>Levels that settle in one night.</summary>
        public const int PerNight = 1;

        // the story flags that say he helped someone (each one counts once: a cure can be undone and done again)
        static readonly string[] Helps =
        {
            NpcFate.FlagCocheroVendado, NpcFate.FlagSupervivienteAyudado, Stage4.LenadorLibre, Stage4.LenadorCurado,
            Missables.CampesinoCurado, Missables.TejedoraViva
        };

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
            if (Level > before && !quiet)
                Say("Subes al nivel " + Level + (Pending > PerNight ? ". Se asienta uno por noche." : ". Se asienta cuando duermas en un refugio."));
        }

        /// <summary>A story flag was set (ChapterState): helping someone teaches him something, once.</summary>
        public static void OnFlag(string flag)
        {
            if (System.Array.IndexOf(Helps, flag) < 0) return;
            string once = "ayuda_dada." + flag;
            if (ChapterState.Has(once)) return;
            ChapterState.Set(once);
            Gain(Help);
        }

        /// <summary>
        /// He sleeps: one of the levels that were waiting settles, and gives a point for the stats and a note for the
        /// branches. The rest wait for other nights. Returns how many settled.
        /// </summary>
        public static int Sleep()
        {
            int n = Mathf.Min(PerNight, Pending);
            Settled += n;
            Points += n;
            var hero = DioramaHeroCache.Hero;
            var book = hero != null ? hero.GetComponent<HeroProgress>() : null;
            if (book != null && n > 0) book.AddPoints(n);
            if (n > 0) Fresh = true;
            HeroSkills.Slept();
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
