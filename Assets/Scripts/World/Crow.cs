using System.Collections.Generic;
using BrumaPx.Audio;
using BrumaPx.Characters;
using BrumaPx.Combat;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// Sends crows down to the bodies (Corpse): a few seconds after a death, if the hero is not standing over it,
    /// one crow may glide in (often by day, seldom at night), never more than MaxCrows at once. The crow sprite is
    /// rendered in Blender (tools/blender/cuervo_build.py, Resources/Actors/Cuervo); without it there are no crows.
    /// </summary>
    public static class CrowFlock
    {
        public const int MaxCrows = 3;
        static float _tick;
        static ActorSpriteConfig _cfg;
        static bool _looked;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _tick = 0f; _cfg = null; _looked = false; }

        public static void Tick(float dt)
        {
            _tick -= dt;
            if (_tick > 0f) return;
            _tick = 1f;
            if (Crow.AtBodies >= MaxCrows || Corpse.All.Count == 0) return;
            if (!_looked) { _cfg = ActorSpriteConfig.Load("Cuervo"); _looked = true; }
            if (_cfg == null || _cfg.set == null || _cfg.material == null) return;
            var hero = DioramaHeroCache.Hero;
            float now = Time.time;
            Vector4 tone = Shader.GetGlobalVector("_PP_Tone");
            bool night = (tone.x + tone.y + tone.z) / 3f < 0.45f;
            for (int i = 0; i < Corpse.All.Count; i++)
            {
                var c = Corpse.All[i];
                if (c == null || c.crowDone || now < c.crowAt || c.Fading) continue;
                Vector3 p = c.transform.position;
                if (Mathf.Abs(p.y) > 0.3f) { c.crowDone = true; continue; }      // cellars and caves: no sky
                if (hero != null)
                {
                    Vector3 d = hero.position - p;
                    d.y = 0f;
                    if (d.magnitude < 7f)
                    {
                        c.crowAt = now + 4f;
                        if (++c.crowTries > 6) c.crowDone = true;
                        continue;
                    }
                }
                c.crowDone = true;
                if (Random.value > (night ? 0.25f : 0.7f)) continue;
                Crow.Spawn(_cfg, c);
                if (Crow.AtBodies >= MaxCrows) return;
            }
        }
    }

    /// <summary>
    /// A crow: glides down to a body, pecks and looks about, hops now and then, and flies off when the hero comes
    /// near, when something makes a noise or a blow lands close by, or when the body goes. A perched crow
    /// (PerchedCrows) sits on a post or a roof instead: preens, turns about and caws, and flies off the same way.
    /// It caws now and then (sfx_cuervo) and beats its wings as it takes off (sfx_aleteo).
    /// </summary>
    public sealed class Crow : MonoBehaviour
    {
        public static readonly List<Crow> All = new List<Crow>();

        /// <summary>Crows at the bodies (the perched ones do not count against CrowFlock.MaxCrows).</summary>
        public static int AtBodies
        {
            get { int n = 0; for (int i = 0; i < All.Count; i++) if (All[i]._perch == null && !All[i]._watch) n++; return n; }
        }

        enum S { Arrive, Ground, Leave }

        const float FlyIn = 6f, FleeRadius = 4.5f, PerchFleeRadius = 5.5f, NoiseRadius = 7f;

        DioramaSprite _sprite;
        Corpse _corpse;
        Vector3 _from, _land, _hopFrom, _hopTo, _fleeDir;
        S _state;
        float _t, _dur, _yaw, _clipLeft, _hopIn, _hop = -1f, _fleeSpeed;
        bool _pecking;
        Camera _cam;
        PerchedCrows.Perch _perch;
        float _cawIn;

        public static Crow Spawn(ActorSpriteConfig cfg, Corpse corpse)
        {
            Vector3 c = corpse.transform.position;
            float a = Random.Range(0f, Mathf.PI * 2f);
            Vector3 land = c + new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * Random.Range(0.45f, 0.75f);
            land.y = c.y;
            float b = Random.Range(0f, Mathf.PI * 2f);
            Vector3 from = land + new Vector3(Mathf.Cos(b), 0f, Mathf.Sin(b)) * 13f + Vector3.up * 6f;

            var go = new GameObject("Cuervo");
            go.transform.position = from;
            var crow = go.AddComponent<Crow>();
            crow._corpse = corpse;
            crow._from = from;
            crow._land = land;
            var sg = new GameObject("Sprite");
            sg.transform.SetParent(go.transform, false);
            crow._sprite = sg.AddComponent<DioramaSprite>();
            crow._sprite.set = cfg.set;
            crow._sprite.material = cfg.material;
            crow._sprite.shadowMaterial = cfg.shadowMaterial;
            if (cfg.set.ClipsHaveSheets) crow._sprite.UseClipSheets();
            else crow._sprite.SetLayers(cfg.set.layers);
            return crow;
        }

        /// <summary>A crow on a perch: already there (out of sight), or gliding in to it.</summary>
        public static Crow SpawnPerched(ActorSpriteConfig cfg, PerchedCrows.Perch perch, Vector3 at, bool glide)
        {
            float b = Random.Range(0f, Mathf.PI * 2f);
            Vector3 from = glide ? at + new Vector3(Mathf.Cos(b), 0f, Mathf.Sin(b)) * 13f + Vector3.up * 5f : at;
            var go = new GameObject("Cuervo posado");
            go.transform.position = from;
            var crow = go.AddComponent<Crow>();
            crow._perch = perch;
            crow._from = from;
            crow._land = at;
            var sg = new GameObject("Sprite");
            sg.transform.SetParent(go.transform, false);
            crow._sprite = sg.AddComponent<DioramaSprite>();
            crow._sprite.set = cfg.set;
            crow._sprite.material = cfg.material;
            crow._sprite.shadowMaterial = null;          // up on a post or a roof: no shadow on the ground under it
            if (cfg.set.ClipsHaveSheets) crow._sprite.UseClipSheets();
            else crow._sprite.SetLayers(cfg.set.layers);
            if (!glide) crow._startOnPerch = true;
            return crow;
        }

        bool _startOnPerch;
        bool _watch;
        float _watchLeft;

        /// <summary>The doctor's crow (NpcFate.MedicoWatch): glides down near the hero, stares at him and caws once.</summary>
        public static Crow SpawnWatcher(ActorSpriteConfig cfg, Vector3 at, float stay)
        {
            float b = Random.Range(0f, Mathf.PI * 2f);
            Vector3 from = at + new Vector3(Mathf.Cos(b), 0f, Mathf.Sin(b)) * 14f + Vector3.up * 6f;
            var go = new GameObject("Cuervo del médico");
            go.transform.position = from;
            var crow = go.AddComponent<Crow>();
            crow._from = from;
            crow._land = at;
            crow._watch = true;
            crow._watchLeft = stay;
            var sg = new GameObject("Sprite");
            sg.transform.SetParent(go.transform, false);
            crow._sprite = sg.AddComponent<DioramaSprite>();
            crow._sprite.set = cfg.set;
            crow._sprite.material = cfg.material;
            crow._sprite.shadowMaterial = cfg.shadowMaterial;
            if (cfg.set.ClipsHaveSheets) crow._sprite.UseClipSheets();
            else crow._sprite.SetLayers(cfg.set.layers);
            return crow;
        }

        public bool Watching { get { return _watch && _state == S.Ground; } }

        /// <summary>Gone without a sound (the hero walked far away).</summary>
        public void Vanish()
        {
            _perch = null;
            Destroy(gameObject);
        }

        void OnEnable()
        {
            All.Add(this);
            NoiseBus.Noise += OnNoise;
            Health.AnyDamaged += OnBlow;
        }

        void OnDisable()
        {
            if (_perch != null) { PerchedCrows.Released(_perch, _state == S.Leave); _perch = null; }
            All.Remove(this);
            NoiseBus.Noise -= OnNoise;
            Health.AnyDamaged -= OnBlow;
        }

        void Start()
        {
            _state = S.Arrive;
            _dur = Mathf.Max(1.2f, (_land - _from).magnitude / FlyIn);
            _hopIn = Random.Range(5f, 9f);
            _cawIn = _watch ? _dur + 1.4f : Random.Range(2f, 12f);    // the watcher caws once it has landed
            if (_startOnPerch)
            {
                _state = S.Ground;
                transform.position = _land;
                _clipLeft = Random.Range(0.6f, 1.6f);
                Face(Quaternion.Euler(0f, Random.Range(0f, 360f), 0f) * Vector3.forward);
            }
        }

        void Caw(float volume)
        {
            var am = AudioManager.Instance;
            if (am == null) return;
            var hero = DioramaHeroCache.Hero;
            if (hero != null && (hero.position - transform.position).sqrMagnitude > 30f * 30f) return;
            am.Play("sfx_cuervo", transform.position, volume, AudioChannel.Efectos, 0.08f, 0.2f);
        }

        void OnNoise(Vector3 pos, float radius)
        {
            if (_state == S.Leave) return;
            Vector3 d = pos - transform.position;
            d.y = 0f;
            if (d.magnitude < Mathf.Max(NoiseRadius, radius)) Leave(pos);
        }

        void OnBlow(Health h, float amount, Vector2 dir)
        {
            if (_state == S.Leave || h == null) return;
            Vector3 d = h.transform.position - transform.position;
            d.y = 0f;
            if (d.magnitude < 6f) Leave(h.transform.position);
        }

        void Leave(Vector3 away)
        {
            if (_state == S.Leave) return;
            _state = S.Leave;
            _t = 0f;
            var am = AudioManager.Instance;
            if (am != null && DioramaHeroCache.Hero != null && (DioramaHeroCache.Hero.position - transform.position).sqrMagnitude < 30f * 30f)
                am.Play("sfx_aleteo", transform.position, 0.7f, AudioChannel.Efectos, 0.08f, 0.15f);
            if (Random.value < 0.75f) Caw(0.75f);
            Vector3 d = transform.position - away;
            d.y = 0f;
            if (d.sqrMagnitude < 0.01f) d = new Vector3(Random.Range(-1f, 1f), 0f, Random.Range(-1f, 1f));
            d.Normalize();
            float turn = Random.Range(-35f, 35f);
            _fleeDir = Quaternion.Euler(0f, turn, 0f) * d;
            _fleeSpeed = 2f;
            _hop = -1f;
        }

        void Face(Vector3 dir)
        {
            dir.y = 0f;
            if (dir.sqrMagnitude > 1e-5f) _yaw = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg;
            if (_cam == null) _cam = Camera.main;
            float camYaw = _cam != null ? _cam.transform.eulerAngles.y : 45f;
            if (_sprite != null && _sprite.set != null) _sprite.direction = CharacterLayerSet.ViewFor(_yaw - camYaw, _sprite.set.views);
        }

        void Update()
        {
            if (_sprite == null) { Destroy(gameObject); return; }
            float dt = Time.deltaTime;
            _t += dt;
            var hero = DioramaHeroCache.Hero;

            if (_state != S.Leave)
            {
                if (_watch)
                {
                    if (_state == S.Ground) _watchLeft -= dt;
                    if (_watchLeft <= 0f) Leave(hero != null ? hero.position : transform.position);
                }
                else if (_perch == null && (_corpse == null || _corpse.Fading)) Leave(transform.position + Random.insideUnitSphere);
                else if (_perch != null && _perch.Unsafe) Leave(hero != null ? hero.position : transform.position);
                else if (hero != null)
                {
                    Vector3 d = hero.position - transform.position;
                    d.y = 0f;
                    if (d.magnitude < (_perch != null ? PerchFleeRadius : FleeRadius)) Leave(hero.position);
                }
                // a caw now and then, seldom at night
                _cawIn -= dt;
                if (_cawIn <= 0f && _state == S.Ground)
                {
                    Vector4 tone = Shader.GetGlobalVector("_PP_Tone");
                    bool night = (tone.x + tone.y + tone.z) / 3f < 0.45f;
                    _cawIn = Random.Range(7f, 20f) * (night ? 2.5f : 1f);
                    Caw(0.55f);
                }
            }

            switch (_state)
            {
                case S.Arrive:
                {
                    float u = Mathf.Clamp01(_t / _dur);
                    float e = 1f - (1f - u) * (1f - u);
                    Vector3 p = Vector3.Lerp(_from, _land, e);
                    p.y = _land.y + (_from.y - _land.y) * (1f - u) * (1f - u);     // glides in, drops at the end
                    Face(_land - _from);
                    transform.position = p;
                    _sprite.Play("fly", u > 0.8f ? 0.6f : 1f, false);
                    if (u >= 1f) { _state = S.Ground; _t = 0f; _clipLeft = Random.Range(0.6f, 1.4f); _pecking = false; }
                    break;
                }
                case S.Ground:
                {
                    if (_hop >= 0f)
                    {
                        _hop += dt / 0.28f;
                        float k = Mathf.Clamp01(_hop);
                        Vector3 p = Vector3.Lerp(_hopFrom, _hopTo, k);
                        p.y = _hopFrom.y + Mathf.Sin(k * Mathf.PI) * 0.14f;
                        transform.position = p;
                        _sprite.Play("fly", 1.4f, false);
                        if (k >= 1f) { _hop = -1f; _clipLeft = Random.Range(0.8f, 1.6f); _pecking = false; }
                        break;
                    }
                    _hopIn -= dt;
                    if (_hopIn <= 0f && _corpse != null && _perch == null)
                    {
                        _hopIn = Random.Range(5f, 10f);
                        Vector3 c = _corpse.transform.position;
                        float a = Random.Range(0f, Mathf.PI * 2f);
                        _hopFrom = transform.position;
                        _hopTo = c + new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * Random.Range(0.4f, 0.75f);
                        _hopTo.y = _hopFrom.y;
                        Face(_hopTo - _hopFrom);
                        _hop = 0f;
                        break;
                    }
                    _clipLeft -= dt;
                    if (_clipLeft <= 0f)
                    {
                        _pecking = !_pecking;
                        _clipLeft = _pecking ? Random.Range(1.2f, 2.6f) : Random.Range(1.0f, 2.4f);
                        if (_corpse != null)
                        {
                            // pecks facing the body, looks about otherwise
                            Vector3 to = _corpse.transform.position - transform.position;
                            if (!_pecking) to = Quaternion.Euler(0f, Random.Range(-120f, 120f), 0f) * to;
                            Face(to);
                        }
                        else if (_perch != null)
                        {
                            // on a perch it preens (the peck clip, shorter) and looks about
                            if (_pecking) _clipLeft *= 0.6f;
                            else Face(Quaternion.Euler(0f, Random.Range(0f, 360f), 0f) * Vector3.forward);
                        }
                    }
                    if (_watch && hero != null) { _pecking = false; Face(hero.position - transform.position); }
                    _sprite.Play(_pecking ? "peck" : "idle", 1f, false);
                    break;
                }
                case S.Leave:
                {
                    _fleeSpeed = Mathf.Min(8f, _fleeSpeed + 10f * dt);
                    transform.position += _fleeDir * (_fleeSpeed * dt) + Vector3.up * (3.2f * dt);
                    Face(_fleeDir);
                    _sprite.Play("fly", 1.5f, false);
                    if (_t > 3.5f) Destroy(gameObject);
                    break;
                }
            }
        }
    }
}
