using System.Collections.Generic;
using BrumaPx.Atmosphere;
using BrumaPx.Characters;
using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Dialogue;
using BrumaPx.Player;
using BrumaPx.World;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// The HUD of direction E of the third round (claude/hud-mockups.md): wrought iron, a candle and leather.
    /// Everything is drawn on a 480 x 270 HudCanvas and shown at the same whole scale and place as the diorama, so
    /// it lands on the game's pixel grid. Parts: candle lantern (light and enemy alert), health strap with an iron
    /// buckle, stamina rope with an iron ring, Resistance and Bruma, notices, clock and zone, leather belt, prompt,
    /// loot window, boss bar, the botica window (bag) and the body window (B). It creates itself when a scene with
    /// a HeroCombat loads. F1 (editor and development builds) shows a test line with the coordinates.
    /// 2026-12-25: the old screen-resolution HUD is gone; the keys on screen follow the player's keys and the gamepad.
    /// </summary>
    public sealed partial class PixelHud : MonoBehaviour
    {
        public static PixelHud Instance { get; private set; }

        static readonly string[] ZoneIds = { "cabeza", "torso", "hombro.d", "hombro.i", "brazo.d", "brazo.i", "antebrazo.d", "antebrazo.i",
                                             "muslo.d", "muslo.i", "rodilla.d", "rodilla.i", "pantorrilla.d", "pantorrilla.i" };

        // frames: outside, light, shadow
        static readonly Color32[] Leather = { HudCanvas.k0, HudCanvas.k4, HudCanvas.k1 };
        static readonly Color32[] Iron = { HudCanvas.k0, HudCanvas.g8, HudCanvas.g6 };
        static readonly Color32[] Wood = { HudCanvas.k0, HudCanvas.k4, HudCanvas.k1 };
        static readonly Color32[] Cell = { HudCanvas.k0, HudCanvas.k3, HudCanvas.k0 };

        static readonly string[] Sun = { "..#..", ".#.#.", "#.o.#", ".#.#.", "..#.." };
        static readonly string[] Moon = { ".##..", "#o...", "#o...", "#o...", ".##.." };
        static readonly string[] Shield = { "#####", "#ooo#", "#ooo#", ".#o#.", "..#.." };
        static readonly string[] Mist = { ".###.", "#ooo.", ".o###", "#ooo.", ".###." };

        HudCanvas _c;
        HudFont _f;
        RawImage _view;
        RectTransform _match;
        bool _showDebug;

        HeroCombat _combat;
        Health _health;
        HeroBody _body;
        Inventory _inv;
        Equipment _equip;
        Armament _arms;
        HeroVisibility _vis;
        BoticaWindow _botica;
        BodyPanel _bodyPanel;
        DayNightWeather _clock;

        readonly Dictionary<string, Sprite32> _icons = new Dictionary<string, Sprite32>();
        readonly Dictionary<string, Sprite32> _portraits = new Dictionary<string, Sprite32>();
        DialogueBox _dialogue;
        Sprite32 _dollFront, _dollBack, _zoneFront, _zoneBack;
        int[] _zoneToBody;
        Vector2Int[] _frontCentre;

        // state
        float _ghost = 1f, _ghostHold, _hitFlash, _tiredBlink, _lastHp = 1f, _nextDraw;
        bool _tired;
        string _lastBanner = string.Empty;
        sealed class Note { public string text; public float until; }
        readonly List<Note> _notes = new List<Note>();

        // ------------------------------------------------------------------------------------------ boot

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            SceneManager.sceneLoaded -= OnLoaded;
            SceneManager.sceneLoaded += OnLoaded;
            TryCreate();
        }

        static void OnLoaded(Scene s, LoadSceneMode m) { TryCreate(); }

        static void TryCreate()
        {
            if (Instance != null) return;
            if (FindFirstObjectByType<HeroCombat>() == null) return;
            new GameObject("Pixel HUD").AddComponent<PixelHud>();
        }

        void Awake()
        {
            Instance = this;
            _c = new HudCanvas();
            _f = new HudFont(Resources.Load<Texture2D>("Menu/menu_font"), Resources.Load<TextAsset>("Menu/menu_font"));
            LoadArt();
            DialogueBox.Paginate = PaginateDialogue;
        }

        void OnDestroy()
        {
            if (Instance == this)
            {
                Instance = null;
                DialogueBox.Paginate = null;
                InputPump.ExtraUiOpen = null;
            }
            if (_combat != null) { _combat.Announce -= OnAnnounce; _combat.Exhausted -= OnExhausted; }
            if (_health != null) _health.Damaged -= OnDamaged;
            if (_body != null) _body.Notice -= OnAnnounce;
            HeroGrowth.Announce -= OnAnnounceLong;
            if (_c != null && _c.Texture != null) Destroy(_c.Texture);
        }

        void Start()
        {
            _combat = FindFirstObjectByType<HeroCombat>();
            if (_combat == null) { Destroy(gameObject); return; }
            var hero = _combat.gameObject;
            _health = _combat.health != null ? _combat.health : hero.GetComponent<Health>();
            _body = hero.GetComponent<HeroBody>();
            _inv = hero.GetComponent<Inventory>();
            _equip = hero.GetComponent<Equipment>();
            _arms = hero.GetComponent<Armament>();
            _vis = hero.GetComponent<HeroVisibility>();
            _botica = hero.GetComponent<BoticaWindow>();
            if (_botica == null) _botica = hero.AddComponent<BoticaWindow>();
            _bodyPanel = FindFirstObjectByType<BodyPanel>();
            _clock = FindFirstObjectByType<DayNightWeather>();
            _dialogue = FindFirstObjectByType<DialogueBox>(FindObjectsInactive.Include);
            FindWindows();      // notebook, clothing and pause (PixelHudWindows.cs)

            _combat.Announce += OnAnnounce;
            _combat.Exhausted += OnExhausted;
            if (_health != null) { _health.Damaged += OnDamaged; _lastHp = _ghost = Hp01(); }
            if (_body != null) _body.Notice += OnAnnounce;
            HeroGrowth.Announce += OnAnnounceLong;

            BuildView();
            // the B that closes these does not also roll (InputPump)
            InputPump.ExtraUiOpen = UiBusy;
            if (GetComponent<FirstSteps>() == null) gameObject.AddComponent<FirstSteps>();
        }

        bool UiBusy()
        {
            if (_dialogue != null && _dialogue.IsOpen) return true;
            var tw = TradeWindow.Instance;
            if (tw != null && tw.IsOpen) return true;
            return PauseOpen || ControlsWindow.IsOpen;
        }

        void LoadArt()
        {
            foreach (var t in Resources.LoadAll<Texture2D>("Hud"))
            {
                if (t.name.StartsWith("icon_")) _icons[t.name.Substring(5)] = new Sprite32(t);
                else if (t.name == "doll_front_l") _dollFront = new Sprite32(t);
                else if (t.name == "doll_back_l") _dollBack = new Sprite32(t);
                else if (t.name == "doll_front_l_zonas") _zoneFront = new Sprite32(t);
                else if (t.name == "doll_back_l_zonas") _zoneBack = new Sprite32(t);
            }
            foreach (var t in Resources.LoadAll<Texture2D>("Retratos"))
            {
                try { _portraits[t.name] = new Sprite32(t); }
                catch (UnityException) { Debug.LogWarning("Retrato no legible (Read/Write): " + t.name); }
            }
            if (_zoneFront != null)
            {
                // where each zone sits on the front figure, for the leader line of the body window
                var sum = new Vector2[ZoneIds.Length];
                var n = new int[ZoneIds.Length];
                for (int y = 0; y < _zoneFront.h; y++)
                    for (int x = 0; x < _zoneFront.w; x++)
                    {
                        var p = _zoneFront.At(x, y);
                        int z = Mathf.RoundToInt(p.r / 16f) - 1;
                        if (p.a < 128 || z < 0 || z >= ZoneIds.Length) continue;
                        sum[z] += new Vector2(x, y); n[z]++;
                    }
                _frontCentre = new Vector2Int[ZoneIds.Length];
                for (int z = 0; z < ZoneIds.Length; z++)
                    _frontCentre[z] = n[z] > 0 ? Vector2Int.RoundToInt(sum[z] / n[z]) : new Vector2Int(48, 48);
            }
        }

        void BuildView()
        {
            var rig = FindFirstObjectByType<BrumaPx.Rendering.PixelDioramaRig>();
            RawImage output = rig != null ? rig.output : null;
            Transform parent;
            if (output != null)
            {
                _match = output.rectTransform;
                parent = output.transform.parent;
            }
            else
            {
                var go = new GameObject("Pixel HUD Canvas", typeof(Canvas));
                go.transform.SetParent(transform, false);
                var cv = go.GetComponent<Canvas>();
                cv.renderMode = RenderMode.ScreenSpaceOverlay;
                cv.sortingOrder = 10;
                parent = go.transform;
            }
            var v = new GameObject("Pixel HUD View", typeof(RectTransform), typeof(RawImage));
            v.transform.SetParent(parent, false);
            if (output != null) v.transform.SetSiblingIndex(output.transform.GetSiblingIndex() + 1);
            _view = v.GetComponent<RawImage>();
            _view.texture = _c.Texture;
            _view.raycastTarget = false;
            var rt = _view.rectTransform;
            rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(0.5f, 0.5f);
            FitView();
        }

        void FitView()
        {
            var rt = _view.rectTransform;
            if (_match != null)
            {
                rt.anchoredPosition = _match.anchoredPosition;
                rt.sizeDelta = _match.sizeDelta;
                return;
            }
            int scale = Mathf.Max(1, Mathf.Min(Screen.width / HudCanvas.W, Screen.height / HudCanvas.H));
            rt.anchoredPosition = Vector2.zero;
            rt.sizeDelta = new Vector2(HudCanvas.W * scale, HudCanvas.H * scale);
        }

        // ------------------------------------------------------------------------------------------ events and state

        void OnAnnounce(string text)
        {
            if (string.IsNullOrEmpty(text)) return;
            AddNote(text, 3f);
        }

        void OnAnnounceLong(string text) { if (!string.IsNullOrEmpty(text)) AddNote(text, 6f); }

        void AddNote(string text, float seconds)
        {
            for (int i = 0; i < _notes.Count; i++) if (_notes[i].text == text) { _notes[i].until = Time.unscaledTime + seconds; return; }
            _notes.Add(new Note { text = text, until = Time.unscaledTime + seconds });
            while (_notes.Count > 3) _notes.RemoveAt(0);
        }

        void OnExhausted() { _tired = true; _tiredBlink = 0.35f; }

        void OnDamaged(float amount, Vector2 dir)
        {
            _hitFlash = 0.12f;
            _ghostHold = 0.45f;
        }

        float Hp01() { return _health != null ? Mathf.Clamp01(_health.Current / Mathf.Max(1f, _health.max)) : 1f; }

        void Update()
        {
            if (DioramaInput.TestKey(Key.F1)) _showDebug = !_showDebug;

            float dt = Time.unscaledDeltaTime;
            float hp = Hp01();
            if (hp >= _ghost) _ghost = hp;
            else if (_ghostHold > 0f) _ghostHold -= dt;
            else _ghost = Mathf.Max(hp, _ghost - 90f / 76f * dt);
            _lastHp = hp;
            if (_hitFlash > 0f) _hitFlash -= dt;
            if (_tiredBlink > 0f) _tiredBlink -= dt;
            if (_tired && _combat != null && _combat.Stamina01 >= 0.25f) _tired = false;

            DialogueMouse();
            TradeMouse();
            PauseMouse();

            string banner = MapWorld.BannerText;
            if (banner.Length > 0 && banner != _lastBanner && banner != MapWorld.ZoneName) AddNote(banner, 3.5f);
            _lastBanner = banner;
            for (int i = _notes.Count - 1; i >= 0; i--) if (Time.unscaledTime > _notes[i].until) _notes.RemoveAt(i);
        }

        void LateUpdate()
        {
            if (_view == null) return;
            FitView();
            if (Time.unscaledTime < _nextDraw) return;
            _nextDraw = Time.unscaledTime + 1f / 30f;
            Draw(Time.unscaledTime);
            _c.Apply();
        }

        // ------------------------------------------------------------------------------------------ the whole picture

        void Draw(float t)
        {
            _c.Clear();
            if (_combat == null) return;
            if (ControlsWindow.IsOpen) return;     // it draws itself over everything
            bool bodyOpen = _bodyPanel != null && _bodyPanel.IsOpen;
            bool bagOpen = _botica != null && _botica.IsOpen;
            if (PauseOpen) { DrawPause(t); return; }
            if (NotebookOpen) { DrawNotebook(t); return; }
            if (EquipOpen) { DrawEquipWindow(t); return; }

            if (bodyOpen) { DrawBodyWindow(t); return; }
            var trade = TradeWindow.Instance;
            if (trade != null && trade.IsOpen)
            {
                DrawClock();
                DrawStatus(t);
                DrawTrade(trade, t);
                return;
            }
            if (_dialogue != null && _dialogue.IsOpen)
            {
                DrawClock();
                DrawBoss();
                DrawStatus(t);
                DrawDialogue(t);
                if (_hitFlash > 0f) _c.Frame(0, 0, HudCanvas.W, HudCanvas.H, HudCanvas.alr, HudCanvas.alr, HudCanvas.alr);
                return;
            }

            DrawSkillMarks();      // on the ground of the world, under everything else (PixelHudSkills.cs)
            DrawBelt();
            DrawClock();
            DrawBoss();
            if (!bagOpen)
            {
                DrawResist();
                DrawReadyNotes();
                DrawNotes();
                if (LootWindow.PixelVisible) DrawLoot();
                else DrawPrompt();
                DrawHerbMarks();
                DrawTalkBubble();
                DrawHint(t);
            }
            else DrawBotica(t);
            DrawStatus(t);
            DrawDebugLine();
            if (_hitFlash > 0f) _c.Frame(0, 0, HudCanvas.W, HudCanvas.H, HudCanvas.alr, HudCanvas.alr, HudCanvas.alr);
        }

        int Text(string s, int x, int y, Color32 c, Color32 ol) { return _f.Draw(_c, s, x, y, c, ol); }
        int TextR(string s, int xr, int y, Color32 c, Color32 ol) { return _f.Draw(_c, s, xr - _f.Measure(s), y, c, ol); }
        int TextC(string s, int xc, int y, Color32 c, Color32 ol) { return _f.Draw(_c, s, xc - _f.Measure(s) / 2, y, c, ol); }

        static Dictionary<char, Color32> Map(Color32 hash, Color32 o)
        {
            return new Dictionary<char, Color32> { { '#', hash }, { 'o', o } };
        }

        // ------------------------------------------------------------------------------------------ status group (107 x 20)

        string EyeState()
        {
            string light = "lit";
            if (_vis != null) light = _vis.State == VisibilityState.Hidden ? "hidden" : _vis.State == VisibilityState.Dim ? "dim" : "lit";
            bool sus = false;
            Vector3 hp = _combat.transform.position;
            foreach (var e in EnemyBrain.All)
            {
                if (e == null || e.Dormant || !e.isActiveAndEnabled) continue;
                if ((e.transform.position - hp).sqrMagnitude > 30f * 30f) continue;
                var s = e.Current;
                if (s == EnemyBrain.State.Chase || s == EnemyBrain.State.Attack) return "seen";
                if (s == EnemyBrain.State.Investigate || s == EnemyBrain.State.Search) sus = true;
            }
            return sus ? "sus" : light;
        }

        void DrawStatus(float t)
        {
            string e = EyeState();
            // candle in an iron lantern, hanging from a leather tab
            _c.Panel(8, 8, 24, 20, HudCanvas.k1, Iron);
            _c.VL(12, 11, 14, HudCanvas.g6); _c.VL(27, 11, 14, HudCanvas.g6);
            _c.Rect(18, 21, 4, 5, HudCanvas.g9); _c.VL(18, 21, 5, HudCanvas.bo); _c.Put(21, 25, HudCanvas.g8);
            _c.Rect(15, 25, 10, 2, HudCanvas.g7); _c.HL(15, 25, 10, HudCanvas.g8);
            int f = (int)(t * 8f) % 3;
            if (e == "hidden")
            {
                _c.Put(20, 19 - f % 2, HudCanvas.g7); _c.Put(19, 17, HudCanvas.g7); _c.Put(20, 15 + f % 2, HudCanvas.g6); _c.Put(20, 20, HudCanvas.k0);
            }
            else
            {
                Color32 core = HudCanvas.bo;
                Color32 mid = e == "sus" ? HudCanvas.amb : e == "seen" ? HudCanvas.alr : HudCanvas.p1;
                Color32 outer = e == "sus" ? HudCanvas.amb : e == "seen" ? HudCanvas.alr : HudCanvas.rv;
                int tall = e == "dim" ? 3 : 6;
                if (e != "dim")
                    for (int j = 12; j < 22; j++)
                        for (int i = 13; i < 27; i++)
                        {
                            float d = Mathf.Abs(i - 19.5f) + Mathf.Abs(j - 17f);
                            if (d < 7f && HudCanvas.Bay(i, j) < 5f - d / 2f) _c.Put(i, j, e == "lit" ? HudCanvas.p0 : mid);
                        }
                for (int j = 0; j < tall; j++)
                {
                    int yy = 20 - j, wdt = j == tall - 1 ? 1 : (j < 2 || tall < 4) ? 2 : 3;
                    int xx = 19 + ((j == tall - 1 && f == 1) ? 1 : 0) - (wdt == 3 ? 1 : 0);
                    for (int i = 0; i < wdt; i++) _c.Put(xx + i, yy, j == 0 ? outer : (j < tall - 2 && i == (wdt >> 1)) ? core : mid);
                }
            }
            _c.HL(18, 7, 4, HudCanvas.k3); _c.Put(18, 7, HudCanvas.k0); _c.Put(21, 7, HudCanvas.k0);

            // health: stitched strap with an iron buckle
            float hp = Hp01();
            bool low = hp < 0.25f && hp > 0f && ((int)(t * 4f) & 1) == 0;
            Bar(35, 9, 80, 9, hp, _ghost, 0, Leather, low, false, false);
            for (int i = 38; i < 112; i += 3) _c.Put(i, 10, HudCanvas.k3);
            _c.Rect(113, 8, 4, 11, HudCanvas.g6); _c.Frame(113, 8, 4, 11, HudCanvas.k0, HudCanvas.g9, HudCanvas.g6); _c.Put(115, 13, HudCanvas.k0);

            // stamina: rope ending in an iron ring
            Bar(35, 20, 64, 7, _combat.Stamina01, -1f, 1, Leather, false, _tired, _tiredBlink > 0f);
            _c.Rect(97, 20, 2, 7, HudCanvas.k4); _c.Put(97, 22, HudCanvas.k3); _c.Put(98, 25, HudCanvas.k3);
            _c.VL(99, 21, 5, HudCanvas.g8); _c.VL(100, 21, 5, HudCanvas.g6); _c.Put(99, 20, HudCanvas.k0); _c.Put(99, 26, HudCanvas.k0);
        }

        /// <summary>
        /// Bar after docs/hud-guidelines.md section 5: sunk well, ghost, bevelled fill with grain, frame on top.
        /// kind: 0 health, 1 stamina, 2 resistance, 3 Bruma.
        /// </summary>
        void Bar(int x, int y, int w, int h, float val, float ghost, int kind, Color32[] fr, bool blinkLow, bool tired, bool tiredBlink)
        {
            int ix = x + 2, iy = y + 2, iw = w - 4, ih = h - 4;
            _c.Rect(ix, iy, iw, ih, HudCanvas.k0);
            _c.HL(ix, iy, iw, HudCanvas.k1); _c.VL(ix, iy, ih, HudCanvas.k1);
            for (int j = Mathf.Max(0, ih - 2); j < ih; j++) for (int i = 0; i < iw; i++) if (HudCanvas.Bay(i, j) < 1) _c.Put(ix + i, iy + j, HudCanvas.k1);
            Color32 l, b, s;
            if (kind == 0) { l = HudCanvas.rv; b = HudCanvas.r2; s = HudCanvas.r1; }
            else if (tired) { l = HudCanvas.g8; b = HudCanvas.g7; s = HudCanvas.g6; }
            else if (kind == 3) { l = HudCanvas.v1; b = HudCanvas.v1; s = HudCanvas.v0; }
            else { l = HudCanvas.s2; b = HudCanvas.s1; s = HudCanvas.s0; }
            int L = Mathf.RoundToInt(Mathf.Clamp01(val) * iw);
            int G = ghost < 0f ? L : Mathf.RoundToInt(Mathf.Clamp01(ghost) * iw);
            if (G > L) _c.Rect(ix + L, iy, G - L, ih, kind == 0 ? HudCanvas.g9 : HudCanvas.g8);
            for (int i = 0; i < L; i++)
                for (int j = 0; j < ih; j++)
                {
                    Color32 c = j == 0 ? l : j == ih - 1 ? s : b;
                    if (ih > 2 && j == ih / 2 && i % 4 == 3) c = s;
                    if (i == L - 1) c = l;
                    _c.Put(ix + i, iy + j, c);
                }
            Color32 light = blinkLow ? HudCanvas.alr : tiredBlink ? HudCanvas.amb : fr[1];
            _c.Frame(x, y, w, h, fr[0], light, fr[2]);
        }

        void DrawResist()
        {
            if (_body == null) return;
            _c.Bits(Shield, 8, 37, Map(HudCanvas.g6, HudCanvas.s2));
            Bar(15, 36, 44, 7, _body.Resistance01, -1f, 2, Iron, false, false, false);
            _c.Bits(Mist, 8, 46, Map(HudCanvas.v0, HudCanvas.v1));
            Bar(15, 45, 44, 7, _body.Overall01, -1f, 3, Iron, false, false, false);
            if (_body.OpenWounds > 0 && ((int)(Time.unscaledTime * 4f) & 1) == 0)
            {
                // a red notch on the rope of the Bruma bar: a wound is open
                _c.Rect(61, 46, 3, 5, HudCanvas.alr); _c.Frame(60, 45, 5, 7, HudCanvas.k0, HudCanvas.alr, HudCanvas.r1);
            }
            // the guard of Cenizal marked the cloak with an ash cross (claude/capitulo-1-logica.md, stage 4)
            if (BrumaPx.World.ChapterState.Has(BrumaPx.World.Stage4.Marcado)) AshCross(62, 35);
        }

        // a smudged cross of ash on a small iron plate, 9x9, so it reads over the fog and the ground
        void AshCross(int x, int y)
        {
            _c.Rect(x, y, 9, 9, HudCanvas.k1);
            _c.Frame(x, y, 9, 9, HudCanvas.k0, HudCanvas.g6, HudCanvas.k2);
            for (int i = 0; i < 5; i++)
            {
                _c.Put(x + 2 + i, y + 2 + i, (i % 2) == 0 ? HudCanvas.g8 : HudCanvas.g7);
                _c.Put(x + 6 - i, y + 2 + i, i == 2 ? HudCanvas.g9 : (i % 2) == 0 ? HudCanvas.g7 : HudCanvas.g8);
            }
        }

        void DrawNotes()
        {
            int y = 60;
            for (int i = 0; i < _notes.Count; i++)
            {
                // (2026-12-25) a long one goes on in a second line: "Partida guardada." used to be cut
                foreach (var line in _f.Wrap(_notes[i].text, 230, 2)) { Text(line, 8, y, HudCanvas.g9, HudCanvas.k0); y += 12; }
            }
        }

        // ------------------------------------------------------------------------------------------ clock, boss, belt, prompt

        void WoodPanel(int x, int y, int w, int h)
        {
            _c.Panel(x, y, w, h, HudCanvas.k1, Wood);
            for (int j = y + 4; j < y + h - 3; j += 5)
                for (int i = x + 3; i < x + w - 3; i++) if ((i * 7 + j * 3) % 11 < 6) _c.Put(i, j, HudCanvas.k2);
            IronCorners(x, y, w, h, 7);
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

        void DrawClock()
        {
            float h = _clock != null ? _clock.timeOfDay : 12f;
            bool night = h < 6f || h >= 20f;
            int hh = Mathf.FloorToInt(h) % 24, mm = Mathf.FloorToInt((h - Mathf.Floor(h)) * 60f);
            WoodPanel(426, 8, 46, 15);
            _c.Bits(night ? Moon : Sun, 430, 13, Map(HudCanvas.g8, night ? HudCanvas.g9 : HudCanvas.p1));
            Text(hh.ToString("00") + ":" + mm.ToString("00"), 438, 12, HudCanvas.bo, HudCanvas.None);
            // the day of the chapter (ChapterState), under the clock, and the zone under it
            int zy = 29;
            if (ChapterState.Started)
            {
                TextR("Día " + ChapterState.Day, 472, 27, HudCanvas.g8, HudCanvas.k0);
                zy = 38;
            }
            string zone = MapWorld.ZoneName;
            if (!string.IsNullOrEmpty(zone)) TextR(_f.Fit(zone, 150), 472, zy, HudCanvas.g9, HudCanvas.k0);
        }

        void DrawBoss()
        {
            var boss = BossMarker.Nearest(_combat.transform.position);
            if (boss == null) return;
            TextC(boss.title, 240, 10, HudCanvas.p1, HudCanvas.k0);
            Bar(160, 22, 160, 9, boss.Fraction, -1f, 0, Iron, false, false, false);
            _c.Rect(156, 24, 3, 5, HudCanvas.g7); _c.Put(156, 24, HudCanvas.g9);
            _c.Rect(321, 24, 3, 5, HudCanvas.g7); _c.Put(321, 24, HudCanvas.g9);
        }

        void Slot(int x, int y, int size, string icon, int n, Color32[] fr, Color32 fill, bool sel, string fallback)
        {
            _c.Panel(x, y, size, size, fill, new[] { fr[0], sel ? HudCanvas.bo : fr[1], fr[2] });
            int s = size >= 24 ? 20 : 16;
            Sprite32 sp = Icon(icon, s);
            if (sp != null) _c.Blit(sp, x + (size - s) / 2, y + (size - s) / 2, icon == "cofia_malla" ? (System.Func<Color32, int, int, Color32>)Greyed : null);
            else if (!string.IsNullOrEmpty(fallback)) _c.Tiny(fallback, x + size / 2 - 1, y + size / 2 - 2, HudCanvas.g9, HudCanvas.k0);
            if (n > 1) { string cnt = n.ToString(); _c.Tiny(cnt, x + size - 2 - HudCanvas.TinyW(cnt), y + size - 7, HudCanvas.bo, HudCanvas.k0); }
            if (sel)
            {
                _c.Put(x - 1, y - 1, HudCanvas.bo); _c.Put(x + size, y - 1, HudCanvas.bo);
                _c.Put(x - 1, y + size, HudCanvas.bo); _c.Put(x + size, y + size, HudCanvas.bo);
            }
        }

        static Color32 Greyed(Color32 c, int x, int y)
        {
            if (c.r == HudCanvas.k0.r && c.g == HudCanvas.k0.g && c.b == HudCanvas.k0.b) return c;
            float l = 0.3f * c.r + 0.59f * c.g + 0.11f * c.b;
            return l < 60f ? HudCanvas.g6 : l < 100f ? HudCanvas.g7 : l < 150f ? HudCanvas.g8 : HudCanvas.g9;
        }

        /// <summary>Name of the picture of an item, a weapon or a piece of clothing (icon_&lt;name&gt;_16).</summary>
        internal static string IconName(string id)
        {
            switch (id)
            {
                case "hierba_seca": return "hierbas";
                case "capucha_cuero": return "capucha";
                case "cofia_malla": return "capucha";
                case "jubon_cuero": return "jubon";
                case "cota_malla": return "malla";
                case "arma_ligera": return "espada";
                case "arma_pesada": return "hacha";
                case "llave_grilletes": return "llave";
                case "cura_medico_fuerte": return "cura_medico";
                default: return id;
            }
        }

        Sprite32 Icon(string id, int size)
        {
            if (string.IsNullOrEmpty(id)) return null;
            Sprite32 s;
            return _icons.TryGetValue(IconName(id) + "_" + size, out s) ? s : null;
        }

        /// <summary>Icon of a weapon or shield: its own, or the one of the weapon it borrows its look from.</summary>
        string WeaponIcon(WeaponDef w)
        {
            if (w == null) return null;
            return Icon(w.Id, 16) != null ? w.Id : w.Look;
        }

        static string Initial(string name) { return string.IsNullOrEmpty(name) ? "" : name.Substring(0, 1).ToUpperInvariant(); }

        void DrawBelt()
        {
            _c.Rect(176, 236, 128, 8, HudCanvas.k1); _c.HL(176, 235, 128, HudCanvas.k0); _c.HL(176, 244, 128, HudCanvas.k0);
            for (int i = 177; i < 303; i += 3) { _c.Put(i, 237, HudCanvas.k3); _c.Put(i, 242, HudCanvas.k3); }
            _c.Rect(300, 234, 5, 12, HudCanvas.g6); _c.Frame(300, 234, 5, 12, HudCanvas.k0, HudCanvas.g9, HudCanvas.g6);
            for (int i = 0; i < Inventory.BeltSize; i++)
            {
                int x = 189 + i * 26;
                var st = _inv != null ? _inv.GetBelt(i) : null;
                bool has = st != null && st.item != null && st.count > 0;
                Slot(x, 228, 24, has ? st.item.Id : null, has ? st.count : 0, Leather, HudCanvas.k2, false, has ? Initial(st.item.DisplayName) : null);
                IronCorners(x + 1, 229, 22, 22, 4);
                string key = InputBindings.Label(GameAction.Belt1 + i);
                _c.Tiny(key, x + 12 - HudCanvas.TinyW(key) / 2, 254, HudCanvas.k5, HudCanvas.k0);
            }
        }

        void Keybox(string k, int x, int y)
        {
            k = (k ?? string.Empty).ToUpperInvariant();
            if (k.Length > 1) { KeyboxW(k, x, y); return; }
            _c.Panel(x, y, 9, 11, HudCanvas.g7, Iron);
            _c.Tiny(k, x + 3, y + 3, HudCanvas.k0, HudCanvas.None);
        }

        void DrawPrompt()
        {
            string p = MapLoot.Prompt();
            if (string.IsNullOrEmpty(p)) return;
            p = p.Replace("[Interactuar] ", "").Replace("[Interactuar]", "").Trim();
            if (p.Length == 0) return;
            p = char.ToUpperInvariant(p[0]) + p.Substring(1);
            string key = InputBindings.Label(GameAction.Interact);
            int kw = KeyW(key);
            int w = _f.Measure(p) + kw + 13, x = 240 - w / 2, y = 208;
            _c.Panel(x, y, w, 15, HudCanvas.k2, Leather);
            Keybox(key, x + 3, y + 2);
            Text(p, x + kw + 6, y + 4, HudCanvas.g9, HudCanvas.None);
        }

        void DrawLoot()
        {
            var entries = LootWindow.PixelEntries;
            string title = LootWindow.PixelTitle ?? string.Empty;
            int w = Mathf.Max(4 * 24 + 14, _f.Measure(title) + 16);
            string line;
            var got = new List<string>(); var left = new List<string>();
            if (entries != null) foreach (var e in entries) (e.notFit ? left : got).Add(e.id == "monedas" ? e.count + (e.count == 1 ? " moneda" : " monedas") : e.name + (e.count > 1 ? " x" + e.count : ""));
            if (entries == null || entries.Count == 0) line = "No hay nada.";
            else if (left.Count > 0) line = "No te cabe: " + string.Join(", ", left.ToArray());
            else line = "Tomaste: " + string.Join(", ", got.ToArray());
            w = Mathf.Max(w, Mathf.Min(260, _f.Measure(line) + 16));
            int x = 240 - w / 2, y = 150, h = 62;
            _c.Panel(x, y, w, h, HudCanvas.k2, Leather);
            for (int i = x + 4; i < x + w - 4; i += 3) { _c.Put(i, y + 3, HudCanvas.k4); _c.Put(i, y + h - 4, HudCanvas.k4); }
            IronCorners(x, y, w, h, 6);
            Text(_f.Fit(title, w - 16), x + 8, y + 7, HudCanvas.bo, HudCanvas.None);
            int sx = x + w / 2 - (4 * 24 - 2) / 2;
            for (int i = 0; i < 4; i++)
            {
                bool has = entries != null && i < entries.Count;
                var e = has ? entries[i] : default(LootWindow.Entry);
                Slot(sx + i * 24, y + 20, 22, has ? e.id : null, has ? e.count : 0, Cell, HudCanvas.k1, false, has ? Initial(e.name) : null);
                if (has && e.notFit)
                    for (int k = 3; k < 19; k++) { _c.Put(sx + i * 24 + k, y + 20 + k, HudCanvas.alr); _c.Put(sx + i * 24 + 21 - k, y + 20 + k, HudCanvas.alr); }
            }
            Text(_f.Fit(line, w - 16), x + 8, y + 47, left.Count > 0 ? HudCanvas.p1 : HudCanvas.k5, HudCanvas.None);
        }

        // ------------------------------------------------------------------------------------------ price list (a notebook page)

        // A page torn from a notebook, pinned over the scene: paper in the light tones of the palette, ink in the dark
        // browns, a ruled line under every line of goods and a dotted margin, the stitch holes of the binding on the
        // left, a deckled right and bottom edge and a dog-ear. The healer's page has a green herb stain; the doctor's
        // a violet blot. Prices are written in ink with a small silver coin and a sprig for herbs; what is left on
        // the shelf goes as tally strokes after the name, a sold-out line is struck through. The chosen line gets a
        // rubbed (lighter) patch and an ink pointer; a purchase writes a red check mark next to the name.
        const int TrW = 256, TrX = 240 - TrW / 2, TrRowsY = 44, TrRowH = 18, TrInfoLines = 4;

        // rows of the last frame drawn (canvas pixels), for the mouse: the line, its coin price and its herb price
        readonly List<RectInt> _trRows = new List<RectInt>();
        readonly List<RectInt> _trCoin = new List<RectInt>();
        readonly List<RectInt> _trHerb = new List<RectInt>();

        internal static int Hash2(int x, int y)
        {
            uint h = (uint)(x * 374761393 + y * 668265263);
            h = (h ^ (h >> 13)) * 1274126177u;
            return (int)((h ^ (h >> 16)) & 0x7fffffff);
        }

        void TradeMouse()
        {
            var tw = TradeWindow.Instance;
            var m = Mouse.current;
            if (tw == null || !tw.IsOpen || m == null || _view == null) return;
            Vector2Int p;
            if (!MouseOnCanvas(m.position.ReadValue(), out p)) return;
            bool click = m.leftButton.wasPressedThisFrame;
            bool moved = m.delta.ReadValue().sqrMagnitude > 0.01f;
            for (int i = 0; i < _trRows.Count; i++)
            {
                if (!In(_trRows[i], p)) continue;
                if (moved || click) tw.Hover(i);
                if (click)
                {
                    if (i < _trHerb.Count && In(_trHerb[i], p)) tw.Act(i, true);
                    else if (i < _trCoin.Count && In(_trCoin[i], p)) tw.Act(i, false);
                }
                return;
            }
        }

        static bool In(RectInt r, Vector2Int p) { return r.width > 0 && p.x >= r.xMin && p.x < r.xMax && p.y >= r.yMin && p.y < r.yMax; }

        // a small silver coin written on the page (6 x 6)
        void InkCoin(int x, int y, bool dim)
        {
            Color32 o = dim ? HudCanvas.k4 : HudCanvas.k2, f = dim ? HudCanvas.p0 : HudCanvas.g8, l = dim ? HudCanvas.p1 : HudCanvas.g9;
            _c.HL(x + 1, y, 4, o); _c.HL(x + 1, y + 5, 4, o); _c.VL(x, y + 1, 4, o); _c.VL(x + 5, y + 1, 4, o);
            _c.Rect(x + 1, y + 1, 4, 4, f);
            _c.Put(x + 1, y + 1, l); _c.Put(x + 2, y + 1, l); _c.Put(x + 1, y + 2, l);
            _c.Put(x + 4, y + 4, o);
        }

        // a sprig of dried herb (5 x 7)
        void InkHerb(int x, int y, bool dim)
        {
            Color32 s = dim ? HudCanvas.k4 : HudCanvas.m0, l = dim ? HudCanvas.p0 : HudCanvas.m1;
            _c.VL(x + 2, y + 1, 6, s);
            _c.Put(x + 1, y, l); _c.Put(x + 3, y + 1, l); _c.Put(x + 1, y + 2, l); _c.Put(x, y + 3, l);
            _c.Put(x + 3, y + 3, l); _c.Put(x + 4, y + 2, l); _c.Put(x + 1, y + 4, l);
        }

        // an iron key cap that fits a short word (ESC)
        void KeyboxW(string k, int x, int y)
        {
            int w = HudCanvas.TinyW(k) + 6;
            _c.Panel(x, y, w, 11, HudCanvas.g7, Iron);
            _c.Tiny(k, x + 3, y + 3, HudCanvas.k0, HudCanvas.None);
        }

        void DrawTrade(TradeWindow tw, float t)
        {
            var m = tw.Current;
            var inv = tw.Bag;
            int rise = Mathf.Clamp(8 - Mathf.RoundToInt(tw.OpenAge / 0.14f * 8f), 0, 8);
            // as tall as its lines: heading, the goods (and "Compra:"), four lines about the chosen one, the footer
            int listH = tw.Rows * TrRowH + (tw.HasSellRow ? 16 : 0);
            int h = TrRowsY + listH + 8 + TrInfoLines * 11 + 30;
            int x = TrX, y = (HudCanvas.H - h) / 2 - 6 + rise, w = TrW;
            Color32 paper = HudCanvas.p1, rule = HudCanvas.p0, ink = HudCanvas.k1, ink2 = HudCanvas.k2, faded = HudCanvas.k4;

            // shadow under the sheet, then the sheet with a deckled right and bottom edge
            _c.Dith(x + 3, y + 3, w, h, HudCanvas.k0, 9);
            for (int j = 0; j < h; j++)
            {
                int cut = j < 7 ? 0 : Hash2(j / 2, 7) % 3;
                int ww = w - cut;
                if (j >= h - 3) continue;
                _c.Rect(x, y + j, ww, 1, paper);
                _c.Put(x + ww - 1, y + j, rule);
            }
            for (int i = 0; i < w - 2; i++)
            {
                int depth = 3 - Hash2(i / 2, 31) % 3;           // 1 to 3 rows of torn paper at the bottom
                for (int k = 0; k < depth; k++) _c.Put(x + i, y + h - 3 + k, k == depth - 1 ? rule : paper);
            }
            // grain of the paper
            for (int j = 2; j < h - 3; j++)
                for (int i = 2; i < w - 4; i++)
                {
                    int hv = Hash2(i, j) % 97;
                    if (hv == 0) _c.Put(x + i, y + j, rule);
                    else if (hv == 1) _c.Put(x + i, y + j, HudCanvas.k5);
                }
            // binding on the left: the fold and the holes of the stitches
            _c.VL(x + 9, y + 2, h - 6, rule);
            for (int j = y + 8; j < y + h - 8; j += 12) { _c.Put(x + 4, j, HudCanvas.k3); _c.Put(x + 5, j, HudCanvas.k3); _c.Put(x + 4, j + 1, HudCanvas.k4); _c.Put(x + 5, j + 1, ink2); }
            // dog-ear at the top right
            for (int k = 0; k < 7; k++) { _c.HL(x + w - 7 + k, y + k, 7 - k, HudCanvas.k0); }
            for (int k = 0; k < 7; k++) { _c.HL(x + w - 8, y + k, k + 1, HudCanvas.p0); _c.Put(x + w - 8 + k, y + k, HudCanvas.k4); }
            _c.Dith(x + w - 10, y + 7, 9, 2, HudCanvas.k5, 6);
            // the stain of each owner
            if (m.stain == "hierba")
            {
                int sx = x + w - 38, sy = y + 15;
                for (int j = -9; j <= 9; j++)
                    for (int i = -12; i <= 12; i++)
                    {
                        float d = (i * i) / 144f + (j * j) / 81f;
                        if (d > 1f) continue;
                        if (d > 0.78f && Hash2(i + 50, j) % 3 != 0) _c.Put(sx + i, sy + j, HudCanvas.m1);
                        else if (d < 0.6f && HudCanvas.Bay(sx + i, sy + j) < 3) _c.Put(sx + i, sy + j, HudCanvas.p0);
                    }
            }
            else if (m.stain == "tinta")
            {
                int sx = x + w - 30, sy = y + 18;
                for (int j = -4; j <= 4; j++)
                    for (int i = -5; i <= 5; i++)
                    {
                        float d = (i * i) / 25f + (j * j) / 16f + (Hash2(i, j + 9) % 5) * 0.06f;
                        if (d <= 0.7f) _c.Put(sx + i, sy + j, HudCanvas.v0);
                        else if (d <= 1f) _c.Put(sx + i, sy + j, HudCanvas.v1);
                    }
                _c.Put(sx + 8, sy + 3, HudCanvas.v1); _c.Put(sx - 7, sy + 5, HudCanvas.v1); _c.Put(sx + 6, sy - 6, HudCanvas.v0); _c.Put(sx + 10, sy - 1, HudCanvas.v1);
            }

            // heading, underlined by hand
            int tx = x + 22;
            int tw0 = Text(m.title, tx, y + 8, ink, HudCanvas.None);
            for (int i = 0; i < tw0 + 4; i++) _c.Put(tx - 2 + i, y + 20 + ((i / 4) % 3 == 1 ? 1 : 0), ink2);
            Text(m.subtitle, tx, y + 24, faded, HudCanvas.None);
            bool barterCol = false;
            foreach (var o in m.offers) if (o.herbs > 0) barterCol = true;
            int xr2 = x + w - 16;                             // right edge of the herb price
            int xr1 = barterCol ? x + w - 52 : x + w - 16;    // right edge of the coin price
            InkCoin(xr1 - 5, y + 30, false);
            if (barterCol) InkHerb(xr2 - 4, y + 29, false);

            // margin line, dotted in red ink
            for (int j = y + TrRowsY - 4; j < y + h - 8; j += 2) _c.Put(x + 19, j, HudCanvas.r2);

            _trRows.Clear(); _trCoin.Clear(); _trHerb.Clear();
            int coins = Purse.Coins, herbs = Merchants.Herbs(inv);
            int rows = tw.Rows;
            int ry = y + TrRowsY;
            for (int r = 0; r < rows; r++)
            {
                bool sell = tw.IsSellRow(r);
                if (sell)
                {
                    ry += 4;
                    Text("Compra:", tx, ry, faded, HudCanvas.None);
                    ry += 12;
                }
                bool sel = r == tw.Cursor;
                var row = new RectInt(x + 20, ry - 2, w - 28, TrRowH);
                _trRows.Add(row);
                if (sel)
                {
                    _c.Dith(row.x + 1, row.y + 1, row.width - 2, row.height - 3, HudCanvas.bo, 7);
                    // the ink pointer in the margin
                    _c.VL(x + 13, ry + 3, 5, ink); _c.VL(x + 14, ry + 4, 3, ink); _c.Put(x + 15, ry + 5, ink);
                }
                _c.HL(x + 20, ry + TrRowH - 3, w - 28, rule);

                if (sell)
                {
                    // a dried herb for the doctor; the pedlar leafs through what he carries (left and right)
                    var selling = tw.SellItem;
                    int have = tw.SellCount;
                    var icon = selling != null ? Icon(selling.Id, 16) : null;
                    if (icon != null) _c.Blit(icon, x + 22, ry - 1);
                    int nw = Text(selling != null ? _f.Fit(selling.DisplayName, 90) : "Nada", x + 41, ry + 2, have > 0 ? ink : faded, HudCanvas.None);
                    _c.Tiny("x" + have, x + 44 + nw, ry + 5, faded, HudCanvas.None);
                    if (tw.SellKinds > 1)
                    {
                        int ax = x + 58 + nw, ay = ry + 5;
                        _c.Put(ax, ay + 1, ink2); _c.VL(ax + 1, ay, 3, ink2);
                        _c.VL(ax + 6, ay, 3, ink2); _c.Put(ax + 7, ay + 1, ink2);
                    }
                    string pay = Merchants.SellPrice(m, selling).ToString();
                    int pw = _f.Measure(pay);
                    Text(pay, xr2 - 8 - pw, ry + 2, have > 0 ? ink : faded, HudCanvas.None);
                    InkCoin(xr2 - 5, ry + 4, have <= 0);
                    int lw = _f.Measure("te paga");
                    Text("te paga", xr2 - 12 - pw - lw, ry + 2, faded, HudCanvas.None);
                    _trCoin.Add(new RectInt(xr2 - 14 - pw - lw, ry - 2, pw + lw + 16, TrRowH));
                    _trHerb.Add(new RectInt(0, 0, 0, 0));
                    if (tw.TickRow == r) Check(xr2 - 26 - pw - lw, ry + 3, tw.TickAge);
                    ry += TrRowH;
                    continue;
                }

                var o = m.offers[r];
                var item = Merchants.Item(o.item);
                int left = Merchants.Left(m, o);
                bool out0 = left <= 0;
                _c.Blit(Icon(o.item, 16), x + 22, ry - 1);
                string name = item != null ? item.DisplayName : o.item;
                int nx = x + 41;
                int nameW = Text(_f.Fit(name, xr1 - nx - 40), nx, ry + 2, out0 ? faded : ink, HudCanvas.None);
                // what is left: tally strokes after the name
                int sx = nx + nameW + 5;
                for (int k = 0; k < left; k++) { _c.VL(sx + k * 3, ry + 3, 7, ink2); _c.Put(sx + k * 3, ry + 2, faded); }
                if (out0)
                {
                    for (int i = 0; i < nameW + 4; i++) _c.Put(nx - 2 + i, ry + 7 + ((i / 6) % 2), ink2);
                    _c.Tiny("0", sx, ry + 4, HudCanvas.r1, HudCanvas.None);
                }
                // coin price
                int price = Merchants.Price(o);
                bool canCoin = !out0 && coins >= price;
                string cp = price.ToString();
                int cw = _f.Measure(cp);
                Text(cp, xr1 - 8 - cw, ry + 2, canCoin ? ink : faded, HudCanvas.None);
                InkCoin(xr1 - 5, ry + 4, !canCoin);
                _trCoin.Add(new RectInt(xr1 - 10 - cw, ry - 2, cw + 12, TrRowH));
                // herb price (barter)
                if (o.herbs > 0)
                {
                    bool canHerb = !out0 && herbs >= o.herbs;
                    Text("o", xr1 + 5, ry + 2, faded, HudCanvas.None);
                    string hp = o.herbs.ToString();
                    int hw = _f.Measure(hp);
                    Text(hp, xr2 - 7 - hw, ry + 2, canHerb ? ink : faded, HudCanvas.None);
                    InkHerb(xr2 - 4, ry + 3, !canHerb);
                    _trHerb.Add(new RectInt(xr2 - 9 - hw, ry - 2, hw + 11, TrRowH));
                }
                else _trHerb.Add(new RectInt(0, 0, 0, 0));
                if (tw.TickRow == r) Check(sx + Mathf.Max(0, left) * 3 + 3, ry + 3, tw.TickAge);
                ry += TrRowH;
            }

            // what the chosen line is (or what just happened)
            int dy = y + TrRowsY + listH + 6;
            for (int i = x + 22; i < x + w - 12; i += 3) _c.Put(i, dy - 3, rule);
            string flash = tw.Flash;
            int cur = tw.Cursor;
            if (tw.IsSellRow(cur))
            {
                Text(_f.Fit(flash.Length > 0 ? flash : tw.SellKinds > 1 ? "Izquierda y derecha: qué le ofreces." : "Las compra para sus brebajes. Paga poco.", w - 34), tx, dy, flash.Length > 0 ? HudCanvas.r1 : ink2, HudCanvas.None);
            }
            else if (cur >= 0 && cur < m.offers.Length)
            {
                var item = Merchants.Item(m.offers[cur].item);
                int line = 0;
                if (flash.Length > 0) { Text(_f.Fit(flash, w - 34), tx, dy, HudCanvas.r1, HudCanvas.None); line = 1; }
                else if (item != null)
                {
                    var eff = _f.Wrap(item.EffectText(HeroOrigin.RemedyPower(item)), w - 34, 2);
                    for (int i = 0; i < eff.Count; i++) Text(eff[i], tx, dy + i * 11, ink2, HudCanvas.None);
                    line = eff.Count;
                }
                if (item != null)
                {
                    var lines = _f.Wrap(item.Description, w - 34, TrInfoLines - line);
                    for (int i = 0; i < lines.Count; i++) Text(lines[i], tx, dy + (line + i) * 11, faded, HudCanvas.None);
                }
            }

            // what you carry, and the keys
            int fy = y + h - 21;
            int fx = Text("Tienes", tx, fy, ink2, HudCanvas.None) + tx + 5;
            string cs = coins.ToString();
            fx += Text(cs, fx, fy, ink, HudCanvas.None) + 3;
            InkCoin(fx, fy + 2, false);
            fx += 12;
            string hs = herbs.ToString();
            fx += Text(hs, fx, fy, ink, HudCanvas.None) + 3;
            InkHerb(fx, fy + 1, false);
            int kx = x + w - 14;
            string back = InputBindings.BackLabel, accept = InputBindings.AcceptLabel, herbKey = InputBindings.Label(GameAction.Light);
            kx -= KeyW(back);
            Keybox(back, kx, fy - 1);
            if (barterCol && !tw.IsSellRow(tw.Cursor))
            {
                kx -= _f.Measure("hierbas") + KeyW(herbKey) + 10;
                Keybox(herbKey, kx, fy - 1);
                Text("hierbas", kx + KeyW(herbKey) + 3, fy, ink2, HudCanvas.None);
                kx -= _f.Measure("monedas") + KeyW(accept) + 10;
                Keybox(accept, kx, fy - 1);
                Text("monedas", kx + KeyW(accept) + 3, fy, ink2, HudCanvas.None);
            }
            else
            {
                string verb = tw.IsSellRow(tw.Cursor) ? "vender" : "comprar";
                kx -= _f.Measure(verb) + KeyW(accept) + 10;
                Keybox(accept, kx, fy - 1);
                Text(verb, kx + KeyW(accept) + 3, fy, ink2, HudCanvas.None);
            }
        }

        // a red check mark written in a quick stroke (drawn pixel by pixel over its first quarter second)
        void Check(int x, int y, float age)
        {
            int[] px = { 0, 1, 2, 3, 4, 5, 6, 7 };
            int[] py = { 4, 5, 6, 5, 4, 3, 2, 1 };
            int n = Mathf.Clamp(Mathf.CeilToInt(age / 0.25f * px.Length), 1, px.Length);
            for (int i = 0; i < n; i++) { _c.Put(x + px[i], y + py[i], HudCanvas.r1); _c.Put(x + px[i], y + py[i] + 1, HudCanvas.r1); }
        }

        // ------------------------------------------------------------------------------------------ dialogue (368 x 72)

        // Leather box along the bottom, where the belt was, with the speaker's portrait in an iron well that stands
        // over its top edge and the name on a tab. 64 px portraits rendered in Blender (tools/blender/retratos_npc.py).
        const int DlgX = 56, DlgY = 190, DlgW = 368, DlgH = 72, DlgTextX = DlgX + 90, DlgTextW = DlgW - 90 - 10, DlgLines = 4;

        List<string> PaginateDialogue(string text)
        {
            var pages = new List<string>();
            var lines = _f.Wrap(text, DlgTextW, 999);
            for (int i = 0; i < lines.Count; i += DlgLines)
                pages.Add(string.Join("\n", lines.GetRange(i, Mathf.Min(DlgLines, lines.Count - i)).ToArray()));
            return pages;
        }

        Sprite32 Portrait(string id, string mood)
        {
            if (string.IsNullOrEmpty(id)) return null;
            Sprite32 s;
            if (_portraits.TryGetValue(id + "_" + mood, out s)) return s;
            return _portraits.TryGetValue(id + "_neutral", out s) ? s : null;
        }

        // answer rows of the last frame drawn (canvas pixels), for the mouse
        readonly List<RectInt> _choiceRows = new List<RectInt>();

        // the mouse in the dialogue: over an answer selects it, a click picks it; a click on the box goes on
        void DialogueMouse()
        {
            var d = _dialogue;
            var m = Mouse.current;
            if (d == null || !d.IsOpen || m == null || _view == null) return;
            Vector2Int p;
            if (!MouseOnCanvas(m.position.ReadValue(), out p)) return;
            bool click = m.leftButton.wasPressedThisFrame;
            if (d.Choosing)
            {
                bool moved = m.delta.ReadValue().sqrMagnitude > 0.01f;
                for (int i = 0; i < _choiceRows.Count; i++)
                {
                    var r = _choiceRows[i];
                    if (p.x < r.xMin || p.x >= r.xMax || p.y < r.yMin || p.y >= r.yMax) continue;
                    if (moved || click) d.Hover(i);
                    if (click) d.Pick(i);
                    return;
                }
                return;
            }
            if (click && p.x >= DlgX && p.x < DlgX + DlgW && p.y >= DlgY - 8 && p.y < DlgY + DlgH) d.Advance();
        }

        // screen point -> pixel of the 480 x 270 canvas (false outside it)
        bool MouseOnCanvas(Vector2 screen, out Vector2Int p)
        {
            p = default(Vector2Int);
            var rt = _view.rectTransform;
            var cv = _view.canvas;
            Camera cam = cv != null && cv.renderMode != RenderMode.ScreenSpaceOverlay ? cv.worldCamera : null;
            Vector2 local;
            if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(rt, screen, cam, out local)) return false;
            Rect r = rt.rect;
            float u = (local.x - r.xMin) / r.width, v = (r.yMax - local.y) / r.height;
            if (u < 0f || u >= 1f || v < 0f || v >= 1f) return false;
            p = new Vector2Int((int)(u * HudCanvas.W), (int)(v * HudCanvas.H));
            return true;
        }

        // A question with nobody talking (resting or sleeping at a refuge): a small leather panel where the prompt
        // was, with the title, a line or two and the answers. The mouse uses the same rows as the dialogue.
        void DrawQuestion(DialogueBox d)
        {
            var ch = d.Choices;
            int w = _f.Measure(d.Speaker) + 24;
            foreach (var s in d.Says) w = Mathf.Max(w, _f.Measure(s) + 24);
            for (int i = 0; i < ch.Count; i++) w = Mathf.Max(w, _f.Measure(ch[i].Label) + 30);
            w = Mathf.Min(w, 340);
            int h = 22 + d.Says.Length * 12 + 6 + ch.Count * 13 + 6;
            int rise = Mathf.Clamp(5 - Mathf.RoundToInt(d.OpenAge / 0.12f * 5f), 0, 5);
            int x = 240 - w / 2, y = 224 - h + rise;
            _c.Panel(x, y, w, h, HudCanvas.k2, Leather);
            IronCorners(x, y, w, h, 5);
            TextC(d.Speaker, 240, y + 8, HudCanvas.bo, HudCanvas.None);
            int ty = y + 22;
            foreach (var s in d.Says) { TextC(_f.Fit(s, w - 14), 240, ty, HudCanvas.p0, HudCanvas.None); ty += 12; }
            for (int i = x + 8; i < x + w - 8; i += 3) _c.Put(i, ty + 1, HudCanvas.k4);
            ty += 6;
            _choiceRows.Clear();
            for (int i = 0; i < ch.Count; i++)
            {
                int ry = ty + i * 13;
                bool sel = i == d.ChoiceIndex, en = ch[i].Enabled;
                if (sel && en)
                {
                    _c.Rect(x + 5, ry, w - 10, 12, HudCanvas.k3);
                    _c.VL(x + 9, ry + 3, 5, HudCanvas.bo); _c.VL(x + 10, ry + 4, 3, HudCanvas.bo); _c.Put(x + 11, ry + 5, HudCanvas.bo);
                }
                Text(_f.Fit(ch[i].Label, w - 24), x + 16, ry + 3, en ? (sel ? HudCanvas.bo : HudCanvas.g9) : HudCanvas.k5, HudCanvas.None);
                _choiceRows.Add(new RectInt(x + 4, ry, w - 8, 13));
            }
        }

        void DrawDialogue(float t)
        {
            var d = _dialogue;
            if (d.Plain) { DrawQuestion(d); return; }
            int rise = Mathf.Clamp(6 - Mathf.RoundToInt(d.OpenAge / 0.12f * 6f), 0, 6);   // slides up into place
            int x = DlgX, y = DlgY + rise, w = DlgW, h = DlgH;
            _c.Panel(x, y, w, h, HudCanvas.k2, Leather);
            for (int i = x + 4; i < x + w - 4; i += 3) { _c.Put(i, y + 3, HudCanvas.k4); _c.Put(i, y + h - 4, HudCanvas.k4); }
            IronCorners(x, y, w, h, 6);

            // portrait well
            int px = x + 12, py = y - 8;
            _c.Panel(px, py, 68, 68, HudCanvas.k1, Iron);
            _c.Dith(px + 2, py + 2, 64, 64, HudCanvas.s0, 4);
            var sp = Portrait(d.PortraitId, d.Mood);
            if (sp != null) _c.Blit(sp, px + 2 + (64 - sp.w) / 2, py + 2 + (64 - sp.h));
            else _c.Bits(Mist, px + 32, py + 30, Map(HudCanvas.k3, HudCanvas.k2));
            _c.Put(px + 3, py + 3, HudCanvas.g9); _c.Put(px + 64, py + 3, HudCanvas.g9);
            _c.Put(px + 3, py + 64, HudCanvas.g7); _c.Put(px + 64, py + 64, HudCanvas.g7);

            // name tab
            string name = _f.Fit(d.Speaker ?? string.Empty, DlgTextW - 20);
            if (name.Length > 0)
            {
                int nw = _f.Measure(name) + 14, nx = DlgTextX - 6, ny = y - 12;
                _c.Panel(nx, ny, nw, 15, HudCanvas.k1, Leather);
                Text(name, nx + 7, ny + 4, HudCanvas.bo, HudCanvas.None);
            }

            // text, revealed over the pre-wrapped page so words never jump lines while they type
            string page = d.PageText ?? string.Empty;
            int shown = d.ShownChars, n = 0, ty = y + 10;
            foreach (var line in page.Split('\n'))
            {
                int take = Mathf.Clamp(shown - n, 0, line.Length);
                if (take > 0) Text(line.Substring(0, take), DlgTextX, ty, HudCanvas.g9, HudCanvas.None);
                n += line.Length + 1;
                ty += 12;
            }

            // the answers, in a leather panel over the right of the box (claude/capitulo-1-logica.md)
            _choiceRows.Clear();
            if (d.Choosing)
            {
                var ch = d.Choices;
                const int MarkW = HudSymbols.Size + 3;
                int pw = 0;
                for (int i = 0; i < ch.Count; i++) pw = Mathf.Max(pw, _f.Measure(ch[i].Label) + (ch[i].mark != null ? MarkW : 0));
                pw = Mathf.Min(pw + 24, 300);
                int ph = ch.Count * 12 + 8, cx = x + w - pw, cy = y - 18 - ph;
                // the chosen answer comes from who he is: a tab over the panel says from what ("Ratero", "Labia 4")
                string from = d.ChoiceIndex < ch.Count ? ch[d.ChoiceIndex].MarkLabel : string.Empty;
                if (from.Length > 0)
                {
                    int fw = _f.Measure(from) + 14;
                    _c.Panel(cx + 6, cy - 12, fw, 15, HudCanvas.k1, Leather);
                    Text(from, cx + 13, cy - 8, HudCanvas.p1, HudCanvas.None);
                }
                _c.Panel(cx, cy, pw, ph, HudCanvas.k2, Leather);
                IronCorners(cx, cy, pw, ph, 4);
                for (int i = 0; i < ch.Count; i++)
                {
                    int ry = cy + 4 + i * 12;
                    bool sel = i == d.ChoiceIndex, en = ch[i].Enabled;
                    if (sel && en)
                    {
                        _c.Rect(cx + 3, ry, pw - 6, 11, HudCanvas.k3);
                        // a small arrowhead before the chosen answer
                        _c.VL(cx + 6, ry + 3, 5, HudCanvas.bo); _c.VL(cx + 7, ry + 4, 3, HudCanvas.bo); _c.Put(cx + 8, ry + 5, HudCanvas.bo);
                    }
                    int tx = cx + 12;
                    bool own = ch[i].mark != null && ch[i].need == 0;
                    if (ch[i].mark != null)
                    {
                        HudSymbols.Draw(_c, ch[i].mark, tx, ry, en ? HudSymbols.Ink.Kind : HudSymbols.Ink.Dim);
                        tx += MarkW;
                    }
                    Text(_f.Fit(ch[i].Label, cx + pw - 8 - tx), tx, ry + 2, !en ? HudCanvas.k5 : sel ? HudCanvas.bo : own ? HudCanvas.p1 : HudCanvas.g9, HudCanvas.None);
                    _choiceRows.Add(new RectInt(cx + 2, ry, pw - 4, 12));
                }
                return;
            }

            // advance hint, once the page is out
            if (!d.Typing)
            {
                string hint = d.LastPage ? "cerrar" : "seguir", key = InputBindings.AcceptLabel;
                int hx = x + w - 12 - (_f.Measure(hint) + KeyW(key) + 4), hy = y + h - 17;
                Keybox(key, hx, hy);
                bool on = ((int)(t * 2.5f) & 1) == 0;
                Text(hint, hx + KeyW(key) + 4, hy + 2, on ? HudCanvas.k5 : HudCanvas.k4, HudCanvas.None);
            }
        }

        // ------------------------------------------------------------------------------------------ the botica (bag)

        void DrawBotica(float t)
        {
            if (_inv == null) return;
            int cols = BoticaWindow.Columns, rows = _botica.Rows, cap = _inv.BagCapacity;
            int gw = cols * 24 - 2, gh = rows * 24 - 2;
            int w = 8 + gw + 12 + 94 + 8, dy = 18 + Mathf.Max(gh, 46) + 6, h = dy + 11 * 3 + 16;
            int x = 8, y = rows > 3 ? 46 : 68;          // the pedlar's bag has one more row: it opens higher up
            // the lid stands open above the box, hinged with iron; it lifts over the first moments
            int lift = Mathf.Clamp(Mathf.RoundToInt(_botica.OpenAge / 0.12f * 10f), 2, 10);
            for (int k = 0; k < lift; k++)
            {
                int yy = y - lift + k;
                _c.HL(x + 6 + k, yy, w - 12 - 2 * k, k == 0 ? HudCanvas.k0 : (k % 3 != 0 ? HudCanvas.k2 : HudCanvas.k1));
                _c.Put(x + 5 + k, yy, HudCanvas.k0); _c.Put(x + w - 7 - k, yy, HudCanvas.k0);
            }
            WoodPanel(x, y, w, h);
            _c.Rect(x + 20, y - 2, 6, 4, HudCanvas.g7); _c.Rect(x + w - 26, y - 2, 6, 4, HudCanvas.g7);
            _c.Put(x + 21, y - 1, HudCanvas.g9); _c.Put(x + w - 25, y - 1, HudCanvas.g9);
            int sp = x + 8 + gw + 5, spH = 18 + Mathf.Max(gh, 46) + 2;
            _c.VL(sp, y + 3, spH, HudCanvas.k0); _c.VL(sp + 1, y + 3, spH, HudCanvas.k3);
            _c.HL(x + 3, y + 3 + spH, w - 6, HudCanvas.k0); _c.HL(x + 3, y + 4 + spH, w - 6, HudCanvas.k3);

            Text("Morral", x + 8, y + 6, HudCanvas.bo, HudCanvas.None);
            string fill = _inv.Bag.Count + "/" + cap;
            _c.Tiny(fill, x + 8 + gw - HudCanvas.TinyW(fill), y + 7, HudCanvas.k5, HudCanvas.None);
            for (int i = 0; i < cap; i++)
            {
                int sx = x + 8 + (i % cols) * 24, sy = y + 18 + (i / cols) * 24;
                var st = i < _inv.Bag.Count ? _inv.Bag[i] : null;
                bool has = st != null && st.item != null;
                Slot(sx, sy, 22, has ? st.item.Id : null, has ? st.count : 0, Cell, HudCanvas.k0, i == _botica.Cursor, has ? Initial(st.item.DisplayName) : null);
            }

            int ex = x + 8 + gw + 12;
            Text("Puesto", ex, y + 6, HudCanvas.bo, HudCanvas.None);
            // the purse: a little tarnished coin and the count, at the right of the header
            {
                string coins = BrumaPx.World.Purse.Coins.ToString();
                int cx2 = x + w - 8;
                TextR(coins, cx2, y + 6, BrumaPx.World.Purse.Coins > 0 ? HudCanvas.g9 : HudCanvas.k5, HudCanvas.None);
                int ox = cx2 - _f.Measure(coins) - 8, oy = y + 7;
                _c.Rect(ox + 1, oy, 4, 6, HudCanvas.g7); _c.Rect(ox, oy + 1, 6, 4, HudCanvas.g7);
                _c.Rect(ox + 1, oy + 1, 3, 3, HudCanvas.g8); _c.Put(ox + 1, oy + 1, HudCanvas.g9);
                _c.Put(ox + 5, oy + 4, HudCanvas.k1); _c.Put(ox + 4, oy + 5, HudCanvas.k1);
            }
            // clothes on top; under them the coat, the weapon and the shield
            string[] letters = { "C", "T", "B", "P", "A", "-", "E" };
            for (int i = 0; i < 7; i++)
            {
                string id = null, nameForInitial = null;
                if (i < ArmorSlotInfo.Count && _equip != null) { var a = _equip.Worn((ArmorSlot)i); if (a != null) { id = a.Id; nameForInitial = a.DisplayName; } }
                if (i == 5 && _arms != null && _arms.Weapon != null) { id = WeaponIcon(_arms.Weapon); nameForInitial = _arms.Weapon.DisplayName; }
                if (i == 6 && _arms != null && _arms.Shield != null) { id = WeaponIcon(_arms.Shield); nameForInitial = _arms.Shield.DisplayName; }
                int sx = ex + (i % 4) * 24, sy = y + 18 + (i / 4) * 24;
                Slot(sx, sy, 22, id, 1, Cell, HudCanvas.k0, false, id != null ? Initial(nameForInitial) : null);
                if (id == null) _c.Tiny(letters[i], sx + 9, sy + 8, HudCanvas.k3, HudCanvas.None);
            }
            if (_equip != null && _equip.Busy) Text(_f.Fit(_equip.BusyText, 94), ex, y + 18 + 48 + 4, HudCanvas.p1, HudCanvas.None);

            int ty = y + dy, tw = w - 16;
            var sel = _botica.Cursor < _inv.Bag.Count ? _inv.Bag[_botica.Cursor] : null;
            if (sel != null && sel.item != null)
            {
                int nw = Text(_f.Fit(sel.item.DisplayName, tw - 20), x + 8, ty, HudCanvas.bo, HudCanvas.None);
                if (sel.count > 1) _c.Tiny("x" + sel.count, x + 12 + nw, ty + 1, HudCanvas.k5, HudCanvas.None);
                string does = BoticaWindow.MakesSalve(sel.item) ? "En un refugio, tres hacen un ungüento" : sel.item.EffectText(HeroOrigin.RemedyPower(sel.item));
                Text(_f.Fit(does, tw), x + 8, ty + 11, HudCanvas.k5, HudCanvas.None);
                Text(_f.Fit(sel.item.Description, tw), x + 8, ty + 22, HudCanvas.k5, HudCanvas.None);
            }
            else
            {
                Text("Hueco libre", x + 8, ty, HudCanvas.bo, HudCanvas.None);
                Text(_f.Fit(BeltKeys() + ": guardar ese bolsillo aquí", tw), x + 8, ty + 11, HudCanvas.k5, HudCanvas.None);
            }
            string flash = _botica.Flash;
            if (flash.Length > 0) Text(_f.Fit(flash, tw), x + 8, ty + 35, HudCanvas.p1, HudCanvas.None);
            else Text(_f.Fit(InputBindings.Label(GameAction.Light) + ": usar  " + BeltKeys() + ": cinturón  " +
                             InputBindings.Label(GameAction.Bag) + ": cerrar", tw), x + 8, ty + 35, HudCanvas.k5, HudCanvas.None);
        }

        // ------------------------------------------------------------------------------------------ the body window (B)

        int BodyIndex(int mapZone)
        {
            if (_body == null) return -1;
            if (_zoneToBody == null)
            {
                _zoneToBody = new int[ZoneIds.Length];
                for (int z = 0; z < ZoneIds.Length; z++) _zoneToBody[z] = _body.IndexOf(ZoneIds[z]);
            }
            return mapZone >= 0 && mapZone < _zoneToBody.Length ? _zoneToBody[mapZone] : -1;
        }

        void DrawDoll(Sprite32 doll, Sprite32 zones, int x, int y, int selected, float t)
        {
            if (doll == null) return;
            bool blink = ((int)(t * 4f) & 1) == 0;
            _c.Blit(doll, x, y, (c, i, j) =>
            {
                if (zones == null || _body == null) return c;
                var zp = zones.At(i, j);
                if (zp.a < 128) return c;
                int bi = BodyIndex(Mathf.RoundToInt(zp.r / 16f) - 1);
                if (bi < 0) return c;
                Color32 o = c;
                float lvl = _body.Level(bi);
                var stage = _body.Stage(bi);
                if (stage != BrumaStage.Clean && zp.b <= lvl / 100f * 255f + 30f)
                {
                    float lum = 0.3f * c.r + 0.59f * c.g + 0.11f * c.b;
                    if (stage == BrumaStage.Taken) o = HudCanvas.v0;
                    else if (stage == BrumaStage.Infected) o = lum < 70f ? HudCanvas.v0 : HudCanvas.v1;
                    else if (HudCanvas.Bay(x + i, y + j) < 8) o = HudCanvas.v1;
                }
                bool band = zp.g > 128;
                var wound = _body.Wound(bi);
                if (band && wound == WoundState.Bandaged) o = HudCanvas.Bay(x + i, y + j) < 12 ? HudCanvas.bo : HudCanvas.g9;
                if (band && wound == WoundState.Cleaned) o = HudCanvas.r2;
                if (band && wound == WoundState.Open) o = blink ? HudCanvas.alr : HudCanvas.r1;
                bool outline = c.r == HudCanvas.k0.r && c.g == HudCanvas.k0.g && c.b == HudCanvas.k0.b;
                if (outline && bi == selected && blink) o = HudCanvas.bo;
                return o;
            });
        }

        static string Signed(int v) { return (v > 0 ? "+" : string.Empty) + v + " %"; }

        void DrawBodyWindow(float t)
        {
            if (_body == null || _body.Count == 0) return;
            int x = 56, y = 18, w = 368, h = 234;
            _c.Dith(0, 0, HudCanvas.W, HudCanvas.H, HudCanvas.k0, 11);
            WoodPanel(x, y, w, h);
            int sel = Mathf.Clamp(_bodyPanel.Selected, 0, _body.Count - 1);
            var zone = _body.Zone(sel);

            Text("Cuerpo", x + 10, y + 8, HudCanvas.bo, HudCanvas.None);
            TextR("Pausa", x + 144, y + 8, HudCanvas.k5, HudCanvas.None);
            DrawDoll(_dollFront, _zoneFront, x + 2, y + 22, sel, t);
            DrawDoll(_dollBack, _zoneBack, x + 58, y + 22, sel, t);
            TextC("Frente", x + 47, y + 110, HudCanvas.k5, HudCanvas.None);
            TextC("Espalda", x + 109, y + 110, HudCanvas.k5, HudCanvas.None);

            // leader from the selected zone on the front figure to the column on the right
            int mz = System.Array.IndexOf(ZoneIds, zone.id);
            if (mz >= 0 && _frontCentre != null)
            {
                var p = _frontCentre[mz];
                int lx = x + 2 + p.x, ly = y + 22 + p.y;
                _c.HL(lx + 2, ly, x + 152 - lx - 2, HudCanvas.k4);
                int top = y + 14;
                _c.VL(x + 152, Mathf.Min(top, ly), Mathf.Abs(ly - top) + 1, HudCanvas.k4);
                _c.HL(x + 152, top, 4, HudCanvas.k4);
            }

            int cx = x + 160, xr = x + w - 10;
            float level = _body.Level(sel);
            var stage = _body.Stage(sel);
            int cw = Text(zone.displayName, cx, y + 10, HudCanvas.bo, HudCanvas.None);
            cw += Text(BodyStatInfo.StageName(stage), cx + cw + 8, y + 10, stage == BrumaStage.Clean ? HudCanvas.g8 : HudCanvas.v1, HudCanvas.k0) + 8;
            _c.Tiny(Mathf.RoundToInt(level) + "%", cx + cw + 6, y + 11, HudCanvas.bo, HudCanvas.None);

            int ry = y + 26;
            var fx = zone.effects;
            if (fx == null || fx.Length == 0) { Text("Esta zona no quita nada.", cx, ry, HudCanvas.k5, HudCanvas.None); ry += 11; }
            for (int e = 0; fx != null && e < fx.Length && e < 3; e++)
            {
                string label = BodyStatInfo.Label(fx[e].stat);
                if (level < fx[e].startsAt)
                {
                    Text(_f.Fit(label, 130), cx, ry, HudCanvas.g7, HudCanvas.None);
                    TextR("desde " + Mathf.RoundToInt(fx[e].startsAt) + " %", xr, ry, HudCanvas.g7, HudCanvas.None);
                }
                else
                {
                    int now = Mathf.RoundToInt(100f * HeroBody.EffectNow(fx[e], level));
                    Text(_f.Fit(label, 150), cx, ry, HudCanvas.k5, HudCanvas.None);
                    TextR(Signed(now), xr, ry, HudCanvas.p1, HudCanvas.None);
                }
                ry += 11;
            }
            ArmorDef piece = _equip != null ? _equip.PieceCovering(zone.id) : null;
            if (piece == null) Text("Sin prenda sobre esta zona", cx, ry, HudCanvas.g7, HudCanvas.None);
            else { Text(_f.Fit(piece.DisplayName, 140), cx, ry, HudCanvas.k5, HudCanvas.None); TextR("frena " + Mathf.RoundToInt(_body.Cover(sel) * 100f) + " %", xr, ry, HudCanvas.p1, HudCanvas.None); }

            int wy = y + 74;
            Text("Heridas", cx, wy, HudCanvas.bo, HudCanvas.None);
            int shown = 0;
            for (int i = 0; i < _body.Count && shown < 3; i++)
            {
                var ws = _body.Wound(i);
                if (ws == WoundState.None) continue;
                int yy = wy + 12 + shown * 11;
                Color32 c = ws == WoundState.Open ? (((int)(t * 4f) & 1) == 0 ? HudCanvas.alr : HudCanvas.r1) : ws == WoundState.Cleaned ? HudCanvas.r2 : HudCanvas.bo;
                _c.Rect(cx, yy + 1, 5, 5, c); _c.Frame(cx - 1, yy, 7, 7, HudCanvas.k0, c, c);
                Text(ws == WoundState.Open ? "Abierta" : ws == WoundState.Cleaned ? "Limpia" : "Vendada", cx + 10, yy, HudCanvas.bo, HudCanvas.None);
                TextR(_body.Zone(i).displayName, xr, yy, HudCanvas.k5, HudCanvas.None);
                shown++;
            }
            if (shown == 0) Text("Sin heridas.", cx, wy + 12, HudCanvas.k5, HudCanvas.None);

            int ty = y + 122;
            Text("Todo el cuerpo", cx, ty, HudCanvas.bo, HudCanvas.None);
            int lines = 0, hidden = 0;
            for (int s = 0; s < BodyStatInfo.Count; s++)
            {
                int pct = Mathf.RoundToInt((_body.WornMult((BodyStat)s) - 1f) * 100f);
                if (pct == 0) continue;
                if (lines >= 4) { hidden++; continue; }
                Text(BodyStatInfo.Label((BodyStat)s), cx, ty + 12 + lines * 11, HudCanvas.k5, HudCanvas.None);
                TextR(Signed(pct), xr, ty + 12 + lines * 11, HudCanvas.p1, HudCanvas.None);
                lines++;
            }
            if (lines == 0) Text("Todavía no perdiste nada.", cx, ty + 12, HudCanvas.k5, HudCanvas.None);
            if (hidden > 0) TextR("y " + hidden + " más", xr, ty, HudCanvas.k5, HudCanvas.None);

            Text("Resistencia", cx, y + 182, HudCanvas.k5, HudCanvas.None);
            Bar(cx + 62, y + 180, 136, 9, _body.Resistance01, -1f, 2, Iron, false, false, false);
            Text("Bruma", cx, y + 196, HudCanvas.k5, HudCanvas.None);
            Bar(cx + 62, y + 194, 136, 9, _body.Overall01, -1f, 3, Iron, false, false, false);
            if (_body.PalliateLeft > 0f) TextR("Paliativo " + Mathf.CeilToInt(_body.PalliateLeft) + " s", xr, y + 208, HudCanvas.k5, HudCanvas.None);

            // stage legend
            string[] names = { "Limpia", "Expuesta", "Infectada", "Tomada" };
            for (int i = 0; i < 4; i++)
            {
                int lx = x + 12 + (i % 2) * 68, ly = y + 126 + (i / 2) * 13;
                if (i == 0) _c.Rect(lx + 1, ly + 1, 5, 5, HudCanvas.k5);
                else if (i == 1) { _c.Rect(lx + 1, ly + 1, 5, 5, HudCanvas.k5); _c.Dith(lx + 1, ly + 1, 5, 5, HudCanvas.v1, 8); }
                else _c.Rect(lx + 1, ly + 1, 5, 5, i == 2 ? HudCanvas.v1 : HudCanvas.v0);
                _c.Frame(lx, ly, 7, 7, HudCanvas.k0, HudCanvas.k0, HudCanvas.k0);
                Text(names[i], lx + 10, ly, HudCanvas.bo, HudCanvas.None);
            }

            // treatment on the selected zone
            int bandages = _inv != null ? _inv.CountWhere(i => i.ClosesWound) : 0;
            int salves = _inv != null ? _inv.CountWhere(i => i.Disinfects) : 0;
            int cures = _inv != null ? _inv.CountWhere(i => i.Effect == ItemEffect.CureZone) : 0;
            bool pad = InputPump.UsingPad;
            Action(pad ? "X" : "1", "Vendar", bandages, _body.CanBandage(sel), x + 12, y + 160);
            Action(pad ? "Y" : "2", "Ungüento", salves, _body.CanSalve(sel), x + 12, y + 172);
            Action(pad ? "A" : "3", "Curar", cures, _body.CanCure(sel), x + 12, y + 184);
            string flash = _bodyPanel.FlashText;
            if (!string.IsNullOrEmpty(flash)) Text(_f.Fit(flash, 136), x + 12, y + 198, HudCanvas.p1, HudCanvas.None);
            Text(InputBindings.NavLabel + ": zona     " + InputBindings.Label(GameAction.Body) + ": cerrar", x + 12, y + h - 18, HudCanvas.k5, HudCanvas.None);
        }

        void Action(string key, string label, int count, bool can, int x, int y)
        {
            bool on = can && count > 0;
            Keybox(key, x, y - 2);
            Text(label, x + 13, y, on ? HudCanvas.bo : HudCanvas.g7, HudCanvas.None);
            _c.Tiny("x" + count, x + 70, y + 1, on ? HudCanvas.bo : HudCanvas.g7, HudCanvas.None);
        }

        // ------------------------------------------------------------------------------------------ keys on screen (2026-12-25)

        /// <summary>Width of a key box with that label.</summary>
        static int KeyW(string k)
        {
            k = (k ?? string.Empty).ToUpperInvariant();
            return k.Length > 1 ? HudCanvas.TinyW(k) + 6 : 9;
        }

        /// <summary>The four belt keys ("A S D F", or the cross on a gamepad).</summary>
        static string BeltKeys()
        {
            if (InputPump.UsingPad) return "Cruceta";
            return InputBindings.Label(GameAction.Belt1) + " " + InputBindings.Label(GameAction.Belt2) + " " +
                   InputBindings.Label(GameAction.Belt3) + " " + InputBindings.Label(GameAction.Belt4);
        }

        /// <summary>A line of key boxes and words: "[C] rodar  [V] guardia".</summary>
        int KeyLine(string[] keys, string[] words, int x, int y, Color32 ink)
        {
            int cx = x;
            for (int i = 0; i < keys.Length; i++)
            {
                if (!string.IsNullOrEmpty(keys[i])) { Keybox(keys[i], cx, y - 2); cx += KeyW(keys[i]) + 3; }
                if (i < words.Length && !string.IsNullOrEmpty(words[i])) { cx += Text(words[i], cx, y, ink, HudCanvas.None) + 8; }
            }
            return cx - x;
        }

        static int KeyLineW(HudFont f, string[] keys, string[] words)
        {
            int w = 0;
            for (int i = 0; i < keys.Length; i++)
            {
                if (!string.IsNullOrEmpty(keys[i])) w += KeyW(keys[i]) + 3;
                if (i < words.Length && !string.IsNullOrEmpty(words[i])) w += f.Measure(words[i]) + 8;
            }
            return w;
        }

        // the "talk" bubble over the NPC the hero can talk to: a small leather tag with the interact key
        void DrawTalkBubble()
        {
            var hero = _combat != null ? _combat.hero : null;
            var npc = hero != null ? hero.PromptNpc : null;
            if (npc == null || hero.sceneCamera == null) return;
            Vector3 vp = hero.sceneCamera.WorldToViewportPoint(npc.PromptPoint);
            if (vp.z < 0f) return;
            string key = InputBindings.Label(GameAction.Interact);
            int kw = KeyW(key), w = kw + 6 + 9;
            int x = Mathf.RoundToInt(vp.x * HudCanvas.W) - w / 2, y = Mathf.RoundToInt((1f - vp.y) * HudCanvas.H) - 21;
            x = Mathf.Clamp(x, 2, HudCanvas.W - w - 2);
            y = Mathf.Clamp(y, 2, HudCanvas.H - 20);
            _c.Panel(x, y, w, 14, HudCanvas.k2, Leather);
            // the tail of the bubble
            _c.Put(x + w / 2 - 1, y + 14, HudCanvas.k0); _c.Put(x + w / 2, y + 14, HudCanvas.k0); _c.Put(x + w / 2, y + 15, HudCanvas.k0);
            Keybox(key, x + 3, y + 2);
            // three dots: someone to talk to
            for (int i = 0; i < 3; i++) _c.Rect(x + kw + 4 + i * 3, y + 9, 2, 2, HudCanvas.g9);
        }

        // the herbalist's eye (BackgroundSkill.ManoVerde): a leather tag over the herbs around him, further than he can
        // see through the fog; past the edge of the picture it waits there, with an arrowhead pointing their way
        const float HerbEyeNear = 3f, HerbEyeFar = 34f;
        List<Vector3> _herbSpots;

        void DrawHerbMarks()
        {
            if (!HeroOrigin.Has(BackgroundSkill.ManoVerde) || Underground.Current != null || !MapGrid.Loaded) return;
            var cam = _combat.hero != null ? _combat.hero.sceneCamera : null;
            if (cam == null) return;
            if (_herbSpots == null)
            {
                _herbSpots = new List<Vector3>();
                foreach (var m in MapGrid.File.markers) if (m != null && m.type == "hierbas") _herbSpots.Add(new Vector3(m.x, 0f, m.z));
            }
            Vector3 hp = _combat.transform.position;
            foreach (var at in _herbSpots)
            {
                Vector3 d = at - hp;
                d.y = 0f;
                if (d.magnitude < HerbEyeNear || d.magnitude > HerbEyeFar) continue;
                if (BrumaPx.Save.WorldState.LootTaken.Contains(BrumaPx.Save.WorldState.PlaceKey("suelo", at))) continue;
                Vector3 vp = cam.WorldToViewportPoint(at + Vector3.up * 0.9f);
                int wx = Mathf.RoundToInt(vp.x * HudCanvas.W), wy = Mathf.RoundToInt((1f - vp.y) * HudCanvas.H);
                // clear of the bars (top left), the clock (top right) and the belt
                int x = Mathf.Clamp(wx, 18, HudCanvas.W - 19), y = Mathf.Clamp(wy, 76, HudCanvas.H - 60);
                Slot(x - 10, y - 10, 20, Merchants.HerbId, 0, Leather, HudCanvas.k2, false, null);
                for (int k = 0; k < 4; k++)       // the arrowhead, four pixels deep
                {
                    if (wx < x) _c.VL(x - 12 - k, y - 3 + k, 7 - 2 * k, HudCanvas.k0);
                    else if (wx > x) _c.VL(x + 11 + k, y - 3 + k, 7 - 2 * k, HudCanvas.k0);
                    if (wy < y) _c.HL(x - 3 + k, y - 12 - k, 7 - 2 * k, HudCanvas.k0);
                    else if (wy > y) _c.HL(x - 3 + k, y + 11 + k, 7 - 2 * k, HudCanvas.k0);
                }
            }
        }

        // first-time key hints (FirstSteps): a leather tag at the top, under the clock row
        void DrawHint(float t)
        {
            var h = FirstSteps.Current;
            if (h == null) return;
            int w = KeyLineW(_f, h.keys, h.words) + 12, x = 240 - w / 2, y = 40;
            int rise = Mathf.Clamp(5 - Mathf.RoundToInt(h.Age / 0.1f), 0, 5);
            _c.Panel(x, y - rise, w, 16, HudCanvas.k2, Leather);
            IronCorners(x, y - rise, w, 16, 4);
            KeyLine(h.keys, h.words, x + 6, y - rise + 5, HudCanvas.g9);
        }

        void DrawDebugLine()
        {
            if (!_showDebug) return;
            string s = MapWorld.DebugLine + "   " + HeroOrigin.DebugText + (_clock != null ? "   " + _clock.DebugText : string.Empty) +
                       "   " + Mathf.RoundToInt(1f / Mathf.Max(0.0001f, Time.smoothDeltaTime)) + " fps";
            _c.Rect(0, 258, Mathf.Min(HudCanvas.W, _f.Measure(s) + 6), 12, HudCanvas.k0);
            Text(_f.Fit(s, HudCanvas.W - 6), 3, 259, HudCanvas.g9, HudCanvas.None);
        }
    }
}
