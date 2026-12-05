using UnityEngine;

namespace BrumaPx.Menu
{
    /// <summary>
    /// How the start menu looks and sounds for one chapter. The menu shows the one of the chapter the player is in
    /// (GameProgress.CurrentChapter); a chapter without its own falls back to chapter 1.
    /// Lives in Resources/Menu/Capitulo{N}.
    /// </summary>
    [CreateAssetMenu(menuName = "BrumaPx/Menu de capítulo", fileName = "Capitulo1")]
    public sealed class ChapterMenuDef : ScriptableObject
    {
        [Header("Capítulo")]
        public int chapter = 1;
        [Tooltip("Small line under the title.")]
        public string chapterLabel = "Capítulo I";
        [Tooltip("Scene the game starts in.")]
        public string gameScene = "Cap1Prototype";

        [Header("Imagen (480 x 270, legibles, sin compresión)")]
        [Tooltip("The scene behind the menu: one frame, or a short loop.")]
        public Texture2D[] frames;
        public float framesPerSecond = 6f;
        [Tooltip("The title, already drawn in the palette (transparent around it).")]
        public Texture2D title;
        [Tooltip("Top-left corner of the title, in screen pixels from the top-left.")]
        public Vector2Int titleAt = new Vector2Int(22, 34);
        [Tooltip("Top-left corner of the list of options.")]
        public Vector2Int listAt = new Vector2Int(30, 150);
        [Tooltip("The left side is darkened with a dither up to this x, so the text reads over the picture.")]
        public int shadeWidth = 240;

        [Header("Clima")]
        public bool rain = true;
        [Range(0, 400)] public int rainDrops = 160;
        public bool thunder = true;
        public Vector2 thunderEvery = new Vector2(25f, 60f);

        [Header("Sonido")]
        public string music = "mus_menu_cap1";
        [Tooltip("Played when a new game starts (the hurdy-gurdy's wheel stopping).")]
        public string musicStop = "mus_menu_cap1_freno";
        [Range(0f, 1f)] public float musicVolume = 0.75f;
        public AmbienceLayer[] ambience =
        {
            new AmbienceLayer { key = "amb_lluvia", level = 0.8f },
            new AmbienceLayer { key = "amb_viento_suave", level = 0.6f },
        };

        [System.Serializable]
        public struct AmbienceLayer
        {
            public string key;
            [Range(0f, 1f)] public float level;
        }
    }
}
