using System;
using System.Collections.Generic;
using BrumaPx.Atmosphere;
using BrumaPx.Combat;
using BrumaPx.Player;
using BrumaPx.Save;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace BrumaPx.World
{
    /// <summary>
    /// Where the chapter stands (claude/capitulo-1-logica.md): the game hours since it began, the story flags (the
    /// hero reached Cenizal, killed the Rey Sapo...) and the time jumps. A jump falls due by a milestone or by the
    /// clock, whichever comes first, and happens the next night the hero sleeps at a refuge (TimeJump). Since
    /// 2026-12-25 he may sleep any night: a night that brings no jump just goes by, and brings the clock closer.
    /// Saved with the game (SaveGame). Systems that change the world with a jump listen to Jumped.
    /// </summary>
    public static class ChapterState
    {
        /// <summary>Game hours until a jump falls due by the clock alone: two days from the start, and from jump 1.</summary>
        public const float Jump1Hours = 48f, Jump2Hours = 48f;
        /// <summary>A night that ends this close to the deadline already brings the jump, so it comes on the second
        /// night (the chapter starts at four in the afternoon: that night ends 39 hours in).</summary>
        public const float NightMargin = 10f;
        /// <summary>Hours awake before he can sleep again.</summary>
        public const float AwakeHours = 8f;
        /// <summary>Nights slept after the last jump that still make the Bruma grow.</summary>
        public const int MaxExtraNights = 5;
        /// <summary>Hours past the due time after which the Bruma presses harder on a hero who will not sleep.</summary>
        public const float OverdueHours = 24f;
        public const int LastJump = 2;

        public const string FlagCenizal = "cenizal", FlagReySapo = "rey_sapo";

        /// <summary>How many jumps have happened: 0 (arrival), 1 (the plague spreads), 2 (the end of the chapter).</summary>
        public static int Jump { get; private set; }
        /// <summary>Game hours since the chapter began.</summary>
        public static float Hours { get; private set; }
        /// <summary>Hour of the day the chapter began at.</summary>
        public static float StartHour { get; private set; }
        /// <summary>Hours count when the last jump happened.</summary>
        public static float JumpAtHours { get; private set; }
        /// <summary>Hours count when he last woke up.</summary>
        public static float WokeAtHours { get; private set; }
        /// <summary>Nights slept in the chapter, whether they brought a jump or not.</summary>
        public static int Nights { get; private set; }
        /// <summary>Nights slept once there are no more jumps to come: each one lets the Bruma grow a little (Stage5).</summary>
        public static int ExtraNights { get; private set; }
        /// <summary>The clock has started counting (a fresh chapter or a loaded one).</summary>
        public static bool Started { get; private set; }

        static readonly HashSet<string> Flags = new HashSet<string>();

        /// <summary>A jump just happened (the new jump number). The world is behind a black screen at that moment.</summary>
        public static event Action<int> Jumped;
        /// <summary>A story flag was set for the first time.</summary>
        public static event Action<string> FlagSet;

        // the day-clock reading the hours were last counted from (-1: count again from the next reading)
        internal static float LastClock = -1f;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            Clear();
            Jumped = null;
            FlagSet = null;
        }

        /// <summary>A new chapter: no hours, no flags, no jumps.</summary>
        public static void Clear()
        {
            Jump = 0;
            Hours = 0f;
            StartHour = 16f;
            JumpAtHours = 0f;
            WokeAtHours = -AwakeHours;       // he arrives tired
            Nights = 0;
            ExtraNights = 0;
            Started = false;
            Flags.Clear();
            LastClock = -1f;
        }

        /// <summary>Day number of the chapter, from 1.</summary>
        public static int Day { get { return 1 + Mathf.FloorToInt((StartHour + Hours) / 24f); } }

        public static bool Has(string flag) { return !string.IsNullOrEmpty(flag) && Flags.Contains(flag); }

        public static void Set(string flag)
        {
            if (string.IsNullOrEmpty(flag) || !Flags.Add(flag)) return;
            if (FlagSet != null) FlagSet(flag);
        }

        public static IEnumerable<string> AllFlags { get { return Flags; } }

        /// <summary>Takes a flag back (a cure undone, a visit over).</summary>
        public static void Unset(string flag) { if (!string.IsNullOrEmpty(flag)) Flags.Remove(flag); }

        /// <summary>Hours count at which the next jump falls due by the clock.</summary>
        public static float Deadline { get { return Jump == 0 ? Jump1Hours : JumpAtHours + Jump2Hours; } }

        /// <summary>A milestone of the story makes the next jump due before its time.</summary>
        static bool Milestone
        {
            get { return (Jump == 0 && Has(FlagCenizal)) || (Jump == 1 && Has(FlagReySapo)); }
        }

        /// <summary>The clock of the next jump has run out: he can only sleep.</summary>
        public static bool ClockDue { get { return Started && Jump < LastJump && Hours >= Deadline; } }

        /// <summary>The next jump is due, by a milestone or by the clock: it happens the next time he sleeps.</summary>
        public static bool JumpDue { get { return Started && Jump < LastJump && (Milestone || Hours >= Deadline); } }

        // ------------------------------------------------------------------------------------------ sleep

        /// <summary>He has been awake long enough to sleep.</summary>
        public static bool CanSleep { get { return Started && Hours - WokeAtHours >= AwakeHours; } }

        /// <summary>From the afternoon to two in the morning he sleeps until seven; at other hours, eight hours.</summary>
        public static bool WakesAtSeven(float hour)
        {
            float toSeven = Mathf.Repeat(7f - hour, 24f);
            return toSeven >= 5f && toSeven <= 16f;
        }

        public static float SleepHours(float hour) { return WakesAtSeven(hour) ? Mathf.Repeat(7f - hour, 24f) : 8f; }

        /// <summary>Would sleeping now bring the next jump?</summary>
        public static bool EventTonight(float hour)
        {
            return Started && Jump < LastJump && (Milestone || Hours + SleepHours(hour) >= Deadline - NightMargin);
        }

        /// <summary>A night with no jump: the hours go by and nothing else. Called by TimeJump behind the black.</summary>
        public static void DoNight(DayNightWeather sky)
        {
            float now = sky != null ? sky.timeOfDay : 20f, sleep = SleepHours(now);
            Hours += sleep;
            if (sky != null) sky.timeOfDay = Mathf.Repeat(now + sleep, 24f);
            LastClock = -1f;
            WokeAtHours = Hours;
            Nights++;
            if (Jump >= LastJump) ExtraNights++;
        }

        /// <summary>The jump is long overdue and the hero still has not slept.</summary>
        public static bool Overdue { get { return Started && Jump < LastJump && Hours >= Deadline + OverdueHours; } }

        internal static void Begin(float hourOfDay)
        {
            Started = true;
            StartHour = hourOfDay;
            Hours = 0f;
        }

        internal static void AddHours(float h) { if (h > 0f) Hours += h; }

        /// <summary>
        /// Makes the jump: the hero sleeps until seven in the morning of the day after next, the jump count goes up and
        /// the listeners change the world. Called by TimeJump behind the black screen.
        /// </summary>
        public static void DoJump(DayNightWeather sky)
        {
            if (Jump >= LastJump) return;
            float now = sky != null ? sky.timeOfDay : 12f;
            float sleep = Mathf.Repeat(7f - now, 24f) + 24f;
            Hours += sleep;
            if (sky != null) sky.timeOfDay = 7f;
            LastClock = -1f;
            Jump++;
            JumpAtHours = Hours;
            WokeAtHours = Hours;
            Nights++;
            if (Jumped != null) Jumped(Jump);
        }

        // ------------------------------------------------------------------------------------------ save

        public static void WriteTo(SaveData d)
        {
            d.jump = Jump;
            d.chapterHours = Started ? Hours : -1f;
            d.chapterStartHour = StartHour;
            d.jumpAtHours = JumpAtHours;
            d.wokeAtHours = WokeAtHours;
            d.nights = Nights;
            d.extraNights = ExtraNights;
            var f = new string[Flags.Count];
            Flags.CopyTo(f);
            d.flags = f;
        }

        public static void ReadFrom(SaveData d)
        {
            Clear();
            if (d == null) return;
            Jump = Mathf.Clamp(d.jump, 0, LastJump);
            if (d.chapterHours >= 0f)
            {
                Started = true;
                Hours = d.chapterHours;
                StartHour = d.chapterStartHour;
                JumpAtHours = d.jumpAtHours;
                WokeAtHours = d.wokeAtHours;
                Nights = Mathf.Max(d.nights, Jump);       // a game saved before 2026-12-25: each jump was a night
                ExtraNights = Mathf.Max(0, d.extraNights);
            }
            if (d.flags != null) for (int i = 0; i < d.flags.Length; i++) if (!string.IsNullOrEmpty(d.flags[i])) Flags.Add(d.flags[i]);
        }
    }

    /// <summary>
    /// Runs the chapter clock on the map scene: counts the game hours from the day-night clock, notices the
    /// milestones (Cenizal, the Rey Sapo), writes them in the notebook, keeps the expected discoveries of the
    /// notebook (Journal) and lets the Bruma press harder on a hero who goes too long without sleeping.
    /// </summary>
    public sealed class ChapterClock : MonoBehaviour
    {
        public static ChapterClock Instance { get; private set; }

        const float CenizalRadius = 34f;

        DayNightWeather _sky;
        Vector2 _plaza;
        bool _plazaKnown;
        int _startFrame;
        bool _ready, _overdueSaid;
        float _tick;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            SceneManager.sceneLoaded -= OnLoaded;
            SceneManager.sceneLoaded += OnLoaded;
            TryCreate();
        }

        static void OnLoaded(Scene s, LoadSceneMode m) { TryCreate(); }

        static void TryCreate()
        {
            if (Instance != null || FindFirstObjectByType<MapWorld>() == null) return;
            new GameObject("Chapter Clock").AddComponent<ChapterClock>();
        }

        void Awake()
        {
            Instance = this;
            _startFrame = Time.frameCount;
            Health.AnyDamaged += OnAnyDamaged;
            ChapterState.Jumped += NpcFate.OnJumped;
            ChapterState.FlagSet += BrumaPx.Player.HeroGrowth.OnFlag;
        }

        void OnDestroy()
        {
            Health.AnyDamaged -= OnAnyDamaged;
            ChapterState.Jumped -= NpcFate.OnJumped;
            ChapterState.FlagSet -= BrumaPx.Player.HeroGrowth.OnFlag;
            if (Instance == this) Instance = null;
        }

        void Update()
        {
            // a frame for MapWorld to have applied the saved game (SaveGame.ApplyOnStart) before counting
            if (Time.frameCount < _startFrame + 2) return;
            if (_sky == null) _sky = FindFirstObjectByType<DayNightWeather>();
            if (_sky == null) return;

            if (!_ready)
            {
                _ready = true;
                if (!ChapterState.Started)
                {
                    ChapterState.Begin(_sky.timeOfDay);
                    Journal.Write("inicio", "El paso del oeste",
                        "El carruaje volcó en el camino y el derrumbe tapó la vuelta. El cochero quedó herido junto al poste del cruce. Cenizal queda al noreste.",
                        false);
                }
                ChapterState.LastClock = -1f;
                NpcFate.Expect();     // the discoveries still waiting after the jumps (they are not saved)
            }

            // game hours: what the day clock moved since the last frame (it wraps at midnight)
            float now = _sky.timeOfDay;
            if (ChapterState.LastClock < 0f) ChapterState.LastClock = now;
            float d = Mathf.Repeat(now - ChapterState.LastClock, 24f);
            if (d < 12f) ChapterState.AddHours(d);
            ChapterState.LastClock = now;

            _tick -= Time.deltaTime;
            if (_tick > 0f) return;
            _tick = 0.5f;
            var hero = DioramaHeroCache.Hero;
            if (hero == null) return;
            Vector3 p = hero.position;
            bool outside = Mathf.Abs(p.y) < 0.3f;
            NpcFate.TickAny(p);

            if (outside && !ChapterState.Has(ChapterState.FlagCenizal) && NearPlaza(p))
            {
                ChapterState.Set(ChapterState.FlagCenizal);
                Journal.Write("cenizal", "Cenizal",
                    "Llegué a Cenizal. Un guardia en la puerta revisa las heridas de los que entran. Hay casas tapiadas y humo en algunas chimeneas.");
            }

            if (outside) Discoveries.Tick(p);
            if (outside) Journal.Tick(p);
            if (outside) NpcFate.Tick(p);
            Overdue(hero, 0.5f);
        }

        bool NearPlaza(Vector3 p)
        {
            if (!_plazaKnown)
            {
                _plazaKnown = true;
                var file = MapGrid.File;
                if (file != null && file.markers != null)
                    foreach (var m in file.markers)
                        if (m != null && m.type == "aldea" && m.label != null && m.label.ToLowerInvariant().Contains("cenizal"))
                            _plaza = new Vector2(m.x, m.z);
                if (_plaza == Vector2.zero) _plaza = new Vector2(236.7f, 131.1f);     // marker k3, the well square
            }
            return (new Vector2(p.x, p.z) - _plaza).magnitude < CenizalRadius;
        }

        void OnAnyDamaged(Health victim, float amount, Vector2 dir)
        {
            if (victim == null || victim.team == 0 || victim.Current > 0f) return;
            if (!victim.gameObject.name.Contains("Sapo") || ChapterState.Has(ChapterState.FlagReySapo)) return;
            ChapterState.Set(ChapterState.FlagReySapo);
            Journal.Write("rey_sapo", "El Rey Sapo",
                "Lo maté en su cueva de la Marisma Muerta. La corona rodó por el barro. No sé cuántos se habrá tragado.");
        }

        // a hero who goes long past a jump without sleeping: the Bruma presses harder (resistance drains) until he rests
        void Overdue(Transform hero, float dt)
        {
            if (!ChapterState.Overdue || TimeJump.Running) { _overdueSaid = false; return; }
            if (Refuge.At(hero.position) != null) return;
            var body = hero.GetComponent<HeroBody>();
            if (body == null || body.tuning == null) return;
            body.Absorb(body.tuning.MaxResistance * 0.0012f * dt);
            if (!_overdueSaid)
            {
                _overdueSaid = true;
                MapWorld.Banner("Hace demasiado que no duermes: la Bruma te gana terreno.", 5f);
            }
        }
    }
}
