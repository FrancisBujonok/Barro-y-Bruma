using System.Collections.Generic;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>A line shown once per session when the hero first comes near a place (the rockslide of the pass).</summary>
    public sealed class PlaceNotice : MonoBehaviour
    {
        public float radius = 8f;
        [TextArea] public string text = string.Empty;
        public float seconds = 5f;

        static readonly HashSet<string> Shown = new HashSet<string>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Shown.Clear(); }

        void Update()
        {
            if (string.IsNullOrEmpty(text) || Shown.Contains(text)) return;
            var hero = DioramaHeroCache.Hero;
            if (hero == null) return;
            Vector3 d = hero.position - transform.position;
            d.y = 0f;
            if (d.sqrMagnitude > radius * radius) return;
            Shown.Add(text);
            MapWorld.Banner(text, seconds);
        }
    }
}
