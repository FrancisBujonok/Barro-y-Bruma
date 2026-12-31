using System.Collections.Generic;
using BrumaPx.Combat;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// What the notes of the bestiary let the hero see (HeroSkills, claude/habilidades.md), drawn over the picture on
    /// the ground of the world: the way each enemy looks ("De qué lado mira"), the steps of whoever walks around, even
    /// under the fog ("Oreja en tierra"), and by the bars the name of a note that is ready to be used or is working now.
    /// </summary>
    public sealed partial class PixelHud
    {
        static readonly int IslandId = Shader.PropertyToID("_PP_Island");

        bool OnPicture(Vector3 world, out int x, out int y)
        {
            var cam = _combat.hero != null ? _combat.hero.sceneCamera : null;
            x = y = 0;
            if (cam == null) return false;
            Vector3 vp = cam.WorldToViewportPoint(world);
            x = Mathf.FloorToInt(vp.x * HudCanvas.W);
            y = Mathf.FloorToInt((1f - vp.y) * HudCanvas.H);
            return x >= 0 && x < HudCanvas.W && y >= 0 && y < HudCanvas.H;
        }

        void DrawSkillMarks()
        {
            if (HeroKnacks.Footfalls.Count > 0) DrawFootfalls();
            if (HeroSkills.Has(Skill.DeQueLadoMira)) DrawGazes();
        }

        // One mark at a time: its pixels, stamped with a dark edge around so it reads on snow and at night.
        readonly Dictionary<int, Color32> _mark = new Dictionary<int, Color32>();

        void Ink(int x, int y, Color32 ink)
        {
            if (x >= 0 && x < HudCanvas.W && y >= 0 && y < HudCanvas.H) _mark[y * HudCanvas.W + x] = ink;
        }

        void Stamp(bool corners)
        {
            foreach (var kv in _mark)
            {
                int x = kv.Key % HudCanvas.W, y = kv.Key / HudCanvas.W;
                for (int j = -1; j <= 1; j++)
                    for (int i = -1; i <= 1; i++)
                        if ((corners || i == 0 || j == 0) && !_mark.ContainsKey((y + j) * HudCanvas.W + x + i)) _c.Put(x + i, y + j, HudCanvas.k0);
            }
            foreach (var kv in _mark) _c.Put(kv.Key % HudCanvas.W, kv.Key / HudCanvas.W, kv.Value);
            _mark.Clear();
        }

        // The prints of whoever walks around, and a ring that opens on the ground with each new one, in the 2 to 1 of
        // the picture. Past the edge, a dash on the border on the side it comes from.
        void DrawFootfalls()
        {
            float now = Time.time;
            foreach (var f in HeroKnacks.Footfalls)
            {
                float age = now - f.at, ring = age / HeroKnacks.FootfallRing;
                int x, y;
                if (!OnPicture(f.pos, out x, out y))
                {
                    if (ring >= 1f) continue;
                    int bx = Mathf.Clamp(x, 2, HudCanvas.W - 3), by = Mathf.Clamp(y, 2, HudCanvas.H - 3);
                    bool side = x < 0 || x >= HudCanvas.W;
                    var dash = ring < 0.5f ? HudCanvas.bo : HudCanvas.g8;
                    for (int k = -4; k <= 4; k++)
                        for (int t = 0; t < 2; t++)
                            Ink(side ? bx + (x < 0 ? t : -t) : bx + k, side ? by + k : by + (y < 0 ? t : -t), dash);
                    Stamp(false);
                    continue;
                }
                float left = 1f - age / HeroKnacks.FootfallLife;
                var ink = left > 0.75f ? HudCanvas.bo : left > 0.4f ? HudCanvas.g9 : HudCanvas.g8;
                for (int i = -2; i <= 2; i++)
                {
                    int px, py;
                    OnPicture(f.pos + f.dir * (i * 0.05f), out px, out py);
                    Ink(px, py, ink);
                    Ink(px + 1, py, ink);
                }
                Stamp(true);
                if (ring >= 1f) continue;
                int r = 4 + Mathf.FloorToInt(ring * 9f);
                var wave = ring < 0.4f ? HudCanvas.bo : ring < 0.75f ? HudCanvas.g9 : HudCanvas.g8;
                for (int i = 0; i < 72; i++)
                {
                    if (ring > 0.6f && (i / 3 & 1) == 0) continue;            // it breaks up as it goes
                    float t = i * Mathf.PI * 2f / 72f;
                    Ink(x + Mathf.RoundToInt(Mathf.Cos(t) * r), y + Mathf.RoundToInt(Mathf.Sin(t) * r * 0.5f), wave);
                }
                Stamp(false);
            }
        }

        // An arrowhead on the ground in front of each enemy he can see: grey while it is calm, amber while it looks for
        // him. One that is after him needs no telling.
        void DrawGazes()
        {
            float sight = Shader.GetGlobalVector(IslandId).y * 0.95f;
            Vector3 hp = _combat.transform.position;
            foreach (var e in EnemyBrain.All)
            {
                if (e == null || e.Dormant || !e.isActiveAndEnabled) continue;
                var s = e.Current;
                bool looks = s == EnemyBrain.State.Investigate || s == EnemyBrain.State.Search;
                if (!looks && s != EnemyBrain.State.Idle) continue;
                Vector3 p = e.transform.position, d = p - hp;
                d.y = 0f;
                if (d.magnitude > sight) continue;
                float big = e.profile != null ? Mathf.Max(1f, e.profile.Radius / 0.35f) : 1f;
                Vector3 f = e.transform.forward, r = e.transform.right;
                Vector3 tip = p + f * (1.45f * big), notch = p + f * (1.12f * big);
                var ink = looks ? HudCanvas.amb : HudCanvas.bo;
                for (int side = -1; side <= 1; side += 2)
                {
                    Vector3 wing = p + f * (0.86f * big) + r * (side * 0.5f * big);
                    for (int i = 0; i <= 24; i++)
                        for (int j = 0; j <= 6; j++)
                        {
                            int x, y;
                            float t = i / 24f;
                            if (OnPicture(Vector3.Lerp(Vector3.Lerp(wing, notch, t), Vector3.Lerp(wing, tip, t), j / 6f), out x, out y)) Ink(x, y, ink);
                        }
                }
                Stamp(true);
            }
        }

        // next to the small bars: what the next blow carries, or what is working while he stands still
        void DrawReadyNotes()
        {
            int y = 36;
            if (_combat.NextHeavyFree) y = ReadyNote(Skill.Embestida, y);
            if (_combat.NextBlowDoubles) y = ReadyNote(Skill.Colmillo, y);
            if (HeroKnacks.PlayingDead) ReadyNote(Skill.HacerseElMuerto, y);
        }

        int ReadyNote(Skill s, int y)
        {
            _c.Rect(76, y + 2, 3, 3, HudCanvas.rv);
            Text(HeroSkills.Title(s), 82, y, HudCanvas.g9, HudCanvas.k0);
            return y + 11;
        }
    }
}
