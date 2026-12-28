using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Player;
using BrumaPx.Save;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// The door of a building. Unlocked: the interact key swings it open (and shut again). Locked (a padlock): it
    /// only gives way to blows; the hero's attacks hit its Health and when that runs out the leaf is swapped for
    /// the broken pieces and the doorway is free for good. Either way the blocker in the doorway goes away.
    /// The thief (BackgroundSkill.Ganzua) can also pick a padlock, without noise; boards still have to be broken.
    /// </summary>
    public sealed class BuildingDoor : MonoBehaviour
    {
        [Tooltip("The leaf, pivoting on its hinge (this object's own pivot is the hinge).")]
        public Transform leaf;
        [Tooltip("What is left after breaking it (hidden until then).")]
        public GameObject broken;
        [Tooltip("Boards nailed across the leaf, shown only while locked (houses). Without them the lock is a padlock.")]
        public GameObject bars;
        public WorldObstacle blocker;
        public Health health;
        public bool locked;
        [Tooltip("Degrees the leaf turns about the hinge to open (positive swings it inwards).")]
        public float openYaw = 100f;
        [Tooltip("Where the hero stands to use it, in local space.")]
        public Vector3 promptPoint;
        [Tooltip("The same from inside the room.")]
        public Vector3 insidePoint;
        public bool hasInside;
        [Tooltip("Half sizes of the doorway (local x, z).")]
        public Vector2 gap;
        public float reach = 1.5f;
        public string lockedText = "Cerrada con candado: se puede romper a golpes";
        public string pickText = "[Interactuar] Abrir el candado con las ganzúas";
        [Tooltip("Seconds the thief takes to pick the padlock.")]
        public float pickSeconds = 2.6f;
        public string barredText = "Tapiada con tablas: se puede romper a golpes";

        public bool IsOpen { get { return _open || _broken; } }

        /// <summary>
        /// Someone inside may refuse to open (NpcFate: the hero marked by the guard, at the houses of Cenizal).
        /// Returns why, or null to let the door open.
        /// </summary>
        public static System.Func<BuildingDoor, string> Refusal;
        public bool IsBroken { get { return _broken; } }

        bool _open, _broken;
        float _t, _shake;
        Quaternion _rest;
        float _cooldown;

        void Awake()
        {
            if (leaf != null) _rest = leaf.localRotation;
            if (broken != null) broken.SetActive(false);
            if (bars != null) bars.SetActive(locked);
        }

        void OnEnable()
        {
            if (health != null)
            {
                health.Damaged += OnDamaged;
                health.Died += Break;
            }
        }

        void OnDisable()
        {
            if (health != null)
            {
                health.Damaged -= OnDamaged;
                health.Died -= Break;
            }
        }

        void OnDamaged(float amount, Vector2 dir) { _shake = 0.25f; }

        /// <summary>Somebody beats on it from inside: the leaf jolts against its boards.</summary>
        public void Rattle() { if (!_broken) _shake = 0.25f; }

        string Key { get { return WorldState.PlaceKey("puerta", transform.position); } }

        Building _house;
        WorldObstacle _leafBox;

        bool HeroInside { get { return _house != null && _house.HeroInside; } }

        // The open leaf is as solid as the closed one: a thin box where it rests, on while it is open.
        void MakeLeafBox()
        {
            if (leaf == null || gap.x <= 0f) return;
            bool alongX = gap.x >= gap.y;
            float w = (alongX ? gap.x : gap.y) * 2f;
            // the middle of the closed leaf from the hinge, turned with it
            Vector3 mid = new Vector3(blocker != null ? blocker.transform.localPosition.x : 0f, 0f, blocker != null ? blocker.transform.localPosition.z : 0f);
            Vector3 open = Quaternion.Euler(0f, openYaw, 0f) * mid;
            var go = new GameObject("Leaf open");
            go.transform.SetParent(transform, false);
            go.transform.localPosition = open;
            _leafBox = go.AddComponent<WorldObstacle>();
            _leafBox.kind = WorldObstacle.Kind.Box;
            // square to the map: the leaf rests a little past the right angle, across the wall
            Vector3 dir = transform.TransformDirection(open);
            _leafBox.halfSize = Mathf.Abs(dir.x) > Mathf.Abs(dir.z) ? new Vector2(w * 0.42f, 0.06f) : new Vector2(0.06f, w * 0.42f);
            _leafBox.enabled = false;
        }

        void Start()
        {
            _house = GetComponentInParent<Building>();
            MakeLeafBox();
            if (_house != null && hasInside) gameObject.AddComponent<DoorGlimmer>().Setup(this, _house);
            // broken in an earlier session: it stays broken, without the message
            if (WorldState.DoorsBroken.Contains(Key)) Break(false);
            else if (locked && bars == null && WorldState.DoorsUnlocked.Contains(Key)) SetLocked(false);
        }

        /// <summary>Breaks the door at once (blows, or a story event).</summary>
        public void Break() { Break(true); }

        void Break(bool announce)
        {
            if (_broken) return;
            _broken = true;
            WorldState.DoorsBroken.Add(Key);
            if (leaf != null) leaf.gameObject.SetActive(false);
            if (broken != null) broken.SetActive(true);
            if (blocker != null) blocker.enabled = false;
            if (health != null) health.gameObject.SetActive(false);
            if (announce) MapWorld.Banner("La puerta cede.", 2.5f);
        }

        public void Unlock() { SetLocked(false); }

        // the padlock gave way to the thief: it stays off
        void Picked()
        {
            if (_broken || !locked) return;
            Unlock();
            WorldState.DoorsUnlocked.Add(Key);
            MapWorld.Banner("El candado cede sin un ruido.", 2.5f);
        }

        /// <summary>Locks or unlocks the door (and shows or hides the boards nailed across it).</summary>
        public void SetLocked(bool on)
        {
            locked = on;
            if (bars != null) bars.SetActive(on && !_broken);
        }

        void Update()
        {
            if (!_broken && leaf != null)
            {
                _t = Mathf.MoveTowards(_t, _open ? 1f : 0f, Time.deltaTime / 0.35f);
                float yaw = Mathf.SmoothStep(0f, openYaw, _t);
                if (_shake > 0f)
                {
                    _shake -= Time.deltaTime;
                    yaw += Mathf.Sin(Time.time * 70f) * 2.5f * (_shake / 0.25f);
                }
                leaf.localRotation = _rest * Quaternion.Euler(0f, yaw, 0f);
                if (blocker != null) blocker.enabled = _t < 0.5f;
                if (_leafBox != null) _leafBox.enabled = _t > 0.95f;
            }
            else if (_leafBox != null) _leafBox.enabled = false;
            if (_broken || HeroTask.Busy) return;

            var hero = DioramaHeroCache.Hero;
            if (hero == null) return;
            bool inside = HeroInside;
            Vector3 d = transform.TransformPoint(inside && hasInside ? insidePoint : promptPoint) - hero.position;
            d.y = 0f;
            float r = inside && hasInside ? reach + 0.25f : reach;
            if (d.sqrMagnitude > r * r) return;

            if (locked)
            {
                if (bars == null && HeroOrigin.Has(BackgroundSkill.Ganzua))
                {
                    MapLoot.SetPrompt(pickText);
                    if (Time.unscaledTime < _cooldown || !DioramaInput.InteractPressed()) return;
                    _cooldown = Time.unscaledTime + 0.4f;
                    HeroTask.Begin("Tanteas el candado", pickSeconds, 0f, "ui_cursor", Picked);
                    return;
                }
                MapLoot.SetPrompt(bars != null ? barredText : lockedText);
                return;
            }
            MapLoot.SetPrompt(_open ? "[Interactuar] Cerrar la puerta" : (inside ? "[Interactuar] Abrir la puerta para salir" : "[Interactuar] Abrir la puerta"));
            if (Time.unscaledTime < _cooldown || !DioramaInput.InteractPressed()) return;
            _cooldown = Time.unscaledTime + 0.4f;
            if (!_open && Refusal != null)
            {
                string why = Refusal(this);
                if (why != null)
                {
                    _shake = 0.25f;            // the leaf jolts against the bar on the other side
                    MapWorld.Banner(why, 3f);
                    return;
                }
            }
            _open = !_open;
        }
    }
}
