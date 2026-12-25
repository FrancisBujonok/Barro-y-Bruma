using System.Collections.Generic;
using System.Globalization;
using BrumaPx.Dialogue;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// Chapter one, the doctor's cure (claude/capitulo-1-logica.md, "La cura del médico", decisions of Francis):
    /// - Asked for a cure, the doctor names what he lacks: black root from the peat bog where the will-o'-the-wisp
    ///   burns, moss from the mass grave (inside its patch of Bruma) and water from the Lago Hondo, carried in an
    ///   empty flask he hands over. The root and the moss lie where he said once he has asked; the water is drawn at
    ///   the rotten jetty.
    /// - He does not know the Rey Sapo's gland, but when he sees it in the bag (or it is offered) he asks for it, very
    ///   keen: with it the cure comes out stronger, and the healer can no longer make her elixir.
    /// - Given the three, the cure is ready the next day (the next jump, or ten hours later). It works, at a price:
    ///   he finishes it by trying it on the chained woodcutter, who gets worse (two doses of tincture to cure him
    ///   from then on), and the label carries the same hand as the dosing notes of his chest. If the woodcutter was
    ///   freed before the cure was ready, the work is ruined and there is no cure; if the doctor fled, he took it all.
    /// </summary>
    public static class Stage6
    {
        public const string Pedida = "cura_pedida", EntregadaPrefix = "cura_entregada:", Glandula = "cura_glandula",
            Lista = "cura_lista", Arruinada = "cura_arruinada", Recibida = "cura_recibida", Probado = "lenador_probado";
        public const string Frasco = "frasco_vacio", Agua = "agua_lago", Raiz = "raiz_turbera", Musgo = "musgo_fosa",
            Cura = "cura_medico", CuraFuerte = "cura_medico_fuerte";

        // where the root and the moss lie (seen from the map: peat bog by the will-o'-the-wisp, mass grave of the
        // Campo del Lamento, inside its patch of Bruma); the water is drawn at the rotten jetty (marker k80)
        static readonly Vector3 RootAt = new Vector3(205f, 0f, -99f);   // on the bank of the pool where the wisp burns
        static readonly Vector3 MossAt = new Vector3(170.5f, 0f, 20.5f);
        static readonly Vector3 Jetty = new Vector3(115f, 0f, -109f);

        static GameObject _root, _moss, _water;
        static float _lookAt;
        static Vector3 _waterAt;
        static bool _waterKnown;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            _root = _moss = _water = null;
            _lookAt = 0f;
            _waterKnown = false;
        }

        static bool Has(string f) { return ChapterState.Has(f); }

        static Inventory Bag()
        {
            var h = DioramaHeroCache.Hero;
            return h != null ? h.GetComponent<Inventory>() : null;
        }

        static int Count(string id)
        {
            var inv = Bag();
            return inv != null ? inv.CountWhere(i => i != null && i.Id == id) : 0;
        }

        static bool Take(string id)
        {
            var inv = Bag();
            BrumaPx.Data.ItemDef used;
            return inv != null && inv.TakeOne(i => i != null && i.Id == id, out used);
        }

        static bool Give(string id, int n)
        {
            var inv = Bag();
            var it = Merchants.Item(id);
            return inv != null && it != null && inv.Add(it, n) == 0;
        }

        static bool Delivered(out float hours, out int jump)
        {
            hours = 0f;
            jump = 0;
            foreach (var f in ChapterState.AllFlags)
            {
                if (!f.StartsWith(EntregadaPrefix)) continue;
                var p = f.Substring(EntregadaPrefix.Length).Split(':');
                if (p.Length < 2) return false;
                float.TryParse(p[0], NumberStyles.Float, CultureInfo.InvariantCulture, out hours);
                int.TryParse(p[1], out jump);
                return true;
            }
            return false;
        }

        public static bool IsDelivered { get { float h; int j; return Delivered(out h, out j); } }
        static bool HasAll { get { return Count(Raiz) > 0 && Count(Musgo) > 0 && Count(Agua) > 0; } }

        // ------------------------------------------------------------------------------------------ the doctor's talk

        /// <summary>A line that comes before anything else in the doctor's talk, or null.</summary>
        public static DialogueNode MedicoOpener()
        {
            if (Has(Stage4.MedicoHuyo)) return null;
            // the cure is ready: he hands it over
            if (Has(Lista) && !Has(Recibida))
            {
                bool strong = Has(Glandula);
                var n = new DialogueNode(
                    "[amable] Su cura está lista.",
                    "[neutral] La probé antes en un paciente, para estar seguro. Funciona. No pregunte en quién.",
                    strong ? "[amable] Con la glándula salió más fuerte de lo que esperaba. Bébala cuando la Bruma le llegue al pecho."
                           : "[neutral] Bébala cuando la Bruma le llegue al pecho. No antes.");
                n.onEnter = () =>
                {
                    if (!Give(strong ? CuraFuerte : Cura, 1)) { MapWorld.Banner("No te entra en el morral: haz lugar y vuelve a hablarle.", 3.5f); return; }
                    ChapterState.Set(Recibida);
                    string clue = Has(NpcFate.FlagLlave)
                        ? " Es la misma letra que las anotaciones de dosis y fechas de su arcón."
                        : string.Empty;
                    string lenador = Has(NpcFate.FlagLenadorEncontrado)
                        ? " Pienso en el leñador del sótano, encadenado contra la piedra."
                        : string.Empty;
                    Journal.Write("cura_medico", "La cura del médico",
                        "El médico me dio su cura. Dijo que la probó en un paciente antes de dármela. En la etiqueta, con letra apretada: \"L., noche 31. Tolera la dosis.\"" + clue + lenador);
                };
                return n;
            }
            // the work was ruined (the woodcutter was freed before it was ready): he says so once
            if (Has(Arruinada) && !Has("cura_arruinada_dicho"))
            {
                var n = new DialogueNode(
                    "[tenso] Mi trabajo se arruinó. Alguien se llevó lo que necesitaba para probarla.",
                    "[neutral] Sin eso no hay cura. Lo siento por sus ingredientes.");
                n.onEnter = () =>
                {
                    ChapterState.Set("cura_arruinada_dicho");
                    Journal.Write("cura_arruinada", "La cura del médico",
                        "La cura no se terminó: el médico dice que alguien se llevó \"lo que necesitaba para probarla\". El leñador ya no está en su sótano.");
                };
                return n;
            }
            // he sees the Rey Sapo's gland in the bag, once
            if (Count(Stage5.GlandItem) > 0 && !Has(Glandula) && !Has(Lista) && !Has("medico_vio_glandula"))
            {
                var n = new DialogueNode(
                    "[tenso] Espere. Eso que lleva en el morral... ¿es una glándula? ¿Del sapo de la marisma?",
                    "[neutral] Démela. Puede servir. Puede servir mucho.");
                n.onEnter = () => ChapterState.Set("medico_vio_glandula");
                GlandChoices(n);
                return n;
            }
            return null;
        }

        static void GlandChoices(DialogueNode n)
        {
            n.Choice("Dársela", () => new DialogueNode(
                "[amable] Mire esto... todavía late. Con esto la cura va a salir mucho más fuerte.",
                "[neutral] Se lo agradezco. De verdad."), GiveGland);
            n.Choice("No, es para otra persona", () => new DialogueNode(
                "[tenso] La curandera, supongo. Como quiera.",
                "[neutral] Si cambia de idea, ya sabe dónde estoy."));
        }

        static void GiveGland()
        {
            if (!Take(Stage5.GlandItem)) return;
            ChapterState.Set(Glandula);
            Journal.Write("cura_glandula", "La glándula",
                "Le di al médico la glándula del Rey Sapo. Se le iluminaron los ojos detrás de la máscara. Dice que con eso su cura va a salir más fuerte. La curandera ya no va a poder hacer su elixir.");
        }

        /// <summary>The answer to "¿Hay una cura?", by where the hero is in the errand.</summary>
        public static DialogueNode CuraNode()
        {
            if (Has(Stage4.MedicoHuyo)) return new DialogueNode("[neutral] ...");
            if (Has(Recibida)) return new DialogueNode("[neutral] Ya le di la única que tenía. Hacer otra me llevaría semanas.");
            if (Has(Arruinada)) return new DialogueNode("[tenso] Ya no. Le dije que el trabajo se arruinó.");
            if (IsDelivered) return new DialogueNode("[neutral] Estoy trabajando en ella. Vuelva mañana.");
            if (Has(Pedida))
            {
                var r = new DialogueNode("[neutral] Ya se lo dije: raíz negra de la turbera, musgo de la fosa común y agua del Lago Hondo. Tráigame las tres.");
                return r;
            }
            var n = new DialogueNode(
                "[tenso] Todavía no. Lo que tengo la frena, y no por mucho tiempo.",
                "[neutral] Me faltan tres cosas. Raíz negra de la turbera, donde arden los fuegos fatuos. Musgo de la fosa común del Campo del Lamento, el que crece sobre los muertos.",
                "[neutral] Y agua del Lago Hondo, sacada del embarcadero. Tome este frasco para el agua. Tráigame las tres y tendrá su cura.");
            n.onEnter = () =>
            {
                if (Has(Pedida)) return;
                ChapterState.Set(Pedida);
                if (!Give(Frasco, 1)) MapWorld.Banner("No te entra el frasco en el morral.", 3f);
                Journal.Write("cura_pedido", "Lo que busca el médico",
                    "Para su cura el médico necesita tres cosas: raíz negra de la turbera, junto al fuego fatuo; musgo de la fosa común del Campo del Lamento; y agua del Lago Hondo, que tengo que cargar en el embarcadero con el frasco que me dio.");
            };
            return n;
        }

        /// <summary>Extra answers for the doctor's talk (Chapter1Talk.MedicoChoices).</summary>
        public static void MedicoChoices(DialogueNode n)
        {
            if (Has(Stage4.MedicoHuyo)) return;
            if (Has(Pedida) && !IsDelivered && HasAll)
                n.Choice("Traigo lo que me pidió", () => new DialogueNode(
                    "[amable] Raíz, musgo... y el agua, fría todavía. Bien hecho.",
                    "[neutral] Esto lleva tiempo. Vuelva mañana y tendrá su cura."), Deliver);
            if (Count(Stage5.GlandItem) > 0 && !Has(Glandula) && !Has(Lista) && Has("medico_vio_glandula"))
                n.Choice("Ofrecerle la glándula del Rey Sapo", () =>
                {
                    var g = new DialogueNode("[tenso] ¿Cambió de idea? Démela, entonces.");
                    GlandChoices(g);
                    return g;
                });
        }

        static void Deliver()
        {
            if (!HasAll) return;
            Take(Raiz);
            Take(Musgo);
            Take(Agua);
            ChapterState.Set(EntregadaPrefix + ChapterState.Hours.ToString("0.00", CultureInfo.InvariantCulture) + ":" + ChapterState.Jump);
            Journal.Write("cura_entregada", "Los ingredientes",
                "Le llevé al médico la raíz, el musgo y el agua del lago. Dice que la cura va a estar mañana.");
        }

        // ------------------------------------------------------------------------------------------ the woodcutter

        /// <summary>The woodcutter tells of the doctor's trials, once (Chapter1Talk.Lenador), or null.</summary>
        public static DialogueNode LenadorOpener()
        {
            if (!Has(Probado) || Has("lenador_probado_dicho") || Has(Stage4.LenadorCurado)) return null;
            // if the hero had not met him before the trial, he first takes him for the one who comes at night
            var lines = new List<string>();
            if (Has("lenador_probado_sin_conocer")) lines.Add("[tenso] ¿Quién anda...? No eres él. No tienes su olor.");
            lines.Add("[tenso] Vino con algo nuevo. Me lo hizo tragar y se quedó mirando, anotando, toda la noche.");
            lines.Add("[tenso] Todavía me tiemblan las manos. Esto ya no es la Bruma de antes.");
            var n = new DialogueNode(lines.ToArray());
            n.onEnter = () =>
            {
                ChapterState.Set("lenador_probado_dicho");
                Journal.Write("lenador_probado", "El paciente",
                    "El que viene de noche probó algo nuevo en el leñador y se quedó anotando toda la noche. Ahora una sola dosis de tintura no le va a alcanzar.");
            };
            return n;
        }

        /// <summary>The doctor's trials leave the woodcutter's Bruma deeper: two doses of tincture are needed.</summary>
        public static bool LenadorNeedsTwo { get { return Has(Probado); } }

        // ------------------------------------------------------------------------------------------ every half second

        public static void TickAny(Vector3 hero)
        {
            // the flask is filled at the jetty: the empty one is used up
            if (Count(Agua) > 0 && Count(Frasco) > 0) Take(Frasco);
            CheckReady();
        }

        public static void OnJumped(int jump) { CheckReady(); }

        // ready the next day; at that moment he tries it on the woodcutter, if he is still chained
        static void CheckReady()
        {
            if (Has(Lista) || Has(Arruinada)) return;
            float h0;
            int j0;
            if (!Delivered(out h0, out j0)) return;
            if (ChapterState.Jump <= j0 && ChapterState.Hours < h0 + 10f) return;
            if (Has(Stage4.MedicoHuyo) || Has(Stage4.LenadorLibre))
            {
                ChapterState.Set(Arruinada);
                return;
            }
            ChapterState.Set(Lista);
            ChapterState.Set(Probado);
            if (!Has(NpcFate.FlagLenadorEncontrado)) ChapterState.Set("lenador_probado_sin_conocer");
            // a cure of tincture is undone by the trial
            ChapterState.Unset(Stage4.LenadorCurado);
            ChapterState.Unset(Stage4.LenadorDosis);
        }

        /// <summary>Outside only: the root, the moss and the water spot near the hero once the doctor asked.</summary>
        public static void Tick(Vector3 hero)
        {
            if (!Has(Pedida) || Time.time < _lookAt) return;
            _lookAt = Time.time + 1f;
            var w = MapWorld.Current;
            if (w == null) return;
            _root = Keep(_root, RootAt, hero, Raiz, "raiz", "Raíz de la turbera", w);
            _moss = Keep(_moss, MossAt, hero, Musgo, "musgo", "Musgo de la fosa", w);
            Vector3 at = WaterSpot();
            float d = Flat(at, hero);
            if (_water == null && d < 60f && !Has("agua_cargada"))
            {
                _water = new GameObject("Agua del Lago Hondo");
                _water.transform.SetParent(w.transform, false);
                _water.transform.position = at;
                var s = _water.AddComponent<Searchable>();
                s.table = "agua_lago";
                s.displayName = "Lago Hondo";
                s.verb = "Llenar el frasco con";
                s.what = "agua del lago";
                s.radius = 2.4f;
                s.keyOverride = "lago_hondo";
            }
            else if (_water != null && d > 90f) { Object.Destroy(_water); _water = null; }
            if (Count(Agua) > 0) ChapterState.Set("agua_cargada");
        }

        static GameObject Keep(GameObject cur, Vector3 at, Vector3 hero, string item, string style, string title, MapWorld w)
        {
            float d = Flat(at, hero);
            if (Count(item) > 0 || Has(item + "_tomada") || IsDelivered || Has(Recibida)) { if (Count(item) > 0) ChapterState.Set(item + "_tomada"); return cur; }
            if (cur == null && d < 60f) return w.SpawnPickup(w.transform, at, Merchants.Item(item), title, style);
            if (cur != null && d > 90f) { Object.Destroy(cur); return null; }
            return cur;
        }

        static float Flat(Vector3 a, Vector3 b) { a.y = 0f; b.y = 0f; return Vector3.Distance(a, b); }

        // the water is drawn at the end of the jetty: the deck plank with the most lake around it (on the shore beside
        // it the hut of the jetty is in the way); without a deck, the walkable cell nearest the jetty by the water
        static Vector3 WaterSpot()
        {
            if (_waterKnown) return _waterAt;
            _waterAt = Jetty;
            if (!MapGrid.Loaded) return _waterAt;
            _waterKnown = true;
            int c0 = MapGrid.ColOf(Jetty.x), r0 = MapGrid.RowOf(Jetty.z);
            float best = float.MinValue;
            for (int r = r0 - 7; r <= r0 + 7; r++)
                for (int c = c0 - 7; c <= c0 + 7; c++)
                {
                    if (!MapGrid.InBounds(c, r)) continue;
                    byte id = MapGrid.IdAt(c, r);
                    bool deck = id == MapGrid.WaterDeckId;
                    if (!deck && MapGrid.IsBlockedId(id)) continue;
                    int wet = 0;
                    for (int j = -1; j <= 1; j++)
                        for (int i = -1; i <= 1; i++)
                            if (MapGrid.InBounds(c + i, r + j) && MapGrid.IdAt(c + i, r + j) == 4) wet++;
                    if (wet == 0) continue;
                    var p = new Vector3(MapGrid.CellX(c), 0f, MapGrid.CellZ(r));
                    float score = (deck ? 100f : 0f) + wet * 10f + (deck ? (p - Jetty).magnitude : -(p - Jetty).magnitude);
                    if (score > best) { best = score; _waterAt = p; }
                }
            return _waterAt;
        }

        /// <summary>Searching the lake needs the doctor's flask.</summary>
        public static string WaterRefusal(Searchable s)
        {
            if (s == null || s.table != "agua_lago") return null;
            if (Count(Frasco) <= 0) return "No tengo dónde llevar el agua.";
            return null;
        }

        // ------------------------------------------------------------------------------------------ the summary

        public static void SummaryLines(List<string> lines)
        {
            if (Has(Recibida)) lines.Add(Has(NpcFate.FlagLenadorEncontrado) ? "El médico te dio su cura. La probó en el leñador." : "El médico te dio su cura.");
            else if (Has(Arruinada) && Has(Stage4.MedicoHuyo)) lines.Add("El médico se fue con lo que le llevaste.");
            else if (Has(Arruinada)) lines.Add("La cura del médico nunca se terminó.");
            else if (IsDelivered) lines.Add("El médico todavía trabaja en su cura.");
        }
    }
}
