using BrumaPx.Rendering;
using BrumaPx.World;
using UnityEngine;
using UnityEngine.Audio;

namespace BrumaPx.Audio
{
    public enum AudioChannel { Musica, Ambiente, Efectos, Interfaz }

    /// <summary>
    /// The sound system. Creates itself when a scene loads (no setup in the scene): loads the AudioLibrary, routes
    /// everything through the four mixer channels, keeps their volumes (saved in PlayerPrefs), owns the listener
    /// and a pool of sources for one-shot sounds with a little random pitch and volume so repeats don't sound the
    /// same. The listener follows the hero on the ground but keeps the camera's turn, so screen left is the left ear.
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public sealed class AudioManager : MonoBehaviour
    {
        public static AudioManager Instance { get; private set; }

        public AudioLibrary Library { get; private set; }

        static readonly string[] Params = { "VolMusica", "VolAmbiente", "VolEfectos", "VolInterfaz" };
        static readonly float[] Defaults = { 0.8f, 0.9f, 1f, 0.9f };
        const string MasterParam = "VolGeneral";
        const int PoolSize = 32;

        readonly AudioMixerGroup[] _groups = new AudioMixerGroup[4];
        readonly float[] _volumes = new float[4];
        float _master = 1f;

        AudioSource[] _pool;
        AudioLowPassFilter[] _poolLp;
        float[] _poolStarted;
        int _next;

        Transform _listener;
        Transform _heroWithAudio;
        float _enemyScan;
        Transform _camera;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Instance = null; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (Instance != null) return;
            var go = new GameObject("AudioManager");
            DontDestroyOnLoad(go);
            go.AddComponent<AudioManager>();
        }

        void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;

            Library = Resources.Load<AudioLibrary>("Audio/AudioLibrary");
            if (Library == null) Debug.LogWarning("AudioManager: falta Resources/Audio/AudioLibrary (menú BrumaPx > Audio).");
            if (Library != null && Library.mixer != null)
            {
                for (int i = 0; i < 4; i++)
                {
                    var found = Library.mixer.FindMatchingGroups(((AudioChannel)i).ToString());
                    if (found != null && found.Length > 0) _groups[i] = found[0];
                }
            }

            for (int i = 0; i < 4; i++) _volumes[i] = PlayerPrefs.GetFloat("audio.vol." + Params[i], Defaults[i]);
            _master = PlayerPrefs.GetFloat("audio.vol." + MasterParam, 1f);

            BuildListener();
            BuildPool();
            gameObject.AddComponent<AmbienceController>();
            gameObject.AddComponent<MusicDirector>();
            gameObject.AddComponent<BossMusic>();
            gameObject.AddComponent<VillageAudio>();
            gameObject.AddComponent<WorldAudio>();
            gameObject.AddComponent<UiAudio>();
        }

        // Mixer.SetFloat does not stick in Awake, so the saved volumes go in on Start.
        void Start() { ApplyVolumes(); }

        // ------------------------------------------------------------------------------------------ volumes

        static float ToDb(float v) { return v <= 0.0001f ? -80f : Mathf.Log10(v) * 20f; }

        void ApplyVolumes()
        {
            if (Library == null || Library.mixer == null) return;
            for (int i = 0; i < 4; i++) Library.mixer.SetFloat(Params[i], ToDb(_volumes[i]));
            Library.mixer.SetFloat(MasterParam, ToDb(_master));
        }

        /// <summary>Volume of a channel, 0 to 1 (saved).</summary>
        public void SetVolume(AudioChannel ch, float v)
        {
            v = Mathf.Clamp01(v);
            _volumes[(int)ch] = v;
            PlayerPrefs.SetFloat("audio.vol." + Params[(int)ch], v);
            ApplyVolumes();
        }

        public float GetVolume(AudioChannel ch) { return _volumes[(int)ch]; }

        public float MasterVolume
        {
            get { return _master; }
            set { _master = Mathf.Clamp01(value); PlayerPrefs.SetFloat("audio.vol." + MasterParam, _master); ApplyVolumes(); }
        }

        public AudioMixerGroup Group(AudioChannel ch) { return _groups[(int)ch]; }

        // ------------------------------------------------------------------------------------------ listener

        void BuildListener()
        {
            foreach (var l in FindObjectsByType<AudioListener>(FindObjectsSortMode.None)) Destroy(l);
            var go = new GameObject("Listener");
            go.transform.SetParent(transform, false);
            go.AddComponent<AudioListener>();
            _listener = go.transform;
        }

        /// <summary>Where the ears are (on the hero, 1.5 m up).</summary>
        public Vector3 ListenerPosition { get { return _listener != null ? _listener.position : Vector3.zero; } }

        void LateUpdate()
        {
            if (_camera == null)
            {
                var rig = FindFirstObjectByType<PixelDioramaRig>();
                if (rig != null && rig.sceneCamera != null) _camera = rig.sceneCamera.transform;
                else if (Camera.main != null) _camera = Camera.main.transform;
            }
            var hero = DioramaHeroCache.Hero;
            if (hero != null && hero != _heroWithAudio)
            {
                if (hero.GetComponent<HeroAudio>() == null) hero.gameObject.AddComponent<HeroAudio>();
                _heroWithAudio = hero;
            }
            _enemyScan -= Time.deltaTime;
            if (_enemyScan <= 0f)
            {
                _enemyScan = 0.5f;
                var all = BrumaPx.Combat.EnemyBrain.All;
                for (int i = 0; i < all.Count; i++)
                    if (all[i] != null && all[i].GetComponent<EnemyAudio>() == null) all[i].gameObject.AddComponent<EnemyAudio>();
            }
            Vector3 pos = hero != null ? hero.position + Vector3.up * 1.5f : (_camera != null ? _camera.position : Vector3.zero);
            float yaw = _camera != null ? _camera.eulerAngles.y : 45f;
            _listener.SetPositionAndRotation(pos, Quaternion.Euler(0f, yaw, 0f));
        }

        // ------------------------------------------------------------------------------------------ one-shots

        void BuildPool()
        {
            _pool = new AudioSource[PoolSize];
            _poolLp = new AudioLowPassFilter[PoolSize];
            _poolStarted = new float[PoolSize];
            for (int i = 0; i < PoolSize; i++)
            {
                var go = new GameObject("OneShot " + i);
                go.transform.SetParent(transform, false);
                var s = go.AddComponent<AudioSource>();
                s.playOnAwake = false;
                s.dopplerLevel = 0f;
                s.rolloffMode = AudioRolloffMode.Linear;
                s.minDistance = 2.5f;
                s.maxDistance = 30f;
                s.spread = 60f;
                _pool[i] = s;
                _poolLp[i] = go.AddComponent<AudioLowPassFilter>();
                _poolLp[i].cutoffFrequency = 22000f;
                _poolLp[i].enabled = false;
            }
        }

        AudioSource TakeSource()
        {
            for (int k = 0; k < PoolSize; k++)
            {
                int i = (_next + k) % PoolSize;
                if (!_pool[i].isPlaying) { _next = (i + 1) % PoolSize; return Prep(i); }
            }
            // all busy: steal the one that started first
            int oldest = 0;
            for (int i = 1; i < PoolSize; i++) if (_poolStarted[i] < _poolStarted[oldest]) oldest = i;
            return Prep(oldest);
        }

        AudioSource Prep(int i)
        {
            _poolStarted[i] = Time.unscaledTime;
            _pool[i].Stop();
            _curLp = _poolLp[i];
            return _pool[i];
        }

        AudioLowPassFilter _curLp;

        /// <summary>The last one-shots played, newest last (for tests and debugging).</summary>
        public readonly System.Collections.Generic.List<string> Recent = new System.Collections.Generic.List<string>();

        /// <summary>
        /// Plays a sound once. key is a clip name or a base name with variants ("sfx_gota"). With a position the
        /// sound is placed in the world (heard from the hero); without one it is flat (interface, thunder).
        /// lowpass below 20000 muffles it (indoors, underground).
        /// </summary>
        public AudioSource Play(string key, Vector3? position = null, float volume = 1f, AudioChannel channel = AudioChannel.Efectos,
            float pitchJitter = 0.06f, float volumeJitter = 0.12f, float lowpass = 22000f)
        {
            if (Library == null) return null;
            var clip = Library.Pick(key);
            if (clip == null) { Debug.LogWarning("AudioManager: no hay sonido '" + key + "'."); return null; }
            return PlayClip(clip, position, volume, channel, pitchJitter, volumeJitter, lowpass);
        }

        public AudioSource PlayClip(AudioClip clip, Vector3? position = null, float volume = 1f, AudioChannel channel = AudioChannel.Efectos,
            float pitchJitter = 0.06f, float volumeJitter = 0.12f, float lowpass = 22000f)
        {
            if (clip == null || _pool == null) return null;
            var s = TakeSource();
            s.clip = clip;
            s.outputAudioMixerGroup = _groups[(int)channel];
            s.volume = Mathf.Clamp01(volume * (1f - Random.Range(0f, volumeJitter)));
            s.pitch = 1f + Random.Range(-pitchJitter, pitchJitter);
            s.loop = false;
            if (position.HasValue)
            {
                s.transform.position = position.Value;
                s.spatialBlend = 1f;
            }
            else
            {
                s.transform.localPosition = Vector3.zero;
                s.spatialBlend = 0f;
            }
            Recent.Add(clip.name);
            if (Recent.Count > 48) Recent.RemoveAt(0);
            _curLp.enabled = lowpass < 20000f;
            _curLp.cutoffFrequency = Mathf.Clamp(lowpass, 10f, 22000f);
            s.Play();
            return s;
        }

        /// <summary>A looping source the caller keeps (ambience layers, fires later on).</summary>
        public AudioSource CreateLoop(string key, AudioChannel channel, Transform parent, bool spatial)
        {
            var go = new GameObject("Loop " + key);
            go.transform.SetParent(parent != null ? parent : transform, false);
            var s = go.AddComponent<AudioSource>();
            s.clip = Library != null ? Library.Get(key) : null;
            s.outputAudioMixerGroup = _groups[(int)channel];
            s.loop = true;
            s.playOnAwake = false;
            s.volume = 0f;
            s.dopplerLevel = 0f;
            s.spatialBlend = spatial ? 1f : 0f;
            s.rolloffMode = AudioRolloffMode.Linear;
            s.minDistance = 2.5f;
            s.maxDistance = 25f;
            if (s.clip == null) Debug.LogWarning("AudioManager: no hay loop '" + key + "'.");
            return s;
        }
    }
}
