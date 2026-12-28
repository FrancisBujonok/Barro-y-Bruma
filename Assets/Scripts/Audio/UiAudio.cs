using System.Collections.Generic;
using BrumaPx.Dialogue;
using BrumaPx.Player;
using BrumaPx.UI;
using BrumaPx.UI.Hud;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Audio
{
    /// <summary>
    /// Sounds of the interface. AudioManager adds it; it watches the windows and the inventory.
    /// - Bag (leather and buckle), notebook, body and clothing windows (a book that opens and closes).
    /// - Inside a window: the cursor ticks with the arrows, Q and W turn notebook pages, confirming knocks
    ///   (in the clothing window it sounds like gear being put on), A-S-D-F in the bag clicks. The keys are the
    ///   player's (InputBindings) and the gamepad counts too (2026-12-25).
    /// - Dialogue: the box unrolls, each couple of letters makes a soft blip while the text is written, advancing clicks.
    /// - Using an item (from the belt, the bag or the body window): bandage, salve, drinking a tonic or tincture, herbs.
    /// </summary>
    public sealed class UiAudio : MonoBehaviour
    {
        BoticaWindow _bag;
        NotebookView _notebook;
        BodyPanel _body;
        EquipPanel _equip;
        DialogueBox _dialogue;
        Inventory _inventory;
        float _find;

        bool _bagOpen, _noteOpen, _bodyOpen, _equipOpen, _dlgOpen;
        int _textLen;
        int _blipCount;
        readonly Dictionary<string, int> _counts = new Dictionary<string, int>();

        AudioManager Am { get { return AudioManager.Instance; } }

        void Play(string key, float volume = 0.7f, float pitch = 0.03f)
        {
            if (Am != null) Am.Play(key, null, volume, AudioChannel.Interfaz, pitch, 0.05f);
        }

        void OnDestroy() { if (_inventory != null) _inventory.Changed -= OnInventory; }

        void Update()
        {
            if (Am == null) return;
            _find -= Time.unscaledDeltaTime;
            if (_find <= 0f) { _find = 2f; Find(); }

            Edge(_bag != null && _bag.IsOpen, ref _bagOpen, "ui_morral_abrir", "ui_morral_cerrar");
            Edge(_notebook != null && _notebook.IsOpen, ref _noteOpen, "ui_libro_abrir", "ui_libro_cerrar");
            Edge(_body != null && _body.IsOpen, ref _bodyOpen, "ui_libro_abrir", "ui_libro_cerrar");
            Edge(_equip != null && _equip.IsOpen, ref _equipOpen, "ui_libro_abrir", "ui_libro_cerrar");

            bool anyWindow = _bagOpen || _noteOpen || _bodyOpen || _equipOpen;
            if (anyWindow)
            {
                if (DioramaInput.RealMenuStep() != Vector2Int.zero) Play("ui_cursor", 0.45f, 0.05f);
                if (_noteOpen && (InputBindings.KeyPressed(GameAction.PagePrev) || InputBindings.KeyPressed(GameAction.PageNext) ||
                                  InputBindings.PadPressed(GameAction.PagePrev) || InputBindings.PadPressed(GameAction.PageNext))) Play("ui_pagina", 0.6f);
                bool confirm = (_noteOpen || _equipOpen) && DioramaInput.AdvancePressed();
                if (confirm) Play(_equipOpen ? "ui_equipar" : "ui_confirmar", 0.6f);
                if (_bagOpen)
                    for (int i = 0; i < 4; i++)
                        if (InputBindings.KeyPressed(GameAction.Belt1 + i)) { Play("ui_confirmar", 0.5f, 0.08f); break; }
            }

            Dialogue();
        }

        void Edge(bool now, ref bool was, string open, string close)
        {
            if (now != was) Play(now ? open : close, 0.65f);
            was = now;
        }

        void Find()
        {
            if (_bag == null) _bag = FindFirstObjectByType<BoticaWindow>();
            if (_notebook == null) _notebook = FindFirstObjectByType<NotebookView>();
            if (_body == null) _body = FindFirstObjectByType<BodyPanel>();
            if (_equip == null) _equip = FindFirstObjectByType<EquipPanel>();
            if (_dialogue == null) _dialogue = FindFirstObjectByType<DialogueBox>();
            if (_inventory == null)
            {
                var hero = DioramaHeroCache.Hero;
                if (hero != null) _inventory = hero.GetComponent<Inventory>();
                if (_inventory != null)
                {
                    _inventory.Changed += OnInventory;
                    Snapshot(_counts);
                }
            }
        }

        // ------------------------------------------------------------------------------------------ dialogue

        void Dialogue()
        {
            bool open = _dialogue != null && _dialogue.IsOpen;
            if (open && !_dlgOpen) { Play("ui_dialogo_abrir", 0.6f); _textLen = 0; }
            else if (!open && _dlgOpen) Play("ui_dialogo_avanzar", 0.5f);
            _dlgOpen = open;
            if (!open) return;

            // the letters written so far of the page on the box
            string text = _dialogue.PageText ?? "";
            int len = Mathf.Min(_dialogue.ShownChars, text.Length);
            if (len < _textLen) { _textLen = 0; Play("ui_dialogo_avanzar", 0.5f); }    // next line
            // the speaker's voice: one chip "syllable" every two letters (spaces and punctuation do not count), at
            // most one a frame; its pitch comes from the letter, so the same line always "sounds" the same
            int before = _blipCount;
            char last = ' ';
            for (int i = _textLen; i < len; i++)
                if (char.IsLetterOrDigit(text[i])) { _blipCount++; last = text[i]; }
            if (_blipCount / 2 > before / 2) Syllable(last);
            _textLen = len;
        }

        // Minor pentatonic steps (semitones) a letter picks from.
        static readonly int[] Steps = { 0, 3, 5, 7, 10, 12 };

        struct Voice { public string key; public float pitch; public float volume; }

        /// <summary>Which voice a speaker has, by the name on the box.</summary>
        static Voice VoiceFor(string speaker)
        {
            string n = (speaker ?? "").ToLowerInvariant();
            if (n.Contains("cochero")) return new Voice { key = "ui_voz_ronca", pitch = 1f, volume = 0.42f };
            if (n.Contains("curandera")) return new Voice { key = "ui_voz_aguda", pitch = 1f, volume = 0.32f };
            if (n.Contains("guardia")) return new Voice { key = "ui_voz_grave", pitch = 1.06f, volume = 0.36f };
            if (n.Contains("leñador") || n.Contains("lenador")) return new Voice { key = "ui_voz_grave", pitch = 0.88f, volume = 0.38f };
            if (n.Contains("médico") || n.Contains("medico") || n.Contains("peste")) return new Voice { key = "ui_voz_sorda", pitch = 1f, volume = 0.5f };
            if (n.Contains("pozo")) return new Voice { key = "ui_voz_sorda", pitch = 0.86f, volume = 0.5f };       // from the bottom
            if (n.Contains("tras la puerta")) return new Voice { key = "ui_voz_sorda", pitch = 1.3f, volume = 0.45f };   // through the boards
            if (n.Contains("tejedora")) return new Voice { key = "ui_voz_aguda", pitch = 0.88f, volume = 0.3f };
            if (n.Contains("aldeana") || n.Contains("vieja") || n.Contains("lavandera")) return new Voice { key = "ui_voz_aguda", pitch = 0.94f, volume = 0.32f };
            if (n.Contains("viejo")) return new Voice { key = "ui_voz_grave", pitch = 0.94f, volume = 0.36f };
            return new Voice { key = "ui_voz_media", pitch = 1f, volume = 0.34f };
        }

        void Syllable(char c)
        {
            var am = Am;
            if (am == null || am.Library == null) return;
            var v = VoiceFor(_dialogue != null ? _dialogue.Speaker : null);
            var clip = am.Library.Pick(v.key);
            if (clip == null) clip = am.Library.Pick("ui_texto");
            if (clip == null) return;
            int semis = Steps[char.ToLowerInvariant(c) % Steps.Length] - 5;
            var src = am.PlayClip(clip, null, v.volume, AudioChannel.Interfaz, 0f, 0.04f);
            if (src != null) src.pitch = v.pitch * Mathf.Pow(2f, semis / 12f);
        }

        // ------------------------------------------------------------------------------------------ items used

        void Snapshot(Dictionary<string, int> into)
        {
            into.Clear();
            if (_inventory == null) return;
            for (int i = 0; i < Inventory.BeltSize; i++) Count(into, _inventory.GetBelt(i));
            foreach (var s in _inventory.Bag) Count(into, s);
        }

        static void Count(Dictionary<string, int> into, ItemStack s)
        {
            if (s == null || s.item == null || s.count <= 0) return;
            int n;
            into.TryGetValue(s.item.name, out n);
            into[s.item.name] = n + s.count;
        }

        void OnInventory()
        {
            var now = new Dictionary<string, int>();
            Snapshot(now);
            foreach (var kv in _counts)
            {
                int n;
                now.TryGetValue(kv.Key, out n);
                // paying a merchant in herbs is not using them (TradeWindow makes its own sounds)
                var trade = BrumaPx.UI.Hud.TradeWindow.Instance;
                if (n < kv.Value && (trade == null || !trade.IsOpen)) { Play(UseSound(kv.Key), 0.75f, 0.05f); break; }
            }
            _counts.Clear();
            foreach (var kv in now) _counts[kv.Key] = kv.Value;
        }

        static string UseSound(string item)
        {
            string s = item.ToLowerInvariant();
            if (s.Contains("venda")) return "ui_uso_venda";
            if (s.Contains("ungu")) return "ui_uso_unguento";
            if (s.Contains("tonic") || s.Contains("tintura") || s.Contains("brebaje") || s.Contains("elixir") || s.Contains("curamedico")) return "ui_uso_beber";
            if (s.Contains("hierba")) return "ui_uso_hierba";
            return "ui_confirmar";
        }
    }
}
