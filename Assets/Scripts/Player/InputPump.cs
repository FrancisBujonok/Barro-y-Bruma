using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace BrumaPx.Player
{
    /// <summary>
    /// Once a frame, before the game reads its keys (2026-12-25): which device the player is using now (the screen
    /// names keys or gamepad buttons after it), the cursor steps of the gamepad (cross or stick, repeating while
    /// held) and whether a window was open when the frame began (so the B that closes a window does not also roll).
    /// It creates itself and lives across scenes; every reader also brings it up to date, so the order of scripts
    /// does not matter.
    /// </summary>
    [DefaultExecutionOrder(-10000)]
    public sealed class InputPump : MonoBehaviour
    {
        static InputPump _instance;
        static int _frame = -1;
        static bool _usingPad;
        static Vector2Int _padStep, _held;
        static float _nextRepeat;
        static bool _uiAtStart;

        const float FirstRepeat = 0.32f, Repeat = 0.11f, StickOn = 0.55f;

        /// <summary>The last thing touched was a gamepad.</summary>
        public static bool UsingPad { get { Ensure(); return _usingPad; } }

        /// <summary>Cursor step from the gamepad this frame (cross or left stick; repeats while held; y up).
        /// Quiet while RT is held, because RT + cross puts things in the belt.</summary>
        public static Vector2Int PadStep { get { Ensure(); return _padStep; } }

        /// <summary>A window, a talk or the pause was open when this frame began.</summary>
        public static bool UiAtFrameStart { get { Ensure(); return _uiAtStart; } }

        /// <summary>Set by the dialogue, trade and pause windows: true while one of them has the keys.</summary>
        public static System.Func<bool> ExtraUiOpen;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { _frame = -1; _usingPad = false; _padStep = _held = Vector2Int.zero; _instance = null; ExtraUiOpen = null; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Create()
        {
            if (_instance != null) return;
            var go = new GameObject("Input Pump");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<InputPump>();
        }

        void Update() { Ensure(); }

        static void Ensure()
        {
            if (_frame == Time.frameCount) return;
            _frame = Time.frameCount;
            Tick();
        }

        static void Tick()
        {
            bool extra = false;
            if (ExtraUiOpen != null) { try { extra = ExtraUiOpen(); } catch (System.Exception) { extra = false; } }
            _uiAtStart = Inventory.MenuOpen || extra;

            var g = Gamepad.current;
            var kb = Keyboard.current;
            var m = Mouse.current;

            // which device: the last one that did something
            if (g != null && PadTouched(g)) _usingPad = true;
            if (kb != null && kb.anyKey.wasPressedThisFrame) _usingPad = false;
            if (m != null && (m.leftButton.wasPressedThisFrame || m.rightButton.wasPressedThisFrame || m.delta.ReadValue().sqrMagnitude > 16f)) _usingPad = false;

            // cursor steps from the cross or the stick
            _padStep = Vector2Int.zero;
            Vector2Int dir = Vector2Int.zero;
            if (g != null && g.rightTrigger.ReadValue() < 0.4f)
            {
                int x = (g.dpad.right.isPressed ? 1 : 0) - (g.dpad.left.isPressed ? 1 : 0);
                int y = (g.dpad.up.isPressed ? 1 : 0) - (g.dpad.down.isPressed ? 1 : 0);
                if (x == 0 && y == 0)
                {
                    Vector2 s = g.leftStick.ReadValue();
                    if (Mathf.Abs(s.x) >= StickOn && Mathf.Abs(s.x) >= Mathf.Abs(s.y)) x = s.x > 0f ? 1 : -1;
                    else if (Mathf.Abs(s.y) >= StickOn) y = s.y > 0f ? 1 : -1;
                }
                dir = new Vector2Int(x, y);
            }
            float now = Time.unscaledTime;
            if (dir == Vector2Int.zero) _held = Vector2Int.zero;
            else if (dir != _held) { _held = dir; _padStep = dir; _nextRepeat = now + FirstRepeat; }
            else if (now >= _nextRepeat) { _padStep = dir; _nextRepeat = now + Repeat; }
        }

        static bool PadTouched(Gamepad g)
        {
            var all = g.allControls;
            for (int i = 0; i < all.Count; i++)
            {
                var b = all[i] as ButtonControl;
                if (b != null && b.wasPressedThisFrame) return true;
            }
            return g.leftStick.ReadValue().sqrMagnitude > 0.3f || g.rightStick.ReadValue().sqrMagnitude > 0.3f;
        }

        /// <summary>Any key, any gamepad button or a click this frame (to skip a black screen with text).</summary>
        public static bool AnyPressed()
        {
            var kb = Keyboard.current;
            if (kb != null && kb.anyKey.wasPressedThisFrame) return true;
            var m = Mouse.current;
            if (m != null && m.leftButton.wasPressedThisFrame) return true;
            var g = Gamepad.current;
            if (g != null)
            {
                var all = g.allControls;
                for (int i = 0; i < all.Count; i++)
                {
                    var b = all[i] as ButtonControl;
                    if (b != null && !b.synthetic && b.wasPressedThisFrame) return true;
                }
            }
            return false;
        }
    }
}
