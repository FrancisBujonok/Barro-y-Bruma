using System;
using BrumaPx.Audio;
using BrumaPx.Combat;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Player
{
    /// <summary>
    /// Something that keeps the hero's hands busy for a few seconds: digging up a grave, picking a lock. The world
    /// goes on meanwhile. Walking away, a blow or opening a window stops it, and nothing is done. The line at the
    /// bottom of the screen says how far along it is.
    /// </summary>
    [DefaultExecutionOrder(500)]             // after the world's prompts, so its line is the one that stays
    [DisallowMultipleComponent]
    public sealed class HeroTask : MonoBehaviour
    {
        static HeroTask _instance;

        /// <summary>He is at it: nothing else answers to the interact key.</summary>
        public static bool Busy { get { return _instance != null && _instance._done != null; } }

        HeroCombat _combat;
        Health _health;
        Action _done;
        string _text, _sound;
        float _total, _left, _noise, _tick, _lastHp;
        int _startFrame;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _instance = null; }

        /// <summary>Starts it. noise: how far it is heard, every beat (0 = silent). sound: key of the library, or null.</summary>
        public static bool Begin(string text, float seconds, float noise, string sound, Action done)
        {
            var hero = DioramaHeroCache.Hero;
            if (hero == null || done == null || Busy || Inventory.MenuOpen) return false;
            var t = hero.GetComponent<HeroTask>();
            if (t == null) t = hero.gameObject.AddComponent<HeroTask>();
            return t.StartTask(text, seconds, noise, sound, done);
        }

        void Awake()
        {
            _instance = this;
            _combat = GetComponent<HeroCombat>();
            _health = GetComponent<Health>();
        }

        void OnDestroy() { if (_instance == this) _instance = null; }

        void OnDisable() { if (_done != null) Stop(); }

        bool StartTask(string text, float seconds, float noise, string sound, Action done)
        {
            if (_combat != null && !_combat.CanAct) return false;
            _text = text;
            _total = _left = Mathf.Max(0.1f, seconds);
            _noise = noise;
            _sound = sound;
            _tick = 0f;
            _done = done;
            _lastHp = _health != null ? _health.Current : 0f;
            _startFrame = Time.frameCount;
            if (_combat != null) _combat.InputLocked = true;
            return true;
        }

        void Stop()
        {
            _done = null;
            if (_combat != null && !Inventory.MenuOpen) _combat.InputLocked = false;
        }

        void Update()
        {
            if (_done == null) return;
            bool hurt = _health != null && (_health.IsDead || _health.Current < _lastHp - 0.01f);
            bool walks = Time.frameCount > _startFrame && DioramaInput.Move().sqrMagnitude > 0.2f;
            if (hurt || walks || Inventory.MenuOpen) { Stop(); return; }
            if (_health != null) _lastHp = _health.Current;

            _tick -= Time.deltaTime;
            if (_tick <= 0f)
            {
                _tick = 0.7f;
                if (_noise > 0f) NoiseBus.Emit(transform.position, _noise);
                var am = AudioManager.Instance;
                if (am != null && !string.IsNullOrEmpty(_sound)) am.Play(_sound, transform.position, 0.8f, AudioChannel.Efectos, 0.08f, 0.05f);
            }

            _left -= Time.deltaTime;
            if (_left <= 0f)
            {
                var done = _done;
                Stop();
                done();
                return;
            }
            MapLoot.SetPrompt(_text + "  " + Mathf.FloorToInt((1f - _left / _total) * 100f) + " %");
        }
    }
}
