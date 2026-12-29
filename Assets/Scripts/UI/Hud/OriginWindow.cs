using System.Collections;
using System.Collections.Generic;
using BrumaPx.Audio;
using BrumaPx.Characters;
using BrumaPx.Data;
using BrumaPx.Player;
using BrumaPx.Save;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// The page of "Nueva partida" where the player says who the hero was (claude/simbolos-y-eleccion.md, 2026-12-28):
    /// an open notebook, on the left the eight backgrounds, each in its box with its badge, and on the right the one
    /// being looked at: himself in the clothes he starts with, turning round, why he was in the coach, his six stats,
    /// his skill and what he carries.
    /// Arrows, gamepad or mouse to move; accept asks and accept again starts, because it cannot be changed later.
    /// It has a canvas of its own over the title menu (like ControlsWindow) and says who was picked through onPick;
    /// closing it picks nobody and touches no saved game.
    /// </summary>
    public sealed class OriginWindow : MonoBehaviour
    {
        static OriginWindow _instance;

        public static bool IsOpen { get { return _instance != null && _instance._open; } }
        /// <summary>Frame it last closed on, so the key that closed it does nothing else.</summary>
        public static int ClosedFrame { get; private set; } = -1;

        const int Cols = 2;
        const int CellW = 92, CellH = 37, CellGapX = 3, CellGapY = 2;

        static readonly Color32[] CellFrame = { HudCanvas.k0, HudCanvas.k4, HudCanvas.k1 };
        static readonly Color32[] CellFrameOn = { HudCanvas.k0, HudCanvas.p1, HudCanvas.k4 };
        static readonly Color32[] SlotFrame = { HudCanvas.k0, HudCanvas.k4, HudCanvas.k1 };

        HudCanvas _c;
        HudFont _f;
        RawImage _view;
        GameObject _canvasGo;
        bool _open, _asking;
        int _sel;
        float _openedAt, _askedAt;
        System.Action<string> _onPick;
        readonly List<BackgroundDef> _list = new List<BackgroundDef>();
        readonly Dictionary<string, Sprite32> _icons = new Dictionary<string, Sprite32>();
        readonly RectInt[] _cells = new RectInt[8];

        // the hero as each background starts, standing: [view, frame], made in the background while the page is open
        sealed class Figure { public Sprite32[,] cells; public Vector2Int feet; }
        const string FigureClip = "idle";
        const float FigureFps = 4f, TurnSeconds = 0.45f;
        static readonly int[] Turn = { 0, 0, 0, 1, 2, 3, 4, 4, 4, 5, 6, 7 };       // front and back stay longer
        readonly Dictionary<string, Figure> _figures = new Dictionary<string, Figure>();
        Coroutine _drawing;
        float _lookedAt;
        RectInt _start;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _instance = null; ClosedFrame = -1; }

        // ------------------------------------------------------------------------------------------ opening

        /// <summary>Opens the page. first: id of the one marked at the start (null: the first). onPick gets the id of
        /// the one chosen. False when the game has no backgrounds to show.</summary>
        public static bool Show(string first, System.Action<string> onPick)
        {
            if (_instance == null) _instance = new GameObject("Origin Window").AddComponent<OriginWindow>();
            return _instance.OpenNow(first, onPick);
        }

        void Awake()
        {
            _c = new HudCanvas();
            _f = new HudFont(Resources.Load<Texture2D>("Menu/menu_font"), Resources.Load<TextAsset>("Menu/menu_font"));
            var go = new GameObject("Origin Canvas", typeof(Canvas));
            _canvasGo = go;
            go.transform.SetParent(transform, false);
            var cv = go.GetComponent<Canvas>();
            cv.renderMode = RenderMode.ScreenSpaceOverlay;
            cv.sortingOrder = 490;
            var v = new GameObject("Origin View", typeof(RectTransform), typeof(RawImage));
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
            if (_c != null && _c.Texture != null) Destroy(_c.Texture);
            if (_instance == this) _instance = null;
        }

        bool OpenNow(string first, System.Action<string> onPick)
        {
            _list.Clear();
            var cat = SaveCatalog.Instance;
            if (cat != null) foreach (var b in cat.backgrounds) if (b != null) _list.Add(b);
            if (_list.Count == 0) return false;
            _list.Sort((a, b) => a.Order.CompareTo(b.Order));
            if (_list.Count > _cells.Length) _list.RemoveRange(_cells.Length, _list.Count - _cells.Length);
            _sel = Mathf.Max(0, _list.FindIndex(b => b.Id == first));
            _onPick = onPick;
            _asking = false;
            _open = true;
            _openedAt = Time.unscaledTime;
            _lookedAt = _openedAt;
            _canvasGo.SetActive(true);
            if (_drawing == null) _drawing = StartCoroutine(MakeFigures());
            Sound("ui_libro_abrir", 0.6f);
            Fit();
            Redraw();
            return true;
        }

        void Close(bool picked)
        {
            _open = false;
            ClosedFrame = Time.frameCount;
            _canvasGo.SetActive(false);
            Sound("ui_libro_cerrar", 0.6f);
            var pick = _onPick;
            _onPick = null;
            if (picked && pick != null) pick(_list[_sel].Id);
        }

        // ------------------------------------------------------------------------------------------ input

        void Update()
        {
            if (!_open) return;
            Fit();
            if (Time.unscaledTime - _openedAt >= 0.15f) ReadInput();      // not the key that opened it
            if (_open) Redraw();
        }

        void ReadInput()
        {
            var step = DioramaInput.MenuStep();
            if (step != Vector2Int.zero) { Step(step); return; }
            if (DioramaInput.CancelPressed()) { Cancel(); return; }
            if (DioramaInput.ConfirmPressed()) { Accept(); return; }
            ReadMouse();
        }

        void Step(Vector2Int step)
        {
            int rows = (_list.Count + Cols - 1) / Cols, col = _sel % Cols, row = _sel / Cols;
            col = (col + step.x + Cols) % Cols;
            row = (row - step.y + rows) % rows;
            Select(Mathf.Min(row * Cols + col, _list.Count - 1));
        }

        void Select(int i)
        {
            if (i == _sel) return;
            _sel = i;
            _asking = false;
            _lookedAt = Time.unscaledTime;
            Sound("ui_pagina", 0.45f);
        }

        void Accept()
        {
            if (!_asking)
            {
                _asking = true;
                _askedAt = Time.unscaledTime;
                Sound("ui_confirmar", 0.5f);
                return;
            }
            if (Time.unscaledTime - _askedAt < 0.25f) return;        // a double press is not an answer
            Sound("ui_confirmar", 0.7f);
            Close(true);
        }

        void Cancel()
        {
            if (_asking) { _asking = false; Sound("ui_cursor", 0.45f); }
            else Close(false);
        }

        void ReadMouse()
        {
            var m = Mouse.current;
            if (m == null) return;
            if (m.rightButton.wasPressedThisFrame) { Cancel(); return; }
            Vector2Int p;
            if (!MouseOnCanvas(m.position.ReadValue(), out p)) return;
            bool click = m.leftButton.wasPressedThisFrame, moved = m.delta.ReadValue().sqrMagnitude > 0.01f;
            for (int i = 0; i < _list.Count; i++)
            {
                if (!_cells[i].Contains(p)) continue;
                // while it asks, only a click changes the one being looked at: the mouse has to cross the page to answer
                if (i != _sel && (click || (moved && !_asking))) { Select(i); if (!click) return; }
                if (click) Accept();
                return;
            }
            if (click && _start.Contains(p)) Accept();
        }

        // ------------------------------------------------------------------------------------------ view

        void Fit()
        {
            int scale = Mathf.Max(1, Mathf.Min(Screen.width / HudCanvas.W, Screen.height / HudCanvas.H));
            _view.rectTransform.anchoredPosition = Vector2.zero;
            _view.rectTransform.sizeDelta = new Vector2(HudCanvas.W * scale, HudCanvas.H * scale);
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
            _c.Dith(0, 0, HudCanvas.W, HudCanvas.H, HudCanvas.k0, 12);
            HudBook.Draw(_c);
            DrawBoxes(HudBook.LeftX + 9);
            DrawChosen(HudBook.RightX + 12, HudBook.PageW - 22);
            string accept = InputBindings.AcceptLabel, back = InputBindings.BackLabel;
            string foot = _asking ? accept + ": empezar   " + back + ": pensarlo mejor"
                                  : InputBindings.NavLabel + ": mirar   " + accept + ": elegir   " + back + ": volver";
            int fw = _f.Measure(foot);
            _c.Rect(240 - fw / 2 - 4, 251, fw + 8, 13, HudCanvas.k0);
            Text(foot, 240 - fw / 2, 254, HudCanvas.g8);
            _c.Apply();
        }

        int Text(string s, int x, int y, Color32 c) { return _f.Draw(_c, s, x, y, c, HudCanvas.None); }

        int Para(string s, int x, int y, int w, int maxLines, Color32 c)
        {
            foreach (var line in _f.Wrap(s, w, maxLines)) { Text(line, x, y, c); y += 11; }
            return y;
        }

        // the left page: the question and the eight boxes
        void DrawBoxes(int x0)
        {
            int y = HudBook.PageY + 7;
            int tw = Text("¿Quién eras antes del carruaje?", x0, y, HudCanvas.k1);
            HudBook.Underline(_c, x0 - 2, y + 11, tw + 4);
            y += 17;
            for (int i = 0; i < _list.Count; i++)
            {
                int cx = x0 + (i % Cols) * (CellW + CellGapX), cy = y + (i / Cols) * (CellH + CellGapY);
                bool on = i == _sel;
                _cells[i] = new RectInt(cx, cy, CellW, CellH);
                _c.Panel(cx, cy, CellW, CellH, on ? HudCanvas.k3 : HudCanvas.k2, on ? CellFrameOn : CellFrame);
                HudSymbols.Seal(_c, _list[i].Id, cx + 3, cy + 3, !on);
                var words = _f.Wrap(_list[i].DisplayName, CellW - 42, 2);
                int ty = cy + CellH / 2 - 3 - (words.Count - 1) * 5;
                foreach (var word in words) { Text(word, cx + 38, ty, on ? HudCanvas.bo : HudCanvas.k5); ty += 11; }
            }
            y += (_list.Count + Cols - 1) / Cols * (CellH + CellGapY) + 6;
            Para("Es de dónde vienes, no hasta dónde llegas. Lo demás se aprende en el camino.", x0, y, HudBook.PageW - 18, 2, HudCanvas.k3);
        }

        // the right page: the one being looked at
        void DrawChosen(int x, int w)
        {
            var bg = _list[_sel];
            int y = HudBook.PageY + 7;
            int tw = Text(bg.DisplayName, x, y, HudCanvas.k1);
            HudBook.Underline(_c, x - 2, y + 11, tw + 4);
            DrawFigure(bg, x + w - 17, y + 57);
            Para(bg.Arrival, x, y + 18, w - 38, 4, HudCanvas.k2);

            // the six stats, in two columns
            y += 67;
            Rule(x, y - 4, w);
            int colW = w / 2 - 3;
            for (int i = 0; i < HeroStatInfo.Count; i++)
            {
                var s = (HeroStat)i;
                int sx = x + (i % 2) * (colW + 6), sy = y + (i / 2) * 13, v = bg.Stat(s);
                HudSymbols.Draw(_c, HudSymbols.Of(s), sx, sy - 1, HudSymbols.Ink.Paper);
                Text(HeroStatInfo.Label(s), sx + 14, sy + 1, HudCanvas.k2);
                for (int k = 1; k <= 5; k++)
                {
                    int px = sx + colW - 20 + (k - 1) * 4;
                    if (k <= v) _c.Rect(px, sy + 2, 3, 6, HudCanvas.k2);
                    else _c.Rect(px, sy + 6, 3, 2, HudCanvas.p0);
                }
            }

            // the skill
            y += 41;
            Rule(x, y, w);
            y += 6;
            Text(bg.SkillName, x, y, HudCanvas.r1);
            Para(bg.SkillText, x, y + 11, w, 3, HudCanvas.k2);

            // what he carries, and the coins
            y += 50;
            DrawGear(bg, x, y);

            // the question before starting
            y += 27;
            _start = new RectInt(x - 4, y - 3, w + 6, 15);
            if (_asking)
            {
                _c.Rect(x - 4, y - 3, w + 6, 14, HudCanvas.p0);
                Text("¿Empezar así? No se cambia después.", x, y, HudCanvas.r1);
            }
        }

        // himself, on a little shade, turning round; the badge until his picture is ready
        void DrawFigure(BackgroundDef bg, int cx, int footY)
        {
            Figure f;
            if (!_figures.TryGetValue(bg.Id, out f) || f == null) { HudSymbols.Seal(_c, bg.Id, cx - 16, footY - 58, false); return; }
            for (int j = -2; j <= 2; j++)
            {
                int half = j == 0 ? 12 : Mathf.Abs(j) == 1 ? 10 : 6;
                for (int i = -half; i <= half; i++) if (((i + j) & 1) == 0) _c.Put(cx + i, footY + j, HudCanvas.p0);
            }
            float t = Time.unscaledTime - _lookedAt;
            int view = Turn[(int)(t / TurnSeconds) % Turn.Length] % f.cells.GetLength(0);
            _c.Blit(f.cells[view, (int)(t * FigureFps) % f.cells.GetLength(1)], cx - f.feet.x, footY - f.feet.y);
        }

        // One background after another, the one being looked at first. The files are read a few at a time and the
        // stacking runs on another thread, as when he changes clothes in the game, so the page never stalls.
        IEnumerator MakeFigures()
        {
            var stack = HeroLayerStack.Load();
            while (stack != null)
            {
                BackgroundDef bg = _list[_sel];
                if (_figures.ContainsKey(bg.Id)) bg = _list.Find(b => !_figures.ContainsKey(b.Id));
                if (bg == null) break;
                _figures[bg.Id] = null;
                var items = new List<string>();
                foreach (var a in bg.Clothes) if (a != null) items.Add(a.Id);
                var layers = new List<string>();
                stack.LayersFor(items, layers);
                var job = stack.Begin(FigureClip, layers);
                if (job == null) continue;
                var load = stack.LoadAsync(job);
                while (load.MoveNext()) yield return load.Current;
                if (!job.Loaded) continue;
                var task = System.Threading.Tasks.Task.Run(() => HeroLayerStack.Vote(job));
                while (!task.IsCompleted) yield return null;
                if (task.IsFaulted) { Debug.LogException(task.Exception); continue; }
                _figures[bg.Id] = Cut(HeroLayerStack.Finish(job, true), stack.Views);
                yield return null;
            }
            _drawing = null;
        }

        static Figure Cut(HeroLayerStack.Result r, int views)
        {
            if (r == null) return null;
            int w = r.size.x, h = r.size.y, sheetW = r.sheet.width, sheetH = r.sheet.height, frames = sheetW / w;
            var px = r.sheet.GetPixels32();
            var f = new Figure { cells = new Sprite32[views, frames], feet = new Vector2Int((int)r.feet.x, h - (int)r.feet.y) };
            for (int v = 0; v < views; v++)
                for (int k = 0; k < frames; k++)
                {
                    var cell = new Color32[w * h];
                    int from = (sheetH - (v + 1) * h) * sheetW + k * w;        // both have the bottom row first
                    for (int y = 0; y < h; y++) System.Array.Copy(px, from + y * sheetW, cell, y * w, w);
                    f.cells[v, k] = new Sprite32(cell, w, h);
                }
            r.Destroy();
            return f;
        }

        void Rule(int x, int y, int w) { for (int i = 0; i < w; i += 2) _c.Put(x + i, y, HudCanvas.p0); }

        void DrawGear(BackgroundDef bg, int x, int y)
        {
            if (bg.Weapon != null) x = Slot(x, y, WeaponIcon(bg.Weapon), 1);
            if (bg.Shield != null) x = Slot(x, y, WeaponIcon(bg.Shield), 1);
            foreach (var a in bg.Clothes) if (a != null) x = Slot(x, y, PixelHud.IconName(a.Id), 1);
            foreach (var it in bg.Items) if (it != null && it.item != null) x = Slot(x, y, PixelHud.IconName(it.item.Id), it.count);
            if (bg.Coins > 0) Slot(x, y, "monedas", bg.Coins);
        }

        int Slot(int x, int y, string icon, int n)
        {
            _c.Panel(x, y, 20, 20, HudCanvas.k2, SlotFrame);
            var sp = Icon(icon);
            if (sp != null) _c.Blit(sp, x + 2, y + 2);
            else _c.Tiny("?", x + 8, y + 7, HudCanvas.k5, HudCanvas.None);
            if (n > 1) { string s = n.ToString(); _c.Tiny(s, x + 18 - HudCanvas.TinyW(s), y + 13, HudCanvas.bo, HudCanvas.k0); }
            return x + 22;
        }

        string WeaponIcon(WeaponDef w)
        {
            string own = PixelHud.IconName(w.Id);
            return Icon(own) != null ? own : PixelHud.IconName(w.Look);
        }

        Sprite32 Icon(string name)
        {
            if (string.IsNullOrEmpty(name)) return null;
            Sprite32 s;
            if (_icons.TryGetValue(name, out s)) return s;
            var t = Resources.Load<Texture2D>("Hud/icon_" + name + "_16");
            if (t != null) { try { s = new Sprite32(t); } catch (UnityException) { s = null; } }
            _icons[name] = s;
            return s;
        }

        static void Sound(string key, float vol)
        {
            var am = AudioManager.Instance;
            if (am != null) am.Play(key, null, vol, AudioChannel.Interfaz, 0.03f, 0.05f);
        }
    }
}
