using UnityEngine;

namespace BrumaPx.Menu
{
    /// <summary>
    /// What the menu needs to know about the player's game: the chapter (PlayerPrefs) and whether there is a saved
    /// game to continue (the file of SaveGame).
    /// </summary>
    public static class GameProgress
    {
        const string ChapterKey = "partida.capitulo";
        const string ExistsKey = "partida.existe";

        /// <summary>Chapter the player is in (1 when there is no game).</summary>
        public static int CurrentChapter
        {
            get { return HasSave ? Mathf.Max(1, PlayerPrefs.GetInt(ChapterKey, 1)) : 1; }
            set { PlayerPrefs.SetInt(ChapterKey, Mathf.Max(1, value)); PlayerPrefs.Save(); }
        }

        /// <summary>Whether there is a game to continue (the hero rested at a refuge at least once).</summary>
        public static bool HasSave
        {
            get { return BrumaPx.Save.SaveGame.Exists; }
        }

        /// <summary>Called by the menu when a new game starts: the saved game is deleted.</summary>
        public static void NewGame(int chapter)
        {
            BrumaPx.Save.SaveGame.StartNew();
            PlayerPrefs.DeleteKey(ExistsKey);
            PlayerPrefs.SetInt(ChapterKey, chapter);
            PlayerPrefs.Save();
        }

        /// <summary>Called by the menu's "Continuar": the chapter scene will load the saved game.</summary>
        public static void Continue()
        {
            BrumaPx.Save.SaveGame.PendingLoad = true;
        }

        /// <summary>For tests and for the save system.</summary>
        public static void MarkSaved(int chapter)
        {
            PlayerPrefs.SetInt(ExistsKey, 1);
            PlayerPrefs.SetInt(ChapterKey, Mathf.Max(1, chapter));
            PlayerPrefs.Save();
        }

        public static void Clear()
        {
            BrumaPx.Save.SaveGame.StartNew();
            PlayerPrefs.DeleteKey(ExistsKey);
            PlayerPrefs.DeleteKey(ChapterKey);
            PlayerPrefs.Save();
        }
    }
}
