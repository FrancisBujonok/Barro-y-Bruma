using System.Collections.Generic;
using BrumaPx.Data;
using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// Graves the gravedigger can dig up (BackgroundSkill.OficioDeMuertos, claude/trasfondos.md): some of the ones
    /// south of the two chapels and two spots by the mass grave. Each is a Searchable that takes a while and is
    /// heard, with its own loot table ("tumba"); once dug it stays so, like any piece that was searched. The other
    /// backgrounds never see them.
    /// </summary>
    public static class Graves
    {
        const float DigSeconds = 3.2f, DigNoise = 5.5f;

        static bool Digs { get { return HeroOrigin.Has(BackgroundSkill.OficioDeMuertos); } }

        /// <summary>The graveyard of a chapel that was just built: one headstone in three.</summary>
        public static void AtChapel(GameObject chapel, string id)
        {
            if (!Digs || (id != "CapillaRuinas" && id != "CapillaRio")) return;
            var stones = new List<Vector3>();
            foreach (var o in chapel.GetComponentsInChildren<WorldObstacle>(true))
            {
                Vector3 p = chapel.transform.InverseTransformPoint(o.transform.position);
                // the headstones are the narrow boxes south of the nave (graveyard() in ruinas_build.py)
                if (p.z < -5f && o.halfSize.x < 0.4f && o.halfSize.x > 0.3f && o.halfSize.y < 0.2f) stones.Add(p);
            }
            for (int i = 0; i < stones.Count; i += 3)
                Spot(chapel.transform, chapel.transform.TransformPoint(stones[i] + new Vector3(0f, 0f, -1f)), "Tumba", "la tumba");
        }

        /// <summary>The mass grave: two spots clear of the bodies that lie on it.</summary>
        public static void AtPit(Transform parent, Vector3 pit)
        {
            if (!Digs) return;
            Spot(parent, pit + new Vector3(3.3f, 0f, -1.3f), "Fosa común", "la fosa");
            Spot(parent, pit + new Vector3(-2.7f, 0f, -2.5f), "Fosa común", "la fosa");
        }

        static void Spot(Transform parent, Vector3 at, string title, string what)
        {
            var go = new GameObject("Tumba para cavar");
            go.transform.SetParent(parent, false);
            go.transform.position = new Vector3(at.x, 0f, at.z);
            var s = go.AddComponent<Searchable>();
            s.displayName = title;
            s.what = what;
            s.verb = "Cavar";
            s.table = "tumba";
            s.radius = 1.3f;
            s.workSeconds = DigSeconds;
            s.workNoise = DigNoise;
            s.workText = "Cavas " + what;
            s.workSound = "paso_tierra";
        }
    }
}
