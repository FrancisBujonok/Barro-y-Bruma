using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Player;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// The bag as a small window (the "caja de botica" of the HUD), in place of the cloth laid on the ground.
    /// Tab opens and closes it. Time slows to a crawl but does not stop, it makes a little noise, and a blow
    /// closes it at once. Arrows pick a space, Z uses the item, A S D F put it in a belt pocket (on an empty space
    /// they take that pocket back into the bag). PixelHud draws it; this class only keeps the state.
    /// The herbalist (BackgroundSkill.ManoVerde) uses dried herbs at a refuge to make a salve out of three.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BoticaWindow : MonoBehaviour
    {
        public const int Columns = 4;

        [Header("Links")]
        public Inventory inventory;
        public HeroCombat combat;
        public Health health;
        public DioramaHero hero;

        [Header("Feel")]
        [Range(0.02f, 1f)] public float slowScale = 0.12f;
        public float noiseRadius = 2.5f;
        public float noiseEvery = 0.8f;

        bool _open;
        int _cursor;
        float _noiseTimer, _openedAt, _flashUntil;
        string _flash = string.Empty;

        public bool IsOpen { get { return _open; } }
        public int Cursor { get { return _cursor; } }
        /// <summary>Seconds (unscaled) since it opened, for the lid animation.</summary>
        public float OpenAge { get { return Time.unscaledTime - _openedAt; } }
        public string Flash { get { return Time.unscaledTime < _flashUntil ? _flash : string.Empty; } }
        public int Rows { get { return inventory != null ? Mathf.CeilToInt(inventory.BagCapacity / (float)Columns) : 3; } }

        void Awake()
        {
            if (inventory == null) inventory = GetComponent<Inventory>();
            if (combat == null) combat = GetComponent<HeroCombat>();
            if (health == null) health = GetComponent<Health>();
            if (hero == null) hero = GetComponent<DioramaHero>();
        }

        void OnDisable()
        {
            if (_open) Close();
        }

        void Update()
        {
            if (inventory == null || combat == null || health == null) return;
            bool pressed = DioramaInput.BagPressed();

            if (!_open)
            {
                if (pressed && CanOpen()) Open();
                return;
            }
            if (pressed || DioramaInput.CancelPressed() || health.IsDead)
            {
                Close();
                return;
            }

            Time.timeScale = slowScale;

            Vector2Int step = DioramaInput.MenuStep();
            if (step != Vector2Int.zero) Move(step);

            int pocket = DioramaInput.BeltPressed();
            if (pocket >= 0)
            {
                if (_cursor < inventory.Bag.Count)
                {
                    if (!inventory.AssignToBelt(_cursor, pocket)) Say("No se pudo pasar al cinturón");
                }
                else if (!inventory.Unequip(pocket)) Say(inventory.GetBelt(pocket) == null ? "Ese bolsillo está vacío" : "El morral está lleno");
            }

            if (DioramaInput.LightPressed() && _cursor < inventory.Bag.Count)
            {
                var stack = inventory.Bag[_cursor];
                if (MakesSalve(stack.item)) MakeSalve();
                else if (!inventory.UseBag(_cursor)) Say(stack.item != null && stack.item.IsUsable ? "Ahora no hace falta" : "No se usa así");
            }

            _noiseTimer -= Time.unscaledDeltaTime;
            if (_noiseTimer <= 0f)
            {
                _noiseTimer = noiseEvery;
                NoiseBus.Emit(transform.position, noiseRadius);
            }
        }

        const int HerbsPerSalve = 3;

        /// <summary>In this hero's hands the item is the makings of a salve (the herbs, for the herbalist).</summary>
        public static bool MakesSalve(ItemDef item)
        {
            return item != null && item.Id == Merchants.HerbId && HeroOrigin.Has(BackgroundSkill.ManoVerde);
        }

        void MakeSalve()
        {
            var salve = Merchants.Item("unguento");
            if (salve == null) return;
            if (Refuge.At(transform.position) == null) { Say("Hace falta la calma de un refugio"); return; }
            if (Merchants.Herbs(inventory) < HerbsPerSalve) { Say("Hacen falta " + HerbsPerSalve + " hierbas"); return; }
            // the herbs may leave the space the salve needs, so they are taken first
            ItemDef herb = null;
            for (int i = 0; i < HerbsPerSalve; i++) inventory.TakeOne(x => x != null && x.Id == Merchants.HerbId, out herb);
            if (inventory.Add(salve, 1) > 0)
            {
                inventory.Add(herb, HerbsPerSalve);
                Say("No te cabe el ungüento");
                return;
            }
            Say("Mueles tres hierbas: un ungüento");
        }

        bool CanOpen()
        {
            if (Inventory.MenuOpen || health.IsDead || !combat.CanAct) return false;
            return !(hero != null && hero.dialogue != null && hero.dialogue.IsOpen);
        }

        void Open()
        {
            _open = true;
            _openedAt = Time.unscaledTime;
            Inventory.MenuOpen = true;
            combat.InputLocked = true;
            _cursor = Mathf.Clamp(_cursor, 0, inventory.BagCapacity - 1);
            _noiseTimer = noiseEvery;
            health.Damaged += OnHit;
            Time.timeScale = slowScale;
            NoiseBus.Emit(transform.position, noiseRadius);
        }

        void Close()
        {
            _open = false;
            Inventory.MenuOpen = false;
            combat.InputLocked = false;
            Time.timeScale = 1f;
            health.Damaged -= OnHit;
        }

        void OnHit(float amount, Vector2 dir)
        {
            if (_open) Close();
        }

        void Move(Vector2Int step)
        {
            int col = Mathf.Clamp(_cursor % Columns + step.x, 0, Columns - 1);
            int row = Mathf.Clamp(_cursor / Columns - step.y, 0, Rows - 1);
            int idx = row * Columns + col;
            if (idx < inventory.BagCapacity) _cursor = idx;
        }

        void Say(string text)
        {
            _flash = text;
            _flashUntil = Time.unscaledTime + 2f;
        }
    }
}
