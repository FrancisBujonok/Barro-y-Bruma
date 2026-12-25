using System;
using System.Collections.Generic;
using BrumaPx.Combat;
using BrumaPx.Data;
using UnityEngine;

namespace BrumaPx.Player
{
    /// <summary>A pile of one kind of item.</summary>
    public sealed class ItemStack
    {
        public ItemDef item;
        public int count;
    }

    /// <summary>
    /// What the hero carries. Two places, on purpose: the belt has four pockets (A, S, D, F) that are used at once,
    /// and the bag has twelve spaces that can only be reached by laying it out on the ground (see BagView).
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class Inventory : MonoBehaviour
    {
        public const int BeltSize = 4;

        [Serializable]
        public sealed class StartItem
        {
            public ItemDef item;
            [Min(1)] public int count = 1;
        }

        [Header("Links")]
        public Health health;
        public HeroCombat combat;

        [Header("Bag")]
        [SerializeField, Min(1)] int bagCapacity = 12;
        [Tooltip("What the hero carries when the game starts (test items for now).")]
        [SerializeField] StartItem[] startingItems = new StartItem[0];

        [Header("Use")]
        [SerializeField] float useCooldown = 0.35f;
        [SerializeField] float useNoise = 2.5f;

        /// <summary>True while the bag or the notebook is open; belt letters mean something else then.</summary>
        public static bool MenuOpen;

        public event Action Changed;

        readonly ItemStack[] _belt = new ItemStack[BeltSize];
        readonly List<ItemStack> _bag = new List<ItemStack>();
        float _nextUse;
        HeroBody _body;

        public int BagCapacity { get { return bagCapacity; } }
        public IReadOnlyList<ItemStack> Bag { get { return _bag; } }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            MenuOpen = false;
        }

        /// <summary>Spaces of the bag (the background decides it). What no longer fits is not thrown away.</summary>
        public void SetCapacity(int spaces) { bagCapacity = Mathf.Max(1, spaces); }

        void Start()
        {
            _body = GetComponent<HeroBody>();
            for (int i = 0; i < startingItems.Length; i++)
                if (startingItems[i] != null && startingItems[i].item != null)
                    Add(startingItems[i].item, startingItems[i].count);
        }

        void Update()
        {
            if (MenuOpen || health == null || health.IsDead) return;
            int slot = DioramaInput.BeltPressed();
            if (slot >= 0) UseBelt(slot);
        }

        /// <summary>Replaces everything carried (a saved game). The belt array has BeltSize entries, null = empty.</summary>
        public void Restore(ItemStack[] belt, List<ItemStack> bag)
        {
            for (int i = 0; i < BeltSize; i++) _belt[i] = belt != null && i < belt.Length ? belt[i] : null;
            _bag.Clear();
            if (bag != null)
                for (int i = 0; i < bag.Count && _bag.Count < bagCapacity; i++)
                    if (bag[i] != null && bag[i].item != null && bag[i].count > 0) _bag.Add(bag[i]);
            RaiseChanged();
        }

        public ItemStack GetBelt(int slot)
        {
            return slot >= 0 && slot < BeltSize ? _belt[slot] : null;
        }

        /// <summary>Puts items away. Returns how many did not fit.</summary>
        public int Add(ItemDef item, int count)
        {
            if (item == null || count <= 0) return count;

            for (int i = 0; i < BeltSize && count > 0; i++)
                count = Fill(_belt[i], item, count);
            for (int i = 0; i < _bag.Count && count > 0; i++)
                count = Fill(_bag[i], item, count);
            while (count > 0 && _bag.Count < bagCapacity)
            {
                int put = Mathf.Min(count, item.MaxStack);
                _bag.Add(new ItemStack { item = item, count = put });
                count -= put;
            }
            RaiseChanged();
            return count;
        }

        /// <summary>How many of this item still fit (belt piles of it, bag piles of it, and empty bag spaces).</summary>
        public int Room(ItemDef item)
        {
            if (item == null) return 0;
            int room = 0;
            for (int i = 0; i < BeltSize; i++) if (_belt[i] != null && _belt[i].item == item) room += item.MaxStack - _belt[i].count;
            for (int i = 0; i < _bag.Count; i++) if (_bag[i] != null && _bag[i].item == item) room += item.MaxStack - _bag[i].count;
            room += (bagCapacity - _bag.Count) * item.MaxStack;
            return Mathf.Max(0, room);
        }

        static int Fill(ItemStack stack, ItemDef item, int count)
        {
            if (stack == null || stack.item != item) return count;
            int room = item.MaxStack - stack.count;
            int put = Mathf.Min(room, count);
            stack.count += put;
            return count - put;
        }

        /// <summary>Moves a bag stack into a belt pocket. A pocket that was busy swaps its pile back into the bag.</summary>
        public bool AssignToBelt(int bagIndex, int slot)
        {
            if (bagIndex < 0 || bagIndex >= _bag.Count || slot < 0 || slot >= BeltSize) return false;
            ItemStack incoming = _bag[bagIndex];
            ItemStack current = _belt[slot];

            if (current != null && current.item == incoming.item)
            {
                int put = Mathf.Min(incoming.item.MaxStack - current.count, incoming.count);
                current.count += put;
                incoming.count -= put;
                if (incoming.count <= 0) _bag.RemoveAt(bagIndex);
            }
            else
            {
                _belt[slot] = incoming;
                if (current != null) _bag[bagIndex] = current;
                else _bag.RemoveAt(bagIndex);
            }
            RaiseChanged();
            return true;
        }

        /// <summary>Takes a belt pile back into the bag.</summary>
        public bool Unequip(int slot)
        {
            if (slot < 0 || slot >= BeltSize || _belt[slot] == null) return false;
            if (_bag.Count >= bagCapacity) return false;
            _bag.Add(_belt[slot]);
            _belt[slot] = null;
            RaiseChanged();
            return true;
        }

        public bool UseBelt(int slot)
        {
            ItemStack s = GetBelt(slot);
            if (!TryApply(s)) return false;
            if (s.count <= 0) _belt[slot] = null;
            RaiseChanged();
            return true;
        }

        public bool UseBag(int index)
        {
            if (index < 0 || index >= _bag.Count) return false;
            ItemStack s = _bag[index];
            if (!TryApply(s)) return false;
            if (s.count <= 0) _bag.RemoveAt(index);
            RaiseChanged();
            return true;
        }

        /// <summary>How many items in the belt and the bag match.</summary>
        public int CountWhere(Func<ItemDef, bool> match)
        {
            int n = 0;
            for (int i = 0; i < BeltSize; i++)
                if (_belt[i] != null && _belt[i].item != null && match(_belt[i].item)) n += _belt[i].count;
            for (int i = 0; i < _bag.Count; i++)
                if (_bag[i].item != null && match(_bag[i].item)) n += _bag[i].count;
            return n;
        }

        /// <summary>Takes one matching item out of the belt or the bag (the body window uses it on a zone).</summary>
        public bool TakeOne(Func<ItemDef, bool> match, out ItemDef item)
        {
            item = null;
            for (int i = 0; i < BeltSize; i++)
            {
                ItemStack s = _belt[i];
                if (s == null || s.item == null || s.count <= 0 || !match(s.item)) continue;
                item = s.item;
                if (--s.count <= 0) _belt[i] = null;
                RaiseChanged();
                return true;
            }
            for (int i = 0; i < _bag.Count; i++)
            {
                ItemStack s = _bag[i];
                if (s.item == null || s.count <= 0 || !match(s.item)) continue;
                item = s.item;
                if (--s.count <= 0) _bag.RemoveAt(i);
                RaiseChanged();
                return true;
            }
            return false;
        }

        // Uses one item of the pile if its effect would do anything right now.
        bool TryApply(ItemStack s)
        {
            if (s == null || s.item == null || s.count <= 0 || !s.item.IsUsable) return false;
            if (Time.unscaledTime < _nextUse) return false;
            if (health == null || health.IsDead) return false;
            if (combat != null && !combat.CanAct) return false;

            float power = HeroOrigin.RemedyPower(s.item);          // how well he uses remedies
            switch (s.item.Effect)
            {
                case ItemEffect.Heal:
                    bool canHeal = health.Current < health.max - 0.01f;
                    bool canClose = s.item.ClosesWound && _body != null && _body.HasOpenWound;
                    if (!canHeal && !canClose) return false;
                    if (canClose) _body.CloseWound();
                    if (canHeal) health.Heal(s.item.Amount * power);
                    break;
                case ItemEffect.PalliateBruma:
                    if (_body == null || !_body.CanPalliate) return false;
                    _body.Palliate(s.item.Amount * power, s.item.Duration * power);
                    break;
                case ItemEffect.CureZone:
                    if (_body == null || _body.WorstZone < 0) return false;
                    _body.Cure(_body.WorstZone, s.item.Amount * power);
                    break;
                case ItemEffect.CureBody:
                    if (_body == null || !_body.AnyCurable) return false;
                    _body.CureAll(s.item.Amount * power);
                    break;
                case ItemEffect.RestoreStamina:
                    if (combat == null || combat.Stamina01 >= 0.999f) return false;
                    combat.RestoreStamina(s.item.Amount * power);
                    break;
                default:
                    return false;
            }

            s.count--;
            _nextUse = Time.unscaledTime + useCooldown * (_body != null ? _body.Mult(BodyStat.ItemSpeed) : 1f);
            NoiseBus.Emit(transform.position, useNoise);
            return true;
        }

        void RaiseChanged()
        {
            if (Changed != null) Changed();
        }
    }
}
