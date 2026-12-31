using BrumaPx.Combat;
using BrumaPx.Dialogue;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// What makes a refuge a place to rest: standing inside it, interact opens a small panel (Francis 2026-12-25,
    /// claude/capitulo-1-logica.md "Dormir libre"):
    /// - "Descansar": health and stamina back, the game saved and the spot becomes the place where the hero comes
    ///   back if he falls. No time goes by. Once the clock of the next event has run out he is too tired for that:
    ///   he can only sleep.
    /// - "Dormir": the same, and the night goes by (TimeJump): what he learned settles (HeroGrowth) and the events of
    ///   the world get closer. As often as he likes, once he has been awake for a while.
    /// The Bruma never reaches a refuge (HeroBody already treats it as clean air), so it is safe from it.
    /// </summary>
    [RequireComponent(typeof(Refuge))]
    public sealed class RefugeRest : MonoBehaviour
    {
        /// <summary>The hero rested at a refuge (sound listens).</summary>
        public static event System.Action<Vector3> Rested;

        Refuge _refuge;
        float _cooldown;

        void Awake() { _refuge = GetComponent<Refuge>(); }

        void Update()
        {
            var hero = DioramaHeroCache.Hero;
            if (hero == null || _refuge == null || TimeJump.Running || HeroTask.Busy) return;
            if (Refuge.At(hero.position) != _refuge) return;
            // furniture to search right next to the hero (inside the healer's hut) comes first
            if (Searchable.HasTarget) return;

            var health = hero.GetComponent<Health>();
            if (health == null || health.IsDead) return;
            var dh = hero.GetComponent<DioramaHero>();
            var box = dh != null ? dh.dialogue : null;
            if (box != null && box.IsOpen) return;

            MapLoot.SetPrompt("[Interactuar] Descansar o dormir en " + _refuge.DisplayName);
            if (Time.unscaledTime < _cooldown || !DioramaInput.InteractPressed()) return;
            if (box == null) { RestHere(hero, health); return; }        // no box in the scene: a plain rest
            if (box.ClosedFrame == Time.frameCount) return;             // the key that closed it
            _cooldown = Time.unscaledTime + 0.4f;
            Ask(box, hero, health);
        }

        void Ask(DialogueBox box, Transform hero, Health health)
        {
            var sky = FindFirstObjectByType<BrumaPx.Atmosphere.DayNightWeather>();
            float hour = sky != null ? sky.timeOfDay : 12f;
            bool tired = ChapterState.CanSleep, worn = ChapterState.ClockDue;
            int levels = HeroGrowth.Pending;

            var says = new System.Collections.Generic.List<string>();
            if (tired && ChapterState.EventTonight(hour)) says.Add("La noche está pesada. Algo va a cambiar.");
            if (levels > 0) says.Add(levels == 1 ? "Dormir asienta un nivel." : "Dormir asienta un nivel. Los demás esperan otra noche.");
            if (says.Count == 0) says.Add("Aquí la Bruma no entra.");

            var n = new DialogueNode();
            n.Choice("Descansar: cura y guarda la partida", null, () => RestHere(hero, health), () => !worn, "se te cierran los ojos");
            n.Choice(ChapterState.WakesAtSeven(hour) ? "Dormir hasta la mañana" : "Dormir unas horas", null,
                     () => TimeJump.Begin(_refuge.DisplayName, () => Rest(hero, health)), () => tired || worn, "todavía no tienes sueño");
            n.Choice("Nada", null);
            box.Ask(_refuge.DisplayName, says.ToArray(), n);
        }

        void RestHere(Transform hero, Health health)
        {
            _cooldown = Time.unscaledTime + 1.5f;
            Rest(hero, health);
            bool saved = BrumaPx.Save.SaveGame.Save(_refuge.DisplayName);
            MapWorld.Banner("Descansas en " + _refuge.DisplayName + (saved ? ". Partida guardada." : ". Si caes, volverás aquí."), 4f);
        }

        /// <summary>What resting does: full health and stamina, and the hero comes back here if he falls.</summary>
        static void Rest(Transform hero, Health health)
        {
            if (hero == null || health == null) return;
            health.Heal(health.max);
            if (Rested != null) Rested(hero.position);
            var combat = hero.GetComponent<HeroCombat>();
            if (combat != null)
            {
                combat.RestoreStamina(9999f);
                combat.SetCheckpoint(hero.position, hero.rotation);
            }
        }
    }
}
