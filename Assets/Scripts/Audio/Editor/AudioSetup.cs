using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using UnityEditor;
using UnityEngine;
using UnityEngine.Audio;

namespace BrumaPx.Audio.EditorTools
{
    /// <summary>
    /// Menu BrumaPx > Audio > Crear o actualizar mixer y biblioteca:
    /// - creates Assets/Audio/GameMixer.mixer if it doesn't exist, with the groups Musica, Ambiente, Efectos and
    ///   Interfaz under Master and their volumes exposed (VolGeneral, VolMusica, VolAmbiente, VolEfectos, VolInterfaz).
    ///   Unity has no public API to build a mixer, so this uses the editor's internal AudioMixerController.
    /// - rebuilds Assets/Resources/Audio/AudioLibrary.asset with every clip under Assets/Audio.
    /// </summary>
    public static class AudioSetup
    {
        public const string MixerPath = "Assets/Audio/GameMixer.mixer";
        public const string LibraryPath = "Assets/Resources/Audio/AudioLibrary.asset";
        static readonly string[] Groups = { "Musica", "Ambiente", "Efectos", "Interfaz" };

        const BindingFlags BF = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;

        [MenuItem("BrumaPx/Audio/Crear o actualizar mixer y biblioteca")]
        public static void Run()
        {
            EnsureFolder("Assets/Audio");
            foreach (var g in Groups) EnsureFolder("Assets/Audio/" + g);
            EnsureFolder("Assets/Resources");
            EnsureFolder("Assets/Resources/Audio");

            var mixer = AssetDatabase.LoadAssetAtPath<AudioMixer>(MixerPath);
            mixer = EnsureMixer(mixer);
            BuildLibrary(mixer);
        }

        static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path).Replace('\\', '/');
            AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
        }

        static AudioMixer CreateMixer() { return EnsureMixer(null); }

        /// <summary>Creates the mixer, or completes an existing one: adds any missing group and exposed volume.</summary>
        static AudioMixer EnsureMixer(AudioMixer existing)
        {
            Assembly asm = typeof(Editor).Assembly;
            Type tCtrl = asm.GetType("UnityEditor.Audio.AudioMixerController");
            Type tGroup = asm.GetType("UnityEditor.Audio.AudioMixerGroupController");
            Type tPath = asm.GetType("UnityEditor.Audio.AudioGroupParameterPath");
            Type tExp = asm.GetType("UnityEditor.Audio.ExposedAudioParameter");

            object ctrl = existing != null ? (object)existing
                : tCtrl.GetMethod("CreateMixerControllerAtPath", BF).Invoke(null, new object[] { MixerPath });
            object master = tCtrl.GetProperty("masterGroup", BF).GetValue(ctrl, null);

            PropertyInfo prop = tCtrl.GetProperty("exposedParameters", BF);
            FieldInfo fGuid = tExp.GetField("guid", BF), fName = tExp.GetField("name", BF);
            var names = new HashSet<string>();
            foreach (object e in (Array)prop.GetValue(ctrl, null)) names.Add((string)fName.GetValue(e));

            var exposed = new List<KeyValuePair<object, string>>();
            if (!names.Contains("VolGeneral")) Expose(tCtrl, tGroup, tPath, ctrl, master, exposed, "VolGeneral");

            var mixer = (AudioMixer)ctrl;
            foreach (string name in Groups)
            {
                object g = null;
                foreach (var found in mixer.FindMatchingGroups(name)) if (found.name == name) g = found;
                if (g == null)
                {
                    g = tCtrl.GetMethod("CreateNewGroup", BF).Invoke(ctrl, new object[] { name, false });
                    tCtrl.GetMethod("AddChildToParent", BF).Invoke(ctrl, new object[] { g, master });
                    var addView = tCtrl.GetMethod("AddGroupToCurrentView", BF);
                    if (addView != null)
                    {
                        try { addView.Invoke(ctrl, new object[] { g }); }
                        catch (Exception) { /* the mixer has no views yet: the group still exists and routes fine */ }
                    }
                }
                if (!names.Contains("Vol" + name)) Expose(tCtrl, tGroup, tPath, ctrl, g, exposed, "Vol" + name);
            }

            // name the new exposed parameters
            Array arr = (Array)prop.GetValue(ctrl, null);
            for (int i = 0; i < arr.Length; i++)
            {
                object e = arr.GetValue(i);
                object guid = fGuid.GetValue(e);
                foreach (var kv in exposed)
                    if (kv.Key.Equals(guid)) { fName.SetValue(e, kv.Value); arr.SetValue(e, i); }
            }
            prop.SetValue(ctrl, arr, null);

            EditorUtility.SetDirty(mixer);
            AssetDatabase.SaveAssets();
            Debug.Log("Audio: mixer listo en " + MixerPath + " (" + exposed.Count + " volúmenes nuevos expuestos).");
            return AssetDatabase.LoadAssetAtPath<AudioMixer>(MixerPath);
        }

        static void Expose(Type tCtrl, Type tGroup, Type tPath, object ctrl, object group, List<KeyValuePair<object, string>> list, string name)
        {
            object guid = tGroup.GetMethod("GetGUIDForVolume", BF).Invoke(group, null);
            object path = Activator.CreateInstance(tPath, group, guid);
            tCtrl.GetMethod("AddExposedParameter", BF).Invoke(ctrl, new object[] { path });
            list.Add(new KeyValuePair<object, string>(guid, name));
        }

        static void BuildLibrary(AudioMixer mixer)
        {
            var lib = AssetDatabase.LoadAssetAtPath<AudioLibrary>(LibraryPath);
            if (lib == null)
            {
                lib = ScriptableObject.CreateInstance<AudioLibrary>();
                AssetDatabase.CreateAsset(lib, LibraryPath);
            }
            lib.mixer = mixer;
            lib.clips.Clear();
            var seen = new HashSet<string>();
            foreach (string guid in AssetDatabase.FindAssets("t:AudioClip", new[] { "Assets/Audio" }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
                string key = Path.GetFileNameWithoutExtension(path);
                if (clip == null || !seen.Add(key)) continue;
                lib.clips.Add(new AudioLibrary.Entry { key = key, clip = clip });
            }
            lib.clips.Sort((a, b) => string.CompareOrdinal(a.key, b.key));
            EditorUtility.SetDirty(lib);
            AssetDatabase.SaveAssets();
            Debug.Log("Audio: biblioteca con " + lib.clips.Count + " sonidos.");
        }
    }

    /// <summary>
    /// Import settings by folder under Assets/Audio:
    /// Musica streams; Ambiente loops stay compressed in memory; short effects and interface sounds are
    /// decompressed on load (no decoding cost when they play) and effects are mono so they can be placed in the world.
    /// </summary>
    public sealed class AudioImportRules : AssetPostprocessor
    {
        void OnPreprocessAudio()
        {
            if (!assetPath.StartsWith("Assets/Audio/")) return;
            var imp = (AudioImporter)assetImporter;
            var s = imp.defaultSampleSettings;
            s.compressionFormat = AudioCompressionFormat.Vorbis;
            s.preloadAudioData = true;
            string file = Path.GetFileNameWithoutExtension(assetPath);
            bool longShot = file.StartsWith("sfx_trueno");

            if (assetPath.StartsWith("Assets/Audio/Musica/"))
            {
                s.loadType = AudioClipLoadType.Streaming;
                s.quality = 0.7f;
                s.preloadAudioData = false;
            }
            else if (assetPath.StartsWith("Assets/Audio/Ambiente/") && !file.StartsWith("sfx_"))
            {
                s.loadType = AudioClipLoadType.CompressedInMemory;
                s.quality = 0.6f;
            }
            else
            {
                s.loadType = longShot ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
                s.quality = 0.7f;
                imp.forceToMono = !longShot && !assetPath.StartsWith("Assets/Audio/Interfaz/");
            }
            imp.loadInBackground = s.loadType == AudioClipLoadType.Streaming;
            imp.defaultSampleSettings = s;
        }
    }
}
