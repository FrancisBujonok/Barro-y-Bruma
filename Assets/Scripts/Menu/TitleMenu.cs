using System.Collections;
using System.Collections.Generic;
using BrumaPx.Audio;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace BrumaPx.Menu
{
    /// <summary>
    /// The start menu. Shows the chapter the player is in (ChapterMenuDef from Resources/Menu/Capitulo{N}, or
    /// chapter 1): its scene, rain, a lightning flash now and then, the title and the options on the left, all drawn
    /// at 480 x 270 in the palette. Keyboard (arrows, Enter or Space, Esc) and mouse.
    /// New game: the page to choose who the hero was (OriginWindow, 2026-12-28); then the hurdy-gurdy's wheel stops,
    /// the picture goes dark and the chapter's scene loads. The old saved game is only deleted at that point.
    /// </summary>
    public sealed class TitleMenu : MonoBehaviour
    {
        [Tooltip("Optional: forces a chapter's menu (0 = the player's chapter).")]
        public int forceChapter;

        enum Screen { Main, Options, Confirm, Leaving }

        static readonly Color32 TextOff = PixelCanvas.Hex("9a968c");
        static readonly Color32 TextOn = PixelCanvas.Hex("c4bfb2");
        static readonly Color32 TextDim = PixelCanvas.Hex("6e6c66");
        static readonly Color32 Mark = PixelCanvas.Hex("8f4a36");
        static readonly Color32 MarkLight = PixelCanvas.Hex("b24a36");
        static readonly Color32 BarOff = PixelCanvas.Hex("3d332b");
        static readonly Color32 BarOn = PixelCanvas.Hex("9c8a70");

        const int LineH = 15;

        ChapterMenuDef _def;
        PixelCanvas _canvas;
        PixelFont _font;
        RawImage _view;
        Color32[][] _bases;          // each frame of the scene with the left side already shaded
        Color32[] _title;
        int _titleW, _titleH;

        Screen _screen = Screen.Main;
        readonly List<string> _items = new List<string>();
        int _sel;
        float _fade = 1f;            // 0 = black
        float _fadeTarget = 1f;
        float _flash;
        float _thunderLeft;
        float _frameClock;
        Vector2 _lastMouse;

        AudioSource _music;

        struct Drop { public float x, y, speed; public int len; public bool light; }
        Drop[] _drops;

        // ------------------------------------------------------------------------------------------ setup

        void Start()
        {
            int ch = forceChapter > 0 ? forceChapter : GameProgress.CurrentChapter;
            _def = Resources.Load<ChapterMenuDef>("Menu/Capitulo" + ch) ?? Resources.Load<ChapterMenuDef>("Menu/Capitulo1");
            if (_def == null) { Debug.LogError("TitleMenu: falta Resources/Menu/Capitulo1."); enabled = false; return; }

            _canvas = new PixelCanvas();
            _font = new PixelFont(Resources.Load<Texture2D>("Menu/menu_font"), Resources.Load<TextAsset>("Menu/menu_font"));
            BuildView();
            BuildBases();
            _title = PixelCanvas.Pixels(_def.title);
            if (_title != null) { _titleW = _def.title.width; _titleH = _def.title.height; }
            BuildDrops();
            BuildMain();
            _thunderLeft = Random.Range(8f, 16f);
            _fade = 0f;                // comes in from black
            _fadeTarget = 1f;

            MusicDirector.Suspended = true;
            var layers = new Dictionary<string, float>();
            foreach (var a in _def.ambience) layers[a.key] = a.level;
            AmbienceController.Override = layers;
            StartCoroutine(StartMusic());
        }

        void OnDestroy()
        {
            if (_canvas != null) Destroy(_canvas.Texture);
            PixelCanvas.ClearCache();
        }

        IEnumerator StartMusic()
        {
            // the AudioManager boots after the scene loads; wait for it
            while (AudioManager.Instance == null || AudioManager.Instance.Library == null) yield return null;
            var am = AudioManager.Instance;
            var clip = am.Library.Get(_def.music);
            if (clip == null) yield break;
            _music = gameObject.AddComponent<AudioSource>();
            _music.clip = clip;
            _music.loop = true;
            _music.spatialBlend = 0f;
            _music.outputAudioMixerGroup = am.Group(AudioChannel.Musica);
            _music.volume = 0f;
            _music.Play();
            for (float t = 0f; t < 3f && _screen != Screen.Leaving; t += Time.unscaledDeltaTime)
            {
                _music.volume = _def.musicVolume * (t / 3f);
                yield return null;
            }
            if (_screen != Screen.Leaving) _music.volume = _def.musicVolume;
        }

        void BuildView()
        {
            if (Camera.main == null)
            {
                var cam = new GameObject("Menu Camera").AddComponent<Camera>();
                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = Color.black;
                cam.cullingMask = 0;
                cam.tag = "MainCamera";
            }
            var go = new GameObject("Menu Canvas", typeof(Canvas), typeof(CanvasScaler));
            go.transform.SetParent(transform, false);
            var canvas = go.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.pixelPerfect = true;
            var bg = new GameObject("Black", typeof(RectTransform), typeof(RawImage));
            bg.transform.SetParent(go.transform, false);
            var bgi = bg.GetComponent<RawImage>();
            bgi.color = Color.black;
            var brt = bg.GetComponent<RectTransform>();
            brt.anchorMin = Vector2.zero; brt.anchorMax = Vector2.one; brt.offsetMin = brt.offsetMax = Vector2.zero;
            var v = new GameObject("Picture", typeof(RectTransform), typeof(RawImage));
            v.transform.SetParent(go.transform, false);
            _view = v.GetComponent<RawImage>();
            _view.texture = _canvas.Texture;
            _view.raycastTarget = false;
            var rt = _view.rectTransform;
            rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(0.5f, 0.5f);
        }

        /// <summary>Whole scale that fits the window (at least 1).</summary>
        int ScaleFactor()
        {
            return Mathf.Max(1, Mathf.Min(UnityEngine.Screen.width / PixelCanvas.W, UnityEngine.Screen.height / PixelCanvas.H));
        }

        void BuildBases()
        {
            var frames = _def.frames;
            int n = frames != null ? frames.Length : 0;
            _bases = new Color32[Mathf.Max(1, n)][];
            for (int f = 0; f < _bases.Length; f++)
            {
                var b = new Color32[PixelCanvas.W * PixelCanvas.H];
                var src = n > 0 ? PixelCanvas.Pixels(frames[f]) : null;
                if (src != null && frames[f].width == PixelCanvas.W && frames[f].height == PixelCanvas.H) System.Array.Copy(src, b, b.Length);
                else for (int i = 0; i < b.Length; i++) b[i] = PixelCanvas.Ink;
                // the left side darker in a dither, strongest at the edge, so the letters read
                for (int y = 0; y < PixelCanvas.H; y++)
                    for (int x = 0; x < _def.shadeWidth && x < PixelCanvas.W; x++)
                    {
                        float k = 1f - x / (float)_def.shadeWidth;
                        k = k * k * 0.95f + 0.05f;
                        int idx = (PixelCanvas.H - 1 - y) * PixelCanvas.W + x;
                        if (PixelCanvas.BayerAbove(x, y, k)) b[idx] = PixelCanvas.Scale(b[idx], 0.45f);
                        if (PixelCanvas.BayerAbove(x + 2, y + 1, k * 0.7f)) b[idx] = PixelCanvas.Scale(b[idx], 0.6f);
                    }
                _bases[f] = b;
            }
        }

        void BuildDrops()
        {
            int n = _def.rain ? _def.rainDrops : 0;
            _drops = new Drop[n];
            for (int i = 0; i < n; i++) _drops[i] = NewDrop(true);
        }

        Drop NewDrop(bool anywhere)
        {
            var d = new Drop
            {
                x = Random.Range(0f, PixelCanvas.W + 60f),
                y = anywhere ? Random.Range(-20f, PixelCanvas.H) : Random.Range(-30f, -4f),
                speed = Random.Range(190f, 280f),
                len = Random.Range(3, 7),
                light = Random.value < 0.35f
            };
            return d;
        }

        // ------------------------------------------------------------------------------------------ screens

        void BuildMain()
        {
            _screen = Screen.Main;
            _items.Clear();
            if (GameProgress.HasSave) _items.Add("Continuar");
            _items.Add("Nueva partida");
            _items.Add("Opciones");
            _items.Add("Salir");
            _sel = 0;
        }

        static readonly string[] VolNames = { "Volumen general", "Música", "Ambiente", "Efectos", "Interfaz" };

        void BuildOptions()
        {
            _screen = Screen.Options;
            _items.Clear();
            _items.AddRange(VolNames);
            _items.Add("Pantalla completa");
            _items.Add("Controles");
            _items.Add("Volver");
            _sel = 0;
        }

        void BuildConfirm()
        {
            _screen = Screen.Confirm;
            _items.Clear();
            _items.Add("No");
            _items.Add("Sí, empezar de nuevo");
            _sel = 0;
        }

        float GetVol(int i)
        {
            var am = AudioManager.Instance;
            if (am == null) return 0f;
            return i == 0 ? am.MasterVolume : am.GetVolume(VolChannel(i));
        }

        static AudioChannel VolChannel(int i)
        {
            return i == 1 ? AudioChannel.Musica : i == 2 ? AudioChannel.Ambiente : i == 3 ? AudioChannel.Efectos : AudioChannel.Interfaz;
        }

        void SetVol(int i, float v)
        {
            var am = AudioManager.Instance;
            if (am == null) return;
            v = Mathf.Round(Mathf.Clamp01(v) * 10f) / 10f;
            if (i == 0) am.MasterVolume = v; else am.SetVolume(VolChannel(i), v);
        }

        // ------------------------------------------------------------------------------------------ input

        void Update()
        {
            float dt = Time.unscaledDeltaTime;
            _fade = Mathf.MoveTowards(_fade, _fadeTarget, dt / (_screen == Screen.Leaving ? 2.6f : 1.2f));
            // the keys page (Opciones > Controles) and the page of the backgrounds (Nueva partida) have the keys while
            // they are up, and the key that closed them does nothing here
            if (_screen != Screen.Leaving && !PageOpen) HandleInput();
            Weather(dt);
            Draw(dt);
        }

        static bool PageOpen
        {
            get
            {
                return BrumaPx.UI.Hud.ControlsWindow.IsOpen || BrumaPx.UI.Hud.ControlsWindow.ClosedFrame == Time.frameCount
                    || BrumaPx.UI.Hud.OriginWindow.IsOpen || BrumaPx.UI.Hud.OriginWindow.ClosedFrame == Time.frameCount;
            }
        }

        /// <summary>Who the hero was, before a new game starts. Closing the page comes back to the menu as it was.</summary>
        void AskOrigin()
        {
            BuildMain();
            _sel = _items.IndexOf("Nueva partida");
            string first = null;
#if UNITY_EDITOR
            first = UnityEditor.EditorPrefs.GetString(BrumaPx.Player.HeroOrigin.EditorKey, string.Empty);
#endif
            bool shown = BrumaPx.UI.Hud.OriginWindow.Show(first, id =>
            {
                BrumaPx.Player.HeroOrigin.Choose(id);
                StartCoroutine(Leave(true));
            });
            if (!shown) StartCoroutine(Leave(true));       // no backgrounds in the catalog: the plain hero
        }

        void HandleInput()
        {
            var k = Keyboard.current;
            var m = Mouse.current;
            int count = _items.Count;
            if (k != null)
            {
                if (k.upArrowKey.wasPressedThisFrame || k.wKey.wasPressedThisFrame) Move(-1);
                if (k.downArrowKey.wasPressedThisFrame || k.sKey.wasPressedThisFrame) Move(1);
                if (k.leftArrowKey.wasPressedThisFrame || k.aKey.wasPressedThisFrame) Side(-1);
                if (k.rightArrowKey.wasPressedThisFrame || k.dKey.wasPressedThisFrame) Side(1);
                if (k.enterKey.wasPressedThisFrame || k.numpadEnterKey.wasPressedThisFrame || k.spaceKey.wasPressedThisFrame || k.zKey.wasPressedThisFrame) Confirm();
                if (k.escapeKey.wasPressedThisFrame || k.xKey.wasPressedThisFrame || k.backspaceKey.wasPressedThisFrame) Back();
            }
            // the gamepad: cross or stick to move (repeating while held), A to accept, B to go back (2026-12-25)
            var pad = BrumaPx.Player.InputPump.PadStep;
            if (pad.y != 0) Move(-pad.y);
            if (pad.x != 0) Side(pad.x);
            var g = Gamepad.current;
            if (g != null)
            {
                if (g.buttonSouth.wasPressedThisFrame || g.startButton.wasPressedThisFrame) Confirm();
                if (g.buttonEast.wasPressedThisFrame) Back();
            }
            if (m != null)
            {
                Vector2 mp = m.position.ReadValue();
                int hit = ItemAt(mp);
                if (hit >= 0 && (mp - _lastMouse).sqrMagnitude > 0.5f && hit != _sel) { _sel = hit; Ui("ui_cursor", 0.45f); }
                _lastMouse = mp;
                if (m.leftButton.wasPressedThisFrame && hit >= 0)
                {
                    _sel = hit;
                    if (IsVolume(hit)) SetFromMouse(hit, mp); else Confirm();
                }
                else if (m.leftButton.isPressed && hit >= 0 && IsVolume(hit)) SetFromMouse(hit, mp);
                if (m.rightButton.wasPressedThisFrame) Back();
            }
            _sel = Mathf.Clamp(_sel, 0, Mathf.Max(0, count - 1));
        }

        bool IsVolume(int i) { return _screen == Screen.Options && i < VolNames.Length; }

        void Move(int d)
        {
            if (_items.Count == 0) return;
            _sel = (_sel + d + _items.Count) % _items.Count;
            Ui("ui_cursor", 0.45f);
        }

        void Side(int d)
        {
            if (_screen == Screen.Options)
            {
                if (_sel < VolNames.Length) { SetVol(_sel, GetVol(_sel) + 0.1f * d); Ui("ui_cursor", 0.55f); }
                else if (_items[_sel] == "Pantalla completa") ToggleFullscreen();
            }
            else if (_screen == Screen.Confirm) Move(d);
        }

        void Confirm()
        {
            if (_items.Count == 0) return;
            string it = _items[_sel];
            switch (_screen)
            {
                case Screen.Main:
                    if (it == "Continuar" && ChapterMissing)
                    {
                        Ui("ui_cursor", 0.6f);
                        _notice = ChapterLabel + " todavía no está hecho.";
                        _noticeUntil = Time.unscaledTime + 4f;
                    }
                    else if (it == "Continuar") { Ui("ui_confirmar", 0.7f); StartCoroutine(Leave(false)); }
                    else if (it == "Nueva partida")
                    {
                        Ui("ui_confirmar", 0.7f);
                        if (GameProgress.HasSave) BuildConfirm(); else AskOrigin();
                    }
                    else if (it == "Opciones") { Ui("ui_libro_abrir", 0.6f); BuildOptions(); }
                    else if (it == "Salir") { Ui("ui_confirmar", 0.6f); Quit(); }
                    break;
                case Screen.Options:
                    if (it == "Volver") Back();
                    else if (it == "Pantalla completa") ToggleFullscreen();
                    else if (it == "Controles") { Ui("ui_libro_abrir", 0.6f); BrumaPx.UI.Hud.ControlsWindow.ShowKeys(); }
                    break;
                case Screen.Confirm:
                    if (_sel == 1) { Ui("ui_confirmar", 0.7f); AskOrigin(); }
                    else Back();
                    break;
            }
        }

        void Back()
        {
            if (_screen == Screen.Options) { Ui("ui_libro_cerrar", 0.6f); BuildMain(); _sel = _items.IndexOf("Opciones"); }
            else if (_screen == Screen.Confirm) { Ui("ui_cursor", 0.5f); BuildMain(); _sel = _items.IndexOf("Nueva partida"); }
        }

        void ToggleFullscreen()
        {
            UnityEngine.Screen.fullScreen = !UnityEngine.Screen.fullScreen;
            Ui("ui_confirmar", 0.5f);
        }

        void Quit()
        {
            PlayerPrefs.Save();
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }

        void Ui(string key, float vol)
        {
            var am = AudioManager.Instance;
            if (am != null) am.Play(key, null, vol, AudioChannel.Interfaz, 0.03f, 0.05f);
        }

        // ------------------------------------------------------------------------------------------ mouse

        Vector2Int ToCanvas(Vector2 screen)
        {
            int s = ScaleFactor();
            float ox = (UnityEngine.Screen.width - PixelCanvas.W * s) * 0.5f;
            float oy = (UnityEngine.Screen.height - PixelCanvas.H * s) * 0.5f;
            int x = Mathf.FloorToInt((screen.x - ox) / s);
            int y = PixelCanvas.H - 1 - Mathf.FloorToInt((screen.y - oy) / s);
            return new Vector2Int(x, y);
        }

        int ItemAt(Vector2 screen)
        {
            var p = ToCanvas(screen);
            for (int i = 0; i < _items.Count; i++)
            {
                int y = ListY() + i * LineH + RowShift(i);
                int w = IsVolume(i) ? 190 : _font.Measure(_items[i]) + 12;
                if (p.y >= y - 2 && p.y < y + LineH - 3 && p.x >= _def.listAt.x - 10 && p.x < _def.listAt.x + w) return i;
            }
            return -1;
        }

        void SetFromMouse(int i, Vector2 screen)
        {
            var p = ToCanvas(screen);
            int bx = _def.listAt.x + 100;
            if (p.x < bx - 4) return;
            float v = Mathf.Clamp01((p.x - bx + 3) / 60f);
            if (Mathf.Abs(v - GetVol(i)) > 0.05f) { SetVol(i, v); Ui("ui_cursor", 0.5f); }
        }

        // the options list has small gaps: before full screen and the keys, and before "Volver"
        int RowShift(int i)
        {
            if (_screen != Screen.Options) return 0;
            string it = _items[i];
            return it == "Volver" ? 6 : (it == "Pantalla completa" || it == "Controles") ? 3 : 0;
        }

        int ListY()
        {
            // the options screen is longer: it starts higher
            return _screen == Screen.Options ? _def.listAt.y - 48 : _def.listAt.y;
        }

        // ------------------------------------------------------------------------------------------ weather

        void Weather(float dt)
        {
            for (int i = 0; i < _drops.Length; i++)
            {
                var d = _drops[i];
                d.y += d.speed * dt;
                d.x -= d.speed * dt * 0.28f;          // the wind pushes the rain to the left
                if (d.y > PixelCanvas.H + 8 || d.x < -10) d = NewDrop(false);
                _drops[i] = d;
            }
            if (_def.thunder && _screen != Screen.Leaving)
            {
                _thunderLeft -= dt;
                if (_thunderLeft <= 0f)
                {
                    _thunderLeft = Random.Range(_def.thunderEvery.x, _def.thunderEvery.y);
                    _flash = 1f;
                    StartCoroutine(ThunderLater(Random.Range(0.6f, 2.2f)));
                }
            }
            _flash = Mathf.Max(0f, _flash - dt * 3.5f);
        }

        IEnumerator ThunderLater(float delay)
        {
            yield return new WaitForSecondsRealtime(delay);
            var am = AudioManager.Instance;
            if (am != null && _screen != Screen.Leaving) am.Play("sfx_trueno", null, 0.7f, AudioChannel.Ambiente, 0.08f, 0.2f);
        }

        // ------------------------------------------------------------------------------------------ drawing

        void Draw(float dt)
        {
            int s = ScaleFactor();
            _view.rectTransform.sizeDelta = new Vector2(PixelCanvas.W * s, PixelCanvas.H * s);

            _frameClock += dt;
            int f = _bases.Length > 1 ? (int)(_frameClock * _def.framesPerSecond) % _bases.Length : 0;
            _canvas.Copy(_bases[f]);
            DrawRain();
            // a double flash: bright, a breath of dark, a weaker one
            if (_flash > 0f)
            {
                float k = _flash > 0.75f ? 1f : (_flash > 0.55f ? 0.15f : _flash * 0.9f);
                _canvas.Tint(1f + 0.55f * k, 0.05f * k);
            }
            DrawTitle();
            DrawList();
            if (_fade < 0.999f) _canvas.Tint(Mathf.Floor(_fade * 5f) / 5f);     // in steps, not a smooth fade
            _canvas.Apply();
        }

        void DrawRain()
        {
            var dark = PixelCanvas.Hex("6e6c66");
            var light = PixelCanvas.Hex("9a968c");
            for (int i = 0; i < _drops.Length; i++)
            {
                var d = _drops[i];
                int x0 = Mathf.RoundToInt(d.x), y0 = Mathf.RoundToInt(d.y);
                for (int k = 0; k < d.len; k++)
                {
                    int x = x0 + (k + 1) / 3, y = y0 - k;   // slant: one pixel right for every three up
                    if (x < _def.shadeWidth * 0.55f && !d.light) continue;     // fewer drops over the text
                    _canvas.Set(x, y, d.light ? light : dark);
                }
            }
        }

        void DrawTitle()
        {
            int x = _def.titleAt.x, y = _def.titleAt.y;
            if (_title != null) _canvas.Blit(_title, _titleW, _titleH, x, y);
            else _font.Draw(_canvas, "BARRO Y BRUMA", x, y, TextOn);
            int ly = y + (_title != null ? _titleH + 6 : 16);
            // a short rule and the chapter
            for (int i = 0; i < 18; i++) _canvas.Set(x + 2 + i, ly + 5, Mark);
            _font.Draw(_canvas, ChapterLabel, x + 26, ly, TextOff);
        }

        // The chapter the player is in. A chapter without a menu of its own uses chapter one's picture, but says
        // its own number.
        string ChapterLabel
        {
            get
            {
                int ch = GameProgress.HasSave ? GameProgress.CurrentChapter : _def.chapter;
                return ch == _def.chapter ? _def.chapterLabel : "Capítulo " + BrumaPx.World.ChapterEnd.Roman(ch);
            }
        }

        // The saved game is in a chapter that is not made yet (chapter one was finished).
        bool ChapterMissing
        {
            get { return GameProgress.HasSave && GameProgress.CurrentChapter != _def.chapter; }
        }

        string _notice = string.Empty;
        float _noticeUntil;

        void DrawList()
        {
            int x = _def.listAt.x, y0 = ListY();
            if (_screen == Screen.Main && Time.unscaledTime < _noticeUntil)
            {
                _font.Draw(_canvas, _notice, x - 8, y0 - 30, TextOn);
                _font.Draw(_canvas, "Tu partida queda guardada.", x - 8, y0 - 18, TextOff);
            }
            if (_screen == Screen.Confirm)
            {
                _font.Draw(_canvas, "Ya hay una partida guardada.", x - 8, y0 - 30, TextOn);
                _font.Draw(_canvas, "Empezar de nuevo la borra.", x - 8, y0 - 18, TextOff);
            }
            for (int i = 0; i < _items.Count; i++)
            {
                int y = y0 + i * LineH;
                bool on = i == _sel;
                Color32 col = on ? TextOn : TextOff;
                y += RowShift(i);
                if (on) DrawMarker(x - 9, y + 4);
                _font.Draw(_canvas, _items[i], x, y, col);
                if (IsVolume(i)) DrawBar(x + 100, y + 4, GetVol(i), on);
                else if (_screen == Screen.Options && _items[i] == "Pantalla completa")
                    _font.Draw(_canvas, UnityEngine.Screen.fullScreen ? "Sí" : "No", x + 100, y, on ? TextOn : TextDim);
            }
            if (_screen == Screen.Options)
                _font.Draw(_canvas, (BrumaPx.Player.InputPump.UsingPad ? "Cruceta para ajustar  -  B para volver" : "Flechas para ajustar  -  Esc para volver"),
                           x - 8, y0 + _items.Count * LineH + 14, TextDim);
        }

        /// <summary>A small rust diamond beside the chosen line.</summary>
        void DrawMarker(int x, int y)
        {
            _canvas.Set(x + 2, y, MarkLight);
            _canvas.Set(x + 1, y + 1, Mark); _canvas.Set(x + 2, y + 1, MarkLight); _canvas.Set(x + 3, y + 1, Mark);
            _canvas.Set(x + 2, y + 2, Mark);
            _canvas.Set(x + 4, y + 2, PixelCanvas.Ink); _canvas.Set(x + 3, y + 3, PixelCanvas.Ink);
        }

        /// <summary>A volume bar of ten notches.</summary>
        void DrawBar(int x, int y, float v, bool on)
        {
            int n = Mathf.RoundToInt(v * 10f);
            for (int i = 0; i < 10; i++)
            {
                var c = i < n ? (on ? TextOn : BarOn) : BarOff;
                _canvas.Fill(x + i * 6 + 1, y + 1, 4, 3, PixelCanvas.Ink);
                _canvas.Fill(x + i * 6, y, 4, 3, c);
            }
        }

        // ------------------------------------------------------------------------------------------ leaving

        IEnumerator Leave(bool fresh)
        {
            _screen = Screen.Leaving;
            _items.Clear();
            var am = AudioManager.Instance;
            // the wheel stops: the loop gives way to the stop
            if (fresh && am != null && am.Library != null)
            {
                var stop = am.Library.Get(_def.musicStop);
                if (stop != null)
                {
                    var src = gameObject.AddComponent<AudioSource>();
                    src.outputAudioMixerGroup = am.Group(AudioChannel.Musica);
                    src.spatialBlend = 0f;
                    src.volume = _def.musicVolume;
                    src.clip = stop;
                    src.Play();
                }
            }
            float t = 0f;
            float startVol = _music != null ? _music.volume : 0f;
            while (t < 0.25f) { t += Time.unscaledDeltaTime; if (_music != null) _music.volume = startVol * (1f - t / 0.25f); yield return null; }
            if (_music != null) _music.Stop();
            // the rain and the wind go with the picture
            var quiet = new Dictionary<string, float>();
            foreach (var a in _def.ambience) quiet[a.key] = 0f;
            AmbienceController.Override = quiet;
            _fadeTarget = 0f;
            if (fresh) GameProgress.NewGame(_def.chapter);
            else GameProgress.Continue();
            yield return new WaitForSecondsRealtime(3.2f);
            // this object goes with the menu scene, so the sound system is handed back before loading
            AmbienceController.Override = null;
            MusicDirector.Suspended = false;
            if (SceneManager.LoadSceneAsync(_def.gameScene) == null)
                Debug.LogError("TitleMenu: la escena '" + _def.gameScene + "' no está en Build Settings.");
        }
    }
}
