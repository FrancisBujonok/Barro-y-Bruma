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
    /// An NPC with a script talks in nodes (DialogueNode): after the last line of a node the answers come up, picked
    /// with the arrows and E (or a click, through PixelHud); each answer may do something and lead to the next node.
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
        DialogueNode _node;
        int _choice;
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

        /// <summary>The answers of the current node (empty when it has none).</summary>
        public IReadOnlyList<DialogueChoice> Choices { get { return _node != null ? (IReadOnlyList<DialogueChoice>)_node.choices : NoChoices; } }
        static readonly List<DialogueChoice> NoChoices = new List<DialogueChoice>();
        /// <summary>The answers are up: the last line of a node with answers has been read out.</summary>
        public bool Choosing { get { return IsOpen && Choices.Count > 0 && LastPage && !Typing; } }
        public int ChoiceIndex { get { return _choice; } }
        /// <summary>The talking NPC (null when closed).</summary>
        public TalkableNpc Npc { get { return _npc; } }

        /// <summary>The pointer is over an answer (PixelHud): it becomes the selected one.</summary>
        public void Hover(int i)
        {
            if (Choosing && i >= 0 && i < Choices.Count && Choices[i].Enabled) _choice = i;
        }

        /// <summary>Picks an answer: does what it does and goes on to the node it leads to (or ends the talk).</summary>
        public void Pick(int i)
        {
            if (!Choosing || i < 0 || i >= Choices.Count) return;
            var c = Choices[i];
            if (!c.Enabled) return;
            if (c.effect != null) c.effect();
            DialogueNode next = c.next != null ? c.next() : null;
            if (next == null || !IsOpen) { Close(); return; }
            StartNode(next);
        }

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
            if (npc == null) return;
            DialogueNode node = npc.script != null ? npc.script() : null;
            if (node == null && (npc.lines == null || npc.lines.Length == 0)) return;
            _npc = npc;
            IsOpen = true;
            _openedAt = Time.unscaledTime;
            if (panel != null) panel.SetActive(!PixelMode);
            if (nameText != null) nameText.text = npc.displayName;
            if (portraitImage != null) portraitImage.texture = npc.portrait;
            if (node != null) { StartNode(node); return; }
            _node = null;
            Fill(npc.lines);
            _page = 0;
            _openedFrame = Time.frameCount;
            StartPage();
        }

        void StartNode(DialogueNode node)
        {
            _node = node;
            _choice = 0;
            if (node.onEnter != null) node.onEnter();
            if (!IsOpen) return;
            for (int i = 0; i < node.choices.Count; i++) if (node.choices[i].Enabled) { _choice = i; break; }
            Fill(node.lines != null && node.lines.Length > 0 ? node.lines : new[] { "..." });
            _page = 0;
            _openedFrame = Time.frameCount;      // the key that led here does not also skip the first line
            StartPage();
        }

        void Fill(string[] lines)
        {
            _pages.Clear();
            foreach (var raw in lines)
            {
                string text;
                string mood = SplitMood(raw, _npc != null ? _npc.defaultMood : null, out text);
                var parts = Paginate != null && PixelMode ? Paginate(text) : null;
                if (parts == null || parts.Count == 0) parts = new List<string> { text };
                for (int i = 0; i < parts.Count; i++)
                    _pages.Add(new Page { text = parts[i], mood = mood, lastOfLine = i == parts.Count - 1 });
            }
        }

        public void Close()
        {
            IsOpen = false;
            ClosedFrame = Time.frameCount;
            _npc = null;
            _node = null;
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

            if (Choosing)
            {
                // the answers: arrows move over the ones that can be picked, E picks
                int dy = DioramaInput.MenuStep().y;
                if (dy != 0) MoveChoice(-dy);
                if (DioramaInput.AdvancePressed()) Pick(_choice);
                return;
            }
            if (!DioramaInput.AdvancePressed()) return;
            Advance();
        }

        /// <summary>What E does outside the answers: show the whole page, or go on to the next one (a click too).</summary>
        public void Advance()
        {
            if (!IsOpen || Choosing || Time.frameCount == _openedFrame) return;
            if (Typing)
            {
                _shown = _full.Length;
                Render();
                return;
            }
            _page++;
            if (_page >= _pages.Count) Close();
            else StartPage();
        }

        void MoveChoice(int by)
        {
            var list = Choices;
            int n = list.Count;
            for (int k = 1; k <= n; k++)
            {
                int i = ((_choice + by * k) % n + n) % n;
                if (list[i].Enabled) { _choice = i; return; }
            }
        }
    }
}
