// (2026-12-25) Old: replaced by the pixel HUD, the Blender hero and the map built at run time. It stays out of
// the build (BRUMA_VIEJO is never defined) until the file is deleted: see the list of leftovers.
#if BRUMA_VIEJO
using BrumaPx.Rendering;
using BrumaPx.World;
using BrumaPx.Player;
using BrumaPx.Dialogue;
using UnityEngine;
using UnityEngine.UI;

namespace BrumaPx.World
{
    /// <summary>
    /// Keeps only the chunks near the hero loaded. The fog island hides everything past its edge, so chunks are
    /// switched off just outside it. Runs in play mode only, so the saved scene always has every chunk enabled.
    /// </summary>
    public sealed class ChunkStreamer : MonoBehaviour
    {
        public Transform focus;
        public Transform chunkRoot;
        [Tooltip("Island radius (~10 on the diagonal) plus half a chunk diagonal (~8.5).")]
        public float activateRadius = 19f;
        public Text label;

        ChunkInfo[] _chunks;

        void Start()
        {
            if (chunkRoot != null) _chunks = chunkRoot.GetComponentsInChildren<ChunkInfo>(true);
        }

        void Update()
        {
            if (_chunks == null || focus == null) return;

            Vector3 f = focus.position;
            float radius = activateRadius * Mathf.Max(1f, HeroBody.VisionScale);
            int active = 0;
            for (int i = 0; i < _chunks.Length; i++)
            {
                Vector3 d = _chunks[i].center - f;
                d.y = 0f;
                bool on = d.magnitude <= radius;
                if (_chunks[i].gameObject.activeSelf != on) _chunks[i].gameObject.SetActive(on);
                if (on) active++;
            }

            if (label != null) label.text = "chunks cargados: " + active + " / " + _chunks.Length;
        }
    }
}
#endif
