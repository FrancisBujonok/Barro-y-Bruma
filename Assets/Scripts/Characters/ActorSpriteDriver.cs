using BrumaPx.Atmosphere;
using BrumaPx.Combat;
using BrumaPx.Player;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Characters
{
    /// <summary>
    /// Shows an NPC or a boss as a sprite made in Blender. It hides the old primitives (they keep moving, nobody
    /// draws them) and picks view and clip from what already exists: the yaw of the object, EnemyBrain and Health
    /// for a boss, the hero's position for an NPC. MapWorld attaches it when it spawns the marker.
    /// Boss clips: idle, crawl, bite, death and, below <see cref="ActorSpriteConfig.phase2Below"/>, p2idle, crawl2,
    /// bite2. The bite follows the attack timer of the EnemyProfile frame by frame (sped up in the second phase).
    /// The Rey Sapo's own moves (ReySapoBoss: hop, tongue, roar) hold the frame the move asks for.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ActorSpriteDriver : MonoBehaviour
    {
        public enum Mode { Npc, Boss, Enemy }

        public ActorSpriteConfig config;
        public Mode mode;

        DioramaSprite _sprite;
        MeshRenderer _spriteRenderer;
        EnemyBrain _brain;
        EnemyTraits _traits;
        ReySapoBoss _boss;
        Health _health;
        ActorFlair _flair;
        Transform _lamp;
        float _faceYaw;
        float _speedNow;
        bool _wasHidden;
        Transform _hero;
        Camera _camera;
        Vector3 _lastPos;
        float _movingFor, _attackStart;
        bool _wasAttacking, _moving;
        bool _greeting, _ambientPlaying, _greetDone;
        float _greetTime, _ambientIn;

        public bool PhaseTwo
        {
            get { return _health != null && !_health.IsDead && _health.Current < _health.max * config.phase2Below; }
        }

        /// <summary>Gives the object the sprite called <paramref name="id"/> (Resources/Actors/id). Null if there is none.</summary>
        public static ActorSpriteDriver Attach(GameObject go, string id, Mode mode)
        {
            if (go == null) return null;
            var cfg = ActorSpriteConfig.Load(id);
            if (cfg == null || cfg.set == null || cfg.material == null) return null;
            var d = go.GetComponent<ActorSpriteDriver>();
            if (d == null) d = go.AddComponent<ActorSpriteDriver>();
            d.config = cfg;
            d.mode = mode;
            return d;
        }

        void Start()
        {
            if (config == null || config.set == null) { enabled = false; return; }
            _brain = GetComponent<EnemyBrain>();
            _traits = GetComponent<EnemyTraits>();
            _boss = GetComponent<ReySapoBoss>();
            _health = GetComponent<Health>();
            HideOldLook();

            var go = new GameObject("Sprite");
            go.transform.SetParent(transform, false);
            _sprite = go.AddComponent<DioramaSprite>();
            _sprite.set = config.set;
            _sprite.material = config.material;
            _sprite.shadowMaterial = config.shadowMaterial;
            if (config.set.ClipsHaveSheets) _sprite.UseClipSheets();
            else _sprite.SetLayers(config.set.layers);
            _lastPos = transform.position;
            _spriteRenderer = go.GetComponent<MeshRenderer>();
            if (_health != null) _health.Damaged += OnDamaged;
            SetUpExtras();
        }

        void OnDestroy()
        {
            if (_health != null) _health.Damaged -= OnDamaged;
        }

        void OnDamaged(float amount, Vector2 dir)
        {
            if (_sprite != null && amount > 0f) _sprite.Flash();
        }

        void SetUpExtras()
        {
            ScheduleAmbient();
            _flair = ActorFlair.Attach(gameObject, _sprite.transform, mode, config.dustMaterial);
            if (config.lamp)
            {
                var go = new GameObject("Farol");
                go.transform.SetParent(transform, false);
                var l = go.AddComponent<PixelLight>();
                l.offset = config.lampFollowsFacing ? Vector3.zero : config.lampOffset;
                if (config.lampFollowsFacing)
                {
                    _lamp = go.transform;
                    go.AddComponent<LanternGlow>();          // the glass glows at night
                }
                l.radius = config.lampRadius;
                l.color = config.lampColor;
                l.intensity = config.lampIntensity;
                l.flicker = 0.3f;
            }
            if (config.obstacleHalf.x > 0f && config.obstacleHalf.y > 0f)
            {
                var go = new GameObject("Obstaculo");
                go.transform.SetParent(transform, false);
                go.transform.position = transform.position + new Vector3(config.obstacleOffset.x, 0f, config.obstacleOffset.y);
                go.transform.rotation = Quaternion.identity;
                var o = go.AddComponent<WorldObstacle>();
                o.kind = WorldObstacle.Kind.Box;
                o.halfSize = config.obstacleHalf;
            }
        }

        void ScheduleAmbient()
        {
            _ambientIn = Random.Range(config.ambientEvery.x, Mathf.Max(config.ambientEvery.x, config.ambientEvery.y));
        }

        // Only the primitives of the body go: auras, lights and particles stay.
        void HideOldLook()
        {
            if (_brain != null && _brain.body != null)
            {
                Hide(_brain.body);
                Hide(_brain.legL);
                Hide(_brain.legR);
                Hide(_brain.arms);
                return;
            }
            Hide(transform);
        }

        static void Hide(Transform t)
        {
            if (t == null) return;
            foreach (var r in t.GetComponentsInChildren<MeshRenderer>(true)) r.enabled = false;
            foreach (var r in t.GetComponentsInChildren<SkinnedMeshRenderer>(true)) r.enabled = false;
        }

        void FindHero()
        {
            if (_hero != null) return;
            var h = Object.FindFirstObjectByType<DioramaHero>();
            if (h == null) return;
            _hero = h.transform;
            _camera = h.sceneCamera;
        }

        void LateUpdate()
        {
            if (_sprite == null) return;
            FindHero();
            // A falling enemy tips its root over; the picture stays upright and animates the fall itself.
            _sprite.transform.rotation = Quaternion.identity;

            float dt = Mathf.Max(Time.deltaTime, 0.0001f);
            Vector3 v = transform.position - _lastPos;
            v.y = 0f;
            _lastPos = transform.position;
            _speedNow = v.magnitude / dt;
            bool movingNow = _speedNow > config.moveThreshold;
            _movingFor = movingNow ? 0.15f : Mathf.Max(0f, _movingFor - dt);
            _moving = _movingFor > 0f;

            if (mode == Mode.Boss) Boss();
            else if (mode == Mode.Enemy) Enemy();
            else Npc();
        }

        float CameraYaw()
        {
            var cam = _camera != null ? _camera : Camera.main;
            return cam != null ? cam.transform.eulerAngles.y : 45f;
        }

        void Face(float yaw)
        {
            _sprite.direction = CharacterLayerSet.ViewFor(yaw - CameraYaw(), _sprite.set.views);
            _faceYaw = yaw;
            if (_lamp != null) PlaceLamp();
        }

        // The lantern light follows the view the sprite shows (the facing snapped to its 8 views), with a small
        // sway while walking, so the pool sits where the lantern is drawn.
        void PlaceLamp()
        {
            float cam = CameraYaw();
            float step = 360f / Mathf.Max(1, _sprite.set.views);
            float shown = cam + Mathf.Round((_faceYaw - cam) / step) * step;
            Vector3 o = config.lampOffset;
            if (_moving) o.x += Mathf.Sin(Time.time * 6f) * 0.03f;
            _lamp.position = transform.position + Quaternion.Euler(0f, shown, 0f) * o;
        }

        /// <summary>Plays one of its own clips now, once (an NPC only; the woodcutter's fit after the doctor's flask).</summary>
        public bool PlayOnce(string clip)
        {
            if (_sprite == null || string.IsNullOrEmpty(clip) || !_sprite.HasClip(clip)) return false;
            _sprite.Play(clip, 1f, true);
            _ambientPlaying = true;
            return true;
        }

        void Npc()
        {
            float yaw = config.faceHero ? transform.eulerAngles.y : config.fixedYaw;
            float dist = float.MaxValue;
            if (_hero != null)
            {
                Vector3 d = _hero.position - transform.position;
                d.y = 0f;
                dist = d.magnitude;
                // during its own clip (the doctor's sample) it turns to the hero from further away,
                // so the action is shown instead of its back
                float lookRange = _ambientPlaying ? Mathf.Max(config.lookAtHeroRange, config.ambientRange) : config.lookAtHeroRange;
                if (config.faceHero && dist < lookRange && d.sqrMagnitude > 0.01f)
                    yaw = Mathf.Round(Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg / 45f) * 45f;
            }
            // with the hero away, it looks around now and then (only NPCs that can turn)
            if (_flair != null && config.faceHero)
            {
                _flair.TickGlance(dist < config.lookAtHeroRange, _greeting || _ambientPlaying || _moving);
                yaw += _flair.GlanceYaw;
            }
            Face(yaw);

            // A clip that plays on its own (the woodcutter's Bruma fit) wins until it ends.
            if (_ambientPlaying)
            {
                if (!_sprite.Finished) return;
                _ambientPlaying = false;
                if (config.greetLoopFrom != -2) _greeting = false;
                ScheduleAmbient();
            }
            if (!_moving && !string.IsNullOrEmpty(config.ambientClip) && _sprite.HasClip(config.ambientClip)
                && dist < config.ambientRange)
            {
                _ambientIn -= Time.deltaTime;
                if (_ambientIn <= 0f)
                {
                    _sprite.Play(config.ambientClip, 1f, true);
                    _ambientPlaying = true;
                    return;
                }
            }

            bool canGreet = !string.IsNullOrEmpty(config.greetClip) && _sprite.HasClip(config.greetClip);
            if (_greeting && (!canGreet || dist > config.greetRange + 1.5f || dist < config.greetMin - 0.5f))
                _greeting = false;
            else if (!_greeting && canGreet && dist < config.greetRange && dist >= config.greetMin)
            {
                _greeting = true;
                _greetDone = false;
                _greetTime = 0f;
                _sprite.Play(config.greetClip, 1f, true);
            }

            if (_greeting && !_moving)
            {
                _greetTime += Time.deltaTime;
                if (config.greetLoopFrom >= 0 && _sprite.Finished) LoopGreet();
                else if (config.greetLoopFrom == -2 && (_greetDone || _sprite.Finished))
                {
                    _greetDone = true;              // greeted once: back to idle until the hero leaves
                    _sprite.Play("idle", 1f, false);
                }
                else _sprite.Play(config.greetClip, 1f, false);
                return;
            }
            _sprite.Play(_moving && _sprite.HasClip("walk") ? "walk" : "idle", 1f, false);
        }

        // After the greet clip has played once, keep cycling its last frames (waving).
        void LoopGreet()
        {
            var set = _sprite.set;
            var c = set.clips[set.ClipIndex(config.greetClip)];
            int from = Mathf.Clamp(config.greetLoopFrom, 0, c.frames - 1);
            int span = Mathf.Max(1, c.frames - from);
            float t = Mathf.Max(0f, _greetTime - (c.frames - 1) / Mathf.Max(0.1f, c.fps));
            _sprite.Hold(config.greetClip, from + (int)(t * c.fps) % span);
        }

        void Boss()
        {
            bool dead = _health != null && _health.IsDead;
            if (dead)
            {
                _sprite.Play("death", 1f, false);
                return;
            }
            Face(transform.eulerAngles.y);
            // a move of the second phase (hop, tongue, the roar) holds its own clip frame by frame
            if (_boss == null) _boss = GetComponent<ReySapoBoss>();
            if (_boss != null && _boss.Frame >= 0 && _sprite.HasClip(_boss.Clip))
            {
                _sprite.Hold(_boss.Clip, _boss.Frame);
                _wasAttacking = false;
                return;
            }
            bool p2 = PhaseTwo;
            bool attacking = _brain != null && _brain.Current == EnemyBrain.State.Attack && _brain.profile != null;
            if (attacking)
            {
                if (!_wasAttacking) _attackStart = Time.time;
                string clip = p2 && _sprite.HasClip("bite2") ? "bite2" : "bite";
                _sprite.Hold(clip, BiteFrame(Time.time - _attackStart, _brain.AttackStartupNow, _brain.profile.AttackActive, _brain.AttackRecoveryNow));
            }
            else if (_moving) _sprite.Play(p2 && _sprite.HasClip("crawl2") ? "crawl2" : "crawl", 1f, false);
            else _sprite.Play(p2 && _sprite.HasClip("p2idle") ? "p2idle" : "idle", 1f, false);
            _wasAttacking = attacking;
        }

        // Ordinary enemies: idle, walk (sped up with the actual speed), attack following the EnemyProfile timer, death.
        // An ambusher in hiding is not drawn; when it springs, the old primitives that EnemyTraits switches back on
        // are hidden again.
        void Enemy()
        {
            if (_traits != null)
            {
                bool hidden = _traits.Hidden;
                if (_spriteRenderer != null) _spriteRenderer.enabled = !hidden;
                if (_wasHidden && !hidden) HideOldLook();
                _wasHidden = hidden;
                if (hidden) return;
            }
            bool dead = _health != null && _health.IsDead;
            if (dead)
            {
                _sprite.Play("death", 1f, false);
                return;
            }
            Face(transform.eulerAngles.y);
            bool attacking = _brain != null && _brain.Current == EnemyBrain.State.Attack && _brain.profile != null;
            if (attacking)
            {
                if (!_wasAttacking) _attackStart = Time.time;
                _sprite.Hold("attack", BiteFrame(Time.time - _attackStart, _brain.AttackStartupNow, _brain.profile.AttackActive,
                    _brain.AttackRecoveryNow, _sprite.FramesOf("attack")));
            }
            else if (_moving)
                _sprite.Play("walk", Mathf.Clamp(_speedNow / Mathf.Max(0.1f, config.walkSpeedRef), 0.6f, 2.2f), false);
            else _sprite.Play("idle", 1f, false);
            _wasAttacking = attacking;
        }

        // 8 frames: 0 rest, 1-3 rears up during the startup (3 held), 4-5 the lunge and the snap while the hit is
        // active, 6-7 back during the recovery. A longer clip (the crossbowman's 12, with the reload) spreads its
        // frames from 6 on evenly over the recovery.
        static int BiteFrame(float t, float startup, float active, float recovery, int frames = 8)
        {
            float s = Mathf.Max(0.01f, startup), a = Mathf.Max(0.01f, active), r = Mathf.Max(0.01f, recovery);
            if (t < s)
            {
                float k = t / s;
                return k < 0.2f ? 1 : (k < 0.45f ? 2 : 3);
            }
            if (t < s + a) return (t - s) / a < 0.5f ? 4 : 5;
            int rest = Mathf.Max(2, frames - 6);
            return 6 + Mathf.Min(rest - 1, (int)((t - s - a) / r * rest));
        }
    }
}
