using System;
using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.UI
{
    /// <summary>
    /// The body window (B). A silhouette made of the zones of the body profile, each coloured by how far the Bruma
    /// has gone in it, with a red mark where a wound is open. Arrows pick a zone; the right side says what that zone
    /// takes away (every effect, how much now and the most it can take) and below it everything the whole body has
    /// lost so far. Opening it pauses the game. PixelHud draws the window (the wooden altarpiece); this class keeps
    /// the state, the keys and the treatment. (2026-12-25: the old uGUI blocks were removed.)
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BodyPanel : MonoBehaviour
    {
        [Header("Links")]
        public HeroBody body;
        public HeroCombat combat;
        public Health health;

        bool _open;
        int _selected;
        Inventory _inventory;
        string _flash = string.Empty;
        float _flashUntil;

        public bool IsOpen { get { return _open; } }
        /// <summary>The zone picked with the arrows (the pixel HUD draws the window from it).</summary>
        public int Selected { get { return _selected; } }
        /// <summary>The last treatment message while it is still shown, else empty.</summary>
        public string FlashText { get { return !string.IsNullOrEmpty(_flash) && Time.unscaledTime < _flashUntil ? _flash : string.Empty; } }

        bool _ready;

        void Start()
        {
            if (body == null || body.Count == 0) return;
            _inventory = body.GetComponent<Inventory>();
            _ready = true;
        }

        void OnDisable()
        {
            if (_open) Close();
        }

        void Update()
        {
            if (!_ready || combat == null || health == null) return;

            if (!_open)
            {
                bool pressed = DioramaInput.BodyPressed();
                if (pressed && !Inventory.MenuOpen && !health.IsDead && !Talking()) Open();
                return;
            }

            if (DioramaInput.BodyPressed() || DioramaInput.CancelPressed() || health.IsDead)
            {
                Close();
                return;
            }

            Time.timeScale = 0f;
            int treat = DioramaInput.TreatPressed();
            if (treat >= 0) Treat(treat);
            Vector2Int step = DioramaInput.MenuStep();
            if (step != Vector2Int.zero) MoveSelection(step);
        }

        bool Talking()
        {
            return combat.hero != null && combat.hero.dialogue != null && combat.hero.dialogue.IsOpen;
        }

        void Open()
        {
            _open = true;
            Inventory.MenuOpen = true;
            combat.InputLocked = true;
            Time.timeScale = 0f;
            int worst = body.WorstZone;
            _selected = worst >= 0 ? worst : Mathf.Max(0, body.IndexOf("torso"));
        }

        void Close()
        {
            _open = false;
            Inventory.MenuOpen = false;
            combat.InputLocked = false;
            Time.timeScale = 1f;
        }

        // ------------------------------------------------------------------------------------------ treatment

        void Flash(string text)
        {
            _flash = text;
            _flashUntil = Time.unscaledTime + 2.5f;
        }

        // 1 bandage, 2 salve, 3 cure: used on the selected zone with what is in the belt or the bag.
        void Treat(int kind)
        {
            if (_inventory == null || _selected < 0 || _selected >= body.Count) return;
            Func<ItemDef, bool> match;
            bool can;
            string lacks, cannot;
            if (kind == 0)
            {
                match = delegate (ItemDef i) { return i.ClosesWound; };
                can = body.CanBandage(_selected);
                lacks = "No te quedan vendas";
                cannot = "Esa zona no tiene una herida que vendar";
            }
            else if (kind == 1)
            {
                match = delegate (ItemDef i) { return i.Disinfects; };
                can = body.CanSalve(_selected);
                lacks = "No te queda ungüento";
                cannot = "Esa zona no tiene herida abierta ni Bruma";
            }
            else
            {
                match = delegate (ItemDef i) { return i.Effect == ItemEffect.CureZone; };
                can = body.CanCure(_selected);
                lacks = "No te queda nada para curar";
                cannot = "Esa zona no tiene Bruma";
            }
            if (!can)
            {
                Flash(cannot);
                return;
            }
            ItemDef used;
            if (!_inventory.TakeOne(match, out used))
            {
                Flash(lacks);
                return;
            }
            if (kind == 0) body.Bandage(_selected);
            else if (kind == 1) body.Salve(_selected, body.SalveRelief);
            else body.Cure(_selected, used.Amount * HeroOrigin.RemedyPower(used));
            Flash(body.Zone(_selected).displayName + ": hecho");
        }

        void MoveSelection(Vector2Int step)
        {
            if (body == null || body.Count == 0) return;
            Vector2 dir = new Vector2(step.x, step.y).normalized;
            Vector2 here = body.Zone(_selected).center;
            int best = -1;
            float bestScore = float.MaxValue;
            for (int i = 0; i < body.Count; i++)
            {
                if (i == _selected) continue;
                Vector2 d = body.Zone(i).center - here;
                float dist = d.magnitude;
                if (dist < 0.0001f) continue;
                float dot = Vector2.Dot(d / dist, dir);
                if (dot < 0.3f) continue;
                float score = dist / dot;
                if (score < bestScore) { bestScore = score; best = i; }
            }
            if (best >= 0) _selected = best;
        }
    }
}
