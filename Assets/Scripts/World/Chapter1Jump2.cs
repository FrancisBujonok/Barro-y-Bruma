using System.Collections.Generic;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// What the second jump changes in the look of the map (claude/capitulo-1-logica.md, "Lo que cambia en el segundo
    /// salto", decisions of Francis):
    /// - a plague pyre burns in the fields north of Cenizal (Blender building PiraPeste, with its fire, lights and
    ///   smoke), with a handcart of dead waiting beside it;
    /// - three more houses of Cenizal are boarded up, a red cross daubed on their doors and no smoke from their
    ///   chimneys (houses 3, 4 and 6 of MapWorld.CenizalHouses);
    /// - if the doctor fled (Stage4, medico_huyo), his camp is found turned over (CampamentoMedicoRevuelto).
    /// </summary>
    public static class Jump2Scenery
    {
        public static readonly Vector3 PyreAt = new Vector3(238f, 0f, 160f);
        static readonly Vector3 Square = new Vector3(236.7f, 0f, 131.1f);
        static readonly string[] PlaguedHouses = { "_casa3", "_casa4", "_casa6" };
        const string Camp = "CampamentoMedico", CampTurned = "CampamentoMedicoRevuelto", Cross = "CruzPeste";

        static GameObject _pyre;
        static float _lookAt;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            _pyre = null;
            _lookAt = 0f;
        }

        /// <summary>A house the plague closed at the second jump (MapWorld boards it up as it spawns).</summary>
        public static bool Plagued(string markerId)
        {
            if (ChapterState.Jump < 2 || string.IsNullOrEmpty(markerId)) return false;
            foreach (var s in PlaguedHouses) if (markerId.EndsWith(s)) return true;
            return false;
        }

        /// <summary>The doctor's camp as it is now: turned over once he fled.</summary>
        public static string CampBuilding { get { return ChapterState.Has(Stage4.MedicoHuyo) ? CampTurned : Camp; } }

        public static void OnJumped(int jump)
        {
            _lookAt = 0f;
            if (ChapterState.Jump >= 2) Refresh();
        }

        public static void Expect()
        {
            if (ChapterState.Jump < 2) return;
            Journal.Expect("pira_cenizal", PyreAt, 11f, "La pira",
                "En los campos al norte de Cenizal queman a los muertos de la peste. Tres cuerpos envueltos arden sobre la leña y en una carretilla espera otro.");
            Journal.Expect("casas_cruz", Square, 16f, "Cruces rojas",
                "En Cenizal clavaron tablas en tres puertas más y les pintaron una cruz roja. La peste entró en esas casas.");
        }

        /// <summary>Outside only, twice a second (NpcFate.Tick).</summary>
        public static void Tick(Vector3 hero)
        {
            if (ChapterState.Jump < 2 || Time.time < _lookAt) return;
            _lookAt = Time.time + 1f;
            var w = MapWorld.Current;
            if (w == null) return;
            Vector3 d = PyreAt - hero;
            d.y = 0f;
            float dist = d.magnitude;
            if (_pyre == null && dist < 75f)
            {
                _pyre = w.SpawnBuilding("PiraPeste", PyreAt, 0f, w.transform);
                ClearAround(PyreAt, 5f);
            }
            else if (_pyre != null && dist > 110f) { Object.Destroy(_pyre); _pyre = null; }
            Refresh();
        }

        // the field was cleared for the fire: no bush or tree of the scatter grows through it
        static void ClearAround(Vector3 at, float radius)
        {
            foreach (var p in Object.FindObjectsByType<WorldProp>(FindObjectsSortMode.None))
            {
                if (p == null) continue;
                Vector3 d = p.transform.position - at;
                d.y = 0f;
                if (d.magnitude < radius + Mathf.Max(p.halfLength, p.halfWidth) * 0.5f) p.gameObject.SetActive(false);
            }
        }

        // the houses and the camp that are loaded now (the ones spawned later come out right from MapWorld)
        static void Refresh()
        {
            var w = MapWorld.Current;
            if (w == null) return;
            var all = new List<Building>(Building.All);
            foreach (var b in all)
            {
                if (b == null) continue;
                if (b.name == Camp && ChapterState.Has(Stage4.MedicoHuyo))
                {
                    var g = w.SpawnBuilding(CampTurned, b.transform.position, b.transform.eulerAngles.y, b.transform.parent);
                    if (g != null) Object.Destroy(b.gameObject);
                    continue;
                }
                int sp = b.name.LastIndexOf(' ');
                if (sp >= 0 && Plagued(b.name.Substring(sp + 1))) Board(b, w);
            }
        }

        static void Board(Building b, MapWorld w)
        {
            var painted = b.transform.Find(Cross);
            if (painted != null)
            {
                // the door gave way: the cross went with its boards
                if (b.door != null && b.door.IsBroken && painted.gameObject.activeSelf) painted.gameObject.SetActive(false);
                return;
            }
            foreach (var pe in b.GetComponentsInChildren<PuffEmitter>(true)) pe.gameObject.SetActive(false);
            HouseComforts.PutOutHearth(b.gameObject);      // nobody keeps the fire in a house with the plague cross
            var door = b.door;
            if (door == null) return;
            if (!door.IsBroken) door.SetLocked(true);
            // the cross is daubed on the door leaf, in the middle, facing out of the house
            var leaf = door.leaf != null ? door.leaf.GetComponentInChildren<Renderer>() : null;
            if (leaf == null) return;
            Bounds lb = leaf.bounds;
            Vector3 c = lb.center;
            Vector3 local = b.transform.InverseTransformPoint(c);
            Vector2 off = new Vector2(local.x - b.footprintCenter.x, local.z - b.footprintCenter.y);
            Vector3 n = Mathf.Abs(off.x) / Mathf.Max(0.1f, b.footprintHalf.x) > Mathf.Abs(off.y) / Mathf.Max(0.1f, b.footprintHalf.y)
                ? new Vector3(Mathf.Sign(off.x), 0f, 0f) : new Vector3(0f, 0f, Mathf.Sign(off.y));
            n = b.transform.TransformDirection(n);
            Vector3 an = new Vector3(Mathf.Abs(n.x), 0f, Mathf.Abs(n.z));
            float front = Mathf.Abs(Vector3.Dot(lb.extents, an));
            // painted over the boards nailed across the door, not behind them (the first try hid it)
            if (door.bars != null && door.bars.activeInHierarchy)
                foreach (var r in door.bars.GetComponentsInChildren<Renderer>(true))
                    front = Mathf.Max(front, Vector3.Dot(r.bounds.center - c, n) + Mathf.Abs(Vector3.Dot(r.bounds.extents, an)));
            Vector3 at = new Vector3(c.x, lb.min.y, c.z) + n * (front + 0.02f);
            var g = w.SpawnBuilding(Cross, at, 0f, b.transform);
            if (g == null) return;
            g.name = Cross;
            g.transform.rotation = Quaternion.LookRotation(-n, Vector3.up);
        }
    }
}
