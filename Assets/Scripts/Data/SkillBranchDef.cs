using System;
using System.Collections.Generic;
using UnityEngine;

namespace BrumaPx.Data
{
    /// <summary>
    /// One note of a skill branch. Its place in the list says which part of the plate it paints: the first one is zone
    /// 1 of the picture, the second one zone 2 (tools/menu/bestiario).
    /// </summary>
    [Serializable]
    public sealed class SkillNode
    {
        [Tooltip("Unique id across all branches, e.g. zorro.1")]
        public string id = "branch.1";
        public string title = "???";
        [TextArea(2, 4)] public string description = string.Empty;
        [Tooltip("A habit (\"Costumbre\"): it always counts. Off: a knack (\"Maña\"), for a certain moment.")]
        public bool passive;
        [Tooltip("Place on the page: x and y between 0 and 1, y = 1 at the top.")]
        public Vector2 position = new Vector2(0.5f, 0.5f);
        [Tooltip("How far the pointing hand stays, in pixels. Negative: the hand comes from the right.")]
        public int reach = 9;
        [Tooltip("Where its letter goes, in pixels of the page from the top-left corner.")]
        public Vector2Int letter;
        [Min(1)] public int cost = 1;
        [Tooltip("Ids of the notes that must be learned first.")]
        public string[] requires = new string[0];
        [Tooltip("One of the notes above is enough (a den has more than one way in). Off: all of them.")]
        public bool anyOf;
        [Tooltip("The stat it asks for. With two, either of them will do.")]
        public HeroStat[] stats = new HeroStat[0];
        [Range(0, 7)] public int statNeeded;
    }

    /// <summary>
    /// A branch of skills: one page of the notebook, drawn as a plate of an old bestiary (claude/habilidades.md). The
    /// pictures are Resources/Hud/Bestiario/&lt;id&gt;.png and &lt;id&gt;_zonas.png. All the branches of Resources/Ramas go in the
    /// notebook, by Order. What each note does is asked for elsewhere, by its id.
    /// Create from the menu "Barro y Bruma/Skill Branch".
    /// </summary>
    [CreateAssetMenu(menuName = "Barro y Bruma/Skill Branch", fileName = "NewBranch")]
    public sealed class SkillBranchDef : ScriptableObject
    {
        [SerializeField, Tooltip("The name of its pictures in Resources/Hud/Bestiario.")] string _id = string.Empty;
        [SerializeField] int _order;
        [SerializeField, Tooltip("On the bookmark.")] string _displayName = "Rama";
        [SerializeField, Tooltip("At the top of the text page: \"Del zorro\".")] string _heading = string.Empty;
        [SerializeField, Tooltip("What it is about: \"Sombra\".")] string _school = string.Empty;
        [SerializeField] HeroStat[] _stats = new HeroStat[0];
        [SerializeField, Tooltip("Which picture of capitulares.png replaces the first letter of the text (-1: none).")] int _capital = -1;
        [SerializeField, TextArea(3, 6)] string _summary = string.Empty;
        [SerializeField] List<SkillNode> _nodes = new List<SkillNode>();

        public string Id { get { return _id; } }
        public int Order { get { return _order; } }
        public string DisplayName { get { return _displayName; } }
        public string Heading { get { return string.IsNullOrEmpty(_heading) ? _displayName : _heading; } }
        public string School { get { return _school; } }
        public HeroStat[] Stats { get { return _stats; } }
        public int Capital { get { return _capital; } }
        public string Summary { get { return _summary; } }
        public IReadOnlyList<SkillNode> Nodes { get { return _nodes; } }

        public SkillNode Find(string id)
        {
            for (int i = 0; i < _nodes.Count; i++)
                if (_nodes[i].id == id) return _nodes[i];
            return null;
        }
    }
}
