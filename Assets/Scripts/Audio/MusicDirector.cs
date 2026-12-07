using BrumaPx.Atmosphere;
using BrumaPx.Combat;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Audio
{
    /// <summary>
    /// Music the Souls way: almost always silence, only the ambience. Now and then one piece plays once, fading in
    /// and out, and the silence comes back for minutes.
    /// - The piece depends on where the hero is: Cenizal (village), ruins and chapels, the swamp and dead forest
    ///   (also any open ground at night), or forest and plain by day.
    /// - A long timer starts a piece: the first after a few minutes of play, then every 5 to 9 minutes.
    /// - Arriving at a marked place (Cenizal, a chapel, ruins) can play its theme at once, at most every 15 minutes.
    /// - Never during a fight (the Rey Sapo has its own music: BossMusic), in the cave, underground or while the
    ///   hero is down: a piece that is playing fades
    ///   out in 3 s, and the timer waits.
    /// </summary>
    public sealed class MusicDirector : MonoBehaviour
    {
        public enum Zone { Bosque, Marisma, Ruinas, Aldea }

        static readonly string[] Tracks = { "mus_bosque", "mus_marisma", "mus_capilla", "mus_cenizal" };

        [Tooltip("Silence before the first piece (seconds, min-max).")]
        public Vector2 firstSilence = new Vector2(150f, 240f);
        [Tooltip("Silence between pieces (seconds, min-max).")]
        public Vector2 silence = new Vector2(300f, 540f);
        [Tooltip("A place's theme does not repeat on arrival before this many seconds.")]
        public float arrivalCooldown = 900f;
        public float volume = 0.7f;
        public float fadeIn = 6f, fadeOut = 8f, dangerFade = 3f;

        AudioSource _src;
        float _silenceLeft;
        float _zoneTimer;
        float _fade;            // 0..1 gain of the fade
        bool _playing, _fadingOut;
        Zone _zone, _lastZone;
        bool _zoneKnown;
        readonly float[] _lastArrival = { -9999f, -9999f, -9999f, -9999f };
        float _lastEnd = -9999f;
        float _arrivalAt = -1f;
        DayNightWeather _sky;

        public Zone CurrentZone { get { return _zone; } }
        public string State { get { return _playing ? (_fadingOut ? "fading" : "playing " + (_src.clip != null ? _src.clip.name : "?")) : "silence " + Mathf.CeilToInt(_silenceLeft) + " s"; } }
        public bool Blocked { get; private set; }

        /// <summary>
        /// While true (the start menu has its own music) nothing plays and the silence does not run. When it goes
        /// back to false the first silence starts over, as at the start of a game.
        /// </summary>
        public static bool Suspended;
        bool _wasSuspended;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Suspended = false; }

        void Start()
        {
            var am = AudioManager.Instance;
            _src = gameObject.AddComponent<AudioSource>();
            _src.playOnAwake = false;
            _src.loop = false;
            _src.spatialBlend = 0f;
            _src.volume = 0f;
            if (am != null) _src.outputAudioMixerGroup = am.Group(AudioChannel.Musica);
            _silenceLeft = Random.Range(firstSilence.x, firstSilence.y);
        }

        /// <summary>For tests: play the piece of the current zone now.</summary>
        public void PlayNow() { StartPiece(_zone); }

        /// <summary>For tests: how much silence is left before the timer starts a piece.</summary>
        public float SilenceLeft { get { return _silenceLeft; } set { _silenceLeft = value; } }

        void Update()
        {
            float dt = Time.deltaTime;
            if (Suspended)
            {
                if (_playing) EndPiece();
                _wasSuspended = true;
                return;
            }
            if (_wasSuspended)
            {
                _wasSuspended = false;
                _silenceLeft = Random.Range(firstSilence.x, firstSilence.y);
                _zoneKnown = false;
                _arrivalAt = -1f;
            }
            _zoneTimer -= dt;
            if (_zoneTimer <= 0f)
            {
                _zoneTimer = 1f;
                Blocked = IsBlocked();
                Zone z = ComputeZone();
                if (!_zoneKnown) { _zone = _lastZone = z; _zoneKnown = true; }
                else if (z != _zone)
                {
                    _zone = z;
                    // arriving at a marked place: its theme, if it has not played lately
                    if ((z == Zone.Aldea || z == Zone.Ruinas) && Time.time - _lastArrival[(int)z] > arrivalCooldown)
                        _arrivalAt = Time.time + 3f;
                }
            }

            if (_playing) TickPlaying(dt);
            else
            {
                if (Blocked) { _arrivalAt = -1f; return; }
                if (_arrivalAt > 0f && Time.time >= _arrivalAt && Time.time - _lastEnd > 60f)
                {
                    _arrivalAt = -1f;
                    if (_zone == Zone.Aldea || _zone == Zone.Ruinas) { _lastArrival[(int)_zone] = Time.time; StartPiece(_zone); return; }
                }
                _silenceLeft -= dt;
                if (_silenceLeft <= 0f) StartPiece(_zone);
            }
        }

        void StartPiece(Zone z)
        {
            var am = AudioManager.Instance;
            var clip = am != null && am.Library != null ? am.Library.Get(Tracks[(int)z]) : null;
            if (clip == null) { _silenceLeft = 30f; return; }
            _src.clip = clip;
            _src.time = 0f;
            _src.volume = 0f;
            _src.Play();
            _fade = 0f;
            _playing = true;
            _fadingOut = false;
            _lastZone = z;
        }

        void TickPlaying(float dt)
        {
            if (!_src.isPlaying && !_fadingOut) { EndPiece(); return; }
            float left = _src.clip != null ? _src.clip.length - _src.time : 0f;
            if (Blocked || left < fadeOut) _fadingOut = true;
            if (_fadingOut)
            {
                float rate = Blocked ? 1f / dangerFade : 1f / fadeOut;
                _fade -= dt * rate;
                if (_fade <= 0f || !_src.isPlaying) { EndPiece(); return; }
            }
            else _fade = Mathf.Min(1f, _fade + dt / fadeIn);
            _src.volume = volume * _fade * _fade;     // gentler at the start of the fade
        }

        void EndPiece()
        {
            _src.Stop();
            _src.volume = 0f;
            _playing = false;
            _fadingOut = false;
            _lastEnd = Time.time;
            _silenceLeft = Random.Range(silence.x, silence.y);
        }

        // ------------------------------------------------------------------------------------------ where and when

        bool IsBlocked()
        {
            if (BossMusic.Active) return true;      // the boss fight has its own music
            if (Underground.Current != null || DayNightWeather.CaveDarknessTarget > 0.5f) return true;
            var hero = DioramaHeroCache.Hero;
            if (hero == null) return true;
            var hp = hero.GetComponent<Health>();
            if (hp != null && hp.IsDead) return true;
            Vector3 p = hero.position;
            var all = EnemyBrain.All;
            for (int i = 0; i < all.Count; i++)
            {
                var b = all[i];
                if (b == null) continue;
                var st = b.Current;
                if (st != EnemyBrain.State.Chase && st != EnemyBrain.State.Attack && st != EnemyBrain.State.Search) continue;
                if ((b.transform.position - p).sqrMagnitude < 28f * 28f) return true;
            }
            return false;
        }

        Zone ComputeZone()
        {
            var hero = DioramaHeroCache.Hero;
            if (hero == null || !MapGrid.Loaded) return _zone;
            Vector3 p = hero.position;

            // chapels and the ruined tower count as ruins even on other ground
            var all = Building.All;
            for (int i = 0; i < all.Count; i++)
            {
                var b = all[i];
                if (b == null || b.id == null) continue;
                if ((b.id.Contains("Capilla") || b.id.Contains("Torre")) && (b.transform.position - p).sqrMagnitude < 18f * 18f) return Zone.Ruinas;
            }

            float village = 0f, ruins = 0f, swamp = 0f, total = 0f;
            const float R = 10f, step = 2.5f;
            for (float dz = -R; dz <= R; dz += step)
                for (float dx = -R; dx <= R; dx += step)
                {
                    if (dx * dx + dz * dz > R * R) continue;
                    int id = MapGrid.IdAtWorld(p.x + dx, p.z + dz);
                    total += 1f;
                    if (id == 10) village += 1f;
                    else if (id == 9) ruins += 1f;
                    else if (id == 3 || id == 2) swamp += 1f;
                }
            if (total <= 0f) return _zone;
            if (village / total > 0.3f) return Zone.Aldea;
            if (ruins / total > 0.25f) return Zone.Ruinas;
            if (swamp / total > 0.35f) return Zone.Marisma;
            if (_sky == null) _sky = FindFirstObjectByType<DayNightWeather>();
            float h = _sky != null ? _sky.timeOfDay : 12f;
            if (h < 6f || h >= 20f) return Zone.Marisma;      // night outdoors: the darker piece
            return Zone.Bosque;
        }
    }
}
