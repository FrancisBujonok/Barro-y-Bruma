using BrumaPx.Data;
using BrumaPx.Save;
using UnityEngine;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// The mark of each background and of each stat (claude/simbolos-y-eleccion.md, 2026-12-28), in two sizes:
    /// - 11 px, three tones that are dyed here: beside the answers of a talk that depend on one (DialogueNode.Own and
    ///   DialogueNode.Check) and beside the stats of the notebook. From tools/menu/simbolos.py.
    /// - 32 px, the lead badge of a trade, for the page of "Nueva partida". From Blender (tools/blender/sellos_build.py).
    /// Both are one strip each in Resources/Hud, in the order of Order.
    /// </summary>
    public static class HudSymbols
    {
        public const int Size = 11, SealSize = 32;

        /// <summary>Ids in the order of the strips: the backgrounds, then the stats in the order of HeroStat.</summary>
        static readonly string[] Order =
        {
            "sepulturero", "ratero", "herborista", "barbero", "desertor", "penitente", "buhonero", "cazador",
            "fuerza", "vigor", "agilidad", "percepcion", "saber", "labia"
        };
        const int Backgrounds = 8;

        /// <summary>How the small mark is dyed: on leather (by kind, or dim when out of reach) or as ink on paper.</summary>
        public enum Ink { Kind, Dim, Paper }

        static readonly Color32[] Brass = { HudCanvas.bo, HudCanvas.p1, HudCanvas.k5 };
        static readonly Color32[] Slate = { HudCanvas.g9, HudCanvas.s2, HudCanvas.s1 };
        static readonly Color32[] Dimmed = { HudCanvas.k5, HudCanvas.k4, HudCanvas.k3 };
        static readonly Color32[] Inked = { HudCanvas.k5, HudCanvas.k3, HudCanvas.k1 };

        static Sprite32 _small, _seals;
        static bool _loaded;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _small = _seals = null; _loaded = false; }

        static void Load()
        {
            if (_loaded) return;
            _loaded = true;
            _small = Strip("Hud/simbolos_11");
            _seals = Strip("Hud/sellos_32");
        }

        static Sprite32 Strip(string path)
        {
            var t = Resources.Load<Texture2D>(path);
            if (t == null) { Debug.LogWarning("HudSymbols: falta Resources/" + path + "."); return null; }
            try { return new Sprite32(t); }
            catch (UnityException) { Debug.LogWarning("HudSymbols: " + path + " no es legible (Read/Write)."); return null; }
        }

        static int IndexOf(string id) { return string.IsNullOrEmpty(id) ? -1 : System.Array.IndexOf(Order, id); }

        /// <summary>The mark of a stat.</summary>
        public static string Of(HeroStat stat) { return Order[Backgrounds + (int)stat]; }

        /// <summary>What a mark stands for, in words ("Ratero", "Labia").</summary>
        public static string Label(string id)
        {
            int n = IndexOf(id);
            if (n >= Backgrounds) return HeroStatInfo.Label((HeroStat)(n - Backgrounds));
            var bg = SaveCatalog.Instance != null ? SaveCatalog.Instance.Background(id) : null;
            return bg != null ? bg.DisplayName : string.Empty;
        }

        /// <summary>The small mark with its top-left at (x, y).</summary>
        public static void Draw(HudCanvas c, string id, int x, int y, Ink ink)
        {
            Load();
            int n = IndexOf(id);
            if (n < 0 || _small == null) return;
            var dye = ink == Ink.Dim ? Dimmed : ink == Ink.Paper ? Inked : n < Backgrounds ? Brass : Slate;
            for (int j = 0; j < Size; j++)
                for (int i = 0; i < Size; i++)
                {
                    var p = _small.At(n * Size + i, j);
                    if (p.a < 128) continue;
                    c.Put(x + i, y + j, dye[p.r > 170 ? 0 : p.r > 130 ? 1 : 2]);
                }
        }

        /// <summary>The lead badge of a background. worn: in the shade, for the ones not being looked at.</summary>
        public static void Seal(HudCanvas c, string id, int x, int y, bool worn)
        {
            Load();
            int n = IndexOf(id);
            if (n < 0 || n >= Backgrounds || _seals == null) return;
            for (int j = 0; j < SealSize; j++)
                for (int i = 0; i < SealSize; i++)
                {
                    var p = _seals.At(n * SealSize + i, j);
                    if (p.a >= 128) c.Put(x + i, y + j, worn ? Shade(p) : p);
                }
        }

        // one step down the ramp of each material: lead and brass
        static Color32 Shade(Color32 p)
        {
            if (Same(p, HudCanvas.g9)) return HudCanvas.g8;
            if (Same(p, HudCanvas.g8)) return HudCanvas.g7;
            if (Same(p, HudCanvas.g7)) return HudCanvas.g6;
            if (Same(p, HudCanvas.bo)) return HudCanvas.p1;
            if (Same(p, HudCanvas.p1)) return HudCanvas.p0;
            if (Same(p, HudCanvas.p0)) return HudCanvas.k5;
            if (Same(p, HudCanvas.k5)) return HudCanvas.k4;
            return p;
        }

        static bool Same(Color32 a, Color32 b) { return a.r == b.r && a.g == b.g && a.b == b.b; }
    }
}
