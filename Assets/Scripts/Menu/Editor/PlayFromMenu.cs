using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace BrumaPx.Menu.EditorTools
{
    /// <summary>
    /// Play in the editor starts from the menu (MenuInicio), like the built game, whatever scene is open.
    /// Toggle: BrumaPx > Menu > Play arranca en el menú (on by default, remembered per computer).
    /// </summary>
    [InitializeOnLoad]
    public static class PlayFromMenu
    {
        const string PrefKey = "BrumaPx.PlayFromMenu";
        const string ItemPath = "BrumaPx/Menu/Play arranca en el menú";
        const string MenuScene = "Assets/Scenes/MenuInicio.unity";

        static PlayFromMenu()
        {
            EditorApplication.delayCall += Apply;
            // again right before Play, in case the scene asset was not loadable yet when the editor started
            EditorApplication.playModeStateChanged += s =>
            {
                if (s == PlayModeStateChange.ExitingEditMode) Apply();
            };
        }

        public static bool Enabled
        {
            get { return EditorPrefs.GetBool(PrefKey, true); }
            set { EditorPrefs.SetBool(PrefKey, value); Apply(); }
        }

        [MenuItem(ItemPath)]
        static void Toggle() { Enabled = !Enabled; }

        [MenuItem(ItemPath, true)]
        static bool ToggleCheck()
        {
            UnityEditor.Menu.SetChecked(ItemPath, Enabled);
            return true;
        }

        public static void Apply()
        {
            var scene = Enabled ? AssetDatabase.LoadAssetAtPath<SceneAsset>(MenuScene) : null;
            if (EditorSceneManager.playModeStartScene != scene) EditorSceneManager.playModeStartScene = scene;
        }
    }
}
