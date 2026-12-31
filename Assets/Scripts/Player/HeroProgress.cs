using System;
using System.Collections.Generic;
using BrumaPx.Data;
using UnityEngine;

namespace BrumaPx.Player
{
    /// <summary>
    /// The notes the hero has still to write (one for each level that settles, HeroGrowth) and which notes of the
    /// bestiary he has learned. What each one does is in HeroSkills. (The points that raise stats are HeroGrowth's.)
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class HeroProgress : MonoBehaviour
    {
        [SerializeField, Min(0)] int points;

        readonly HashSet<string> _learned = new HashSet<string>();

        public int Points { get { return points; } }
        public event Action Changed;

        void Awake()
        {
            HeroSkills.Read(this);
            if (GetComponent<HeroKnacks>() == null) gameObject.AddComponent<HeroKnacks>();
        }

        void Raise()
        {
            HeroSkills.Read(this);
            if (Changed != null) Changed();
        }

        public bool IsLearned(string id)
        {
            return _learned.Contains(id);
        }

        public bool PrerequisitesMet(SkillNode node)
        {
            if (node.requires == null || node.requires.Length == 0) return true;
            for (int i = 0; i < node.requires.Length; i++)
                if (_learned.Contains(node.requires[i]) == node.anyOf) return node.anyOf;
            return !node.anyOf;
        }

        /// <summary>The stat a note asks for (either one, when it names two).</summary>
        public static bool StatsMet(SkillNode node)
        {
            if (node.statNeeded <= 0 || node.stats == null || node.stats.Length == 0) return true;
            for (int i = 0; i < node.stats.Length; i++)
                if (HeroOrigin.Stat(node.stats[i]) >= node.statNeeded) return true;
            return false;
        }

        /// <summary>Nothing but the points stands between the hero and the note.</summary>
        public bool WithinReach(SkillNode node) { return PrerequisitesMet(node) && StatsMet(node); }

        public bool CanLearn(SkillNode node)
        {
            return node != null && !_learned.Contains(node.id) && points >= node.cost && WithinReach(node);
        }

        public bool TryLearn(SkillNode node)
        {
            if (!CanLearn(node)) return false;
            points -= node.cost;
            _learned.Add(node.id);
            Raise();
            return true;
        }

        public IEnumerable<string> Learned { get { return _learned; } }

        /// <summary>Puts back points and learned nodes (a saved game).</summary>
        public void Restore(int savedPoints, string[] learned)
        {
            points = Mathf.Max(0, savedPoints);
            _learned.Clear();
            if (learned != null)
                for (int i = 0; i < learned.Length; i++) if (!string.IsNullOrEmpty(learned[i])) _learned.Add(learned[i]);
            Raise();
        }

        public void AddPoints(int amount)
        {
            points = Mathf.Max(0, points + amount);
            Raise();
        }
    }
}
