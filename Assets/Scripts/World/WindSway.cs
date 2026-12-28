using System.Collections.Generic;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// Plants and trees of the map bend with the wind (claude/ambiente-vivo.md): MapWorld hands every prop it spawns
    /// to Apply, which gives the plants a copy of their PPToonTex material with _Sway set (one copy per material and
    /// strength, shared by all of them, so they still draw together). The wind itself comes from DayNightWeather
    /// (_PP_Ground), the same gusts that lean the painted grass.
    /// </summary>
    public static class WindSway
    {
        static readonly Dictionary<long, Material> Copies = new Dictionary<long, Material>();
        static readonly int SwayId = Shader.PropertyToID("_Sway");
        const string ToonTex = "BrumaPx/Diorama/PPToonTex";

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Copies.Clear(); }

        /// <summary>How far a prop bends: metres per metre of height at a full gust. 0 = it does not move.</summary>
        public static float Strength(string key)
        {
            switch (key)
            {
                case "Pastizal": return 0.14f;
                case "Helecho": return 0.1f;
                case "Juncos": case "Totoras": return 0.09f;
                case "Arbusto": case "ArbustoBayas": case "Matorral": return 0.05f;
                case "Roble": case "Pino": case "Abedul": case "ArbolOtono": case "Arbolito": return 0.018f;
                default: return 0f;
            }
        }

        public static void Apply(GameObject go, string key)
        {
            float s = Strength(key);
            if (go == null || s <= 0f) return;
            var rs = go.GetComponentsInChildren<MeshRenderer>(true);
            for (int i = 0; i < rs.Length; i++)
            {
                var mats = rs[i].sharedMaterials;
                bool changed = false;
                for (int k = 0; k < mats.Length; k++)
                {
                    var m = mats[k];
                    if (m == null || m.shader == null || m.shader.name != ToonTex) continue;
                    mats[k] = Copy(m, s);
                    changed = true;
                }
                if (changed) rs[i].sharedMaterials = mats;
            }
        }

        static Material Copy(Material src, float s)
        {
            long key = ((long)src.GetInstanceID() << 16) ^ Mathf.RoundToInt(s * 1000f);
            Material m;
            if (Copies.TryGetValue(key, out m) && m != null) return m;
            m = new Material(src) { name = src.name + " (viento)" };
            m.SetFloat(SwayId, s);
            // tall grass is all thin blades: a dark line around each one turned the tuft into a black blot
            if (s >= 0.13f) m.SetFloat("_OutlineTexels", 0f);
            Copies[key] = m;
            return m;
        }
    }
}
