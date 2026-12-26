using System.Collections.Generic;
using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Player;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.UI
{
    /// <summary>
    /// The hero's notebook (N). One page per skill branch; every skill is a note on the page tied to the ones it needs
    /// with thread. It can be read anywhere, but points are only spent inside a refuge. Opening it pauses the game.
    /// For now the example branch has blank notes ("???") and nothing earns points yet.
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
        public SkillBranchDef[] branches = new SkillBranchDef[0];
        public HeroProgress progress;
        public HeroCombat combat;
        public Health health;
        public Transform heroTransform;

        // where the notes sit on the page (in the old page's pixels, y up): only the arrows use it, to find the
        // nearest note in a direction
        const float PageW = 596f, PageH = 290f, Margin = 34f;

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
        bool _raising;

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
        public string BranchSummary { get { var d = _branch < branches.Length ? branches[_branch] : null; return d != null ? d.Summary : string.Empty; } }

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
            Inventory.MenuOpen = true;
            combat.InputLocked = true;
            Time.timeScale = 0f;
            if (_branch >= Pages) _branch = branches.Length;
            if (HeroGrowth.Fresh && HeroGrowth.Points > 0) _branch = SelfIndex;       // the red dot keeps the diary in mind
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

            if (DioramaInput.AdvancePressed())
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
            _raising = false;
            if (OnSelf) { HeroGrowth.Fresh = false; return; }
            if (OnDiary) { Journal.Unread = 0; _diaryScroll = Mathf.Clamp(_diaryScroll, 0, Mathf.Max(0, Journal.Entries.Count - 1)); return; }
            if (OnMap) return;
            var def = branches.Length > 0 && _branch < branches.Length ? branches[_branch] : null;
            if (def == null) return;
            foreach (var node in def.Nodes)
                _nodes.Add(new NodeView { node = node, spot = new Vector2(node.position.x * (PageW - 2f * Margin), node.position.y * (PageH - 2f * Margin)) });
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
            if (progress == null || progress.PrerequisitesMet(node)) return NodeState.Available;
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

        void TryLearn()
        {
            if (progress == null || _selected < 0 || _selected >= _nodes.Count) return;
            if (heroTransform == null || Refuge.At(heroTransform.position) == null) return;
            progress.TryLearn(_nodes[_selected].node);
        }
    }
}
