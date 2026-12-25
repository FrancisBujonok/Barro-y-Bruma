using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// A cloud of Bruma that does not last: a BrumaArea whose density fades out, drawn as a stain on the ground and
    /// wisps that rise from it. Left behind by the bloated infected when they burst, and the Rey Sapo's puddles.
    ///
    /// 2026-12-22: it used to be a flat cylinder and five squashed spheres on the toon shader, which read as a hard
    /// disc (beige by day, lavender by night). Now everything is drawn with the smoke shader (PPPuff: ragged blobs,
    /// dithered at the rim, on the pixel lattice):
    /// - the stain is several blobs laid flat on the ground, of different sizes and a little apart, so the outline
    ///   is lobed and broken instead of a circle;
    /// - the wisps are camera-facing blobs that rise slowly, sway, thin out and start again from the stain while
    ///   the cloud lasts;
    /// - when the cloud fades the stain shrinks and both thin out through the dither.
    /// The material must use BrumaPx/Diorama/PPPuff (PP_BrumaNube does); colours are set per piece.
    /// </summary>
    public sealed class BrumaCloud : MonoBehaviour
    {
        static readonly int FadeId = Shader.PropertyToID("_Fade");
        static readonly int SeedId = Shader.PropertyToID("_Seed");
        static readonly int ColorId = Shader.PropertyToID("_Color");
        static readonly int Color2Id = Shader.PropertyToID("_Color2");
        static readonly Color StainLow = new Color32(0x14, 0x12, 0x10, 255);
        static readonly Color StainHigh = new Color32(0x2C, 0x27, 0x38, 255);
        static readonly Color WispLow = new Color32(0x5B, 0x51, 0x70, 255);    // lighter than the stain, so they read over it
        static readonly Color WispHigh = new Color32(0x7D, 0x85, 0x84, 255);
        static readonly Color DeadLow = new Color32(0x3F, 0x3E, 0x3B, 255);     // withered ground round a focus
        static readonly Color DeadHigh = new Color32(0x6E, 0x6C, 0x66, 255);
        static Mesh _quad;

        BrumaArea _area;
        float _life, _age, _density, _radius;
        MaterialPropertyBlock _mpb;

        Transform[] _stain;
        MeshRenderer[] _stainR;
        Vector3[] _stainPos;
        float[] _stainSize;

        Transform[] _wisp;
        MeshRenderer[] _wispR;
        Vector3[] _wispFrom;
        float[] _wispAge, _wispLife, _wispSize, _wispSway;

        public void Begin(BrumaArea area, float seconds, Material material, float radius, float density)
        {
            _area = area;
            _life = Mathf.Max(1f, seconds);
            _density = density;
            _radius = radius;
            _mpb = new MaterialPropertyBlock();

            // the stain: one big blob in the middle and smaller ones around it
            int ns = Mathf.Clamp(Mathf.RoundToInt(3 + radius * 1.2f), 4, 9);
            _stain = new Transform[ns];
            _stainR = new MeshRenderer[ns];
            _stainPos = new Vector3[ns];
            _stainSize = new float[ns];
            for (int i = 0; i < ns; i++)
            {
                float a = (i + Random.value * 0.7f) / ns * Mathf.PI * 2f;
                float d = i == 0 ? 0f : radius * Random.Range(0.35f, 0.7f);
                _stainPos[i] = new Vector3(Mathf.Cos(a) * d, 0.02f + 0.004f * i, Mathf.Sin(a) * d);
                _stainSize[i] = i == 0 ? radius * 1.3f : radius * Random.Range(0.55f, 0.95f);
                _stainR[i] = Piece("Mancha", material, StainLow, StainHigh, out _stain[i]);
                _stain[i].localRotation = Quaternion.Euler(90f, Random.value * 360f, 0f);
            }

            // the wisps: their number grows with the size of the cloud
            int nw = Mathf.Clamp(Mathf.RoundToInt(radius * 2.5f), 4, 12);
            _wisp = new Transform[nw];
            _wispR = new MeshRenderer[nw];
            _wispFrom = new Vector3[nw];
            _wispAge = new float[nw];
            _wispLife = new float[nw];
            _wispSize = new float[nw];
            _wispSway = new float[nw];
            for (int i = 0; i < nw; i++)
            {
                _wispR[i] = Piece("Voluta", material, WispLow, WispHigh, out _wisp[i]);
                Respawn(i);
                _wispAge[i] = Random.value * _wispLife[i];         // already at different moments
            }
        }

        static Mesh Quad()
        {
            if (_quad != null) return _quad;
            _quad = new Mesh { name = "Bruma Quad" };
            _quad.vertices = new[] { new Vector3(-0.5f, -0.5f, 0f), new Vector3(0.5f, -0.5f, 0f), new Vector3(0.5f, 0.5f, 0f), new Vector3(-0.5f, 0.5f, 0f) };
            _quad.uv = new[] { new Vector2(0f, 0f), new Vector2(1f, 0f), new Vector2(1f, 1f), new Vector2(0f, 1f) };
            _quad.triangles = new[] { 0, 2, 1, 0, 3, 2 };
            _quad.RecalculateBounds();
            return _quad;
        }

        MeshRenderer Piece(string name, Material material, Color low, Color high, out Transform t)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = Quad();
            var r = go.AddComponent<MeshRenderer>();
            if (material != null) r.sharedMaterial = material;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.GetPropertyBlock(_mpb);
            _mpb.SetFloat(SeedId, Random.value * 50f);
            _mpb.SetColor(ColorId, low);
            _mpb.SetColor(Color2Id, high);
            _mpb.SetFloat(FadeId, 1f);
            r.SetPropertyBlock(_mpb);
            t = go.transform;
            return r;
        }

        /// <summary>
        /// For the foci that do not go away (Stage5, 2026-12-24): around the stain the ground withers (grey-brown
        /// blobs a little wider than the stain) and dark veins run out from the middle, so a focus reads as a sick
        /// place on that ground and not as a round stain dropped on any ground. Static pieces, drawn like the stain.
        /// </summary>
        public void AddFocusGround(int seed)
        {
            var rng = new System.Random(seed);
            System.Func<float> R = () => (float)rng.NextDouble();
            var mat = _stainR != null && _stainR.Length > 0 ? _stainR[0].sharedMaterial : null;
            // the withered ring
            int nw = Mathf.Clamp(Mathf.RoundToInt(_radius * 1.3f), 5, 9);
            for (int i = 0; i < nw; i++)
            {
                float a = (i + R() * 0.8f) / nw * Mathf.PI * 2f;
                float d = _radius * (0.75f + 0.4f * R());
                Transform t;
                Piece("Suelo seco", mat, DeadLow, DeadHigh, out t);
                t.localPosition = new Vector3(Mathf.Cos(a) * d, 0.012f + 0.002f * i, Mathf.Sin(a) * d);
                float s = _radius * (0.55f + 0.35f * R());
                t.localScale = new Vector3(s * (1f + 0.5f * R()), s, 1f);
                t.localRotation = Quaternion.Euler(90f, R() * 360f, 0f);
            }
            // the veins: long thin blobs from the middle outwards, a little crooked
            int nv = Mathf.Clamp(Mathf.RoundToInt(_radius * 1.4f), 6, 10);
            for (int i = 0; i < nv; i++)
            {
                float a = (i + R() * 0.6f) / nv * Mathf.PI * 2f;
                float len = _radius * (0.8f + 0.6f * R());
                Vector3 dir = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                Transform t;
                Piece("Vena", mat, StainLow, StainHigh, out t);
                t.localPosition = dir * (len * 0.55f) + Vector3.up * (0.024f + 0.001f * i);
                t.localScale = new Vector3(len, _radius * (0.12f + 0.08f * R()), 1f);
                // the quad lies flat (x along the vein): yaw so its x runs along dir
                t.localRotation = Quaternion.Euler(0f, -a * Mathf.Rad2Deg, 0f) * Quaternion.Euler(90f, 0f, 0f);
            }
        }

        void Respawn(int i)
        {
            float a = Random.value * Mathf.PI * 2f;
            float d = Mathf.Sqrt(Random.value) * _radius * 0.6f;
            _wispFrom[i] = new Vector3(Mathf.Cos(a) * d, 0.15f, Mathf.Sin(a) * d);
            _wispAge[i] = 0f;
            _wispLife[i] = Random.Range(2.2f, 3.6f);
            _wispSize[i] = Random.Range(0.55f, 0.95f) * Mathf.Clamp(_radius / 3f, 0.7f, 1.3f);
            _wispSway[i] = Random.value * 10f;
            _wispR[i].GetPropertyBlock(_mpb);
            _mpb.SetFloat(SeedId, Random.value * 50f);
            _wispR[i].SetPropertyBlock(_mpb);
        }

        void Update()
        {
            float dt = Time.deltaTime;
            _age += dt;
            float t = _age / _life;
            if (t >= 1f)
            {
                Destroy(gameObject);
                return;
            }
            float fade = t < 0.4f ? 1f : 1f - (t - 0.4f) / 0.6f;
            if (_area != null) _area.SetDensity(_density * fade);

            // the stain shrinks a little and thins out through the dither as the cloud goes
            float k = Mathf.Lerp(0.55f, 1f, fade);
            for (int i = 0; i < _stain.Length; i++)
            {
                _stain[i].localPosition = new Vector3(_stainPos[i].x * k, _stainPos[i].y, _stainPos[i].z * k);
                float s = _stainSize[i] * k;
                _stain[i].localScale = new Vector3(s, s, 1f);
                SetFade(_stainR[i], Mathf.Min(1f, fade * 1.15f));
            }

            // wisps: rise about a metre while they swell, sway and thin out; start again from the stain
            var cam = Camera.main;
            Quaternion face = cam != null ? cam.transform.rotation : Quaternion.Euler(30f, 45f, 0f);
            for (int i = 0; i < _wisp.Length; i++)
            {
                _wispAge[i] += dt;
                if (_wispAge[i] >= _wispLife[i])
                {
                    if (fade < 0.15f) { _wisp[i].gameObject.SetActive(false); continue; }
                    Respawn(i);
                }
                float w = _wispAge[i] / _wispLife[i];
                float sway = Mathf.Sin(_wispSway[i] + _age * 1.3f) * 0.12f;
                _wisp[i].localPosition = _wispFrom[i] + new Vector3(sway, 0.9f * w, sway * 0.5f) * Mathf.Lerp(0.6f, 1f, fade);
                float s = _wispSize[i] * (0.6f + 0.6f * w) * Mathf.Lerp(0.6f, 1f, fade);
                _wisp[i].localScale = new Vector3(s, s * 0.8f, s);
                _wisp[i].rotation = face;
                // in fast, out slow; thinner the higher it goes
                float life = w < 0.2f ? w / 0.2f : 1f - (w - 0.2f) / 0.8f;
                SetFade(_wispR[i], life * fade);
            }
        }

        void SetFade(MeshRenderer r, float value)
        {
            r.GetPropertyBlock(_mpb);
            _mpb.SetFloat(FadeId, Mathf.Clamp01(value));
            r.SetPropertyBlock(_mpb);
        }
    }
}
