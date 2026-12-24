using System.Collections.Generic;
using BrumaPx.Rendering;
using BrumaPx.World;
using BrumaPx.Player;
using BrumaPx.Dialogue;
using UnityEngine;
using UnityEngine.UI;

namespace BrumaPx.Dialogue
{
    /// <summary>
    /// Dialogue with a typewriter effect. E / Space / Enter advance, Esc closes. A line may start with a mood tag,
    /// [neutral], [amable] or [tenso], which picks the speaker's portrait for that line (claude/retratos-huellas-marcas.md).
    /// When the pixel HUD is on (PixelMode) the uGUI panel stays hidden and PixelHud draws the box from the state
    /// exposed here; long lines are cut into pages that fit the pixel box (Paginate, set by PixelHud).
    /// </summary>
    public sealed class DialogueBox : MonoBehaviour
    {
        public GameObject panel;
        public Text nameText;
        public Text bodyText;
        public Text hintText;
        public RawImage portraitImage;
        public float charsPerSecond = 38f;

        /// <summary>On while the pixel HUD draws the dialogue: the uGUI panel never shows.</summary>
        public static bool PixelMode;
        /// <summary>Splits one line into pages of pre-wrapped text (lines joined by '\n'). Null: one page per line.</summary>
        public static System.Func<string, List<string>> Paginate;
        public static readonly string[] Moods = { "neutral", "amable", "tenso" };

        struct Page { public string text; public string mood; public bool lastOfLine; }

        TalkableNpc _npc;
        readonly List<Page> _pages = new List<Page>();
        int _page;
        float _shown;
        string _full = "";
        int _openedFrame = -1;
        float _openedAt, _pageAt;

        public bool IsOpen { get; private set; }
        /// <summary>Frame the box last closed on, so the key press that closed it does not reopen it.</summary>
        public int ClosedFrame { get; private set; } = -1;

        // state for the pixel HUD
        public string Speaker { get { return _npc != null ? _npc.displayName : string.Empty; } }
        public string PortraitId { get { return _npc != null ? _npc.portraitId : null; } }
        public string Mood { get { return _page < _pages.Count ? _pages[_page].mood : "neutral"; } }
        public string PageText { get { return _full; } }
        public int ShownChars { get { return Mathf.Clamp(Mathf.FloorToInt(_shown), 0, _full.Length); } }
        public bool Typing { get { return _shown < _full.Length; } }
        public bool LastPage { get { return _page >= _pages.Count - 1; } }
        public float OpenAge { get { return Time.unscaledTime - _openedAt; } }
        public float PageAge { get { return Time.unscaledTime - _pageAt; } }

        void Awake()
        {
            if (panel != null) panel.SetActive(false);
        }

        /// <summary>"[tenso] Text" -> ("tenso", "Text"); no tag -> (fallback, line).</summary>
        public static string SplitMood(string line, string fallback, out string text)
        {
            text = line ?? string.Empty;
            string t = text.TrimStart();
            if (t.Length > 2 && t[0] == '[')
            {
                int end = t.IndexOf(']');
                if (end > 1)
                {
                    string tag = t.Substring(1, end - 1).Trim().ToLowerInvariant();
                    if (System.Array.IndexOf(Moods, tag) >= 0)
                    {
                        text = t.Substring(end + 1).TrimStart();
                        return tag;
                    }
                }
            }
            return string.IsNullOrEmpty(fallback) ? "neutral" : fallback;
        }

        public void Open(TalkableNpc npc)
        {
            if (npc == null || npc.lines == null || npc.lines.Length == 0) return;
            _npc = npc;
            _pages.Clear();
            foreach (var raw in npc.lines)
            {
                string text;
                string mood = SplitMood(raw, npc.defaultMood, out text);
                var parts = Paginate != null && PixelMode ? Paginate(text) : null;
                if (parts == null || parts.Count == 0) parts = new List<string> { text };
                for (int i = 0; i < parts.Count; i++)
                    _pages.Add(new Page { text = parts[i], mood = mood, lastOfLine = i == parts.Count - 1 });
            }
            _page = 0;
            IsOpen = true;
            _openedFrame = Time.frameCount;
            _openedAt = Time.unscaledTime;
            if (panel != null) panel.SetActive(!PixelMode);
            if (nameText != null) nameText.text = npc.displayName;
            if (portraitImage != null) portraitImage.texture = npc.portrait;
            StartPage();
        }

        public void Close()
        {
            IsOpen = false;
            ClosedFrame = Time.frameCount;
            _npc = null;
            if (panel != null) panel.SetActive(false);
        }

        void StartPage()
        {
            _full = _pages[_page].text;
            _shown = 0f;
            _pageAt = Time.unscaledTime;
            Render();
        }

        void Render()
        {
            if (bodyText == null || PixelMode) return;
            bodyText.text = _full.Substring(0, ShownChars);
        }

        void Update()
        {
            if (!IsOpen) return;
            if (panel != null && panel.activeSelf == PixelMode) panel.SetActive(!PixelMode);

            bool typing = Typing;
            if (typing)
            {
                // a short breath after sentence ends and commas, like someone speaking
                int i = ShownChars;
                char prev = i > 0 && i <= _full.Length ? _full[i - 1] : ' ';
                float speed = charsPerSecond * (prev == '.' || prev == '?' || prev == '!' ? 0.22f : prev == ',' ? 0.45f : 1f);
                _shown = Mathf.Min(_full.Length, _shown + speed * Time.unscaledDeltaTime);
                Render();
            }

            if (hintText != null && !PixelMode)
            {
                hintText.text = typing ? "E  saltar" : (LastPage ? "E  cerrar" : "E  continuar");
                Color c = hintText.color;
                c.a = typing ? 0.55f : 0.55f + 0.45f * (Mathf.Sin(Time.unscaledTime * 5f) * 0.5f + 0.5f);
                hintText.color = c;
            }

            if (Time.frameCount == _openedFrame) return;
            if (DioramaInput.CancelPressed()) { Close(); return; }
            if (!DioramaInput.AdvancePressed()) return;

            if (typing)
            {
                _shown = _full.Length;
                Render();
                return;
            }

            _page++;
            if (_page >= _pages.Count) Close();
            else StartPage();
        }
    }
}
