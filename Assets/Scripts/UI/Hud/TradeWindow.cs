using System.Collections.Generic;
using BrumaPx.Audio;
using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Player;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// The price list of a merchant, as a page torn from a notebook (Francis, 2026-12-24). It opens from the
    /// conversation ("Ver lo que vende"), stops time like the notebook, and closes with Esc. Arrows pick a line;
    /// E (or Enter) pays in coins or, on the last line, sells (a dried herb to the doctor; the pedlar, anything the
    /// two of them would buy, picked with left and right); Z barters with herbs
    /// (only the healer takes them). The mouse works too: over a line selects it, a click on the coin price pays
    /// with coins, a click on the herb price barters. PixelHud draws it; this class keeps the state and the sounds.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class TradeWindow : MonoBehaviour
    {
        public static TradeWindow Instance { get; private set; }

        Inventory _inv;
        HeroCombat _combat;
        Health _health;
        Merchant _m;
        int _cursor, _openFrame = -10, _requestFrame = -10;
        string _request;
        float _openedAt, _flashUntil, _tickAt = -10f;
        int _tickRow = -1;
        string _flash = string.Empty;
        bool _flashBad;

        public bool IsOpen { get { return _m != null; } }
        public Merchant Current { get { return _m; } }
        public int Cursor { get { return _cursor; } }
        public float OpenAge { get { return Time.unscaledTime - _openedAt; } }
        public string Flash { get { return Time.unscaledTime < _flashUntil ? _flash : string.Empty; } }
        public bool FlashBad { get { return _flashBad; } }
        /// <summary>The line just bought or sold (its check mark is drawn for a moment), or -1.</summary>
        public int TickRow { get { return Time.unscaledTime - _tickAt < 1.4f ? _tickRow : -1; } }
        public float TickAge { get { return Time.unscaledTime - _tickAt; } }
        public Inventory Bag { get { return _inv; } }

        /// <summary>Lines on the page: the offers, plus the one to sell on, for whoever buys from him.</summary>
        public int Rows { get { return _m == null ? 0 : _m.offers.Length + (HasSellRow ? 1 : 0); } }
        public bool HasSellRow { get { return Merchants.Buys(_m); } }
        public bool IsSellRow(int row) { return HasSellRow && row == _m.offers.Length; }

        readonly List<ItemDef> _sell = new List<ItemDef>();
        ItemDef _sellPick;

        /// <summary>What the sell line offers now (the pedlar leafs through his bag), and how many kinds there are.</summary>
        public ItemDef SellItem
        {
            get
            {
                Merchants.Sellable(_m, _inv, _sell);
                if (_sell.Count == 0) return null;
                if (_sellPick == null || !_sell.Contains(_sellPick)) _sellPick = _sell[0];
                return _sellPick;
            }
        }
        public int SellKinds { get { return _sell.Count; } }
        public int SellCount { get { return _inv != null && _sellPick != null ? _inv.CountWhere(i => i == _sellPick) : 0; } }

        /// <summary>Opens the page of a merchant on the next frame (called from a dialogue answer).</summary>
        public static void Request(string merchantId)
        {
            var w = Find();
            if (w == null) return;
            w._request = merchantId;
            w._requestFrame = Time.frameCount;
        }

        static TradeWindow Find()
        {
            if (Instance != null) return Instance;
            var hero = DioramaHeroCache.Hero;
            if (hero == null) return null;
            var w = hero.GetComponent<TradeWindow>();
            if (w == null) w = hero.gameObject.AddComponent<TradeWindow>();
            return w;
        }

        void Awake()
        {
            Instance = this;
            _inv = GetComponent<Inventory>();
            _combat = GetComponent<HeroCombat>();
            _health = GetComponent<Health>();
        }

        void OnDestroy() { if (Instance == this) Instance = null; }

        void OnDisable() { if (IsOpen) Close(); }

        void Update()
        {
            if (_request != null && Time.frameCount > _requestFrame)
            {
                var m = Merchants.Get(_request);
                _request = null;
                if (m != null && !IsOpen) Open(m);
            }
            if (!IsOpen) return;
            Time.timeScale = 0f;
            if (Time.frameCount <= _openFrame + 1) return;          // the key that opened it does not also buy
            if (DioramaInput.CancelPressed() || (_health != null && _health.IsDead)) { Close(); return; }
            Vector2Int step = DioramaInput.MenuStep();
            if (step.y != 0) Move(-step.y);
            else if (step.x != 0 && IsSellRow(_cursor)) Leaf(step.x);
            if (DioramaInput.ConfirmPressed()) Act(_cursor, false);
            else if (DioramaInput.LightPressed()) Act(_cursor, true);
        }

        void Open(Merchant m)
        {
            _m = m;
            _cursor = 0;
            _openFrame = Time.frameCount;
            _openedAt = Time.unscaledTime;
            _flash = string.Empty;
            _tickRow = -1;
            _sellPick = null;
            Inventory.MenuOpen = true;
            if (_combat != null) _combat.InputLocked = true;
            Time.timeScale = 0f;
            Sound("ui_libro_abrir", 0.6f);
            Sound("ui_pagina", 0.5f);
        }

        public void Close()
        {
            if (!IsOpen) return;
            _m = null;
            Inventory.MenuOpen = false;
            if (_combat != null) _combat.InputLocked = false;
            Time.timeScale = 1f;
            Sound("ui_libro_cerrar", 0.55f);
        }

        public void Hover(int row)
        {
            if (row < 0 || row >= Rows || row == _cursor) return;
            _cursor = row;
            Sound("ui_cursor", 0.4f);
        }

        // the next kind of thing to sell
        void Leaf(int by)
        {
            var now = SellItem;
            if (now == null || _sell.Count < 2) return;
            _sellPick = _sell[(_sell.IndexOf(now) + by + _sell.Count) % _sell.Count];
            Sound("ui_cursor", 0.45f);
        }

        void Move(int by)
        {
            if (Rows == 0) return;
            _cursor = (_cursor + by + Rows) % Rows;
            Sound("ui_cursor", 0.45f);
        }

        /// <summary>Pays for the line (coins, or herbs when barter), or sells one on the sell line.</summary>
        public void Act(int row, bool barter)
        {
            if (!IsOpen || row < 0 || row >= Rows) return;
            _cursor = row;
            Merchants.Result r;
            if (IsSellRow(row))
            {
                var selling = SellItem;
                int got = Merchants.SellPrice(_m, selling);
                r = Merchants.Sell(_m, _inv, selling);
                if (r == Merchants.Result.Ok) Done(row, "Vendiste: " + selling.DisplayName + ", por " + got + (got == 1 ? " moneda." : " monedas."), "ui_monedas");
                else Refuse(r);
                return;
            }
            var o = _m.offers[row];
            if (barter && o.herbs <= 0) { Refuse(Merchants.Result.NotTaken); return; }
            r = Merchants.Buy(_m, o, _inv, barter);
            if (r != Merchants.Result.Ok) { Refuse(r); return; }
            var item = Merchants.Item(o.item);
            string name = item != null ? item.DisplayName : o.item;
            Done(row, barter ? name + " al morral, por " + o.herbs + (o.herbs == 1 ? " hierba." : " hierbas.") : name + " al morral, por " + Merchants.Price(o) + " monedas.",
                 barter ? "ui_trueque" : "ui_monedas");
        }

        void Done(int row, string text, string sound)
        {
            _tickRow = row;
            _tickAt = Time.unscaledTime;
            Say(text, false);
            Sound(sound, 0.75f);
            Sound("ui_pluma", 0.45f);
        }

        void Refuse(Merchants.Result r)
        {
            Say(Merchants.Why(r), true);
            Sound("ui_nada", 0.55f);
        }

        void Say(string text, bool bad)
        {
            _flash = text;
            _flashBad = bad;
            _flashUntil = Time.unscaledTime + 2.6f;
        }

        static void Sound(string key, float volume)
        {
            var am = AudioManager.Instance;
            if (am != null) am.Play(key, null, volume, AudioChannel.Interfaz, 0.04f, 0.05f);
        }
    }
}
