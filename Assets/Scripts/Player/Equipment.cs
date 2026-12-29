using System;
using System.Collections.Generic;
using BrumaPx.Characters;
using BrumaPx.Combat;
using BrumaPx.Data;
using UnityEngine;

namespace BrumaPx.Player
{
    /// <summary>
    /// What the hero wears. The wardrobe holds every piece he owns (apart from the bag, on purpose) and each of the
    /// slots can carry one piece. Putting one on or taking it off takes time, during which the hero is busy: a
    /// blow stops it. What is worn is read by HeroBody: cover against the Bruma, share of each blow absorbed, and
    /// stat changes (the heavy pieces slow him down). Changing the weapon or the shield (Armament) goes through here
    /// too, so it takes its moment and is stopped the same way.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class Equipment : MonoBehaviour
    {
        const float MaxBlowReduction = 0.75f;
        /// <summary>Seconds to change the weapon or the shield.</summary>
        public const float HoldSeconds = 1f;

        [Header("Links")]
        public Health health;
        public HeroBody body;

        [Tooltip("Pieces the hero owns when the game starts (test wardrobe for now).")]
        [SerializeField] ArmorDef[] startingWardrobe = new ArmorDef[0];

        public event Action Changed;

        readonly List<ArmorDef> _wardrobe = new List<ArmorDef>();
        readonly ArmorDef[] _worn = new ArmorDef[ArmorSlotInfo.Count];
        readonly float[] _mult = new float[BodyStatInfo.Count];
        float _blow;

        bool _busy, _putOn;
        ArmorDef _target;
        ArmorSlot _slot;
        float _total, _left, _lastHp;

        Armament _arms;
        bool _holding, _holdShield;
        WeaponDef _hold;

        /// <summary>The weapons he owns and holds (the sprite adds the component when the game starts).</summary>
        public Armament Arms
        {
            get { if (_arms == null) _arms = GetComponent<Armament>(); return _arms; }
        }

        public IReadOnlyList<ArmorDef> Wardrobe { get { return _wardrobe; } }
        public ArmorDef Worn(ArmorSlot slot) { return _worn[(int)slot]; }
        public bool Busy { get { return _busy; } }
        public float Progress01 { get { return _busy && _total > 0f ? Mathf.Clamp01(1f - _left / _total) : 0f; } }

        /// <summary>"Te pones: Cota de malla" while a change is under way, empty otherwise.</summary>
        public string BusyText
        {
            get
            {
                if (_busy && _holding && _hold != null) return (_putOn ? "Empuñas: " : "Guardas: ") + _hold.DisplayName;
                if (!_busy || _target == null) return string.Empty;
                return (_putOn ? "Te pones: " : "Te quitas: ") + _target.DisplayName;
            }
        }

        /// <summary>Share of every blow the worn pieces absorb, 0 to 0.75.</summary>
        public float BlowReduction { get { return _blow; } }

        /// <summary>Multiplier the worn pieces put on a stat (1 = unchanged).</summary>
        public float StatMult(BodyStat stat) { return _mult[(int)stat]; }

        /// <summary>Share of the Bruma stopped in this zone by what is worn there (0 when nothing covers it): the coat
        /// goes over the armour, so each one stops its part of what the other lets through.</summary>
        public float CoverFor(string zoneId)
        {
            float through = 1f;
            for (int s = 0; s < _worn.Length; s++)
                if (_worn[s] != null && ArmorSlotInfo.Covers((ArmorSlot)s, zoneId)) through *= 1f - _worn[s].BrumaCover;
            return 1f - through;
        }

        /// <summary>The piece worn over a zone, or null. Armour before the coat, when there are both.</summary>
        public ArmorDef PieceCovering(string zoneId)
        {
            for (int s = 0; s < _worn.Length; s++)
                if (_worn[s] != null && ArmorSlotInfo.Covers((ArmorSlot)s, zoneId)) return _worn[s];
            return null;
        }

        void Awake()
        {
            for (int i = 0; i < _mult.Length; i++) _mult[i] = 1f;
        }

        void Start()
        {
            for (int i = 0; i < startingWardrobe.Length; i++) Add(startingWardrobe[i]);
            // his own coat from the first frame; then a background or a saved game replaces all this (Restore)
            WearCoat(HeroOrigin.StartingCoat);
        }

        /// <summary>Replaces the wardrobe and what is worn (a saved game). worn has one entry per slot.</summary>
        public void Restore(List<ArmorDef> wardrobe, ArmorDef[] worn)
        {
            _busy = _holding = false;
            _target = null;
            _wardrobe.Clear();
            if (wardrobe != null)
                foreach (var p in wardrobe) if (p != null && !_wardrobe.Contains(p)) _wardrobe.Add(p);
            for (int s = 0; s < _worn.Length; s++)
            {
                ArmorDef p = worn != null && s < worn.Length ? worn[s] : null;
                if (p != null && (int)p.Slot != s) p = null;
                if (p != null && !_wardrobe.Contains(p)) _wardrobe.Add(p);
                _worn[s] = p;
            }
            RaiseChanged();
        }

        /// <summary>Puts a coat on at once, if he wears none (the start of a game, or one saved before coats).</summary>
        public void WearCoat(ArmorDef coat)
        {
            if (coat == null || coat.Slot != ArmorSlot.Abrigo || _worn[(int)ArmorSlot.Abrigo] != null) return;
            if (!_wardrobe.Contains(coat)) _wardrobe.Add(coat);
            _worn[(int)ArmorSlot.Abrigo] = coat;
            RaiseChanged();
        }

        /// <summary>Adds a piece to the wardrobe. Returns false when he already has it.</summary>
        public bool Add(ArmorDef piece)
        {
            if (piece == null || _wardrobe.Contains(piece)) return false;
            _wardrobe.Add(piece);
            RaiseChanged();
            return true;
        }

        public bool BeginEquip(ArmorDef piece)
        {
            if (_busy || piece == null || !_wardrobe.Contains(piece)) return false;
            ArmorDef old = _worn[(int)piece.Slot];
            if (old == piece) return false;
            _busy = true;
            _putOn = true;
            _target = piece;
            _slot = piece.Slot;
            _total = piece.EquipSeconds + (old != null ? old.UnequipSeconds : 0f);
            Begin();
            return true;
        }

        public bool BeginUnequip(ArmorSlot slot)
        {
            ArmorDef piece = _worn[(int)slot];
            if (_busy || piece == null) return false;
            _busy = true;
            _putOn = false;
            _target = piece;
            _slot = slot;
            _total = piece.UnequipSeconds;
            Begin();
            return true;
        }

        /// <summary>Starts changing the weapon, or the shield (null puts the shield away). He never goes without a weapon.</summary>
        public bool BeginHold(WeaponDef piece, bool shield)
        {
            if (_busy || Arms == null) return false;
            WeaponDef now = shield ? Arms.OwnedShield : Arms.Weapon;
            if (piece == now || (piece == null && !shield)) return false;
            _busy = true;
            _holding = true;
            _holdShield = shield;
            _putOn = piece != null;
            _hold = piece != null ? piece : now;
            _target = null;
            _total = HoldSeconds;
            Begin();
            return true;
        }

        void Begin()
        {
            _total = Mathf.Max(0.05f, _total);
            _left = _total;
            _lastHp = health != null ? health.Current : 0f;
        }

        /// <summary>Stops the change under way. The reason, when given, is said to the hero.</summary>
        public void Cancel(string reason)
        {
            if (!_busy) return;
            _busy = _holding = false;
            _target = null;
            if (!string.IsNullOrEmpty(reason) && body != null) body.Say(reason);
        }

        void Update()
        {
            if (health == null) return;
            if (health.IsDead)
            {
                Cancel(null);
                return;
            }
            if (!_busy)
            {
                _lastHp = health.Current;
                return;
            }
            if (health.Current < _lastHp - 0.01f)
            {
                _lastHp = health.Current;
                Cancel("Te golpean: dejas de vestirte");
                return;
            }
            _lastHp = health.Current;
            _left -= Time.deltaTime;
            if (_left <= 0f) Finish();
        }

        void Finish()
        {
            _busy = false;
            if (_holding)
            {
                _holding = false;
                if (Arms == null || _hold == null) return;
                if (_holdShield) Arms.SetShield(_putOn ? _hold : null);
                else Arms.SetWeapon(_hold);
                if (body != null) body.Say((_putOn ? "Empuñas: " : "Guardas: ") + _hold.DisplayName);
                return;
            }
            ArmorDef piece = _target;
            _target = null;
            if (piece == null) return;
            _worn[(int)_slot] = _putOn ? piece : null;
            if (body != null) body.Say((_putOn ? "Te pones: " : "Te quitas: ") + piece.DisplayName);
            RaiseChanged();
        }

        void RaiseChanged()
        {
            float blow = 0f;
            for (int i = 0; i < _mult.Length; i++) _mult[i] = 1f;
            for (int s = 0; s < _worn.Length; s++)
            {
                ArmorDef p = _worn[s];
                if (p == null) continue;
                blow += p.BlowReduction;
                var mods = p.Mods;
                for (int m = 0; mods != null && m < mods.Length; m++)
                    if (mods[m] != null) _mult[(int)mods[m].stat] *= 1f + mods[m].change;
            }
            _blow = Mathf.Clamp(blow, 0f, MaxBlowReduction);
            if (Changed != null) Changed();
        }
    }
}
