using BrumaPx.Combat;
using UnityEngine;

namespace BrumaPx.Characters
{
    /// <summary>
    /// Small touches that make a sprite character feel alive. ActorSpriteDriver adds it; none of it changes the game.
    /// - Hit shake: the sprite jumps a couple of pixels side to side for a moment when it takes a blow.
    /// - Startle: an enemy (or the boss) that finds the hero hops up a little before it charges.
    /// - Dust: a puff of mud when the Rey Sapo lands from his hop and when a body hits the ground.
    /// - Glance (NPC): now and then, with the hero away, the NPC turns its head to look around and back.
    /// Everything moves the sprite object only (the actor, its hitbox and its AI stay where they are) and keeps to
    /// whole render pixels, so the pixel art stays crisp.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ActorFlair : MonoBehaviour
    {
        // one render pixel is 1/20 of a unit (480 x 270 at 20 px per unit)
        const float Px = 0.05f;

        public float shakeTime = 0.16f;
        public float startleHeight = 0.22f, startleTime = 0.26f;
        public Vector2 glanceEvery = new Vector2(6f, 12f);
        public float glanceHold = 1.6f;
        public Material dustMaterial;

        Transform _sprite;
        ActorSpriteDriver.Mode _mode;
        EnemyBrain _brain;
        ReySapoBoss _boss;
        Health _health;
        float _shakeAt = -10f, _startleAt = -10f, _glanceIn, _glanceLeft;
        int _glanceDir;
        EnemyBrain.State _last;
        bool _dustDead;
        int _hopFrame = -1;

        /// <summary>Degrees the NPC is looking away from where it would face (0 most of the time).</summary>
        public float GlanceYaw { get { return _glanceLeft > 0f ? 45f * _glanceDir : 0f; } }

        public static ActorFlair Attach(GameObject go, Transform sprite, ActorSpriteDriver.Mode mode, Material dust)
        {
            var f = go.GetComponent<ActorFlair>();
            if (f == null) f = go.AddComponent<ActorFlair>();
            f._sprite = sprite;
            f._mode = mode;
            f.dustMaterial = dust;
            return f;
        }

        void Start()
        {
            _brain = GetComponent<EnemyBrain>();
            _boss = GetComponent<ReySapoBoss>();
            _health = GetComponent<Health>();
            if (_health != null) _health.Damaged += OnDamaged;
            if (_brain != null) _last = _brain.Current;
            _glanceIn = Random.Range(glanceEvery.x, glanceEvery.y);
        }

        void OnDestroy()
        {
            if (_health != null) _health.Damaged -= OnDamaged;
        }

        void OnDamaged(float amount, Vector2 dir)
        {
            if (amount > 0f) _shakeAt = Time.unscaledTime;
        }

        /// <summary>Called by ActorSpriteDriver for an NPC: whether the hero is close (it then never looks away).</summary>
        public void TickGlance(bool heroClose, bool busy)
        {
            if (heroClose || busy) { _glanceLeft = 0f; return; }
            if (_glanceLeft > 0f) { _glanceLeft -= Time.deltaTime; return; }
            _glanceIn -= Time.deltaTime;
            if (_glanceIn > 0f) return;
            _glanceIn = Random.Range(glanceEvery.x, glanceEvery.y);
            _glanceLeft = glanceHold * Random.Range(0.8f, 1.3f);
            _glanceDir = Random.value < 0.5f ? -1 : 1;
        }

        void Update()
        {
            if (_brain != null)
            {
                var s = _brain.Current;
                bool calm = _last == EnemyBrain.State.Idle || _last == EnemyBrain.State.Investigate || _last == EnemyBrain.State.Search;
                if (calm && s == EnemyBrain.State.Chase && !_brain.Dormant) _startleAt = Time.time;
                if (s == EnemyBrain.State.Dead && !_dustDead)
                {
                    _dustDead = true;
                    Dust(transform.position, _boss != null ? 2.4f : 0.9f, _boss != null ? 12 : 6, 0.45f);
                }
                if (s != EnemyBrain.State.Dead) _dustDead = false;
                _last = s;
            }
            if (_boss != null)
            {
                int f = _boss.Clip == "hop" ? _boss.Frame : -1;
                if (f == 6 && _hopFrame != 6) Dust(transform.position, 2.6f, 14, 0f);
                _hopFrame = f;
            }
        }

        void LateUpdate()
        {
            if (_sprite == null) return;
            Vector3 off = Vector3.zero;

            float ts = Time.unscaledTime - _shakeAt;
            if (ts >= 0f && ts < shakeTime)
            {
                // two pixels one way, one the other, then still
                int step = (int)(ts / shakeTime * 4f);
                float px = step == 0 ? 2f : step == 1 ? -2f : step == 2 ? 1f : 0f;
                var cam = Camera.main;
                Vector3 right = cam != null ? cam.transform.right : new Vector3(0.707f, 0f, -0.707f);
                right.y = 0f;
                off += right.normalized * (px * Px);
            }

            float tp = Time.time - _startleAt;
            if (tp >= 0f && tp < startleTime)
            {
                float h = Mathf.Sin(tp / startleTime * Mathf.PI) * startleHeight;
                off.y += Mathf.Round(h / Px) * Px;
            }

            _sprite.localPosition = off;
        }

        // ------------------------------------------------------------------------------------------- dust

        void Dust(Vector3 at, float radius, int count, float delay)
        {
            if (dustMaterial == null) return;
            var go = new GameObject("Polvo");
            go.transform.position = new Vector3(at.x, 0f, at.z);
            var b = go.AddComponent<DustBurst>();
            b.material = dustMaterial;
            b.radius = radius;
            b.count = count;
            b.delay = delay;
        }
    }

    /// <summary>A ring of mud puffs that spreads out from a point and settles (PPPuff, like the chimney smoke).</summary>
    public sealed class DustBurst : MonoBehaviour
    {
        public Material material;
        public float radius = 1f, delay;
        public int count = 8;
        public float life = 0.75f;

        static readonly int FadeId = Shader.PropertyToID("_Fade");
        static readonly int SeedId = Shader.PropertyToID("_Seed");
        static readonly int RingId = Shader.PropertyToID("_Ring");
        static readonly int ColorId = Shader.PropertyToID("_Color");
        static readonly int Color2Id = Shader.PropertyToID("_Color2");
        static Mesh _quad;

        Transform[] _t;
        MeshRenderer[] _r;
        Vector3[] _dir;
        float[] _size;
        float _age;
        MaterialPropertyBlock _mpb;

        static Mesh Quad()
        {
            if (_quad != null) return _quad;
            _quad = new Mesh { name = "Dust Quad" };
            _quad.vertices = new[] { new Vector3(-0.5f, -0.5f, 0f), new Vector3(0.5f, -0.5f, 0f), new Vector3(0.5f, 0.5f, 0f), new Vector3(-0.5f, 0.5f, 0f) };
            _quad.uv = new[] { new Vector2(0f, 0f), new Vector2(1f, 0f), new Vector2(1f, 1f), new Vector2(0f, 1f) };
            _quad.triangles = new[] { 0, 2, 1, 0, 3, 2 };
            _quad.RecalculateBounds();
            return _quad;
        }

        void Start()
        {
            _mpb = new MaterialPropertyBlock();
            _t = new Transform[count];
            _r = new MeshRenderer[count];
            _dir = new Vector3[count];
            _size = new float[count];
            for (int i = 0; i < count; i++)
            {
                var go = new GameObject("Bocanada");
                go.transform.SetParent(transform, false);
                go.AddComponent<MeshFilter>().sharedMesh = Quad();
                var r = go.AddComponent<MeshRenderer>();
                r.sharedMaterial = material;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = false;
                float a = (i + Random.value * 0.6f) / count * Mathf.PI * 2f;
                _dir[i] = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                _size[i] = Random.Range(0.45f, 0.75f) * Mathf.Clamp(radius / 2f, 0.6f, 1.4f);
                r.GetPropertyBlock(_mpb);
                _mpb.SetFloat(SeedId, Random.value * 50f);
                _mpb.SetFloat(RingId, 0f);
                // mud of the marsh: darker than the mist so it reads against it
                _mpb.SetColor(ColorId, new Color32(0x3D, 0x33, 0x2B, 255));
                _mpb.SetColor(Color2Id, new Color32(0x7A, 0x66, 0x50, 255));
                r.SetPropertyBlock(_mpb);
                _t[i] = go.transform;
                _r[i] = r;
                go.SetActive(false);
            }
        }

        void Update()
        {
            _age += Time.deltaTime;
            float t = (_age - delay) / life;
            if (t < 0f) return;
            if (t >= 1f) { Destroy(gameObject); return; }
            var cam = Camera.main;
            Quaternion face = cam != null ? cam.transform.rotation : Quaternion.Euler(30f, 45f, 0f);
            float spread = Mathf.Sqrt(t);
            for (int i = 0; i < _t.Length; i++)
            {
                if (!_t[i].gameObject.activeSelf) _t[i].gameObject.SetActive(true);
                _t[i].position = transform.position + _dir[i] * (radius * (0.35f + 0.65f * spread)) + Vector3.up * (0.15f + 0.35f * t);
                float s = _size[i] * (0.6f + 0.6f * spread);
                _t[i].localScale = new Vector3(s, s, s);
                _t[i].rotation = face;
                _r[i].GetPropertyBlock(_mpb);
                _mpb.SetFloat(FadeId, t < 0.4f ? 1f : 1f - (t - 0.4f) / 0.6f);
                _r[i].SetPropertyBlock(_mpb);
            }
        }
    }
}
