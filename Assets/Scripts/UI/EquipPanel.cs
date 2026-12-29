using System.Collections.Generic;
using BrumaPx.Characters;
using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.UI
{
    /// <summary>
    /// The clothing window (P). Seven rows: the weapon, the shield and the five slots of clothes (head, torso, arms,
    /// legs, coat). Up and down pick the row, left and right leaf through what the hero owns for it, Enter or E puts it on
    /// (or takes it off; he never goes without a weapon). It takes time and the world does not stop: the hero cannot
    /// defend himself meanwhile, and a blow cancels it and closes the window.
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
        readonly List<WeaponDef> _weapons = new List<WeaponDef>();

        /// <summary>Rows of the window: weapon, shield, and the armour slots after them.</summary>
        public const int WeaponRow = 0, ShieldRow = 1, FirstArmorRow = 2, Rows = FirstArmorRow + ArmorSlotInfo.Count;

        public bool IsOpen { get { return _open; } }

        // ---- what PixelHud reads to draw the window
        /// <summary>The chosen row (WeaponRow, ShieldRow, or FirstArmorRow plus the ArmorSlot).</summary>
        public int Row { get { return _slot; } }
        public bool OnWeapons { get { return _slot < FirstArmorRow; } }
        public ArmorSlot Slot { get { return (ArmorSlot)Mathf.Max(0, _slot - FirstArmorRow); } }
        public int Option { get { return _option; } }
        public int OptionCount { get { return OnWeapons ? _weapons.Count : _options.Count; } }
        /// <summary>The piece of clothing being looked at, or null for none.</summary>
        public ArmorDef PickedArmor { get { return !OnWeapons && _option < _options.Count ? _options[_option] : null; } }
        /// <summary>The weapon or shield being looked at, or null for none.</summary>
        public WeaponDef PickedWeapon { get { return OnWeapons && _option < _weapons.Count ? _weapons[_option] : null; } }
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
                _slot = Mathf.Clamp(_slot - step.y, 0, Rows - 1);
                RebuildOptions(true);
            }
            else if (step.x != 0 && OptionCount > 0)
            {
                _option = (_option + step.x + OptionCount) % OptionCount;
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

        // Option 0 is "nothing" (not for the weapon); the rest are the pieces he owns for the selected row.
        void RebuildOptions(bool selectWorn)
        {
            _options.Clear();
            _weapons.Clear();
            if (OnWeapons)
            {
                bool shield = _slot == ShieldRow;
                if (shield) _weapons.Add(null);
                Armament arms = equipment.Arms;
                if (arms != null)
                    foreach (WeaponDef w in arms.Owned)
                        if (w != null && (w.Class == WeaponClass.Escudo) == shield) _weapons.Add(w);
                WeaponDef held = arms == null ? null : shield ? arms.OwnedShield : arms.Weapon;
                _option = selectWorn ? Mathf.Max(0, _weapons.IndexOf(held)) : Mathf.Clamp(_option, 0, Mathf.Max(0, _weapons.Count - 1));
                return;
            }
            _options.Add(null);
            var wardrobe = equipment.Wardrobe;
            for (int i = 0; i < wardrobe.Count; i++)
                if (wardrobe[i].Slot == Slot) _options.Add(wardrobe[i]);

            if (selectWorn)
            {
                ArmorDef worn = equipment.Worn(Slot);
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
            if (OnWeapons)
            {
                ConfirmWeapon();
                return;
            }
            ArmorSlot slot = Slot;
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

        void ConfirmWeapon()
        {
            Armament arms = equipment.Arms;
            if (arms == null || _weapons.Count == 0) return;
            bool shield = _slot == ShieldRow;
            WeaponDef pick = PickedWeapon;
            WeaponDef held = shield ? arms.OwnedShield : arms.Weapon;
            if (!shield)
            {
                if (pick == held) Flash("Ya la tienes en la mano");
                else equipment.BeginHold(pick, false);
                return;
            }
            if (pick == held) pick = null;             // the one he carries: put it away
            if (pick == null && held == null) Flash("No llevas escudo");
            else equipment.BeginHold(pick, true);
        }
    }
}
