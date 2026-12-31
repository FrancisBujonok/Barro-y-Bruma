using System.Collections.Generic;
using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Save;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Player
{
    /// <summary>The notes that do something, in the order of their branch: jabali.1 to 10, then zorro.1 to 10.</summary>
    public enum Skill
    {
        NoRecular, Carlanca, Derribo, BrazoDePlomo, Embestida, CueroDeInvierno, Colmillo, LargoAliento, Fuelle, SubirPorLaLanza,
        DienteAlCuello, BarrerConLaCola, PataDeNoche, SegundaSalida, HacerseElMuerto, SoplarLaVela, DeQueLadoMira, OrejaEnTierra,
        Paciencia, GallineroEnSilencio
    }

    /// <summary>
    /// What the notes of the bestiary do (claude/habilidades.md), and the one place that says so: every system asks
    /// here, like it asks HeroOrigin about the background. With no note written every number is 1 and nothing changes.
    /// The boar is asked for by HeroCombat, Health and HeroBody; the fox by EnemyBrain, GroundMarks, DioramaHero and
    /// HeroKnacks (the ones that need the hero to stand still or to press a key). PixelHud draws what they let him see.
    /// The stag and the mandrake do nothing yet.
    /// </summary>
    public static class HeroSkills
    {
        const int PerBranch = 10;
        static readonly string[] Branches = { "jabali", "zorro" };
        static readonly bool[] Known = new bool[PerBranch * 2];

        // what gets used up: the chapter day the winter hide held a wound (0: not yet), and the lance until he sleeps
        static int _hideDay;
        static bool _lanceSpent;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            Clear();
            for (int i = 0; i < Known.Length; i++) Known[i] = false;
            Titles.Clear();
        }

        public static void Clear()
        {
            _hideDay = 0;
            _lanceSpent = false;
            BlownLamps.Relight();
        }

        // ------------------------------------------------------------------------------------------ which ones

        public static string IdOf(Skill s) { return Branches[(int)s / PerBranch] + "." + ((int)s % PerBranch + 1); }

        public static bool Has(Skill s) { return Known[(int)s]; }

        /// <summary>HeroProgress: what he has written changed.</summary>
        internal static void Read(HeroProgress book)
        {
            for (int i = 0; i < Known.Length; i++) Known[i] = book != null && book.IsLearned(IdOf((Skill)i));
        }

        static readonly Dictionary<string, string> Titles = new Dictionary<string, string>();

        /// <summary>The name of the note as the notebook has it.</summary>
        public static string Title(Skill s)
        {
            if (Titles.Count == 0)
                foreach (var b in Resources.LoadAll<SkillBranchDef>("Ramas"))
                    foreach (var n in b.Nodes) Titles[n.id] = n.title;
            string t;
            return Titles.TryGetValue(IdOf(s), out t) ? t : IdOf(s);
        }

        // ------------------------------------------------------------------------------------------ the boar

        /// <summary>Stamina a heavy blow costs (Brazo de plomo).</summary>
        public static float HeavyCost { get { return Has(Skill.BrazoDePlomo) ? 0.75f : 1f; } }

        /// <summary>How far a blow throws him back (Carlanca).</summary>
        public static float KnockTaken { get { return Has(Skill.Carlanca) ? 0.5f : 1f; } }

        /// <summary>How fast the breath comes back once he has run out of it (Largo aliento).</summary>
        public static float BreathRate { get { return Has(Skill.LargoAliento) ? 2f : 1f; } }

        /// <summary>Share of the bar the bellows give back, once a fight (Fuelle).</summary>
        public const float BellowsShare = 0.5f;

        /// <summary>Seconds the third heavy blow in a row leaves anyone reeling (Derribo); a boss, half of it.</summary>
        public const float FellSeconds = 1.6f;

        /// <summary>A blow that would open a wound: the first of each day does not (Cuero de invierno). It is used up by asking.</summary>
        public static bool HideHolds()
        {
            if (!Has(Skill.CueroDeInvierno) || _hideDay == ChapterState.Day) return false;
            _hideDay = ChapterState.Day;
            return true;
        }

        /// <summary>A blow that would kill him: once until he sleeps, it leaves him with 1 (Subir por la lanza).</summary>
        public static bool ClimbLance()
        {
            if (!Has(Skill.SubirPorLaLanza) || _lanceSpent) return false;
            _lanceSpent = true;
            return true;
        }

        // ------------------------------------------------------------------------------------------ the fox

        /// <summary>Damage to someone who has not seen him (Diente al cuello).</summary>
        public static float UnawareDamage { get { return Has(Skill.DienteAlCuello) ? 3f : 1f; } }

        /// <summary>
        /// How far his steps are heard while he walks: nothing with Pata de noche, half with Diente al cuello, which would
        /// be no use otherwise (an infected hears him from 2.6 m and turns before the blade gets there).
        /// </summary>
        public static float WalkNoise { get { return Has(Skill.PataDeNoche) ? 0f : Has(Skill.DienteAlCuello) ? 0.5f : 1f; } }

        /// <summary>From this close they notice him even with their back turned, in metres (Diente al cuello, if he does not run).</summary>
        public static float TouchRange(bool running) { return Has(Skill.DienteAlCuello) && !running ? 0.95f : 1.4f; }

        /// <summary>How long the ones who lost him go on looking (Paciencia).</summary>
        public static float SearchTime { get { return Has(Skill.Paciencia) ? 0.5f : 1f; } }

        /// <summary>One blow is enough for this one, when it has not seen him (Gallinero en silencio). The caller knows if it has.</summary>
        public static bool FallsQuietly(EnemyBrain e)
        {
            if (!Has(Skill.GallineroEnSilencio) || e == null || e.profile == null) return false;
            string kind = e.profile.name;
            return kind == "Infectado" || kind == "Sabueso" || kind == "Saqueador" || kind == "Ballestero";
        }

        // ------------------------------------------------------------------------------------------ nights and the save

        /// <summary>He slept: what comes back with the morning. Someone has lit the lanterns again, too.</summary>
        public static void Slept()
        {
            _lanceSpent = false;
            _hideDay = 0;
            BlownLamps.Relight();
        }

        public static void WriteTo(SaveData d)
        {
            d.hideDay = _hideDay;
            d.lanceSpent = _lanceSpent;
        }

        public static void ReadFrom(SaveData d)
        {
            Clear();
            if (d == null) return;
            _hideDay = d.hideDay;
            _lanceSpent = d.lanceSpent;
        }
    }
}
