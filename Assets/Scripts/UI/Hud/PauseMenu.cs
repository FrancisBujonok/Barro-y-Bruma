using System.Collections.Generic;
using BrumaPx.Audio;
using BrumaPx.Combat;
using BrumaPx.Player;
using BrumaPx.World;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace BrumaPx.UI.Hud
{
    /// <summary>
    /// The pause menu (Esc in the game, when no other window is open). The game stops; three entries: go on,
    /// options (the same volumes and full screen as the title menu, saved the same way) and back to the title menu,
    /// which asks first because the game is only saved when resting. PixelHud draws it (leather and iron, like the
    /// rest of the HUD) and handles the mouse over its rows. 2026-12-24, pending since claude/menu-inicio.md.
    /// 2026-12-25: Start opens it too (gamepad); "Cómo se juega" shows the guide again and Opciones > Controles
    /// changes the keys (ControlsWindow).
    /// </summary>
    public sealed class PauseMenu : MonoBehaviour
    {
        public enum Page { Main, Options, Confirm }

        public static PauseMenu Instance { get; private set; }
        public static readonly string[] VolNames = { "Volumen general", "Música", "Ambiente", "Efectos", "Interfaz" };

        public bool IsOpen { get; private set; }
        public Page Current { get; private set; }
        public int Selected { get; private set; }
        public readonly List<string> Items = new List<string>();
        public float OpenAge { get { return Time.unscaledTime - _openedAt; } }

        HeroCombat _combat;
        Health _health;
        float _openedAt;
        bool _busyLastFrame;

        void Awake() { Instance = this; }
        void OnDestroy() { if (Instance == this) Instance = null; }

        void Start()
        {
            _combat = FindFirstObjectByType<HeroCombat>();
            _health = _combat != null ? (_combat.health != null ? _combat.health : _combat.GetComponent<Health>()) : null;
        }

        void OnDisable() { if (IsOpen) Close(false); }

        // another window, a talk, the black of a jump or of the chapter's end: Esc belongs to them
        bool Busy()
        {
            if (Inventory.MenuOpen || TimeJump.Running || ChapterEnd.Running) return true;
            if (_health != null && _health.IsDead) return true;
            var tw = TradeWindow.Instance;
            if (tw != null && tw.IsOpen) return true;
            if (_combat != null && _combat.hero != null && _combat.hero.dialogue != null && _combat.hero.dialogue.IsOpen) return true;
            return false;
        }

        void Update()
        {
            if (!IsOpen)
            {
                // the frame a window closes on Esc must not open the pause too
                if (DioramaInput.PauseMenuPressed() && !_busyLastFrame && !Busy() && !ControlsWindow.IsOpen) Open();
                return;
            }
            Time.timeScale = 0f;
            if (ControlsWindow.IsOpen) return;           // the guide or the keys page has the keys
            if (ControlsWindow.ClosedFrame == Time.frameCount) return;
            if (DioramaInput.CancelPressed() || DioramaInput.PauseMenuPressed())
            {
                if (Current == Page.Main) Close(true);
                else { Sound("ui_libro_cerrar", 0.6f); Show(Page.Main, Current == Page.Options ? "Opciones" : "Salir al menú"); }
                return;
            }
            var step = DioramaInput.MenuStep();
            if (step.y != 0) Hover((Selected - step.y + Items.Count) % Items.Count, true);
            if (step.x != 0 && IsVolume(Selected)) StepVolume(Selected, step.x);
            if (DioramaInput.ConfirmPressed()) Pick(Selected);
        }

        void LateUpdate() { _busyLastFrame = Busy(); }

        public void Open()
        {
            IsOpen = true;
            _openedAt = Time.unscaledTime;
            Inventory.MenuOpen = true;
            if (_combat != null) _combat.InputLocked = true;
            Time.timeScale = 0f;
            Show(Page.Main, null);
            Sound("ui_libro_abrir", 0.6f);
        }

        public void Close(bool sound)
        {
            IsOpen = false;
            Inventory.MenuOpen = false;
            if (_combat != null) _combat.InputLocked = false;
            Time.timeScale = 1f;
            PlayerPrefs.Save();
            if (sound) Sound("ui_libro_cerrar", 0.6f);
        }

        void Show(Page page, string select)
        {
            Current = page;
            Items.Clear();
            switch (page)
            {
                case Page.Main:
                    Items.Add("Seguir");
                    Items.Add("Cómo se juega");
                    Items.Add("Opciones");
                    Items.Add("Salir al menú");
                    break;
                case Page.Options:
                    Items.AddRange(VolNames);
                    Items.Add("Pantalla completa");
                    Items.Add("Controles");
                    Items.Add("Volver");
                    break;
                default:
                    Items.Add("No, seguir jugando");
                    Items.Add("Sí, salir al menú");
                    break;
            }
            Selected = Mathf.Max(0, select != null ? Items.IndexOf(select) : 0);
        }

        public bool IsVolume(int i) { return Current == Page.Options && i >= 0 && i < VolNames.Length; }

        /// <summary>The mouse or the arrows over a row.</summary>
        public void Hover(int i, bool sound)
        {
            if (i < 0 || i >= Items.Count || i == Selected) return;
            Selected = i;
            if (sound) Sound("ui_cursor", 0.4f);
        }

        public void Pick(int i)
        {
            if (i < 0 || i >= Items.Count) return;
            Selected = i;
            string it = Items[i];
            switch (Current)
            {
                case Page.Main:
                    if (it == "Seguir") Close(true);
                    else if (it == "Cómo se juega") { Sound("ui_libro_abrir", 0.6f); ControlsWindow.ShowGuide(false); }
                    else if (it == "Opciones") { Sound("ui_libro_abrir", 0.6f); Show(Page.Options, null); }
                    else { Sound("ui_confirmar", 0.5f); Show(Page.Confirm, null); }
                    break;
                case Page.Options:
                    if (it == "Pantalla completa") { Screen.fullScreen = !Screen.fullScreen; Sound("ui_confirmar", 0.5f); }
                    else if (it == "Controles") { Sound("ui_libro_abrir", 0.6f); ControlsWindow.ShowKeys(); }
                    else if (it == "Volver") { Sound("ui_libro_cerrar", 0.6f); Show(Page.Main, "Opciones"); }
                    break;
                default:
                    if (i == 0) { Sound("ui_libro_cerrar", 0.6f); Show(Page.Main, "Salir al menú"); }
                    else LeaveToMenu();
                    break;
            }
        }

        void LeaveToMenu()
        {
            Sound("ui_confirmar", 0.5f);
            Close(false);
            if (Application.CanStreamedLevelBeLoaded("MenuInicio")) SceneManager.LoadScene("MenuInicio");
            else Debug.LogError("PauseMenu: la escena MenuInicio no está en Build Settings.");
        }

        // ------------------------------------------------------------------------------------------ volumes

        public float GetVolume(int i)
        {
            var am = AudioManager.Instance;
            if (am == null) return 0f;
            return i == 0 ? am.MasterVolume : am.GetVolume(Channel(i));
        }

        public void SetVolume(int i, float v)
        {
            var am = AudioManager.Instance;
            if (am == null || !IsVolume(i)) return;
            v = Mathf.Round(Mathf.Clamp01(v) * 10f) / 10f;
            if (Mathf.Approximately(v, GetVolume(i))) return;
            if (i == 0) am.MasterVolume = v; else am.SetVolume(Channel(i), v);
            Sound("ui_cursor", 0.4f);
        }

        void StepVolume(int i, int by) { SetVolume(i, GetVolume(i) + 0.1f * by); }

        static AudioChannel Channel(int i)
        {
            return i == 1 ? AudioChannel.Musica : i == 2 ? AudioChannel.Ambiente : i == 3 ? AudioChannel.Efectos : AudioChannel.Interfaz;
        }

        static void Sound(string key, float vol)
        {
            var am = AudioManager.Instance;
            if (am != null) am.Play(key, null, vol, AudioChannel.Interfaz, 0.03f, 0.05f);
        }
    }
}
