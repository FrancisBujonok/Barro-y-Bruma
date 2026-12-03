using System.Collections.Generic;
using BrumaPx.Dialogue;
using BrumaPx.Player;
using BrumaPx.UI;
using BrumaPx.World;
using UnityEngine;
using UnityEngine.InputSystem;

namespace BrumaPx.Audio
{
    /// <summary>
    /// Sounds of the interface. AudioManager adds it; it watches the windows and the inventory.
    /// - Bag (leather and buckle), notebook, body and clothing windows (a book that opens and closes).
    /// - Inside a window: the cursor ticks with the arrows, Q and W turn notebook pages, confirming knocks
    ///   (in the clothing window it sounds like gear being put on), A-S-D-F in the bag clicks.
    /// - Dialogue: the box unrolls, each couple of letters makes a soft blip while the text is written, advancing clicks.
    /// - Using an item (from the belt, the bag or the body window): bandage, salve, drinking a tonic or tincture, herbs.
    /// </summary>
    public sealed class UiAudio : MonoBehaviour
    {
        BagView _bag;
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

            var k = Keyboard.current;
            bool anyWindow = _bagOpen || _noteOpen || _bodyOpen || _equipOpen;
            if (k != null && anyWindow)
            {
                bool arrow = k.leftArrowKey.wasPressedThisFrame || k.rightArrowKey.wasPressedThisFrame ||
                             k.upArrowKey.wasPressedThisFrame || k.downArrowKey.wasPressedThisFrame;
                if (arrow) Play("ui_cursor", 0.45f, 0.05f);
                if (_noteOpen && (k.qKey.wasPressedThisFrame || k.wKey.wasPressedThisFrame)) Play("ui_pagina", 0.6f);
                bool confirm = k.enterKey.wasPressedThisFrame || k.spaceKey.wasPressedThisFrame || k.eKey.wasPressedThisFrame;
                if (confirm) Play(_equipOpen ? "ui_equipar" : "ui_confirmar", 0.6f);
                if (_bagOpen && (k.aKey.wasPressedThisFrame || k.sKey.wasPressedThisFrame || k.dKey.wasPressedThisFrame || k.fKey.wasPressedThisFrame))
                    Play("ui_confirmar", 0.5f, 0.08f);
            }

            Dialogue(k);
        }

        void Edge(bool now, ref bool was, string open, string close)
        {
            if (now != was) Play(now ? open : close, 0.65f);
            was = now;
        }

        void Find()
        {
            if (_bag == null) _bag = FindFirstObjectByType<BagView>();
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

        void Dialogue(Keyboard k)
        {
            bool open = _dialogue != null && _dialogue.IsOpen;
            if (open && !_dlgOpen) { Play("ui_dialogo_abrir", 0.6f); _textLen = 0; }
            else if (!open && _dlgOpen) Play("ui_dialogo_avanzar", 0.5f);
            _dlgOpen = open;
            if (!open || _dialogue.bodyText == null) return;

            string text = _dialogue.bodyText.text ?? "";
            int len = text.Length;
            if (len < _textLen) { _textLen = 0; Play("ui_dialogo_avanzar", 0.5f); }    // next line
            // one soft blip every two letters written (spaces do not count), at most one a frame
            int before = _blipCount;
            for (int i = _textLen; i < len; i++) if (!char.IsWhiteSpace(text[i])) _blipCount++;
            if (_blipCount / 2 > before / 2) Play("ui_texto", 0.3f, 0.08f);
            _textLen = len;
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
                if (n < kv.Value) { Play(UseSound(kv.Key), 0.75f, 0.05f); break; }
            }
            _counts.Clear();
            foreach (var kv in now) _counts[kv.Key] = kv.Value;
        }

        static string UseSound(string item)
        {
            string s = item.ToLowerInvariant();
            if (s.Contains("venda")) return "ui_uso_venda";
            if (s.Contains("ungu")) return "ui_uso_unguento";
            if (s.Contains("tonic") || s.Contains("tintura")) return "ui_uso_beber";
            if (s.Contains("hierba")) return "ui_uso_hierba";
            return "ui_confirmar";
        }
    }
}
