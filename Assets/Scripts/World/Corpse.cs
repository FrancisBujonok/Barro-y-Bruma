using System.Collections.Generic;
using BrumaPx.Characters;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// A body that stays where it fell for a while (Linger seconds), then thins out on the pixel lattice and goes
    /// (claude/retratos-huellas-marcas.md). The pool under it (GroundMarks) lasts as long. Crows come down to it
    /// (CrowFlock); its fields for them are kept here.
    /// </summary>
    public sealed class Corpse : MonoBehaviour
    {
        public const float Linger = 90f, FadeTime = 1.6f;
        public static readonly List<Corpse> All = new List<Corpse>();

        public float DiedAt { get; private set; }
        public bool Fading { get { return Time.time - DiedAt > Linger; } }

        // for CrowFlock
        internal float crowAt;
        internal int crowTries;
        internal bool crowDone;

        DioramaSprite[] _sprites;

        public static Corpse Begin(GameObject go)
        {
            var c = go.GetComponent<Corpse>();
            if (c == null) c = go.AddComponent<Corpse>();
            return c;
        }

        /// <summary>A body that never fades (the Rey Sapo: its remains are searched for the gland and the hide).</summary>
        public bool Stays { get; private set; }

        void Awake()
        {
            DiedAt = Time.time;
            crowAt = DiedAt + Random.Range(5f, 14f);
            if (gameObject.name.StartsWith("Jefe"))
            {
                Stays = true;
                Stage5.OnBossDied(gameObject);
            }
            // looters and crossbowmen carry a few coins (claude/capitulo-1-logica.md): their body can be searched
            string n = gameObject.name;
            string table = n.StartsWith("Saqueador") ? "saqueador" : n.StartsWith("Ballestero") ? "ballestero" : null;
            if (table != null && GetComponent<Searchable>() == null)
            {
                var s = gameObject.AddComponent<Searchable>();
                s.table = table;
                s.displayName = table == "saqueador" ? "Saqueador" : "Ballestero";
                s.what = "el cuerpo";
                s.radius = 1.5f;
            }
        }

        void OnEnable() { if (!All.Contains(this)) All.Add(this); }
        void OnDisable() { All.Remove(this); }

        void Update()
        {
            float age = Time.time - DiedAt;
            if (Stays || age < Linger) return;
            if (_sprites == null) _sprites = GetComponentsInChildren<DioramaSprite>(true);
            float f = Mathf.Clamp01(1f - (age - Linger) / FadeTime);
            for (int i = 0; i < _sprites.Length; i++) if (_sprites[i] != null) _sprites[i].fade = f;
            if (f <= 0f) Destroy(gameObject);
        }
    }
}
