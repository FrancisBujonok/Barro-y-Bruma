using BrumaPx.Combat;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Audio
{
    /// <summary>
    /// The one exception to the Souls silence: the fight with the Rey Sapo has music.
    /// - Starts when the toad wakes and goes for the hero (chasing, attacking or searching) with the hero near.
    /// - Two layers play in step: the base, and the fury, which comes in when the toad drops under half its life.
    /// - The toad dies: the loop stops at once and the closing plays. The hero dies, runs off or the toad goes back
    ///   to sleep: the loop fades out.
    /// While it plays, MusicDirector stays silent (Active).
    /// </summary>
    public sealed class BossMusic : MonoBehaviour
    {
        public string bossProfile = "ReySapo";
        public string baseKey = "mus_jefe_sapo";
        public string furyKey = "mus_jefe_sapo_furia";
        public string endKey = "mus_jefe_sapo_fin";
        [Range(0f, 1f)] public float volume = 0.75f;
        [Tooltip("The hero this close to the boss (metres) for the music to start; it stops beyond the second value.")]
        public Vector2 range = new Vector2(30f, 45f);
        public float fadeIn = 1.5f, fadeOut = 4f, furyFade = 3f;
        [Range(0f, 1f)] public float furyBelow = 0.5f;

        /// <summary>True while the boss music plays (MusicDirector keeps quiet).</summary>
        public static bool Active { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Active = false; }

        AudioSource _base, _fury, _end;
        EnemyBrain _boss;
        Health _bossHp;
        float _scan;
        float _gain, _furyGain;
        bool _on, _fading, _endPlayed;

        /// <summary>For tests.</summary>
        public string State
        {
            get { return !_on ? "off" : (_fading ? "fading" : "playing") + " fury " + _furyGain.ToString("0.00"); }
        }

        void Start()
        {
            var am = AudioManager.Instance;
            _base = NewSource(am, true);
            _fury = NewSource(am, true);
            _end = NewSource(am, false);
        }

        AudioSource NewSource(AudioManager am, bool loop)
        {
            var s = gameObject.AddComponent<AudioSource>();
            s.playOnAwake = false;
            s.loop = loop;
            s.spatialBlend = 0f;
            s.volume = 0f;
            if (am != null) s.outputAudioMixerGroup = am.Group(AudioChannel.Musica);
            return s;
        }

        void OnDisable() { Active = false; }

        void Update()
        {
            float dt = Time.deltaTime;
            _scan -= dt;
            if (_scan <= 0f) { _scan = 0.25f; FindBoss(); }

            var hero = DioramaHeroCache.Hero;
            bool heroDead = false;
            float dist = 1e9f;
            if (hero != null)
            {
                var hp = hero.GetComponent<Health>();
                heroDead = hp != null && hp.IsDead;
                if (_boss != null) dist = Vector3.Distance(hero.position, _boss.transform.position);
            }
            bool bossDead = _boss != null && (_boss.Current == EnemyBrain.State.Dead || (_bossHp != null && _bossHp.IsDead));
            bool hunting = _boss != null && !_boss.Dormant && !bossDead &&
                           (_boss.Current == EnemyBrain.State.Chase || _boss.Current == EnemyBrain.State.Attack || _boss.Current == EnemyBrain.State.Search);

            if (!_on)
            {
                if (hunting && !heroDead && dist < range.x) Begin();
                else if (!bossDead) _endPlayed = false;
            }
            else
            {
                if (bossDead) { Finish(); return; }
                if (!_fading && (heroDead || dist > range.y || !hunting && (_boss == null || _boss.Dormant || _boss.Current == EnemyBrain.State.Idle)))
                    _fading = true;
                if (_fading)
                {
                    _gain -= dt / (heroDead ? 2f : fadeOut);
                    if (hunting && !heroDead && dist < range.x) _fading = false;     // came back before it was gone
                    if (_gain <= 0f) { Stop(); return; }
                }
                else _gain = Mathf.Min(1f, _gain + dt / fadeIn);

                float furyTarget = _bossHp != null && _bossHp.Current <= _bossHp.max * furyBelow ? 1f : 0f;
                _furyGain = Mathf.MoveTowards(_furyGain, furyTarget, dt / furyFade);
                _base.volume = volume * _gain;
                _fury.volume = volume * _gain * _furyGain;
                // keep the layers in step (a stream can drift a few samples)
                if (Mathf.Abs(_fury.timeSamples - _base.timeSamples) > 2048) _fury.timeSamples = _base.timeSamples;
            }
        }

        void FindBoss()
        {
            if (_boss != null && _boss.gameObject.activeInHierarchy) return;
            _boss = null;
            _bossHp = null;
            var all = EnemyBrain.All;
            for (int i = 0; i < all.Count; i++)
            {
                var b = all[i];
                if (b != null && b.profile != null && b.profile.name == bossProfile)
                {
                    _boss = b;
                    _bossHp = b.GetComponent<Health>();
                    return;
                }
            }
        }

        void Begin()
        {
            var am = AudioManager.Instance;
            if (am == null || am.Library == null) return;
            var b = am.Library.Get(baseKey);
            if (b == null) return;
            _base.clip = b;
            _fury.clip = am.Library.Get(furyKey);
            _base.timeSamples = 0;
            _base.Play();
            if (_fury.clip != null) { _fury.timeSamples = 0; _fury.Play(); }
            _gain = 0f;
            _furyGain = 0f;
            _on = true;
            _fading = false;
            Active = true;
        }

        void Stop()
        {
            _base.Stop();
            _fury.Stop();
            _base.volume = _fury.volume = 0f;
            _on = false;
            _fading = false;
            Active = false;
        }

        void Finish()
        {
            Stop();
            if (_endPlayed) return;
            _endPlayed = true;
            var am = AudioManager.Instance;
            var clip = am != null && am.Library != null ? am.Library.Get(endKey) : null;
            if (clip == null) return;
            _end.clip = clip;
            _end.volume = volume;
            _end.Play();
        }
    }
}
