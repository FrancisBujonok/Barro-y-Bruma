using UnityEngine;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// The open book the notebook (N, PixelHudWindows) and the page of "Nueva partida" (OriginWindow) are drawn on: a
    /// leather cover with iron corners and a strap, and two sheets of paper with grain. 480 x 270 canvas.
    /// </summary>
    public static class HudBook
    {
        public const int X = 18, Y = 10, W = 444, H = 240;
        /// <summary>The two sheets: left edge of each, top, width and height.</summary>
        public const int PageY = Y + 20, PageH = H - 28, PageW = (W - 34) / 2, LeftX = X + 8, RightX = LeftX + PageW + 2;

        static readonly Color32[] Leather = { HudCanvas.k0, HudCanvas.k4, HudCanvas.k1 };

        public static void Draw(HudCanvas c)
        {
            c.Panel(X, Y + 12, W, H - 12, HudCanvas.k1, Leather);
            IronCorners(c, X, Y + 12, W, H - 12, 6);
            c.Rect(X + W - 14, Y + 12, 6, H - 12, HudCanvas.k2);
            c.VL(X + W - 14, Y + 12, H - 12, HudCanvas.k0);
            c.VL(X + W - 9, Y + 12, H - 12, HudCanvas.k0);

            Paper(c, LeftX, PageY, PageW, PageH, true);
            Paper(c, RightX, PageY, PageW, PageH, false);
            c.VL(LeftX + PageW, PageY, PageH, HudCanvas.k3);
            c.VL(LeftX + PageW + 1, PageY, PageH, HudCanvas.k4);
            // page edges peeking under the paper, at the bottom
            c.HL(LeftX + 2, PageY + PageH, PageW * 2 - 2, HudCanvas.p0);
            c.HL(LeftX + 4, PageY + PageH + 1, PageW * 2 - 6, HudCanvas.k4);
        }

        /// <summary>A sheet: paper with grain, a little darker towards the binding.</summary>
        public static void Paper(HudCanvas c, int x, int y, int w, int h, bool bindingOnRight)
        {
            c.Rect(x, y, w, h, HudCanvas.p1);
            for (int j = 0; j < h; j++)
                for (int i = 0; i < w; i++)
                {
                    int hv = PixelHud.Hash2(x + i, y + j) % 97;
                    if (hv == 0) c.Put(x + i, y + j, HudCanvas.p0);
                    else if (hv == 1) c.Put(x + i, y + j, HudCanvas.k5);
                }
            Binding(c, x, y, w, h, bindingOnRight);
        }

        /// <summary>The shade of a sheet where it meets the binding. A picture that fills the sheet asks for it again.</summary>
        public static void Binding(HudCanvas c, int x, int y, int w, int h, bool onRight)
        {
            c.Dith(onRight ? x + w - 6 : x, y, 6, h, HudCanvas.p0, 7);
            c.Dith(onRight ? x + w - 2 : x, y, 2, h, HudCanvas.k4, 9);
        }

        public static void IronCorners(HudCanvas cv, int x, int y, int w, int h, int len)
        {
            int[,] c = { { x, y, 1, 1 }, { x + w - 1, y, -1, 1 }, { x, y + h - 1, 1, -1 }, { x + w - 1, y + h - 1, -1, -1 } };
            for (int n = 0; n < 4; n++)
            {
                int a = c[n, 0], b = c[n, 1], dx = c[n, 2], dy = c[n, 3];
                for (int k = 1; k < len; k++) { cv.Put(a + dx * k, b + dy, HudCanvas.g7); cv.Put(a + dx, b + dy * k, HudCanvas.g7); }
                cv.Put(a + dx * 2, b + dy * 2, HudCanvas.g9);
            }
        }

        /// <summary>The wavering ink line under a title.</summary>
        public static void Underline(HudCanvas c, int x, int y, int w)
        {
            for (int i = 0; i < w; i++) c.Put(x + i, y + ((i / 4) % 3 == 1 ? 1 : 0), HudCanvas.k2);
        }
    }
}
