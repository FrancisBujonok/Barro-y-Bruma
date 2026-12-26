using System;
using System.Collections.Generic;
using BrumaPx.Save;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// The diary page of the notebook (claude/capitulo-1-logica.md). What the hero finds out goes in by itself, with
    /// the day it happened: the milestones, each time jump, and the changes a jump left in the world once he sees them.
    /// A system that changes something somewhere calls Expect (where, how close, what to write) and the entry is
    /// written when the hero comes near; or Write when it is found out at once. Each entry has an id and is written
    /// only once. Saved with the game.
    /// </summary>
    public static class Journal
    {
        public struct Entry
        {
            public int day;
            public string title, text;
        }

        sealed class Expected
        {
            public string id, title, text;
            public Vector3 where;
            public float radius;
        }

        static readonly List<Entry> List = new List<Entry>();
        static readonly HashSet<string> Done = new HashSet<string>();
        static readonly List<Expected> Waiting = new List<Expected>();

        /// <summary>An entry was just written.</summary>
        public static event Action<Entry> Added;

        /// <summary>Entries written since the notebook was last opened on the diary.</summary>
        public static int Unread { get; set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            Clear();
            Added = null;
        }

        public static void Clear()
        {
            List.Clear();
            Done.Clear();
            Waiting.Clear();
            Unread = 0;
        }

        /// <summary>The entries, oldest first.</summary>
        public static IList<Entry> Entries { get { return List; } }

        public static bool Knows(string id) { return !string.IsNullOrEmpty(id) && Done.Contains(id); }

        /// <summary>Writes an entry now (once per id; a null id always writes). notice: say so on screen.</summary>
        public static void Write(string id, string title, string text, bool notice = true)
        {
            if (!string.IsNullOrEmpty(id))
            {
                if (!Done.Add(id)) return;
                Waiting.RemoveAll(w => w.id == id);
            }
            var e = new Entry { day = ChapterState.Day, title = title ?? string.Empty, text = text ?? string.Empty };
            List.Add(e);
            Unread++;
            if (notice) BrumaPx.Player.HeroGrowth.Gain(BrumaPx.Player.HeroGrowth.Discovery);   // he found something out
            if (notice) MapWorld.Banner("Anotado en el cuaderno: " + e.title + ".", 4f);
            if (Added != null) Added(e);
        }

        /// <summary>Writes the entry when the hero comes within radius of where (once per id).</summary>
        public static void Expect(string id, Vector3 where, float radius, string title, string text)
        {
            if (string.IsNullOrEmpty(id) || Done.Contains(id)) return;
            for (int i = 0; i < Waiting.Count; i++) if (Waiting[i].id == id) return;
            Waiting.Add(new Expected { id = id, where = where, radius = radius, title = title, text = text });
        }

        /// <summary>Called by ChapterClock twice a second with the hero's position.</summary>
        public static void Tick(Vector3 hero)
        {
            for (int i = Waiting.Count - 1; i >= 0; i--)
            {
                var w = Waiting[i];
                Vector3 d = w.where - hero;
                d.y = 0f;
                if (d.magnitude <= w.radius) Write(w.id, w.title, w.text);
            }
        }

        // ------------------------------------------------------------------------------------------ save

        public static void WriteTo(SaveData d)
        {
            int n = List.Count;
            d.journalDays = new int[n];
            d.journalTitles = new string[n];
            d.journalTexts = new string[n];
            for (int i = 0; i < n; i++)
            {
                d.journalDays[i] = List[i].day;
                d.journalTitles[i] = List[i].title;
                d.journalTexts[i] = List[i].text;
            }
            var done = new string[Done.Count];
            Done.CopyTo(done);
            d.journalDone = done;
        }

        public static void ReadFrom(SaveData d)
        {
            Clear();
            if (d == null || d.journalTitles == null) return;
            for (int i = 0; i < d.journalTitles.Length; i++)
            {
                List.Add(new Entry
                {
                    day = d.journalDays != null && i < d.journalDays.Length ? d.journalDays[i] : 1,
                    title = d.journalTitles[i] ?? string.Empty,
                    text = d.journalTexts != null && i < d.journalTexts.Length ? d.journalTexts[i] : string.Empty
                });
            }
            if (d.journalDone != null) for (int i = 0; i < d.journalDone.Length; i++) if (!string.IsNullOrEmpty(d.journalDone[i])) Done.Add(d.journalDone[i]);
        }
    }
}
