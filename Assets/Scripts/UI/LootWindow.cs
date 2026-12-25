using System.Collections.Generic;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.UI
{
    /// <summary>
    /// The small window that opens when something is searched: its name, four slots with what was found (icon,
    /// count) and one line below ("No hay nada", what you took, what did not fit). Closes by itself after a few
    /// seconds or when the hero walks away. Only data: PixelHud draws it in leather (2026-12-25: the old uGUI
    /// window was removed).
    /// </summary>
    public static class LootWindow
    {
        public struct Entry
        {
            public string name;
            public Color tint;
            public int count;
            public bool notFit;
            /// <summary>Id of the item or piece, so the pixel HUD can show its icon (may be empty).</summary>
            public string id;

            public Entry(string name, Color tint, int count, bool notFit) : this(name, tint, count, notFit, null) { }

            public Entry(string name, Color tint, int count, bool notFit, string id)
            {
                this.name = name;
                this.tint = tint;
                this.count = count;
                this.notFit = notFit;
                this.id = id;
            }
        }

        const float Seconds = 4.5f, WalkAway = 2.6f;

        public static bool IsOpen { get { return PixelVisible; } }

        public static string PixelTitle { get; private set; }
        public static List<Entry> PixelEntries { get; private set; }
        static float _pxUntil;
        static Vector3 _pxOrigin;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _pxUntil = 0f; PixelTitle = null; PixelEntries = null; }

        public static bool PixelVisible
        {
            get
            {
                if (Time.unscaledTime > _pxUntil) return false;
                var hero = DioramaHeroCache.Hero;
                if (hero != null)
                {
                    Vector3 d = hero.position - _pxOrigin;
                    d.y = 0f;
                    if (d.sqrMagnitude > WalkAway * WalkAway) { _pxUntil = 0f; return false; }
                }
                return true;
            }
        }

        /// <summary>The window opened: title, entries taken, entries that did not fit, and where the loot was (sound listens).</summary>
        public static event System.Action<string, int, int, Vector3> Shown;

        public static void Show(string title, List<Entry> entries, Vector3 origin)
        {
            if (Shown != null)
            {
                int got = 0, left = 0;
                if (entries != null) foreach (var e in entries) { if (e.notFit) left++; else got++; }
                Shown(title, got, left, origin);
            }
            PixelTitle = title;
            PixelEntries = entries != null ? new List<Entry>(entries) : new List<Entry>();
            _pxOrigin = origin;
            _pxUntil = Time.unscaledTime + Seconds;
        }
    }
}
