using System.Collections.Generic;
using UnityEngine;

namespace BrumaPx.Menu
{
    /// <summary>
    /// A 480 x 270 picture drawn on the CPU, pixel by pixel, always in the game's palette, and shown on screen at a
    /// whole scale (x2, x3, x4...) with black bars. Used by the start menu so the picture, the rain and the letters
    /// all land on the same pixel grid. Coordinates are from the top-left.
    /// </summary>
    public sealed class PixelCanvas
    {
        public const int W = 480, H = 270;

        public static readonly Color32 Ink = Hex("141210");
        public static readonly Color32[] Palette =
        {
            Hex("141210"), Hex("2a2420"), Hex("3d332b"), Hex("594a3c"), Hex("7a6650"), Hex("9c8a70"),
            Hex("3f3e3b"), Hex("6e6c66"), Hex("9a968c"), Hex("c4bfb2"), Hex("2f3436"), Hex("4f5a5c"),
            Hex("7d8584"), Hex("3e1a18"), Hex("6b2a24"), Hex("8f4a36"),
            // extension used by the Blender renders
            Hex("b08a6a"), Hex("d2ac88"), Hex("e6e2d4"), Hex("2c2738"), Hex("5b5170"), Hex("4e4b34"), Hex("6f6a45"),
            Hex("b24a36"), Hex("1f2a1f"), Hex("2b3a2a"), Hex("3b4a33"), Hex("4f5c40"), Hex("1f1c1a")
        };

        public readonly Color32[] Buf = new Color32[W * H];
        public readonly Texture2D Texture;

        static byte[] _lut;     // 32x32x32 colour -> nearest palette index

        static readonly int[] Bayer = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };

        public PixelCanvas()
        {
            Texture = new Texture2D(W, H, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            BuildLut();
        }

        public static Color32 Hex(string h)
        {
            return new Color32(System.Convert.ToByte(h.Substring(0, 2), 16), System.Convert.ToByte(h.Substring(2, 2), 16),
                System.Convert.ToByte(h.Substring(4, 2), 16), 255);
        }

        static void BuildLut()
        {
            if (_lut != null) return;
            _lut = new byte[32 * 32 * 32];
            for (int r = 0; r < 32; r++)
                for (int g = 0; g < 32; g++)
                    for (int b = 0; b < 32; b++)
                    {
                        int R = r * 8 + 4, G = g * 8 + 4, B = b * 8 + 4, best = 0, bd = int.MaxValue;
                        for (int i = 0; i < Palette.Length; i++)
                        {
                            int dr = R - Palette[i].r, dg = G - Palette[i].g, db = B - Palette[i].b;
                            int d = dr * dr * 3 + dg * dg * 4 + db * db * 2;
                            if (d < bd) { bd = d; best = i; }
                        }
                        _lut[(r << 10) | (g << 5) | b] = (byte)best;
                    }
        }

        /// <summary>Nearest palette colour.</summary>
        public static Color32 Snap(int r, int g, int b)
        {
            r = Mathf.Clamp(r, 0, 255); g = Mathf.Clamp(g, 0, 255); b = Mathf.Clamp(b, 0, 255);
            return Palette[_lut[((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)]];
        }

        public static Color32 Scale(Color32 c, float k)
        {
            return Snap((int)(c.r * k), (int)(c.g * k), (int)(c.b * k));
        }

        public static bool BayerAbove(int x, int y, float level)
        {
            return (Bayer[(y & 3) * 4 + (x & 3)] + 0.5f) / 16f < level;
        }

        // -------------------------------------------------------------------------------------------- drawing

        public void Copy(Color32[] src) { System.Array.Copy(src, Buf, Buf.Length); }

        /// <summary>Pixel at (x, y) from the top-left.</summary>
        public int Index(int x, int y) { return (H - 1 - y) * W + x; }

        public void Set(int x, int y, Color32 c)
        {
            if ((uint)x >= W || (uint)y >= H) return;
            Buf[Index(x, y)] = c;
        }

        public Color32 Get(int x, int y)
        {
            if ((uint)x >= W || (uint)y >= H) return Ink;
            return Buf[Index(x, y)];
        }

        public void Fill(int x, int y, int w, int h, Color32 c)
        {
            for (int j = Mathf.Max(0, y); j < Mathf.Min(H, y + h); j++)
                for (int i = Mathf.Max(0, x); i < Mathf.Min(W, x + w); i++)
                    Buf[Index(i, j)] = c;
        }

        /// <summary>Draws a readable texture (its own pixels; alpha under half is skipped).</summary>
        public void Blit(Color32[] px, int pw, int ph, int x, int y)
        {
            for (int j = 0; j < ph; j++)
            {
                int ty = y + j;
                if ((uint)ty >= H) continue;
                int srow = (ph - 1 - j) * pw;
                for (int i = 0; i < pw; i++)
                {
                    int tx = x + i;
                    if ((uint)tx >= W) continue;
                    var c = px[srow + i];
                    if (c.a < 128) continue;
                    Buf[Index(tx, ty)] = c;
                }
            }
        }

        /// <summary>Every colour multiplied by k and snapped to the palette (fades, the lightning flash).</summary>
        public void Tint(float k, float add = 0f)
        {
            int a = (int)(add * 255f);
            for (int i = 0; i < Buf.Length; i++)
            {
                var c = Buf[i];
                Buf[i] = Snap((int)(c.r * k) + a, (int)(c.g * k) + a, (int)(c.b * k) + a);
            }
        }

        public void Apply()
        {
            Texture.SetPixels32(Buf);
            Texture.Apply(false);
        }

        // -------------------------------------------------------------------------------------------- caching

        static readonly Dictionary<Texture2D, Color32[]> Cache = new Dictionary<Texture2D, Color32[]>();

        /// <summary>The pixels of a texture (it must be readable). Cached.</summary>
        public static Color32[] Pixels(Texture2D t)
        {
            if (t == null) return null;
            Color32[] px;
            if (Cache.TryGetValue(t, out px)) return px;
            try { px = t.GetPixels32(); }
            catch (UnityException) { Debug.LogWarning("PixelCanvas: la textura '" + t.name + "' no es legible (Read/Write)."); px = null; }
            Cache[t] = px;
            return px;
        }

        public static void ClearCache() { Cache.Clear(); }
    }
}
