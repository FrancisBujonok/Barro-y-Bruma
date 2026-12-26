using System;
using System.Collections;
using BrumaPx.Atmosphere;
using BrumaPx.Combat;
using BrumaPx.Menu;
using BrumaPx.Player;
using UnityEngine;
using UnityEngine.UI;

namespace BrumaPx.World
{
    /// <summary>
    /// A night's sleep at a refuge (claude/capitulo-1-logica.md, "Dormir libre"). RefugeRest hands the rest over to
    /// this: the picture goes to black in Bayer steps and behind it the hero rests, sleeps, what he learned settles
    /// (HeroGrowth) and the game is saved; the day and two lines come up, then the picture comes back.
    /// Most nights just go by until the morning. The night a jump is due (ChapterState.EventTonight) he sleeps until
    /// the morning of the day after next and the world changes (ChapterState.Jumped). What changed is not told here:
    /// the hero finds it out walking about, and the notebook writes it down (Journal).
    /// </summary>
    public sealed class TimeJump : MonoBehaviour
    {
        public static bool Running { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Running = false; }

        static readonly Color32 Black = PixelCanvas.Hex("141210");
        static readonly Color32 TextOn = PixelCanvas.Hex("c4bfb2");
        static readonly Color32 TextOff = PixelCanvas.Hex("9a968c");
        static readonly Color32 TextDim = PixelCanvas.Hex("6e6c66");
        static readonly Color32 Mark = PixelCanvas.Hex("8f4a36");

        // what each jump says on the black screen (the day goes first)
        static readonly string[][] Lines =
        {
            new[] { "Duermes como no dormías desde el carruaje.", "Afuera, la Bruma no duerme." },
            new[] { "Te despierta el olor del humo.", "La peste ya no se esconde." },
        };

        // a night with no jump, by turns; and the ones after the last jump, when every night costs a little
        static readonly string[][] Quiet =
        {
            new[] { "Duermes poco y mal, pero duermes.", "Afuera ladra algo que no es un perro." },
            new[] { "Sueñas con el carruaje.", "Al despertar, el fuego sigue encendido." },
            new[] { "La noche pasa sin ruidos.", "Eso también asusta." },
        };
        static readonly string[][] Late =
        {
            new[] { "Duermes con la ropa puesta.", "La Bruma está más cerca que ayer." },
            new[] { "Te despierta la tos de alguien.", "No hay nadie más." },
        };

        // what each jump writes in the notebook (title, text); the day goes in front of the title by itself
        static readonly string[] NoteTitles = { "Dormí de más", "El humo" };
        static readonly string[] Notes =
        {
            "Dormí más de la cuenta. Cuando desperté había pasado más de un día, y la Bruma avanzó mientras tanto.",
            "Me despertó el olor del humo. La peste ya no se esconde: hay que salir de aquí antes de que sea tarde.",
        };

        string _refuge;
        Action _rest;
        PixelCanvas _canvas;
        PixelFont _font;

        /// <summary>He goes to sleep at a refuge. rest: what resting does (heal, checkpoint), run behind the black screen.</summary>
        public static bool Begin(string refugeName, Action rest)
        {
            if (Running || !(ChapterState.CanSleep || ChapterState.ClockDue)) return false;
            Running = true;
            var go = new GameObject("Salto de tiempo");
            var j = go.AddComponent<TimeJump>();
            j._refuge = refugeName ?? string.Empty;
            j._rest = rest;
            return true;
        }

        void Start()
        {
            _canvas = new PixelCanvas();
            _font = new PixelFont(Resources.Load<Texture2D>("Menu/menu_font"), Resources.Load<TextAsset>("Menu/menu_font"));

            var cv = gameObject.AddComponent<Canvas>();
            cv.renderMode = RenderMode.ScreenSpaceOverlay;
            cv.sortingOrder = 900;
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
            var back = new GameObject("Fondo").AddComponent<Image>();
            back.transform.SetParent(transform, false);
            back.transform.SetAsFirstSibling();
            back.color = Color.black;
            var bt = back.rectTransform;
            bt.anchorMin = Vector2.zero;
            bt.anchorMax = Vector2.one;
            bt.offsetMin = bt.offsetMax = Vector2.zero;
            back.enabled = false;

            StartCoroutine(Run(back));
        }

        IEnumerator Run(Image back)
        {
            var hero = FindFirstObjectByType<DioramaHero>();
            HeroCombat combat = hero != null ? hero.GetComponent<HeroCombat>() : null;
            Health health = hero != null ? hero.GetComponent<Health>() : null;
            Lock(hero, combat, health, true);

            // to black
            yield return Fade(1.2f, true);
            back.enabled = true;

            // behind it: the rest, the night (and the next day) asleep, the world that changes, the save
            int jumpIndex = ChapterState.Jump;            // 0 for the first jump
            var sky = FindFirstObjectByType<DayNightWeather>();
            bool jump = ChapterState.EventTonight(sky != null ? sky.timeOfDay : 20f);
            if (_rest != null) _rest();
            string[] l;
            if (jump)
            {
                ChapterState.DoJump(sky);
                int ni = Mathf.Clamp(jumpIndex, 0, Notes.Length - 1);
                Journal.Write("salto_" + ChapterState.Jump, NoteTitles[ni], Notes[ni], false);
                l = Lines[Mathf.Clamp(jumpIndex, 0, Lines.Length - 1)];
            }
            else
            {
                ChapterState.DoNight(sky);
                int extra = ChapterState.ExtraNights;
                if (extra > 0)
                    Journal.Write("noches_de_mas", "Una noche más",
                        "Dormí otra noche aquí. A la mañana la Bruma ocupaba más suelo que ayer. Cada noche que me quedo, gana un poco.", false);
                l = extra > 0 ? Late[(extra - 1) % Late.Length] : Quiet[(ChapterState.Nights - 1) % Quiet.Length];
            }
            int points = HeroGrowth.Sleep();               // what he learned settles: only sleeping does it
            bool saved = BrumaPx.Save.SaveGame.Save(_refuge);

            // the day and two lines
            string day = "Día " + ChapterState.Day;
            float shown = 0f;
            while (true)
            {
                shown += Time.unscaledDeltaTime;
                _canvas.Fill(0, 0, PixelCanvas.W, PixelCanvas.H, Black);
                int cx = PixelCanvas.W / 2, y0 = 110;
                if (shown > 0.5f) DrawCentered(day, cx, y0, TextOn);
                if (shown > 0.9f) for (int i = -12; i <= 12; i++) _canvas.Set(cx + i, y0 + 17, Mark);
                if (shown > 1.6f) DrawCentered(l[0], cx, y0 + 28, TextOff);
                if (shown > 2.4f) DrawCentered(l[1], cx, y0 + 42, TextDim);
                _canvas.Apply();
                bool skip = shown > (jump ? 2.8f : 1.2f) && AnyKey();
                if (shown > (jump ? 6.5f : 5f) || skip) break;
                yield return null;
            }

            // back to the picture
            back.enabled = false;
            yield return Fade(1.2f, false);
            Lock(hero, combat, health, false);
            MapWorld.Banner("Despiertas en " + _refuge + (saved ? ". Partida guardada." : "."), 4f);
            if (points > 0)
                HeroGrowth.Say("Lo aprendido se asienta: " + (points == 1 ? "un punto" : points + " puntos") + " (" + InputBindings.Label(GameAction.Notebook) + ").");
            Running = false;
            Destroy(gameObject);
        }

        static void Lock(DioramaHero hero, HeroCombat combat, Health health, bool on)
        {
            if (hero != null) hero.MovementLocked = on;
            if (combat != null) combat.InputLocked = on;
            if (health != null) health.Invulnerable = on;
        }

        // Bayer steps between the game (transparent) and black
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

        void DrawCentered(string s, int cx, int y, Color32 c)
        {
            _font.Draw(_canvas, s, cx - _font.Measure(s) / 2, y, c);
        }

        static bool AnyKey() { return BrumaPx.Player.InputPump.AnyPressed(); }

        void OnDestroy()
        {
            if (_canvas != null) Destroy(_canvas.Texture);
            Running = false;
        }
    }
}
