using System.IO;
using System.Linq;
using BrumaPx.Data;
using UnityEditor;
using UnityEngine;

namespace BrumaPx.Save.EditorTools
{
    /// <summary>
    /// Keeps Resources/Save/SaveCatalog up to date with every ItemDef, ArmorDef, WeaponDef and BackgroundDef:
    /// on its own every time Play starts, and from BrumaPx > Partida > Actualizar catálogo.
    /// Also: BrumaPx > Partida > Borrar partida guardada, and Abrir carpeta.
    /// </summary>
    [InitializeOnLoad]
    public static class SaveCatalogBuilder
    {
        const string Dir = "Assets/Resources/Save";
        const string AssetPath = Dir + "/SaveCatalog.asset";

        static SaveCatalogBuilder()
        {
            EditorApplication.playModeStateChanged += s =>
            {
                if (s == PlayModeStateChange.ExitingEditMode) Build(false);
            };
        }

        [MenuItem("BrumaPx/Partida/Actualizar catálogo")]
        static void BuildMenu() { Build(true); }

        public static void Build(bool log)
        {
            Directory.CreateDirectory(Dir);
            var cat = AssetDatabase.LoadAssetAtPath<SaveCatalog>(AssetPath);
            bool created = cat == null;
            if (created)
            {
                cat = ScriptableObject.CreateInstance<SaveCatalog>();
                AssetDatabase.CreateAsset(cat, AssetPath);
            }
            var items = Find<ItemDef>();
            var armors = Find<ArmorDef>();
            var weapons = Find<WeaponDef>();
            var backgrounds = Find<BackgroundDef>().OrderBy(b => b.Order).ToArray();
            bool changed = created || !items.SequenceEqual(cat.items) || !armors.SequenceEqual(cat.armors) || !weapons.SequenceEqual(cat.weapons)
                || !backgrounds.SequenceEqual(cat.backgrounds);
            if (changed)
            {
                cat.items = items;
                cat.armors = armors;
                cat.weapons = weapons;
                cat.backgrounds = backgrounds;
                EditorUtility.SetDirty(cat);
                AssetDatabase.SaveAssets();
            }
            if (log) Debug.Log("Catálogo de partida: " + items.Length + " objetos, " + armors.Length + " prendas, " + weapons.Length + " armas, " + backgrounds.Length + " trasfondos.");
        }

        static T[] Find<T>() where T : Object
        {
            return AssetDatabase.FindAssets("t:" + typeof(T).Name)
                .Select(g => AssetDatabase.LoadAssetAtPath<T>(AssetDatabase.GUIDToAssetPath(g)))
                .Where(a => a != null).OrderBy(a => a.name).ToArray();
        }

        [MenuItem("BrumaPx/Partida/Borrar partida guardada")]
        static void DeleteSave()
        {
            if (!EditorUtility.DisplayDialog("Borrar partida", "Se borra la partida guardada (" + SaveGame.FilePath + ").", "Borrar", "Cancelar")) return;
            BrumaPx.Menu.GameProgress.Clear();
            Debug.Log("Partida guardada borrada.");
        }

        [MenuItem("BrumaPx/Partida/Abrir carpeta de la partida")]
        static void OpenFolder() { EditorUtility.RevealInFinder(SaveGame.FilePath); }
    }
}
