using System;
using System.Collections.Generic;

namespace BrumaPx.Dialogue
{
    /// <summary>
    /// One step of a conversation with answers (claude/capitulo-1-logica.md): what the NPC says (lines, each with an
    /// optional [mood] tag) and, after the last line, the answers the hero can pick. A node without answers closes
    /// the conversation when its last line is read. Nodes are built by code each time (Chapter1Talk), so they can
    /// read the state of the story.
    /// </summary>
    public sealed class DialogueNode
    {
        public string[] lines = new string[0];
        public readonly List<DialogueChoice> choices = new List<DialogueChoice>();
        /// <summary>Runs when the node starts (after the answer that led here).</summary>
        public Action onEnter;

        public DialogueNode(params string[] lines) { this.lines = lines ?? new string[0]; }

        /// <summary>Adds an answer. next builds the node it leads to (null: the talk ends).</summary>
        public DialogueNode Choice(string text, Func<DialogueNode> next, Action effect = null, Func<bool> enabled = null, string unavailable = null)
        {
            choices.Add(new DialogueChoice { text = text, next = next, effect = effect, enabled = enabled, unavailable = unavailable });
            return this;
        }
    }

    public sealed class DialogueChoice
    {
        public string text;
        public Func<DialogueNode> next;
        public Action effect;
        /// <summary>Null: always. False: shown dim with the unavailable note, and cannot be picked.</summary>
        public Func<bool> enabled;
        public string unavailable;

        public bool Enabled { get { return enabled == null || enabled(); } }

        /// <summary>The text as the box shows it: with the reason when it cannot be picked.</summary>
        public string Label { get { return Enabled || string.IsNullOrEmpty(unavailable) ? text : text + " (" + unavailable + ")"; } }
    }
}
