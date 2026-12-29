using System.Collections.Generic;
using UnityEngine;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// The HUD's 480 x 270 picture, drawn on the CPU pixel by pixel in the HUD palette (24 colours plus amber, alert
    /// and paper), transparent where nothing is drawn. Coordinates are from the top-left. Same idea as the start
    /// menu's PixelCanvas, but cleared to transparent so the diorama shows through. See docs/hud-guidelines.md.
    /// </summary>
    public sealed class HudCanvas
    {
        public const int W = 480, H = 270;

        // palette (names follow the mockup: k = browns, g = greys, s = slate, r = rust, v = Bruma)
        public static readonly Color32 k0 = Hex("141210"), k1 = Hex("2a2420"), k2 = Hex("3d332b"), k3 = Hex("594a3c"),
            k4 = Hex("7a6650"), k5 = Hex("9c8a70"), g6 = Hex("3f3e3b"), g7 = Hex("6e6c66"), g8 = Hex("9a968c"),
            g9 = Hex("c4bfb2"), s0 = Hex("2f3436"), s1 = Hex("4f5a5c"), s2 = Hex("7d8584"), r0 = Hex("3e1a18"),
            r1 = Hex("6b2a24"), r2 = Hex("8f4a36"), p0 = Hex("b08a6a"), p1 = Hex("d2ac88"), bo = Hex("e6e2d4"),
            v0 = Hex("2c2738"), v1 = Hex("5b5170"), m0 = Hex("4e4b34"), m1 = Hex("6f6a45"), rv = Hex("b24a36"),
            amb = Hex("e0a048"), alr = Hex("cc4630");
        public static readonly Color32 None = new Color32(0, 0, 0, 0);

        static readonly int[] Bayer = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
        public static int Bay(int x, int y) { return Bayer[(y & 3) * 4 + (x & 3)]; }

        public readonly Color32[] Buf = new Color32[W * H];
        public readonly Texture2D Texture;

        public HudCanvas()
        {
            Texture = new Texture2D(W, H, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp, name = "Pixel HUD" };
        }

        public static Color32 Hex(string h)
        {
            return new Color32(System.Convert.ToByte(h.Substring(0, 2), 16), System.Convert.ToByte(h.Substring(2, 2), 16),
                System.Convert.ToByte(h.Substring(4, 2), 16), 255);
        }

        public void Clear() { System.Array.Clear(Buf, 0, Buf.Length); }

        public void Apply()
        {
            Texture.SetPixels32(Buf);
            Texture.Apply(false);
        }

        // ------------------------------------------------------------------------------------------ primitives

        public void Put(int x, int y, Color32 c)
        {
            if ((uint)x >= W || (uint)y >= H || c.a == 0) return;
            Buf[(H - 1 - y) * W + x] = c;
        }

        public void Rect(int x, int y, int w, int h, Color32 c)
        {
            int x0 = Mathf.Max(0, x), x1 = Mathf.Min(W, x + w), y0 = Mathf.Max(0, y), y1 = Mathf.Min(H, y + h);
            for (int j = y0; j < y1; j++) { int row = (H - 1 - j) * W; for (int i = x0; i < x1; i++) Buf[row + i] = c; }
        }

        public void HL(int x, int y, int w, Color32 c) { for (int i = 0; i < w; i++) Put(x + i, y, c); }
        public void VL(int x, int y, int h, Color32 c) { for (int j = 0; j < h; j++) Put(x, y + j, c); }

        /// <summary>Bayer pattern of one colour: lvl from 0 (nothing) to 16 (solid).</summary>
        public void Dith(int x, int y, int w, int h, Color32 c, int lvl)
        {
            for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) if (Bay(x + i, y + j) < lvl) Put(x + i, y + j, c);
        }

        /// <summary>2 px frame: dark outside, light top-left, shadow bottom-right, outer corner pixel cut.</summary>
        public void Frame(int x, int y, int w, int h, Color32 o, Color32 l, Color32 s)
        {
            HL(x + 1, y, w - 2, o); HL(x + 1, y + h - 1, w - 2, o); VL(x, y + 1, h - 2, o); VL(x + w - 1, y + 1, h - 2, o);
            HL(x + 1, y + 1, w - 2, l); VL(x + 1, y + 2, h - 3, l);
            HL(x + 2, y + h - 2, w - 3, s); VL(x + w - 2, y + 2, h - 4, s);
        }

        public void Frame(int x, int y, int w, int h, Color32[] f) { Frame(x, y, w, h, f[0], f[1], f[2]); }

        public void Panel(int x, int y, int w, int h, Color32 fill, Color32[] f)
        {
            Rect(x + 2, y + 2, w - 4, h - 4, fill);
            Frame(x, y, w, h, f);
        }

        /// <summary>Rows of characters; each char looks up a colour ('.' or unknown = nothing).</summary>
        public void Bits(string[] rows, int x, int y, Dictionary<char, Color32> map)
        {
            for (int j = 0; j < rows.Length; j++)
                for (int i = 0; i < rows[j].Length; i++)
                {
                    Color32 c;
                    if (map.TryGetValue(rows[j][i], out c)) Put(x + i, y + j, c);
                }
        }

        /// <summary>A readable texture with its own colours (alpha under half skipped). map may change or drop pixels.</summary>
        public void Blit(Sprite32 s, int x, int y, System.Func<Color32, int, int, Color32> map = null)
        {
            if (s == null) return;
            for (int j = 0; j < s.h; j++)
                for (int i = 0; i < s.w; i++)
                {
                    Color32 c = s.At(i, j);
                    if (c.a < 128) continue;
                    if (map != null) c = map(c, i, j);
                    Put(x + i, y + j, c);
                }
        }

        // ------------------------------------------------------------------------------------------ 3x5 letters

        static readonly Dictionary<char, string> T5 = new Dictionary<char, string>
        {
            {'0',"111101101101111"},{'1',"010110010010111"},{'2',"111001111100111"},{'3',"111001011001111"},{'4',"101101111001001"},
            {'5',"111100111001111"},{'6',"111100111101111"},{'7',"111001010010010"},{'8',"111101111101111"},{'9',"111101111001111"},
            {'x',"000101010101000"},{'A',"010101111101101"},{'S',"011100010001110"},{'D',"110101101101110"},{'F',"111100110100100"},
            {'E',"111100110100111"},{'B',"110101110101110"},{'N',"101111111111101"},{'I',"111010010010111"},{'P',"110101110100100"},
            {'T',"111010010010010"},{'H',"101101111101101"},{'M',"101111111101101"},{'R',"110101110101101"},{'%',"101001010100101"},
            {'/',"001001010100100"},{'-',"000000111000000"},{'+',"000010111010000"},{':',"000010000010000"},{'C',"011100100100011"},
            {'Z',"111001010100111"},{'Q',"010101101110011"},{'W',"101101111111101"},{'V',"101101101101010"},
            // 2026-12-25: the rest of the alphabet, arrows and a few signs, for key and gamepad names
            {'G',"011100101101011"},{'J',"001001001101010"},{'K',"101101110101101"},{'L',"100100100100111"},
            {'O',"010101101101010"},{'U',"101101101101111"},{'Y',"101101010010010"},{'X',"101101010101101"},
            {'Ñ',"111000110101101"},{'Ç',"011100100011010"},{'↑',"010111010010010"},{'↓',"010010010111010"},
            {'←',"001011111011001"},{'→',"100110111110100"},{',',"000000000010100"},{'.',"000000000000010"},
            {'<',"001010100010001"},{'>',"100010001010100"},{'\'',"010010000000000"},{'º',"111101111000000"},
            {'´',"001010000000000"},{'`',"100010000000000"},{'¡',"010000010010010"},{'?',"111001011000010"}
        };

        public static int TinyW(string s) { return s.Length * 4 - 1; }

        public int Tiny(string s, int x, int y, Color32 c, Color32 ol)
        {
            int cx = x;
            for (int k = 0; k < s.Length; k++)
            {
                string g;
                if (!T5.TryGetValue(s[k], out g)) { cx += 2; continue; }
                if (ol.a != 0)
                    for (int j = -1; j < 6; j++)
                        for (int i = -1; i < 4; i++)
                        {
                            if (On(g, i, j)) continue;
                            if (On(g, i + 1, j) || On(g, i - 1, j) || On(g, i, j + 1) || On(g, i, j - 1)) Put(cx + i, y + j, ol);
                        }
                for (int j = 0; j < 5; j++) for (int i = 0; i < 3; i++) if (g[j * 3 + i] == '1') Put(cx + i, y + j, c);
                cx += 4;
            }
            return cx - x - 1;
        }

        static bool On(string g, int i, int j) { return i >= 0 && i < 3 && j >= 0 && j < 5 && g[j * 3 + i] == '1'; }
    }

    /// <summary>The pixels of a readable texture, top row first.</summary>
    public sealed class Sprite32
    {
        public readonly int w, h;
        readonly Color32[] _px;   // bottom row first, as Unity stores them

        public Sprite32(Texture2D t)
        {
            w = t.width; h = t.height;
            _px = t.GetPixels32();
        }

        /// <summary>From pixels already in memory, bottom row first.</summary>
        public Sprite32(Color32[] px, int width, int height) { _px = px; w = width; h = height; }

        public Color32 At(int x, int y) { return _px[(h - 1 - y) * w + x]; }
    }

    /// <summary>The game's own pixel font (tools/menu/pixfont.py, Resources/Menu/menu_font), with an outline option.</summary>
    public sealed class HudFont
    {
        [System.Serializable]
        class Meta { public int height = 11; public int spacing = 1; public int space = 3; public string chars = ""; public int[] x; public int[] w; }

        readonly Color32[] _atlas;
        readonly int _aw, _ah, _spacing, _space;
        readonly Dictionary<char, Vector2Int> _g = new Dictionary<char, Vector2Int>();

        public HudFont(Texture2D atlas, TextAsset json)
        {
            if (atlas == null) return;
            _atlas = atlas.GetPixels32();
            _aw = atlas.width; _ah = atlas.height;
            var m = json != null ? JsonUtility.FromJson<Meta>(json.text) : new Meta();
            _spacing = m.spacing; _space = m.space;
            for (int i = 0; m.x != null && i < m.chars.Length && i < m.x.Length; i++) _g[m.chars[i]] = new Vector2Int(m.x[i], m.w[i]);
        }

        bool Ink(Vector2Int g, int i, int j)
        {
            if (i < 0 || i >= g.y || j < 0 || j >= _ah) return false;
            return _atlas[(_ah - 1 - j) * _aw + g.x + i].a > 127;
        }

        public int Measure(string s)
        {
            int w = 0;
            for (int i = 0; i < s.Length; i++) { Vector2Int g; w += (_g.TryGetValue(s[i], out g) ? g.y : _space) + _spacing; }
            return Mathf.Max(0, w - _spacing);
        }

        /// <summary>y is the top of the capitals (the two accent rows sit above it). Returns the width drawn.</summary>
        public int Draw(HudCanvas c, string s, int x, int y, Color32 color, Color32 outline)
        {
            if (_atlas == null || string.IsNullOrEmpty(s)) return 0;
            int cx = x, top = y - 2;
            for (int k = 0; k < s.Length; k++)
            {
                Vector2Int g;
                if (!_g.TryGetValue(s[k], out g)) { cx += _space + _spacing; continue; }
                if (outline.a != 0)
                    for (int j = -1; j <= _ah; j++)
                        for (int i = -1; i <= g.y; i++)
                        {
                            if (Ink(g, i, j)) continue;
                            if (Ink(g, i + 1, j) || Ink(g, i - 1, j) || Ink(g, i, j + 1) || Ink(g, i, j - 1)) c.Put(cx + i, top + j, outline);
                        }
                for (int j = 0; j < _ah; j++) for (int i = 0; i < g.y; i++) if (Ink(g, i, j)) c.Put(cx + i, top + j, color);
                cx += g.y + _spacing;
            }
            return cx - x - _spacing;
        }

        /// <summary>Cuts a string to fit a width, adding "..." when it had to cut.</summary>
        public string Fit(string s, int width)
        {
            if (string.IsNullOrEmpty(s) || Measure(s) <= width) return s;
            while (s.Length > 1 && Measure(s + "...") > width) s = s.Substring(0, s.Length - 1);
            return s.TrimEnd() + "...";
        }

        /// <summary>Splits text into lines that fit a width (at most maxLines; the last one is cut with "...").</summary>
        public List<string> Wrap(string s, int width, int maxLines)
        {
            var lines = new List<string>();
            if (string.IsNullOrEmpty(s)) return lines;
            var words = s.Replace('\n', ' ').Split(' ');
            string cur = string.Empty;
            for (int i = 0; i < words.Length; i++)
            {
                string tryLine = cur.Length == 0 ? words[i] : cur + " " + words[i];
                if (Measure(tryLine) <= width) { cur = tryLine; continue; }
                if (cur.Length > 0) lines.Add(cur);
                cur = words[i];
                if (lines.Count == maxLines) break;
            }
            if (lines.Count < maxLines && cur.Length > 0) lines.Add(cur);
            if (lines.Count > maxLines) lines.RemoveRange(maxLines, lines.Count - maxLines);
            if (lines.Count == maxLines && string.Join(" ", lines.ToArray()).Length < s.Trim().Length)
                lines[maxLines - 1] = Fit(lines[maxLines - 1] + " ...", width);
            return lines;
        }
    }
}
