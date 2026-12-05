using UnityEngine;

namespace BrumaPx.Menu
{
    /// <summary>
    /// What the menu needs to know about the player's game. There is no save system yet: for now this keeps only
    /// the chapter and whether a game exists, in PlayerPrefs. When saving is made, it should fill these two.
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

        /// <summary>Whether there is a game to continue. False until saving exists.</summary>
        public static bool HasSave
        {
            get { return PlayerPrefs.GetInt(ExistsKey, 0) == 1; }
        }

        /// <summary>Called by the menu when a new game starts.</summary>
        public static void NewGame(int chapter)
        {
            PlayerPrefs.SetInt(ChapterKey, chapter);
            // a game only "exists" once it is saved; the save system will set ExistsKey
            PlayerPrefs.Save();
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
            PlayerPrefs.DeleteKey(ExistsKey);
            PlayerPrefs.DeleteKey(ChapterKey);
            PlayerPrefs.Save();
        }
    }
}
