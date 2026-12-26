using BrumaPx.Characters;
using BrumaPx.Dialogue;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// The few worried people left in Cenizal (claude/edificios.md, "Aldeanos de Cenizal", Francis 2026-12-25).
    /// Cenizal is the outer quarter of the city, and the city to the north-east has shut its gates: they wait by the
    /// well and keep looking that way. By day they stand around the square (facing the city when nobody talks to
    /// them); at night they lock themselves in and the square is empty. What they say follows the chapter: the
    /// closed gates at first, people taken by the cough after the first jump, the boarded-up houses and the smoke
    /// after the second. With the guard's ash cross on the cloak nobody talks to the hero.
    /// Like the coachman in Cenizal, they hang from the map, not from a chunk: spawned when the hero comes within
    /// 60 m of the square and taken away past 90 m. Night and day only change while the hero is not watching.
    /// </summary>
    public static class CenizalVillagers
    {
        sealed class Villager
        {
            public string id, name, sprite, portrait;
            public Vector3 at;
            public float yaw;
            public System.Func<DialogueNode> talk;
            public GameObject go;
            public bool seen;          // spawned at least once since the map loaded
        }

        static readonly Vector3 Plaza = new Vector3(236.7f, 0f, 131.1f);        // marker k3

        static Villager[] _people;
        static MapWorld _world;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _people = null; _world = null; }

        static Villager[] People
        {
            get
            {
                if (_people != null) return _people;
                _people = new[]
                {
                    // by the well, looking up the road to the city gate
                    new Villager { id = "aldeana", name = "Aldeana", sprite = "Aldeana", portrait = "aldeana",
                                   at = new Vector3(241.9f, 0f, 130.2f), yaw = 45f, talk = Aldeana },
                    // the old smith, by the door of the house across the square
                    new Villager { id = "herrero", name = "Viejo herrero", sprite = "Herrero", portrait = "herrero",
                                   at = new Vector3(246.9f, 0f, 133.9f), yaw = 30f, talk = Herrero },
                    // a farmhand from the burnt fields, where the road leaves the square for the gate
                    new Villager { id = "campesino", name = "Campesino", sprite = "Campesino", portrait = "campesino",
                                   at = new Vector3(245.7f, 0f, 145.8f), yaw = 60f, talk = Campesino },
                };
                return _people;
            }
        }


        /// <summary>NpcFate.Tick calls this twice a second with the hero's position.</summary>
        public static void Tick(Vector3 hero)
        {
            var world = MapWorld.Current;
            if (world == null) return;
            if (world != _world) { _world = world; _people = null; }     // a new map scene: start from scratch
            float dPlaza = Flat(Plaza - hero);
            bool night = SkyClock.IsNight;
            foreach (var v in People)
            {
                float d = Flat(v.at - hero);
                if (v.go != null && (dPlaza > 90f || (night && d > 24f)))
                {
                    Object.Destroy(v.go);
                    v.go = null;
                    continue;
                }
                // a new day: they come out again, but only where the hero is not looking
                if (v.go == null && dPlaza < 60f && !night && (d > 24f || !v.seen)) Spawn(world, v);
            }
        }

        static void Spawn(MapWorld world, Villager v)
        {
            var m = new MapMarker { id = "aldeano_" + v.id, type = "npc", label = v.name, note = "...", x = v.at.x, z = v.at.z };
            v.go = world.SpawnNpcAt(m, v.at, v.yaw);
            if (v.go == null) return;
            v.seen = true;
            v.go.name = "NPC " + v.name + " (Cenizal)";
            ActorSpriteDriver.Attach(v.go, v.sprite, ActorSpriteDriver.Mode.Npc);
            var t = v.go.GetComponent<TalkableNpc>();
            if (t == null) return;
            t.displayName = v.name;
            t.portraitId = v.portrait;
            t.script = v.talk;
        }

        static float Flat(Vector3 d) { d.y = 0f; return d.magnitude; }

        static bool Marked { get { return ChapterState.Has(Stage4.Marcado); } }

        // ------------------------------------------------------------------------------------------ what they say

        static DialogueNode Aldeana()
        {
            if (Marked) return new DialogueNode("[tenso] ¡Esa cruz en la capa! Aléjate, por favor... tengo hijos.");
            if (ChapterState.Jump >= 2)
                return new DialogueNode(
                    "[tenso] Tapiaron tres casas. Adentro había gente, ¿sabes? Gente que conocíamos.",
                    "[tenso] Si la ciudad no abre pronto, no va a quedar nadie a quien abrirle.");
            if (ChapterState.Jump >= 1)
                return new DialogueNode(
                    "[tenso] Anoche se llevaron a uno más. Tosía... y a la mañana su casa estaba vacía.",
                    "[neutral] Si toses, no lo digas en voz alta. Aquí ya nadie pregunta.");
            var n = new DialogueNode(
                "[tenso] ¿Vienes por el camino del oeste? ¿Viste a alguien más?",
                "[tenso] La ciudad cerró las puertas hace tres días. Dicen que es por unos días, pero del otro lado nadie contesta.");
            AldeanaChoices(n);
            return n;
        }

        static void AldeanaChoices(DialogueNode n)
        {
            n.Choice("¿Por qué cerraron?", () =>
            {
                var r = new DialogueNode("[neutral] Por la Bruma. Los de adentro le tienen miedo a los de afuera. Y nosotros somos los de afuera.");
                AldeanaChoices(r);
                return r;
            });
            n.Choice("¿Hay forma de entrar?", () =>
            {
                var r = new DialogueNode("[neutral] Por la puerta grande, al noreste, siguiendo el camino. Pero no le abren a nadie.");
                AldeanaChoices(r);
                return r;
            });
            n.Choice("Tengo que seguir", () => new DialogueNode("[neutral] Cuídate. Y no tomes agua del pantano."));
        }

        static DialogueNode Herrero()
        {
            if (Marked) return new DialogueNode("[tenso] No me hagas mirarte, marcado. Sigue tu camino.");
            if (ChapterState.Jump >= 2)
                return WithHide(new DialogueNode(
                    "[tenso] Huele a humo desde el amanecer. Están quemando cosas del otro lado de la muralla.",
                    "[tenso] Si la ciudad quema lo suyo, ¿qué va a hacer con nosotros?"));
            if (ChapterState.Jump >= 1)
                return WithHide(new DialogueNode(
                    "[tenso] Ya no se oyen martillos en ningún lado. Ni el mío.",
                    "[neutral] Lávate las heridas en el pozo. Es lo único limpio que nos queda."));
            var n = new DialogueNode(
                "[neutral] Cuarenta años herrando caballos para la ciudad, y ahora me cierran la puerta en la cara.",
                "[neutral] Si tienes que pelear, que no sea en la plaza. Ya tenemos bastante.");
            HerreroChoices(n);
            return n;
        }

        // The hide of the Rey Sapo (Francis 2026-12-25): he will not touch it. Someone with more craft, in the city,
        // could: it waits for chapter 2.
        static DialogueNode WithHide(DialogueNode n)
        {
            if (!Stage5.HasHide) return n;
            HideChoice(n);
            n.Choice("Nada, gracias", () => new DialogueNode("[neutral] Ve con cuidado."));
            return n;
        }

        static void HideChoice(DialogueNode n)
        {
            if (Journal.Knows("cuero_herrero"))
            {
                n.Choice("Sobre el cuero del sapo...", () => new DialogueNode(
                    "[neutral] Ya te dije: guárdalo. En la ciudad hay manos mejores que las mías para eso."));
                return;
            }
            n.Choice("¿Puedes trabajar este cuero?", () =>
            {
                var r = new DialogueNode(
                    "[tenso] ¿Y esto? No me digas de dónde salió. Huele a pantano y a muerto.",
                    "[neutral] Cuarenta años herrando caballos. Si le meto el cuchillo a un cuero así, te lo arruino.",
                    "[amable] En la ciudad hay gente con más oficio, de los que visten a la guardia. Alguien así le sacaría una armadura. Guárdalo.");
                r.onEnter = () => Journal.Write("cuero_herrero", "El cuero",
                    "El viejo herrero no quiso tocar el cuero del Rey Sapo: dice que lo arruinaría. En la ciudad hay gente con más oficio que podría sacarle una armadura. Lo guardo.");
                return r;
            });
        }

        static void HerreroChoices(DialogueNode n)
        {
            if (Stage5.HasHide) HideChoice(n);
            n.Choice("¿Qué sabes de la Bruma?", () =>
            {
                var r = new DialogueNode(
                    "[tenso] Que entra por las heridas. Si te cortas, véndate enseguida.",
                    "[neutral] El agua del pozo está limpia: lávate la herida ahí antes de vendarla.");
                HerreroChoices(r);
                return r;
            });
            n.Choice("¿Conoces al médico del río?", () =>
            {
                var r = new DialogueNode(
                    "[neutral] El de la máscara de pájaro. A veces viene a la plaza, mira a los que tosen y anota.",
                    "[tenso] No sé qué anota. Nunca le vi curar a nadie aquí.");
                HerreroChoices(r);
                return r;
            });
            n.Choice("Nada, gracias", () => new DialogueNode("[neutral] Ve con cuidado."));
        }

        static DialogueNode Campesino()
        {
            if (Marked) return new DialogueNode("[tenso] No, no, no. No te acerques con esa cruz.");
            if (ChapterState.Jump >= 2)
                return new DialogueNode(
                    "[tenso] Ayer intenté trepar la muralla por el lado del río. Me tiraron piedras desde arriba.",
                    "[tenso] Son de los nuestros, ¿sabes? Primos, vecinos. Y nos tiran piedras.");
            if (ChapterState.Jump >= 1)
                return new DialogueNode(
                    "[tenso] Hoy vi gente en la muralla. Miraban para acá, nada más. Ni una palabra.");
            var n = new DialogueNode(
                "[tenso] Vengo de los campos del sur. La Bruma se tragó el trigo en una noche.",
                "[tenso] Todos los días vengo a mirar la puerta de la ciudad. Por si abren.");
            n.Choice("¿Cómo llego a la ciudad?", () => new DialogueNode(
                "[neutral] El camino sale de la plaza hacia el noreste. Al final está la puerta grande.",
                "[neutral] No te van a abrir. Pero si te abren... acuérdate de nosotros."));
            n.Choice("Nada", () => new DialogueNode("[neutral] Si encuentras comida, no la dejes por ahí. Hay gente con hambre."));
            return n;
        }
    }

    /// <summary>The day clock, found once (the villagers and the coachman ask the hour twice a second).</summary>
    public static class SkyClock
    {
        static BrumaPx.Atmosphere.DayNightWeather _sky;

        public static float Hour
        {
            get
            {
                if (_sky == null) _sky = Object.FindFirstObjectByType<BrumaPx.Atmosphere.DayNightWeather>();
                return _sky != null ? _sky.timeOfDay : 12f;
            }
        }

        /// <summary>From 20:30 to 6:00 people stay indoors.</summary>
        public static bool IsNight { get { float h = Hour; return h >= 20.5f || h < 6f; } }
    }
}
