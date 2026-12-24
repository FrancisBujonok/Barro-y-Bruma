using System.Collections.Generic;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// The map the survivor of the tower gives the hero when he bandages his arm (claude/capitulo-1-logica.md): a
    /// hand-drawn bit of parchment with only what the boy knows, the woods from his tower down to the hanging trees,
    /// and a cross where the Emboscador hides. One texel per map cell (2 m), row 0 north, colours of the palette.
    /// The notebook shows it as its "Mapa" page once ChapterState has the flag.
    /// </summary>
    public static class SurvivorMap
    {
        public const string Flag = "mapa_superviviente";

        public struct Mark
        {
            public string label;
            public Vector2 uv;        // 0..1 across the texture, y up
            public bool cross;
        }

        static Texture2D _tex;
        static readonly List<Mark> _marks = new List<Mark>();
        static int _c0, _r0, _cw, _rh;     // the part of the chapter map that the parchment covers (cells)

        // what he drew: around his tower, around the hanging trees, and the woods between
        static readonly Vector2 Tower = new Vector2(-18.7f, 96.2f), Hanged = new Vector2(-32.7f, -58.6f), Ambusher = new Vector2(-37.3f, -62.7f);
        const float TowerR = 78f, HangedR = 62f, PathR = 46f;

        static Color32 C(string h) { return BrumaPx.Menu.PixelCanvas.Hex(h); }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _tex = null; _marks.Clear(); }

        public static IList<Mark> Marks { get { Build(); return _marks; } }

        /// <summary>The parchment (built once from the chapter map).</summary>
        public static Texture2D Texture { get { Build(); return _tex; } }

        static void Build()
        {
            if (_tex != null || !MapGrid.Loaded) return;
            // only the part he drew, with a margin of paper around it
            float xMin = Mathf.Min(Tower.x - TowerR, Hanged.x - HangedR) - 10f, xMax = Mathf.Max(Tower.x + TowerR, Hanged.x + HangedR) + 10f;
            float zMin = Mathf.Min(Tower.y - TowerR, Hanged.y - HangedR) - 10f, zMax = Mathf.Max(Tower.y + TowerR, Hanged.y + HangedR) + 10f;
            _c0 = Mathf.Clamp(MapGrid.ColOf(xMin), 0, MapGrid.Cols - 1);
            int c1 = Mathf.Clamp(MapGrid.ColOf(xMax), 0, MapGrid.Cols - 1);
            _r0 = Mathf.Clamp(MapGrid.RowOf(zMax), 0, MapGrid.Rows - 1);
            int r1 = Mathf.Clamp(MapGrid.RowOf(zMin), 0, MapGrid.Rows - 1);
            _cw = c1 - _c0 + 1;
            _rh = r1 - _r0 + 1;
            int W = _cw, H = _rh;
            _tex = new Texture2D(W, H, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp, name = "Mapa del superviviente" };
            var px = new Color32[W * H];
            Color32 paper = C("9c8a70"), paperDark = C("7a6650"), ink = C("3d332b"), inkSoft = C("594a3c"), water = C("4f5a5c"),
                    marsh = C("6f6a45"), road = C("594a3c");
            for (int rr = 0; rr < H; rr++)
            {
                for (int cc = 0; cc < W; cc++)
                {
                    int c = _c0 + cc, r = _r0 + rr;
                    float x = MapGrid.CellX(c), z = MapGrid.CellZ(r);
                    var p = new Vector2(x, z);
                    float reach = Reach(p);
                    Color32 col = paper;
                    // paper grain
                    if (Hash(c, r) > 0.97f) col = paperDark;
                    if (reach > 0f)
                    {
                        byte id = MapGrid.IdAt(c, r);
                        bool dot = ((c + r * 3) % 5) == 0;
                        switch (id)
                        {
                            case 1: if (dot || ((c * 7 + r) % 6) == 0) col = inkSoft; break;              // woods: little trees
                            case 2: if ((c + r) % 4 == 0) col = ink; break;                               // dead woods
                            case 3: col = (c + r) % 2 == 0 ? marsh : paperDark; break;                     // marsh
                            case 4: case 12: col = water; break;
                            case 5: col = road; break;
                            case 7: case 8: col = (c - r) % 3 == 0 ? ink : inkSoft; break;               // rock
                            case 9: if ((c + r) % 3 == 0) col = ink; break;                               // ruins
                            case 10: col = ink; break;
                        }
                        // the edge of what he drew fades out in a stipple
                        if (reach < 1f && Hash(c + 31, r + 17) > reach) col = Hash(c, r) > 0.97f ? paperDark : paper;
                    }
                    px[(H - 1 - rr) * W + cc] = col;
                }
            }
            _tex.SetPixels32(px);
            _tex.Apply(false, false);

            _marks.Clear();
            _marks.Add(new Mark { label = "Emboscador", uv = Uv(Ambusher), cross = true });
            _marks.Add(new Mark { label = "Colgados", uv = Uv(Hanged + new Vector2(10f, 8f)) });
            _marks.Add(new Mark { label = "La torre", uv = Uv(Tower) });
        }

        // 1 well inside the drawn part, 0 outside, a band of 12 m in between
        static float Reach(Vector2 p)
        {
            float d = Mathf.Min((p - Tower).magnitude - TowerR, (p - Hanged).magnitude - HangedR);
            Vector2 ab = Hanged - Tower;
            float t = Mathf.Clamp01(Vector2.Dot(p - Tower, ab) / ab.sqrMagnitude);
            d = Mathf.Min(d, (p - (Tower + ab * t)).magnitude - PathR);
            return Mathf.Clamp01(-d / 12f);
        }

        /// <summary>A world point (x, z) on the parchment, 0..1 with y up.</summary>
        public static Vector2 Uv(Vector2 world)
        {
            Build();
            float x0 = MapGrid.XMin + _c0 * MapGrid.Cell, zTop = MapGrid.ZMax - _r0 * MapGrid.Cell;
            float u = (world.x - x0) / (_cw * MapGrid.Cell);
            float v = 1f - (zTop - world.y) / (_rh * MapGrid.Cell);
            return new Vector2(u, v);
        }

        static float Hash(int x, int y)
        {
            uint h = (uint)(x * 374761393 + y * 668265263);
            h = (h ^ (h >> 13)) * 1274126177u;
            return (h & 0xFFFF) / 65535f;
        }
    }
}
