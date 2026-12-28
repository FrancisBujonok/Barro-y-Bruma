using System.Collections.Generic;
using UnityEngine;

namespace BrumaPx.EditorTools
{
    /// <summary>
    /// Puts right, at import time, what the boxes of the Blender buildings leave behind (claude/edificios.md,
    /// "Salida visible", 2026-12-28), the same for every building with a door:
    /// - the low strip of the wall (the part that stays when the wall dissolves) opens at the doorway;
    /// - the frame of the door becomes a part of its own (role "frame") that never dissolves while the hero is inside,
    ///   so the way out can always be seen; where the model has only a lintel, the two posts are made from it;
    /// - what hangs from a wall or from the ceiling goes with it when it dissolves, instead of floating;
    /// - faces where two boxes of a wall touch are dropped: their outline drew black lines over the plaster.
    /// Works in model units, before the scale.
    /// </summary>
    public static class BuildingCleaner
    {
        public sealed class Tri
        {
            public Vector3 a, b, c, n;
            public Vector2 ua, ub, uc;
            public Vector3 Centre { get { return (a + b + c) / 3f; } }
        }

        public sealed class Part
        {
            public string name, role;
            public Vector3 pivot, normal;
            public bool hasNormal, changed;
            public List<Tri> tris = new List<Tri>();
        }

        // ------------------------------------------------------------------------------------------ geometry

        static Bounds Box(List<Tri> l)
        {
            var b = new Bounds(l[0].a, Vector3.zero);
            foreach (var t in l) { b.Encapsulate(t.a); b.Encapsulate(t.b); b.Encapsulate(t.c); }
            return b;
        }

        /// <summary>Pieces that share corners (each box, plank or stone of the model).</summary>
        public static List<List<Tri>> Pieces(List<Tri> src)
        {
            var id = new Dictionary<Vector3Int, int>();
            var parent = new List<int>();
            System.Func<Vector3, int> key = p =>
            {
                var k = new Vector3Int(Mathf.RoundToInt(p.x * 1000f), Mathf.RoundToInt(p.y * 1000f), Mathf.RoundToInt(p.z * 1000f));
                int i;
                if (!id.TryGetValue(k, out i)) { i = parent.Count; id[k] = i; parent.Add(i); }
                return i;
            };
            System.Func<int, int> find = null;
            find = i => { while (parent[i] != i) { parent[i] = parent[parent[i]]; i = parent[i]; } return i; };
            var first = new int[src.Count];
            for (int k = 0; k < src.Count; k++)
            {
                int a = key(src[k].a), b = key(src[k].b), c = key(src[k].c);
                parent[find(b)] = find(a);
                parent[find(c)] = find(a);
                first[k] = a;
            }
            var groups = new Dictionary<int, List<Tri>>();
            var order = new List<List<Tri>>();
            for (int k = 0; k < src.Count; k++)
            {
                int r = find(first[k]);
                List<Tri> l;
                if (!groups.TryGetValue(r, out l)) { l = new List<Tri>(); groups[r] = l; order.Add(l); }
                l.Add(src[k]);
            }
            return order;
        }

        /// <summary>The part of a triangle on one side of the plane axis = at.</summary>
        static void Clip(Tri t, int axis, float at, bool below, List<Tri> into)
        {
            var p = new List<Vector3> { t.a, t.b, t.c };
            var u = new List<Vector2> { t.ua, t.ub, t.uc };
            var op = new List<Vector3>();
            var ou = new List<Vector2>();
            for (int i = 0; i < 3; i++)
            {
                int j = (i + 1) % 3;
                float di = p[i][axis] - at, dj = p[j][axis] - at;
                if (!below) { di = -di; dj = -dj; }
                if (di <= 1e-5f) { op.Add(p[i]); ou.Add(u[i]); }
                if ((di < -1e-5f && dj > 1e-5f) || (di > 1e-5f && dj < -1e-5f))
                {
                    float k = di / (di - dj);
                    op.Add(Vector3.Lerp(p[i], p[j], k));
                    ou.Add(Vector2.Lerp(u[i], u[j], k));
                }
            }
            for (int i = 1; i + 1 < op.Count; i++)
            {
                if (Vector3.Cross(op[i] - op[0], op[i + 1] - op[0]).sqrMagnitude < 1e-12f) continue;
                into.Add(new Tri { a = op[0], b = op[i], c = op[i + 1], ua = ou[0], ub = ou[i], uc = ou[i + 1], n = t.n });
            }
        }

        static void Quad(List<Tri> into, Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 n, Vector2 uv)
        {
            // Unity winds clockwise seen from the front
            if (Vector3.Dot(Vector3.Cross(p1 - p0, p2 - p0), n) < 0f) { var s = p1; p1 = p3; p3 = s; }
            into.Add(new Tri { a = p0, b = p1, c = p2, n = n, ua = uv, ub = uv, uc = uv });
            into.Add(new Tri { a = p0, b = p2, c = p3, n = n, ua = uv, ub = uv, uc = uv });
        }

        // ------------------------------------------------------------------------------------------ the four repairs

        /// <summary>Opens a wall box at the doorway, from the ground to top.</summary>
        static bool Gap(Part p, int axis, float d0, float d1, float top)
        {
            bool any = false;
            var res = new List<Tri>();
            foreach (var piece in Pieces(p.tris))
            {
                var b = Box(piece);
                if (!(b.min[axis] < d0 - 0.05f && b.max[axis] > d1 + 0.05f && b.min.y < 0.3f)) { res.AddRange(piece); continue; }
                any = true;
                foreach (var t in piece)
                {
                    Clip(t, axis, d0, true, res);
                    Clip(t, axis, d1, false, res);
                    if (b.max.y > top + 0.02f)
                    {
                        var mid = new List<Tri>();
                        var mid2 = new List<Tri>();
                        Clip(t, axis, d0, false, mid);
                        foreach (var m in mid) Clip(m, axis, d1, true, mid2);
                        foreach (var m in mid2) Clip(m, 1, top, false, res);
                    }
                }
                // the two cheeks of the opening
                int o = axis == 0 ? 2 : 0;
                float y1 = Mathf.Min(b.max.y, top);
                foreach (var at in new[] { d0, d1 })
                {
                    var q = new Vector3[4];
                    for (int k = 0; k < 4; k++)
                    {
                        q[k][axis] = at;
                        q[k].y = k < 2 ? b.min.y : y1;
                        q[k][o] = k == 0 || k == 3 ? b.min[o] : b.max[o];
                    }
                    var n = Vector3.zero;
                    n[axis] = at == d0 ? 1f : -1f;
                    Quad(res, q[0], q[1], q[2], q[3], n, piece[0].ua);
                }
            }
            if (any) { p.tris = res; p.changed = true; }
            return any;
        }

        /// <summary>Takes the frame of the door out of the wall (null: the model has none).</summary>
        static List<Tri> Frame(Part up, int axis, float d0, float d1, float top)
        {
            float w = d1 - d0;
            var frame = new List<Tri>();
            var keep = new List<Tri>();
            List<Tri> lintel = null;
            int posts = 0;
            foreach (var piece in Pieces(up.tris))
            {
                var b = Box(piece);
                float a0 = b.min[axis], a1 = b.max[axis], len = a1 - a0, h = b.size.y;
                bool near = a0 > d0 - 0.4f && a1 < d1 + 0.4f;
                bool post = near && len < 0.35f && h > 1f && b.min.y < 0.65f && b.max.y < top + 0.5f
                            && (Mathf.Abs((a0 + a1) * 0.5f - d0) < 0.25f || Mathf.Abs((a0 + a1) * 0.5f - d1) < 0.25f);
                bool head = near && len > w * 0.95f && h < 0.45f && b.min.y > 1.4f && b.max.y < top + 0.5f;
                bool whole = near && len > w * 0.95f && h > 1.4f && b.min.y < 0.4f && b.max.y < top + 0.5f && piece.Count <= 60;
                if (post) posts++;
                if (whole) posts = 2;
                if (head) lintel = piece;
                (post || head || whole ? frame : keep).AddRange(piece);
            }
            if (frame.Count == 0) return null;
            up.tris = keep;
            up.changed = true;
            if (posts == 0 && lintel != null)
            {
                // only a lintel: the same beam, stood up on both sides of the doorway
                var b = Box(lintel);
                float foot = 0.04f, tall = b.min.y - foot;
                int o = axis == 0 ? 2 : 0;
                foreach (var side in new[] { d0 - 0.05f, d1 + 0.05f })
                    foreach (var t in lintel)
                    {
                        System.Func<Vector3, Vector3> turn = v =>
                        {
                            float along = Mathf.InverseLerp(b.min[axis], b.max[axis], v[axis]);
                            float across = Mathf.InverseLerp(b.min.y, b.max.y, v.y) - 0.5f;
                            var r = new Vector3();
                            r[axis] = side + across * 0.13f;
                            r.y = foot + along * tall;
                            r[o] = v[o];
                            return r;
                        };
                        var nn = new Vector3();
                        nn[axis] = t.n.y;
                        nn.y = t.n[axis];
                        nn[o] = t.n[o];
                        var q = new Tri { a = turn(t.a), b = turn(t.b), c = turn(t.c), ua = t.ua, ub = t.ub, uc = t.uc, n = nn };
                        if (Vector3.Dot(Vector3.Cross(q.b - q.a, q.c - q.a), nn) < 0f)
                        {
                            var s = q.b; q.b = q.c; q.c = s;
                            var su = q.ub; q.ub = q.uc; q.uc = su;
                        }
                        frame.Add(q);
                    }
            }
            return frame;
        }

        /// <summary>Drops what is left of a face where a box of the same wall stands against it.</summary>
        static void Seams(Part up, int axis)
        {
            int o = axis == 0 ? 2 : 0;
            var bounds = Box(up.tris);
            // faces that look along the wall, by where they stand
            var byPlane = new Dictionary<int, List<Tri>>();
            foreach (var t in up.tris)
            {
                if (Mathf.Abs(t.n[axis]) < 0.95f) continue;
                int k = Mathf.RoundToInt(t.Centre[axis] * 200f);
                List<Tri> l;
                if (!byPlane.TryGetValue(k, out l)) { l = new List<Tri>(); byPlane[k] = l; }
                l.Add(t);
            }
            var cut = new Dictionary<Tri, List<Tri>>();
            foreach (var l in byPlane.Values)
            {
                foreach (var t in l)
                {
                    // the heights where something of the same thickness faces it
                    float t0 = Mathf.Min(t.a[o], Mathf.Min(t.b[o], t.c[o])), t1 = Mathf.Max(t.a[o], Mathf.Max(t.b[o], t.c[o]));
                    var rest = new List<Tri> { t };
                    bool touched = false;
                    foreach (var f in l)
                    {
                        if (f.n[axis] * t.n[axis] > 0f) continue;
                        float f0 = Mathf.Min(f.a[o], Mathf.Min(f.b[o], f.c[o])), f1 = Mathf.Max(f.a[o], Mathf.Max(f.b[o], f.c[o]));
                        if (f0 > t0 + 0.02f || f1 < t1 - 0.02f) continue;
                        float y0 = Mathf.Min(f.a.y, Mathf.Min(f.b.y, f.c.y)), y1 = Mathf.Max(f.a.y, Mathf.Max(f.b.y, f.c.y));
                        var next = new List<Tri>();
                        foreach (var r in rest) { Clip(r, 1, y0, true, next); Clip(r, 1, y1, false, next); }
                        rest = next;
                        touched = true;
                    }
                    if (touched) cut[t] = rest;
                }
            }
            var res = new List<Tri>();
            float low = bounds.min.y;
            foreach (var t in up.tris)
            {
                // the underside of the wall sits on the low strip
                if (t.n.y < -0.95f && t.Centre.y < low + 0.02f && low > 0.3f) { up.changed = true; continue; }
                List<Tri> rest;
                if (cut.TryGetValue(t, out rest)) { res.AddRange(rest); up.changed = true; }
                else res.Add(t);
            }
            up.tris = res;
        }

        /// <summary>
        /// All the repairs. parts: every part of the ground floor. centre and half: the inside of the walls. doorAt:
        /// centre x, z and half sizes of the closed door, or null when the building has no leaf.
        /// Returns the parts that were made (the frame, the things that hang).
        /// </summary>
        public static List<Part> Clean(Dictionary<string, Part> parts, Vector2 centre, Vector2 half, float[] doorAt, System.Text.StringBuilder log)
        {
            var made = new List<Part>();
            foreach (var side in "SNEW")
            {
                Part up;
                if (parts.TryGetValue("wall_" + side + "_up", out up) && up.tris.Count > 0) Seams(up, side == 'S' || side == 'N' ? 0 : 2);
            }

            Part leaf;
            if (doorAt != null && parts.TryGetValue("door", out leaf) && leaf.hasNormal && leaf.tris.Count > 0)
            {
                string side = Mathf.Abs(leaf.normal.z) > 0.5f ? (leaf.normal.z < 0f ? "S" : "N") : (leaf.normal.x < 0f ? "W" : "E");
                int axis = side == "S" || side == "N" ? 0 : 2;
                float c = axis == 0 ? doorAt[0] : doorAt[1], h = axis == 0 ? doorAt[2] : doorAt[3];
                float d0 = c - h, d1 = c + h, top = Box(leaf.tris).max.y;
                Part low, up;
                bool gap = parts.TryGetValue("wall_" + side + "_base", out low) && Gap(low, axis, d0, d1, top);
                if (parts.TryGetValue("wall_" + side + "_up", out up))
                {
                    // the frame first: it crosses the doorway too, but it is not a wall
                    var f = Frame(up, axis, d0, d1, top);
                    gap |= Gap(up, axis, d0, d1, top);
                    if (f != null) made.Add(new Part { name = "door_frame", role = "frame", tris = f, changed = true });
                    else log.Append(" SIN MARCO");
                }
                if (gap) log.Append(" hueco abierto");
            }

            // what hangs: higher than the hero's chest and not standing on anything
            Part room;
            if (parts.TryGetValue("interior", out room) && room.tris.Count > 0)
            {
                var hang = new Dictionary<string, List<Tri>>();
                var keep = new List<Tri>();
                foreach (var piece in Pieces(room.tris))
                {
                    var b = Box(piece);
                    if (b.min.y < 1.12f) { keep.AddRange(piece); continue; }
                    string where = null;
                    float best = 0.32f;
                    var d = new[] { b.min.z - (centre.y - half.y), centre.y + half.y - b.max.z, centre.x + half.x - b.max.x, b.min.x - (centre.x - half.x) };
                    for (int k = 0; k < 4; k++) if (d[k] < best) { best = d[k]; where = "SNEW".Substring(k, 1); }
                    // over a wardrobe or a table: it stays with it
                    if (where == null || (where != null && StandsOn(b, room.tris, piece)))
                    {
                        if (StandsOn(b, room.tris, piece)) { keep.AddRange(piece); continue; }
                        where = "techo";
                    }
                    List<Tri> l;
                    if (!hang.TryGetValue(where, out l)) { l = new List<Tri>(); hang[where] = l; }
                    l.AddRange(piece);
                }
                if (hang.Count > 0)
                {
                    room.tris = keep;
                    room.changed = true;
                    foreach (var kv in hang)
                    {
                        var q = new Part { name = "hang_" + kv.Key, role = kv.Key == "techo" ? "roof" : "cut", tris = kv.Value, changed = true };
                        if (kv.Key != "techo")
                        {
                            q.hasNormal = true;
                            q.normal = kv.Key == "S" ? Vector3.back : kv.Key == "N" ? Vector3.forward : kv.Key == "E" ? Vector3.right : Vector3.left;
                        }
                        made.Add(q);
                        log.Append(" " + q.name + ":" + q.tris.Count);
                    }
                }
            }
            return made;
        }

        /// <summary>Is there furniture right under it (a top face within a hand of its foot)?</summary>
        static bool StandsOn(Bounds b, List<Tri> all, List<Tri> self)
        {
            foreach (var t in all)
            {
                if (t.n.y < 0.9f) continue;
                float y = t.Centre.y;
                if (y > b.min.y + 0.05f || y < b.min.y - 0.12f) continue;
                float x0 = Mathf.Min(t.a.x, Mathf.Min(t.b.x, t.c.x)), x1 = Mathf.Max(t.a.x, Mathf.Max(t.b.x, t.c.x));
                float z0 = Mathf.Min(t.a.z, Mathf.Min(t.b.z, t.c.z)), z1 = Mathf.Max(t.a.z, Mathf.Max(t.b.z, t.c.z));
                if (x1 < b.center.x || x0 > b.center.x || z1 < b.center.z || z0 > b.center.z) continue;
                if (x1 - x0 < 0.3f || z1 - z0 < 0.3f) continue;       // a shelf is not a table: it hangs too
                if (self.Contains(t)) continue;
                return true;
            }
            return false;
        }

        /// <summary>
        /// Furniture without a hitbox of its own: boxes for the pieces of the room that the hero would walk through
        /// (stools, benches, sacks). existing: [centre x, centre z, half x, half z] each.
        /// </summary>
        public static List<float[]> MissingBoxes(Part room, List<float[]> existing, Vector2 centre, Vector2 half)
        {
            var made = new List<float[]>();
            var found = new List<Bounds>();
            foreach (var piece in Pieces(room.tris))
            {
                var b = Box(piece);
                if (b.min.y > 0.6f || b.max.y < 0.3f || b.size.y < 0.12f) continue;
                if (Mathf.Abs(b.center.x - centre.x) > half.x || Mathf.Abs(b.center.z - centre.y) > half.y) continue;
                if (b.size.x * b.size.z < 0.012f && b.size.y < 0.5f && b.min.y > 0.1f) continue;
                // a beam fallen across the room or a counter that turns a corner does not fill its box: left alone
                float area = 0f;
                foreach (var t in piece) if (t.n.y > 0.05f) area += Mathf.Abs((t.b.x - t.a.x) * (t.c.z - t.a.z) - (t.c.x - t.a.x) * (t.b.z - t.a.z)) * 0.5f;
                if (area < b.size.x * b.size.z * 0.45f) continue;
                found.Add(b);
            }
            foreach (var b in found)
            {
                // how much of it stands free
                int inside = 0, n = 0;
                for (int i = 0; i < 5; i++)
                    for (int j = 0; j < 5; j++)
                    {
                        float x = Mathf.Lerp(b.min.x, b.max.x, (i + 0.5f) / 5f), z = Mathf.Lerp(b.min.z, b.max.z, (j + 0.5f) / 5f);
                        n++;
                        foreach (var e in existing)
                            if (Mathf.Abs(x - e[0]) < e[2] + 0.12f && Mathf.Abs(z - e[1]) < e[3] + 0.12f) { inside++; break; }
                    }
                if (inside >= n * 0.7f) continue;
                made.Add(new[] { b.center.x, b.center.z, b.extents.x, b.extents.z });
            }
            // legs and tops of the same piece: one box holds the others
            for (int i = made.Count - 1; i >= 0; i--)
                for (int j = 0; j < made.Count; j++)
                {
                    if (i == j) continue;
                    var a = made[i];
                    var e = made[j];
                    if (Mathf.Abs(a[0] - e[0]) + a[2] <= e[2] + 0.06f && Mathf.Abs(a[1] - e[1]) + a[3] <= e[3] + 0.06f
                        && (a[2] * a[3] < e[2] * e[3] || (a[2] * a[3] == e[2] * e[3] && i > j))) { made.RemoveAt(i); break; }
                }
            return made;
        }
    }
}
