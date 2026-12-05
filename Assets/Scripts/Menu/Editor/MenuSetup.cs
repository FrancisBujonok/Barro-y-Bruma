using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace BrumaPx.Menu.EditorTools
{
    /// <summary>
    /// Menu BrumaPx > Menu > Crear o actualizar menú de inicio:
    ///   - the chapter defs in Resources/Menu (Capitulo1...) with the frames and title of Art/Menu/Cap{N}/;
    ///   - the MenuInicio scene, first in Build Settings, with the chapter scenes after it.
    /// Frames: Art/Menu/Cap{N}/frame_00.png, frame_01.png... (480 x 270). Title: Art/Menu/Cap{N}/titulo.png.
    /// </summary>
    public static class MenuSetup
    {
        const string ScenePath = "Assets/Scenes/MenuInicio.unity";
        const string DefDir = "Assets/Resources/Menu";
        const string ArtDir = "Assets/Art/Menu";

        [MenuItem("BrumaPx/Menu/Crear o actualizar menú de inicio")]
        public static void Build()
        {
            Directory.CreateDirectory(DefDir);
            Directory.CreateDirectory(ArtDir);
            AssetDatabase.Refresh();

            var chapters = new List<int>();
            foreach (var dir in Directory.GetDirectories(ArtDir, "Cap*"))
            {
                int n;
                if (int.TryParse(Path.GetFileName(dir).Substring(3), out n)) chapters.Add(n);
            }
            if (!chapters.Contains(1)) chapters.Add(1);
            foreach (int ch in chapters.OrderBy(c => c)) BuildChapter(ch);

            BuildScene();
            AssetDatabase.SaveAssets();
            Debug.Log("Menú de inicio listo: " + chapters.Count + " capítulo(s), escena " + ScenePath + ".");
        }

        static void BuildChapter(int ch)
        {
            string path = DefDir + "/Capitulo" + ch + ".asset";
            var def = AssetDatabase.LoadAssetAtPath<ChapterMenuDef>(path);
            if (def == null)
            {
                def = ScriptableObject.CreateInstance<ChapterMenuDef>();
                def.chapter = ch;
                def.chapterLabel = "Capítulo " + Roman(ch);
                def.gameScene = ch == 1 ? "Cap1Prototype" : "Cap" + ch;
                def.music = "mus_menu_cap" + ch;
                def.musicStop = "mus_menu_cap" + ch + "_freno";
                AssetDatabase.CreateAsset(def, path);
            }
            string dir = ArtDir + "/Cap" + ch;
            if (Directory.Exists(dir))
            {
                def.frames = Directory.GetFiles(dir, "frame_*.png").OrderBy(f => f)
                    .Select(f => AssetDatabase.LoadAssetAtPath<Texture2D>(f.Replace('\\', '/'))).Where(t => t != null).ToArray();
                var title = AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/titulo.png");
                if (title != null) def.title = title;
            }
            EditorUtility.SetDirty(def);
        }

        static string Roman(int n)
        {
            string[] r = { "", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X" };
            return n >= 0 && n < r.Length ? r[n] : n.ToString();
        }

        static void BuildScene()
        {
            if (!File.Exists(ScenePath))
            {
                var prev = EditorSceneManager.GetActiveScene().path;
                EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo();
                var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                var cam = new GameObject("Menu Camera").AddComponent<Camera>();
                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = Color.black;
                cam.cullingMask = 0;
                cam.tag = "MainCamera";
                new GameObject("Menu de inicio").AddComponent<TitleMenu>();
                EditorSceneManager.SaveScene(scene, ScenePath);
                if (!string.IsNullOrEmpty(prev)) EditorSceneManager.OpenScene(prev);
            }
            // MenuInicio first, then the chapter scenes, then whatever was already there
            var list = new List<EditorBuildSettingsScene> { new EditorBuildSettingsScene(ScenePath, true) };
            var cap1 = "Assets/Scenes/Cap1Prototype.unity";
            if (File.Exists(cap1)) list.Add(new EditorBuildSettingsScene(cap1, true));
            foreach (var s in EditorBuildSettings.scenes)
                if (s.path != ScenePath && s.path != cap1) list.Add(s);
            EditorBuildSettings.scenes = list.ToArray();
        }
    }

    /// <summary>Menu art is read pixel by pixel: readable, no filtering, no compression, no mipmaps.</summary>
    public sealed class MenuArtImport : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith("Assets/Art/Menu/") && !assetPath.StartsWith("Assets/Resources/Menu/")) return;
            var ti = (TextureImporter)assetImporter;
            ti.textureType = TextureImporterType.Default;
            ti.isReadable = true;
            ti.filterMode = FilterMode.Point;
            ti.mipmapEnabled = false;
            ti.npotScale = TextureImporterNPOTScale.None;
            ti.textureCompression = TextureImporterCompression.Uncompressed;
            ti.alphaIsTransparency = true;
            ti.wrapMode = TextureWrapMode.Clamp;
            ti.sRGBTexture = true;
        }
    }
}
