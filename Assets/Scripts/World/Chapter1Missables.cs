using System.Collections.Generic;
using BrumaPx.Audio;
using BrumaPx.Characters;
using BrumaPx.Data;
using BrumaPx.Dialogue;
using BrumaPx.Player;
using BrumaPx.Save;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// The things of chapter one that can be missed (claude/perdibles-cap1.md, chosen by Francis 2026-12-28):
    /// - The farmhand of Cenizal falls ill after the first jump and hides it. A bitter tincture before the second one
    ///   saves him; without it he is the Taken of the burnt field (marker k40), and he is gone from the square.
    /// - The house of the loom (casa 4) is nailed up at the second jump with the aldeana's sister and their sick father
    ///   inside. Until the first dawn after it she can be got out by breaking the door; at night she knocks. After
    ///   that nobody knocks, and whoever opens finds the two of them.
    /// - The voice of the dry well (<see cref="DryWell"/>) has its own component.
    /// The dreams of the refuges are in RefugeDreams. What he does here is kept in story flags (ChapterState).
    /// </summary>
    public static class Missables
    {
        // ------------------------------------------------------------------------------------------ the farmhand

        public const string CampesinoSecreto = "campesino_secreto", CampesinoCurado = "campesino_curado";
        /// <summary>The Taken of the burnt field in the map tool ("era un aldeano").</summary>
        const string CampesinoMarker = "k40";
        const string TinturaItem = "tintura", HierbaItem = "hierba_seca", VendaItem = "venda";

        /// <summary>He was not cured in time: he left the square for his field.</summary>
        public static bool CampesinoLost { get { return ChapterState.Jump >= 2 && !Has(CampesinoCurado); } }
        public static bool CampesinoSick { get { return ChapterState.Jump == 1 && !Has(CampesinoCurado); } }

        /// <summary>An enemy group of the map that never comes: the farmhand was cured, so nobody is out in his field.</summary>
        public static bool Spared(string markerId) { return markerId == CampesinoMarker && Has(CampesinoCurado); }

        /// <summary>The sprite of an enemy who was somebody (his straw hair and rope belt), or null.</summary>
        public static string SpriteFor(string markerId) { return markerId == CampesinoMarker ? "CampesinoTomado" : null; }

        public static bool HasTintura() { return Count(TinturaItem) > 0; }

        public static void TellSecret()
        {
            ChapterState.Set(CampesinoSecreto);
            Journal.Write("campesino_tos", "El campesino",
                "El campesino de Cenizal tose y esconde la mano en la manga. Me pidió que no se lo diga a nadie: tiene miedo de que lo encierren. La curandera dice que la tintura amarga hace retroceder la Bruma, si es poca. Esta todavía es poca.");
        }

        public static void Cure()
        {
            if (!Take(TinturaItem)) return;
            ChapterState.Set(CampesinoSecreto);
            ChapterState.Set(CampesinoCurado);
            ChapterState.Set("campesino_noche_" + ChapterState.Nights);
            PlagueLedger.Set("campesino", NpcPlagueState.Cured);
            Give(HierbaItem, 3);
            Journal.Write("campesino_curado", "El campesino",
                "Le di tintura amarga al campesino. Se le fue la mancha de la mano. Me dio las últimas hierbas de su campo.");
        }

        /// <summary>He was cured since the hero last slept: it is too soon to say how the night went.</summary>
        public static bool CuredToday { get { return Has("campesino_noche_" + ChapterState.Nights); } }

        static float _coughIn = 3f, _coughSoundAt = -1f;

        /// <summary>CenizalVillagers, twice a second, while he is out in the square: a hand to the mouth and a cough.</summary>
        public static void Cough(GameObject farmhand, float distance)
        {
            if (_coughSoundAt > 0f && Time.time >= _coughSoundAt)
            {
                _coughSoundAt = -1f;
                if (farmhand != null && distance < 24f) Sound("sfx_tos", farmhand.transform.position + Vector3.up * 1.6f, 0.85f);
            }
            if (!CampesinoSick || farmhand == null || distance > 20f) return;
            _coughIn -= 0.5f;
            if (_coughIn > 0f) return;
            _coughIn = Random.Range(9f, 17f);
            var d = farmhand.GetComponent<ActorSpriteDriver>();
            if (d != null) d.PlayOnce("preocupado");        // his hand comes up to his mouth in the fifth picture
            _coughSoundAt = Time.time + 0.8f;
        }

        // ------------------------------------------------------------------------------------------ the house of the loom

        public const string TapiadaOida = "tapiada_oida", TapiadaAbierta = "tapiada_abierta", TapiadaTarde = "tapiada_tarde",
            TapiadaSinPuerta = "tapiada_sin_puerta", TejedoraViva = "tejedora_viva";
        const string House = "_casa4", FatherName = "Infectado padre", SisterName = "Infectado hermana";
        /// <summary>From seven in the morning of the second jump to six the next day.</summary>
        const float UntilDawn = 23f;

        // in the local space of CasaEntramado: the father on the clear floor by the loom, she by the hearth, across the table
        static readonly Vector3 FatherSpot = new Vector3(-3.4f, 0f, -1.25f), SisterSpot = new Vector3(4.0f, 0f, 2.2f);

        static MapWorld _world;
        static bool _whole;                      // the door was seen whole after the second jump
        static GameObject _voice, _father, _taken, _sister;
        static Vector3 _houseAt;                 // its chunk is switched off sooner than its people are taken away
        static bool _houseKnown;
        static float _knockIn;

        /// <summary>She can still be got out.</summary>
        public static bool TapiadaInTime
        {
            get { return ChapterState.Jump >= 2 && ChapterState.Hours < ChapterState.JumpAtHours + UntilDawn && !Has(TapiadaSinPuerta); }
        }

        /// <summary>Nobody opened, and nobody knocks any more.</summary>
        public static bool TapiadaLost
        {
            get { return ChapterState.Jump >= 2 && !TapiadaInTime && !Has(TapiadaAbierta) && !Has(TapiadaSinPuerta); }
        }

        /// <summary>She is still in the house (the square waits for her to leave it).</summary>
        public static bool TejedoraInside { get { return _sister != null; } }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            _world = null;
            _whole = false;
            _voice = _father = _taken = _sister = null;
            _coughIn = 3f;
            _coughSoundAt = -1f;
            _knockIn = 2f;
        }

        public static void OnJumped(int jump)
        {
            if (jump != 2) return;
            _whole = false;
            _knockIn = 2f;
            if (!Has(CampesinoCurado)) PlagueLedger.Set("campesino", NpcPlagueState.Dead);
        }

        /// <summary>Notes for when he finds out (NpcFate.Expect: after a jump and when a game is loaded).</summary>
        public static void Expect()
        {
            if (!CampesinoLost) return;
            var m = Marker(CampesinoMarker);
            if (m == null) return;
            Journal.Expect("campesino_tomado", new Vector3(m.x, 0f, m.z), 14f, "El campesino", Has(CampesinoSecreto)
                ? "Encontré al campesino de Cenizal. Volvió a su trigo quemado y ya no es él. Me había pedido que no dijera nada. No dije nada."
                : "En el campo quemado había un Tomado con cinto de soga y pelo de paja. Era el campesino que miraba la puerta de la ciudad.");
        }

        /// <summary>Outside only, twice a second (NpcFate.Tick).</summary>
        public static void Tick(Vector3 hero)
        {
            var w = MapWorld.Current;
            if (w == null) return;
            if (w != _world) { _world = w; _whole = false; _houseKnown = false; _voice = _father = _taken = _sister = null; }    // a new scene
            if (ChapterState.Jump < 2 || Has(TapiadaSinPuerta)) return;

            Building house = null;
            foreach (var b in Building.All) if (b != null && b.name.EndsWith(House)) { house = b; break; }
            if (house != null) { _houseAt = house.transform.position; _houseKnown = true; }
            if (_houseKnown) TakeAway(hero);
            if (house == null || house.door == null) { Voice(false, hero); return; }
            var door = house.door;
            Vector3 at = door.transform.TransformPoint(door.promptPoint);
            float dist = Flat(at - hero);

            bool inTime = TapiadaInTime;
            if (!door.IsBroken)
            {
                _whole = true;
                Voice(inTime && dist < 14f, at);
                if (inTime && SkyClock.IsNight) Knock(door, dist);
                else if (TapiadaLost && Has(TapiadaOida))
                    Journal.Expect("tapiada_callada", at, 12f, "La casa del telar",
                        "En la casa del telar ya no golpea nadie. Esperé un rato junto a la puerta, por si acaso.");
                return;
            }

            Voice(false, at);
            if (!Has(TapiadaAbierta) && !Has(TapiadaTarde))
            {
                // the door was already down when the plague came: they had nothing to nail up
                if (!_whole) { ChapterState.Set(TapiadaSinPuerta); return; }
                ChapterState.Set(inTime ? TapiadaAbierta : TapiadaTarde);
                PlagueLedger.Set("tejedora", inTime ? NpcPlagueState.Healthy : NpcPlagueState.Dead);
                if (!inTime)
                    Journal.Write("tapiada_tarde", "Llegué tarde",
                        "Rompí la puerta de la casa del telar un día tarde. Adentro había dos, de pie, esperando. Una llevaba un pañuelo rojo.");
            }
            Indoors(w, house, Flat(house.transform.position - hero));
        }

        // They hang from the map, not from the house. The infected go when he is far from the house and from them; the
        // weaver, once they have talked, as soon as he is not looking: by day she is by the well with her sister.
        static void TakeAway(Vector3 hero)
        {
            float dist = Flat(_houseAt - hero);
            if (_father != null && dist > 90f && Flat(_father.transform.position - hero) > 45f) { Object.Destroy(_father); _father = null; }
            if (_taken != null && dist > 90f && Flat(_taken.transform.position - hero) > 45f) { Object.Destroy(_taken); _taken = null; }
            if (_sister != null && dist > (Has(TejedoraViva) ? 24f : 90f)) { Object.Destroy(_sister); _sister = null; }
        }

        // Who is in the house once it is open.
        static void Indoors(MapWorld w, Building house, float dist)
        {
            if (dist > 45f) return;
            bool saved = Has(TapiadaAbierta);
            float yaw = house.transform.eulerAngles.y;
            // he stands with his face to the wall
            if (_father == null) _father = w.SpawnInfected(FatherName, house.transform.TransformPoint(FatherSpot), yaw + 270f, 1);
            if (!saved && _taken == null) _taken = w.SpawnInfected(SisterName, house.transform.TransformPoint(SisterSpot), yaw + 180f, 2);
            if (saved && _sister == null && !Has(TejedoraViva))
                _sister = CenizalVillagers.Put(w, "tejedora", "Tejedora", "Tejedora", "tejedora", house.transform.TransformPoint(SisterSpot), yaw + 180f, Weaver);
        }

        static bool FatherDead { get { return WorldState.Killed.Contains(FatherName); } }

        static void Knock(BuildingDoor door, float dist)
        {
            if (dist > 32f) return;
            if (dist < 16f && !Has(TapiadaOida))
            {
                ChapterState.Set(TapiadaOida);
                Journal.Write("tapiada_golpes", "Golpes",
                    "De noche golpean la puerta de la casa del telar, en Cenizal. Golpean desde adentro. Los vecinos la tapiaron por la peste, y los vecinos también oyen.");
            }
            _knockIn -= 0.5f;
            if (_knockIn > 0f) return;
            _knockIn = Random.Range(6f, 11f);
            door.Rattle();
            Sound("sfx_golpes", door.transform.position + Vector3.up * 1.3f, 1f);
        }

        // someone to talk to through the boards: no body, only the name on the box
        static void Voice(bool on, Vector3 at)
        {
            if (on && _voice == null)
            {
                _voice = new GameObject("Voz tras la puerta");
                _voice.transform.SetParent(_world.transform, false);
                _voice.transform.position = new Vector3(at.x, 0f, at.z);
                var t = _voice.AddComponent<TalkableNpc>();
                t.displayName = "Voz tras la puerta";
                t.portraitId = "puerta";                 // the boards and a dyed hand (tools/blender/retratos_voces.py)
                t.interactRadius = 1.6f;
                t.script = BehindTheDoor;
            }
            else if (!on && _voice != null) { Object.Destroy(_voice); _voice = null; }
        }

        // ------------------------------------------------------------------------------------------ what they say

        static DialogueNode BehindTheDoor()
        {
            var n = Has("tapiada_hablada")
                ? new DialogueNode("[tenso] ¿Sigues ahí? Pensé que te habías ido, como los otros.")
                : new DialogueNode(
                    "[tenso] ¿Hay alguien? Por favor, no te vayas.",
                    "[tenso] Nos clavaron la puerta a mi padre y a mí. El enfermo es él. Yo no tengo nada.");
            n.onEnter = () => { ChapterState.Set("tapiada_hablada"); ChapterState.Set(TapiadaOida); };
            DoorChoices(n);
            return n;
        }

        static void DoorChoices(DialogueNode n)
        {
            n.Choice("¿Cómo sé que no estás enferma?", () =>
            {
                var r = new DialogueNode(
                    "[tenso] Mírame la mano. Aquí, entre las tablas.",
                    "[tenso] Está violeta, sí. Es tinte, de la lana. Te lo juro. Es tinte.");
                DoorChoices(r);
                return r;
            });
            n.Choice("¿Dónde está tu padre?", () =>
            {
                var r = new DialogueNode(
                    "[tenso] En el rincón, de pie, mirando la pared. Desde ayer no me contesta.",
                    "[tenso] Cuando golpeo, gira un poco la cabeza.");
                DoorChoices(r);
                return r;
            });
            n.Choice("Voy a romper la puerta", () => new DialogueNode("[tenso] Hazlo rápido. Y cuando entres, no le hables."));
            n.Choice("No puedo hacer nada", () => new DialogueNode(
                "[tenso] Entonces dile a mi hermana que no venga a escuchar. Está junto al pozo, con un pañuelo verde.",
                "[tenso] Dile que me dormí."));
        }

        static DialogueNode Weaver()
        {
            if (!FatherDead) return new DialogueNode("[tenso] ¡Detrás de ti!");
            if (Has(TejedoraViva)) return new DialogueNode("[neutral] Déjame un rato con él. Cuando haya luz voy a la plaza.");
            var n = new DialogueNode(
                "[tenso] ¿Ya está? No me lo digas. Lo oí caer.",
                "[neutral] Dos noches parado en ese rincón, y no me tocó. No sé si se acordaba de mí o si ya no me veía.",
                "[amable] Toma. Iba a ser una camisa para él. La corté en vendas.");
            n.onEnter = () =>
            {
                ChapterState.Set(TejedoraViva);
                Give(VendaItem, 3);
                Journal.Write("tejedora", "La tejedora",
                    "Saqué a la tejedora de la casa tapiada. Estaba sana: lo violeta de la mano era tinte. Su padre no. Me dio tres vendas, cortadas de una camisa que tejía para él.");
            };
            n.Choice("Tu hermana está junto al pozo", () => new DialogueNode(
                "[amable] ¿Vino? ¿Vino a escuchar?",
                "[neutral] Voy cuando haya luz. No quiero que nadie me vea salir de aquí de noche."));
            n.Choice("Lo siento por tu padre", () => new DialogueNode("[neutral] Mi padre murió antes de que clavaran la puerta. Lo que había aquí era otra cosa."));
            return n;
        }

        /// <summary>In the square, by her sister (CenizalVillagers).</summary>
        public static DialogueNode WeaverOutside()
        {
            return new DialogueNode(
                "[amable] Todavía me despierto golpeando la pared.",
                "[neutral] Mi hermana dice que ya se me va a pasar. Ella tampoco duerme.");
        }

        // ------------------------------------------------------------------------------------------ the summary

        public static void SummaryLines(List<string> lines)
        {
            int jump = ChapterState.Jump;
            if (Has(CampesinoCurado)) lines.Add("El campesino sigue vivo, mirando la puerta de la ciudad.");
            else if (CampesinoLost) lines.Add(WorldState.Killed.Contains("Tomado " + CampesinoMarker) ? "El campesino volvió a su campo como Tomado y lo mataste." : "El campesino volvió a su campo como Tomado.");
            else if (jump == 1) lines.Add("El campesino de Cenizal tose, y nadie dice nada.");

            if (Has(TejedoraViva)) lines.Add("La tejedora salió viva de la casa tapiada.");
            else if (Has(TapiadaTarde)) lines.Add("Llegaste tarde a la casa del telar.");
            else if (Has(TapiadaAbierta)) lines.Add("Abriste la casa del telar y no te quedaste.");
            else if (jump >= 2 && !Has(TapiadaSinPuerta)) lines.Add("En una casa tapiada de Cenizal dejaron de golpear.");

            lines.Add(Has(DryWell.Dedal) ? "Llevas el dedal del hombre del pozo." : "Alguien golpeaba un balde en el pozo del cruce.");
        }

        // ------------------------------------------------------------------------------------------ helpers

        static bool Has(string f) { return ChapterState.Has(f); }

        static float Flat(Vector3 d) { d.y = 0f; return d.magnitude; }

        internal static Inventory Bag()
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
            ItemDef used;
            return inv != null && inv.TakeOne(i => i != null && i.Id == id, out used);
        }

        static void Give(string id, int n)
        {
            var inv = Bag();
            var it = Merchants.Item(id);
            if (inv == null || it == null) return;
            int left = inv.Add(it, n);
            if (left > 0) HeroGrowth.Say("No te cabe todo en el morral.");
        }

        internal static void Sound(string key, Vector3 at, float volume)
        {
            var am = AudioManager.Instance;
            if (am != null) am.Play(key, at, volume, AudioChannel.Efectos, 0.05f, 0.1f);
        }

        static MapMarker Marker(string id)
        {
            var f = MapGrid.File;
            if (f == null || f.markers == null) return null;
            foreach (var m in f.markers) if (m != null && m.id == id) return m;
            return null;
        }
    }

    /// <summary>
    /// The dry well of the crossing (marker k78). Before the first jump, at night, somebody knocks a bucket against
    /// the stone at the bottom. He went down there by himself so as not to go home once the Bruma takes him, and he
    /// asks for one thing: that his thimble gets to his wife, Inés, who sews leather for the guard in the city (it
    /// pays off in chapter two). By day the rope is taut and nobody answers; after the first jump it hangs loose.
    /// </summary>
    public sealed class DryWell : MonoBehaviour
    {
        public const string Oido = "pozo_oido", Dedal = "pozo_dedal", DedalItem = "dedal_ines";

        public float radius = 2.4f;

        TalkableNpc _voice;
        float _knockIn = 2f, _cooldown;

        void Awake()
        {
            var go = new GameObject("Voz del pozo");
            go.SetActive(false);
            go.transform.SetParent(transform, false);
            _voice = go.AddComponent<TalkableNpc>();
            _voice.displayName = "Voz del pozo";
            _voice.portraitId = "pozo";                 // looking down the shaft (tools/blender/retratos_voces.py)
            _voice.interactRadius = radius;
            _voice.script = Talk;
        }

        void Update()
        {
            var hero = DioramaHeroCache.Hero;
            if (hero == null) return;
            Vector3 d = transform.position - hero.position;
            d.y = 0f;
            float dist = d.magnitude;
            bool there = ChapterState.Started && ChapterState.Jump == 0 && SkyClock.IsNight;

            if (_voice.gameObject.activeSelf != there) _voice.gameObject.SetActive(there);
            if (there)
            {
                if (dist > 34f) return;
                _knockIn -= Time.deltaTime;
                if (_knockIn > 0f) return;
                _knockIn = Random.Range(7f, 12f);
                Missables.Sound("sfx_balde", transform.position + Vector3.up * 0.3f, 1f);
                return;
            }

            if (dist > radius || MapLoot.HasTarget || !HouseComforts.HeroFree(hero)) return;
            MapLoot.SetPrompt("[Interactuar] Asomarse al pozo");
            if (Time.unscaledTime < _cooldown || !DioramaInput.InteractPressed()) return;
            _cooldown = Time.unscaledTime + 1f;
            Look();
        }

        void Look()
        {
            if (ChapterState.Jump == 0)
            {
                MapWorld.Banner("Está seco. La soga del balde está tirante, como si algo pesara abajo.", 4f);
                return;
            }
            if (!ChapterState.Has(Oido)) { MapWorld.Banner("Un pozo seco. La soga cuelga floja.", 4f); return; }
            HeroGrowth.Say("La soga cuelga floja. Ya nadie golpea.");       // its own line: the notebook writes one too
            Journal.Write("pozo_callado", "El pozo",
                "Volví al pozo del cruce. La soga colgaba floja y nadie golpeaba el balde. Dijo que mientras golpeara todavía era él.");
        }

        // ------------------------------------------------------------------------------------------ the voice (usted)

        static DialogueNode Talk()
        {
            if (ChapterState.Has(Dedal))
                return new DialogueNode(
                    "[neutral] Siga camino. Yo voy a golpear un rato más, para no dormirme.",
                    "[tenso] Mientras golpee, todavía soy yo.");
            var n = ChapterState.Has(Oido)
                ? new DialogueNode("[neutral] ¿Volvió? No se asome tanto. No quiero que me vea.")
                : new DialogueNode(
                    "[tenso] ¿Quién anda arriba? No, no baje. Por favor, no baje.",
                    "[neutral] Me metí yo solo, hace tres noches. Cuando empecé a oírla busqué un lugar de donde no se pudiera salir.");
            n.onEnter = () =>
            {
                ChapterState.Set(Oido);
                Journal.Write("pozo_voz", "La voz del pozo",
                    "En el fondo del pozo del cruce hay un hombre. Bajó solo, para que la Bruma lo tome donde no pueda hacerle daño a nadie. Golpea el balde contra la piedra para no dormirse.");
            };
            Choices(n, true);
            return n;
        }

        static void Choices(DialogueNode n, bool askOut)
        {
            if (askOut)
                n.Choice("Puedo sacarlo con la soga", () =>
                {
                    var r = new DialogueNode(
                        "[tenso] Llevo dos días pegándole a la piedra con esta mano y no me duele. ¿Entiende? Ya no me duele.",
                        "[tenso] Si subo, voy a ir derecho a mi casa. Y en mi casa hay gente.");
                    Choices(r, false);
                    return r;
                });
            n.Choice("¿Necesita algo?", () =>
            {
                var r = new DialogueNode(
                    "[neutral] Que le lleven una cosa a mi mujer. Inés. Cose cuero para la guardia, en la ciudad.",
                    "[neutral] La até a la soga, en el balde. Tire usted, que yo ya no tengo fuerza.");
                r.Choice("Tirar de la soga", Thimble, TakeThimble, HasRoom, "no te cabe en el morral");
                r.Choice("Ahora no", () => new DialogueNode("[neutral] Bueno. Si se decide, que sea de noche. De día no sé si voy a contestarle."));
                return r;
            });
            n.Choice("Tengo que irme", () => new DialogueNode("[neutral] Váyase, sí. Si oye que dejo de golpear, no vuelva."));
        }

        static bool HasRoom()
        {
            var inv = Missables.Bag();
            var it = Merchants.Item(DedalItem);
            return inv != null && it != null && inv.Room(it) > 0;
        }

        static void TakeThimble()
        {
            var inv = Missables.Bag();
            var it = Merchants.Item(DedalItem);
            if (inv == null || it == null || inv.Add(it, 1) > 0) return;
            ChapterState.Set(Dedal);
            var hero = DioramaHeroCache.Hero;
            if (hero != null) Missables.Sound("sfx_soga", hero.position + Vector3.up, 0.9f);
            Journal.Write("pozo_dedal", "El dedal",
                "El hombre del pozo ató un dedal de plata al balde. Es de su mujer, Inés, que cose cuero para la guardia en la ciudad. Me pidió que le diga que lo agarró en el camino y que fue rápido.");
        }

        static DialogueNode Thimble()
        {
            return new DialogueNode(
                "[amable] Es su dedal. Lo llevaba encima para acordarme de volver.",
                "[tenso] Dígale que me agarró en el camino. Que fue rápido. Del pozo no le diga nada.");
        }
    }
}
