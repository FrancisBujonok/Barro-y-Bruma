using System.Collections.Generic;
using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.UI
{
    /// <summary>
    /// The clothing window (P). Four slots (head, torso, arms, legs): up and down pick the slot, left and right
    /// leaf through the pieces the hero owns for it, Enter or E puts one on (or takes it off). Dressing takes time and
    /// the world does not stop: the hero cannot defend himself meanwhile, and a blow cancels it and closes the window.
    /// This keeps the state and the keys; PixelHud draws the window in leather and iron (DrawEquipWindow).
    /// (2026-12-25: the old uGUI panel was removed.)
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class EquipPanel : MonoBehaviour
    {
        [Header("Links")]
        public Equipment equipment;
        public HeroBody body;
        public HeroCombat combat;
        public Health health;

        bool _open;
        int _slot, _option;
        float _lastHp, _flashUntil;
        string _flash = string.Empty;
        readonly List<ArmorDef> _options = new List<ArmorDef>();

        public bool IsOpen { get { return _open; } }

        // ---- what PixelHud reads to draw the window
        public int Slot { get { return _slot; } }
        public int Option { get { return _option; } }
        public IReadOnlyList<ArmorDef> Options { get { return _options; } }
        public Equipment Equip { get { return equipment; } }
        public string FlashText { get { return !string.IsNullOrEmpty(_flash) && Time.unscaledTime < _flashUntil ? _flash : string.Empty; } }

        void OnDisable()
        {
            if (_open) Close();
        }

        void Update()
        {
            if (equipment == null || combat == null || health == null) return;

            if (!_open)
            {
                if (DioramaInput.EquipPressed() && !Inventory.MenuOpen && !health.IsDead && !Talking()) Open();
                return;
            }

            if (DioramaInput.EquipPressed() || DioramaInput.CancelPressed() || health.IsDead)
            {
                Close();
                return;
            }
            if (health.Current < _lastHp - 0.01f)
            {
                Close();
                return;
            }
            _lastHp = health.Current;

            Vector2Int step = DioramaInput.MenuStep();
            if (step.y != 0)
            {
                _slot = Mathf.Clamp(_slot - step.y, 0, ArmorSlotInfo.Count - 1);
                RebuildOptions(true);
            }
            else if (step.x != 0 && _options.Count > 0)
            {
                _option = (_option + step.x + _options.Count) % _options.Count;
            }
            if (DioramaInput.ConfirmPressed()) Confirm();
        }

        bool Talking()
        {
            return combat.hero != null && combat.hero.dialogue != null && combat.hero.dialogue.IsOpen;
        }

        void Open()
        {
            _open = true;
            Inventory.MenuOpen = true;
            combat.InputLocked = true;
            _lastHp = health.Current;
            _flash = string.Empty;
            RebuildOptions(true);
        }

        void Close()
        {
            _open = false;
            Inventory.MenuOpen = false;
            combat.InputLocked = false;
            if (equipment != null) equipment.Cancel(null);
        }

        void Flash(string text)
        {
            _flash = text;
            _flashUntil = Time.unscaledTime + 2.5f;
        }

        // Option 0 is "nothing"; the rest are the pieces he owns for the selected slot.
        void RebuildOptions(bool selectWorn)
        {
            _options.Clear();
            _options.Add(null);
            var wardrobe = equipment.Wardrobe;
            for (int i = 0; i < wardrobe.Count; i++)
                if (wardrobe[i].Slot == (ArmorSlot)_slot) _options.Add(wardrobe[i]);

            if (selectWorn)
            {
                ArmorDef worn = equipment.Worn((ArmorSlot)_slot);
                _option = worn != null ? Mathf.Max(0, _options.IndexOf(worn)) : 0;
            }
            else
            {
                _option = Mathf.Clamp(_option, 0, _options.Count - 1);
            }
        }

        void Confirm()
        {
            if (equipment.Busy)
            {
                Flash("Ya te estás vistiendo");
                return;
            }
            ArmorSlot slot = (ArmorSlot)_slot;
            ArmorDef pick = _options[_option];
            ArmorDef worn = equipment.Worn(slot);
            if (pick == null || pick == worn)
            {
                if (worn == null)
                {
                    Flash("No llevas nada en esa ranura");
                    return;
                }
                equipment.BeginUnequip(slot);
            }
            else
            {
                equipment.BeginEquip(pick);
            }
        }
    }
}
