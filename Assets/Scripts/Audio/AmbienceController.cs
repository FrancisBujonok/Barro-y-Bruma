using BrumaPx.Atmosphere;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Audio
{
    /// <summary>
    /// Ambience in layers. Every quarter second it looks at the terrain around the hero (MapGrid), the hour, the
    /// weather and where the hero is (outdoors, inside a building, in a basement, in a cave), and sets a target
    /// volume for each looping layer; the layers glide towards their targets so nothing switches abruptly.
    /// Indoors and underground the outside layers are turned down and muffled with a low-pass filter.
    /// Thunder follows each lightning flash (DayNightWeather.Lightning) after the delay of the distance; in rain
    /// without a storm a far thunder rolls now and then. In caves, drops fall around the hero.
    /// </summary>
    public sealed class AmbienceController : MonoBehaviour
    {
        enum L { VientoSuave, VientoFuerte, BosqueDia, Noche, PantanoDia, PantanoNoche, BosqueMuerto, Rio, Lluvia, Tormenta, Cueva, Interior, Count }

        static readonly string[] Keys =
        {
            "amb_viento_suave", "amb_viento_fuerte", "amb_bosque_dia", "amb_noche", "amb_pantano_dia", "amb_pantano_noche",
            "amb_bosque_muerto", "amb_rio", "amb_lluvia", "amb_tormenta", "amb_cueva", "amb_interior"
        };

        // Loudness of each layer at full weight (the loops are all made at similar levels).
        static readonly float[] Gain = { 0.55f, 0.6f, 0.75f, 0.7f, 0.75f, 0.8f, 0.75f, 0.85f, 0.75f, 0.85f, 0.9f, 0.7f };

        // Layers that are "outside": turned down and muffled indoors.
        static readonly bool[] Outdoor = { true, true, true, true, true, true, true, true, true, true, false, false };

        const float SampleRadius = 12f;
        const float WaterRadius = 20f;

        AudioSource[] _src;
        AudioLowPassFilter[] _lp;
        readonly float[] _target = new float[(int)L.Count];
        readonly float[] _cur = new float[(int)L.Count];
        readonly float[] _terrain = new float[16];

        DayNightWeather _dnw;
        float _findTimer;
        float _sampleTimer;
        float _water;
        float _rain, _storm, _fog;
        float _cutoff = 22000f, _cutoffTarget = 22000f;
        float _outdoorMul = 1f;
        Place _place;

        float _thunderAt = -1f;
        float _farThunderTimer = 60f;
        float _dripTimer = 2f;

        enum Place { Outside, Building, Basement, Cave }

        /// <summary>
        /// Fixed layer levels by key (amb_lluvia: 0.8, ...), for places with no hero such as the start menu. While set,
        /// the terrain, hour and weather are not looked at; set to null to give the world back.
        /// </summary>
        public static System.Collections.Generic.Dictionary<string, float> Override;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Override = null; }

        /// <summary>For tests and the debug HUD: current volume of each layer.</summary>
        public float Level(int layer) { return _cur[layer]; }
        public string PlaceName { get { return _place.ToString(); } }

        void Start()
        {
            var am = AudioManager.Instance;
            if (am == null) { enabled = false; return; }
            int n = (int)L.Count;
            _src = new AudioSource[n];
            _lp = new AudioLowPassFilter[n];
            for (int i = 0; i < n; i++)
            {
                var s = am.CreateLoop(Keys[i], AudioChannel.Ambiente, transform, false);
                if (s.clip != null)
                {
                    s.Play();
                    s.time = Random.Range(0f, s.clip.length * 0.95f);     // layers never line up the same way
                    s.Pause();
                }
                _src[i] = s;
                if (Outdoor[i])
                {
                    _lp[i] = s.gameObject.AddComponent<AudioLowPassFilter>();
                    _lp[i].cutoffFrequency = 22000f;
                }
            }
            DayNightWeather.Lightning += OnLightning;
        }

        void OnDestroy() { DayNightWeather.Lightning -= OnLightning; }

        void Update()
        {
            float dt = Time.deltaTime;
            if (_dnw == null)
            {
                _findTimer -= dt;
                if (_findTimer <= 0f) { _dnw = FindFirstObjectByType<DayNightWeather>(); _findTimer = 2f; }
            }

            _sampleTimer -= dt;
            if (_sampleTimer <= 0f)
            {
                _sampleTimer = 0.25f;
                Sample();
                ComputeTargets();
            }

            // weather glides in over a few seconds (like the picture does)
            float wk = 1f - Mathf.Exp(-dt / 4f);
            WeatherType w = _dnw != null ? _dnw.weather : WeatherType.Clear;
            _rain = Mathf.Lerp(_rain, w == WeatherType.Rain ? 1f : (w == WeatherType.Storm ? 0.5f : 0f), wk);
            _storm = Mathf.Lerp(_storm, w == WeatherType.Storm ? 1f : 0f, wk);
            _fog = Mathf.Lerp(_fog, w == WeatherType.Fog ? 1f : 0f, wk);

            // place changes (door, hatch, cave mouth) glide faster than terrain changes
            float ck = 1f - Mathf.Exp(-dt / 0.35f);
            _cutoff = Mathf.Exp(Mathf.Lerp(Mathf.Log(_cutoff), Mathf.Log(_cutoffTarget), ck));

            for (int i = 0; i < _src.Length; i++)
            {
                var s = _src[i];
                if (s == null || s.clip == null) continue;
                float rate = (i == (int)L.Interior || i == (int)L.Cueva) ? 1.4f : 0.5f;
                _cur[i] = Mathf.MoveTowards(_cur[i], _target[i], dt * rate);
                s.volume = _cur[i] * Gain[i];
                if (_lp[i] != null) _lp[i].cutoffFrequency = _cutoff;
                if (_cur[i] <= 0.0005f) { if (s.isPlaying) s.Pause(); }
                else if (!s.isPlaying) s.UnPause();
            }

            Thunder(dt, w);
            Drips(dt);
        }

        // ------------------------------------------------------------------------------------------ what's around

        void Sample()
        {
            for (int i = 0; i < _terrain.Length; i++) _terrain[i] = 0f;
            _place = Place.Outside;
            var hero = DioramaHeroCache.Hero;
            if (hero == null || !MapGrid.Loaded) return;
            Vector3 p = hero.position;

            if (Underground.Current != null) _place = Place.Basement;
            else if (DayNightWeather.CaveDarknessTarget > 0.5f) _place = Place.Cave;
            else
            {
                var all = Building.All;
                for (int i = 0; i < all.Count; i++)
                    if (all[i] != null && all[i].HeroInside && HasRoof(all[i])) { _place = Place.Building; break; }
            }

            // terrain mix: cells in a circle, nearer ones count more
            float total = 0f;
            const float step = 3f;
            for (float dz = -SampleRadius; dz <= SampleRadius; dz += step)
            {
                for (float dx = -SampleRadius; dx <= SampleRadius; dx += step)
                {
                    float d = Mathf.Sqrt(dx * dx + dz * dz);
                    if (d > SampleRadius) continue;
                    float wgt = 1f - d / (SampleRadius + step);
                    int id = MapGrid.IdAtWorld(p.x + dx, p.z + dz);
                    if (id >= 0 && id < _terrain.Length) { _terrain[id] += wgt; total += wgt; }
                }
            }
            if (total > 0f) for (int i = 0; i < _terrain.Length; i++) _terrain[i] /= total;

            // nearest water (river, lake, or a deck over it)
            int c0 = MapGrid.ColOf(p.x), r0 = MapGrid.RowOf(p.z);
            int reach = Mathf.CeilToInt(WaterRadius / MapGrid.Cell);
            float best = float.MaxValue;
            for (int dr = -reach; dr <= reach; dr++)
            {
                for (int dc = -reach; dc <= reach; dc++)
                {
                    byte id = MapGrid.IdAt(c0 + dc, r0 + dr);
                    if (id != 4 && id != MapGrid.WaterDeckId) continue;
                    float dx = MapGrid.CellX(c0 + dc) - p.x, dz = MapGrid.CellZ(r0 + dr) - p.z;
                    float d = Mathf.Sqrt(dx * dx + dz * dz) - MapGrid.Cell * 0.5f;
                    if (d < best) best = d;
                }
            }
            _water = best == float.MaxValue ? 0f : Mathf.Pow(Mathf.Clamp01(1f - best / WaterRadius), 1.6f);
            if (MapGrid.IdAtWorld(p.x, p.z) == MapGrid.WaterDeckId) _water = 1f;
        }

        // A bridge or a pier is a Building too, but without a roof it is still outdoors.
        readonly System.Collections.Generic.Dictionary<Building, bool> _roofed = new System.Collections.Generic.Dictionary<Building, bool>();

        bool HasRoof(Building b)
        {
            bool r;
            if (_roofed.TryGetValue(b, out r)) return r;
            r = false;
            foreach (var piece in b.pieces) if (piece != null && piece.role == "roof") { r = true; break; }
            _roofed[b] = r;
            return r;
        }

        static float Smooth(float a, float b, float x) { float t = Mathf.Clamp01((x - a) / (b - a)); return t * t * (3f - 2f * t); }

        void ComputeTargets()
        {
            if (Override != null)
            {
                for (int i = 0; i < _target.Length; i++)
                {
                    float v;
                    _target[i] = Override.TryGetValue(Keys[i], out v) ? v : 0f;
                }
                _cutoffTarget = 22000f;
                return;
            }
            float hour = _dnw != null ? _dnw.timeOfDay : 12f;
            float day = Smooth(5.5f, 7f, hour) * (1f - Smooth(19f, 20.5f, hour));
            float night = 1f - day;

            float[] t = _terrain;
            float open = t[0] + t[6] + t[5] * 0.6f + t[9] + t[7] + t[8] + t[10] * 0.6f;
            float forest = t[1];
            float dead = t[2];
            float swamp = t[3];
            float village = t[10];
            float calm = 1f - 0.5f * _fog;          // fog comes with still air
            float dry = 1f - _rain;

            var g = _target;
            g[(int)L.VientoSuave] = (0.45f + 0.55f * Mathf.Clamp01(open + dead)) * calm;
            g[(int)L.VientoFuerte] = Mathf.Clamp01(open * 0.75f * (1f - 0.6f * forest) * (1f - 0.7f * _fog) + _storm * 0.6f);
            g[(int)L.BosqueDia] = forest * day * (1f - 0.85f * _rain) * (1f - 0.4f * _fog);
            g[(int)L.Noche] = Mathf.Clamp01(open + forest + village) * night * (1f - 0.8f * _rain);
            g[(int)L.PantanoDia] = swamp * day * (1f - 0.6f * _rain);
            g[(int)L.PantanoNoche] = swamp * night * (1f - 0.3f * _rain);   // frogs don't mind the rain
            g[(int)L.BosqueMuerto] = Mathf.Clamp01(dead + swamp * 0.3f) * (0.6f + 0.4f * dry);
            g[(int)L.Rio] = _water;
            g[(int)L.Lluvia] = _rain;
            g[(int)L.Tormenta] = _storm;
            g[(int)L.Cueva] = 0f;
            g[(int)L.Interior] = 0f;

            switch (_place)
            {
                case Place.Building:
                    _outdoorMul = 0.4f; _cutoffTarget = 900f;
                    g[(int)L.Interior] = 1f;
                    break;
                case Place.Basement:
                    _outdoorMul = 0.08f; _cutoffTarget = 450f;
                    g[(int)L.Interior] = 0.8f;
                    g[(int)L.Cueva] = 0.35f;
                    break;
                case Place.Cave:
                    _outdoorMul = 0.07f; _cutoffTarget = 600f;
                    g[(int)L.Cueva] = 1f;
                    break;
                default:
                    _outdoorMul = 1f; _cutoffTarget = 22000f;
                    break;
            }
            for (int i = 0; i < g.Length; i++)
            {
                if (!Outdoor[i]) continue;
                float m = _outdoorMul;
                // rain on the roof still sounds clearly from inside a house
                if (_place == Place.Building && (i == (int)L.Lluvia || i == (int)L.Tormenta)) m = 0.75f;
                g[i] *= m;
            }
        }

        // ------------------------------------------------------------------------------------------ one-shots

        void OnLightning()
        {
            // the thunder comes a little after the flash, as if the strike were a few hundred metres away
            if (_thunderAt < 0f) _thunderAt = Time.time + Random.Range(0.25f, 2.4f);
        }

        void Thunder(float dt, WeatherType w)
        {
            var am = AudioManager.Instance;
            if (_thunderAt > 0f && Time.time >= _thunderAt)
            {
                _thunderAt = -1f;
                am.Play("sfx_trueno", null, 0.95f * ThunderMul(), AudioChannel.Ambiente, 0.08f, 0.15f, ThunderCutoff());
            }
            if (w == WeatherType.Rain)
            {
                _farThunderTimer -= dt;
                if (_farThunderTimer <= 0f)
                {
                    _farThunderTimer = Random.Range(40f, 90f);
                    am.Play("sfx_trueno", null, 0.4f * ThunderMul(), AudioChannel.Ambiente, 0.1f, 0.2f, Mathf.Min(1500f, ThunderCutoff()));
                }
            }
        }

        float ThunderMul()
        {
            switch (_place)
            {
                case Place.Building: return 0.7f;
                case Place.Basement: return 0.3f;
                case Place.Cave: return 0.25f;
                default: return 1f;
            }
        }

        float ThunderCutoff() { return _place == Place.Outside ? 22000f : Mathf.Max(350f, _cutoffTarget); }

        void Drips(float dt)
        {
            if (_place != Place.Cave && _place != Place.Basement) return;
            _dripTimer -= dt;
            if (_dripTimer > 0f) return;
            bool cave = _place == Place.Cave;
            _dripTimer = cave ? Random.Range(1.8f, 5f) : Random.Range(5f, 12f);
            var hero = DioramaHeroCache.Hero;
            if (hero == null) return;
            Vector2 off = Random.insideUnitCircle.normalized * Random.Range(2.5f, 9f);
            Vector3 pos = hero.position + new Vector3(off.x, 2.5f, off.y);
            AudioManager.Instance.Play("sfx_gota", pos, cave ? 0.7f : 0.45f, AudioChannel.Ambiente, 0.18f, 0.3f);
        }
    }
}
