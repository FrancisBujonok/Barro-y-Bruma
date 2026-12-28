using System;
using System.Collections.Generic;
using BrumaPx.Data;
using BrumaPx.Player;
using BrumaPx.UI.Hud;
using BrumaPx.World;

namespace BrumaPx.Dialogue
{
    /// <summary>
    /// One step of a conversation with answers (claude/capitulo-1-logica.md): what the NPC says (lines, each with an
    /// optional [mood] tag) and, after the last line, the answers the hero can pick. A node without answers closes
    /// the conversation when its last line is read. Nodes are built by code each time (Chapter1Talk), so they can
    /// read the state of the story.
    /// An answer may come from who the hero is (2026-12-28, claude/simbolos-y-eleccion.md): Own, only for one
    /// background, and Check, for whoever has enough of a stat. The box draws their mark beside them.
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

        /// <summary>An answer only the hero of that background has (its id): the others never see it. once: flag of
        /// the story set when it is picked; the answer does not come back after that (null: it always does).</summary>
        public DialogueNode Own(string background, string text, Func<DialogueNode> next, Action effect = null, string once = null)
        {
            if (HeroOrigin.Is(background) && !ChapterState.Has(once))
                choices.Add(new DialogueChoice { text = text, next = next, effect = Once(effect, once), mark = background });
            return this;
        }

        /// <summary>An answer that asks for a stat. Everyone sees it; without enough it is dim and says how much is
        /// missing, so it is worth coming back after raising it. once: as in Own.</summary>
        public DialogueNode Check(HeroStat stat, int need, string text, Func<DialogueNode> next, Action effect = null, string once = null)
        {
            if (ChapterState.Has(once)) return this;
            choices.Add(new DialogueChoice
            {
                text = text, next = next, effect = Once(effect, once), mark = HudSymbols.Of(stat), need = need,
                enabled = () => HeroOrigin.Stat(stat) >= need,
                unavailable = HeroStatInfo.Label(stat) + " " + HeroOrigin.Stat(stat) + " de " + need
            });
            return this;
        }

        static Action Once(Action effect, string flag)
        {
            if (string.IsNullOrEmpty(flag)) return effect;
            return () => { ChapterState.Set(flag); if (effect != null) effect(); };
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
        /// <summary>Mark drawn before it (HudSymbols): the background or the stat it comes from. Null: a common answer.</summary>
        public string mark;
        /// <summary>How much of the stat it asks for (0 when it comes from a background).</summary>
        public int need;

        /// <summary>Where it comes from, in words: "Ratero", "Labia 4". Empty for a common answer.</summary>
        public string MarkLabel { get { return mark == null ? string.Empty : HudSymbols.Label(mark) + (need > 0 ? " " + need : string.Empty); } }

        public bool Enabled { get { return enabled == null || enabled(); } }

        /// <summary>The text as the box shows it: with the reason when it cannot be picked.</summary>
        public string Label { get { return Enabled || string.IsNullOrEmpty(unavailable) ? text : text + " (" + unavailable + ")"; } }
    }
}
