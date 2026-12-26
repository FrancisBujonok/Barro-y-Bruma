using System.Collections.Generic;
using BrumaPx.Data;
using BrumaPx.Player;
using BrumaPx.Save;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>One line of a price list: an item, its price in coins and, where it is taken, in dried herbs.</summary>
    public sealed class Offer
    {
        public string item;
        public int coins, herbs, stock;
    }

    /// <summary>Who sells what (claude/capitulo-1-logica.md, stage 3). The page drawn for each is in PixelHud.</summary>
    public sealed class Merchant
    {
        public string id, title, subtitle;
        public Offer[] offers;
        /// <summary>Coins paid for one dried herb (0: does not buy).</summary>
        public int buysHerb;
        /// <summary>What marks the paper: "hierba" (a green herb stain) or "tinta" (a violet blot).</summary>
        public string stain;
    }

    /// <summary>
    /// The two who sell in chapter one and what is left on their shelves. The healer takes coins or dried herbs,
    /// and herbs are much the better deal: she knows what her remedies cost (one herb is worth 2 coins to the
    /// doctor; her salve is 24 coins or 3 herbs). The doctor only takes coins, buys herbs cheap and sells the one
    /// thing he has against the Bruma: a brew that slows it, which he himself says is no cure. Every time jump the
    /// shelves are full again. Saved with the game.
    /// The prices here are the plain ones: the hero's Labia moves what he pays and is paid (HeroOrigin), and the
    /// pedlar (BackgroundSkill.OjoDeFeria) can sell any remedy to either of them.
    /// </summary>
    public static class Merchants
    {
        public const string Curandera = "curandera", Medico = "medico";
        public const string HerbId = "hierba_seca";

        public static readonly Merchant CuranderaDef = new Merchant
        {
            id = Curandera,
            title = "Remedios de la curandera",
            subtitle = "en monedas o en hierbas secas",
            stain = "hierba",
            offers = new[]
            {
                new Offer { item = "unguento", coins = 24, herbs = 3, stock = 3 },
                new Offer { item = "tintura", coins = 30, herbs = 4, stock = 2 },
                new Offer { item = "venda", coins = 6, herbs = 1, stock = 4 },
            },
        };

        public static readonly Merchant MedicoDef = new Merchant
        {
            id = Medico,
            title = "Lo que vende el médico",
            subtitle = "solo monedas",
            stain = "tinta",
            buysHerb = 2,
            offers = new[]
            {
                new Offer { item = "brebaje_medico", coins = 20, stock = 2 },
                new Offer { item = "tonico", coins = 14, stock = 3 },
                new Offer { item = "tintura", coins = 36, stock = 1 },
                new Offer { item = "venda", coins = 8, stock = 3 },
            },
        };

        static readonly Dictionary<string, int> Stock = new Dictionary<string, int>();
        static bool _stocked;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Clear(); }

        public static Merchant Get(string id)
        {
            if (id == Curandera) return CuranderaDef;
            if (id == Medico) return MedicoDef;
            return null;
        }

        static string Key(Merchant m, Offer o) { return m.id + ":" + o.item; }

        /// <summary>Full shelves (a new chapter, and after every time jump).</summary>
        public static void Restock()
        {
            foreach (var m in new[] { CuranderaDef, MedicoDef })
                foreach (var o in m.offers) Stock[Key(m, o)] = o.stock;
            _stocked = true;
        }

        public static void Clear()
        {
            Stock.Clear();
            _stocked = false;
        }

        public static int Left(Merchant m, Offer o)
        {
            if (!_stocked) Restock();
            int n;
            return Stock.TryGetValue(Key(m, o), out n) ? n : o.stock;
        }

        public static ItemDef Item(string id)
        {
            var cat = SaveCatalog.Instance;
            return cat != null ? cat.Item(id) : null;
        }

        // ------------------------------------------------------------------------------------------ the deals

        public enum Result { Ok, NoStock, NoRoom, NoCoins, NoHerbs, NotTaken, NoItem }

        public static string Why(Result r)
        {
            switch (r)
            {
                case Result.NoStock: return "No le queda.";
                case Result.NoRoom: return "No te cabe en el morral.";
                case Result.NoCoins: return "No te alcanzan las monedas.";
                case Result.NoHerbs: return "Te faltan hierbas.";
                case Result.NotTaken: return "Eso no lo cambia.";
                case Result.NoItem: return "No tienes nada para vender.";
            }
            return string.Empty;
        }

        /// <summary>What an offer costs this hero, in coins.</summary>
        public static int Price(Offer o) { return Mathf.Max(1, Mathf.RoundToInt(o.coins * HeroOrigin.BuyFactor)); }

        // what a merchant gives for a remedy, before the hero's Labia: about 4 tenths of the cheapest shelf price,
        // so buying to sell again to them never pays
        static int BaseSell(string itemId)
        {
            switch (itemId)
            {
                case HerbId: return 2;
                case "venda": return 3;
                case "tonico": return 6;
                case "brebaje_medico": return 8;
                case "unguento": return 10;
                case "tintura": return 13;
                default: return 0;
            }
        }

        /// <summary>Whether this merchant buys from this hero: the doctor buys herbs; the pedlar sells to anyone.</summary>
        public static bool Buys(Merchant m) { return m != null && (m.buysHerb > 0 || HeroOrigin.Has(BackgroundSkill.OjoDeFeria)); }

        /// <summary>Coins this merchant gives the hero for one of the item (0: does not want it).</summary>
        public static int SellPrice(Merchant m, ItemDef item)
        {
            if (m == null || item == null) return 0;
            bool feria = HeroOrigin.Has(BackgroundSkill.OjoDeFeria);
            int b = item.Id == HerbId && m.buysHerb > 0 ? m.buysHerb : feria ? BaseSell(item.Id) : 0;
            if (b <= 0) return 0;
            int coins = Mathf.Max(1, Mathf.RoundToInt(b * HeroOrigin.SellFactor));
            // with a lot of Labia the two prices would cross: never more than what the cheapest shelf asks him, less one
            foreach (var shop in new[] { CuranderaDef, MedicoDef })
                foreach (var o in shop.offers)
                    if (o.item == item.Id) coins = Mathf.Min(coins, Mathf.Max(1, Price(o) - 1));
            return coins;
        }

        /// <summary>What the hero carries that this merchant would buy, without repeats. With nothing to sell, the herb
        /// (the line says so with an x0).</summary>
        public static void Sellable(Merchant m, Inventory inv, List<ItemDef> into)
        {
            into.Clear();
            if (!Buys(m)) return;
            if (inv != null)
            {
                for (int i = 0; i < Inventory.BeltSize; i++) AddSellable(m, inv.GetBelt(i), into);
                foreach (var s in inv.Bag) AddSellable(m, s, into);
            }
            var herb = Item(HerbId);
            if (into.Count == 0 && herb != null) into.Add(herb);
        }

        static void AddSellable(Merchant m, ItemStack s, List<ItemDef> into)
        {
            if (s != null && s.item != null && s.count > 0 && !into.Contains(s.item) && SellPrice(m, s.item) > 0) into.Add(s.item);
        }

        public static int Herbs(Inventory inv) { return inv != null ? inv.CountWhere(i => i != null && i.Id == HerbId) : 0; }

        /// <summary>Buys one: with coins, or (barter) with dried herbs.</summary>
        public static Result Buy(Merchant m, Offer o, Inventory inv, bool barter)
        {
            var item = Item(o.item);
            if (item == null || inv == null) return Result.NoItem;
            if (Left(m, o) <= 0) return Result.NoStock;
            if (barter && o.herbs <= 0) return Result.NotTaken;
            if (inv.Room(item) < 1) return Result.NoRoom;
            if (barter)
            {
                if (Herbs(inv) < o.herbs) return Result.NoHerbs;
                ItemDef taken;
                for (int i = 0; i < o.herbs; i++) inv.TakeOne(x => x != null && x.Id == HerbId, out taken);
            }
            else if (!Purse.Spend(Price(o))) return Result.NoCoins;
            inv.Add(item, 1);
            Stock[Key(m, o)] = Left(m, o) - 1;
            if (m.id == Curandera && barter && !Journal.Knows("curandera_trueque"))
                Journal.Write("curandera_trueque", "La curandera",
                    "Le cambié hierbas secas por un remedio. Las toma mucho mejor que las monedas: dice que sabe lo que le cuesta cada frasco.");
            return Result.Ok;
        }

        /// <summary>Sells one of an item to a merchant that wants it.</summary>
        public static Result Sell(Merchant m, Inventory inv, ItemDef item)
        {
            int price = SellPrice(m, item);
            if (price <= 0) return Result.NotTaken;
            ItemDef taken;
            if (inv == null || !inv.TakeOne(x => x == item, out taken)) return Result.NoItem;
            Purse.Add(price, false);
            return Result.Ok;
        }

        // ------------------------------------------------------------------------------------------ save

        public static void WriteTo(SaveData d)
        {
            if (!_stocked) Restock();
            var keys = new List<string>();
            var counts = new List<int>();
            foreach (var kv in Stock) { keys.Add(kv.Key); counts.Add(kv.Value); }
            d.tradeKeys = keys.ToArray();
            d.tradeCounts = counts.ToArray();
        }

        public static void ReadFrom(SaveData d)
        {
            Clear();
            if (d == null || d.tradeKeys == null || d.tradeKeys.Length == 0) { Restock(); return; }
            Restock();
            for (int i = 0; i < d.tradeKeys.Length && i < d.tradeCounts.Length; i++)
                if (!string.IsNullOrEmpty(d.tradeKeys[i])) Stock[d.tradeKeys[i]] = Mathf.Max(0, d.tradeCounts[i]);
        }
    }
}
