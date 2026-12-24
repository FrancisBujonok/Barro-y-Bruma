using System.Collections.Generic;
using BrumaPx.Characters;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// A place where a crow can sit (claude/ambiente-vivo.md). MapWorld puts one on the signposts, fences, lanterns,
    /// wells, carts and bare trees it spawns (on the top of the prop); the Blender places bring their own "Perch"
    /// points (where the modelled crows used to be: the burnt stable, the overturned cart, the crooked altar); and
    /// PerchedCrows finds the ridges of the roofs by itself.
    /// </summary>
    public sealed class CrowPerch : MonoBehaviour
    {
        [Tooltip("Point in local space. With onTop the perch is the top of the renderers instead (worked out once).")]
        public Vector3 local;
        public bool onTop;
        [Tooltip("A crow always comes back here (the spots of the Blender places). Off: only some perches of a kind get one.")]
        public bool always = true;

        void OnEnable() { PerchedCrows.Register(this); }

        /// <summary>Gives a spawned map prop a perch on its top, if it is the kind of thing a crow sits on.</summary>
        public static void AddTo(GameObject go, string key)
        {
            if (go == null) return;
            switch (key)
            {
                case "Cartel": case "Fence": case "Lantern": case "Well": case "Cart": case "Tree":
                    var p = go.AddComponent<CrowPerch>();
                    p.onTop = true;
                    p.always = false;
                    break;
            }
        }

        /// <summary>World position of the perch (the crow's feet).</summary>
        public bool TryGetPoint(out Vector3 p)
        {
            if (onTop)
            {
                // the highest vertex of the meshes, so the feet touch something (the tip of a post, a branch, the ridge
                // of the well's little roof); worked out once, in local space
                onTop = false;
                if (!TopVertex(transform, out local)) { p = Vector3.zero; enabled = false; return false; }
            }
            p = transform.TransformPoint(local);
            return true;
        }

        static readonly List<Vector3> Verts = new List<Vector3>();

        static bool TopVertex(Transform root, out Vector3 local)
        {
            local = Vector3.zero;
            float best = float.NegativeInfinity;
            bool found = false;
            foreach (var mf in root.GetComponentsInChildren<MeshFilter>())
            {
                var mesh = mf.sharedMesh;
                if (mesh == null || !mesh.isReadable) continue;
                var r = mf.GetComponent<Renderer>();
                if (r == null || !r.enabled) continue;
                Verts.Clear();
                mesh.GetVertices(Verts);
                var m = mf.transform.localToWorldMatrix;
                for (int i = 0; i < Verts.Count; i++)
                {
                    Vector3 w = m.MultiplyPoint3x4(Verts[i]);
                    if (w.y > best) { best = w.y; local = root.InverseTransformPoint(w); found = true; }
                }
            }
            return found;
        }
    }

    /// <summary>
    /// Crows that sit about the world (claude/ambiente-vivo.md): on the perches near the hero, out of sight they are
    /// simply there, in sight they glide in. A few at a time (fewer at night and in a storm), not on every perch.
    /// They caw now and then, fly off cawing when the hero comes near, at a noise or a blow, and come back a minute
    /// or two later. The crows at the bodies are CrowFlock's, apart from these.
    /// </summary>
    public static class PerchedCrows
    {
        public sealed class Perch
        {
            public CrowPerch owner;          // or null for a roof ridge
            public Transform roof;
            public Building building;        // the roof's
            public Vector3 roofLocal;
            public float backAt, yaw;
            public int luck = -1;            // only some perches ever get a crow (-1: not decided yet)
            public Crow crow;

            public bool Alive { get { return owner != null ? owner.isActiveAndEnabled : roof != null; } }

            /// <summary>The roof under the crow is dissolving (the hero went in or behind): it would sit on air.</summary>
            public bool Unsafe { get { return building != null && building.RoofCut > 0.25f; } }

            public bool TryGetPoint(out Vector3 p)
            {
                if (owner != null) return owner.TryGetPoint(out p);
                if (roof != null) { p = roof.TransformPoint(roofLocal); return true; }
                p = Vector3.zero;
                return false;
            }
        }

        const float SeeFar = 17f, Near = 8f, Far = 30f, Gone = 40f;

        static readonly List<Perch> All = new List<Perch>();
        static readonly HashSet<int> RoofsDone = new HashSet<int>();
        static float _tick;
        static ActorSpriteConfig _cfg;
        static bool _looked;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { All.Clear(); RoofsDone.Clear(); _tick = 0f; _cfg = null; _looked = false; }

        public static int Count
        {
            get { int n = 0; for (int i = 0; i < All.Count; i++) if (All[i].crow != null) n++; return n; }
        }

        public static void Register(CrowPerch p)
        {
            for (int i = 0; i < All.Count; i++) if (All[i].owner == p) return;
            All.Add(new Perch { owner = p, yaw = Random.Range(0f, 360f) });
        }

        static bool Lucky(Vector3 p)
        {
            float h = Mathf.Abs(Mathf.Sin(p.x * 12.9898f + p.z * 78.233f) * 43758.5453f) % 1f;
            return h < 0.55f;
        }

        public static void Released(Perch p, bool fled)
        {
            if (p == null) return;
            p.crow = null;
            p.backAt = Time.time + (fled ? Random.Range(45f, 100f) : 5f);
        }

        public static void Tick(float dt)
        {
            _tick -= dt;
            if (_tick > 0f) return;
            _tick = 1f;
            var hero = DioramaHeroCache.Hero;
            if (hero == null) return;
            if (!_looked) { _cfg = ActorSpriteConfig.Load("Cuervo"); _looked = true; }
            if (_cfg == null || _cfg.set == null || _cfg.material == null) return;
            Vector3 h = hero.position;
            if (Mathf.Abs(h.y) > 0.3f) return;                 // cellars and caves

            FindRoofs(h);

            Vector4 tone = Shader.GetGlobalVector("_PP_Tone");
            bool night = (tone.x + tone.y + tone.z) / 3f < 0.45f;
            float rain = Shader.GetGlobalVector("_PP_Weather").z;
            int max = rain > 1.4f ? 2 : (night ? 3 : 6);
            int have = 0;
            float now = Time.time;

            for (int i = All.Count - 1; i >= 0; i--)
            {
                var p = All[i];
                if (!p.Alive) { if (p.crow != null) p.crow.Vanish(); All.RemoveAt(i); continue; }
                if (p.crow == null) continue;
                Vector3 d = p.crow.transform.position - h;
                d.y = 0f;
                if (d.magnitude > Gone) { p.crow.Vanish(); p.crow = null; p.backAt = now + 5f; }
                else have++;
            }
            if (have >= max) return;

            for (int i = 0; i < All.Count && have < max; i++)
            {
                var p = All[i];
                if (p.crow != null || p.luck == 0 || now < p.backAt || p.Unsafe) continue;
                Vector3 at;
                if (!p.TryGetPoint(out at)) continue;
                if (p.luck < 0) p.luck = (p.owner != null && p.owner.always) || Lucky(at) ? 1 : 0;
                if (p.luck == 0) continue;
                Vector3 d = at - h;
                d.y = 0f;
                float dist = d.magnitude;
                if (dist < Near || dist > Far) continue;
                // not all at once: a perch fills now and then, sooner out of sight
                if (Random.value > (dist > SeeFar ? 0.25f : 0.06f) * (night ? 0.5f : 1f)) continue;
                p.crow = Crow.SpawnPerched(_cfg, p, at, dist <= SeeFar);
                have++;
            }
        }

        // the ridge of each roof near the hero: two perches on it, away from the chimney smoke
        static readonly List<Vector3> Verts = new List<Vector3>();

        static bool NearSmoke(Vector3 w, List<Vector3> smoke, float r)
        {
            for (int s = 0; s < smoke.Count; s++)
            {
                Vector3 e = smoke[s] - w;
                e.y = 0f;
                if (e.magnitude < r) return true;
            }
            return false;
        }

        static void FindRoofs(Vector3 h)
        {
            var all = Building.All;
            for (int i = 0; i < all.Count; i++)
            {
                var b = all[i];
                if (b == null || RoofsDone.Contains(b.GetInstanceID())) continue;
                Vector3 d = b.transform.position - h;
                d.y = 0f;
                if (d.magnitude > Far + 15f) continue;
                RoofsDone.Add(b.GetInstanceID());
                Transform roof = null;
                foreach (var t in b.GetComponentsInChildren<Transform>(true)) if (t.name == "roof") { roof = t; break; }
                if (roof == null) continue;
                var mf = roof.GetComponent<MeshFilter>();
                if (mf == null || mf.sharedMesh == null || !mf.sharedMesh.isReadable) continue;
                Verts.Clear();
                mf.sharedMesh.GetVertices(Verts);
                var m = roof.localToWorldMatrix;
                var smoke = new List<Vector3>();
                foreach (var pe in b.GetComponentsInChildren<PuffEmitter>(true)) smoke.Add(pe.transform.position);
                // the chimney can be part of the roof mesh: leave out what stands under the smoke
                var pts = new List<Vector3>();
                for (int k = 0; k < Verts.Count; k++)
                {
                    Vector3 w = m.MultiplyPoint3x4(Verts[k]);
                    if (!NearSmoke(w, smoke, 1.3f)) pts.Add(w);
                }
                float top = float.NegativeInfinity;
                for (int k = 0; k < pts.Count; k++) top = Mathf.Max(top, pts[k].y);
                // the two ends of the ridge: the pair of top vertices furthest apart
                var ridge = new List<Vector3>();
                for (int k = 0; k < pts.Count; k++) if (pts[k].y > top - 0.12f) ridge.Add(pts[k]);
                if (ridge.Count < 2) continue;
                Vector3 a = ridge[0], c = ridge[0];
                float far = -1f;
                for (int x = 0; x < ridge.Count; x++)
                    for (int y = x + 1; y < ridge.Count; y++)
                    {
                        float dd = (ridge[x] - ridge[y]).sqrMagnitude;
                        if (dd > far) { far = dd; a = ridge[x]; c = ridge[y]; }
                    }
                if (far < 1f) continue;
                foreach (float u in new[] { 0.22f, 0.7f })
                {
                    Vector3 w = Vector3.Lerp(a, c, u);
                    if (NearSmoke(w, smoke, 1.6f)) continue;
                    All.Add(new Perch { roof = roof, building = b, roofLocal = roof.InverseTransformPoint(w), luck = Lucky(w) ? 1 : 0, yaw = Random.Range(0f, 360f) });
                }
            }
        }
    }
}
