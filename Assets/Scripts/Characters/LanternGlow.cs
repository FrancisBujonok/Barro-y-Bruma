using UnityEngine;

namespace BrumaPx.Characters
{
    /// <summary>
    /// The glass of a carried lantern glowing at night (the healer's). The sprite is lit as one point at the height
    /// of the legs, so the warm pixels of the lantern went as dark as the rest of the figure; this draws a small
    /// warm dot with a sparse halo on top of it, with the smoke shader's glow mode (own light, the mist does not
    /// cover it, like the fireflies). Sits on the lamp transform that ActorSpriteDriver moves with the view, pulled
    /// towards the camera so the sprite does not hide it. Only while the lamps of the world are lit.
    /// </summary>
    public sealed class LanternGlow : MonoBehaviour
    {
        static readonly int FadeId = Shader.PropertyToID("_Fade");
        static readonly int SeedId = Shader.PropertyToID("_Seed");
        static readonly int RingId = Shader.PropertyToID("_Ring");
        static readonly int GlowId = Shader.PropertyToID("_Glow");
        static readonly int ColorId = Shader.PropertyToID("_Color");
        static readonly int Color2Id = Shader.PropertyToID("_Color2");
        static Material _mat;
        static Mesh _quad;

        public float pullToCamera = 0.7f;
        public float coreSize = 0.1f, haloSize = 0.36f;

        Transform _core, _halo;
        MeshRenderer _rc, _rh;
        MaterialPropertyBlock _mpb;
        BrumaPx.Atmosphere.DayNightWeather _sky;
        float _strength, _seed;

        void Start()
        {
            if (_mat == null)
            {
                var sh = Shader.Find("BrumaPx/Diorama/PPPuff");
                if (sh == null) { enabled = false; return; }
                _mat = new Material(sh) { name = "Brillo de farol" };
            }
            _mpb = new MaterialPropertyBlock();
            _seed = Random.value * 50f;
            _rh = Part("Halo", out _halo, haloSize, 0.3f, new Color32(0x8F, 0x4A, 0x36, 255), new Color32(0xB2, 0x4A, 0x36, 255));
            _rc = Part("Vidrio", out _core, coreSize, 1f, new Color32(0xD2, 0xAC, 0x88, 255), new Color32(0xE6, 0xE2, 0xD4, 255));
        }

        static Mesh Quad()
        {
            if (_quad != null) return _quad;
            _quad = new Mesh { name = "Lantern Quad" };
            _quad.vertices = new[] { new Vector3(-0.5f, -0.5f, 0f), new Vector3(0.5f, -0.5f, 0f), new Vector3(0.5f, 0.5f, 0f), new Vector3(-0.5f, 0.5f, 0f) };
            _quad.uv = new[] { new Vector2(0f, 0f), new Vector2(1f, 0f), new Vector2(1f, 1f), new Vector2(0f, 1f) };
            _quad.triangles = new[] { 0, 2, 1, 0, 3, 2 };
            _quad.RecalculateBounds();
            return _quad;
        }

        MeshRenderer Part(string name, out Transform t, float size, float fade, Color low, Color high)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            go.transform.localScale = Vector3.one * size;
            go.AddComponent<MeshFilter>().sharedMesh = Quad();
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = _mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.GetPropertyBlock(_mpb);
            _mpb.SetFloat(FadeId, fade);
            _mpb.SetFloat(SeedId, _seed);
            _mpb.SetFloat(RingId, 0f);
            _mpb.SetFloat(GlowId, 1f);
            _mpb.SetColor(ColorId, low);
            _mpb.SetColor(Color2Id, high);
            r.SetPropertyBlock(_mpb);
            r.enabled = false;
            t = go.transform;
            return r;
        }

        bool Lit()
        {
            if (_sky == null) _sky = FindFirstObjectByType<BrumaPx.Atmosphere.DayNightWeather>();
            if (_sky == null) return false;
            return _sky.LampStrength > 0.35f || BrumaPx.Atmosphere.DayNightWeather.CaveDarknessTarget > 0.1f;
        }

        void LateUpdate()
        {
            if (_core == null) return;
            _strength = Mathf.MoveTowards(_strength, Lit() ? 1f : 0f, Time.deltaTime * 0.5f);
            var cam = Camera.main;
            Vector3 toCam = cam != null ? -cam.transform.forward : Vector3.up;
            Quaternion face = cam != null ? cam.transform.rotation : Quaternion.identity;
            Vector3 p = transform.position + toCam * pullToCamera;
            _core.position = p;
            _halo.position = p;
            _core.rotation = face;
            _halo.rotation = face;
            // the flame flickers in steps, 8 times a second, like PixelLight
            float step = Mathf.Floor(Time.time * 8f) + _seed;
            float h = Mathf.Abs(Mathf.Sin(step * 12.9898f) * 43758.5453f) % 1f;
            _rc.enabled = _strength > 0.2f;
            _rh.enabled = _strength > 0.6f && h > 0.25f;
        }
    }
}
