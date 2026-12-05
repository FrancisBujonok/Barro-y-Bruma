using System.Collections.Generic;
using UnityEngine;

namespace BrumaPx.Menu
{
    /// <summary>
    /// The game's own pixel font for menus (tools/menu/pixfont.py): an atlas of white glyphs 11 px tall (2 rows for
    /// accents, 7 for capitals, 2 for descenders) and their x and width. Drawn into a PixelCanvas.
    /// </summary>
    public sealed class PixelFont
    {
        [System.Serializable]
        class Meta
        {
            public int height = 11;
            public int spacing = 1;
            public int space = 3;
            public string chars = "";
            public int[] x;
            public int[] w;
        }

        readonly Color32[] _atlas;
        readonly int _aw, _ah;
        readonly Dictionary<char, Vector2Int> _glyphs = new Dictionary<char, Vector2Int>();
        readonly int _spacing, _space;

        public int Height { get { return _ah; } }

        public PixelFont(Texture2D atlas, TextAsset json)
        {
            _atlas = PixelCanvas.Pixels(atlas);
            _aw = atlas != null ? atlas.width : 0;
            _ah = atlas != null ? atlas.height : 11;
            var m = json != null ? JsonUtility.FromJson<Meta>(json.text) : new Meta();
            _spacing = m.spacing;
            _space = m.space;
            for (int i = 0; m.x != null && i < m.chars.Length && i < m.x.Length; i++) _glyphs[m.chars[i]] = new Vector2Int(m.x[i], m.w[i]);
        }

        public int Measure(string s)
        {
            int w = 0;
            for (int i = 0; i < s.Length; i++)
            {
                Vector2Int g;
                w += (_glyphs.TryGetValue(s[i], out g) ? g.y : _space) + _spacing;
            }
            return Mathf.Max(0, w - _spacing);
        }

        /// <summary>Draws text with its top-left at (x, y). shadow: a dark copy one pixel down and right.</summary>
        public void Draw(PixelCanvas c, string s, int x, int y, Color32 color, bool shadow = true)
        {
            if (_atlas == null) return;
            if (shadow) DrawRaw(c, s, x + 1, y + 1, PixelCanvas.Ink);
            DrawRaw(c, s, x, y, color);
        }

        void DrawRaw(PixelCanvas c, string s, int x, int y, Color32 color)
        {
            int cx = x;
            for (int k = 0; k < s.Length; k++)
            {
                Vector2Int g;
                if (!_glyphs.TryGetValue(s[k], out g)) { cx += _space + _spacing; continue; }
                for (int j = 0; j < _ah; j++)
                {
                    int row = (_ah - 1 - j) * _aw;
                    for (int i = 0; i < g.y; i++)
                        if (_atlas[row + g.x + i].a > 127) c.Set(cx + i, y + j, color);
                }
                cx += g.y + _spacing;
            }
        }
    }
}
