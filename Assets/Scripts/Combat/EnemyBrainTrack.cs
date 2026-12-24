using UnityEngine;

namespace BrumaPx.Combat
{
    public sealed partial class EnemyBrain
    {
        /// <summary>
        /// A fresh print of the hero's trail (GroundMarks): an enemy that is calm, searching or already on the trail
        /// goes to it as it would to a noise. False when it is busy (chasing, attacking, staggered, dead, asleep).
        /// </summary>
        public bool FollowTrack(Vector3 point)
        {
            if (Dormant || profile == null) return false;
            if (_state != State.Idle && _state != State.Search && _state != State.Investigate) return false;
            if (_heroHealth != null && _heroHealth.IsDead) return false;
            _lastKnown = point;
            if (_state != State.Investigate) EnterState(State.Investigate);
            else _stateTime = 0f;
            return true;
        }
    }
}
