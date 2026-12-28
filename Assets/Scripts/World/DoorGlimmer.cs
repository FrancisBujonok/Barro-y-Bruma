using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// The light that comes in through the door of a house, on the floor in front of the threshold (claude/edificios.md,
    /// "Salida visible"): pale by day, slate at night, in three dithered steps that thin out into the room. With the
    /// door shut only a line of it gets in under the leaf. It shows while the hero is inside, so that the way out can be
    /// found at a glance; the frame of the door and half of its leaf stay drawn too (Building).
    /// </summary>
    public sealed class DoorGlimmer : MonoBehaviour
    {
        static readonly int CutId = Shader.PropertyToID("_Cut"), TintId = Shader.PropertyToID("_Tint"), ToneId = Shader.PropertyToID("_PP_Tone");
        static readonly float[] StepCut = { 0.42f, 0.62f, 0.82f };
        static readonly float[] StepEnd = { 0.34f, 0.68f, 1f };      // share of the length where each step ends
        static Material _mat;

        BuildingDoor _door;
        Building _house;
        Renderer[] _steps;
        MaterialPropertyBlock _block;
        float _open;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _mat = null; }

        public void Setup(BuildingDoor door, Building house)
        {
            _door = door;
            _house = house;
            var sh = Shader.Find("BrumaPx/Diorama/PPToonTex");
            if (sh == null || door.gap.x <= 0f) { enabled = false; return; }
            if (_mat == null)
            {
                _mat = new Material(sh) { name = "PP_DoorGlimmer" };
                _mat.SetTexture("_MainTex", Texture2D.whiteTexture);
                _mat.SetFloat("_Emissive", 1f);
                _mat.SetFloat("_OutlineTexels", 0f);
            }
            _block = new MaterialPropertyBlock();

            // a patch from the wall into the room, a little wider at its far end
            Vector3 mid = door.blocker != null ? door.blocker.transform.localPosition : Vector3.zero;
            Vector3 into = door.insidePoint - door.promptPoint;
            into.y = 0f;
            into.Normalize();
            Vector3 side = new Vector3(-into.z, 0f, into.x);
            float half = Mathf.Max(door.gap.x, door.gap.y), wall = Mathf.Min(door.gap.x, door.gap.y);
            float length = half * 3.1f;
            // just over the boards (the floor of the kit is 0.08 thick)
            float y = 0.15f + 0.02f - transform.localPosition.y;
            _steps = new Renderer[StepCut.Length];
            float a = 0f;
            for (int i = 0; i < StepCut.Length; i++)
            {
                float b = StepEnd[i];
                var go = new GameObject("Claridad " + i);
                go.transform.SetParent(transform, false);
                Vector3 p0 = mid + into * (wall + a * length), p1 = mid + into * (wall + b * length);
                p0.y = p1.y = y;
                float w0 = half * (0.94f + a * 0.34f), w1 = half * (0.94f + b * 0.34f);
                var m = new Mesh { name = "Claridad", hideFlags = HideFlags.DontSave };
                m.vertices = new[] { p0 - side * w0, p0 + side * w0, p1 + side * w1, p1 - side * w1 };
                m.normals = new[] { Vector3.up, Vector3.up, Vector3.up, Vector3.up };
                m.uv = new Vector2[4];
                m.colors = new[] { new Color(0.5f, 1f, 0.5f), new Color(0.5f, 1f, 0.5f), new Color(0.5f, 1f, 0.5f), new Color(0.5f, 1f, 0.5f) };
                m.triangles = Vector3.Cross(side, into).y > 0f ? new[] { 0, 1, 2, 0, 2, 3 } : new[] { 0, 2, 1, 0, 3, 2 };
                go.AddComponent<MeshFilter>().sharedMesh = m;
                var r = go.AddComponent<MeshRenderer>();
                r.sharedMaterial = _mat;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = false;
                r.enabled = false;
                _steps[i] = r;
                a = b;
            }
        }

        void Update()
        {
            if (_steps == null) return;
            bool show = _house != null && _house.HeroInside && _house.RoofCut > 0.4f;
            _open = Mathf.MoveTowards(_open, _door.IsOpen ? 1f : 0f, Time.deltaTime * 3f);
            Vector4 tone = Shader.GetGlobalVector(ToneId);
            // the pale stone of the fog by day; at night the slate of the moon, never quite black
            Color day = new Color32(0xE6, 0xE2, 0xD4, 255), night = new Color32(0x7D, 0x85, 0x84, 255);
            Color c = Color.Lerp(night, day, Mathf.InverseLerp(0.25f, 0.9f, tone.y));
            for (int i = 0; i < _steps.Length; i++)
            {
                var r = _steps[i];
                if (r == null) continue;
                // shut: a thread of light under the leaf, on the first step only
                float cut = Mathf.Lerp(i == 0 ? 0.88f : 1f, StepCut[i], _open);
                bool on = show && cut < 0.99f;
                if (r.enabled != on) r.enabled = on;
                if (!on) continue;
                r.GetPropertyBlock(_block);
                _block.SetFloat(CutId, cut);
                _block.SetColor(TintId, c);
                r.SetPropertyBlock(_block);
            }
        }

        void OnDestroy()
        {
            if (_steps == null) return;
            foreach (var r in _steps)
            {
                if (r == null) continue;
                var mf = r.GetComponent<MeshFilter>();
                if (mf != null && mf.sharedMesh != null) Destroy(mf.sharedMesh);
            }
        }
    }
}
