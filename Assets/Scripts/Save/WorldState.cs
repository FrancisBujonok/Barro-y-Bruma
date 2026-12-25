using System.Collections.Generic;
using UnityEngine;

namespace BrumaPx.Save
{
    /// <summary>
    /// What has changed in the world since the game started: who is dead, what was picked up from the ground,
    /// which doors were broken (or unlocked with a picklock) and which hidden wardrobes were pushed aside. The map builds its chunks the first
    /// time the hero gets near, so each of those things asks here when it is created. A saved game fills it back.
    /// </summary>
    public static class WorldState
    {
        /// <summary>Enemies and bosses that died, by the name the map gives them ("Infectado k12.2", "Jefe Rey Sapo").</summary>
        public static readonly HashSet<string> Killed = new HashSet<string>();
        public static readonly HashSet<string> LootTaken = new HashSet<string>();
        public static readonly HashSet<string> DoorsBroken = new HashSet<string>();
        public static readonly HashSet<string> DoorsUnlocked = new HashSet<string>();
        public static readonly HashSet<string> WardrobesOpened = new HashSet<string>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Clear(); }

        public static void Clear()
        {
            Killed.Clear();
            LootTaken.Clear();
            DoorsBroken.Clear();
            DoorsUnlocked.Clear();
            WardrobesOpened.Clear();
        }

        /// <summary>Key of something that always stands in the same place (rounded to 25 cm).</summary>
        public static string PlaceKey(string kind, Vector3 p)
        {
            return kind + ":" + Mathf.RoundToInt(p.x * 4f) + "," + Mathf.RoundToInt(p.z * 4f);
        }
    }
}
