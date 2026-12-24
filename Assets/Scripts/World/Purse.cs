using System;
using BrumaPx.Save;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// The hero's coins (claude/capitulo-1-logica.md). For now they come from people he helps; the trade with the
    /// healer and the doctor (stage 3) spends them. Shown under the bag (Tab) and saved with the game.
    /// </summary>
    public static class Purse
    {
        public static int Coins { get; private set; }

        public static event Action Changed;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            Coins = 0;
            Changed = null;
        }

        public static void Clear() { Coins = 0; }

        /// <summary>Adds coins and says so on screen.</summary>
        public static void Add(int n, bool notice = true)
        {
            if (n <= 0) return;
            Coins += n;
            if (notice) MapWorld.Banner("Recibes " + n + (n == 1 ? " moneda." : " monedas."), 3.5f);
            if (Changed != null) Changed();
        }

        /// <summary>Pays if there is enough; false (and nothing taken) if not.</summary>
        public static bool Spend(int n)
        {
            if (n < 0 || Coins < n) return false;
            Coins -= n;
            if (Changed != null) Changed();
            return true;
        }

        public static void WriteTo(SaveData d) { d.coins = Coins; }

        public static void ReadFrom(SaveData d) { Coins = d != null ? Mathf.Max(0, d.coins) : 0; }
    }
}
