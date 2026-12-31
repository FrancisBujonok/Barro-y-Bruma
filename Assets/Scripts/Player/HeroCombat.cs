using System;
using System.Collections.Generic;
using BarroYBruma.Combat;
using BarroYBruma.Player;
using BrumaPx.Combat;
using BrumaPx.Data;
using UnityEngine;

namespace BrumaPx.Player
{
    /// <summary>
    /// The hero's melee combat, real time and without magic. Z light attack (chains into a 3-hit combo),
    /// X heavy attack, C roll (invulnerable while it lasts), V guard (a press right before a blow is a parry).
    /// One stamina bar pays for all of it. Reuses ArcMath, AttackTimer and DodgeTimer.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class HeroCombat : MonoBehaviour
    {
        [Serializable]
        public sealed class AttackData
        {
            public float damage = 10f;
            public float startup = 0.07f;
            public float active = 0.09f;
            public float recovery = 0.2f;
            public float range = 1.5f;
            public float arcDegrees = 110f;
            public float stamina = 12f;
            [Tooltip("How far the hero steps forward during the swing.")]
            public float lunge = 0.3f;
            [Tooltip("How far enemies hear the swing.")]
            public float noise = 6f;
            [Tooltip("Seconds the game freezes briefly on a hit.")]
            public float hitStop = 0.035f;
        }

        public static HeroCombat Instance { get; private set; }

        [Header("Links")]
        public DioramaHero hero;
        public Health health;
        // (2026-12-25: the links to the old primitive hero (body, sword pivot, swords) were removed with it;
        // HeroSpriteDriver draws every pose from what this class says.)


        [Header("Data")]
        [Tooltip("When set, its numbers replace the ones below at start. Edit the file to tune the combat.")]
        public HeroCombatProfile profile;

        [Header("Stamina")]
        [Min(1f)] public float maxStamina = 100f;
        public float staminaRegen = 30f;
        public float regenDelay = 0.7f;
        [Tooltip("Stamina regeneration multiplier standing by a lit hearth (Warmth).")]
        public float warmRegen = 1.8f;
        [Tooltip("Stamina per second while sprinting.")]
        public float sprintStamina = 14f;
        [Tooltip("After running dry, share of the bar needed to sprint again.")]
        [Range(0f, 1f)] public float sprintRecover = 0.3f;

        [Header("Attacks")]
        public AttackData lightAttack = new AttackData();
        public AttackData heavy = new AttackData
        {
            damage = 28f, startup = 0.32f, active = 0.12f, recovery = 0.45f,
            range = 1.7f, arcDegrees = 130f, stamina = 28f, lunge = 0.55f, noise = 8f, hitStop = 0.07f
        };
        [Tooltip("Seconds after a light attack in which the next press continues the combo.")]
        public float comboWindow = 0.45f;
        [Tooltip("Third blow of a combo: damage and recovery multipliers (light, heavy).")]
        public float finisherDamage = 1.5f;
        public float finisherRecovery = 1.5f;
        [Tooltip("Seconds to put the sword away or draw it (R).")]
        public float sheathTime = 0.45f;
        [Tooltip("A press during an attack is remembered this long.")]
        public float inputBuffer = 0.35f;

        [Header("Dodge")]
        public float dodgeDistance = 2.6f;
        public float dodgeDuration = 0.22f;
        public float dodgeCooldown = 0.45f;
        public float dodgeStamina = 22f;
        public float dodgeNoise = 4f;
        [Tooltip("0 = constant speed. Higher: the roll starts fast and slows down while he gets up.")]
        public float dodgeEase = 0.6f;
        [Tooltip("Part of the roll (0..1) where blows go through him without harm.")]
        public Vector2 dodgeIFrames = new Vector2(0.08f, 0.62f);

        [Header("Guard")]
        [Tooltip("A guard pressed this recently before a blow is a parry.")]
        public float parryWindow = 0.2f;
        [Tooltip("Share of the damage that gets through a guard.")]
        [Range(0f, 1f)] public float guardDamageTaken = 0.3f;
        public float guardStaminaPerDamage = 1.2f;
        [Range(0f, 1f)] public float guardMoveSpeed = 0.45f;
        public float parryStaminaBack = 15f;

        [Header("Hurt")]
        public float hurtStun = 0.28f;
        public float respawnDelay = 2.4f;

        /// <summary>Short messages for the HUD ("Has caído").</summary>
        public event Action<string> Announce;

        /// <summary>The player tried to act without enough stamina.</summary>
        public event Action Exhausted;

        /// <summary>While true the hero ignores combat input (the bag or the notebook is open).</summary>
        public bool InputLocked { get; set; }
        /// <summary>Held by something (the Rey Sapo's tongue): cannot walk, can still strike, guard or roll free.</summary>
        public bool Held { get; set; }

        /// <summary>True when the hero is free to use an item: not dead, swinging, rolling or stunned.</summary>
        public bool CanAct { get { return health != null && !health.IsDead && !_attack.IsBusy && !_dodge.IsDodging && _hurtTimer <= 0f && _sheathDir == 0; } }

        public void RestoreStamina(float amount)
        {
            _stamina = Mathf.Min(maxStamina, _stamina + amount);
        }

        /// <summary>Where the hero comes back after falling (a refuge sets it when the hero rests).</summary>
        public void SetCheckpoint(Vector3 position, Quaternion rotation)
        {
            _spawnPos = new Vector3(position.x, 0f, position.z);
            _spawnRot = rotation;
        }

        public float Stamina01 { get { return Mathf.Clamp01(_stamina / Mathf.Max(1f, maxStamina)); } }
        public bool IsGuarding { get { return _guarding; } }
        public bool IsDodging { get { return _dodge.IsDodging; } }
        public bool IsAttacking { get { return _attack.IsBusy; } }
        /// <summary>True while the attack in progress is a heavy one.</summary>
        public bool IsHeavyAttack { get { return _isHeavy; } }
        /// <summary>Place of the attack in progress inside its combo: 0, 1 or 2 (the finisher).</summary>
        public int ComboStep { get { return _combo; } }
        /// <summary>The sword is in its scabbard.</summary>
        public bool Sheathed { get; private set; }
        /// <summary>Putting the sword away (true) or drawing it (false); only meaningful while IsSheathing.</summary>
        public bool SheathingIn { get { return _sheathDir > 0; } }
        public bool IsSheathing { get { return _sheathDir != 0; } }
        public float SheathProgress { get { return Mathf.Clamp01(_sheathClock / Mathf.Max(0.01f, sheathTime)); } }
        /// <summary>0..1 through the roll (only while IsDodging).</summary>
        public float DodgeProgress { get { return Mathf.Clamp01(_dodgeClock / Mathf.Max(0.01f, dodgeDuration)); } }
        /// <summary>Raising the guard: 0..1 over the first moments of holding it.</summary>
        public float GuardRaise { get { return Mathf.Clamp01(_guardTime / 0.12f); } }
        /// <summary>A blow was stopped on the guard just now (the arms take the shock).</summary>
        public bool IsBlockHit { get { return _blockAnim > 0f; } }
        public float BlockProgress { get { return 1f - Mathf.Clamp01(_blockAnim / BlockAnimTime); } }
        /// <summary>A parry is being played (the sword beats the enemy's blow aside).</summary>
        public bool IsParrying { get { return _parryAnim > 0f; } }
        public float ParryProgress { get { return 1f - Mathf.Clamp01(_parryAnim / ParryAnimTime); } }
        const float BlockAnimTime = 0.26f, ParryAnimTime = 0.4f;
        float _blockAnim, _parryAnim;
        /// <summary>Hit and staggered (not a blocked blow).</summary>
        public bool IsHurt { get { return _hurtTimer > 0f && _hurtAnim; } }
        public float HurtProgress { get { return 1f - Mathf.Clamp01(_hurtTimer / Mathf.Max(0.01f, hurtStun)); } }

        /// <summary>
        /// Frame of an attack animation for the current moment of the swing. The clip has <paramref name="frames"/>
        /// frames; [hitFrom, hitTo) are the frames of the blow itself (the active window), the ones before cover
        /// the wind-up and the ones after the recovery.
        /// </summary>
        public int AttackFrame(int frames, int hitFrom, int hitTo)
        {
            if (!_attack.IsBusy || _current == null) return 0;
            hitFrom = Mathf.Clamp(hitFrom, 0, frames - 1);
            hitTo = Mathf.Clamp(hitTo, hitFrom + 1, frames);
            float s = Mathf.Max(0.01f, _current.startup * _startupMul), a = Mathf.Max(0.01f, _current.active), r = Mathf.Max(0.01f, _curRecovery);
            float t = _attackClock;
            int f;
            if (t < s) f = Mathf.FloorToInt(t / s * hitFrom);
            else if (t < s + a) f = hitFrom + Mathf.FloorToInt((t - s) / a * (hitTo - hitFrom));
            else f = hitTo + Mathf.FloorToInt((t - s - a) / r * (frames - hitTo));
            return Mathf.Clamp(f, 0, frames - 1);
        }

        // what the notes of the boar leave ready (HeroSkills); PixelHud shows the first two by the bars
        bool _charge, _tusk, _bellowsUsed, _wasRolling;
        float _fightTick, _calmTime = 99f;
        HeroVisibility _light;
        EnemyBrain _prey;          // the one this blow goes for, if it had not seen him when the blow started

        /// <summary>He felled someone: the next heavy blow costs no stamina (Skill.Embestida).</summary>
        public bool NextHeavyFree { get { return _charge; } }
        /// <summary>He parried: the next blow does double damage (Skill.Colmillo).</summary>
        public bool NextBlowDoubles { get { return _tusk; } }
        /// <summary>Someone is after him, or was a moment ago.</summary>
        public bool InFight { get { return _calmTime < CalmSeconds; } }

        const float CalmSeconds = 6f, FightReach = 25f, SlipSeconds = 2.5f, SlipReach = 30f;

        /// <summary>True while a heavy blow is winding up (some enemies react to it).</summary>
        public bool IsHeavyWindup { get { return _attack.IsBusy && _isHeavy && _attack.Phase == AttackPhase.Startup; } }

        readonly AttackTimer _attack = new AttackTimer();
        readonly DodgeTimer _dodge = new DodgeTimer();
        readonly HashSet<Health> _hitSet = new HashSet<Health>();

        AttackData _current;
        HeroBody _body;
        bool _isHeavy, _guarding, _blocking;
        int _combo, _queued;
        float _stamina, _regenTimer, _attackClock, _curRecovery, _damageMul = 1f, _lungeLeft;
        float _comboTimer, _queueTimer, _hurtTimer, _guardTime, _dodgeClock, _hitStopLeft;
        float _deadClock, _graceTimer;
        float _sheathClock, _startupMul = 1f, _arcMul = 1f;
        int _sheathDir;
        bool _hurtAnim, _winded;

        Vector3 _knock, _spawnPos;
        Quaternion _spawnRot;

        const float TargetRadius = 0.35f;

        // ---- what he holds (Armament): the WeaponDef numbers are multipliers over this profile ----------------
        BrumaPx.Characters.Armament _armament;

        BrumaPx.Characters.Armament Arm
        {
            get { if (_armament == null) _armament = GetComponent<BrumaPx.Characters.Armament>(); return _armament; }
        }

        WeaponDef HeldWeapon { get { return Arm != null ? Arm.Weapon : null; } }
        WeaponDef HeldShield { get { return Arm != null ? Arm.Shield : null; } }

        /// <summary>Damage of a blow, times the weapon's.</summary>
        public float WeaponDamage { get { var w = HeldWeapon; return w != null ? w.Damage : 1f; } }
        /// <summary>Stamina a blow costs, times the weapon's.</summary>
        public float WeaponStamina { get { var w = HeldWeapon; return w != null ? w.StaminaCost : 1f; } }
        /// <summary>Wind-up and recovery of a blow, times the weapon's (above 1 is slower; the hit window keeps
        /// its length, so a heavy weapon is slower to start and to recover, not easier to land).</summary>
        public float WeaponSwing { get { var w = HeldWeapon; return w != null ? w.SwingTime : 1f; } }
        /// <summary>Reach of a blow, times the weapon's.</summary>
        public float WeaponRange { get { var w = HeldWeapon; return w != null ? w.Range : 1f; } }
        /// <summary>Share of the damage that gets through the guard, times the weapon's and the shield's.</summary>
        public float GuardLeakMul
        {
            get
            {
                var w = HeldWeapon;
                var sh = HeldShield;
                return (w != null ? w.GuardLeak : 1f) * (sh != null ? sh.GuardLeak : 1f);
            }
        }
        /// <summary>Stamina a blocked blow costs, times the shield's.</summary>
        public float GuardStaminaMul { get { var sh = HeldShield; return sh != null ? sh.StaminaCost : 1f; } }

        void Awake()
        {
            Instance = this;
            ApplyProfile();
        }

        // Copies the numbers of the profile file over the inline ones.
        void ApplyProfile()
        {
            if (profile == null) return;
            maxStamina = profile.MaxStamina;
            staminaRegen = profile.StaminaRegen;
            regenDelay = profile.RegenDelay;
            sprintStamina = profile.SprintStamina;
            sprintRecover = profile.SprintRecover;
            Copy(profile.Light, lightAttack);
            Copy(profile.Heavy, heavy);
            comboWindow = profile.ComboWindow;
            inputBuffer = profile.InputBuffer;
            dodgeDistance = profile.DodgeDistance;
            dodgeDuration = profile.DodgeDuration;
            dodgeCooldown = profile.DodgeCooldown;
            dodgeStamina = profile.DodgeStamina;
            dodgeNoise = profile.DodgeNoise;
            parryWindow = profile.ParryWindow;
            guardDamageTaken = profile.GuardDamageTaken;
            guardStaminaPerDamage = profile.GuardStaminaPerDamage;
            guardMoveSpeed = profile.GuardMoveSpeed;
            parryStaminaBack = profile.ParryStaminaBack;
            hurtStun = profile.HurtStun;
            respawnDelay = profile.RespawnDelay;
        }

        void ApplyHealthFromProfile()
        {
            if (profile == null || health == null) return;
            health.max = profile.MaxHealth;
            health.ResetFull();
        }

        static void Copy(HeroAttackStats s, AttackData d)
        {
            d.damage = s.damage;
            d.startup = s.startup;
            d.active = s.active;
            d.recovery = s.recovery;
            d.range = s.range;
            d.arcDegrees = s.arcDegrees;
            d.stamina = s.stamina;
            d.lunge = s.lunge;
            d.noise = s.noise;
            d.hitStop = s.hitStop;
        }

        void OnEnable()
        {
            if (health == null) return;
            health.Damaged += OnDamaged;
            health.Died += OnDied;
            health.LastStand = ClimbLance;
        }

        void OnDisable()
        {
            if (health != null)
            {
                health.Damaged -= OnDamaged;
                health.Died -= OnDied;
                health.LastStand = null;
            }
            Time.timeScale = 1f;
            if (hero != null)
            {
                hero.MovementLocked = false;
                hero.SpeedMultiplier = 1f;
            }
        }

        void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        void Start()
        {
            _stamina = maxStamina;
            ApplyHealthFromProfile();
            _body = GetComponent<HeroBody>();
            _light = GetComponent<HeroVisibility>();
            _spawnPos = transform.position;
            _spawnRot = transform.rotation;
        }

        void Update()
        {
            float dt = Mathf.Min(Time.deltaTime, 0.05f); // a long frame must not skip the active window of an attack
            TickHitStop();
            if (hero == null || health == null) return;

            if (health.IsDead)
            {
                TickDead();
                return;
            }

            _hurtTimer = Mathf.Max(0f, _hurtTimer - dt);
            _blockAnim = Mathf.Max(0f, _blockAnim - dt);
            _parryAnim = Mathf.Max(0f, _parryAnim - dt);
            _comboTimer = Mathf.Max(0f, _comboTimer - dt);
            _queueTimer = Mathf.Max(0f, _queueTimer - dt);
            if (_graceTimer > 0f)
            {
                _graceTimer -= dt;
                if (_graceTimer <= 0f) health.Invulnerable = false;
            }

            bool talking = hero.dialogue != null && hero.dialogue.IsOpen;
            if (talking) _guarding = false;
            else if (InputLocked) _guarding = false;
            else ReadInput();

            if (_guarding) _guardTime += dt;
            TickSheath(dt);

            TickAttack(dt);
            TickDodge(dt);
            TickKnock(dt);
            TickStamina(dt);
            TickFight(dt);

            hero.MovementLocked = _attack.IsBusy || _dodge.IsDodging || _hurtTimer > 0f || _sheathDir != 0 || InputLocked || Held;
            hero.SpeedMultiplier = _guarding ? guardMoveSpeed : 1f;
            hero.WeaponDrawn = !Sheathed || _sheathDir != 0;
            hero.CanRun = !_winded;
        }

        // ------------------------------------------------------------------------------------------ input

        void ReadInput()
        {
            if (_hurtTimer > 0f) { _guarding = false; return; }

            bool lightPress = DioramaInput.LightPressed();
            bool heavyPress = DioramaInput.HeavyPressed();
            bool dodgePress = DioramaInput.DodgePressed();
            bool sheathPress = DioramaInput.SheathPressed();

            if (dodgePress) TryDodge();
            else if (lightPress) TryAttack(false);
            else if (heavyPress) TryAttack(true);
            else if (sheathPress) TrySheath();

            bool guardHeld = DioramaInput.GuardHeld();
            if (guardHeld && Sheathed && _sheathDir == 0 && CanAct) StartSheath(false);   // raising the guard draws the sword
            bool wantGuard = guardHeld && !Sheathed && _sheathDir == 0 && !_attack.IsBusy && !_dodge.IsDodging;
            if (wantGuard && !_guarding)
            {
                _guarding = true;
                _guardTime = 0f;
            }
            else if (!wantGuard)
            {
                _guarding = false;
            }
        }

        // ------------------------------------------------------------------------------------------ attacks

        void TryAttack(bool isHeavy)
        {
            if (_dodge.IsDodging) return;
            if (Sheathed || _sheathDir != 0)
            {
                // Draw first; the blow comes out as soon as the sword is in hand.
                if (Sheathed && _sheathDir == 0) StartSheath(false);
                else if (_sheathDir > 0) return;     // he is putting it away: ignore
                _queued = isHeavy ? 2 : 1;
                _queueTimer = sheathTime + inputBuffer;
                return;
            }
            if (_attack.IsBusy)
            {
                _queued = isHeavy ? 2 : 1;
                _queueTimer = inputBuffer;
                return;
            }
            StartAttack(isHeavy);
        }

        bool StartAttack(bool isHeavy)
        {
            AttackData a = isHeavy ? heavy : lightAttack;
            bool charge = isHeavy && _charge;
            float cost = charge ? 0f : a.stamina * WeaponStamina * (isHeavy ? HeroSkills.HeavyCost : 1f);
            if (_stamina < cost && !SecondWind(cost))
            {
                if (Exhausted != null) Exhausted();
                return false;
            }

            // Light and heavy blows each chain into a combo of three; switching kind starts over.
            int combo = _comboTimer > 0f && isHeavy == _isHeavy ? (_combo + 1) % 3 : 0;
            float swing = WeaponSwing;
            float recovery = a.recovery * (combo == 2 ? finisherRecovery : 1f) * M(BodyStat.AttackRecovery) * swing;
            // The heavy finisher is a leap: a longer wind-up. The second heavy blow sweeps wider.
            _startupMul = (isHeavy && combo == 2 ? 1.35f : 1f) * swing;
            _arcMul = isHeavy && combo == 1 ? 1.35f : 1f;
            if (!_attack.Start(a.startup * _startupMul, a.active, recovery)) return false;

            _combo = combo;
            _current = a;
            _isHeavy = isHeavy;
            _curRecovery = recovery;
            _attackClock = 0f;
            _hitSet.Clear();
            _lungeLeft = a.lunge * (combo == 2 ? 1.8f : 1f);
            _damageMul = combo == 2 ? finisherDamage : (isHeavy && combo == 1 ? 1.15f : 1f);
            if (_tusk) _damageMul *= 2f;
            _tusk = false;                                 // it was for this blow, whether it lands or not
            if (charge) _charge = false;
            _stamina -= cost;
            _regenTimer = regenDelay;
            _guarding = false;

            hero.FaceInput();
            hero.SnapFacing();
            // someone who has not seen him yet: it counts from the start of the blow, because the sound of it turns them
            Health aim = AimAssist(a);
            _prey = aim != null ? aim.GetComponent<EnemyBrain>() : null;
            if (_prey != null && !_prey.Unaware) _prey = null;
            if (!HeroSkills.FallsQuietly(_prey)) NoiseBus.Emit(transform.position, a.noise);
            return true;
        }

        // The hero faces 8 directions only, so a swing leans towards the nearest enemy in front (and says which).
        Health AimAssist(AttackData a)
        {
            Vector3 pos = transform.position;
            Vector3 f = transform.forward;
            f.y = 0f;
            float best = float.MaxValue;
            Health target = null;
            for (int i = 0; i < Health.All.Count; i++)
            {
                Health h = Health.All[i];
                if (h == health || h.team == health.team || h.IsDead) continue;
                Vector3 d = h.transform.position - pos;
                d.y = 0f;
                float dist = d.magnitude;
                if (dist > a.range * WeaponRange + 1f || Vector3.Angle(f, d) > 75f) continue;
                if (dist < best) { best = dist; target = h; }
            }
            if (target == null) return null;
            hero.FaceTowards(target.transform.position);
            hero.SnapFacing();
            return target;
        }

        void TickAttack(float dt)
        {
            if (!_attack.IsBusy)
            {
                if (_queued != 0)
                {
                    bool h = _queued == 2;
                    _queued = 0;
                    if (_sheathDir != 0 || Sheathed)      // still drawing: keep the blow waiting while the buffer lasts
                    {
                        if (_queueTimer > 0f) _queued = h ? 2 : 1;
                        return;
                    }
                    if (_queueTimer > 0f && _hurtTimer <= 0f && !_dodge.IsDodging) StartAttack(h);
                }
                if (!_attack.IsBusy) return;
            }

            _attackClock += dt;
            _attack.Tick(dt);

            if (_attack.Phase == AttackPhase.Active) HitCheck();

            if (_lungeLeft > 0f && (_attack.Phase == AttackPhase.Startup || _attack.Phase == AttackPhase.Active))
            {
                float total = Mathf.Max(0.01f, _current.startup * _startupMul + _current.active);
                float step = Mathf.Min(_lungeLeft, _current.lunge * dt / total);
                _lungeLeft -= step;
                MoveBy(transform.forward * step);
            }

            if (!_attack.IsBusy) _comboTimer = _combo == 2 ? 0f : comboWindow;
        }

        void HitCheck()
        {
            Vector3 o3 = transform.position, f3 = transform.forward;
            Vector2 origin = new Vector2(o3.x, o3.z);
            Vector2 facing = new Vector2(f3.x, f3.z);
            for (int i = 0; i < Health.All.Count; i++)
            {
                Health h = Health.All[i];
                if (h == health || h.team == health.team || h.IsDead || _hitSet.Contains(h)) continue;
                Vector3 t3 = h.transform.position;
                Vector2 target = new Vector2(t3.x, t3.z);
                if (!ArcMath.IsInArc(origin, facing, target, _current.range * WeaponRange + TargetRadius, Mathf.Min(359f, _current.arcDegrees * _arcMul))) continue;

                _hitSet.Add(h);
                Vector2 dir = target - origin;
                dir = dir.sqrMagnitude > 1e-4f ? dir.normalized : facing.normalized;
                float damage = _current.damage * _damageMul * WeaponDamage * M(BodyStat.MeleeDamage) * (_isHeavy ? M(BodyStat.HeavyDamage) : 1f);
                float stop = _current.hitStop;
                var foe = h.GetComponent<EnemyBrain>();        // null: a door
                bool surprise = foe != null && (foe == _prey || foe.Unaware);
                if (surprise && HeroSkills.UnawareDamage > 1f)
                {
                    damage *= HeroSkills.UnawareDamage;
                    stop = Mathf.Max(stop, 0.11f);
                }
                if (surprise && HeroSkills.FallsQuietly(foe))
                {
                    damage = Mathf.Max(damage, h.Current + 1f);
                    foe.FallQuietly();
                }
                h.TakeDamage(damage, dir);
                if (foe != null)
                {
                    if (h.IsDead) _charge |= HeroSkills.Has(Skill.Embestida);
                    else if (_isHeavy && _combo == 2 && HeroSkills.Has(Skill.Derribo)) foe.Fell(HeroSkills.FellSeconds);
                }
                StartHitStop(stop);
            }
        }

        // ------------------------------------------------------------------------------------------ dodge and guard

        void TryDodge()
        {
            float dodgeCost = dodgeStamina * M(BodyStat.DodgeCost);
            if (!_dodge.IsReady || _hurtTimer > 0f) return;
            if (_attack.IsBusy && _attack.Phase != AttackPhase.Recovery) return;
            if (_stamina < dodgeCost && !SecondWind(dodgeCost))
            {
                if (Exhausted != null) Exhausted();
                return;
            }

            Vector3 dir = hero.InputDirection();
            bool hasInput = dir.sqrMagnitude > 0.01f;
            if (!hasInput) dir = -transform.forward;
            if (!_dodge.TryStart(new Vector2(dir.x, dir.z), dodgeDistance * M(BodyStat.DodgeDistance), dodgeDuration, dodgeCooldown, dodgeEase)) return;

            _attack.Cancel();
            _queued = 0;
            _comboTimer = 0f;
            _guarding = false;
            _sheathDir = 0;
            _stamina -= dodgeCost;
            _regenTimer = regenDelay;
            _dodgeClock = 0f;
            if (hasInput)
            {
                hero.FaceInput();
                hero.SnapFacing();
            }
            NoiseBus.Emit(transform.position, dodgeNoise);
        }

        void TickDodge(float dt)
        {
            if (_dodge.IsDodging) _dodgeClock += dt;
            Vector2 v = _dodge.Step(dt);
            if (v.sqrMagnitude > 0f) MoveBy(new Vector3(v.x, 0f, v.y) * dt);
            if (_wasRolling && !_dodge.IsDodging) SlipAway();
            _wasRolling = _dodge.IsDodging;
        }

        // The other way out of the den: a roll that ends in the dark, and the ones after him have lost him.
        void SlipAway()
        {
            if (!HeroSkills.Has(Skill.SegundaSalida) || _light == null) return;
            if (_light.LightAt(transform.position) >= BrumaPx.Atmosphere.VisibilityMath.HiddenUntil) return;
            bool any = false;
            for (int i = 0; i < EnemyBrain.All.Count; i++)
            {
                var e = EnemyBrain.All[i];
                if (e == null || (e.transform.position - transform.position).sqrMagnitude > SlipReach * SlipReach) continue;
                any |= e.LoseHero(SlipSeconds);
            }
            if (any && Announce != null) Announce(HeroSkills.Title(Skill.SegundaSalida) + ": te pierden en lo oscuro");
        }

        // The bellows: once a fight, running out of breath gives half the bar back. False when they are not there, or
        // when half the bar would not pay for it either.
        bool SecondWind(float need)
        {
            if (!HeroSkills.Has(Skill.Fuelle) || _bellowsUsed || !InFight) return false;
            float with = Mathf.Min(maxStamina, Mathf.Max(0f, _stamina) + maxStamina * HeroSkills.BellowsShare);
            if (with < need) return false;
            _bellowsUsed = true;
            _stamina = with;
            _winded = false;
            if (Announce != null) Announce(HeroSkills.Title(Skill.Fuelle) + ": recuperas el aliento");
            return true;
        }

        // A fight lasts while someone is after him; the bellows fill again once it has been quiet for a while.
        void TickFight(float dt)
        {
            _calmTime += dt;
            _fightTick -= dt;
            if (_fightTick <= 0f)
            {
                _fightTick = 0.25f;
                for (int i = 0; i < EnemyBrain.All.Count; i++)
                {
                    var e = EnemyBrain.All[i];
                    if (e == null || e.Dormant || !e.isActiveAndEnabled) continue;
                    var s = e.Current;
                    if (s != EnemyBrain.State.Chase && s != EnemyBrain.State.Attack && s != EnemyBrain.State.Special && s != EnemyBrain.State.Stagger) continue;
                    if ((e.transform.position - transform.position).sqrMagnitude > FightReach * FightReach) continue;
                    _calmTime = 0f;
                    break;
                }
            }
            if (!InFight) _bellowsUsed = false;
        }

        // Up the lance to the hand that holds it: the blow that would kill him leaves him with 1, once until he sleeps.
        bool ClimbLance()
        {
            if (!HeroSkills.ClimbLance()) return false;
            health.Invulnerable = true;                    // a breath, so the next blow of the same rush does not finish it
            _graceTimer = 1.2f;
            StartHitStop(0.25f);
            if (Announce != null) Announce(HeroSkills.Title(Skill.SubirPorLaLanza) + ": sigues en pie");
            return true;
        }

        /// <summary>Called by an enemy whose blow lands. Applies rolling, parry and guard before the damage.</summary>
        public void ReceiveAttack(EnemyBrain attacker, float damage, Vector2 dir)
        {
            if (health == null || health.IsDead || health.Invulnerable) return;
            // Only the middle of the roll dodges: rolling late, or staying in the getting-up, still gets him hit.
            if (_dodge.IsDodging && DodgeProgress >= dodgeIFrames.x && DodgeProgress <= dodgeIFrames.y) return;

            Vector3 f3 = transform.forward;
            Vector2 facing = new Vector2(f3.x, f3.z).normalized;
            bool facingAttacker = Vector2.Dot(facing, -dir) > 0.2f;

            if (_guarding && facingAttacker)
            {
                if (_guardTime <= parryWindow * M(BodyStat.ParryWindow))
                {
                    _stamina = Mathf.Min(maxStamina, _stamina + parryStaminaBack);
                    if (attacker != null) attacker.Parried();
                    _tusk = HeroSkills.Has(Skill.Colmillo);
                    _parryAnim = ParryAnimTime;
                    NoiseBus.Emit(transform.position, 7f);
                    StartHitStop(0.08f);
                    return;
                }

                _stamina -= damage * guardStaminaPerDamage * GuardStaminaMul * HeroOrigin.GuardCost;
                _regenTimer = regenDelay;
                if (_stamina <= 0f && !SecondWind(0f))
                {
                    // Guard broken: the hero is thrown off balance and takes no damage this time.
                    _stamina = 0f;
                    _guarding = false;
                    _hurtTimer = 0.5f;
                    _hurtAnim = true;
                    _attack.Cancel();
                    StartHitStop(0.06f);
                    return;
                }

                _blockAnim = BlockAnimTime;
                _blocking = true;
                health.TakeDamage(damage * Armor() * Mathf.Clamp01(guardDamageTaken * M(BodyStat.GuardLeak) * GuardLeakMul), dir);
                _blocking = false;
                NotifyBody(attacker, true);
                return;
            }

            health.TakeDamage(damage * Armor(), dir);
            NotifyBody(attacker, false);
        }

        // ------------------------------------------------------------------------------------------ reactions

        // What the body has lost to the Bruma changes the numbers of the fight (1 = unchanged).
        float M(BodyStat stat)
        {
            return _body != null ? _body.Mult(stat) : 1f;
        }

        // What the worn armour lets through of a blow (1 = all of it).
        float Armor()
        {
            return _body != null ? _body.BlowTaken : 1f;
        }

        // A blow that landed: the body opens a wound and takes the Bruma the attacker carries.
        void NotifyBody(EnemyBrain attacker, bool guarded)
        {
            if (_body == null) return;
            float dose = attacker != null && attacker.profile != null ? attacker.profile.BrumaOnHit : 0f;
            _body.OnHitTaken(dose, guarded);
        }

        void OnDamaged(float amount, Vector2 dir)
        {
            if (_blocking)
            {
                _hurtTimer = 0.1f;
                _hurtAnim = false;
                _knock = new Vector3(dir.x, 0f, dir.y) * (1.5f * HeroSkills.KnockTaken);
                return;
            }
            // the boar does not back off: the heavy blow he was winding up goes on
            if (_isHeavy && _attack.IsBusy && _attack.Phase != AttackPhase.Recovery && HeroSkills.Has(Skill.NoRecular))
            {
                StartHitStop(0.05f);
                return;
            }
            _hurtTimer = hurtStun;
            _hurtAnim = true;
            _attack.Cancel();
            _queued = 0;
            _guarding = false;
            _comboTimer = 0f;
            _sheathDir = 0;
            _knock = new Vector3(dir.x, 0f, dir.y) * (Mathf.Clamp(amount / 6f, 1.5f, 4f) * HeroSkills.KnockTaken);
            StartHitStop(0.05f);
        }

        void OnDied()
        {
            _deadClock = 0f;
            _attack.Cancel();
            _queued = 0;
            _guarding = false;
            hero.MovementLocked = true;
            if (Announce != null) Announce("Has caído");
        }

        void TickDead()
        {
            _deadClock += Time.unscaledDeltaTime;
            if (_deadClock >= respawnDelay) Respawn();
        }

        void Respawn()
        {
            transform.SetPositionAndRotation(_spawnPos, _spawnRot);
            health.ResetFull();
            health.Invulnerable = true;
            _graceTimer = 2f;
            _stamina = maxStamina;
            _winded = false;
            _charge = _tusk = _bellowsUsed = false;
            _calmTime = 99f;
            _knock = Vector3.zero;
            _hurtTimer = 0f;
            _sheathDir = 0;
            _deadClock = 0f;
            hero.MovementLocked = false;
            hero.SpeedMultiplier = 1f;
            for (int i = 0; i < EnemyBrain.All.Count; i++) EnemyBrain.All[i].ResetToHome();
            if (Announce != null) Announce(string.Empty);
        }

        void TickKnock(float dt)
        {
            if (_knock.sqrMagnitude < 0.0004f) return;
            MoveBy(_knock * dt);
            _knock = Vector3.MoveTowards(_knock, Vector3.zero, 14f * dt);
        }

        /// <summary>Out of breath: the bar ran dry while sprinting and the run key walks until it refills a bit.</summary>
        public bool IsWinded { get { return _winded; } }

        void TickStamina(float dt)
        {
            // Sprinting drains the bar. Running dry leaves him winded: the run key walks until the bar is back
            // to sprintRecover.
            if (hero.IsRunning && !_winded)
            {
                _stamina -= sprintStamina * dt;
                _regenTimer = regenDelay;
                if (_stamina <= 0f && !SecondWind(0f))
                {
                    _stamina = 0f;
                    _winded = true;
                    if (Exhausted != null) Exhausted();
                }
            }
            if (_winded && _stamina >= sprintRecover * maxStamina) _winded = false;
            // by a lit hearth the breath comes back sooner and faster (claude/edificios.md, "Muebles con función")
            bool warm = BrumaPx.World.Warmth.HeroWarm(transform.position);
            float breath = _winded ? HeroSkills.BreathRate : 1f;
            _regenTimer -= (warm ? dt * 2f : dt) * breath;
            if (_regenTimer > 0f || _guarding || _attack.IsBusy) return;
            _stamina = Mathf.Min(maxStamina, _stamina + staminaRegen * M(BodyStat.StaminaRegen) * (warm ? warmRegen : 1f) * breath * dt);
        }

        void MoveBy(Vector3 delta)
        {
            Vector3 p = transform.position + delta;
            Vector2 g = hero.ResolveMove(new Vector2(transform.position.x, transform.position.z), new Vector2(p.x, p.z), hero.radius);
            transform.position = new Vector3(g.x, 0f, g.y);
        }

        // ------------------------------------------------------------------------------------------ hit stop

        void StartHitStop(float seconds)
        {
            if (seconds <= 0f) return;
            _hitStopLeft = Mathf.Max(_hitStopLeft, seconds);
            Time.timeScale = 0.05f;
        }

        void TickHitStop()
        {
            if (_hitStopLeft <= 0f) return;
            _hitStopLeft -= Time.unscaledDeltaTime;
            if (_hitStopLeft <= 0f) Time.timeScale = 1f;
        }

        // ------------------------------------------------------------------------------------------ sheath

        void TrySheath()
        {
            if (!CanAct || _guarding) return;
            StartSheath(!Sheathed);
        }

        void StartSheath(bool putAway)
        {
            _sheathDir = putAway ? 1 : -1;
            _sheathClock = 0f;
            _comboTimer = 0f;
            _guarding = false;
        }

        void TickSheath(float dt)
        {
            if (_sheathDir == 0) return;
            _sheathClock += dt;
            if (_sheathClock < sheathTime) return;
            Sheathed = _sheathDir > 0;
            _sheathDir = 0;
        }
    }
}
