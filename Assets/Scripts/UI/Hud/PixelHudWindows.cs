using System.Collections.Generic;
using BrumaPx.Data;
using BrumaPx.Player;
using BrumaPx.World;
using UnityEngine;
using UnityEngine.InputSystem;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// The windows that were still on the old uGUI look, drawn in pixels like the rest of the HUD (2026-12-24,
    /// claude/hud-mockups.md "Pendiente"):
    /// - the notebook (N): an open book in a leather cover, bookmarks for its pages (the skill branches, the diary,
    ///   the boy's map), paper with grain and ink, like the trade page;
    /// - the clothing window (P): leather and iron, the weapon, the shield and the four slots with the icon of what is
    ///   worn and, on the right, the piece being looked at;
    /// - the pause menu (Esc): the game dimmed and a leather panel with the entries.
    /// NotebookView, EquipPanel and PauseMenu keep the state and the keys; this only draws (and the mouse of the
    /// pause menu).
    /// </summary>
    public sealed partial class PixelHud
    {
        NotebookView _notebook;
        EquipPanel _equipPanel;
        PauseMenu _pause;
        Color32[] _mapPx;
        int _mapW, _mapH;
        readonly List<RectInt> _pauseRows = new List<RectInt>();
        readonly List<RectInt> _pauseBars = new List<RectInt>();

        void FindWindows()
        {
            _notebook = FindFirstObjectByType<NotebookView>(FindObjectsInactive.Include);
            _equipPanel = FindFirstObjectByType<EquipPanel>(FindObjectsInactive.Include);
            _pause = FindFirstObjectByType<PauseMenu>();
            if (_pause == null) _pause = gameObject.AddComponent<PauseMenu>();
        }

        bool PauseOpen { get { return _pause != null && _pause.IsOpen; } }
        bool NotebookOpen { get { return _notebook != null && _notebook.IsOpen; } }
        bool EquipOpen { get { return _equipPanel != null && _equipPanel.IsOpen; } }

        // ------------------------------------------------------------------------------------------ helpers

        void Line(int x0, int y0, int x1, int y1, Color32 c, int dash)
        {
            int dx = Mathf.Abs(x1 - x0), sx = x0 < x1 ? 1 : -1, dy = -Mathf.Abs(y1 - y0), sy = y0 < y1 ? 1 : -1, err = dx + dy, n = 0;
            while (true)
            {
                if (dash <= 0 || (n / dash) % 2 == 0) _c.Put(x0, y0, c);
                n++;
                if (x0 == x1 && y0 == y1) break;
                int e2 = 2 * err;
                if (e2 >= dy) { err += dy; x0 += sx; }
                if (e2 <= dx) { err += dx; y0 += sy; }
            }
        }

        // a sheet of the notebook: paper with grain, a little darker towards the binding
        void Paper(int x, int y, int w, int h, bool bindingOnRight)
        {
            _c.Rect(x, y, w, h, HudCanvas.p1);
            for (int j = 0; j < h; j++)
                for (int i = 0; i < w; i++)
                {
                    int hv = Hash2(x + i, y + j) % 97;
                    if (hv == 0) _c.Put(x + i, y + j, HudCanvas.p0);
                    else if (hv == 1) _c.Put(x + i, y + j, HudCanvas.k5);
                }
            int gx = bindingOnRight ? x + w - 6 : x;
            _c.Dith(gx, y, 6, h, HudCanvas.p0, 7);
            _c.Dith(bindingOnRight ? x + w - 2 : x, y, 2, h, HudCanvas.k4, 9);
        }

        int Para(string text, int x, int y, int w, int maxLines, Color32 c)
        {
            if (string.IsNullOrEmpty(text)) return y;
            foreach (var line in _f.Wrap(text, w, maxLines)) { Text(line, x, y, c, HudCanvas.None); y += 11; }
            return y;
        }

        // (2026-12-24) text straight on the dithered backdrop blurred into it: a dark plate behind it
        void Plate(int x, int y, int w) { _c.Rect(x - 4, y - 3, w + 8, 13, HudCanvas.k0); }

        void Footer(string keys, string right)
        {
            Plate(22, 254, _f.Measure(keys));
            Text(keys, 22, 254, HudCanvas.g8, HudCanvas.k0);
            if (string.IsNullOrEmpty(right)) return;
            int rw = _f.Measure(right);
            Plate(458 - rw, 254, rw);
            TextR(right, 458, 254, HudCanvas.g8, HudCanvas.k0);
        }

        // ------------------------------------------------------------------------------------------ the notebook

        const int BkX = 18, BkY = 10, BkW = 444, BkH = 240;

        void DrawNotebook(float t)
        {
            var nb = _notebook;
            _c.Dith(0, 0, HudCanvas.W, HudCanvas.H, HudCanvas.k0, 11);
            // the cover: dark leather with iron corners, a strap down the right side
            _c.Panel(BkX, BkY + 12, BkW, BkH - 12, HudCanvas.k1, Leather);
            IronCorners(BkX, BkY + 12, BkW, BkH - 12, 6);
            _c.Rect(BkX + BkW - 14, BkY + 12, 6, BkH - 12, HudCanvas.k2);
            _c.VL(BkX + BkW - 14, BkY + 12, BkH - 12, HudCanvas.k0);
            _c.VL(BkX + BkW - 9, BkY + 12, BkH - 12, HudCanvas.k0);

            // the two pages
            int py = BkY + 20, ph = BkH - 28, pw = (BkW - 34) / 2;
            int lx = BkX + 8, rx = lx + pw + 2;
            Paper(lx, py, pw, ph, true);
            Paper(rx, py, pw, ph, false);
            _c.VL(lx + pw, py, ph, HudCanvas.k3);
            _c.VL(lx + pw + 1, py, ph, HudCanvas.k4);
            // page edges peeking under the paper, at the bottom
            _c.HL(lx + 2, py + ph, pw * 2 - 2, HudCanvas.p0);
            _c.HL(lx + 4, py + ph + 1, pw * 2 - 6, HudCanvas.k4);

            // bookmarks: one per page, along the top; the open one joins its page
            int tx = BkX + 14;
            for (int i = 0; i < nb.PageCount; i++)
            {
                string name = nb.PageTitle(i);
                int tw = _f.Measure(name) + 12;
                bool on = i == nb.Page;
                int ty = on ? BkY + 2 : BkY + 5;
                _c.Panel(tx, ty, tw, py - ty + 1, on ? HudCanvas.p1 : HudCanvas.k3, new[] { HudCanvas.k0, on ? HudCanvas.p0 : HudCanvas.k4, on ? HudCanvas.p0 : HudCanvas.k2 });
                if (on) _c.HL(tx + 1, py, tw - 2, HudCanvas.p1);
                Text(name, tx + 6, ty + 3, on ? HudCanvas.k1 : HudCanvas.p0, HudCanvas.None);
                bool news = name == "Diario" ? Journal.Unread > 0 : name == "Quién soy" && HeroGrowth.Points > 0;
                if (news && !on) _c.Rect(tx + tw - 5, ty + 2, 3, 3, HudCanvas.rv);      // something new, or points to spend
                tx += tw + 3;
            }
            string day = "Día " + ChapterState.Day;
            Plate(BkX + BkW - 20 - _f.Measure(day), BkY + 5, _f.Measure(day));
            TextR(day, BkX + BkW - 20, BkY + 5, HudCanvas.p0, HudCanvas.k0);

            int cx0 = lx + 10, cw = pw - 22;
            int cx1 = rx + 12;
            if (nb.PageIsDiary) DrawDiary(cx0, cx1, py + 8, cw, ph - 14);
            else if (nb.PageIsSelf) DrawSelfPage(cx0, cx1, py, cw, ph);
            else if (nb.PageIsMap) DrawMapPage(lx, rx, py, pw, ph, cx1, cw);
            else DrawBranch(lx, rx, py, pw, ph, cx1, cw);
        }

        void DrawBranch(int lx, int rx, int py, int pw, int ph, int cx1, int cw)
        {
            var nb = _notebook;
            string title = nb.PageTitle(nb.Page);
            int tw0 = Text(title, lx + 12, py + 6, HudCanvas.k1, HudCanvas.None);
            for (int i = 0; i < tw0 + 4; i++) _c.Put(lx + 10 + i, py + 18 + ((i / 4) % 3 == 1 ? 1 : 0), HudCanvas.k2);
            // where the notes sit (positions 0..1 of the branch asset, y up)
            int ax = lx + 18, ay = py + 28, aw = pw - 40, ah = ph - 44;
            var spots = new Vector2Int[nb.NodeCount];
            var index = new Dictionary<string, int>();
            for (int i = 0; i < nb.NodeCount; i++)
            {
                var n = nb.NodeAt(i);
                spots[i] = new Vector2Int(ax + Mathf.RoundToInt(n.position.x * aw), ay + Mathf.RoundToInt((1f - n.position.y) * ah));
                index[n.id] = i;
            }
            // threads first, so the notes sit on them
            for (int i = 0; i < nb.NodeCount; i++)
            {
                var req = nb.NodeAt(i).requires;
                if (req == null) continue;
                foreach (var r in req)
                {
                    int j;
                    if (!index.TryGetValue(r, out j)) continue;
                    bool learned = nb.NodeStateAt(j) == 0;
                    Line(spots[j].x, spots[j].y, spots[i].x, spots[i].y, learned ? HudCanvas.r1 : HudCanvas.k4, learned ? 0 : 2);
                }
            }
            for (int i = 0; i < nb.NodeCount; i++)
            {
                var n = nb.NodeAt(i);
                int st = nb.NodeStateAt(i);
                bool sel = i == nb.SelectedNode;
                int x = spots[i].x - 8, y = spots[i].y - 8;
                // a note pinned to the page: learned ones are sealed in red wax, locked ones faded
                if (st == 2) { _c.Dith(x, y, 16, 16, HudCanvas.k4, 6); _c.Frame(x, y, 16, 16, HudCanvas.k4, HudCanvas.p0, HudCanvas.k4); }
                else _c.Panel(x, y, 16, 16, st == 0 ? HudCanvas.r1 : HudCanvas.p0, new[] { HudCanvas.k1, st == 0 ? HudCanvas.r2 : HudCanvas.p1, HudCanvas.k3 });
                string mark = string.IsNullOrEmpty(n.title) || n.title == "???" ? "?" : n.title.Substring(0, 1).ToUpperInvariant();
                TextC(mark, x + 8, y + 3, st == 0 ? HudCanvas.p1 : st == 1 ? HudCanvas.k1 : HudCanvas.k4, HudCanvas.None);
                _c.Put(x + 7, y - 1, HudCanvas.k2); _c.Put(x + 8, y - 1, HudCanvas.k2);           // the pin
                if (sel)
                {
                    float blink = Mathf.Repeat(Time.unscaledTime, 1f);
                    var c = blink < 0.6f ? HudCanvas.rv : HudCanvas.r1;
                    _c.Frame(x - 2, y - 2, 20, 20, c, c, c);
                }
            }
            if (nb.NodeCount == 0) Para("Esta rama está vacía.", lx + 14, py + 30, pw - 28, 2, HudCanvas.k4);

            // the right page: the chosen note
            int y0 = py + 6;
            string summary = nb.BranchSummary;
            if (!string.IsNullOrEmpty(summary)) { y0 = Para(summary, cx1, y0, cw, 3, HudCanvas.k3); y0 += 6; }
            var selNode = nb.NodeAt(nb.SelectedNode);
            if (selNode != null)
            {
                int st = nb.NodeStateAt(nb.SelectedNode);
                Text(selNode.title, cx1, y0, HudCanvas.k1, HudCanvas.None);
                y0 += 13;
                string status = st == 0 ? "Aprendida" : st == 1 ? "Cuesta " + selNode.cost + (nb.Points >= selNode.cost ? "" : " (faltan puntos)") : "Bloqueada: antes hay que aprender otras notas";
                y0 = Para(status, cx1, y0, cw, 2, st == 2 ? HudCanvas.k4 : HudCanvas.r1);
                y0 += 4;
                y0 = Para(string.IsNullOrEmpty(selNode.description) ? "Página en blanco por ahora." : selNode.description, cx1, y0, cw, 8, HudCanvas.k2);
            }
            // points and where they can be spent, at the foot of the page
            int fy = py + ph - 30;
            for (int i = 0; i < cw; i += 2) _c.Put(cx1 + i, fy - 3, HudCanvas.p0);
            Text("Puntos: " + nb.Points, cx1, fy, HudCanvas.k1, HudCanvas.None);
            string refuge = nb.RefugeName;
            Para(refuge != null ? "En " + refuge + ": E aprende la nota" : "Se gastan descansando en un refugio", cx1, fy + 12, cw, 1, HudCanvas.k3);
            Footer(InputBindings.NavLabel + ": elegir nota   " + PageKeys() + ": página   " + CloseKeys(GameAction.Notebook), null);
        }

        void DrawDiary(int x0, int x1, int y0, int w, int h)
        {
            var nb = _notebook;
            var list = Journal.Entries;
            int lines = h / 11;
            if (list.Count == 0) { Para("Todavía no anoté nada. Lo que vaya descubriendo se anota solo.", x0, y0, w, 3, HudCanvas.k3); Footer(PageKeys() + ": página   " + CloseKeys(GameAction.Notebook), null); return; }
            int page = 0, row = 0;
            bool more = false;
            for (int i = list.Count - 1 - nb.DiaryScroll; i >= 0; i--)
            {
                var e = list[i];
                var body = _f.Wrap(e.text, w, 30);
                int need = 1 + body.Count;
                if (row + Mathf.Min(need, 3) > lines) { page++; row = 0; }      // a heading never sits alone at the foot
                if (page > 1) { more = true; break; }
                int x = page == 0 ? x0 : x1;
                Text("Día " + e.day + " · " + e.title, x, y0 + row * 11, HudCanvas.r1, HudCanvas.None);
                row++;
                foreach (var l in body)
                {
                    if (row >= lines) { page++; row = 0; if (page > 1) { more = true; break; } x = x1; }
                    Text(l, x, y0 + row * 11, HudCanvas.k1, HudCanvas.None);
                    row++;
                }
                if (more) break;
                row++;
            }
            // arrows in the margin when there is more above or below
            if (nb.DiaryScroll > 0) { int ax = x1 + w + 2, ay = y0; _c.Put(ax + 2, ay, HudCanvas.k2); _c.HL(ax + 1, ay + 1, 3, HudCanvas.k2); _c.HL(ax, ay + 2, 5, HudCanvas.k2); }
            if (more || nb.DiaryScroll < list.Count - 1)
            {
                int ax = x1 + w + 2, ay = y0 + h - 6;
                _c.HL(ax, ay, 5, HudCanvas.k2); _c.HL(ax + 1, ay + 1, 3, HudCanvas.k2); _c.Put(ax + 2, ay + 2, HudCanvas.k2);
            }
            Footer(InputBindings.NavLabel + ": leer   " + PageKeys() + ": página   " + CloseKeys(GameAction.Notebook), list.Count + (list.Count == 1 ? " nota" : " notas"));
        }

        // The page about himself (2026-12-25): on the left who he was and why he came, with the notes that have not
        // come yet scratched out; on the right his level, the six stats and his skill.
        void DrawSelfPage(int x0, int x1, int py, int w, int ph)
        {
            var nb = _notebook;
            var bg = HeroOrigin.Current;
            int y = py + 8;
            int tw = Text(bg != null ? bg.DisplayName : "Un viajero", x0, y, HudCanvas.k1, HudCanvas.None);
            for (int i = 0; i < tw + 4; i++) _c.Put(x0 - 2 + i, y + 12 + ((i / 4) % 3 == 1 ? 1 : 0), HudCanvas.k2);
            y += 20;
            var notes = bg != null ? bg.Notes : null;
            if (notes == null || notes.Length == 0) Para("Viajaba en el carruaje a Cenizal. Del resto no anoté nada.", x0, y, w, 4, HudCanvas.k3);
            else
                for (int n = 0; n < notes.Length; n++)
                {
                    if (NotebookView.OriginNoteKnown(n)) y = Para(notes[n], x0, y, w, 6, HudCanvas.k1) + 7;
                    else
                    {
                        // something written and scratched out: it is there, and he is not ready to read it
                        for (int l = 0; l < 2; l++)
                        {
                            int len = l == 0 ? w - 14 : w / 2 - 6;
                            for (int i = 0; i < len; i++)
                            {
                                int h = Hash2(n * 97 + i / 3, l * 31 + 7) % 5;
                                _c.Put(x0 + i, y + 4 + (h - 2) / 2, HudCanvas.k4);
                                if (h > 1) _c.Put(x0 + i, y + 5 - (i / 5) % 2, HudCanvas.k3);
                            }
                            y += 10;
                        }
                        y += 5;
                    }
                }

            // the right page: level and how far to the next one
            y = py + 8;
            Text("Nivel " + HeroGrowth.Level, x1, y, HudCanvas.k1, HudCanvas.None);
            const int BarW = 90;
            int bx = x1 + w - BarW, full = Mathf.RoundToInt(HeroGrowth.Progress01 * (BarW - 2));
            _c.Rect(bx, y + 1, BarW, 6, HudCanvas.k2);
            _c.Rect(bx + 1, y + 2, BarW - 2, 4, HudCanvas.p0);
            _c.Rect(bx + 1, y + 2, full, 4, HudCanvas.r1);
            if (full > 0) _c.HL(bx + 1, y + 2, full, HudCanvas.r2);
            y += 13;
            int pts = HeroGrowth.Points, wait = HeroGrowth.Pending;
            var stat = nb.SelectedStat;
            bool can = HeroGrowth.CanRaise(stat);
            string say;
            Color32 ink = HudCanvas.r1;
            if (nb.Raising && can) say = "¿" + HeroStatInfo.Label(stat) + " a " + (HeroOrigin.Stat(stat) + 1) + "? " + InputBindings.AcceptLabel + " otra vez: sí";
            else if (pts > 0) say = pts == 1 ? "Un punto para repartir" : pts + " puntos para repartir";
            else if (wait > 0) say = wait == 1 ? "Un nivel espera a que duermas" : wait + " niveles esperan a que duermas";
            else { say = "Lo vivido se asienta al dormir."; ink = HudCanvas.k4; }
            Para(say, x1, y, w, 1, ink);
            y += 15;

            for (int i = 0; i < HeroStatInfo.Count; i++)
            {
                var s = (HeroStat)i;
                int v = HeroOrigin.Stat(s), b = HeroOrigin.BaseStat(s);
                bool sel = s == stat;
                if (sel)
                {
                    _c.Rect(x1 - 4, y - 2, w + 6, 12, HudCanvas.p0);
                    _c.Put(x1 - 8, y + 2, HudCanvas.k1); _c.VL(x1 - 8, y + 1, 5, HudCanvas.k1); _c.VL(x1 - 7, y + 2, 3, HudCanvas.k1); _c.Put(x1 - 6, y + 3, HudCanvas.k1);
                }
                Text(HeroStatInfo.Label(s), x1, y, sel ? HudCanvas.k0 : HudCanvas.k2, HudCanvas.None);
                for (int k = 1; k <= HeroGrowth.StatMax; k++)
                {
                    int px = x1 + w - 12 - (HeroGrowth.StatMax - k + 1) * 11;
                    bool next = sel && can && k == v + 1;
                    if (k <= v) { _c.Rect(px, y, 8, 7, HudCanvas.k0); _c.Rect(px + 1, y + 1, 6, 5, k <= b ? HudCanvas.k3 : HudCanvas.r2); }
                    else
                    {
                        // empty; the next one blinks when there is a point for it
                        var rim = next && Mathf.Repeat(Time.unscaledTime, 1f) < 0.6f ? HudCanvas.rv : sel ? HudCanvas.k4 : HudCanvas.p0;
                        _c.HL(px, y, 8, rim); _c.HL(px, y + 6, 8, rim); _c.VL(px, y, 7, rim); _c.VL(px + 7, y, 7, rim);
                    }
                }
                TextR(v.ToString(), x1 + w, y, sel ? HudCanvas.k0 : HudCanvas.k2, HudCanvas.None);
                y += 12;
            }
            y += 3;
            Para(HeroStatInfo.Effect(stat, HeroOrigin.Stat(stat)), x1, y, w, 3, HudCanvas.k3);
            y += 36;
            for (int i = 0; i < w; i += 2) _c.Put(x1 + i, y - 1, HudCanvas.p0);
            y += 4;
            if (bg != null && !string.IsNullOrEmpty(bg.SkillName))
            {
                Text(bg.SkillName, x1, y, HudCanvas.r1, HudCanvas.None);
                Para(bg.SkillText, x1, y + 12, w, 4, HudCanvas.k2);
            }
            else Para("Sin un oficio del que contar nada.", x1, y, w, 2, HudCanvas.k4);
            Footer(InputBindings.NavLabel + ": elegir   " + (can ? InputBindings.AcceptLabel + ": subir   " : "") + PageKeys() + ": página   " + CloseKeys(GameAction.Notebook), null);
        }

        void DrawMapPage(int lx, int rx, int py, int pw, int ph, int cx1, int cw)
        {
            var tex = SurvivorMap.Texture;
            if (tex != null && (_mapPx == null || _mapW != tex.width || _mapH != tex.height))
            {
                try { _mapPx = tex.GetPixels32(); _mapW = tex.width; _mapH = tex.height; }
                catch (UnityException) { _mapPx = null; }
            }
            if (_mapPx != null)
            {
                // the parchment at one texel per pixel, framed, in the middle of the left page
                int mx = lx + (pw - _mapW) / 2, my = py + (ph - _mapH) / 2;
                _c.Frame(mx - 2, my - 2, _mapW + 4, _mapH + 4, HudCanvas.k2, HudCanvas.k4, HudCanvas.k3);
                for (int j = 0; j < _mapH; j++)
                    for (int i = 0; i < _mapW; i++)
                    {
                        var p = _mapPx[(_mapH - 1 - j) * _mapW + i];
                        if (p.a > 8) _c.Put(mx + i, my + j, p);
                    }
                // (2026-12-24) labels stay inside the parchment and never cover a mark or another label:
                // right of the mark, else left, else under it, else over it
                var used = new List<RectInt>();
                var pts = new List<Vector2Int>();
                foreach (var m in SurvivorMap.Marks)
                {
                    int x = mx + Mathf.RoundToInt(m.uv.x * _mapW), y = my + Mathf.RoundToInt((1f - m.uv.y) * _mapH);
                    pts.Add(new Vector2Int(x, y));
                    used.Add(new RectInt(x - 3, y - 3, 7, 7));
                }
                for (int n = 0; n < SurvivorMap.Marks.Count; n++)
                {
                    var m = SurvivorMap.Marks[n];
                    int x = pts[n].x, y = pts[n].y;
                    if (m.cross)
                        for (int k = -2; k <= 2; k++) { _c.Put(x + k, y + k, HudCanvas.r1); _c.Put(x + k, y - k, HudCanvas.r1); _c.Put(x + k + 1, y + k, HudCanvas.r1); _c.Put(x + k + 1, y - k, HudCanvas.r1); }
                    else { _c.Rect(x - 1, y - 1, 3, 3, HudCanvas.k1); }
                    string label = m.label;
                    int lw = _f.Measure(label);
                    var tries = new[] { new Vector2Int(x + 5, y - 5), new Vector2Int(x - 5 - lw, y - 5), new Vector2Int(x - lw / 2, y + 5), new Vector2Int(x - lw / 2, y - 15) };
                    Vector2Int at = tries[0];
                    for (int k = 0; k < tries.Length; k++)
                    {
                        var c = tries[k];
                        c.x = Mathf.Clamp(c.x, mx + 2, Mathf.Max(mx + 2, mx + _mapW - 2 - lw));
                        var r = new RectInt(c.x - 1, c.y - 1, lw + 2, 11);
                        bool clash = false;
                        for (int u = 0; u < used.Count && !clash; u++) clash = used[u].Overlaps(r);
                        if (k == 0) at = c;
                        if (!clash) { at = c; break; }
                    }
                    used.Add(new RectInt(at.x - 1, at.y - 1, lw + 2, 11));
                    Text(label, at.x, at.y, m.cross ? HudCanvas.r1 : HudCanvas.k1, HudCanvas.p1);
                }
            }
            int y0 = py + 6;
            Text("El mapa del muchacho de la torre", cx1, y0, HudCanvas.k1, HudCanvas.None);
            y0 += 16;
            y0 = Para("Lo dibujó con carbón, de memoria: su torre arriba y el bosque hasta los árboles de los colgados.", cx1, y0, cw, 6, HudCanvas.k2);
            y0 += 6;
            y0 = Para("La cruz es donde lo atacó. Dice que esa cosa se mete en la niebla y salta cuando uno pasa, y que antes se oyen susurros.", cx1, y0, cw, 8, HudCanvas.k2);
            y0 += 6;
            Para("Norte arriba.", cx1, y0, cw, 1, HudCanvas.k4);
            Footer(PageKeys() + ": página   " + CloseKeys(GameAction.Notebook), null);
        }

        // ------------------------------------------------------------------------------------------ clothing

        const int EqRowH = 24;

        // a number of a weapon against the plain one: "Daño 75 %", green when it is for the better
        int WeaponLine(string label, float value, bool lowIsGood, int x, int xr, int y)
        {
            int pct = Mathf.RoundToInt(value * 100f);
            Text(label, x, y, HudCanvas.g8, HudCanvas.None);
            TextR(pct + "%", xr, y, pct == 100 ? HudCanvas.bo : (pct < 100) == lowIsGood ? HudCanvas.m1 : HudCanvas.alr, HudCanvas.None);
            return y + 11;
        }

        void DrawEquipWindow(float t)
        {
            var ep = _equipPanel;
            var eq = ep.Equip;
            if (eq == null) return;
            var arms = eq.Arms;
            int x = 40, y = 24, w = 400, h = 222;
            _c.Dith(0, 0, HudCanvas.W, HudCanvas.H, HudCanvas.k0, 9);
            _c.Panel(x, y, w, h, HudCanvas.k2, Leather);
            IronCorners(x, y, w, h, 6);
            for (int i = x + 4; i < x + w - 4; i += 3) { _c.Put(i, y + 3, HudCanvas.k4); _c.Put(i, y + h - 4, HudCanvas.k4); }
            Text("Prendas y armas", x + 10, y + 7, HudCanvas.bo, HudCanvas.None);
            TextR("El mundo no se detiene", x + w - 10, y + 7, HudCanvas.k5, HudCanvas.None);

            // the rows: weapon, shield and the four slots of clothes, with the icon of what he has on
            int rowY = y + 22;
            WeaponDef weapon = arms != null ? arms.Weapon : null, shield = arms != null ? arms.OwnedShield : null;
            bool shieldIdle = shield != null && arms.Shield == null;      // a two-handed weapon leaves it on his back
            for (int i = 0; i < EquipPanel.Rows; i++)
            {
                bool sel = i == ep.Row;
                int ry = rowY + i * EqRowH;
                string id = null, name = null, label, nums = null;
                if (i == EquipPanel.WeaponRow || i == EquipPanel.ShieldRow)
                {
                    WeaponDef held = i == EquipPanel.WeaponRow ? weapon : shield;
                    label = i == EquipPanel.WeaponRow ? "Arma" : "Escudo";
                    if (held != null) { id = WeaponIcon(held); name = held.DisplayName; }
                    if (i == EquipPanel.ShieldRow && shieldIdle) nums = "A LA ESPALDA";
                }
                else
                {
                    var slot = (ArmorSlot)(i - EquipPanel.FirstArmorRow);
                    var worn = eq.Worn(slot);
                    label = ArmorSlotInfo.Label(slot);
                    if (worn != null)
                    {
                        id = worn.Id;
                        name = worn.DisplayName;
                        nums = "B-" + Mathf.RoundToInt(worn.BrumaCover * 100f) + "% G-" + Mathf.RoundToInt(worn.BlowReduction * 100f) + "%";
                    }
                }
                _c.Panel(x + 8, ry, 168, EqRowH - 1, sel ? HudCanvas.k3 : HudCanvas.k1, sel ? new[] { HudCanvas.k0, HudCanvas.p0, HudCanvas.k2 } : Cell);
                Slot(x + 10, ry + 2, 19, id, 0, Iron, HudCanvas.k1, false, name != null ? Initial(name) : null);
                Text(label, x + 34, ry + 2, sel ? HudCanvas.p1 : HudCanvas.k5, HudCanvas.None);
                Text(name != null ? _f.Fit(name, 138) : "Nada", x + 34, ry + 12, name != null ? HudCanvas.bo : HudCanvas.g7, HudCanvas.None);
                if (nums != null) _c.Tiny(nums, x + 172 - HudCanvas.TinyW(nums), ry + 4, HudCanvas.g8, HudCanvas.k0);
                if (sel) { _c.Put(x + 4, ry + 10, HudCanvas.bo); _c.HL(x + 3, ry + 11, 3, HudCanvas.bo); _c.Put(x + 4, ry + 12, HudCanvas.bo); }
            }

            // the piece being looked at for the chosen row
            int px = x + 186, pw = w - 196, py = y + 22;
            _c.Panel(px, py, pw, 138, HudCanvas.k1, Cell);
            bool onWeapons = ep.OnWeapons;
            ArmorDef pick = ep.PickedArmor, current = onWeapons ? null : eq.Worn(ep.Slot);
            WeaponDef pickW = ep.PickedWeapon, currentW = ep.Row == EquipPanel.WeaponRow ? weapon : shield;
            bool nothing = onWeapons ? pickW == null : pick == null;
            bool isOn = !nothing && (onWeapons ? pickW == currentW : pick == current);
            string pickName = nothing ? (onWeapons ? "Sin escudo" : "Sin prenda") : onWeapons ? pickW.DisplayName : pick.DisplayName;
            Slot(px + 6, py + 6, 24, nothing ? null : onWeapons ? WeaponIcon(pickW) : pick.Id, 0, Leather, HudCanvas.k2, false, nothing ? "-" : Initial(pickName));
            Text(_f.Fit(pickName, pw - 70), px + 36, py + 7, HudCanvas.bo, HudCanvas.None);
            string count = (ep.Option + 1) + "/" + ep.OptionCount;
            _c.Tiny(count, px + pw - 8 - HudCanvas.TinyW(count), py + 9, HudCanvas.g8, HudCanvas.k0);
            string onText = isOn ? (onWeapons ? (ep.Row == EquipPanel.ShieldRow && shieldIdle ? "A la espalda" : "En la mano") : "Puesta") : string.Empty;
            int onX = px + 36;
            if (ep.OptionCount > 1)
            {
                // left and right arrows: there are more pieces for this row
                int ay = py + 21;
                _c.Put(px + 37, ay + 1, HudCanvas.p0); _c.VL(px + 38, ay, 3, HudCanvas.p0);
                _c.Put(px + 46, ay + 1, HudCanvas.p0); _c.VL(px + 45, ay, 3, HudCanvas.p0);
                onX = px + 52;
            }
            if (onText.Length > 0) Text(onText, onX, py + 18, HudCanvas.m1, HudCanvas.None);
            int ly = py + 34, xr = px + pw - 8;
            if (onWeapons && nothing)
                Para("Solo el arma. La guardia deja pasar más daño.", px + 6, ly, pw - 12, 3, HudCanvas.p1);
            else if (onWeapons)
            {
                if (!string.IsNullOrEmpty(pickW.Description)) ly = Para(pickW.Description, px + 6, ly, pw - 12, 4, HudCanvas.g9) + 3;
                if (pickW.Class == WeaponClass.Escudo)
                {
                    ly = WeaponLine("Daño que pasa la guardia", pickW.GuardLeak, true, px + 6, xr, ly);
                    ly = WeaponLine("Aguante al parar", pickW.StaminaCost, true, px + 6, xr, ly);
                    if (weapon != null && weapon.TwoHanded) Para("No se usa con un arma a dos manos.", px + 6, ly + 3, pw - 12, 2, HudCanvas.amb);
                }
                else
                {
                    Text(pickW.TwoHanded ? "A dos manos" : "A una mano", px + 6, ly, HudCanvas.p1, HudCanvas.None); ly += 11;
                    ly = WeaponLine("Daño", pickW.Damage, false, px + 6, xr, ly);
                    ly = WeaponLine("Aguante por golpe", pickW.StaminaCost, true, px + 6, xr, ly);
                    ly = WeaponLine("Tiempo del golpe", pickW.SwingTime, true, px + 6, xr, ly);
                    ly = WeaponLine("Alcance", pickW.Range, false, px + 6, xr, ly);
                    if (Mathf.Abs(pickW.GuardLeak - 1f) > 0.001f && ly < py + 128) WeaponLine("Daño que pasa la guardia", pickW.GuardLeak, true, px + 6, xr, ly);
                }
            }
            else if (nothing)
            {
                ly = Para("Dejar " + ArmorSlotInfo.CoverText(ep.Slot) + " al descubierto.", px + 6, ly, pw - 12, 2, HudCanvas.p1);
                Para("Sin cobertura contra la Bruma ni contra los golpes.", px + 6, ly, pw - 12, 2, HudCanvas.g8);
            }
            else
            {
                if (!string.IsNullOrEmpty(pick.Description)) ly = Para(pick.Description, px + 6, ly, pw - 12, 3, HudCanvas.g9) + 3;
                ly = Para("Cubre " + ArmorSlotInfo.CoverText(pick.Slot), px + 6, ly, pw - 12, 2, HudCanvas.p1);
                Text("Detiene la Bruma", px + 6, ly, HudCanvas.g8, HudCanvas.None); TextR(Mathf.RoundToInt(pick.BrumaCover * 100f) + "%", xr, ly, HudCanvas.bo, HudCanvas.None); ly += 11;
                Text("Absorbe golpes", px + 6, ly, HudCanvas.g8, HudCanvas.None); TextR(Mathf.RoundToInt(pick.BlowReduction * 100f) + "%", xr, ly, HudCanvas.bo, HudCanvas.None); ly += 11;
                var mods = pick.Mods;
                for (int m = 0; mods != null && m < mods.Length && ly < py + 128; m++)
                {
                    if (mods[m] == null || Mathf.Abs(mods[m].change) < 0.0001f) continue;
                    int pct = Mathf.RoundToInt(mods[m].change * 100f);
                    Text(BodyStatInfo.Label(mods[m].stat), px + 6, ly, HudCanvas.g8, HudCanvas.None);
                    TextR((pct > 0 ? "+" : "") + pct + "%", xr, ly, pct < 0 ? HudCanvas.alr : HudCanvas.m1, HudCanvas.None);
                    ly += 11;
                }
            }

            // what Enter does, and the dressing bar
            int ay2 = py + 144;
            string action, ak = InputBindings.AcceptLabel, holdS = " (" + Equipment.HoldSeconds.ToString("0.#") + " s)";
            if (onWeapons)
            {
                if (nothing) action = currentW != null ? ak + ": guardar " + currentW.DisplayName + holdS : "No llevas escudo";
                else if (!isOn) action = ak + ": empuñar" + holdS;
                else action = ep.Row == EquipPanel.ShieldRow ? ak + ": guardar" + holdS : "Es el arma que usas";
            }
            else if (nothing) action = current != null ? ak + ": quitarse " + current.DisplayName + " (" + current.UnequipSeconds.ToString("0.#") + " s)" : "Ranura vacía";
            else if (isOn) action = ak + ": quitarse (" + pick.UnequipSeconds.ToString("0.#") + " s)";
            else action = ak + ": ponerse (" + (pick.EquipSeconds + (current != null ? current.UnequipSeconds : 0f)).ToString("0.#") + " s)";
            Text(_f.Fit(action, pw), px, ay2, HudCanvas.p1, HudCanvas.None);
            _c.Panel(px, ay2 + 13, pw, 9, HudCanvas.k0, Iron);
            int fill = Mathf.RoundToInt((pw - 4) * eq.Progress01);
            if (fill > 0) { _c.Rect(px + 2, ay2 + 15, fill, 5, HudCanvas.p0); _c.HL(px + 2, ay2 + 15, fill, HudCanvas.p1); }
            string under = eq.Busy ? eq.BusyText : ep.FlashText;
            if (!string.IsNullOrEmpty(under)) Text(_f.Fit(under, pw), px, ay2 + 25, eq.Busy ? HudCanvas.bo : HudCanvas.amb, HudCanvas.None);

            // totals of the clothes, under the rows
            int ty = rowY + EquipPanel.Rows * EqRowH + 4;
            Text("Conjunto puesto", x + 10, ty, HudCanvas.p1, HudCanvas.None);
            ty += 11;
            Text("Absorbe golpes", x + 10, ty, HudCanvas.g8, HudCanvas.None); TextR(Mathf.RoundToInt(eq.BlowReduction * 100f) + "%", x + 174, ty, HudCanvas.bo, HudCanvas.None);
            int lines = 0;
            for (int s = 0; s < BodyStatInfo.Count && lines < 2; s++)
            {
                int pct = Mathf.RoundToInt((eq.StatMult((BodyStat)s) - 1f) * 100f);
                if (pct == 0) continue;
                ty += 11;
                Text(BodyStatInfo.Label((BodyStat)s), x + 10, ty, HudCanvas.g8, HudCanvas.None);
                TextR((pct > 0 ? "+" : "") + pct + "%", x + 174, ty, pct < 0 ? HudCanvas.alr : HudCanvas.m1, HudCanvas.None);
                lines++;
            }
            Footer("Arriba y abajo: ranura   Izq y der: elegir   " + InputBindings.AcceptLabel + ": ponerse o quitarse   " + CloseKeys(GameAction.Equip), null);
        }

        // ------------------------------------------------------------------------------------------ pause

        void DrawPause(float t)
        {
            var pm = _pause;
            _c.Dith(0, 0, HudCanvas.W, HudCanvas.H, HudCanvas.k0, 10);
            bool options = pm.Current == PauseMenu.Page.Options, confirm = pm.Current == PauseMenu.Page.Confirm;
            int w = options ? 236 : confirm ? 236 : 160;
            int rows = pm.Items.Count;
            int textH = confirm ? 34 : 0;
            int h = 30 + textH + rows * 16 + 8 + (options ? 5 : 0);
            int x = (HudCanvas.W - w) / 2, y = (HudCanvas.H - h) / 2 - 6;
            _c.Panel(x, y, w, h, HudCanvas.k2, Leather);
            IronCorners(x, y, w, h, 5);
            for (int i = x + 4; i < x + w - 4; i += 3) { _c.Put(i, y + 3, HudCanvas.k4); _c.Put(i, y + h - 4, HudCanvas.k4); }
            string title = options ? "Opciones" : confirm ? "¿Salir al menú?" : "Pausa";
            TextC(title, x + w / 2, y + 8, HudCanvas.bo, HudCanvas.None);
            for (int i = -14; i <= 14; i++) _c.Put(x + w / 2 + i, y + 21, HudCanvas.k4);
            int ry = y + 28;
            if (confirm)
            {
                ry = Para("La partida se guarda al descansar: lo que hiciste desde el último descanso se pierde.", x + 10, ry, w - 20, 3, HudCanvas.p1);
                ry += 4;
            }
            _pauseRows.Clear();
            _pauseBars.Clear();
            for (int i = 0; i < rows; i++)
            {
                bool sel = i == pm.Selected;
                if (options && (pm.Items[i] == "Volver" || pm.Items[i] == "Controles")) ry += pm.Items[i] == "Controles" ? 3 : 2;
                var rect = new RectInt(x + 6, ry - 2, w - 12, 15);
                _pauseRows.Add(rect);
                if (sel)
                {
                    _c.Rect(rect.x, rect.y, rect.width, rect.height, HudCanvas.k3);
                    _c.Put(x + 9, ry + 4, HudCanvas.bo); _c.HL(x + 8, ry + 5, 3, HudCanvas.bo); _c.Put(x + 9, ry + 6, HudCanvas.bo);
                }
                Color32 c = sel ? HudCanvas.bo : HudCanvas.p0;
                Text(pm.Items[i], x + 16, ry, c, HudCanvas.None);
                var bar = new RectInt(0, 0, 0, 0);
                if (pm.IsVolume(i))
                {
                    int n = Mathf.RoundToInt(pm.GetVolume(i) * 10f);
                    int bx = x + w - 76;
                    bar = new RectInt(bx, ry, 60, 10);
                    for (int k = 0; k < 10; k++)
                    {
                        Color32 col = k < n ? (sel ? HudCanvas.bo : HudCanvas.p1) : HudCanvas.k1;
                        _c.Rect(bx + k * 6 + 1, ry + 3, 4, 5, HudCanvas.k0);
                        _c.Rect(bx + k * 6, ry + 2, 4, 5, col);
                    }
                }
                else if (options && pm.Items[i] == "Pantalla completa")
                    TextR(Screen.fullScreen ? "Sí" : "No", x + w - 16, ry, c, HudCanvas.None);
                _pauseBars.Add(bar);
                ry += 16;
            }
            string nav = InputBindings.NavLabel, acc = InputBindings.AcceptLabel, bk = InputBindings.BackLabel;
            string keys = options ? nav + ": elegir y ajustar   " + acc + ": aceptar   " + bk + ": volver" : nav + ": elegir   " + acc + ": aceptar   " + bk + ": " + (confirm ? "volver" : "seguir");
            int kw = _f.Measure(keys);
            Plate(HudCanvas.W / 2 - kw / 2, y + h + 6, kw);
            TextC(keys, HudCanvas.W / 2, y + h + 6, HudCanvas.g8, HudCanvas.k0);
        }

        // the mouse over the pause menu: a row under it is chosen, a click picks it (on a volume bar, sets it)
        void PauseMouse()
        {
            if (!PauseOpen) return;
            var m = Mouse.current;
            if (m == null) return;
            Vector2Int p;
            if (!MouseOnCanvas(m.position.ReadValue(), out p)) return;
            for (int i = 0; i < _pauseRows.Count && i < _pause.Items.Count; i++)
            {
                if (!_pauseRows[i].Contains(p)) continue;
                if (m.delta.ReadValue().sqrMagnitude > 0.01f) _pause.Hover(i, true);
                var bar = i < _pauseBars.Count ? _pauseBars[i] : new RectInt();
                bool onBar = bar.width > 0 && p.x >= bar.x - 3 && p.x <= bar.x + bar.width + 3;
                if (onBar && m.leftButton.isPressed) _pause.SetVolume(i, Mathf.Clamp01((p.x - bar.x + 3) / (float)bar.width));
                else if (m.leftButton.wasPressedThisFrame && !_pause.IsVolume(i)) _pause.Pick(i);
                return;
            }
        }

        // the page keys and the close keys of a window, as the screen should name them now (2026-12-25)
        static string PageKeys()
        {
            if (InputPump.UsingPad) return "LB RB";
            return InputBindings.Label(GameAction.PagePrev) + " " + InputBindings.Label(GameAction.PageNext);
        }

        static string CloseKeys(GameAction window)
        {
            if (InputPump.UsingPad) return InputBindings.Label(window) + " o B: cerrar";
            return InputBindings.Label(window) + " o Esc: cerrar";
        }
    }
}
