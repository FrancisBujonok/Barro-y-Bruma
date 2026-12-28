using BrumaPx.Atmosphere;
using BrumaPx.Characters;
using BrumaPx.Combat;
using BrumaPx.Dialogue;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// Chapter one, stage 4 (claude/capitulo-1-logica.md): the guard of Cenizal and his ash mark, the woodcutter's
    /// key, freedom and cure, and what happens between him and the doctor at the second jump.
    /// - The guard calls the hero over at the gate and asks to see his arms. With the body's Bruma above half (or if
    ///   the hero refuses) he lets him in but marks his cloak with ash: the inhabited houses of Cenizal bar their
    ///   doors, the coachman shies away, and the doctor is told (he then speaks as one who knows).
    /// - The key of the shackles is in the doctor's chest: it can be taken at night, when he leaves his camp, or by
    ///   day if he cannot see the hero (hidden in the dark). After the night of his visit to the cabin (the jump after
    ///   the suspicious line) it also lies on the floor of the hidden room, where he dropped it.
    /// - Bitter tincture cures the woodcutter (two doses if he drank the doctor's flask); but while he stays chained
    ///   the one who comes at night doses him again, and the cure is undone at the next jump. Freed, he leaves.
    /// - At the second jump, if he was freed he goes after the doctor: cured, he lives (he is in Cenizal) and the
    ///   doctor flees; not cured, he dies (his body on the river bank) and the doctor flees all the same.
    /// </summary>
    public static class Stage4
    {
        public const string Marcado = "marcado", GuardiaOk = "guardia_ok", MedicoSabeInfectado = "medico_sabe_infectado";
        public const string Visita = "medico_visita", LenadorLibre = "lenador_libre", LenadorCurado = "lenador_curado",
            LenadorDosis = "lenador_dosis_1", LenadorRecayo = "lenador_recayo", LenadorSeFue = "lenador_se_fue",
            MedicoHuyo = "medico_huyo", LenadorVivo = "lenador_vivo", LenadorMuerto = "lenador_muerto";

        static readonly Vector3 Gate = new Vector3(227.3f, 0f, 120.6f);           // marker k4, Puerta de Cenizal
        static readonly Vector3 Plaza = new Vector3(236.7f, 0f, 131.1f);          // marker k3, the well square
        static readonly Vector3 Cabin = new Vector3(-7f, 0f, 130f);               // marker k74, Cabaña del leñador
        public static readonly Vector3 LenadorInCenizal = new Vector3(235.3f, 0f, 128.4f);    // west of the well

        static GameObject _medicoCabin, _lenadorCenizal, _body, _key;
        static TalkableNpc _medicoCamp;
        static float _guardCalledAt = -100f, _findAt, _keyLookAt;
        static Vector3 _river;
        static bool _riverKnown;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            _medicoCabin = _lenadorCenizal = _body = _key = null;
            _medicoCamp = null;
            _guardCalledAt = -100f;
            _findAt = _keyLookAt = 0f;
            _riverKnown = false;
            BuildingDoor.Refusal = DoorRefusal;
            Searchable.Refusal = ChestRefusal;
        }

        static bool Has(string f) { return ChapterState.Has(f); }

        static bool Night(DayNightWeather sky)
        {
            float h = sky != null ? sky.timeOfDay : 12f;
            return h >= 20.5f || h < 5.5f;
        }

        static DayNightWeather Sky() { return Object.FindFirstObjectByType<DayNightWeather>(); }

        static Vector3 CampPos()
        {
            var f = MapGrid.File;
            if (f != null && f.markers != null)
                foreach (var m in f.markers) if (m != null && m.type == "npc" && NpcFate.Who(m) == NpcFate.Medico) return new Vector3(m.x, 0f, m.z);
            return new Vector3(59f, 0f, 121.5f);
        }

        static MapMarker Marker(string who)
        {
            var f = MapGrid.File;
            if (f == null || f.markers == null) return null;
            foreach (var m in f.markers) if (m != null && m.type == "npc" && NpcFate.Who(m) == who) return m;
            return null;
        }

        // ------------------------------------------------------------------------------------------ jumps

        public static void OnJumped(int jump)
        {
            // cured but still chained: the one who comes at night doses him again
            if (Has(LenadorCurado) && !Has(LenadorLibre))
            {
                ChapterState.Unset(LenadorCurado);
                ChapterState.Unset(LenadorDosis);
                ChapterState.Unset("lenador_recayo_dicho");
                ChapterState.Set(LenadorRecayo);
            }
            // the night after the suspicious line he went to the cabin (and dropped the key there)
            if (Has(Chapter1Talk.FlagSospecha) && !Has(Visita))
            {
                ChapterState.Set(Visita);
                ChapterState.Set(Visita + "_j" + jump);
            }
            // the second jump: the freed woodcutter goes after the doctor
            if (jump == 2 && Has(LenadorLibre))
            {
                ChapterState.Set(MedicoHuyo);
                bool alive = Has(LenadorCurado);
                ChapterState.Set(alive ? LenadorVivo : LenadorMuerto);
                PlagueLedger.Set(NpcFate.Lenador, alive ? NpcPlagueState.Cured : NpcPlagueState.Dead);
                foreach (var t in Object.FindObjectsByType<TalkableNpc>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                    if (t != null && NpcFate.Who(t.displayName) == NpcFate.Medico) Object.Destroy(t.gameObject);
                _medicoCamp = null;
            }
        }

        public static void Expect()
        {
            if (Has(MedicoHuyo))
                Journal.Expect("medico_huyo", CampPos(), 12f, "El campamento vacío",
                    "El médico se fue. Dejó el fuego humeando, la mesa revuelta y los frascos rotos en el barro. Se llevó los libros.");
            if (Has(LenadorVivo))
                Journal.Expect("lenador_cenizal", LenadorInCenizal, 9f, "El leñador",
                    "El leñador llegó a Cenizal. Encontró al médico junto al río, antes del amanecer, y el médico huyó.");
            if (Has(LenadorMuerto))
                Journal.Expect("lenador_rio", RiverSpot(), 9f, "El leñador",
                    "En la orilla del río, entre los juncos, el cuerpo del leñador. Tiene las muñecas en carne viva, de los grilletes. La Bruma llegó antes que él.");
        }

        // ------------------------------------------------------------------------------------------ every half second

        /// <summary>Wherever the hero is (also in the basement).</summary>
        public static void TickAny(Vector3 hero)
        {
            var inv = Bag();
            // the key: taken from the floor of the hidden room (the chest writes its own note)
            if (!Has(NpcFate.FlagLlave) && inv != null && inv.CountWhere(i => i != null && i.Id == NpcFate.KeyItem) > 0)
            {
                ChapterState.Set(NpcFate.FlagLlave);
                Journal.Write("llave", "La llave",
                    "En el piso de la sala oculta había una llave chica de hierro. El que viene de noche la perdió.");
            }
            // only one key: once the hero has it (from the chest or the floor) the one on the floor goes
            if (Has(NpcFate.FlagLlave) && _key != null) { Object.Destroy(_key); _key = null; }
            // after his visit the key lies in the hidden room (shown with it, behind the wardrobe)
            if (Has(Visita) && !Has(NpcFate.FlagLlave) && _key == null && Time.time >= _keyLookAt)
            {
                _keyLookAt = Time.time + 2f;
                Vector3 d = hero - Cabin;
                d.y = 0f;
                var b = d.magnitude < 45f ? Building.WithBasementNear(Cabin, 30f) : null;
                var item = Merchants.Item(NpcFate.KeyItem);
                // on the boards in front of him, a little to his left as he looks out, clear of the straw (from the
                // anchor of the room, so it lies on the floor of the hidden room whatever its height)
                if (b != null && b.secretRoot != null && b.occupantAnchor != null && item != null && MapWorld.Current != null)
                    _key = MapWorld.Current.SpawnPickup(b.secretRoot.transform,
                        b.occupantAnchor.position + b.transform.rotation * new Vector3(0.45f, 0f, -1.05f), item, "Llave");
            }
            // freed: once the talk is over he climbs out and goes
            if (Has(LenadorLibre) && !Has(LenadorSeFue) && !Talking())
            {
                foreach (var t in Object.FindObjectsByType<TalkableNpc>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                    if (t != null && t.gameObject != _lenadorCenizal && NpcFate.Who(t.displayName) == NpcFate.Lenador) Object.Destroy(t.gameObject);
                ChapterState.Set(LenadorSeFue);
                MapWorld.Banner("El leñador sube la escalera a tropezones y se va.", 4f);
            }
        }

        /// <summary>Outside only.</summary>
        public static void Tick(Vector3 hero)
        {
            var sky = Sky();
            bool night = Night(sky);
            MedicoAtCamp(hero, night);
            MedicoAtCabin(hero);
            LenadorAfter(hero);
            GuardCall(hero);
        }

        static void MedicoAtCamp(Vector3 hero, bool night)
        {
            if (_medicoCamp == null && Time.time >= _findAt)
            {
                _findAt = Time.time + 3f;
                foreach (var t in Object.FindObjectsByType<TalkableNpc>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                    if (t != null && t.gameObject != _medicoCabin && NpcFate.Who(t.displayName) == NpcFate.Medico) _medicoCamp = t;
            }
            bool visit = VisitWindow();
            if (_medicoCamp != null)
            {
                bool away = night || visit || Has(MedicoHuyo);
                if (_medicoCamp.gameObject.activeSelf == away) _medicoCamp.gameObject.SetActive(!away);
            }
            if (night && !Has(MedicoHuyo) && !Journal.Knows("medico_noche"))
            {
                Vector3 d = CampPos() - hero;
                d.y = 0f;
                if (d.magnitude < 12f)
                    Journal.Write("medico_noche", "El médico de noche",
                        "De noche el médico no está en su campamento. La tienda queda sola, con el farol apagado. ¿Adónde va?");
            }
        }

        // the morning after the night of his visit (the first hours of that jump)
        static bool VisitWindow()
        {
            return Has(Visita + "_j" + ChapterState.Jump) && !Has(MedicoHuyo) && ChapterState.Hours - ChapterState.JumpAtHours < 3.5f;
        }

        static void MedicoAtCabin(Vector3 hero)
        {
            bool there = VisitWindow();
            Vector3 at = CabinDoor();
            Vector3 d = at - hero;
            d.y = 0f;
            if (there && _medicoCabin == null && d.magnitude < 60f && MapWorld.Current != null)
            {
                var m = Marker(NpcFate.Medico);
                if (m != null)
                {
                    _medicoCabin = MapWorld.Current.SpawnNpcAt(m, at, 180f);
                    if (_medicoCabin != null)
                    {
                        _medicoCabin.name = "NPC Médico (cabaña)";
                        var t = _medicoCabin.GetComponent<TalkableNpc>();
                        if (t != null) t.script = MedicoCabana;
                    }
                }
            }
            else if (_medicoCabin != null && (!there || d.magnitude > 90f) && !Talking())
            {
                Object.Destroy(_medicoCabin);
                _medicoCabin = null;
            }
        }

        static Vector3 CabinDoor()
        {
            var b = Building.WithBasementNear(Cabin, 30f);
            if (b != null) { var p = b.transform.TransformPoint(new Vector3(-0.8f, 0f, -3.5f)); p.y = 0f; return p; }
            return Cabin + new Vector3(-0.8f, 0f, -3.5f);
        }

        static void LenadorAfter(Vector3 hero)
        {
            // alive: in Cenizal, by the well
            Vector3 d = LenadorInCenizal - hero;
            d.y = 0f;
            if (Has(LenadorVivo) && _lenadorCenizal == null && d.magnitude < 60f && MapWorld.Current != null)
            {
                var m = Marker(NpcFate.Lenador);
                if (m != null)
                {
                    _lenadorCenizal = MapWorld.Current.SpawnNpcAt(m, LenadorInCenizal, 200f);
                    if (_lenadorCenizal != null)
                    {
                        _lenadorCenizal.name = "NPC Leñador (Cenizal)";
                        ActorSpriteDriver.Attach(_lenadorCenizal, "LenadorLibre", ActorSpriteDriver.Mode.Npc);
                        var t = _lenadorCenizal.GetComponent<TalkableNpc>();
                        if (t != null) { t.displayName = "Leñador"; t.script = LenadorCenizal; }      // no longer shut in
                    }
                }
            }
            else if (_lenadorCenizal != null && d.magnitude > 90f) { Object.Destroy(_lenadorCenizal); _lenadorCenizal = null; }

            // dead: his body on the river bank
            if (Has(LenadorMuerto))
            {
                Vector3 r = RiverSpot();
                Vector3 e = r - hero;
                e.y = 0f;
                if (_body == null && e.magnitude < 60f) _body = StillSprite.Spawn("LenadorLibre", "death", r, 160f, "Cuerpo del leñador");
                else if (_body != null && e.magnitude > 90f) { Object.Destroy(_body); _body = null; }
            }
        }

        /// <summary>
        /// A bank cell of the Río Ceniza some 24 m from the doctor's camp (walkable, with water next to it), where
        /// the woodcutter caught up with him. Found from the map once, the same every time.
        /// </summary>
        public static Vector3 RiverSpot()
        {
            if (_riverKnown) return _river;
            Vector3 camp = CampPos();
            _river = camp + new Vector3(0f, 0f, -24f);
            if (!MapGrid.Loaded) return _river;
            _riverKnown = true;
            float best = float.MaxValue;
            int c0 = MapGrid.ColOf(camp.x), r0 = MapGrid.RowOf(camp.z);
            for (int r = r0 - 22; r <= r0 + 22; r++)
                for (int c = c0 - 22; c <= c0 + 22; c++)
                {
                    if (!MapGrid.InBounds(c, r)) continue;
                    byte id = MapGrid.IdAt(c, r);
                    if (MapGrid.IsBlockedId(id) || id == MapGrid.WaterDeckId || id == 5 || id == 10) continue;   // not on a road or in a village
                    bool wet = false;
                    for (int j = -1; j <= 1 && !wet; j++)
                        for (int i = -1; i <= 1 && !wet; i++)
                            if (MapGrid.InBounds(c + i, r + j) && MapGrid.IdAt(c + i, r + j) == 4) wet = true;
                    if (!wet) continue;
                    var p = new Vector3(MapGrid.CellX(c), 0f, MapGrid.CellZ(r));
                    float dist = new Vector2(p.x - camp.x, p.z - camp.z).magnitude;
                    if (dist < 14f || dist > 40f) continue;
                    float score = Mathf.Abs(dist - 24f) + (p.z > camp.z ? 6f : 0f);     // downstream, south of the camp
                    if (score < best) { best = score; _river = p; }
                }
            return _river;
        }

        // the guard calls over a hero who walks through the gate without having shown his arms
        static void GuardCall(Vector3 hero)
        {
            if (Has(GuardiaOk) || Has(Marcado) || Talking() || Inventory.MenuOpen) return;
            if (Time.time - _guardCalledAt < 40f) return;
            Vector3 d = Gate - hero;
            d.y = 0f;
            if (d.magnitude > 6f) return;
            TalkableNpc guard = null;
            foreach (var t in TalkableNpc.All) if (t != null && NpcFate.Who(t.displayName) == NpcFate.Guardia) guard = t;
            var box = Object.FindFirstObjectByType<DialogueBox>();
            var h = DioramaHeroCache.Hero;
            if (guard == null || box == null || h == null) return;
            _guardCalledAt = Time.time;
            var dh = h.GetComponent<DioramaHero>();
            if (dh != null) dh.FaceTowards(guard.transform.position);
            box.Open(guard);
        }

        static bool Talking()
        {
            var box = Object.FindFirstObjectByType<DialogueBox>();
            return box != null && box.IsOpen;
        }

        static Inventory Bag()
        {
            var h = DioramaHeroCache.Hero;
            return h != null ? h.GetComponent<Inventory>() : null;
        }

        // ------------------------------------------------------------------------------------------ refusals

        static string DoorRefusal(BuildingDoor door)
        {
            if (!Has(Marcado) || door == null) return null;
            var b = door.GetComponentInParent<Building>();
            if (b == null || !b.name.StartsWith("Casa")) return null;
            Vector3 d = b.transform.position - Plaza;
            d.y = 0f;
            if (d.magnitude > 45f) return null;
            return "Alguien traba la puerta: \"¡Váyase, marcado!\"";
        }

        static string ChestRefusal(Searchable s)
        {
            string lake = Stage6.WaterRefusal(s);      // the lake needs the doctor's flask
            if (lake != null) return lake;
            if (s == null || !s.IsDoctorChest || Has(MedicoHuyo)) return null;
            if (_medicoCamp == null || !_medicoCamp.isActiveAndEnabled) return null;          // he is out (night, his visit)
            Vector3 d = _medicoCamp.transform.position - s.transform.position;
            d.y = 0f;
            if (d.magnitude > 7f) return null;
            if (HeroOrigin.Has(BrumaPx.Data.BackgroundSkill.Ganzua)) return null;             // the thief's hands are quicker than his eyes
            var h = DioramaHeroCache.Hero;
            var vis = h != null ? h.GetComponent<HeroVisibility>() : null;
            if (vis != null && vis.State == VisibilityState.Hidden) return null;              // in the dark he does not see
            ChapterState.Set("medico_vio_robo");
            return "El médico: \"Eso no es suyo. Aléjese de mis cosas.\"";
        }

        // ------------------------------------------------------------------------------------------ talks

        public static DialogueNode Guardia()
        {
            if (Has(Marcado)) return new DialogueNode("[tenso] No se me acerque más de lo necesario. Ya le avisé al médico.");
            if (Has(GuardiaOk)) return new DialogueNode("[neutral] Siga. Y cúbrase la boca cuando tosa alguien.");
            var n = new DialogueNode(
                "[tenso] ¡Alto! Nadie entra a Cenizal sin mostrar los brazos.",
                "[neutral] Desde que llegó la Bruma revisamos a todos. Las manchas empiezan por ahí.");
            GuardiaChoices(n);
            return n;
        }

        static void GuardiaChoices(DialogueNode n)
        {
            n.Choice("Mostrar los brazos", Inspect);
            OwnLines.Guardia(n, GuardiaChoices);
            n.Choice("No voy a mostrar nada", () =>
            {
                var r = new DialogueNode(
                    "[tenso] El que esconde los brazos tiene algo que esconder.",
                    "[neutral] Pase si quiere: no voy a pelear con usted en la puerta. Pero le marco la capa, y nadie le va a abrir.");
                r.onEnter = () => Mark("Me negué a mostrarle los brazos al guardia de Cenizal. Me dejó pasar, pero me marcó la capa con una cruz de ceniza: nadie me va a abrir la puerta, y el médico ya lo sabe.");
                return r;
            });
        }

        static DialogueNode Inspect()
        {
            var h = DioramaHeroCache.Hero;
            var body = h != null ? h.GetComponent<HeroBody>() : null;
            float level = body != null ? body.Overall01 : 0f;
            if (level > 0.5f)
            {
                var n = new DialogueNode(
                    "[tenso] Eso es Bruma. Y de la que no se va.",
                    "[neutral] Pase. No lo voy a dejar morir en el camino como a un perro. Pero le marco la capa: que todos sepan.",
                    "[tenso] Y el médico se va a enterar hoy mismo.");
                n.onEnter = () => Mark("El guardia de Cenizal me vio la Bruma en los brazos. Me dejó pasar, pero me marcó la capa con una cruz de ceniza: nadie me va a abrir la puerta, y el médico ya lo sabe.");
                return n;
            }
            var ok = new DialogueNode("[neutral] ...Limpio. Por ahora.", "[neutral] Pase. Y no toque a los que tosen.");
            ok.onEnter = () =>
            {
                ChapterState.Set(GuardiaOk);
                Journal.Write("guardia", "El guardia", "El guardia de Cenizal me revisó los brazos en la puerta. Limpio, por ahora.");
            };
            return ok;
        }

        static void Mark(string note)
        {
            ChapterState.Set(Marcado);
            ChapterState.Set(MedicoSabeInfectado);
            Journal.Write("marcado", "Marcado", note);
        }

        static DialogueNode MedicoCabana()
        {
            var n = new DialogueNode(
                "[tenso] Ah. Buenos días.",
                "[neutral] Vine a ver si el leñador había vuelto a su casa. Nadie lo ve desde hace semanas, ¿sabe?",
                "[neutral] Si usted lo encuentra, avíseme a mí primero. A nadie más.");
            n.onEnter = () => Journal.Write("medico_cabana", "El médico en la cabaña",
                "A la mañana el médico salía de la cabaña del leñador. Dijo que venía a ver si el leñador había vuelto. Me pidió que, si lo encuentro, le avise a él primero.");
            return n;
        }

        static DialogueNode LenadorCenizal()
        {
            return new DialogueNode(
                "[neutral] Lo encontré junto al río, antes del amanecer. Tenía la máscara puesta, como siempre.",
                "[tenso] Corrió como una rata entre los juncos. Se fue... pero los que son como él siempre vuelven.",
                "[amable] Si no fuera por ti, seguiría en ese sótano.");
        }

        // ------------------------------------------------------------------------------------------ the woodcutter: cure and freedom

        /// <summary>Extra answers for the woodcutter's talk (added by Chapter1Talk.LenadorChoices).</summary>
        public static void LenadorChoices(DialogueNode n)
        {
            if (!Has(LenadorCurado) && HasItem("tintura"))
                n.Choice("Darle tintura amarga", LenadorTintura, Dose);
            if (HasItem(NpcFate.KeyItem))
                n.Choice("Abrir los grilletes con la llave", LenadorLibreNode, Free);
            else
                n.Own("ratero", "Abrir los grilletes con las ganzúas", LenadorLibreNode, () => Loose("Con las ganzúas le abrí"));
        }

        static void Dose()
        {
            var inv = Bag();
            BrumaPx.Data.ItemDef used;
            if (inv == null || !inv.TakeOne(i => i != null && i.Id == "tintura", out used)) return;
            bool twoNeeded = Has(Chapter1Talk.FlagFrascoDado) || Stage6.LenadorNeedsTwo;
            if (twoNeeded && !Has(LenadorDosis))
            {
                ChapterState.Set(LenadorDosis);
                Journal.Write("lenador_dosis", "La tintura",
                    "Le di tintura amarga al leñador. Ayudó, pero no alcanzó: lo que le dio el médico lo tiene muy adentro. Hace falta otra.");
                return;
            }
            ChapterState.Set(LenadorCurado);
            PlagueLedger.Set(NpcFate.Lenador, NpcPlagueState.Sick);
            Journal.Write("lenador_curado", "La tintura",
                Has(LenadorLibre) ? "Con la tintura, la Bruma del leñador bajó." :
                "Con la tintura, la Bruma del leñador bajó. Pero mientras siga encadenado, el que viene de noche lo va a volver a enfermar.");
        }

        static DialogueNode LenadorTintura()
        {
            if (Has(LenadorCurado))
                return new DialogueNode("[amable] Se me aclara la cabeza... por primera vez en días.", "[neutral] Ya no arde. Todavía no.");
            return new DialogueNode("[tenso] Ayuda un poco... pero sigue ahí, quemando. Más adentro.");
        }

        static void Free()
        {
            var inv = Bag();
            BrumaPx.Data.ItemDef used;
            if (inv == null || !inv.TakeOne(i => i != null && i.Id == NpcFate.KeyItem, out used)) return;
            Loose("Le abrí");
        }

        // the shackles are off, with the key or with the thief's picklocks (how: how the note starts)
        static void Loose(string how)
        {
            ChapterState.Set(LenadorLibre);
            Journal.Write("lenador_libre", "Libre",
                Has(LenadorCurado)
                    ? how + " los grilletes al leñador. Con la tintura en la sangre, la Bruma ya no le sube. Se fue a buscar al que viene de noche."
                    : how + " los grilletes al leñador. Se fue tambaleando, con la Bruma todavía adentro. Dijo que iba a buscar al que viene de noche.");
        }

        static DialogueNode LenadorLibreNode()
        {
            if (Has(LenadorCurado))
                return new DialogueNode(
                    "[amable] Las manos... siento las manos.",
                    "[tenso] No me quedo ni un minuto más acá. Y si lo encuentro, que Dios lo ayude a él.");
            return new DialogueNode(
                "[tenso] Libre... pero esto me sigue quemando por dentro.",
                "[tenso] No importa. Primero lo encuentro a él.");
        }

        static bool HasItem(string id)
        {
            var inv = Bag();
            return inv != null && inv.CountWhere(i => i != null && i.Id == id) > 0;
        }
    }

    /// <summary>
    /// A sprite that holds one frame of a clip and does nothing else (the woodcutter's body on the river bank).
    /// Built like the crows: a DioramaSprite with the config of an actor in Resources/Actors.
    /// </summary>
    public sealed class StillSprite : MonoBehaviour
    {
        DioramaSprite _sprite;
        string _clip;

        public static GameObject Spawn(string actorId, string clip, Vector3 at, float yaw, string name)
        {
            var cfg = ActorSpriteConfig.Load(actorId);
            if (cfg == null || cfg.set == null || cfg.material == null) return null;
            var go = new GameObject(name);
            go.transform.position = at;
            go.transform.rotation = Quaternion.Euler(0f, yaw, 0f);
            var s = go.AddComponent<StillSprite>();
            s._clip = clip;
            var sg = new GameObject("Sprite");
            sg.transform.SetParent(go.transform, false);
            s._sprite = sg.AddComponent<DioramaSprite>();
            s._sprite.set = cfg.set;
            s._sprite.material = cfg.material;
            s._sprite.shadowMaterial = cfg.shadowMaterial;
            if (cfg.set.ClipsHaveSheets) s._sprite.UseClipSheets();
            else s._sprite.SetLayers(cfg.set.layers);
            var cam = Camera.main;
            float camYaw = cam != null ? cam.transform.eulerAngles.y : 45f;
            s._sprite.direction = CharacterLayerSet.ViewFor(yaw - camYaw, cfg.set.views);
            return go;
        }

        void Update()
        {
            if (_sprite == null) return;
            int n = _sprite.FramesOf(_clip);
            if (n > 0) _sprite.Hold(_clip, n - 1);
        }
    }
}
