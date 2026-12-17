using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.Combat
{
    /// <summary>
    /// A boss's own moves (the Rey Sapo's hop and tongue). A component on the same object implements it; while the
    /// chase runs EnemyBrain asks it whether to start one, and then hands it every frame until it says it is done.
    /// </summary>
    public interface IBossMoves
    {
        /// <summary>The hero is seen at <paramref name="dist"/>: start a move now? (true = the brain goes to Special.)</summary>
        bool TryStart(Vector3 toHero, float dist);
        /// <summary>One frame of the running move; false when it is over (the brain goes back to the chase).</summary>
        bool Tick(float dt);
        /// <summary>The move is cut short (death, respawn, a lair change). Must let go of the hero.</summary>
        void Cancel();
    }

    /// <summary>Third part of EnemyBrain: the hook for boss moves and the attack tempo.</summary>
    public sealed partial class EnemyBrain
    {
        /// <summary>
        /// How much faster the bite comes (1 = as in the profile). The Rey Sapo bites faster in his second phase.
        /// The sprite and the sound read the same numbers.
        /// </summary>
        [System.NonSerialized] public float attackTempo = 1f;

        public float AttackStartupNow { get { return profile.AttackStartup / Mathf.Max(0.2f, attackTempo); } }
        public float AttackRecoveryNow { get { return profile.AttackRecovery / Mathf.Max(0.2f, attackTempo); } }

        IBossMoves _moves;
        bool _movesLooked;

        IBossMoves Moves
        {
            get
            {
                if (!_movesLooked)
                {
                    _movesLooked = true;
                    _moves = GetComponent<IBossMoves>();
                }
                return _moves;
            }
        }

        bool TryStartSpecial(Vector3 toHero, float dist)
        {
            var m = Moves;
            if (m == null || !m.TryStart(toHero, dist)) return false;
            _attack.Cancel();
            EnterState(State.Special);
            return true;
        }

        void TickSpecial(float dt)
        {
            var m = Moves;
            if (m != null && m.Tick(dt)) return;
            if (_state != State.Special) return;   // the move already handed over (a bite, a reel)
            _state = State.Chase;     // straight, not through EnterState: the move ended by itself
            _stateTime = 0f;
            _bestDist = float.MaxValue;
            _stallTime = 0f;
            _lostTime = 0f;
            if (_hero != null) _lastKnown = _hero.transform.position;
        }

        void CancelSpecial()
        {
            var m = Moves;
            if (m != null) m.Cancel();
        }

        // ---------------------------------------------------------------------------- what a move may use

        public Transform Hero { get { return _hero != null ? _hero.transform : null; } }
        public HeroCombat HeroFight { get { return _heroCombat; } }
        public bool HeroDead { get { return _heroHealth != null && _heroHealth.IsDead; } }

        /// <summary>Moves the body through walls and the hero like any step of its own.</summary>
        public void MoveBy(Vector3 delta) { Step(delta); }

        /// <summary>Moves it through the air: over rocks and props, not through walls (the hop).</summary>
        public void FlyBy(Vector3 delta) { Step(delta, true); }

        /// <summary>Turns at once towards <paramref name="dir"/> (snapped to the 8 views like the rest).</summary>
        public void TurnTo(Vector3 dir)
        {
            dir.y = 0f;
            if (dir.sqrMagnitude < 0.0001f) return;
            FaceDir(dir);
            transform.rotation = Quaternion.Euler(0f, _targetYaw, 0f);
        }

        /// <summary>Turns at most <paramref name="degPerSec"/> towards <paramref name="dir"/>.</summary>
        public void TurnToward(Vector3 dir, float degPerSec, float dt)
        {
            dir.y = 0f;
            if (dir.sqrMagnitude < 0.0001f) return;
            float want = Mathf.Round(Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg / 45f) * 45f;
            float yaw = Mathf.MoveTowardsAngle(transform.eulerAngles.y, want, degPerSec * dt);
            transform.rotation = Quaternion.Euler(0f, yaw, 0f);
            _targetYaw = yaw;
        }

        /// <summary>Starts its normal attack at once (the bite after the tongue pulled the hero in).</summary>
        public void AttackNow()
        {
            if (_hero == null || _state == State.Dead) return;
            _state = State.Chase;
            StartAttack(Flat(_hero.transform.position - transform.position));
        }

        /// <summary>Reels for <paramref name="seconds"/> (the hero cut the tongue).</summary>
        public void Reel(float seconds)
        {
            if (_state == State.Dead) return;
            _state = State.Chase;
            EnterStagger(seconds);
        }

        /// <summary>A blow of a move: the same rules as its bite (roll, guard, parry, armour, Bruma).</summary>
        public void HitHero(float damage, Vector3 from)
        {
            if (_hero == null || HeroDead) return;
            Vector2 dir = new Vector2(_hero.transform.position.x - from.x, _hero.transform.position.z - from.z);
            dir = dir.sqrMagnitude > 1e-4f ? dir.normalized : new Vector2(transform.forward.x, transform.forward.z);
            if (_heroCombat != null) _heroCombat.ReceiveAttack(this, damage, dir);
            else if (_heroHealth != null) _heroHealth.TakeDamage(damage, dir);
        }
    }
}
