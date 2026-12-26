using System.Collections.Generic;
using BrumaPx.Combat;
using BrumaPx.Player;
using BrumaPx.Save;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// The first steps of a game (2026-12-25). At the start of a new game it shows the guide (ControlsWindow);
    /// later, the first time each thing is needed, a small tag at the top names its key: rolling and the guard when
    /// an enemy comes, the botica when something goes into the bag, the body when the Bruma or a wound gets in,
    /// resting at a refuge, the belt after a blow, the notebook when something was written. Each one only once per
    /// game (flags "guia_vista" and "ayuda.*" in ChapterState, saved with the game). PixelHud adds it and draws
    /// the tag (DrawHint).
    /// </summary>
    public sealed class FirstSteps : MonoBehaviour
    {
        public sealed class Hint
        {
            public string id;
            public string[] keys;
            public string[] words;
            public float shownAt;
            public float Age { get { return Time.unscaledTime - shownAt; } }
        }

        public const string GuideFlag = "guia_vista";
        const float HintSeconds = 7f, Gap = 1.5f;

        static FirstSteps _instance;

        /// <summary>The tag on screen now, or null.</summary>
        public static Hint Current { get { return _instance != null ? _instance._current : null; } }

        Hint _current;
        float _until, _nextAt, _check, _since;
        int _bagCount = -1;
        bool _guideChecked;
        HeroCombat _combat;
        Health _health;
        HeroBody _body;
        Inventory _inv;
        readonly Queue<string> _queue = new Queue<string>();

        void Awake() { _instance = this; }
        void OnDestroy() { if (_instance == this) _instance = null; }

        void Start()
        {
            _combat = FindFirstObjectByType<HeroCombat>();
            if (_combat == null) { enabled = false; return; }
            _health = _combat.health != null ? _combat.health : _combat.GetComponent<Health>();
            _body = _combat.GetComponent<HeroBody>();
            _inv = _combat.GetComponent<Inventory>();
        }

        bool Busy()
        {
            if (Inventory.MenuOpen || ControlsWindow.IsOpen || TimeJump.Running || ChapterEnd.Running) return true;
            if (_health != null && _health.IsDead) return true;
            var hero = _combat.hero;
            return hero != null && hero.dialogue != null && hero.dialogue.IsOpen;
        }

        void Update()
        {
            float dt = Time.unscaledDeltaTime;
            _since += dt;

            // the guide, once the world is up and a saved game (if any) had the time to come back
            if (!_guideChecked && _since > 1.4f)
            {
                _guideChecked = true;
                if (!ChapterState.Has(GuideFlag) && ChapterState.Hours < 0.3f && !SaveGame.PendingLoad && !Busy())
                {
                    ChapterState.Set(GuideFlag);
                    ControlsWindow.ShowGuide(true);
                }
                else if (!ChapterState.Has(GuideFlag)) ChapterState.Set(GuideFlag);   // an older game: no guide, the tags still come
                if (_inv != null) _bagCount = Count();
            }

            if (_current != null && Time.unscaledTime > _until) { _current = null; _nextAt = Time.unscaledTime + Gap; }

            _check -= dt;
            if (_check > 0f || !_guideChecked) return;
            _check = 0.25f;
            if (Busy()) return;
            Watch();
            if (_current == null && _queue.Count > 0 && Time.unscaledTime >= _nextAt) Show(_queue.Dequeue());
        }

        int Count()
        {
            int n = 0;
            foreach (var st in _inv.Bag) if (st != null && st.item != null) n += st.count;
            for (int i = 0; i < Inventory.BeltSize; i++) { var b = _inv.GetBelt(i); if (b != null && b.item != null) n += b.count; }
            return n;
        }

        void Want(string id)
        {
            string flag = "ayuda." + id;
            if (ChapterState.Has(flag) || _queue.Contains(id) || (_current != null && _current.id == id)) return;
            _queue.Enqueue(id);
        }

        void Watch()
        {
            Vector3 hp = _combat.transform.position;

            // an enemy that saw or heard the hero
            foreach (var e in EnemyBrain.All)
            {
                if (e == null || e.Dormant || !e.isActiveAndEnabled) continue;
                if ((e.transform.position - hp).sqrMagnitude > 16f * 16f) continue;
                var s = e.Current;
                if (s == EnemyBrain.State.Chase || s == EnemyBrain.State.Attack || s == EnemyBrain.State.Investigate) { Want("pelea"); break; }
            }

            // something new in the bag or the belt
            if (_inv != null)
            {
                int n = Count();
                if (_bagCount >= 0 && n > _bagCount) Want("botica");
                _bagCount = n;
            }

            // the Bruma or a wound in the body
            if (_body != null && (_body.OpenWounds > 0 || _body.WorstZone >= 0 && _body.Level(_body.WorstZone) >= 8f)) Want("cuerpo");

            // a blow taken with something to use in the belt
            if (_health != null && _health.Current < _health.max - 0.5f && _inv != null)
                for (int i = 0; i < Inventory.BeltSize; i++) { var b = _inv.GetBelt(i); if (b != null && b.item != null && b.count > 0) { Want("cinturon"); break; } }

            // at a refuge
            if (Refuge.At(hp) != null) Want("refugio");

            // points to spend after sleeping
            if (HeroGrowth.Points > 0) Want("nivel");

            // something written in the notebook after the first note
            if (Journal.Unread > 0 && Journal.Entries.Count >= 2) Want("cuaderno");
        }

        void Show(string id)
        {
            string[] keys, words;
            bool pad = InputPump.UsingPad;
            switch (id)
            {
                case "pelea":
                    keys = new[] { InputBindings.Label(GameAction.Dodge), InputBindings.Label(GameAction.Guard) };
                    words = new[] { "rodar", "guardia (justo antes del golpe, desvía)" };
                    break;
                case "botica":
                    keys = new[] { InputBindings.Label(GameAction.Bag) };
                    words = new[] { "abrir la botica: el morral y lo puesto" };
                    break;
                case "cuerpo":
                    keys = new[] { InputBindings.Label(GameAction.Body) };
                    words = new[] { "ver el cuerpo: la Bruma y las heridas" };
                    break;
                case "cinturon":
                    keys = pad ? new[] { "CRUZ" } : new[] { InputBindings.Label(GameAction.Belt1), InputBindings.Label(GameAction.Belt2), InputBindings.Label(GameAction.Belt3), InputBindings.Label(GameAction.Belt4) };
                    words = pad ? new[] { "usar lo del cinturón" } : new[] { "", "", "", "usar lo del cinturón" };
                    break;
                case "refugio":
                    keys = new[] { InputBindings.Label(GameAction.Interact) };
                    words = new[] { "descansar o dormir: cura y guarda la partida" };
                    break;
                case "nivel":
                    keys = new[] { InputBindings.Label(GameAction.Notebook) };
                    words = new[] { "repartir en el cuaderno lo que aprendiste" };
                    break;
                default:
                    keys = new[] { InputBindings.Label(GameAction.Notebook) };
                    words = new[] { "leer el cuaderno: se anotó algo nuevo" };
                    break;
            }
            ChapterState.Set("ayuda." + id);
            _current = new Hint { id = id, keys = keys, words = words, shownAt = Time.unscaledTime };
            _until = Time.unscaledTime + HintSeconds;
            var am = BrumaPx.Audio.AudioManager.Instance;
            if (am != null) am.Play("ui_pagina", null, 0.45f, BrumaPx.Audio.AudioChannel.Interfaz, 0.03f, 0.05f);
        }
    }
}
