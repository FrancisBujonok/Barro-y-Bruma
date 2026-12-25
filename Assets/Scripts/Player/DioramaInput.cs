using UnityEngine;
using UnityEngine.InputSystem;

namespace BrumaPx.Player
{
    /// <summary>
    /// What the player pressed, for the whole game. The keys come from InputBindings (the player can change them in
    /// Opciones > Controles) and every action also has a gamepad button (2026-12-25). It reads the Input System
    /// directly, so it does not depend on the project's InputActionAsset (the legacy input manager is off).
    /// Esc, Enter and Space keep their jobs in every window; the arrows always move a cursor.
    /// The Debug fields are test hooks used by the automated checks; they are false or zero in normal play.
    /// </summary>
    public static class DioramaInput
    {
        public static Vector2 Move()
        {
            float x = (InputBindings.KeyHeld(GameAction.Right) ? 1f : 0f) - (InputBindings.KeyHeld(GameAction.Left) ? 1f : 0f);
            float y = (InputBindings.KeyHeld(GameAction.Up) ? 1f : 0f) - (InputBindings.KeyHeld(GameAction.Down) ? 1f : 0f);
            var g = Gamepad.current;
            if (g != null && x == 0f && y == 0f)
            {
                // the stick in eight directions, like the keys (the hero turns in steps of 45 degrees)
                Vector2 s = g.leftStick.ReadValue();
                if (s.sqrMagnitude > 0.16f)
                {
                    float a = Mathf.Atan2(s.y, s.x);
                    int oct = Mathf.RoundToInt(a / (Mathf.PI / 4f));
                    x = Mathf.Round(Mathf.Cos(oct * Mathf.PI / 4f));
                    y = Mathf.Round(Mathf.Sin(oct * Mathf.PI / 4f));
                }
            }
            return new Vector2(x, y) + DebugMove;
        }

        /// <summary>Test hook: added to the keyboard input (zero in normal play). Lets automated checks walk the hero.</summary>
        public static Vector2 DebugMove;

        /// <summary>Test hooks for the combat keys. The press ones are consumed on read; DebugGuard stays until cleared.</summary>
        public static bool DebugLight, DebugHeavy, DebugDodge, DebugGuard, DebugSheath;
        /// <summary>Test hook: held like Shift until cleared.</summary>
        public static bool DebugRun;

        static bool Consume(ref bool flag)
        {
            bool v = flag;
            flag = false;
            return v;
        }

        static bool Pressed(GameAction a) { return InputBindings.KeyPressed(a) || InputBindings.PadPressed(a); }

        public static bool Run()
        {
            if (DebugRun || InputBindings.PadHeld(GameAction.Run) || InputBindings.KeyHeld(GameAction.Run)) return true;
            // the default is the left Shift: the right one runs too
            var k = Keyboard.current;
            return InputBindings.Get(GameAction.Run) == Key.LeftShift && k != null && k.rightShiftKey.isPressed;
        }

        /// <summary>Light attack (Z; gamepad X). Also "use" in the botica and "pay with herbs" in a trade.</summary>
        public static bool LightPressed() { return Consume(ref DebugLight) || Pressed(GameAction.Light); }

        /// <summary>Heavy attack (X; gamepad Y).</summary>
        public static bool HeavyPressed() { return Consume(ref DebugHeavy) || Pressed(GameAction.Heavy); }

        /// <summary>Put the sword away or draw it (R; gamepad LB).</summary>
        public static bool SheathPressed() { return Consume(ref DebugSheath) || Pressed(GameAction.Sheath); }

        /// <summary>Dodge roll (C; gamepad B). The B that closed a window this frame does not roll.</summary>
        public static bool DodgePressed()
        {
            if (Consume(ref DebugDodge) || InputBindings.KeyPressed(GameAction.Dodge)) return true;
            return InputBindings.PadPressed(GameAction.Dodge) && !InputPump.UiAtFrameStart;
        }

        /// <summary>Guard (held; V, gamepad RB). A press right before a hit is a parry.</summary>
        public static bool GuardHeld()
        {
            return DebugGuard || InputBindings.KeyHeld(GameAction.Guard) || InputBindings.PadHeld(GameAction.Guard);
        }

        /// <summary>Test hooks for the bag, the belt and the notebook (zero or false in normal play).</summary>
        public static bool DebugNotebook;
        public static int DebugBelt = -1;
        public static Vector2Int DebugStep;

        /// <summary>Test hook for BagPressed (consumed on read).</summary>
        public static bool DebugBagToggle;

        /// <summary>Opens or closes the botica (Tab; gamepad Select).</summary>
        public static bool BagPressed() { return Consume(ref DebugBagToggle) || Pressed(GameAction.Bag); }

        /// <summary>Opens or closes the notebook (N; gamepad R3).</summary>
        public static bool NotebookPressed() { return Consume(ref DebugNotebook) || Pressed(GameAction.Notebook); }

        /// <summary>Test hook for the body window (consumed on read).</summary>
        public static bool DebugBody;

        /// <summary>Opens or closes the body window (B; gamepad L3).</summary>
        public static bool BodyPressed() { return Consume(ref DebugBody) || Pressed(GameAction.Body); }

        /// <summary>Test hooks for the clothing window, its confirm key and the body-window treatment (consumed on read).</summary>
        public static bool DebugEquip, DebugConfirm;
        public static int DebugTreat = -1;

        /// <summary>Opens or closes the clothing window (P; gamepad RT).</summary>
        public static bool EquipPressed() { return Consume(ref DebugEquip) || Pressed(GameAction.Equip); }

        /// <summary>Accepts inside a window (the interact key, Enter or Space; gamepad A).</summary>
        public static bool ConfirmPressed() { return Consume(ref DebugConfirm) || AdvancePressed(); }

        /// <summary>1, 2, 3 in the body window (gamepad X, Y, A): 0 bandage, 1 salve, 2 cure, or -1.</summary>
        public static int TreatPressed()
        {
            if (DebugTreat >= 0)
            {
                int d = DebugTreat;
                DebugTreat = -1;
                return d;
            }
            var k = Keyboard.current;
            if (k != null)
            {
                if (k.digit1Key.wasPressedThisFrame || k.numpad1Key.wasPressedThisFrame) return 0;
                if (k.digit2Key.wasPressedThisFrame || k.numpad2Key.wasPressedThisFrame) return 1;
                if (k.digit3Key.wasPressedThisFrame || k.numpad3Key.wasPressedThisFrame) return 2;
            }
            var g = Gamepad.current;
            if (g != null)
            {
                if (g.buttonWest.wasPressedThisFrame) return 0;
                if (g.buttonNorth.wasPressedThisFrame) return 1;
                if (g.buttonSouth.wasPressedThisFrame) return 2;
            }
            return -1;
        }

        /// <summary>The belt pocket pressed this frame (0 to 3), or -1. Keys A, S, D, F; on a gamepad the cross
        /// (up, right, down, left) in the world, or RT + cross inside a window.</summary>
        public static int BeltPressed()
        {
            if (DebugBelt >= 0)
            {
                int d = DebugBelt;
                DebugBelt = -1;
                return d;
            }
            for (int i = 0; i < 4; i++) if (InputBindings.KeyPressed(GameAction.Belt1 + i)) return i;
            var g = Gamepad.current;
            if (g != null && (!Inventory.MenuOpen || g.rightTrigger.ReadValue() >= 0.4f))
                for (int i = 0; i < 4; i++) if (InputBindings.PadPressed(GameAction.Belt1 + i)) return i;
            return -1;
        }

        /// <summary>Test hook for PageStep (consumed on read).</summary>
        public static int DebugPage;

        /// <summary>Previous and next notebook page (Q and W; gamepad LB and RB): -1, 0 or 1.</summary>
        public static int PageStep()
        {
            if (DebugPage != 0)
            {
                int d = DebugPage;
                DebugPage = 0;
                return d;
            }
            return (Pressed(GameAction.PageNext) ? 1 : 0) - (Pressed(GameAction.PagePrev) ? 1 : 0);
        }

        /// <summary>Cursor step this frame in a window (y up is positive): the arrows, the movement keys, the
        /// gamepad cross or stick.</summary>
        public static Vector2Int MenuStep()
        {
            if (DebugStep != Vector2Int.zero)
            {
                var d = DebugStep;
                DebugStep = Vector2Int.zero;
                return d;
            }
            return RealMenuStep();
        }

        /// <summary>MenuStep from the devices only (no test hook): the interface sounds listen to it.</summary>
        public static Vector2Int RealMenuStep()
        {
            int x = 0, y = 0;
            var k = Keyboard.current;
            if (k != null)
            {
                x = (k.rightArrowKey.wasPressedThisFrame || BoundNotArrow(GameAction.Right) ? 1 : 0) - (k.leftArrowKey.wasPressedThisFrame || BoundNotArrow(GameAction.Left) ? 1 : 0);
                y = (k.upArrowKey.wasPressedThisFrame || BoundNotArrow(GameAction.Up) ? 1 : 0) - (k.downArrowKey.wasPressedThisFrame || BoundNotArrow(GameAction.Down) ? 1 : 0);
            }
            if (x == 0 && y == 0) return InputPump.PadStep;
            return new Vector2Int(x, y);
        }

        static bool BoundNotArrow(GameAction a)
        {
            Key key = InputBindings.Get(a);
            if (key == Key.UpArrow || key == Key.DownArrow || key == Key.LeftArrow || key == Key.RightArrow) return false;
            return InputBindings.KeyPressed(a);
        }

        static int _debugInteractFrame = -1;

        /// <summary>Test hook: Interact counts as pressed during the whole next frame (called between frames).</summary>
        public static void DebugPressInteract() { _debugInteractFrame = Time.frameCount + 1; }

        /// <summary>Interact in the world (E; gamepad A): talk, search, open, rest.</summary>
        public static bool InteractPressed()
        {
            if (_debugInteractFrame == Time.frameCount) return true;
            return Pressed(GameAction.Interact);
        }

        /// <summary>Goes on in a talk or accepts in a window: the interact key, Space or Enter; gamepad A.</summary>
        public static bool AdvancePressed()
        {
            var k = Keyboard.current;
            if (k != null && (k.spaceKey.wasPressedThisFrame || k.enterKey.wasPressedThisFrame || k.numpadEnterKey.wasPressedThisFrame)) return true;
            return Pressed(GameAction.Interact);
        }

        /// <summary>Closes a window or goes back (Esc; gamepad B).</summary>
        public static bool CancelPressed()
        {
            var k = Keyboard.current;
            if (k != null && k.escapeKey.wasPressedThisFrame) return true;
            var g = Gamepad.current;
            return g != null && g.buttonEast.wasPressedThisFrame;
        }

        /// <summary>Opens or closes the pause menu (Esc; gamepad Start).</summary>
        public static bool PauseMenuPressed()
        {
            var k = Keyboard.current;
            if (k != null && k.escapeKey.wasPressedThisFrame) return true;
            var g = Gamepad.current;
            return g != null && g.startButton.wasPressedThisFrame;
        }

        // ------------------------------------------------------------------------------------------ test keys
        // Only in the editor and in development builds (Debug.isDebugBuild): a released game has none of them.

        static bool DebugKey(System.Func<Keyboard, bool> read)
        {
            if (!Debug.isDebugBuild) return false;
            var k = Keyboard.current;
            return k != null && read(k);
        }

        /// <summary>Test: F5 switches to the next weather.</summary>
        public static bool WeatherPressed() { return DebugKey(k => k.f5Key.wasPressedThisFrame); }

        /// <summary>Test: F6 jumps one hour ahead.</summary>
        public static bool HourPressed() { return DebugKey(k => k.f6Key.wasPressedThisFrame); }

        /// <summary>Test: F7 stops or starts the clock.</summary>
        public static bool ClockPausePressed() { return DebugKey(k => k.f7Key.wasPressedThisFrame); }

        /// <summary>Test keys of other scripts (F1 coordinates, F8 no fog, F9 and F10 weapons).</summary>
        public static bool TestKey(Key key) { return DebugKey(k => k[key].wasPressedThisFrame); }
    }
}
