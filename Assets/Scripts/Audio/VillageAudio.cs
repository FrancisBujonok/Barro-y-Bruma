using System.Collections.Generic;
using BrumaPx.Atmosphere;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Audio
{
    /// <summary>
    /// Life in Cenizal, sparse because of the plague: sounds placed around the square while the hero is near and
    /// outdoors. By day: hens by the houses, the smith's hammer, the well now and then, the cock at dawn and a dog far
    /// off. At night: the dog and a loose shutter the wind slams. In rain people stay in: no hens, no smith, no well.
    /// The square is the middle of the village houses (Building ids starting with "Casa").
    /// </summary>
    public sealed class VillageAudio : MonoBehaviour
    {
        public float radius = 60f;
        public Vector2 henEvery = new Vector2(7f, 15f);
        public Vector2 smithEvery = new Vector2(10f, 22f);
        public Vector2 wellEvery = new Vector2(45f, 90f);
        public Vector2 dogEvery = new Vector2(40f, 100f);
        public Vector2 shutterEvery = new Vector2(25f, 60f);

        readonly List<Vector3> _houses = new List<Vector3>();
        Vector3 _square;
        Vector3 _forge;
        bool _known;
        float _scan;
        float _hen, _smith, _well, _dog, _shutter;
        int _roosterDay = -1;
        DayNightWeather _dnw;

        /// <summary>For tests: whether the village is in earshot, and where its square is.</summary>
        public bool Near { get; private set; }
        public Vector3 Square { get { return _square; } }

        void Start()
        {
            _hen = Random.Range(2f, 5f);
            _smith = Random.Range(3f, 8f);
            _well = Random.Range(15f, 30f);
            _dog = Random.Range(10f, 30f);
            _shutter = Random.Range(8f, 20f);
        }

        void Update()
        {
            _scan -= Time.deltaTime;
            if (_scan <= 0f) { _scan = 2f; Scan(); }
            var hero = DioramaHeroCache.Hero;
            var am = AudioManager.Instance;
            if (!_known || hero == null || am == null) { Near = false; return; }
            bool outside = Underground.Current == null && DayNightWeather.CaveDarknessTarget < 0.5f;
            Near = outside && (hero.position - _square).sqrMagnitude < radius * radius;
            if (!Near) return;

            float dt = Time.deltaTime;
            float hour = _dnw != null ? _dnw.timeOfDay : 12f;
            var w = _dnw != null ? _dnw.weather : WeatherType.Clear;
            bool wet = w == WeatherType.Rain || w == WeatherType.Storm;
            bool day = hour >= 6f && hour < 19.5f;
            // inside a house: everything outside is muffled
            bool indoors = false;
            var all = Building.All;
            for (int i = 0; i < all.Count; i++) if (all[i] != null && all[i].HeroInside) { indoors = true; break; }
            float lp = indoors ? 900f : 22000f;
            float vol = indoors ? 0.5f : 1f;

            if (day && !wet)
            {
                if ((_hen -= dt) <= 0f)
                {
                    _hen = Random.Range(henEvery.x, henEvery.y);
                    am.Play("sfx_gallina", NearHouse(3f, 6f), 0.55f * vol, AudioChannel.Ambiente, 0.1f, 0.2f, lp);
                }
                if ((_smith -= dt) <= 0f)
                {
                    _smith = Random.Range(smithEvery.x, smithEvery.y);
                    am.Play("sfx_yunque", _forge, 0.6f * vol, AudioChannel.Ambiente, 0.03f, 0.15f, lp);
                }
                if ((_well -= dt) <= 0f)
                {
                    _well = Random.Range(wellEvery.x, wellEvery.y);
                    am.Play("sfx_pozo", _square, 0.6f * vol, AudioChannel.Ambiente, 0.04f, 0.1f, lp);
                }
            }
            // the cock, once each morning
            int dayIndex = Mathf.FloorToInt(Time.time / 600f);     // a game day is not counted yet: one crow per stretch of play
            if (hour >= 5.5f && hour < 8f && _roosterDay != dayIndex && !wet)
            {
                _roosterDay = dayIndex;
                am.Play("sfx_gallo", NearHouse(4f, 8f), 0.7f * vol, AudioChannel.Ambiente, 0.03f, 0.1f, lp);
            }
            if ((_dog -= dt) <= 0f)
            {
                _dog = Random.Range(dogEvery.x, dogEvery.y) * (day ? 1f : 0.6f);
                // far beyond the houses: flat and muffled
                am.Play("sfx_perro", null, (day ? 0.3f : 0.4f) * vol, AudioChannel.Ambiente, 0.06f, 0.2f, Mathf.Min(lp, 2500f));
            }
            if (!day || w == WeatherType.Storm)
            {
                if ((_shutter -= dt) <= 0f)
                {
                    _shutter = Random.Range(shutterEvery.x, shutterEvery.y) * (w == WeatherType.Storm ? 0.5f : 1f);
                    am.Play("sfx_postigo", NearHouse(0f, 1f), 0.55f * vol, AudioChannel.Ambiente, 0.08f, 0.2f, lp);
                }
            }
        }

        Vector3 NearHouse(float min, float max)
        {
            if (_houses.Count == 0) return _square;
            var h = _houses[Random.Range(0, _houses.Count)];
            float a = Random.Range(0f, Mathf.PI * 2f), d = Random.Range(min, max);
            return h + new Vector3(Mathf.Cos(a) * d, 0.5f, Mathf.Sin(a) * d);
        }

        void Scan()
        {
            if (_dnw == null) _dnw = FindFirstObjectByType<DayNightWeather>();
            _houses.Clear();
            Vector3 sum = Vector3.zero;
            float east = -1e9f;
            var all = Building.All;
            for (int i = 0; i < all.Count; i++)
            {
                var b = all[i];
                if (b == null || b.id == null || !b.id.StartsWith("Casa")) continue;
                var p = b.transform.position;
                _houses.Add(p);
                sum += p;
                if (p.x > east) { east = p.x; _forge = p + new Vector3(2f, 1f, -3f); }
            }
            if (_houses.Count > 0)
            {
                _square = sum / _houses.Count;
                _known = true;
            }
            // houses only exist while their chunks are loaded; keep the last known square
        }
    }
}
