using BrumaPx.Combat;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// The way out of a chapter (the "Límite del capítulo" marker). Near it, Interactuar asks once ("the chapter
    /// ends if you go on"); a second Interactuar within a few seconds closes the chapter: ChapterEnd fades out,
    /// shows the end text, saves the game for the next chapter and goes back to the menu. Walking away cancels.
    /// </summary>
    public sealed class ChapterExit : MonoBehaviour
    {
        [Tooltip("The chapter that ends here.")]
        public int chapter = 1;
        public float radius = 5f;
        [Tooltip("Seconds the second Interactuar is waited for.")]
        public float confirmSeconds = 8f;

        float _askedUntil = -1f;
        float _cooldown;

        void Update()
        {
            if (ChapterEnd.Running) return;
            var hero = DioramaHeroCache.Hero;
            if (hero == null) return;
            Vector3 d = hero.position - transform.position;
            d.y = 0f;
            if (d.sqrMagnitude > radius * radius)
            {
                _askedUntil = -1f;
                return;
            }
            var health = hero.GetComponent<Health>();
            if (health != null && health.IsDead) return;

            bool asked = Time.unscaledTime < _askedUntil;
            MapLoot.SetPrompt(asked ? "[Interactuar] Seguir: termina el capítulo " + ChapterEnd.Roman(chapter)
                                    : "[Interactuar] Seguir el camino hacia el noreste");
            if (Time.unscaledTime < _cooldown || !DioramaInput.InteractPressed()) return;
            _cooldown = Time.unscaledTime + 0.4f;
            if (!asked)
            {
                _askedUntil = Time.unscaledTime + confirmSeconds;
                MapWorld.Banner("Si sigues, el capítulo " + ChapterEnd.Roman(chapter) + " termina: lo que quedó sin hacer se queda así. Interactúa otra vez para seguir.", confirmSeconds);
                return;
            }
            _askedUntil = -1f;
            ChapterEnd.Begin(chapter);
        }
    }
}
