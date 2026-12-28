using System.Collections.Generic;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// The dreams of the refuges (claude/perdibles-cap1.md, "Un sueño por refugio", Francis 2026-12-28). The first
    /// night the hero sleeps in each refuge he dreams what happened there: three lines on the black screen, over a
    /// slow mist (TimeJump), and a note in the notebook with something of the place he can go and look at. Every
    /// extra night costs (the world moves on), so hardly anyone sees the nine in one game.
    /// The dreams are written here, one per refuge, found by the name of its marker. The lines on screen fit in one
    /// row each (some 60 letters).
    /// </summary>
    public static class RefugeDreams
    {
        public sealed class Dream
        {
            /// <summary>Part of the refuge's name, in lower case.</summary>
            public string place;
            public string title;
            public string[] lines;
            public string note;
            public string Id { get { return "sueno_" + place.Replace(' ', '_'); } }
        }

        public static readonly Dream[] All =
        {
            new Dream
            {
                place = "posada", title = "Un sueño en la posada",
                lines = new[]
                {
                    "La posada está llena y nadie habla.",
                    "Todos miran la escalera. Arriba, algo arrastra los pies.",
                    "El posadero sirve otra ronda y no levanta la vista.",
                },
                note = "Soñé con la posada llena. Nadie hablaba: miraban la escalera, porque arriba algo arrastraba los pies. Hoy el piso de arriba está en el suelo. Alguien lo echó abajo a propósito.",
            },
            new Dream
            {
                place = "molino", title = "Un sueño en el molino",
                lines = new[]
                {
                    "El molino muele, pero en la tolva no hay grano.",
                    "La harina sale gris. Los hijos del molinero juegan en ella.",
                    "Dejan huellas descalzas hasta el río. No hay huellas de vuelta.",
                },
                note = "Soñé que el molino molía solo y la harina salía gris. Los hijos del molinero jugaban en ella y se iban descalzos hacia el río. Todavía queda harina en el piso. La rueda sigue girando.",
            },
            new Dream
            {
                place = "cazador", title = "Un sueño en la cabaña del cazador",
                lines = new[]
                {
                    "El cazador afila y cuenta en voz baja: pagan por cabeza.",
                    "Sale sin cerrar la puerta. Piensa volver antes de la cena.",
                    "El fuego lo espera. Después deja de esperarlo.",
                },
                note = "Soñé con el dueño de la cabaña. Seguía un rastro más ancho que un buey, hacia la marisma del noroeste, y dejó la puerta abierta porque pensaba volver enseguida. Nadie la cerró desde entonces.",
            },
            new Dream
            {
                place = "puente", title = "Un sueño junto al puente",
                lines = new[]
                {
                    "Seis alrededor del fuego. El pan pasa de mano en mano.",
                    "Del otro lado del río, alguien cuenta las sombras.",
                    "Cuando el pan da la vuelta, no hay quien lo agarre.",
                },
                note = "Soñé con seis viajeros que compartían el pan en este campamento. Los del puente los contaron por la luz del fuego. De noche, desde el río, este fuego se ve de lejos.",
            },
            new Dream
            {
                place = "capilla", title = "Un sueño en la capilla",
                lines = new[]
                {
                    "El cura cava una fosa por día.",
                    "Cuando ya no queda nadie a quien enterrar, cava una más.",
                    "Deja el farol encendido, para que lo encuentren.",
                },
                note = "Soñé con el cura de la capilla del río. Enterró a todos los que le llevaron y después cavó una fosa más. Afuera, en el cementerio, hay una abierta, y el farol del portón sigue encendido.",
            },
            new Dream
            {
                place = "soto", title = "Un sueño en el Soto",
                lines = new[]
                {
                    "Cierran la puerta por dentro y clavan las ventanas.",
                    "Alguien tose. Todos miran para otro lado.",
                    "El que prendió fuego al techo era el único sano.",
                },
                note = "Soñé con una familia encerrada en la cabaña del Soto. Uno tosía y nadie lo dijo. Las ventanas están clavadas desde adentro, y el techo no se quemó por accidente.",
            },
            new Dream
            {
                place = "campo quemado", title = "Un sueño en el campo quemado",
                lines = new[]
                {
                    "El trigo arde de pie, sin hacer ruido.",
                    "Un hombre con el cinto de soga camina entre las hileras.",
                    "Tose. Esconde la mano en la manga para que no la veas.",
                },
                note = "Soñé con un campesino que caminaba entre el trigo quemado. Tosía, y cuando me vio escondió la mano en la manga. Llevaba un cinto de soga. La gente de estos campos vive ahora en Cenizal.",
            },
            new Dream
            {
                place = "marisme", title = "Un sueño en la marisma",
                lines = new[]
                {
                    "El marismeño deja una corona de latón en el agua.",
                    "Cada luna, una corona. Cada luna, un vecino menos.",
                    "La última noche, el agua se la devuelve.",
                },
                note = "Soñé con el marismeño, que cada luna le llevaba una corona de latón a algo que vive en la marisma. La última noche se la devolvieron. En un palo, junto al porche, clavó el cráneo de un sapo.",
            },
            new Dream
            {
                place = "curandera", title = "Un sueño en la choza",
                lines = new[]
                {
                    "Golpean la puerta de la choza toda la noche.",
                    "Ella cuenta los frascos. No alcanzan para todos.",
                    "Cuando por fin abre, afuera no queda nadie.",
                },
                note = "Soñé con la choza, hace años. Golpeaban la puerta y la curandera contaba los frascos: no alcanzaban. Cuando abrió ya no había nadie. No le pregunté. Me miró como si supiera lo que soñé.",
            },
        };

        /// <summary>The dream of this refuge if he has not had it yet, or null.</summary>
        public static Dream For(string refuge)
        {
            if (string.IsNullOrEmpty(refuge)) return null;
            string n = refuge.ToLowerInvariant();
            foreach (var d in All)
                if (n.Contains(d.place)) return Journal.Knows(d.Id) ? null : d;
            return null;
        }

        /// <summary>Writes it down (behind the black screen, before what he learned settles: it counts for this night).</summary>
        public static void Remember(Dream d)
        {
            if (d == null || Journal.Knows(d.Id)) return;
            Journal.Write(d.Id, d.title, d.note, false);
            HeroGrowth.Gain(HeroGrowth.Discovery, true);
        }

        /// <summary>How many he has had.</summary>
        public static int Count
        {
            get
            {
                int n = 0;
                foreach (var d in All) if (Journal.Knows(d.Id)) n++;
                return n;
            }
        }
    }
}
