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
        public const string FlagCocheroVendado = "cochero_vendado", FlagSupervivienteAyudado = "superviviente_ayudado";

        /// <summary>Where the coachman waits in Cenizal once he made it: beside the well square, looking south.</summary>
        public static readonly Vector3 CocheroInCenizal = new Vector3(234.2f, 0f, 127.0f);

        static GameObject _cocheroThere;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _cocheroThere = null; }

        /// <summary>Which of the story people a marker is ("cochero", "superviviente"), or null.</summary>
        public static string Who(MapMarker m)
        {
            if (m == null || string.IsNullOrEmpty(m.label)) return null;
            string l = m.label.ToLowerInvariant();
            if (l.Contains("cochero")) return Cochero;
            if (l.Contains("superviviente")) return Superviviente;
            return null;
        }

        public static Fate Decide(MapMarker m)
        {
            string who = Who(m);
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
        /// Called by ChapterClock twice a second: puts the coachman in Cenizal when the hero comes near and takes
        /// him away when the hero is far (he does not belong to any chunk there).
        /// </summary>
        public static void Tick(Vector3 hero)
        {
            bool there = ChapterState.Jump >= 1 && ChapterState.Has(FlagCocheroVendado);
            Vector3 d = CocheroInCenizal - hero;
            d.y = 0f;
            float dist = d.magnitude;
            if (there && _cocheroThere == null && dist < 60f && MapWorld.Current != null)
            {
                var m = Marker(Cochero);
                if (m != null) _cocheroThere = MapWorld.Current.SpawnNpcAt(m, CocheroInCenizal, 180f);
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
            return null;
        }

        const string NoBandage = "no tienes vendas ni ungüento";

        // ------------------------------------------------------------------------------------------ the coachman

        static DialogueNode Cochero()
        {
            bool bandaged = ChapterState.Has(NpcFate.FlagCocheroVendado);
            if (ChapterState.Jump >= 1)
                return new DialogueNode(
                    "[amable] ¡Usted! Llegué, a duras penas. Me dejaron dormir en un pajar.",
                    "[amable] Sin esa venda no la contaba. Le debo una, viajero.");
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
            n.Choice("Ahora no puedo ayudarlo", () => new DialogueNode("[tenso] Entiendo... Vaya, vaya. Yo espero aquí, junto al poste."));
        }

        static DialogueNode CocheroRoad()
        {
            var n = new DialogueNode(
                "[neutral] Se vino la ladera entera. Los caballos se espantaron con la niebla y volcamos.",
                "[neutral] Cenizal queda al noreste, siguiendo el camino. Dicen que ahí todavía queda gente.");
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
    }
}
