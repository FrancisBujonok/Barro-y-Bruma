using System;
using BrumaPx.Data;
using BrumaPx.Dialogue;
using BrumaPx.Player;

namespace BrumaPx.World
{
    /// <summary>
    /// The answers of chapter one that come from who the hero is (claude/simbolos-y-eleccion.md, 2026-12-28): one for
    /// each background and one for each stat, all here so the words are easy to find and correct.
    /// - Own: only that background sees it.
    /// - Check: everyone sees it, dim while the stat is not enough.
    /// Each is said once and goes back to the other answers of the talk (back adds them). They tell something or save
    /// a step; none closes a way that the others have.
    /// </summary>
    public static class OwnLines
    {
        static DialogueNode Reply(Action<DialogueNode> back, params string[] lines)
        {
            var r = new DialogueNode(lines);
            if (back != null) back(r);
            return r;
        }

        // ------------------------------------------------------------------------------------------ the backgrounds

        /// <summary>The coachman by the signpost: his coat and the band of his hat are mourning.</summary>
        public static void Cochero(DialogueNode n, Action<DialogueNode> back)
        {
            n.Own("sepulturero", "Va de luto. ¿A quién enterró?", () => Reply(back,
                "[tenso] A mi mujer. Hace un mes. Nadie quiso llevarla, así que la llevé yo, en este mismo carruaje.",
                "[neutral] Usted mira la tierra cuando habla. Los que cavan siempre miran la tierra."),
                null, "dicho_cochero_luto");
        }

        /// <summary>The guard at the door of Cenizal: the thief, the deserter, and whoever can talk his way in.</summary>
        public static void Guardia(DialogueNode n, Action<DialogueNode> back)
        {
            n.Own("ratero", "¿Los bolsillos también?", () => Reply(back,
                "[tenso] ¿Por qué? ¿Tendría que revisarlos?",
                "[neutral] ...Los brazos, nada más. No me haga arrepentirme."),
                null, "dicho_guardia_bolsillos");
            n.Own("desertor", "Conozco esa lanza. ¿Qué compañía?", () => Reply(back,
                "[tenso] La misma que usted, por las botas. No me diga su nombre y yo no tengo que acordarme.",
                "[neutral] Los brazos, igual. Eso no se lo perdono ni a los míos."),
                null, "dicho_guardia_botas");
            n.Check(HeroStat.Labia, 4, "El médico me espera. ¿Lo hacemos esperar?", () => new DialogueNode(
                "[tenso] ¿El médico? A mí nadie me avisó nada.",
                "[neutral] Pase, pase. Pero si pregunta, yo le revisé los brazos."),
                () =>
                {
                    ChapterState.Set(Stage4.GuardiaOk);
                    Journal.Write("guardia", "El guardia",
                        "Le dije al guardia de Cenizal que el médico me esperaba. Me dejó pasar sin mirarme los brazos. Le tiene más miedo al médico que a la Bruma.");
                });
        }

        /// <summary>The herbalist came all this way to buy from the healer.</summary>
        public static void Curandera(DialogueNode n, Action<DialogueNode> back)
        {
            n.Own("herborista", "Vine por tus raíces", () => Reply(back,
                "[amable] ¿Desde tan lejos, por raíces? Entonces sabes lo que compras.",
                "[neutral] Las buenas crecen en la turbera, y ahí ya no entro. Toma estas hierbas: entre gente del oficio no se cobra."),
                () => Give(Merchants.HerbId, 2), "dicho_curandera_raices");
        }

        /// <summary>The barber surgeon knows the trade of the plague doctor, and whoever knows remedies, his bottles.</summary>
        public static void Medico(DialogueNode n, Action<DialogueNode> back)
        {
            n.Own("barbero", "Reconozco ese olor. Trabajé con uno como usted", () => Reply(back,
                "[tenso] ¿Con uno como yo? Quedamos pocos. ¿Cómo se llamaba?",
                "[neutral] No, no me diga. Si usted se fue, tuvo sus motivos. Todos los aprendices creen que hay otra manera."),
                null, "dicho_medico_aprendiz");
            n.Check(HeroStat.Saber, 4, "Eso es vinagre con sauce, nada más", () => Reply(back,
                "[neutral] Sabe mirar un frasco. No es común por aquí.",
                "[tenso] El sauce baja la fiebre y el vinagre tapa el olor. La gente no me compra una cura: me compra una noche tranquila. ¿Se la va a quitar?"),
                null, "dicho_medico_vinagre");
        }

        /// <summary>The herbalist can tell what is in the doctor's flask before giving it to the woodcutter.</summary>
        public static void Lenador(DialogueNode n, Action<DialogueNode> back, bool hasFlask)
        {
            if (!hasFlask) return;
            n.Own("herborista", "Oler el frasco antes de dárselo", () => Reply(back,
                "[tenso] ¿Qué tiene? Te cambió la cara.",
                "[tenso] Es de él, ¿no? Huele a lo que me da de noche. No me lo des."),
                () => Journal.Write("frasco_olido", "El olor del frasco",
                    "Olí el frasco del médico antes de dárselo al leñador. Ahí adentro no hay ninguna planta que yo conozca. Es Bruma, endulzada."),
                "dicho_lenador_olor");
        }

        /// <summary>The villager by the well, before the first jump: what she tells the penitent happened in his own village.</summary>
        public static void Aldeana(DialogueNode n, Action<DialogueNode> back)
        {
            n.Own("penitente", "Vengo a rezar por los que quedan", () => Reply(back,
                "[tenso] En un pueblo de más allá también rezaron. Alguien tocó la campana, fueron todos juntos, y a la semana no quedaba nadie.",
                "[neutral] Reza si quieres. Pero solo, y en voz baja."),
                null, "dicho_aldeana_campana");
        }

        /// <summary>The old smith: what sells in a place like this, and a hand with something heavy.</summary>
        public static void Herrero(DialogueNode n, Action<DialogueNode> back)
        {
            n.Own("buhonero", "¿Qué falta en la plaza? Vendo de todo", () => Reply(back,
                "[neutral] Clavos. Todo el mundo me pide clavos.",
                "[tenso] No preguntes para qué. Yo tampoco pregunté."),
                null, "dicho_herrero_clavos");
            n.Check(HeroStat.Fuerza, 4, "¿Necesitas mover algo pesado?", () => Reply(back,
                "[neutral] El yunque. Quedó atravesado en la puerta y yo ya no puedo. ...Así. Despacio.",
                "[amable] Ni con dos mulas. Toma, es lo que me quedó del último herrado."),
                () => Purse.Add(8), "dicho_herrero_yunque");
        }

        /// <summary>The boy of the tower: the hunter asks for tracks, the nimble one how to get past.</summary>
        public static void Superviviente(DialogueNode n, Action<DialogueNode> back)
        {
            n.Own("cazador", "¿Qué huellas dejó?", () => Reply(back,
                "[tenso] Ninguna. Miré, y no había ninguna. Mientras susurra no pisa el suelo.",
                "[neutral] Si cazas, no lo busques abajo. Busca dónde se calla el bosque."),
                null, "dicho_muchacho_huellas");
            n.Check(HeroStat.Agilidad, 4, "Puedo pasar sin que me oiga", () => Reply(back,
                "[neutral] Entonces pasa despacio y pegado al camino. A mí me oyó correr.",
                "[tenso] Cuando los susurros paran, es que ya saltó. Ahí hazte a un lado."),
                null, "dicho_muchacho_paso");
        }

        // ------------------------------------------------------------------------------------------ the stats that are left

        /// <summary>The villager after the first jump: her father is already ill (Missables, the boarded house).</summary>
        public static void AldeanaPadre(DialogueNode n)
        {
            n.Check(HeroStat.Percepcion, 4, "Miras mucho las casas del este", () => new DialogueNode(
                "[tenso] Mi hermana. No salió en todo el día. Se quedó con nuestro padre.",
                "[tenso] Él tose un poco. Es el frío. Seguro que es el frío."),
                null, "dicho_aldeana_padre");
        }

        /// <summary>The farmhand when he hides his cough: someone who is not afraid of touching him gets the truth.</summary>
        public static void Campesino(DialogueNode n, Action<DialogueNode> back)
        {
            n.Check(HeroStat.Vigor, 4, "Darle la mano", () =>
            {
                var r = Reply(back,
                    "[tenso] No, no me toques... Está fría, ¿no? Empezó ayer.",
                    "[neutral] Nadie me daba la mano desde que cerraron las puertas. No se lo digas a nadie, por favor.");
                r.onEnter = Missables.TellSecret;
                return r;
            }, null, "dicho_campesino_mano");
        }

        static void Give(string item, int count)
        {
            var hero = DioramaHeroCache.Hero;
            var inv = hero != null ? hero.GetComponent<Inventory>() : null;
            var def = Merchants.Item(item);
            if (inv != null && def != null) inv.Add(def, count);
        }
    }
}
