using System.Collections.Generic;
using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Player;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.UI
{
    /// <summary>
    /// The hero's notebook (N). One page per skill branch, each one a plate of a bestiary whose beast is painted as its
    /// notes are learned (2026-12-30, claude/habilidades.md): the branches are the ones of Resources/Ramas. It can be
    /// read anywhere, but notes are only written inside a refuge, with a second press to confirm: they last the whole
    /// game. Opening it pauses the game. Nothing earns points yet and the notes do nothing yet.
    /// Then comes the diary (Journal): what the hero found out, by day, newest first. It opens on the diary
    /// when something new was written since the last look. After it, the page about himself ("Quién soy", 2026-12-25):
    /// who he was, why he came (told little by little), his skill and his six stats; the points that come after
    /// sleeping (HeroGrowth) are spent there, with a second press to confirm, and the notebook opens on it when there
    /// are new ones. Once the boy of the tower gave him his map, a last page
    /// shows it (SurvivorMap), with the cross where the Emboscador hides.
    /// This keeps the state and the keys; PixelHud draws the notebook as an open book (DrawNotebook).
    /// (2026-12-25: the old uGUI panel was removed.)
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class NotebookView : MonoBehaviour
    {
        [Header("Links")]
        [System.NonSerialized] public SkillBranchDef[] branches = new SkillBranchDef[0];
        public HeroProgress progress;
        public HeroCombat combat;
        public Health health;
        public Transform heroTransform;

        // where the notes sit on the page (in pixels of the sheet, y up): the arrows use it, to find the nearest note
        // in a direction
        const float PageW = Hud.HudBook.PageW, PageH = Hud.HudBook.PageH;

        sealed class NodeView
        {
            public SkillNode node;
            public Vector2 spot;
        }

        bool _open;
        int _branch, _selected;
        readonly List<NodeView> _nodes = new List<NodeView>();
        int _diaryScroll;

        bool OnDiary { get { return _branch == branches.Length; } }
        bool HasMap { get { return ChapterState.Has(SurvivorMap.Flag); } }
        int SelfIndex { get { return branches.Length + 1; } }
        bool OnSelf { get { return _branch == SelfIndex; } }
        int MapIndex { get { return branches.Length + 2; } }
        bool OnMap { get { return _branch == MapIndex; } }
        int Pages { get { return branches.Length + (HasMap ? 3 : 2); } }
        int _stat;
        bool _raising, _writing;

        public bool IsOpen { get { return _open; } }

        // ---- what PixelHud reads to draw the book
        public int Page { get { return _branch; } }
        public int PageCount { get { return Pages; } }
        public bool PageIsDiary { get { return OnDiary; } }
        public bool PageIsMap { get { return OnMap; } }
        public bool PageIsSelf { get { return OnSelf; } }
        /// <summary>The page about himself: the stat under the cursor, and whether E was pressed once on it.</summary>
        public HeroStat SelectedStat { get { return (HeroStat)_stat; } }
        public bool Raising { get { return _raising; } }

        /// <summary>His notes about himself come little by little: the first from the start, the second when he
        /// reaches Cenizal, the third after the first night asleep.</summary>
        public static bool OriginNoteKnown(int i)
        {
            switch (i)
            {
                case 0: return true;
                case 1: return ChapterState.Has(ChapterState.FlagCenizal);
                default: return ChapterState.Nights >= i - 1;
            }
        }
        public bool MapGiven { get { return HasMap; } }
        public int DiaryScroll { get { return _diaryScroll; } }
        public int SelectedNode { get { return _selected; } }
        public int NodeCount { get { return _nodes.Count; } }
        public SkillNode NodeAt(int i) { return i >= 0 && i < _nodes.Count ? _nodes[i].node : null; }
        /// <summary>The branch of the open page, or null on the others.</summary>
        public SkillBranchDef Branch { get { return _branch < branches.Length ? branches[_branch] : null; } }
        /// <summary>E was pressed once on the chosen note: once more writes it.</summary>
        public bool Writing { get { return _writing; } }
        /// <summary>The note just written and when (unscaled time), so the ink can spread over its drawing.</summary>
        public string JustWritten { get; private set; }
        public float JustWrittenAt { get; private set; }
        static bool _soon;
        /// <summary>He wakes up with something to write: it opens as soon as nothing else is going on.</summary>
        public static void OpenSoon() { _soon = true; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _soon = false; }

        /// <summary>There is a note to spend and one in this page he could write with it (its bookmark gets a red dot).</summary>
        public bool HasSomethingToWrite(int page)
        {
            if (page < 0 || page >= branches.Length || branches[page] == null || progress == null || progress.Points <= 0) return false;
            foreach (var n in branches[page].Nodes) if (progress.CanLearn(n)) return true;
            return false;
        }

        /// <summary>0 learned, 1 can be learned, 2 locked.</summary>
        public int NodeStateAt(int i) { return i >= 0 && i < _nodes.Count ? (int)StateOf(_nodes[i].node) : 2; }
        public int Points { get { return progress != null ? progress.Points : 0; } }
        public string RefugeName
        {
            get
            {
                Refuge r = heroTransform != null ? Refuge.At(heroTransform.position) : null;
                return r != null ? r.DisplayName : null;
            }
        }
        public string PageTitle(int i)
        {
            if (i < branches.Length) return branches[i] != null ? branches[i].DisplayName : "?";
            return i == branches.Length ? "Diario" : i == SelfIndex ? "Quién soy" : "Mapa";
        }

        void Awake()
        {
            branches = Resources.LoadAll<SkillBranchDef>("Ramas");
            System.Array.Sort(branches, delegate (SkillBranchDef a, SkillBranchDef b) { return a.Order.CompareTo(b.Order); });
        }

        void OnDisable()
        {
            if (_open) Close();
        }

        void Update()
        {
            if (combat == null || health == null) return;

            if (!_open)
            {
                bool pressed = DioramaInput.NotebookPressed();
                if (_soon && !BrumaPx.World.TimeJump.Running && !Inventory.MenuOpen) pressed = true;
                if (pressed && !Inventory.MenuOpen && !health.IsDead && !Talking()) Open();
                return;
            }

            if (DioramaInput.NotebookPressed() || DioramaInput.CancelPressed() || health.IsDead)
            {
                Close();
                return;
            }
            Tick();
        }

        bool Talking()
        {
            return combat.hero != null && combat.hero.dialogue != null && combat.hero.dialogue.IsOpen;
        }

        // ------------------------------------------------------------------------------------------ open and close

        void Open()
        {
            _open = true;
            _soon = false;
            Inventory.MenuOpen = true;
            combat.InputLocked = true;
            Time.timeScale = 0f;
            if (_branch >= Pages) _branch = branches.Length;
            bool fresh = HeroGrowth.Fresh;
            HeroGrowth.Fresh = false;
            if (fresh && HeroGrowth.Points > 0) _branch = SelfIndex;       // the red dots keep the rest in mind
            else if (fresh && progress != null && progress.Points > 0) _branch = Mathf.Min(_branch, branches.Length - 1);
            else if (Journal.Unread > 0) { _branch = branches.Length; _diaryScroll = 0; }
            ShowBranch(_branch);
        }

        void Close()
        {
            _open = false;
            Inventory.MenuOpen = false;
            combat.InputLocked = false;
            Time.timeScale = 1f;
        }

        void Tick()
        {
            Time.timeScale = 0f;

            Vector2Int step = DioramaInput.MenuStep();
            if (step != Vector2Int.zero)
            {
                if (OnDiary) ScrollDiary(-step.y);
                else if (OnSelf)
                {
                    if (step.y != 0) _stat = (_stat - step.y + HeroStatInfo.Count) % HeroStatInfo.Count;
                    _raising = false;
                }
                else if (!OnMap) MoveSelection(step);
            }

            int pages = Pages;
            int page = DioramaInput.PageStep();
            if (page != 0) ShowBranch((_branch + page + pages) % pages);

            if (DioramaInput.ConfirmPressed())
            {
                if (OnSelf) TryRaise();
                else TryLearn();
            }
        }

        // ------------------------------------------------------------------------------------------ pages

        void ShowBranch(int index)
        {
            _branch = Mathf.Clamp(index, 0, Pages - 1);
            // only the notes and where they sit on the page, for the arrows and for PixelHud
            _nodes.Clear();
            _selected = 0;
            _raising = _writing = false;
            if (OnSelf) return;
            if (OnDiary) { Journal.Unread = 0; _diaryScroll = Mathf.Clamp(_diaryScroll, 0, Mathf.Max(0, Journal.Entries.Count - 1)); return; }
            if (OnMap) return;
            var def = branches.Length > 0 && _branch < branches.Length ? branches[_branch] : null;
            if (def == null) return;
            foreach (var node in def.Nodes)
                _nodes.Add(new NodeView { node = node, spot = new Vector2(node.position.x * PageW, node.position.y * PageH) });
        }

        void ScrollDiary(int by)
        {
            _diaryScroll = Mathf.Clamp(_diaryScroll + by, 0, Mathf.Max(0, Journal.Entries.Count - 1));
        }

        // ------------------------------------------------------------------------------------------ state

        enum NodeState { Learned, Available, Locked }

        NodeState StateOf(SkillNode node)
        {
            if (progress != null && progress.IsLearned(node.id)) return NodeState.Learned;
            if (progress == null || progress.WithinReach(node)) return NodeState.Available;
            return NodeState.Locked;
        }

        void MoveSelection(Vector2Int step)
        {
            if (_nodes.Count == 0) return;
            Vector2 dir = new Vector2(step.x, step.y).normalized;
            Vector2 here = _nodes[_selected].spot;
            int best = -1;
            float bestScore = float.MaxValue;
            for (int i = 0; i < _nodes.Count; i++)
            {
                if (i == _selected) continue;
                Vector2 d = _nodes[i].spot - here;
                float dist = d.magnitude;
                if (dist < 0.01f) continue;
                float dot = Vector2.Dot(d / dist, dir);
                if (dot < 0.3f) continue;
                float score = dist / dot;
                if (score < bestScore) { bestScore = score; best = i; }
            }
            if (best < 0) return;
            _selected = best;
            _writing = false;
        }

        // the first press asks, the second one spends the point: there is no way back
        void TryRaise()
        {
            var stat = (HeroStat)_stat;
            if (!HeroGrowth.CanRaise(stat)) { _raising = false; return; }
            if (!_raising) { _raising = true; return; }
            _raising = false;
            if (!HeroGrowth.Raise(stat)) return;
            var am = BrumaPx.Audio.AudioManager.Instance;
            if (am != null) am.Play("ui_pluma", null, 0.8f, BrumaPx.Audio.AudioChannel.Interfaz, 0.03f, 0.05f);
        }

        // the same with a note: it is written in ink
        void TryLearn()
        {
            if (progress == null || _selected < 0 || _selected >= _nodes.Count) return;
            var node = _nodes[_selected].node;
            if (heroTransform == null || Refuge.At(heroTransform.position) == null || !progress.CanLearn(node)) { _writing = false; return; }
            if (!_writing) { _writing = true; return; }
            _writing = false;
            if (!progress.TryLearn(node)) return;
            JustWritten = node.id;
            JustWrittenAt = Time.unscaledTime;
            var am = BrumaPx.Audio.AudioManager.Instance;
            if (am != null) am.Play("ui_pluma", null, 0.8f, BrumaPx.Audio.AudioChannel.Interfaz, 0.03f, 0.05f);
        }
    }
}
