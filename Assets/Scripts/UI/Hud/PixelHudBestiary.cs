using System.Collections.Generic;
using BrumaPx.Data;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// The skill pages of the notebook as an old bestiary (2026-12-30, redrawn 2026-12-31, claude/habilidades.md). On
    /// the left sheet, the plate: a painted miniature with its frame and its field, always finished. Every note owns a
    /// figure of it (the zone map says which): not learned, the figure is still bare parchment with its pen drawing,
    /// fainter when it is out of reach; once written it gets its colours, its white lines and its black outline, as the
    /// miniatures were made. A letter by each note, red when it can be written, and a hand pointing at the chosen one,
    /// like in the margins of a manuscript. On the right sheet, the text: the beast, with its painted capital, and the
    /// chosen note. The pictures come from tools/menu/bestiario.
    /// </summary>
    public sealed partial class PixelHud
    {
        sealed class BeastPlate
        {
            public Sprite32 art, sketch, zones;
        }

        static readonly Dictionary<string, BeastPlate> Plates = new Dictionary<string, BeastPlate>();
        static Sprite32 _capitals, _hand;
        static bool _ornaments;
        const int CapitalSize = 27;
        const float SpreadSpeed = 95f;       // px per second the ink takes to cover the drawing of a new note

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetBestiary() { Plates.Clear(); _capitals = _hand = null; _ornaments = false; }

        static Sprite32 Picture(string name)
        {
            var t = Resources.Load<Texture2D>("Hud/Bestiario/" + name);
            if (t == null) { Debug.LogWarning("Cuaderno: falta Resources/Hud/Bestiario/" + name + "."); return null; }
            return new Sprite32(t);
        }

        static BeastPlate PlateOf(SkillBranchDef branch)
        {
            BeastPlate p;
            if (Plates.TryGetValue(branch.Id, out p)) return p;
            p = new BeastPlate { art = Picture(branch.Id), sketch = Picture(branch.Id + "_boceto"), zones = Picture(branch.Id + "_zonas") };
            Plates[branch.Id] = p;
            return p;
        }

        void DrawBranch(int lx, int py, int pw, int ph, int cx1, int cw)
        {
            var nb = _notebook;
            var branch = nb.Branch;
            if (branch == null || nb.NodeCount == 0) { Para("Esta página está en blanco.", lx + 14, py + 12, pw - 28, 2, HudCanvas.k4); return; }
            if (!_ornaments) { _ornaments = true; _capitals = Picture("capitulares"); _hand = Picture("manecilla"); }

            DrawPlate(PlateOf(branch), lx, py);
            HudBook.Binding(_c, lx, py, pw, ph, true);
            for (int i = 0; i < nb.NodeCount; i++)
            {
                var n = nb.NodeAt(i);
                int st = nb.NodeStateAt(i);
                bool chosen = i == nb.SelectedNode;
                // on a bit of parchment left unpainted, so it reads over any field
                for (int j = -2; j < 7; j++)
                    for (int k = -2; k < 5; k++)
                        if ((j > -2 && j < 6) || (k > -2 && k < 4))
                            _c.Put(lx + n.letter.x + k, py + n.letter.y + j, chosen ? HudCanvas.bo : HudCanvas.p1);
                var ink = chosen ? HudCanvas.rv : st == 0 ? HudCanvas.k0 : st == 1 ? HudCanvas.r1 : HudCanvas.k4;
                _c.Tiny(Letter(i), lx + n.letter.x, py + n.letter.y, ink, HudCanvas.None);
            }
            DrawHand(nb.NodeAt(nb.SelectedNode), lx, py, pw, ph);
            DrawBeastText(branch, cx1, py, cw);
            DrawNote(nb.NodeAt(nb.SelectedNode), cx1, py, cw, ph);

            bool canWrite = nb.RefugeName != null && nb.NodeStateAt(nb.SelectedNode) == 1 && nb.Points >= nb.NodeAt(nb.SelectedNode).cost;
            Footer(InputBindings.NavLabel + ": elegir nota   " + (canWrite ? InputBindings.AcceptLabel + ": escribir   " : "") + PageKeys() + ": página   "
                + CloseKeys(GameAction.Notebook), null);
        }

        static string Letter(int i) { return ((char)('A' + i)).ToString(); }

        static string LetterOf(SkillBranchDef branch, SkillNode n)
        {
            for (int i = 0; i < branch.Nodes.Count; i++) if (branch.Nodes[i] == n) return Letter(i);
            return "?";
        }

        // ------------------------------------------------------------------------------------------ the plate

        // the pen drawing of a note out of reach: the same ink, a step paler (LEJOS in tools/menu/bestiario/pluma.py)
        static Color32 Faint(Color32 c)
        {
            if (Same(c, HudCanvas.k0) || Same(c, HudCanvas.k1)) return HudCanvas.k3;
            if (Same(c, HudCanvas.k2) || Same(c, HudCanvas.k3) || Same(c, HudCanvas.g6)) return HudCanvas.k4;
            if (Same(c, HudCanvas.k4) || Same(c, HudCanvas.g7)) return HudCanvas.k5;
            if (Same(c, HudCanvas.k5) || Same(c, HudCanvas.g8)) return HudCanvas.p0;
            return c;
        }

        static bool Same(Color32 a, Color32 b) { return a.r == b.r && a.g == b.g && a.b == b.b; }

        void DrawPlate(BeastPlate p, int x0, int y0)
        {
            if (p.art == null || p.sketch == null || p.zones == null) return;
            var nb = _notebook;
            var state = new int[nb.NodeCount + 1];
            int fresh = -1;
            for (int i = 0; i < nb.NodeCount; i++)
            {
                state[i + 1] = nb.NodeStateAt(i);
                if (nb.NodeAt(i).id == nb.JustWritten) fresh = i + 1;
            }
            float spread = (Time.unscaledTime - nb.JustWrittenAt) * SpreadSpeed;
            int fx = 0, fy = 0;
            if (fresh > 0) { var s = SpotOf(nb.NodeAt(fresh - 1)); fx = s.x; fy = s.y; }
            int chosen = nb.SelectedNode + 1;

            for (int j = 0; j < p.art.h; j++)
                for (int i = 0; i < p.art.w; i++)
                {
                    int zone = p.zones.At(i, j).r;
                    if (zone >= state.Length) zone = 0;
                    int st = state[zone];
                    if (zone == fresh && st == 0)
                    {
                        // the colour runs from the note outwards, with a ragged edge
                        float d = Mathf.Sqrt((i - fx) * (i - fx) + (j - fy) * (j - fy)) + HudCanvas.Bay(i, j) * 0.7f;
                        if (d > spread) st = 1;
                    }
                    var c = st == 0 ? p.art.At(i, j) : p.sketch.At(i, j);
                    if (c.a < 128) continue;
                    _c.Put(x0 + i, y0 + j, st == 2 && zone != chosen ? Faint(c) : c);
                }
        }

        static Vector2Int SpotOf(SkillNode n)
        {
            return new Vector2Int(Mathf.RoundToInt(n.position.x * HudBook.PageW), Mathf.RoundToInt((1f - n.position.y) * HudBook.PageH));
        }

        void DrawHand(SkillNode n, int lx, int py, int pw, int ph)
        {
            if (n == null || _hand == null) return;
            var s = SpotOf(n);
            int nudge = Mathf.Repeat(Time.unscaledTime, 0.9f) < 0.45f ? 0 : 1;
            int x = s.x - n.reach - _hand.w - 1, y = Mathf.Clamp(s.y - 5, 0, ph - _hand.h);
            bool flip = n.reach < 0 || x < 0;                   // a negative reach, or no room: it comes from the right
            x = flip ? s.x + Mathf.Abs(n.reach) + 2 + nudge : x - nudge;
            for (int j = 0; j < _hand.h; j++)
                for (int i = 0; i < _hand.w; i++)
                {
                    var c = _hand.At(flip ? _hand.w - 1 - i : i, j);
                    if (c.a >= 128 && x + i >= 0 && x + i < pw) _c.Put(lx + x + i, py + y + j, c);
                }
        }

        // ------------------------------------------------------------------------------------------ the text

        void DrawBeastText(SkillBranchDef branch, int x, int py, int w)
        {
            int y = py + 7;
            Text(branch.Heading, x, y, HudCanvas.r1, HudCanvas.None);
            int xr = x + w;
            for (int i = branch.Stats.Length - 1; i >= 0; i--)
            {
                xr -= HudSymbols.Size;
                HudSymbols.Draw(_c, HudSymbols.Of(branch.Stats[i]), xr, y - 2, HudSymbols.Ink.Paper);
                xr -= 2;
            }
            TextR(branch.School, xr - 2, y, HudCanvas.k4, HudCanvas.None);

            y += 15;
            string text = branch.Summary;
            int indent = 0;
            if (_capitals != null && branch.Capital >= 0 && text.Length > 1)
            {
                for (int j = 0; j < CapitalSize; j++)
                    for (int i = 0; i < CapitalSize; i++)
                        _c.Put(x + i, y + j, _capitals.At(branch.Capital * CapitalSize + i, j));
                text = text.Substring(1);
                indent = CapitalSize + 4;
            }
            // the first lines go round the capital
            var words = text.Split(' ');
            string line = string.Empty;
            int row = 0;
            for (int i = 0; i <= words.Length; i++)
            {
                int left = row * 11 < CapitalSize ? indent : 0;
                string next = i == words.Length ? null : line.Length == 0 ? words[i] : line + " " + words[i];
                if (next != null && _f.Measure(next) <= w - left) { line = next; continue; }
                Text(line, x + left, y + 2 + row * 11, HudCanvas.k2, HudCanvas.None);
                row++;
                line = i < words.Length ? words[i] : string.Empty;
            }
        }

        void DrawNote(SkillNode n, int x, int py, int w, int ph)
        {
            var nb = _notebook;
            int st = nb.NodeStateAt(nb.SelectedNode);
            int y = py + 91;
            HudBook.Underline(_c, x, y, w);
            y += 8;
            int lw = Text(Letter(nb.SelectedNode) + ".", x, y, HudCanvas.r1, HudCanvas.None);
            Text(n.title, x + lw + 4, y, HudCanvas.k0, HudCanvas.None);
            TextR(n.passive ? "Costumbre" : "Maña", x + w, y, HudCanvas.k4, HudCanvas.None);
            y += 14;
            y = Para(n.description, x, y, w, 4, HudCanvas.k2) + 4;

            // what it asks for
            if (st != 0 && n.statNeeded > 0 && n.stats.Length > 0)
            {
                bool met = HeroProgress.StatsMet(n);
                string ask = "Pide ";
                int best = 0;
                for (int i = 0; i < n.stats.Length; i++)
                {
                    ask += (i > 0 ? " o " : "") + HeroStatInfo.Label(n.stats[i]);
                    best = Mathf.Max(best, HeroOrigin.Stat(n.stats[i]));
                }
                ask += " " + n.statNeeded + (met ? "" : ". Tienes " + best + ".");
                Text(ask, x, y, met ? HudCanvas.k3 : HudCanvas.r1, HudCanvas.None);
                y += 11;
            }
            if (st != 0 && nb.progress != null && !nb.progress.PrerequisitesMet(n))
            {
                string before = string.Empty;
                for (int i = 0; i < n.requires.Length; i++)
                {
                    var r = nb.Branch.Find(n.requires[i]);
                    if (r == null || (!n.anyOf && nb.progress.IsLearned(r.id))) continue;
                    before += (before.Length > 0 ? (n.anyOf ? " o " : " y ") : "") + LetterOf(nb.Branch, r) + ". " + r.title;
                }
                Para("Antes: " + before + ".", x, y, w, 2, HudCanvas.r1);
            }

            // what can be done about it, at the foot of the page
            int fy = py + ph - 29;
            for (int i = 0; i < w; i += 2) _c.Put(x + i, fy - 4, HudCanvas.p0);
            string points = nb.Points == 0 ? "No tienes notas por escribir." : nb.Points == 1 ? "Tienes 1 nota por escribir." : "Tienes " + nb.Points + " notas por escribir.";
            Text(points, x, fy, HudCanvas.k1, HudCanvas.None);
            if (st == 0) { Text("Esta ya está escrita.", x, fy + 12, HudCanvas.k4, HudCanvas.None); return; }
            if (nb.Writing) { Text("¿Escribirla? No se borra. " + InputBindings.AcceptLabel + " otra vez: sí", x, fy + 12, HudCanvas.rv, HudCanvas.None); return; }
            string cost = n.cost == 1 ? "Ocupa 1." : "Ocupa " + n.cost + ".";
            Text(cost + (st == 2 ? " Todavía no puedes." : nb.RefugeName != null ? " Se escribe aquí." : " Se escribe en un refugio."), x, fy + 12, HudCanvas.k4, HudCanvas.None);
        }
    }
}
