using System.Collections.Generic;
using BrumaPx.Audio;
using BrumaPx.Combat;
using BrumaPx.Player;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// Two screens drawn over everything on a 480x270 canvas of its own, so they work in the title menu and in the
    /// game alike (2026-12-25):
    /// - The guide ("Cómo se juega"): two pages with a few pictures from the game and the first keys. It comes up
    ///   by itself at the start of a new game (FirstSteps) and from the pause menu.
    /// - The keys ("Controles", in Opciones): every action with its key, which can be changed (pick a row, press
    ///   the new key; if another action had it, they swap), and its gamepad button, which is fixed.
    /// The keys on both screens are the player's and follow the device in use (InputBindings, InputPump).
    /// </summary>
    public sealed class ControlsWindow : MonoBehaviour
    {
        enum Mode { Guide, Keys }

        static ControlsWindow _instance;

        public static bool IsOpen { get { return _instance != null && _instance._open; } }
        /// <summary>Frame it last closed on, so the key that closed it does nothing else.</summary>
        public static int ClosedFrame { get; private set; } = -1;

        static readonly Color32[] Leather = { HudCanvas.k0, HudCanvas.k4, HudCanvas.k1 };
        static readonly Color32[] Iron = { HudCanvas.k0, HudCanvas.g8, HudCanvas.g6 };

        HudCanvas _c;
        HudFont _f;
        RawImage _view;
        GameObject _canvasGo;
        bool _open;
        Mode _mode;
        bool _gameStart;           // the guide at the start of a game: it stops the game itself
        int _page;                 // guide page
        int _sel, _scroll;         // keys page
        bool _capturing;
        int _captureFrame;
        string _message = string.Empty;
        float _messageUntil;
        float _openedAt;
        HeroCombat _combat;
        readonly Dictionary<string, Sprite32> _art = new Dictionary<string, Sprite32>();
        readonly List<RectInt> _rows = new List<RectInt>();

        const int Rows = 14, RowH = 12;
        static int ItemCount { get { return InputBindings.Count + 2; } }      // the actions, "Restaurar teclas", "Volver"

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _instance = null; ClosedFrame = -1; }

        // ------------------------------------------------------------------------------------------ opening

        /// <summary>The guide. gameStart: it stops the game while it is up (the pause menu already does that).</summary>
        public static void ShowGuide(bool gameStart)
        {
            var w = Get();
            w._mode = Mode.Guide;
            w._page = 0;
            w._gameStart = gameStart;
            w.OpenNow();
        }

        /// <summary>The keys page (from Opciones, in the title menu or the pause menu).</summary>
        public static void ShowKeys()
        {
            var w = Get();
            w._mode = Mode.Keys;
            w._gameStart = false;
            w._sel = 0;
            w._scroll = 0;
            w._capturing = false;
            w._message = string.Empty;
            w.OpenNow();
        }

        static ControlsWindow Get()
        {
            if (_instance == null) _instance = new GameObject("Controls Window").AddComponent<ControlsWindow>();
            return _instance;
        }

        void Awake()
        {
            _c = new HudCanvas();
            _f = new HudFont(Resources.Load<Texture2D>("Menu/menu_font"), Resources.Load<TextAsset>("Menu/menu_font"));
            foreach (var t in Resources.LoadAll<Texture2D>("Hud"))
            {
                if (!t.name.StartsWith("guia_") && !t.name.StartsWith("icon_")) continue;
                try { _art[t.name] = new Sprite32(t); } catch (UnityException) { }
            }
            var go = new GameObject("Controls Canvas", typeof(Canvas));
            _canvasGo = go;
            go.transform.SetParent(transform, false);
            var cv = go.GetComponent<Canvas>();
            cv.renderMode = RenderMode.ScreenSpaceOverlay;
            cv.sortingOrder = 500;
            var v = new GameObject("Controls View", typeof(RectTransform), typeof(RawImage));
            v.transform.SetParent(go.transform, false);
            _view = v.GetComponent<RawImage>();
            _view.texture = _c.Texture;
            _view.raycastTarget = false;
            var rt = _view.rectTransform;
            rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(0.5f, 0.5f);
            go.SetActive(false);
        }

        void OnDestroy()
        {
            if (_open && _gameStart) ReleaseGame();
            if (_c != null && _c.Texture != null) Destroy(_c.Texture);
            if (_instance == this) _instance = null;
        }

        void OpenNow()
        {
            _open = true;
            _openedAt = Time.unscaledTime;
            _canvasGo.SetActive(true);
            if (_gameStart)
            {
                _combat = FindFirstObjectByType<HeroCombat>();
                Inventory.MenuOpen = true;
                if (_combat != null) _combat.InputLocked = true;
                Time.timeScale = 0f;
            }
            Sound("ui_libro_abrir", 0.6f);
            Redraw();
        }

        void Close()
        {
            _open = false;
            _capturing = false;
            ClosedFrame = Time.frameCount;
            _canvasGo.SetActive(false);
            if (_gameStart) ReleaseGame();
            Sound("ui_libro_cerrar", 0.6f);
        }

        void ReleaseGame()
        {
            Inventory.MenuOpen = false;
            if (_combat != null) _combat.InputLocked = false;
            Time.timeScale = 1f;
        }

        // ------------------------------------------------------------------------------------------ keys

        void Update()
        {
            if (!_open) return;
            if (_gameStart) Time.timeScale = 0f;
            Fit();
            if (Time.unscaledTime - _openedAt < 0.15f) { Redraw(); return; }     // the key that opened it
            if (_mode == Mode.Guide) GuideInput(); else KeysInput();
            if (_open) Redraw();
        }

        void GuideInput()
        {
            int pages = 2;
            var step = DioramaInput.MenuStep();
            if (step.x != 0)
            {
                int p = Mathf.Clamp(_page + step.x, 0, pages - 1);
                if (p != _page) { _page = p; Sound("ui_pagina", 0.55f); }
            }
            if (DioramaInput.CancelPressed()) { Close(); return; }
            if (DioramaInput.ConfirmPressed())
            {
                if (_page < pages - 1) { _page++; Sound("ui_pagina", 0.55f); }
                else Close();
                return;
            }
            var m = Mouse.current;
            if (m != null && m.leftButton.wasPressedThisFrame)
            {
                if (_page < pages - 1) { _page++; Sound("ui_pagina", 0.55f); } else Close();
            }
        }

        void KeysInput()
        {
            if (_capturing) { Capture(); return; }
            var step = DioramaInput.MenuStep();
            if (step.y != 0) Select((_sel - step.y + ItemCount) % ItemCount, true);
            if (DioramaInput.CancelPressed()) { Close(); return; }
            if (DioramaInput.ConfirmPressed()) { Activate(_sel); return; }
            KeysMouse();
        }

        void Select(int i, bool sound)
        {
            i = Mathf.Clamp(i, 0, ItemCount - 1);
            if (i == _sel) return;
            _sel = i;
            if (_sel < _scroll) _scroll = _sel;
            if (_sel >= _scroll + Rows) _scroll = _sel - Rows + 1;
            if (sound) Sound("ui_cursor", 0.4f);
        }

        void Activate(int i)
        {
            if (i < InputBindings.Count)
            {
                _capturing = true;
                _captureFrame = Time.frameCount;
                Sound("ui_confirmar", 0.5f);
                return;
            }
            if (i == InputBindings.Count)
            {
                InputBindings.ResetAll();
                Say("Volvieron las teclas de siempre.");
                Sound("ui_confirmar", 0.5f);
                return;
            }
            Close();
        }

        void Capture()
        {
            if (Time.frameCount == _captureFrame) return;
            var kb = Keyboard.current;
            var g = Gamepad.current;
            if ((kb != null && kb.escapeKey.wasPressedThisFrame) || (g != null && g.buttonEast.wasPressedThisFrame))
            {
                _capturing = false;
                Sound("ui_cursor", 0.4f);
                return;
            }
            if (kb == null) return;
            var keys = kb.allKeys;
            for (int i = 0; i < keys.Count; i++)
            {
                var k = keys[i];
                if (k == null || !k.wasPressedThisFrame) continue;
                Key key = k.keyCode;
                if (!InputBindings.Allowed(key)) { Say("Esa tecla no se puede usar: Esc, Enter, Espacio y F1 a F12 tienen su trabajo."); return; }
                var action = (GameAction)_sel;
                Key old = InputBindings.Get(action);
                int owner = InputBindings.OwnerOf(key);
                InputBindings.Set(action, key);
                if (owner >= 0 && owner != _sel)
                    Say(InputBindings.Short(key) + " era de " + InputBindings.Names[owner] + ": ahora tiene " + InputBindings.Short(old) + ".");
                else Say(InputBindings.Names[_sel] + ": " + InputBindings.Long(key) + ".");
                _capturing = false;
                Sound("ui_confirmar", 0.5f);
                return;
            }
        }

        void KeysMouse()
        {
            var m = Mouse.current;
            if (m == null) return;
            float wheel = m.scroll.ReadValue().y;
            if (wheel > 0.1f) _scroll = Mathf.Max(0, _scroll - 1);
            else if (wheel < -0.1f) _scroll = Mathf.Min(ItemCount - Rows, _scroll + 1);
            Vector2Int p;
            if (!MouseOnCanvas(m.position.ReadValue(), out p)) return;
            for (int i = 0; i < _rows.Count; i++)
            {
                if (!_rows[i].Contains(p)) continue;
                int item = _scroll + i;
                if (m.delta.ReadValue().sqrMagnitude > 0.01f && item != _sel) { _sel = item; Sound("ui_cursor", 0.4f); }
                if (m.leftButton.wasPressedThisFrame) { _sel = item; Activate(item); }
                return;
            }
        }

        void Say(string s)
        {
            _message = s;
            _messageUntil = Time.unscaledTime + 4f;
        }

        // ------------------------------------------------------------------------------------------ view

        void Fit()
        {
            int scale = Mathf.Max(1, Mathf.Min(Screen.width / HudCanvas.W, Screen.height / HudCanvas.H));
            var rt = _view.rectTransform;
            rt.anchoredPosition = Vector2.zero;
            rt.sizeDelta = new Vector2(HudCanvas.W * scale, HudCanvas.H * scale);
        }

        bool MouseOnCanvas(Vector2 screen, out Vector2Int p)
        {
            p = default(Vector2Int);
            Vector2 local;
            if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(_view.rectTransform, screen, null, out local)) return false;
            Rect r = _view.rectTransform.rect;
            float u = (local.x - r.xMin) / r.width, v = (r.yMax - local.y) / r.height;
            if (u < 0f || u >= 1f || v < 0f || v >= 1f) return false;
            p = new Vector2Int((int)(u * HudCanvas.W), (int)(v * HudCanvas.H));
            return true;
        }

        void Redraw()
        {
            _c.Clear();
            _c.Dith(0, 0, HudCanvas.W, HudCanvas.H, HudCanvas.k0, 11);
            if (_mode == Mode.Guide) DrawGuide(); else DrawKeys();
            _c.Apply();
        }

        int Text(string s, int x, int y, Color32 c) { return _f.Draw(_c, s, x, y, c, HudCanvas.None); }
        int TextC(string s, int xc, int y, Color32 c) { return _f.Draw(_c, s, xc - _f.Measure(s) / 2, y, c, HudCanvas.None); }

        int Para(string s, int x, int y, int w, int maxLines, Color32 c)
        {
            foreach (var line in _f.Wrap(s, w, maxLines)) { Text(line, x, y, c); y += 10; }
            return y;
        }

        static int KeyW(string k)
        {
            k = (k ?? string.Empty).ToUpperInvariant();
            return k.Length > 1 ? HudCanvas.TinyW(k) + 6 : 9;
        }

        int Keybox(string k, int x, int y)
        {
            k = (k ?? string.Empty).ToUpperInvariant();
            int w = KeyW(k);
            _c.Panel(x, y, w, 11, HudCanvas.g7, Iron);
            _c.Tiny(k, x + 3, y + 3, HudCanvas.k0, HudCanvas.None);
            return w;
        }

        void IronCorners(int x, int y, int w, int h, int len)
        {
            int[,] c = { { x, y, 1, 1 }, { x + w - 1, y, -1, 1 }, { x, y + h - 1, 1, -1 }, { x + w - 1, y + h - 1, -1, -1 } };
            for (int n = 0; n < 4; n++)
            {
                int a = c[n, 0], b = c[n, 1], dx = c[n, 2], dy = c[n, 3];
                for (int k = 1; k < len; k++) { _c.Put(a + dx * k, b + dy, HudCanvas.g7); _c.Put(a + dx, b + dy * k, HudCanvas.g7); }
                _c.Put(a + dx * 2, b + dy * 2, HudCanvas.g9);
            }
        }

        void Book(int x, int y, int w, int h, string title)
        {
            _c.Panel(x, y, w, h, HudCanvas.k2, Leather);
            IronCorners(x, y, w, h, 5);
            for (int i = x + 4; i < x + w - 4; i += 3) { _c.Put(i, y + 3, HudCanvas.k4); _c.Put(i, y + h - 4, HudCanvas.k4); }
            TextC(title, x + w / 2, y + 8, HudCanvas.bo);
            for (int i = -20; i <= 20; i++) _c.Put(x + w / 2 + i, y + 21, HudCanvas.k4);
        }

        void Footer(string s)
        {
            int w = _f.Measure(s);
            _c.Rect(240 - w / 2 - 4, 249, w + 8, 13, HudCanvas.k0);
            TextC(s, 240, 252, HudCanvas.g8);
        }

        // ---- the guide --------------------------------------------------------------------------------------

        struct Cell { public string pic, title, text; public GameAction[] keys; public string[] words; }

        void DrawGuide()
        {
            int x = 24, y = 10, w = 432, h = 234;
            Book(x, y, w, h, _page == 0 ? "Cómo se juega" : "Lo que llevas encima");
            if (_page == 0) GuidePage1(x, y); else GuidePage2(x, y);
            // page marks
            for (int i = 0; i < 2; i++) _c.Rect(236 + i * 6, y + h - 9, 3, 3, i == _page ? HudCanvas.bo : HudCanvas.k4);
            string acc = InputBindings.AcceptLabel, back = InputBindings.BackLabel;
            string next = _page == 0 ? "seguir" : (_gameStart ? "empezar" : "cerrar");
            Footer(InputBindings.NavLabel + ": página   " + acc + ": " + next + "   " + back + ": cerrar");
        }

        void GuidePage1(int bx, int by)
        {
            bool pad = InputPump.UsingPad;
            string run = InputBindings.Label(GameAction.Run);
            var cells = new[]
            {
                new Cell { pic = "guia_mover", title = "Moverse",
                    text = pad ? "El stick mueve al héroe. Con " + run + " apretado corre, pero hace ruido y cansa."
                               : "Con " + run + " apretado corre, pero hace ruido y cansa. Cerca de los enemigos conviene caminar.",
                    keys = pad ? new[] { GameAction.Up } : new[] { GameAction.Up, GameAction.Down, GameAction.Left, GameAction.Right },
                    words = new string[0] },
                new Cell { pic = "guia_pelear", title = "Pelear",
                    text = "El pesado tarda y cansa más, pero rompe guardias. " + InputBindings.Label(GameAction.Sheath) + " guarda o saca el arma.",
                    keys = new[] { GameAction.Light, GameAction.Heavy }, words = new[] { "ligero", "pesado" } },
                new Cell { pic = "guia_defender", title = "Defenderse",
                    text = "La guardia justo antes del golpe lo desvía. Rodar esquiva, pero gasta aguante.",
                    keys = new[] { GameAction.Dodge, GameAction.Guard }, words = new[] { "rodar", "guardia" } },
                new Cell { pic = "guia_usar", title = "Usar el mundo",
                    text = "Revisar muebles, hablar, abrir puertas. Descansar en un refugio guarda la partida.",
                    keys = new[] { GameAction.Interact }, words = new[] { "interactuar" } },
            };
            int cw = 102;
            for (int i = 0; i < 4; i++)
            {
                int cx = bx + 9 + i * (cw + 2), cy = by + 28;
                var cell = cells[i];
                // the picture: a frame of iron with a scene of the game inside
                _c.Panel(cx, cy, cw, 64, HudCanvas.k0, Iron);
                Sprite32 pic;
                if (_art.TryGetValue(cell.pic, out pic)) _c.Blit(pic, cx + 2 + (cw - 4 - pic.w) / 2, cy + 2 + (60 - pic.h) / 2);
                else _c.Dith(cx + 2, cy + 2, cw - 4, 60, HudCanvas.k2, 8);
                int ty = cy + 70;
                Text(cell.title, cx + 2, ty, HudCanvas.bo);
                ty += 14;
                int kx = cx + 2;
                for (int k = 0; k < cell.keys.Length; k++)
                {
                    string label = pad && cell.keys[k] == GameAction.Up ? "STICK" : InputBindings.Label(cell.keys[k]);
                    kx += Keybox(label, kx, ty - 2) + 2;
                    if (k < cell.words.Length && !string.IsNullOrEmpty(cell.words[k])) { kx += Text(cell.words[k], kx + 1, ty, HudCanvas.p1) + 6; if (k < cell.keys.Length - 1 && kx > cx + cw - 30) { kx = cx + 2; ty += 13; } }
                }
                ty += 15;
                Para(cell.text, cx + 2, ty, cw - 4, 7, HudCanvas.k5);
            }
        }

        void GuidePage2(int bx, int by)
        {
            bool pad = InputPump.UsingPad;
            string belt = pad ? "Cruceta" : InputBindings.Label(GameAction.Belt1) + " " + InputBindings.Label(GameAction.Belt2) + " " +
                                            InputBindings.Label(GameAction.Belt3) + " " + InputBindings.Label(GameAction.Belt4);
            var rows = new[]
            {
                new Cell { pic = "icon_tintura_20", title = "Botica", keys = new[] { GameAction.Bag },
                    text = "El morral y lo puesto. " + InputBindings.Label(GameAction.Light) + " usa lo elegido; " + belt + " lo pasa al cinturón. El tiempo casi se frena, no del todo." },
                new Cell { pic = "icon_venda_20", title = "Cinturón", keys = new GameAction[0],
                    text = belt + ": usa lo que hay en cada bolsillo, sin abrir nada. Ahí van las vendas y los tónicos." },
                new Cell { pic = "icon_unguento_20", title = "Cuerpo", keys = new[] { GameAction.Body },
                    text = "Dónde entró la Bruma y qué heridas hay. " + (pad ? "X venda, Y ungüento, A cura" : "1 venda, 2 ungüento, 3 cura") + " la zona elegida." },
                new Cell { pic = "icon_jubon_20", title = "Prendas", keys = new[] { GameAction.Equip },
                    text = "Ponerse o quitarse ropa. Lleva tiempo y el mundo no se detiene: no lo hagas en plena pelea." },
                new Cell { pic = "icon_nota_20", title = "Cuaderno", keys = new[] { GameAction.Notebook },
                    text = "El diario de lo que vas descubriendo, el mapa si alguien te lo da, y las habilidades." },
                new Cell { pic = "icon_hierbas_20", title = "Pausa", keys = new GameAction[0],
                    text = (pad ? "Start" : "Esc") + ": pausa, opciones y controles. Las teclas se cambian en Opciones." },
            };
            for (int i = 0; i < rows.Length; i++)
            {
                int col = i % 2, row = i / 2;
                int cx = bx + 12 + col * 210, cy = by + 30 + row * 58;
                var r = rows[i];
                _c.Panel(cx, cy, 24, 24, HudCanvas.k1, Leather);
                Sprite32 ic;
                if (_art.TryGetValue(r.pic, out ic)) _c.Blit(ic, cx + 2 + (20 - ic.w) / 2, cy + 2 + (20 - ic.h) / 2);
                int tx = cx + 30;
                int kx = tx;
                if (r.keys.Length > 0) kx += Keybox(InputBindings.Label(r.keys[0]), tx, cy - 1) + 4;
                else if (r.title == "Cinturón") kx += Keybox(pad ? "CRUZ" : InputBindings.Label(GameAction.Belt1), tx, cy - 1) + 4;
                else kx += Keybox(pad ? "START" : "ESC", tx, cy - 1) + 4;
                Text(r.title, kx, cy + 1, HudCanvas.bo);
                Para(r.text, tx, cy + 14, 172, 4, HudCanvas.k5);
            }
            Para("La Bruma entra por el aire, las heridas abiertas y los golpes de los infectados. Cuida el cuerpo y descansa en los refugios.",
                 bx + 14, by + 208, 404, 2, HudCanvas.p0);
        }

        // ---- the keys page ----------------------------------------------------------------------------------

        void DrawKeys()
        {
            int x = 64, y = 8, w = 352, h = 238;
            Book(x, y, w, h, "Controles");
            int colKey = x + 206, colPad = x + 280;
            Text("Acción", x + 14, y + 26, HudCanvas.k5);
            Text("Teclado", colKey, y + 26, HudCanvas.k5);
            Text("Mando", colPad, y + 26, HudCanvas.k5);
            _rows.Clear();
            int ry = y + 40;
            for (int r = 0; r < Rows; r++)
            {
                int i = _scroll + r;
                if (i >= ItemCount) break;
                bool sel = i == _sel;
                var rect = new RectInt(x + 8, ry - 1, w - 22, RowH);
                _rows.Add(rect);
                if (sel)
                {
                    _c.Rect(rect.x, rect.y, rect.width, rect.height, HudCanvas.k3);
                    _c.Put(x + 11, ry + 3, HudCanvas.bo); _c.HL(x + 10, ry + 4, 3, HudCanvas.bo); _c.Put(x + 11, ry + 5, HudCanvas.bo);
                }
                Color32 ink = sel ? HudCanvas.bo : HudCanvas.p0;
                if (i < InputBindings.Count)
                {
                    var a = (GameAction)i;
                    Text(InputBindings.Names[i], x + 16, ry, ink);
                    if (sel && _capturing)
                    {
                        bool on = ((int)(Time.unscaledTime * 3f) & 1) == 0;
                        Text("Pulsa una tecla", colKey, ry, on ? HudCanvas.amb : HudCanvas.p1);
                    }
                    else
                    {
                        Key k = InputBindings.Get(a);
                        Keybox(InputBindings.Short(k), colKey, ry - 1);
                        if (k != InputBindings.Defaults[i]) _c.Put(colKey - 4, ry + 4, HudCanvas.amb);    // changed by the player
                    }
                    string pad = InputBindings.PadNames[i];
                    if (pad == "Stick") pad = i == 0 ? "STICK" : string.Empty;
                    if (pad.Length > 0)
                    {
                        int pw = KeyW(pad);
                        _c.Panel(colPad, ry - 1, pw, 11, HudCanvas.k1, new[] { HudCanvas.k0, HudCanvas.k3, HudCanvas.k0 });
                        _c.Tiny(pad.ToUpperInvariant(), colPad + 3, ry + 2, HudCanvas.g8, HudCanvas.None);
                    }
                }
                else
                {
                    if (i == InputBindings.Count) ry += 2;
                    Text(i == InputBindings.Count ? "Restaurar teclas" : "Volver", x + 16, ry, ink);
                    rect.y = ry - 1;
                    _rows[_rows.Count - 1] = rect;
                    if (i == InputBindings.Count && InputBindings.IsDefault) Text("(son las de siempre)", colKey, ry, HudCanvas.k4);
                }
                ry += RowH;
            }
            // scroll bar
            int bx = x + w - 12, by = y + 38, bh = Rows * RowH;
            _c.Rect(bx, by, 3, bh, HudCanvas.k1);
            int th = Mathf.Max(8, bh * Rows / ItemCount), tyy = by + (bh - th) * _scroll / Mathf.Max(1, ItemCount - Rows);
            _c.Rect(bx, tyy, 3, th, HudCanvas.k4);

            string msg = Time.unscaledTime < _messageUntil ? _message : "El mando tiene botones fijos (A acepta, B vuelve, Start pausa).";
            Para(msg, x + 14, y + h - 30, w - 28, 2, Time.unscaledTime < _messageUntil ? HudCanvas.p1 : HudCanvas.k4);

            if (_capturing) Footer("Pulsa la tecla nueva   " + InputBindings.BackLabel + ": cancelar");
            else Footer(InputBindings.NavLabel + ": elegir   " + InputBindings.AcceptLabel + ": cambiar   " + InputBindings.BackLabel + ": volver");
        }

        static void Sound(string key, float vol)
        {
            var am = AudioManager.Instance;
            if (am != null) am.Play(key, null, vol, AudioChannel.Interfaz, 0.03f, 0.05f);
        }
    }
}
