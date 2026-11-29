using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Audio;

namespace BrumaPx.Audio
{
    /// <summary>
    /// Every clip under Assets/Audio by name, plus the game mixer. Built by the editor menu
    /// BrumaPx > Audio > Crear o actualizar mixer y biblioteca, and loaded at runtime from Resources/Audio.
    /// Clips named like "sfx_gota_1", "sfx_gota_2"... are variants of "sfx_gota": Pick returns one at random,
    /// never the same twice in a row.
    /// </summary>
    [CreateAssetMenu(menuName = "BrumaPx/Audio Library")]
    public sealed class AudioLibrary : ScriptableObject
    {
        [Serializable]
        public sealed class Entry
        {
            public string key;
            public AudioClip clip;
        }

        public AudioMixer mixer;
        public List<Entry> clips = new List<Entry>();

        Dictionary<string, AudioClip> _byKey;
        Dictionary<string, List<AudioClip>> _byBase;
        readonly Dictionary<string, int> _last = new Dictionary<string, int>();

        void Build()
        {
            _byKey = new Dictionary<string, AudioClip>();
            _byBase = new Dictionary<string, List<AudioClip>>();
            foreach (var e in clips)
            {
                if (e == null || e.clip == null || string.IsNullOrEmpty(e.key)) continue;
                _byKey[e.key] = e.clip;
                string b = BaseName(e.key);
                List<AudioClip> list;
                if (!_byBase.TryGetValue(b, out list)) { list = new List<AudioClip>(); _byBase[b] = list; }
                list.Add(e.clip);
            }
        }

        /// <summary>"sfx_gota_3" -> "sfx_gota"; names without a number suffix stay as they are.</summary>
        public static string BaseName(string key)
        {
            int i = key.Length - 1;
            while (i >= 0 && char.IsDigit(key[i])) i--;
            if (i < key.Length - 1 && i > 0 && key[i] == '_') return key.Substring(0, i);
            return key;
        }

        /// <summary>The clip with exactly this name, or null.</summary>
        public AudioClip Get(string key)
        {
            if (_byKey == null) Build();
            AudioClip c;
            return _byKey.TryGetValue(key, out c) ? c : null;
        }

        /// <summary>A variant of the base name (or the exact clip if there are none), avoiding a repeat.</summary>
        public AudioClip Pick(string key)
        {
            if (_byBase == null) Build();
            List<AudioClip> list;
            if (!_byBase.TryGetValue(key, out list) || list.Count == 0) return Get(key);
            if (list.Count == 1) return list[0];
            int last;
            if (!_last.TryGetValue(key, out last)) last = -1;
            int i = UnityEngine.Random.Range(0, list.Count - (last >= 0 ? 1 : 0));
            if (last >= 0 && i >= last) i++;
            _last[key] = i;
            return list[i];
        }

        void OnValidate() { _byKey = null; _byBase = null; }
    }
}
