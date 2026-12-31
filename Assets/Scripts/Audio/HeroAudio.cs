using BrumaPx.Atmosphere;
using BrumaPx.Characters;
using BrumaPx.Combat;
using BrumaPx.Player;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Audio
{
    /// <summary>
    /// The hero's sounds. AudioManager adds it to the hero; it only watches what DioramaHero, HeroCombat, Health and
    /// the sprite are already doing, so no gameplay script calls it.
    /// - Footsteps on the frames where a foot lands in the walk and sprint clips, by surface: grass, earth, mud,
    ///   stone, wood, shallow water. Indoors the floor of the building decides; rain turns earth into mud. A foot in a
    ///   puddle or a pool of the marsh adds a splash on top (sfx_chapoteo; GroundMarks.PuddleAt, claude/ambiente-vivo.md).
    /// - Sword: the swing sounds as the blade starts to move (end of the wind-up); light, heavy and the finisher.
    /// - A blow that lands on an enemy, a blocked blow, a parry, a broken guard, getting hurt, falling and coming back.
    ///   Any blow that spills blood or Bruma (the splash of GroundMarks) adds a soft wet splat (sfx_salpicadura).
    /// - Roll (cloth, body on the ground and a footstep when he gets up), drawing and sheathing, running out of stamina.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class HeroAudio : MonoBehaviour
    {
        static readonly string[] Surfaces = { "pasto", "tierra", "barro", "piedra", "madera", "agua" };
        const int Pasto = 0, Tierra = 1, Barro = 2, Piedra = 3, Madera = 4, Agua = 5;

        DioramaHero _hero;
        HeroCombat _combat;
        Health _health;
        DioramaSprite _sprite;

        // footsteps
        string _lastClip = "";
        int _lastFrame = -1;
        float _stepTimer;

        // combat state seen last frame
        bool _wasAttacking, _swingArmed, _wasDodging, _wasSheathing, _wasDead, _wasHurt, _wasGuarding;
        bool _wasBlock, _wasParry;
        float _lastBlockProg, _lastParryProg;
        int _lastCombo = -1, _lastAttackFrame;
        bool _lastHeavy;
        int _damagedFrame = -1;
        float _landAt = -1f;
        float _tiredUntil;

        AudioManager Am { get { return AudioManager.Instance; } }
        Vector3 Feet { get { return transform.position + Vector3.up * 0.2f; } }

        void Start()
        {
            _hero = GetComponent<DioramaHero>();
            _combat = GetComponent<HeroCombat>();
            _health = GetComponent<Health>();
            if (_health != null)
            {
                _health.Damaged += OnHeroDamaged;
                _health.Died += OnHeroDied;
            }
            if (_combat != null) _combat.Exhausted += OnExhausted;
            Health.AnyDamaged += OnAnyDamaged;
        }

        void OnDestroy()
        {
            if (_health != null)
            {
                _health.Damaged -= OnHeroDamaged;
                _health.Died -= OnHeroDied;
            }
            if (_combat != null) _combat.Exhausted -= OnExhausted;
            Health.AnyDamaged -= OnAnyDamaged;
        }

        void LateUpdate()
        {
            if (Am == null || _hero == null) return;
            if (_sprite == null) _sprite = GetComponentInChildren<DioramaSprite>();
            Footsteps();
            if (_combat != null) Combat();
        }

        // ------------------------------------------------------------------------------------------ footsteps

        void Footsteps()
        {
            bool moving = _hero.IsMoving && (_health == null || !_health.IsDead);
            if (!moving) { _lastFrame = -1; _stepTimer = 0f; return; }

            bool guarding = _combat != null && _combat.IsGuarding;
            float vol = _hero.IsRunning ? 0.62f : (guarding ? 0.3f : 0.42f);
            if (!_hero.IsRunning && HeroSkills.WalkNoise <= 0f) vol *= 0.3f;     // the night paw: he hardly hears himself

            if (_sprite != null && _sprite.set != null)
            {
                string clip = _sprite.ClipName;
                int frames = _sprite.FramesOf(clip);
                int f = _sprite.CurrentFrame;
                if (clip != _lastClip) { _lastClip = clip; _lastFrame = -1; }
                if (frames >= 2 && f != _lastFrame && (f == 0 || f == frames / 2)) Step(vol);
                _lastFrame = f;
                return;
            }

            // no sprite (the old mesh hero): steps by time, like the leg swing of DioramaHero
            _stepTimer -= Time.deltaTime;
            if (_stepTimer <= 0f)
            {
                Step(vol);
                _stepTimer = 1f / Mathf.Max(1f, _hero.stepsPerSecond * (_hero.IsRunning ? 1.4f : 1f)) * 2f;
            }
        }

        void Step(float volume)
        {
            int s = SurfaceAt(transform.position);
            float v = volume * (s == Agua ? 0.9f : (s == Piedra ? 0.85f : 1f));
            Am.Play("paso_" + Surfaces[s], Feet, v, AudioChannel.Efectos, 0.07f, 0.2f);
            if (s != Agua && GroundMarks.PuddleAt(transform.position))
                Am.Play("sfx_chapoteo", Feet, volume * 1.1f, AudioChannel.Efectos, 0.08f, 0.15f);
        }

        /// <summary>Surface under a point: 0 grass, 1 earth, 2 mud, 3 stone, 4 wood, 5 shallow water (enemies use it too).</summary>
        public static int SurfaceAt(Vector3 p)
        {
            if (Underground.Current != null) return Tierra;     // basement: earth and straw
            var all = Building.All;
            for (int i = 0; i < all.Count; i++)
            {
                var b = all[i];
                if (b == null || !b.Contains(p)) continue;
                string id = b.id ?? "";
                if (id.Contains("Piedra") || id.Contains("Capilla") || id.Contains("Torre") || id.Contains("Molino")) return Piedra;
                if (id.Contains("Choza") || id.Contains("Campamento") || id.Contains("Establo") || id.Contains("Soto")) return Tierra;
                return Madera;
            }
            if (!MapGrid.Loaded) return Pasto;
            int s;
            switch (MapGrid.IdAtWorld(p.x, p.z))
            {
                case 0: case 1: case 6: s = Pasto; break;
                case 3: s = NearWater(p) ? Agua : Barro; break;
                case 4: s = Agua; break;
                case 7: case 8: case 9: case MapGrid.CaveId: s = Piedra; break;
                case MapGrid.WaterDeckId: s = Madera; break;
                default: s = Tierra; break;     // bosque muerto, camino, aldea
            }
            if (s == Tierra && (Raining() || DayNightWeather.Puddles > 0.3f)) s = Barro;     // still mud while the puddles last
            return s;
        }

        static bool NearWater(Vector3 p)
        {
            int c = MapGrid.ColOf(p.x), r = MapGrid.RowOf(p.z);
            for (int dr = -1; dr <= 1; dr++)
                for (int dc = -1; dc <= 1; dc++)
                    if (MapGrid.IdAt(c + dc, r + dr) == 4) return true;
            return false;
        }

        static DayNightWeather _sky;

        static bool Raining()
        {
            if (_sky == null) _sky = FindFirstObjectByType<DayNightWeather>();
            return _sky != null && (_sky.weather == WeatherType.Rain || _sky.weather == WeatherType.Storm);
        }

        public static string SurfaceName(int s) { return Surfaces[s]; }

        // ------------------------------------------------------------------------------------------ combat

        void Combat()
        {
            var c = _combat;

            // sword swing: armed when an attack starts, sounds at the end of the wind-up
            bool atk = c.IsAttacking;
            int f = atk ? c.AttackFrame(100, 50, 60) : 0;
            if (atk && (!_wasAttacking || c.ComboStep != _lastCombo || c.IsHeavyAttack != _lastHeavy || f < _lastAttackFrame))
                _swingArmed = true;
            if (_swingArmed && atk && f >= 46)
            {
                _swingArmed = false;
                if (c.IsHeavyAttack) Am.Play("sfx_espada_pesada", Feet, 0.85f, AudioChannel.Efectos, 0.05f, 0.1f);
                else if (c.ComboStep == 2)
                {
                    var src = Am.Play("sfx_espada_ligera", Feet, 0.9f, AudioChannel.Efectos, 0.04f, 0.05f);
                    if (src != null) src.pitch *= 0.88f;     // the finisher: a deeper swing
                }
                else Am.Play("sfx_espada_ligera", Feet, 0.75f, AudioChannel.Efectos, 0.08f, 0.15f);
            }
            if (!atk) _swingArmed = false;
            _wasAttacking = atk;
            _lastCombo = c.ComboStep;
            _lastHeavy = c.IsHeavyAttack;
            _lastAttackFrame = f;

            // roll: cloth and body; a footstep when he gets up
            bool dodging = c.IsDodging;
            if (dodging && !_wasDodging)
            {
                Am.Play("sfx_rodar", Feet, 0.8f, AudioChannel.Efectos, 0.06f, 0.1f);
                _landAt = Time.time + 0.17f;
            }
            _wasDodging = dodging;
            if (_landAt > 0f && Time.time >= _landAt) { _landAt = -1f; Step(0.5f); }

            // blocked blow and parry (a new one restarts its progress)
            bool block = c.IsBlockHit;
            if (block && (!_wasBlock || c.BlockProgress < _lastBlockProg - 0.05f))
                Am.Play("sfx_bloqueo", Feet, 0.8f, AudioChannel.Efectos, 0.06f, 0.1f);
            _wasBlock = block;
            _lastBlockProg = c.BlockProgress;

            bool parry = c.IsParrying;
            if (parry && (!_wasParry || c.ParryProgress < _lastParryProg - 0.05f))
                Am.Play("sfx_parada", Feet, 0.9f, AudioChannel.Efectos, 0.04f, 0.05f);
            _wasParry = parry;
            _lastParryProg = c.ParryProgress;

            // guard broken: thrown off balance while guarding, with no damage
            bool hurt = c.IsHurt;
            if (hurt && !_wasHurt && _wasGuarding && _damagedFrame != Time.frameCount)
                Am.Play("sfx_guardia_rota", Feet, 0.9f, AudioChannel.Efectos, 0.03f, 0.05f);
            _wasHurt = hurt;
            _wasGuarding = c.IsGuarding;

            // drawing and sheathing
            bool sheathing = c.IsSheathing;
            if (sheathing && !_wasSheathing)
                Am.Play(c.SheathingIn ? "sfx_envainar" : "sfx_desenvainar", Feet, 0.55f, AudioChannel.Efectos, 0.05f, 0.1f);
            _wasSheathing = sheathing;

            // back on his feet after falling
            bool dead = _health != null && _health.IsDead;
            if (_wasDead && !dead) Am.Play("sfx_reaparecer", null, 0.6f, AudioChannel.Efectos, 0f, 0f);
            _wasDead = dead;
        }

        void OnAnyDamaged(Health victim, float amount, Vector2 dir)
        {
            // the wet splat of the blood or Bruma that GroundMarks throws on the ground (same threshold)
            if (victim != null && Am != null && amount >= 1.5f && !WorldAudio.IsDoor(victim))
                Am.Play("sfx_salpicadura", victim.transform.position + Vector3.up * 0.5f, Mathf.Lerp(0.35f, 0.6f, Mathf.Clamp01(amount / 40f)),
                        AudioChannel.Efectos, 0.08f, 0.15f);
            if (victim == null || victim == _health || _combat == null || Am == null) return;
            if (victim.team == (_health != null ? _health.team : 0) || !_combat.IsAttacking) return;
            if (WorldAudio.IsDoor(victim)) return;     // a door: WorldAudio plays wood, not flesh
            bool strong = _combat.IsHeavyAttack || _combat.ComboStep == 2;
            Vector3 at = victim.transform.position + Vector3.up * 0.8f;
            Am.Play(strong ? "sfx_golpe_fuerte" : "sfx_golpe_carne", at, strong ? 1f : 0.85f, AudioChannel.Efectos, 0.07f, 0.1f);
        }

        void OnHeroDamaged(float amount, Vector2 dir)
        {
            _damagedFrame = Time.frameCount;
            if (_combat != null && _combat.IsBlockHit) return;      // the block makes its own sound
            Am.Play("sfx_dano", Feet, Mathf.Clamp(0.6f + amount / 60f, 0.6f, 1f), AudioChannel.Efectos, 0.06f, 0.05f);
        }

        void OnHeroDied()
        {
            Am.Play("sfx_muerte", null, 0.9f, AudioChannel.Efectos, 0f, 0f);
        }

        void OnExhausted()
        {
            if (Time.time < _tiredUntil) return;
            _tiredUntil = Time.time + 0.8f;
            Am.Play("sfx_cansado", null, 0.7f, AudioChannel.Efectos, 0.03f, 0f);
        }
    }
}
