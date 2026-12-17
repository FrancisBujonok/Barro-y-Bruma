using BrumaPx.Audio;
using BrumaPx.Player;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Combat
{
    /// <summary>
    /// The Rey Sapo's second phase (below half health). MapWorld adds it to the boss.
    /// - Furia: the first time he drops below half he roars and bursts a ring of Bruma; from then on he bites faster.
    /// - Salto: from 3.5 to 9 m he crouches and jumps at where the hero stood; landing hurts everything within 3 m
    ///   and leaves a puddle of Bruma. Rolling out of the ring or through the landing avoids it.
    /// - Lengua: from 2.6 to 5.2 m the tongue lashes 2.5 m straight ahead. If it catches the hero it drags him to
    ///   the mouth and the bite follows at once; a roll or a blow on the toad (the tongue) frees him. A raised guard
    ///   facing him stops the tongue.
    /// The sprite shows the move through <see cref="Clip"/> and <see cref="Frame"/> (ActorSpriteDriver, Boss mode).
    /// </summary>
    [RequireComponent(typeof(EnemyBrain))]
    [DisallowMultipleComponent]
    public sealed class ReySapoBoss : MonoBehaviour, IBossMoves
    {
        [Range(0.1f, 0.9f)] public float phase2Below = 0.5f;
        [Tooltip("How much faster the bite comes in the second phase.")]
        public float phase2Tempo = 1.35f;
        [Tooltip("Shortest time between two moves, so the bite still has its turn.")]
        public float moveGap = 2.5f;

        [Header("Furia")]
        public float rageTime = 1.4f;
        public float rageCloudRadius = 4f;

        [Header("Salto")]
        public float hopMin = 3.5f, hopMax = 9f, hopReach = 7f;
        public float hopCooldown = 6f;
        public float crouchTime = 0.45f, airTime = 0.7f, landTime = 0.55f;
        public float slamRadius = 3f, slamDamage = 28f;
        public float splashRadius = 3f, splashSeconds = 9f, splashDensity = 0.8f;

        [Header("Lengua")]
        public float tongueMin = 2.6f, tongueMax = 5.2f;
        public float tongueLength = 2.5f;
        [Tooltip("From the toad's centre to its lips.")]
        public float mouthAhead = 1.0f;
        public float tongueWidth = 0.55f;
        [Tooltip("How fast it creeps towards the hero while it winds up the tongue.")]
        public float creepSpeed = 2.6f;
        public float tongueCooldown = 5f;
        public float windupTime = 0.7f, lashTime = 0.25f, retractTime = 0.45f;
        [Tooltip("The tongue holds still this long before it pulls: the hero's moment to react.")]
        public float stickTime = 0.25f;
        public float pullSpeed = 2.5f, pullMax = 1.6f;
        [Tooltip("A swing of the hero that lasts this long while held cuts the tongue (it lands on the tongue, wherever he stands).")]
        public float cutSwing = 0.15f;
        [Tooltip("Where the pulled hero ends up, from the toad's centre.")]
        public float pullTo = 1.7f;
        public float guardedDamage = 8f;

        enum Move { None, Rage, Hop, Tongue }
        enum Tongue { Windup, Lash, Pull, Retract }

        EnemyBrain _brain;
        Health _health;
        EnemyTraits _traits;
        DioramaHero _hero;
        Move _move;
        Tongue _tp;
        float _t, _tpT, _hopCd, _tongueCd, _gap, _swing;
        bool _rageDue, _rageDone, _landed, _cloudDone, _grabbing, _freed;
        Vector3 _from, _to;

        /// <summary>Clip the sprite must hold while a move runs.</summary>
        public string Clip { get; private set; }
        /// <summary>Frame of <see cref="Clip"/>; -1 when no move runs.</summary>
        public int Frame { get; private set; } = -1;
        /// <summary>The hero is held by the tongue.</summary>
        public bool Grabbing { get { return _grabbing; } }
        public bool PhaseTwo { get { return _health != null && !_health.IsDead && _health.Current < _health.max * phase2Below; } }

        public static ReySapoBoss Attach(GameObject boss)
        {
            if (boss == null || boss.GetComponent<EnemyBrain>() == null) return null;
            var b = boss.GetComponent<ReySapoBoss>();
            return b != null ? b : boss.AddComponent<ReySapoBoss>();
        }

        void Awake()
        {
            _brain = GetComponent<EnemyBrain>();
            _health = GetComponent<Health>();
            _traits = GetComponent<EnemyTraits>();
            _health.Damaged += OnDamaged;
            _brain.Respawned += OnRespawned;
        }

        void OnDestroy()
        {
            if (_health != null) _health.Damaged -= OnDamaged;
            if (_brain != null) _brain.Respawned -= OnRespawned;
            Release();
        }

        void Update()
        {
            float dt = Time.deltaTime;
            _hopCd -= dt;
            _tongueCd -= dt;
            _gap -= dt;
        }

        void OnDamaged(float amount, Vector2 dir)
        {
            if (_grabbing) _freed = true;       // the blow lands on the tongue
            if (!_rageDone && PhaseTwo) _rageDue = true;
        }

        void OnRespawned()
        {
            Cancel();
            _rageDue = _rageDone = false;
            _brain.attackTempo = 1f;
            _hopCd = _tongueCd = _gap = 0f;
        }

        // ---------------------------------------------------------------------------- IBossMoves

        public bool TryStart(Vector3 toHero, float dist)
        {
            if (_move != Move.None || _brain.HeroDead) return false;
            if (_rageDue)
            {
                Begin(Move.Rage);
                return true;
            }
            if (!PhaseTwo || _gap > 0f) return false;
            bool hop = _hopCd <= 0f && dist >= hopMin && dist <= hopMax;
            bool tongue = _tongueCd <= 0f && dist >= tongueMin && dist <= tongueMax;
            if (!hop && !tongue) return false;
            if (hop && tongue) { if (Random.value < 0.5f) hop = false; else tongue = false; }
            Begin(hop ? Move.Hop : Move.Tongue);
            return true;
        }

        public bool Tick(float dt)
        {
            dt = Mathf.Min(dt, 0.05f);
            _t += dt;
            switch (_move)
            {
                case Move.Rage: return TickRage();
                case Move.Hop: return TickHop(dt);
                case Move.Tongue: return TickTongue(dt);
            }
            return false;
        }

        public void Cancel()
        {
            Release();
            _move = Move.None;
            Frame = -1;
        }

        void Begin(Move m)
        {
            _move = m;
            _t = 0f;
            _landed = _cloudDone = false;
            _grabbing = _freed = false;
            _hero = _brain.Hero != null ? _brain.Hero.GetComponent<DioramaHero>() : null;
            Vector3 toHero = _brain.Hero != null ? Flat(_brain.Hero.position - transform.position) : transform.forward;
            if (m == Move.Rage)
            {
                _rageDue = false;
                _rageDone = true;
                _brain.attackTempo = phase2Tempo;
                Say("en_sapo_despertar", 1f);
            }
            else if (m == Move.Hop)
            {
                _brain.TurnTo(toHero);
                _from = transform.position;
                Vector3 d = toHero;
                if (d.magnitude > hopReach) d = d.normalized * hopReach;
                _to = _from + d;
                Say("en_sapo_agacharse", 0.9f);
            }
            else
            {
                _brain.TurnTo(toHero);
                _tp = Tongue.Windup;
                _tpT = 0f;
                Say("en_sapo_ataque", 0.9f);
            }
            Show(m == Move.Hop ? "hop" : "tongue", m == Move.Rage ? 1 : 0);
        }

        void End(float cooldown, ref float which)
        {
            which = cooldown;
            _gap = moveGap;
            _move = Move.None;
            Frame = -1;
        }

        void Show(string clip, int frame)
        {
            Clip = clip;
            Frame = frame;
        }

        // ---------------------------------------------------------------------------- furia

        bool TickRage()
        {
            Show("tongue", _t < 0.3f ? 1 : (_t < rageTime - 0.25f ? 2 : 1));
            if (!_cloudDone && _t > 0.35f)
            {
                _cloudDone = true;
                Splash(rageCloudRadius, 12f, 0.7f);
                NoiseBus.Emit(transform.position, 14f);
            }
            if (_t < rageTime) return true;
            float none = 0f;
            End(0f, ref none);
            _gap = 0.8f;
            return false;
        }

        // ---------------------------------------------------------------------------- salto

        bool TickHop(float dt)
        {
            float air0 = crouchTime, air1 = crouchTime + airTime;
            if (_t < air0)
            {
                Show("hop", _t < air0 * 0.45f ? 0 : 1);
                return true;
            }
            if (_t < air1)
            {
                float k = Mathf.Clamp01((_t - air0) / airTime);
                Vector3 want = Vector3.Lerp(_from, _to, Mathf.SmoothStep(0f, 1f, k));
                _brain.FlyBy(Flat(want - transform.position));
                Show("hop", k < 0.2f ? 2 : (k < 0.5f ? 3 : (k < 0.78f ? 4 : 5)));
                return true;
            }
            if (!_landed)
            {
                _landed = true;
                _brain.MoveBy(Vector3.zero);    // landed on a rock: pushed off it
                Land();
                if (_move != Move.Hop) return false;   // a parry stopped it
            }
            Show("hop", _t < air1 + 0.25f ? 6 : 7);
            if (_t < air1 + landTime) return true;
            End(hopCooldown, ref _hopCd);
            return false;
        }

        void Land()
        {
            Vector3 p = transform.position;
            Say("en_sapo_aterrizaje", 1f);
            NoiseBus.Emit(p, 12f);
            Splash(splashRadius, splashSeconds, splashDensity);
            if (_brain.Hero != null && !_brain.HeroDead && Flat(_brain.Hero.position - p).magnitude <= slamRadius)
                _brain.HitHero(slamDamage, p);
        }

        // ---------------------------------------------------------------------------- lengua

        bool TickTongue(float dt)
        {
            _tpT += dt;
            Transform h = _brain.Hero;
            switch (_tp)
            {
                case Tongue.Windup:
                    if (h != null)
                    {
                        Vector3 to = Flat(h.position - transform.position);
                        _brain.TurnToward(to, 140f, dt);
                        // creeps in while it winds up, so the tongue starts within reach
                        if (to.magnitude > mouthAhead + tongueLength - 0.2f)
                            _brain.MoveBy(transform.forward * creepSpeed * dt);
                    }
                    Show("tongue", _tpT < windupTime * 0.4f ? 1 : 2);
                    if (_tpT >= windupTime) Next(Tongue.Lash, "en_sapo_lengua");
                    return true;

                case Tongue.Lash:
                {
                    float k = Mathf.Clamp01(_tpT / lashTime);
                    Show("tongue", k < 0.5f ? 3 : 4);
                    if (h != null && !_brain.HeroDead && Caught(h.position, Mathf.Lerp(0.5f, 1f, k)))
                    {
                        if (Guarded(h))
                        {
                            _brain.HitHero(guardedDamage, transform.position);
                            if (_move != Move.Tongue) return false;
                            Next(Tongue.Retract, null);
                            return true;
                        }
                        Grab();
                        Next(Tongue.Pull, "en_sapo_agarre");
                        return true;
                    }
                    if (_tpT >= lashTime) Next(Tongue.Retract, null);
                    return true;
                }

                case Tongue.Pull:
                    return TickPull(dt);

                default:
                    Show("tongue", _tpT < 0.12f ? 5 : (_tpT < retractTime * 0.6f ? 6 : 7));
                    if (_tpT < retractTime) return true;
                    End(tongueCooldown, ref _tongueCd);
                    return false;
            }
        }

        void Next(Tongue t, string sound)
        {
            _tp = t;
            _tpT = 0f;
            if (sound != null) Say(sound, 1f);
        }

        // The hero is on the tongue's line: in front, not to the side, within what has come out so far,
        // and not in the middle of a roll.
        bool Caught(Vector3 heroPos, float out01)
        {
            Vector3 d = Flat(heroPos - transform.position);
            float along = Vector3.Dot(d, transform.forward);
            float side = Mathf.Abs(Vector3.Dot(d, transform.right));
            if (along < 0.3f || along > mouthAhead + tongueLength * out01 + 0.3f || side > tongueWidth) return false;
            var f = _brain.HeroFight;
            return f == null || !f.IsDodging;
        }

        bool Guarded(Transform h)
        {
            var f = _brain.HeroFight;
            if (f == null || !f.IsGuarding) return false;
            Vector3 toBoss = Flat(transform.position - h.position).normalized;
            return Vector3.Dot(Flat(h.forward).normalized, toBoss) > 0.2f;
        }

        void Grab()
        {
            _grabbing = true;
            _freed = false;
            _swing = 0f;
            if (_brain.HeroFight != null) _brain.HeroFight.Held = true;
        }

        bool TickPull(float dt)
        {
            Transform h = _brain.Hero;
            var f = _brain.HeroFight;
            if (h == null || _brain.HeroDead) { Release(); Next(Tongue.Retract, null); return true; }
            _swing = f != null && f.IsAttacking ? _swing + dt : 0f;
            if (_freed || _swing >= cutSwing || (f != null && f.IsDodging))
            {
                // cut loose: the toad reels with its tongue hurt
                Release();
                Say("en_sapo_dano", 0.8f);
                _move = Move.None;
                Frame = -1;
                _tongueCd = tongueCooldown;
                _gap = moveGap;
                _brain.Reel(0.8f);
                return false;
            }
            if (_tpT < stickTime)
            {
                Show("tongue", 5);
                return true;
            }
            Vector3 mouth = transform.position + transform.forward * pullTo;
            Vector3 d = Flat(mouth - h.position);
            float step = pullSpeed * dt;
            Vector3 next = d.magnitude <= step ? mouth : h.position + d.normalized * step;
            if (_hero != null)
            {
                Vector2 r = _hero.ResolveMove(new Vector2(h.position.x, h.position.z), new Vector2(next.x, next.z), _hero.radius);
                next = new Vector3(r.x, h.position.y, r.y);
            }
            h.position = new Vector3(next.x, h.position.y, next.z);
            float dist = Flat(h.position - transform.position).magnitude;
            Show("tongue", dist > 2.6f ? 5 : (dist > 1.9f ? 6 : 7));
            if (dist > pullTo + 0.15f && _tpT < stickTime + pullMax) return true;

            // at the mouth: the bite comes at once
            Release();
            _move = Move.None;
            Frame = -1;
            _tongueCd = tongueCooldown;
            _gap = moveGap;
            _brain.AttackNow();
            return false;
        }

        void Release()
        {
            if (!_grabbing) return;
            _grabbing = false;
            if (_brain.HeroFight != null) _brain.HeroFight.Held = false;
        }

        // ---------------------------------------------------------------------------- shared

        void Splash(float radius, float seconds, float density)
        {
            var go = new GameObject("Charco de Bruma");
            go.transform.position = new Vector3(transform.position.x, 0f, transform.position.z);
            var area = go.AddComponent<BrumaArea>();
            area.Configure("Charco de Bruma", radius, density);
            go.AddComponent<BrumaCloud>().Begin(area, seconds, SplashMaterial(), radius, density);
        }

        static Material _splash;

        // The puddles are Bruma: the dark violet of the palette (#2c2738) on the same toon shader as the death cloud.
        Material SplashMaterial()
        {
            if (_splash != null) return _splash;
            Material src = _traits != null ? _traits.cloudMaterial : null;
            if (src == null) return null;
            _splash = new Material(src) { name = "Charco de Bruma (sapo)" };
            if (_splash.HasProperty("_BaseColor")) _splash.SetColor("_BaseColor", new Color(0.173f, 0.153f, 0.220f, 1f));
            return _splash;
        }

        void Say(string key, float volume)
        {
            var am = AudioManager.Instance;
            if (am == null || string.IsNullOrEmpty(key)) return;
            am.Play(key, transform.position + Vector3.up * 1.2f, volume, AudioChannel.Efectos, 0.05f, 0.1f);
        }

        static Vector3 Flat(Vector3 v)
        {
            v.y = 0f;
            return v;
        }
    }
}
