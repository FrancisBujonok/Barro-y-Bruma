using System.Collections;
using BrumaPx.Combat;
using BrumaPx.Menu;
using BrumaPx.Player;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace BrumaPx.World
{
    /// <summary>
    /// The close of a chapter: the hero stops, the picture goes to black in Bayer steps, the end text comes up
    /// (drawn in the menu's font and palette, 480 x 270), the game is saved for the next chapter and the menu
    /// is loaded. Any key after the text is up skips the wait.
    /// 2026-12-24 (stage 5 of claude/capitulo-1-logica.md): after the end text, a second page, "Lo que dejaste
    /// atrás", with one line per NPC (Stage5.Summary), written one by one.
    /// </summary>
    public sealed class ChapterEnd : MonoBehaviour
    {
        public static bool Running { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Running = false; }

        static readonly Color32 Black = PixelCanvas.Hex("141210");
        static readonly Color32 TextOn = PixelCanvas.Hex("c4bfb2");
        static readonly Color32 TextOff = PixelCanvas.Hex("9a968c");
        static readonly Color32 TextDim = PixelCanvas.Hex("6e6c66");
        static readonly Color32 Mark = PixelCanvas.Hex("8f4a36");

        int _chapter;
        PixelCanvas _canvas;
        PixelFont _font;
        Color32[] _scene;          // what was on screen, kept to fade from

        public static string Roman(int n)
        {
            string[] r = { "", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X" };
            return n >= 0 && n < r.Length ? r[n] : n.ToString();
        }

        /// <summary>Closes the chapter now.</summary>
        public static void Begin(int chapter)
        {
            if (Running) return;
            Running = true;
            var go = new GameObject("Fin del capitulo");
            go.AddComponent<ChapterEnd>()._chapter = chapter;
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
            // the bars beside a 16:9 picture on other screens are black too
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
            // the hero stops where he stands
            var hero = FindFirstObjectByType<DioramaHero>();
            if (hero != null)
            {
                hero.MovementLocked = true;
                var combat = hero.GetComponent<HeroCombat>();
                if (combat != null) combat.InputLocked = true;
                var health = hero.GetComponent<Health>();
                if (health != null) health.Invulnerable = true;
            }

            // the picture goes to black in steps (transparent canvas over the game)
            for (int i = 0; i < _canvas.Buf.Length; i++) _canvas.Buf[i] = new Color32(0, 0, 0, 0);
            _canvas.Apply();
            const float fade = 1.8f;
            for (float t = 0f; t < fade; t += Time.unscaledDeltaTime)
            {
                float k = Mathf.Floor(t / fade * 8f) / 8f;
                for (int y = 0; y < PixelCanvas.H; y++)
                    for (int x = 0; x < PixelCanvas.W; x++)
                        _canvas.Buf[_canvas.Index(x, y)] = PixelCanvas.BayerAbove(x, y, 1f - k) ? new Color32(0, 0, 0, 0) : Black;
                _canvas.Apply();
                yield return null;
            }
            back.enabled = true;

            // what the hero left behind, read before the save moves the world on (one line per NPC)
            var summary = _chapter == 1 ? Stage5.Summary() : new System.Collections.Generic.List<string>();

            // saved before the text: closing the game now still keeps the chapter done
            BrumaPx.Save.SaveGame.SaveChapterEnd(_chapter + 1);

            // the end text comes up line by line
            string l1 = "Fin del capítulo " + Roman(_chapter);
            string l2 = "El camino sigue hacia el noreste.";
            string l3 = "Lo que dejaste atrás, atrás se queda.";
            float shown = 0f;
            while (true)
            {
                shown += Time.unscaledDeltaTime;
                _canvas.Fill(0, 0, PixelCanvas.W, PixelCanvas.H, Black);
                int cx = PixelCanvas.W / 2, y0 = 110;
                if (shown > 0.6f) DrawCentered(l1, cx, y0, TextOn);
                if (shown > 1.0f) for (int i = -14; i <= 14; i++) _canvas.Set(cx + i, y0 + 17, Mark);
                if (shown > 1.8f) DrawCentered(l2, cx, y0 + 28, TextOff);
                if (shown > 2.6f) DrawCentered(l3, cx, y0 + 42, TextDim);
                _canvas.Apply();
                bool skip = shown > 3.2f && AnyKey();
                if (shown > (summary.Count > 0 ? 6f : 7.5f) || skip) break;
                yield return null;
            }

            // the second page: what was left behind, one line at a time under its title
            if (summary.Count > 0)
            {
                yield return null;                       // the key that closed the first page does not close this one
                const float each = 0.55f;
                float allIn = 1.4f + each * summary.Count;
                shown = 0f;
                while (true)
                {
                    shown += Time.unscaledDeltaTime;
                    _canvas.Fill(0, 0, PixelCanvas.W, PixelCanvas.H, Black);
                    int cx = PixelCanvas.W / 2;
                    int top = 135 - (40 + summary.Count * 15) / 2;
                    if (shown > 0.3f) DrawCentered("Lo que dejaste atrás", cx, top, TextOn);
                    if (shown > 0.7f) for (int i = -14; i <= 14; i++) _canvas.Set(cx + i, top + 17, Mark);
                    for (int i = 0; i < summary.Count; i++)
                    {
                        float at = 1.4f + each * i;
                        if (shown < at) break;
                        // the newest line is bright for a moment, then settles with the others
                        DrawCentered(summary[i], cx, top + 30 + i * 15, shown - at < 0.35f ? TextOn : TextOff);
                    }
                    if (shown > allIn + 1.2f) DrawCentered("Cualquier tecla para seguir", cx, PixelCanvas.H - 24, TextDim);
                    _canvas.Apply();
                    bool skip = shown > allIn + 0.6f && AnyKey();
                    if (shown > allIn + 14f || skip) break;
                    yield return null;
                }
            }

            Running = false;
            if (Application.CanStreamedLevelBeLoaded("MenuInicio")) SceneManager.LoadScene("MenuInicio");
            else Debug.LogError("ChapterEnd: la escena MenuInicio no está en Build Settings.");
        }

        void DrawCentered(string s, int cx, int y, Color32 c)
        {
            _font.Draw(_canvas, s, cx - _font.Measure(s) / 2, y, c);
        }

        static bool AnyKey()
        {
            var k = UnityEngine.InputSystem.Keyboard.current;
            return k != null && k.anyKey.wasPressedThisFrame;
        }

        void OnDestroy()
        {
            if (_canvas != null) Destroy(_canvas.Texture);
            Running = false;
        }
    }
}
