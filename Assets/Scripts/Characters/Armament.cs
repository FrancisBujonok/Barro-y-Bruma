using System;
using System.Collections.Generic;
using BrumaPx.Data;
using UnityEngine;

namespace BrumaPx.Characters
{
    /// <summary>
    /// What a character holds: one weapon (light or heavy) and, with a light weapon, a shield.
    /// It drives the look (HeroSpriteDriver: the weapon's layers and its family of clips) and the blows
    /// (HeroCombat multiplies its profile by the numbers of the WeaponDef). It also keeps every weapon and shield he
    /// owns, which are changed in the clothing window (EquipPanel) like the clothes.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class Armament : MonoBehaviour
    {
        [SerializeField] WeaponDef _weapon;
        [SerializeField] WeaponDef _shield;

        public event Action Changed;

        readonly List<WeaponDef> _owned = new List<WeaponDef>();

        /// <summary>Every weapon and shield he owns, what he holds included.</summary>
        public IReadOnlyList<WeaponDef> Owned { get { return _owned; } }

        public WeaponDef Weapon { get { return _weapon; } }

        /// <summary>The shield in use. A heavy weapon takes both hands, so there is none with it.</summary>
        public WeaponDef Shield { get { return _weapon != null && _weapon.TwoHanded ? null : _shield; } }

        /// <summary>The shield he owns, even while a two-handed weapon keeps it on his back (saving reads it).</summary>
        public WeaponDef OwnedShield { get { return _shield; } }

        void Awake()
        {
            Own(_weapon);
            Own(_shield);
        }

        /// <summary>Adds a weapon or a shield to what he owns. False when he already had it.</summary>
        public bool Own(WeaponDef piece)
        {
            if (piece == null || _owned.Contains(piece)) return false;
            _owned.Add(piece);
            return true;
        }

        /// <summary>Replaces everything he owns and holds (a saved game, or what a background starts with).</summary>
        public void Restore(IEnumerable<WeaponDef> owned, WeaponDef weapon, WeaponDef shield)
        {
            _owned.Clear();
            if (owned != null) foreach (var w in owned) Own(w);
            Own(weapon);
            Own(shield);
            if (weapon == null) Own(_weapon);          // never empty-handed: he keeps the one he had
            else _weapon = weapon;
            _shield = shield != null && shield.Class == WeaponClass.Escudo ? shield : null;
            if (Changed != null) Changed();
        }

        public void SetWeapon(WeaponDef weapon)
        {
            if (weapon != null && weapon.Class == WeaponClass.Escudo) { SetShield(weapon); return; }
            Own(weapon);
            if (_weapon == weapon) return;
            _weapon = weapon;
            if (Changed != null) Changed();
        }

        public void SetShield(WeaponDef shield)
        {
            if (shield != null && shield.Class != WeaponClass.Escudo) return;
            Own(shield);
            if (_shield == shield) return;
            _shield = shield;
            if (Changed != null) Changed();
        }

        void OnValidate()
        {
            if (Application.isPlaying && Changed != null) Changed();
        }
    }
}
