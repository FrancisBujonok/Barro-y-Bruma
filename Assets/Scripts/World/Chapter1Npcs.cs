using BrumaPx.Characters;
using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Dialogue;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// What became of the people of chapter one (claude/capitulo-1-logica.md, stage 2). MapWorld asks Decide before it
    /// spawns an NPC marker: the coachman bandaged in time walks to Cenizal after the first jump (NpcFate spawns him
    /// there when the hero comes near); left alone, he comes back as a Taken in his top hat, by the signpost. The
    /// survivor of the tower stays if he was helped and turns Taken if not. The jump itself also replaces the ones
    /// standing in a loaded chunk, and leaves notes for the notebook where the hero will find out.
    /// </summary>
    public static class NpcFate
    {
        public enum Fate { Normal, Gone, Moved, Taken }

        public const string Cochero = "cochero", Superviviente = "superviviente";
        public const string Curandera = "curandera", Medico = "medico", Lenador = "lenador", Guardia = "guardia";
        /// <summary>The key of the woodcutter's shackles (item id) and the flag set once the hero has it (stage 4).</summary>
        public const string KeyItem = "llave_grilletes", FlagLlave = "llave_tomada";
        public const string FlagCocheroVendado = "cochero_vendado", FlagSupervivienteAyudado = "superviviente_ayudado";

        /// <summary>
        /// Where the coachman is in Cenizal once he made it: the neighbours lent him the empty stone house west of the
        /// square (casa 2; its family went into the city before the gates shut). By day he stands at its door, looking
        /// south; at night he is inside, by the hearth (claude/edificios.md, Francis 2026-12-25).
        /// </summary>
        public static readonly Vector3 CocheroInCenizal = new Vector3(227.6f, 0f, 124.6f);
        public static readonly Vector3 CocheroAtNight = new Vector3(226.9f, 0f, 128.5f);

        static GameObject _cocheroThere;
        static bool _cocheroNight;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _cocheroThere = null; _cocheroNight = false; }

        /// <summary>Which of the story people a marker is ("cochero", "superviviente"), or null.</summary>
        public static string Who(MapMarker m)
        {
            if (m == null || string.IsNullOrEmpty(m.label)) return null;
            string l = m.label.ToLowerInvariant();
            if (l.Contains("cochero")) return Cochero;
            if (l.Contains("superviviente")) return Superviviente;
            if (l.Contains("curandera")) return Curandera;
            if (l.Contains("médico") || l.Contains("medico") || l.Contains("peste")) return Medico;
            if (l.Contains("leñador") || l.Contains("lenador")) return Lenador;
            if (l.Contains("guardia")) return Guardia;
            return null;
        }

        public static Fate Decide(MapMarker m)
        {
            string who = Who(m);
            if (who == Lenador && ChapterState.Has(Stage4.LenadorLibre)) return Fate.Gone;   // freed: he left the cabin
            if (who == Medico && ChapterState.Has(Stage4.MedicoHuyo)) return Fate.Gone;      // fled at the second jump
            if (who == null || ChapterState.Jump < 1) return Fate.Normal;
            if (who == Cochero) return ChapterState.Has(FlagCocheroVendado) ? Fate.Moved : Fate.Taken;
            if (who == Superviviente) return ChapterState.Has(FlagSupervivienteAyudado) ? Fate.Normal : Fate.Taken;
            return Fate.Normal;
        }

        /// <summary>Sprite of the Taken one (the coachman keeps his hat); falls back to the plain Taken.</summary>
        public static string TakenSprite(MapMarker m) { return Who(m) == Cochero ? "CocheroTomado" : "Tomado"; }

        /// <summary>How much tougher than a plain Taken (the coachman is tall and his rage is fresh).</summary>
        public static float TakenHealth(MapMarker m) { return Who(m) == Cochero ? 1.5f : 1f; }

        /// <summary>Gives a freshly spawned story NPC its conversation.</summary>
        public static void Dress(TalkableNpc t, MapMarker m)
        {
            string who = Who(m);
            if (t == null || who == null) return;
            t.script = () => Chapter1Talk.Start(who);
        }

        static MapMarker Marker(string who)
        {
            var f = MapGrid.File;
            if (f == null || f.markers == null) return null;
            foreach (var m in f.markers) if (m != null && m.type == "npc" && Who(m) == who) return m;
            return null;
        }

        // ------------------------------------------------------------------------------------------ the jump

        /// <summary>ChapterClock listens to ChapterState.Jumped and passes it here (behind the black screen).</summary>
        public static void OnJumped(int jump)
        {
            Merchants.Restock();                       // full shelves again after every jump
            Stage4.OnJumped(jump);
            Stage5.OnJumped(jump);
            Stage6.OnJumped(jump);
            Jump2Scenery.OnJumped(jump);
            Missables.OnJumped(jump);
            if (jump != 1) { Expect(); return; }
            PlagueLedger.Set(Cochero, ChapterState.Has(FlagCocheroVendado) ? NpcPlagueState.Cured : NpcPlagueState.Dead);
            PlagueLedger.Set(Superviviente, ChapterState.Has(FlagSupervivienteAyudado) ? NpcPlagueState.Cured : NpcPlagueState.Dead);

            // the ones already spawned change behind the black screen, also in chunks that are switched off for now
            var world = MapWorld.Current;
            foreach (var t in Object.FindObjectsByType<TalkableNpc>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (t == null) continue;
                foreach (string who in new[] { Cochero, Superviviente })
                {
                    var m = Marker(who);
                    if (m == null || !t.gameObject.name.Contains(m.label)) continue;
                    Fate f = Decide(m);
                    if (f == Fate.Normal) continue;
                    // the chunk the marker hangs from (the boy's anchor sits inside the tower model)
                    Transform parent = t.transform.parent;
                    var b = parent != null ? parent.GetComponentInParent<Building>() : null;
                    if (b != null) parent = b.transform.parent;
                    Object.Destroy(t.gameObject);
                    if (f == Fate.Taken && world != null) world.SpawnTakenAt(parent, m, new Vector3(m.x, 0f, m.z));
                }
            }
            Expect();
        }

        /// <summary>
        /// The notes the notebook writes when the hero finds out what happened (called after a jump and when a
        /// chapter starts, since the waiting notes are not saved: they are worked out again from the story).
        /// </summary>
        public static void Expect()
        {
            Stage4.Expect();
            Stage5.Expect();
            Jump2Scenery.Expect();
            Missables.Expect();
            if (ChapterState.Jump < 1) return;
            var cm = Marker(Cochero);
            if (ChapterState.Has(FlagCocheroVendado))
                Journal.Expect("cochero_cenizal", CocheroInCenizal, 9f, "El cochero",
                    "El cochero llegó a Cenizal. Renguea, pero está vivo gracias a la venda.");
            else if (cm != null)
                Journal.Expect("cochero_tomado", new Vector3(cm.x, 0f, cm.z), 14f, "El cochero",
                    "Volví al poste del cruce. El cochero seguía ahí, pero ya no era él: la Bruma lo tomó. Todavía llevaba la galera.");
            var sm = Marker(Superviviente);
            if (sm != null && !ChapterState.Has(FlagSupervivienteAyudado))
                Journal.Expect("superviviente_tomado", new Vector3(sm.x, 0f, sm.z), 14f, "El muchacho de la torre",
                    "En la torre ya no había a quién ayudar. El muchacho que pedía ayuda ahora es uno de ellos.");
        }

        /// <summary>
        /// Called by ChapterClock twice a second wherever the hero is (also underground): finding the woodcutter in
        /// the hidden room behind the wardrobe is a story fact (the doctor's suspicious line needs it).
        /// </summary>
        public static void TickAny(Vector3 hero)
        {
            Stage4.TickAny(hero);
            Stage6.TickAny(hero);
            if (ChapterState.Has(FlagLenadorEncontrado)) return;
            foreach (var t in TalkableNpc.All)
            {
                if (t == null || Who(t.displayName) != Lenador) continue;
                Vector3 d = t.transform.position - hero;
                if (Mathf.Abs(d.y) < 1.5f && new Vector2(d.x, d.z).magnitude < 3.2f) { Chapter1Talk.MarkLenadorFound(); return; }
            }
        }

        public const string FlagLenadorEncontrado = "lenador_encontrado";

        public static string Who(string label) { return Who(new MapMarker { label = label }); }

        /// <summary>
        /// Called by ChapterClock twice a second: puts the coachman in Cenizal when the hero comes near and takes
        /// him away when the hero is far (he does not belong to any chunk there).
        /// </summary>
        public static void Tick(Vector3 hero)
        {
            MedicoWatch.Tick(hero, 0.5f);
            Stage4.Tick(hero);
            Stage5.Tick(hero);
            Stage6.Tick(hero);
            Jump2Scenery.Tick(hero);
            Missables.Tick(hero);
            CenizalVillagers.Tick(hero);
            bool there = ChapterState.Jump >= 1 && ChapterState.Has(FlagCocheroVendado);
            Vector3 d = CocheroInCenizal - hero;
            d.y = 0f;
            float dist = d.magnitude;
            bool night = SkyClock.IsNight;
            // day turned to night (or back) while the hero was not looking: he goes in, or comes out
            if (_cocheroThere != null && night != _cocheroNight && dist > 20f)
            {
                Object.Destroy(_cocheroThere);
                _cocheroThere = null;
            }
            if (there && _cocheroThere == null && dist < 60f && MapWorld.Current != null)
            {
                var m = Marker(Cochero);
                if (m != null)
                {
                    _cocheroNight = night;
                    _cocheroThere = MapWorld.Current.SpawnNpcAt(m, night ? CocheroAtNight : CocheroInCenizal, night ? 200f : 190f);
                }
            }
            else if (_cocheroThere != null && (!there || dist > 90f))
            {
                Object.Destroy(_cocheroThere);
                _cocheroThere = null;
            }
        }

        // ------------------------------------------------------------------------------------------ bandaging

        /// <summary>The hero carries something to bandage a wound with (a bandage, or an ointment).</summary>
        public static bool HasBandage()
        {
            var inv = HeroInventory();
            return inv != null && inv.CountWhere(IsBandage) > 0;
        }

        /// <summary>Uses up a bandage (or, without one, an ointment) on someone else. False if there is none.</summary>
        public static bool UseBandage()
        {
            var inv = HeroInventory();
            if (inv == null) return false;
            ItemDef used;
            return inv.TakeOne(i => i != null && i.Id == "venda", out used) || inv.TakeOne(i => i != null && i.Id == "unguento", out used);
        }

        static bool IsBandage(ItemDef i) { return i != null && (i.Id == "venda" || i.Id == "unguento"); }

        static Inventory HeroInventory()
        {
            var hero = DioramaHeroCache.Hero;
            return hero != null ? hero.GetComponent<Inventory>() : null;
        }
    }

    /// <summary>
    /// The conversations of chapter one with answers (claude/capitulo-1-logica.md). Built each time a talk opens, so
    /// they follow the story: before and after the hero helps, before and after the first jump. The coachman speaks
    /// formally (usted); the boy of the tower, plainly (tú).
    /// </summary>
    public static class Chapter1Talk
    {
        public static DialogueNode Start(string who)
        {
            if (who == NpcFate.Cochero) return Cochero();
            if (who == NpcFate.Superviviente) return Superviviente();
            if (who == NpcFate.Curandera) return Curandera();
            if (who == NpcFate.Medico) return Medico();
            if (who == NpcFate.Lenador) return Lenador();
            if (who == NpcFate.Guardia) return Stage4.Guardia();
            return null;
        }

        const string NoBandage = "no tienes vendas ni ungüento";

        // ------------------------------------------------------------------------------------------ the coachman

        static DialogueNode Cochero()
        {
            bool bandaged = ChapterState.Has(NpcFate.FlagCocheroVendado);
            if (ChapterState.Jump >= 1 && ChapterState.Has(Stage4.Marcado))
                return new DialogueNode(
                    "[tenso] Viajero... esa cruz en la capa. ¿Es cierto lo que dice el guardia?",
                    "[tenso] Le debo la vida, pero no se me acerque. Por favor.");
            if (ChapterState.Jump >= 1)
            {
                var c = SkyClock.IsNight
                    ? new DialogueNode(
                        "[amable] Pase, pase, y cierre la puerta. De noche no salgo: en la niebla se oyen cosas.",
                        "[neutral] El fuego aguanta hasta la mañana. Caliéntese un rato, si quiere.")
                    : new DialogueNode(
                        "[amable] ¡Usted! Llegué, a duras penas. Sin esa venda no la contaba.",
                        "[amable] Los vecinos me prestaron esta casa. Le debo una, viajero.");
                c.Choice("¿De quién era la casa?", () => new DialogueNode(
                    "[neutral] De una familia del barrio. Entraron a la ciudad antes de que cerraran las puertas.",
                    "[tenso] Dejaron la ropa en el armario y el pan en la mesa. Pensaban volver pronto."));
                c.Choice("Cuídese", () => new DialogueNode("[amable] Usted también. Y si necesita una cama, aquí hay una."));
                return c;
            }
            if (bandaged)
                return new DialogueNode("[amable] La venda aguanta. Cuando pueda caminar, sigo a Cenizal.");

            var n = new DialogueNode(
                "[tenso] Ah... usted también salió vivo del vuelco. Gracias al cielo.",
                "[tenso] Se me abrió una herida en el costado y no deja de sangrar. Si no la cierro, la Bruma va a entrar por ahí.");
            CocheroChoices(n, true);
            return n;
        }

        static void CocheroChoices(DialogueNode n, bool ask)
        {
            n.Choice("Vendarle la herida", CocheroThanks, CocheroBandage, NpcFate.HasBandage, NoBandage);
            if (ask) n.Choice("¿Qué pasó en el camino?", CocheroRoad);
            OwnLines.Cochero(n, r => CocheroChoices(r, ask));
            n.Choice("Ahora no puedo ayudarlo", () => new DialogueNode("[tenso] Entiendo... Vaya, vaya. Yo espero aquí, junto al poste."));
        }

        static DialogueNode CocheroRoad()
        {
            var n = new DialogueNode(
                "[neutral] Se vino la ladera entera. Los caballos se espantaron con la niebla y volcamos.",
                "[neutral] Cenizal queda al noreste, siguiendo el camino. Dicen que ahí todavía queda gente.",
                "[tenso] Y si se hace de noche, no se acerque al pozo viejo, al norte del poste. Los de la ruta dicen que algo golpea ahí abajo.");
            CocheroChoices(n, false);
            return n;
        }

        static void CocheroBandage()
        {
            if (!NpcFate.UseBandage()) return;
            ChapterState.Set(NpcFate.FlagCocheroVendado);
            Journal.Write("cochero_vendado", "El cochero",
                "Le vendé la herida del costado al cochero. Dijo que, cuando pueda caminar, sigue a Cenizal.");
        }

        static DialogueNode CocheroThanks()
        {
            return new DialogueNode(
                "[amable] Gracias... No sé con qué voy a pagarle esto.",
                "[amable] Cuando pueda caminar sigo a Cenizal. Si llega antes, dígales que el carruaje no va a llegar.");
        }

        // ------------------------------------------------------------------------------------------ the boy of the tower

        public const int SupervivienteCoins = 30;

        static DialogueNode Superviviente()
        {
            bool helped = ChapterState.Has(NpcFate.FlagSupervivienteAyudado);
            if (ChapterState.Jump >= 1)
                return new DialogueNode(
                    "[amable] Ya puedo caminar. En cuanto se despeje la niebla me voy de aquí.",
                    "[neutral] No te olvides del mapa: no pases por los colgados de noche.");
            if (helped)
                return new DialogueNode("[amable] El brazo ya no sangra. Ten cuidado con el Emboscador.");

            var n = new DialogueNode(
                "[tenso] ¡Eh, aquí! No... no vayas por el camino de los colgados.",
                "[tenso] Algo me saltó encima en la niebla. Me abrió el brazo y apenas pude volver a la torre.");
            SupervivienteChoices(n, true);
            return n;
        }

        static void SupervivienteChoices(DialogueNode n, bool ask)
        {
            n.Choice("Vendarle el brazo", SupervivienteThanks, SupervivienteBandage, NpcFate.HasBandage, NoBandage);
            if (ask) n.Choice("¿Qué te atacó?", SupervivienteWhat);
            OwnLines.Superviviente(n, r => SupervivienteChoices(r, ask));
            n.Choice("Ahora no puedo ayudarte", () => new DialogueNode("[tenso] Entonces date prisa... no sé cuánto aguanto."));
        }

        static DialogueNode SupervivienteWhat()
        {
            var n = new DialogueNode(
                "[tenso] No lo vi bien. Algo alto, hecho de niebla, con garfios en vez de manos.",
                "[tenso] Vive entre los árboles de los colgados, al sur del cruce. Cuando oyes susurros, ya lo tienes encima.");
            SupervivienteChoices(n, false);
            return n;
        }

        static void SupervivienteBandage()
        {
            if (!NpcFate.UseBandage()) return;
            ChapterState.Set(NpcFate.FlagSupervivienteAyudado);
            ChapterState.Set(SurvivorMap.Flag);
            Purse.Add(SupervivienteCoins);
            Journal.Write("superviviente_ayudado", "El muchacho de la torre",
                "Le vendé el brazo al muchacho de la torre. Me dio unas monedas y un mapa: marcó dónde se esconde el Emboscador, entre los árboles de los colgados. Está en la página del mapa.");
        }

        static DialogueNode SupervivienteThanks()
        {
            return new DialogueNode(
                "[amable] Gracias. Ya casi no lo sentía.",
                "[amable] Toma, no es mucho. Y este mapa: marqué dónde se esconde esa cosa, entre los árboles de los colgados.",
                "[tenso] Se mete en la niebla y salta cuando pasas. Si oyes susurros, ya está encima.");
        }
        // ------------------------------------------------------------------------------------------ the healer (stage 3)

        static DialogueNode Curandera()
        {
            bool met = ChapterState.Has("curandera_conocida");
            var n = met
                ? new DialogueNode("[neutral] Volviste. ¿Qué te hace falta esta vez?")
                : new DialogueNode(
                    "[neutral] Pocas veces baja alguien hasta acá... y casi nunca entero.",
                    "[amable] Tengo ungüento, tintura y vendas limpias. No son baratos: las hierbas no crecen solas.");
            n.onEnter = () => ChapterState.Set("curandera_conocida");
            CuranderaChoices(n, true);
            return n;
        }

        static void CuranderaChoices(DialogueNode n, bool ask)
        {
            n.Choice("Ver lo que tienes", null, () => BrumaPx.UI.Hud.TradeWindow.Request(Merchants.Curandera));
            Stage5.CuranderaChoices(n);
            if (ask) n.Choice("¿Aceptas algo que no sean monedas?", CuranderaBarter);
            if (ask) n.Choice("¿Qué sabes de la Bruma?", CuranderaBruma);
            OwnLines.Curandera(n, r => CuranderaChoices(r, ask));
            n.Choice("Nada por ahora", () => new DialogueNode("[neutral] Que la niebla te deje volver."));
        }

        static DialogueNode CuranderaBarter()
        {
            var n = new DialogueNode(
                "[amable] Hierbas secas. Te las tomo mejor que las monedas: sé lo que cuesta cada frasco.",
                "[neutral] Las encuentras en las despensas, en los huertos abandonados y entre los muertos. A ellos ya no les sirven.");
            CuranderaChoices(n, false);
            return n;
        }

        static DialogueNode CuranderaBruma()
        {
            var n = new DialogueNode(
                "[neutral] No se cura: se aguanta. El ungüento la frena un rato; la tintura la hace retroceder, poco.",
                "[tenso] El que diga que tiene la cura, o miente o quiere algo de ti.");
            CuranderaChoices(n, false);
            return n;
        }

        // ------------------------------------------------------------------------------------------ the plague doctor (stage 3)

        public const string FlagSospecha = "medico_sospecha";

        static bool SuspicionJumpPassed()
        {
            for (int j = 0; j < ChapterState.Jump; j++) if (ChapterState.Has(FlagSospecha + "_j" + j)) return true;
            return false;
        }

        static DialogueNode Medico()
        {
            bool met = ChapterState.Has("medico_conocido");
            bool sospecha = ChapterState.Has(FlagSospecha);
            DialogueNode n = Stage6.MedicoOpener();     // his cure: ready, ruined, or the gland he sees in the bag
            if (n != null) return n;
            if (ChapterState.Has(Stage4.MedicoSabeInfectado) && !ChapterState.Has("medico_infectado_dicho"))
            {
                // the guard told him: he speaks as one who knows the hero carries the Bruma
                n = new DialogueNode(
                    "[neutral] El guardia me contó lo de sus brazos. No hace falta que lo esconda conmigo.",
                    "[tenso] La Bruma no perdona a los que esperan. Venga a verme seguido... yo puedo frenarla un tiempo.");
                n.onEnter = () =>
                {
                    ChapterState.Set("medico_infectado_dicho");
                    ChapterState.Set("medico_conocido");
                    Journal.Write("medico_sabe", "El médico lo sabe",
                        "El guardia le contó al médico lo de mis brazos. Ahora me habla como a uno de sus pacientes. Me pidió que vaya a verlo seguido.");
                };
                MedicoChoices(n, true);
                return n;
            }
            if (sospecha && SuspicionJumpPassed() && !ChapterState.Has("medico_vigila_dicho"))
            {
                // the night after the hero asked about "someone": he went to look, and lets it show
                n = new DialogueNode(
                    "[tenso] Anoche anduve por el bosque, cerca de la cabaña del leñador.",
                    "[neutral] Usted también pasa seguido por ahí, ¿no? Hay que tener cuidado. La niebla confunde a la gente.");
                n.onEnter = () =>
                {
                    ChapterState.Set("medico_vigila_dicho");
                    Journal.Write("medico_vigila", "El médico",
                        "El médico dijo que anoche anduvo cerca de la cabaña del leñador. Me preguntó si yo paso seguido por ahí. No le conté dónde estaba el hombre.");
                };
                n.Choice("A veces paso", () => new DialogueNode("[neutral] Entonces nos veremos por ahí."));
                n.Choice("¿Qué hacía usted ahí?", () => new DialogueNode(
                    "[neutral] Juntaba corteza de sauce, para el brebaje. Crece mejor donde nadie la toca."));
                return n;
            }
            if (sospecha && ChapterState.Has(Chapter1Talk.FlagFrascoDado) && !ChapterState.Has("medico_frasco_preguntado"))
            {
                n = new DialogueNode("[neutral] ¿Y? ¿Cómo sigue su amigo?");
                n.onEnter = () => ChapterState.Set("medico_frasco_preguntado");
                n.Choice("Peor. Lo que le dio lo empeoró", () => new DialogueNode(
                    "[tenso] La Bruma es caprichosa. A veces el remedio llega tarde, y uno carga con la culpa.",
                    "[neutral] Si todavía respira, tráigamelo. O dígame dónde está, y voy yo."), () => ChapterState.Set("medico_reclamado"));
                n.Choice("Igual que antes", () => new DialogueNode("[neutral] Paciencia. Esas cosas llevan tiempo."));
                return n;
            }
            n = met
                ? new DialogueNode(sospecha ? "[neutral] ¿Le dio el frasco a su amigo? Entero, recuerde." : "[neutral] Usted otra vez. ¿Necesita algo?")
                : new DialogueNode(
                    "[neutral] Ah. Un viajero que todavía camina derecho. No se acerque tanto, por favor.",
                    "[neutral] Soy médico. Estudio la Bruma desde que llegó al valle. Vendo lo poco que sirve.");
            n.onEnter = () => ChapterState.Set("medico_conocido");
            MedicoChoices(n, true);
            return n;
        }

        static void MedicoChoices(DialogueNode n, bool ask)
        {
            n.Choice("¿Qué vende?", null, () => BrumaPx.UI.Hud.TradeWindow.Request(Merchants.Medico));
            if (ask) n.Choice("¿Hay una cura?", MedicoCura);
            Stage6.MedicoChoices(n);
            if (ask && ChapterState.Has(NpcFate.FlagLenadorEncontrado) && !ChapterState.Has(FlagSospecha))
                n.Choice("Encontré a alguien enfermo", MedicoAlguien);
            OwnLines.Medico(n, r => MedicoChoices(r, ask));
            n.Choice("Nada, gracias", () => new DialogueNode("[neutral] Cúbrase la boca en la niebla."));
        }

        static DialogueNode MedicoCura()
        {
            // what he lacks, the errand, and where it stands (Stage6, "La cura del médico")
            var n = Stage6.CuraNode();
            MedicoChoices(n, false);
            return n;
        }

        // the line that makes him suspect (Francis, 2026-12-24): he thinks he was found out, but not that the hero
        // knows it is him
        static DialogueNode MedicoAlguien()
        {
            var n = new DialogueNode(
                "[tenso] ¿Enfermo? ¿Dónde?",
                "[neutral] Quiero decir... ¿dónde lo encontró? Hay gente que se esconde cuando la Bruma le sube.");
            n.Choice("En el bosque, cerca del río", () => MedicoFrasco(false));
            n.Choice("En un sótano, encadenado", () => MedicoFrasco(true));
            return n;
        }

        static DialogueNode MedicoFrasco(bool toldWhere)
        {
            var n = toldWhere
                ? new DialogueNode(
                    "[tenso] Encadenado. Qué cosa terrible. Habrá sido su propia familia, para que no saliera.",
                    "[neutral] Tome. Para él, no para usted. Que lo tome entero, y no le diga a nadie más: la gente se asusta.")
                : new DialogueNode(
                    "[neutral] El bosque está lleno de gente que no quiere que la encuentren.",
                    "[neutral] Tome. Para él, no para usted. Que lo tome entero.");
            n.onEnter = () =>
            {
                ChapterState.Set(FlagSospecha);
                ChapterState.Set(FlagSospecha + "_j" + ChapterState.Jump);
                if (toldWhere) ChapterState.Set("medico_sabe_sotano");
                var inv = Bag();
                var frasco = Merchants.Item("frasco_medico");
                if (inv != null && frasco != null) inv.Add(frasco, 1);
                Journal.Write("medico_frasco", "El frasco del médico",
                    "Le conté al médico de alguien enfermo. Tardó en contestar, demasiado. Me dio un frasco para él: \"que lo tome entero\".");
                MedicoWatch.Begin();
            };
            return n;
        }

        // ------------------------------------------------------------------------------------------ the woodcutter (stage 3)

        public const string FlagFrascoDado = "lenador_frasco";

        public static void MarkLenadorFound()
        {
            if (ChapterState.Has(NpcFate.FlagLenadorEncontrado)) return;
            ChapterState.Set(NpcFate.FlagLenadorEncontrado);
            PlagueLedger.Set(NpcFate.Lenador, NpcPlagueState.Sick);
            Journal.Write("lenador", "El leñador del sótano",
                "Detrás del armario del sótano hay un hombre encadenado de pies y manos. La Bruma le sube aunque no haya nadie cerca. Alguien lo tiene ahí.");
        }

        static DialogueNode Lenador()
        {
            DialogueNode n = Stage6.LenadorOpener();    // the doctor tried his cure on him
            if (n != null)
            {
                n.onEnter += MarkLenadorFound;
                LenadorChoices(n, true);
                return n;
            }
            if (ChapterState.Has(Stage4.LenadorRecayo) && !ChapterState.Has(Stage4.LenadorCurado) && !ChapterState.Has("lenador_recayo_dicho"))
            {
                n = new DialogueNode(
                    "[tenso] Vino anoche. Me apretó la nariz y me hizo tragar esa cosa otra vez.",
                    "[tenso] Arde de nuevo. Mientras siga atado acá, va a seguir viniendo.");
                n.onEnter = () =>
                {
                    MarkLenadorFound();
                    ChapterState.Set("lenador_recayo_dicho");
                    Journal.Write("lenador_recayo", "Volvió de noche",
                        "El que viene de noche volvió a darle su brebaje al leñador. La tintura no sirve de nada si lo dejo encadenado.");
                };
                LenadorChoices(n, true);
                return n;
            }
            if (ChapterState.Has(Stage4.LenadorCurado))
                n = new DialogueNode("[neutral] La cabeza se me aclara. Pero si sigo acá, él va a volver con su frasco.");
            else if (ChapterState.Has(FlagFrascoDado))
                n = new DialogueNode("[tenso] Lo que me diste... me quema las venas. No me des nada más de él.");
            else
                n = new DialogueNode(
                    "[tenso] ¿Quién anda...? No eres él. No tienes su olor.",
                    "[tenso] Me arde por dentro. Como si me hubieran llenado de niebla.");
            n.onEnter = MarkLenadorFound;
            LenadorChoices(n, true);
            return n;
        }

        static void LenadorChoices(DialogueNode n, bool ask)
        {
            if (ask) n.Choice("¿Quién te hizo esto?", LenadorQuien);
            bool flask = !ChapterState.Has(FlagFrascoDado) && HasItem("frasco_medico");
            if (flask) n.Choice("Darle el frasco del médico", LenadorBebe, LenadorFrasco);
            OwnLines.Lenador(n, r => LenadorChoices(r, ask), flask);
            Stage4.LenadorChoices(n);
            if (ask && !HasItem(NpcFate.KeyItem) && !HeroOrigin.Has(BackgroundSkill.Ganzua)) n.Choice("Voy a sacarte de aquí", () => new DialogueNode(
                "[tenso] Los grilletes tienen candado. El que viene se lleva la llave.",
                "[neutral] Si lo ves... no le digas que estuviste acá."));
            n.Choice("Ahora vuelvo", () => new DialogueNode("[tenso] No tardes."));
        }

        static DialogueNode LenadorQuien()
        {
            var n = new DialogueNode(
                "[tenso] Viene de noche, tapado de pies a cabeza. Nunca le vi la cara. Huele a vinagre y a humo.",
                "[neutral] Dice que hay gente loca allá afuera. Que esto no tiene cura, que tenga paciencia.");
            LenadorChoices(n, false);
            return n;
        }

        static void LenadorFrasco()
        {
            var inv = Bag();
            BrumaPx.Data.ItemDef used;
            if (inv == null || !inv.TakeOne(i => i != null && i.Id == "frasco_medico", out used)) return;
            ChapterState.Set(FlagFrascoDado);          // his Bruma is further on now (stage 4 reads it); still alive
            foreach (var t in TalkableNpc.All)
                if (t != null && NpcFate.Who(t.displayName) == NpcFate.Lenador)
                {
                    var drv = t.GetComponent<BrumaPx.Characters.ActorSpriteDriver>();
                    if (drv != null) drv.PlayOnce("brote");
                }
            Journal.Write("lenador_frasco", "El frasco era Bruma",
                "Le di al leñador el frasco del médico. Lo tomó entero. Al rato la Bruma le subió por los brazos como nunca. No era un remedio.");
        }

        static DialogueNode LenadorBebe()
        {
            return new DialogueNode(
                "[neutral] Es... dulce. Hace mucho que no tomo nada dulce.",
                "[tenso] ¿Por qué arde? ¿Qué me diste?");
        }

        static Inventory Bag()
        {
            var hero = DioramaHeroCache.Hero;
            return hero != null ? hero.GetComponent<Inventory>() : null;
        }

        static bool HasItem(string id)
        {
            var inv = Bag();
            return inv != null && inv.CountWhere(i => i != null && i.Id == id) > 0;
        }
    }

    /// <summary>
    /// The doctor watches the hero once he suspects him (Francis, 2026-12-24): the crow of his cage follows the hero
    /// about. Now and then, when the hero is outside and no fight is going on, a crow glides down 5.5 to 7 m away,
    /// does not mind him like the others do, stares at him, caws once and leaves when he comes close. The first time
    /// it is noted in the notebook.
    /// </summary>
    public static class MedicoWatch
    {
        static float _next = -1f;
        static Crow _crow;
        static ActorSpriteConfig _cfg;
        static bool _looked;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _next = -1f; _crow = null; _cfg = null; _looked = false; }

        /// <summary>The suspicion was just raised: the first crow comes soon.</summary>
        public static void Begin() { _next = Time.time + Random.Range(25f, 40f); }

        public static void Tick(Vector3 hero, float dt)
        {
            if (!ChapterState.Has(Chapter1Talk.FlagSospecha)) return;
            if (_crow != null)
            {
                if (_crow.Watching && !Journal.Knows("medico_cuervo"))
                {
                    Vector3 d = _crow.transform.position - hero;
                    d.y = 0f;
                    if (d.magnitude < 12f)
                        Journal.Write("medico_cuervo", "Un cuervo",
                            "Un cuervo me sigue. No se espanta como los otros: se queda mirándome. El médico tenía uno en una jaula, junto a su mesa.");
                }
                return;
            }
            if (_next < 0f) _next = Time.time + Random.Range(60f, 120f);
            if (Time.time < _next) return;
            _next = Time.time + Random.Range(80f, 150f);
            foreach (var b in EnemyBrain.All)
                if (b != null && (b.transform.position - hero).sqrMagnitude < 25f * 25f && (b.Current == EnemyBrain.State.Chase || b.Current == EnemyBrain.State.Attack)) return;
            if (!_looked) { _cfg = ActorSpriteConfig.Load("Cuervo"); _looked = true; }
            if (_cfg == null || _cfg.set == null || _cfg.material == null) return;
            // in the upper part of the picture (away from the belt and the low fog): towards where the camera looks
            float look = 0.785f;
            var cam = Camera.main;
            if (cam != null)
            {
                Vector3 f = cam.transform.forward;
                f.y = 0f;
                if (f.sqrMagnitude > 1e-4f) look = Mathf.Atan2(f.z, f.x);
            }
            for (int tries = 0; tries < 8; tries++)
            {
                float a = look + Random.Range(-1.0f, 1.0f);
                Vector3 p = hero + new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * Random.Range(5.5f, 6.8f);     // inside the clear part of the fog island, past the 4.5 m where it flees
                p.y = 0f;
                if (MapGrid.BlockedAt(p.x, p.z) || MapGrid.IdAtWorld(p.x, p.z) == MapGrid.CaveId) continue;
                _crow = Crow.SpawnWatcher(_cfg, p, Random.Range(20f, 30f));
                return;
            }
        }
    }
}
