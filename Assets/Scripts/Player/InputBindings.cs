using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace BrumaPx.Player
{
    /// <summary>The actions of the game that have a key of their own.</summary>
    public enum GameAction
    {
        Up, Down, Left, Right, Run,
        Light, Heavy, Dodge, Guard, Sheath,
        Interact, Bag, Body, Equip, Notebook,
        Belt1, Belt2, Belt3, Belt4,
        PagePrev, PageNext
    }

    /// <summary>
    /// The keys of the game (2026-12-25). Every action has a keyboard key the player can change in Opciones >
    /// Controles (saved in PlayerPrefs as "tecla.&lt;acción&gt;") and a fixed button on a gamepad. Esc, Enter and
    /// Space keep their jobs in every window (close, accept), and the arrows always move a cursor, whatever the
    /// movement keys are. DioramaInput asks here; nothing else reads the keyboard for the game's actions.
    /// </summary>
    public static class InputBindings
    {
        public const int Count = 21;

        public static readonly Key[] Defaults =
        {
            Key.UpArrow, Key.DownArrow, Key.LeftArrow, Key.RightArrow, Key.LeftShift,
            Key.Z, Key.X, Key.C, Key.V, Key.R,
            Key.E, Key.Tab, Key.B, Key.P, Key.N,
            Key.A, Key.S, Key.D, Key.F,
            Key.Q, Key.W
        };

        public static readonly string[] Names =
        {
            "Arriba", "Abajo", "Izquierda", "Derecha", "Correr",
            "Ataque ligero", "Ataque pesado", "Rodar", "Guardia", "Envainar o desenvainar",
            "Interactuar", "Botica (morral)", "Cuerpo", "Prendas", "Cuaderno",
            "Bolsillo 1", "Bolsillo 2", "Bolsillo 3", "Bolsillo 4",
            "Página anterior", "Página siguiente"
        };

        /// <summary>What the gamepad button is called on screen (Xbox names; a PlayStation pad uses the same
        /// places: A = cruz, B = círculo, X = cuadrado, Y = triángulo).</summary>
        public static readonly string[] PadNames =
        {
            "Stick", "Stick", "Stick", "Stick", "LT",
            "X", "Y", "B", "RB", "LB",
            "A", "SELECT", "L3", "RT", "R3",
            "↑", "→", "↓", "←",
            "LB", "RB"
        };

        static Key[] _keys;

        static Key[] Keys
        {
            get
            {
                if (_keys == null) Load();
                return _keys;
            }
        }

        static void Load()
        {
            _keys = new Key[Count];
            for (int i = 0; i < Count; i++)
            {
                int v = PlayerPrefs.GetInt(PrefKey(i), (int)Defaults[i]);
                _keys[i] = Allowed((Key)v) ? (Key)v : Defaults[i];
            }
        }

        static string PrefKey(int i) { return "tecla." + ((GameAction)i).ToString().ToLowerInvariant(); }

        public static Key Get(GameAction a) { return Keys[(int)a]; }

        /// <summary>Gives the action a new key. If another action had it, the two swap keys (no key does two things).</summary>
        public static void Set(GameAction a, Key k)
        {
            if (!Allowed(k)) return;
            var keys = Keys;
            int i = (int)a;
            for (int j = 0; j < Count; j++)
                if (j != i && keys[j] == k) { keys[j] = keys[i]; PlayerPrefs.SetInt(PrefKey(j), (int)keys[j]); }
            keys[i] = k;
            PlayerPrefs.SetInt(PrefKey(i), (int)k);
            PlayerPrefs.Save();
        }

        /// <summary>The action that has this key, or -1.</summary>
        public static int OwnerOf(Key k)
        {
            var keys = Keys;
            for (int j = 0; j < Count; j++) if (keys[j] == k) return j;
            return -1;
        }

        public static void ResetAll()
        {
            for (int i = 0; i < Count; i++) PlayerPrefs.DeleteKey(PrefKey(i));
            PlayerPrefs.Save();
            _keys = null;
        }

        public static bool IsDefault
        {
            get
            {
                var keys = Keys;
                for (int i = 0; i < Count; i++) if (keys[i] != Defaults[i]) return false;
                return true;
            }
        }

        /// <summary>Esc closes, F1 to F12 are for testing, the system keys belong to the system.</summary>
        public static bool Allowed(Key k)
        {
            if (k == Key.None || k == Key.Escape || k == Key.Enter || k == Key.NumpadEnter || k == Key.Space) return false;
            if (k >= Key.F1 && k <= Key.F12) return false;
            if (k == Key.LeftMeta || k == Key.RightMeta || k == Key.ContextMenu || k == Key.PrintScreen ||
                k == Key.ScrollLock || k == Key.Pause || k == Key.NumLock || k == Key.CapsLock) return false;
            return true;
        }

        // ------------------------------------------------------------------------------------------ reading

        static KeyControl Control(GameAction a)
        {
            var kb = Keyboard.current;
            if (kb == null) return null;
            Key k = Get(a);
            return k == Key.None ? null : kb[k];
        }

        public static bool KeyPressed(GameAction a)
        {
            var c = Control(a);
            return c != null && c.wasPressedThisFrame;
        }

        public static bool KeyHeld(GameAction a)
        {
            var c = Control(a);
            return c != null && c.isPressed;
        }

        // ------------------------------------------------------------------------------------------ names

        /// <summary>The key as the small 3x5 letters of the HUD can write it (capitals, digits, arrows).</summary>
        public static string Short(Key k)
        {
            switch (k)
            {
                case Key.UpArrow: return "↑";
                case Key.DownArrow: return "↓";
                case Key.LeftArrow: return "←";
                case Key.RightArrow: return "→";
                case Key.LeftShift: case Key.RightShift: return "MAY";
                case Key.LeftCtrl: case Key.RightCtrl: return "CTRL";
                case Key.LeftAlt: case Key.RightAlt: return "ALT";
                case Key.Tab: return "TAB";
                case Key.Backspace: return "BORR";
                case Key.Delete: return "SUPR";
                case Key.Insert: return "INS";
                case Key.Home: return "INIC";
                case Key.End: return "FIN";
                case Key.PageUp: return "REPAG";
                case Key.PageDown: return "AVPAG";
            }
            if (k >= Key.Numpad0 && k <= Key.Numpad9) return "N" + (k - Key.Numpad0);
            // letters, digits and signs: what the keyboard's own layout prints on that key (Ñ on a Spanish one)
            var kb = Keyboard.current;
            if (kb != null)
            {
                var c = kb[k];
                if (c != null && !string.IsNullOrEmpty(c.displayName) && c.displayName.Length <= 3) return c.displayName.ToUpperInvariant();
            }
            if (k >= Key.A && k <= Key.Z) return ((char)('A' + (k - Key.A))).ToString();
            if (k >= Key.Digit1 && k <= Key.Digit9) return ((char)('1' + (k - Key.Digit1))).ToString();
            if (k == Key.Digit0) return "0";
            return k.ToString().ToUpperInvariant();
        }

        /// <summary>The key in words, for the options list (with the game's font).</summary>
        public static string Long(Key k)
        {
            switch (k)
            {
                case Key.UpArrow: return "Flecha arriba";
                case Key.DownArrow: return "Flecha abajo";
                case Key.LeftArrow: return "Flecha izquierda";
                case Key.RightArrow: return "Flecha derecha";
                case Key.LeftShift: return "Mayús izquierda";
                case Key.RightShift: return "Mayús derecha";
                case Key.LeftCtrl: return "Control izquierdo";
                case Key.RightCtrl: return "Control derecho";
                case Key.LeftAlt: return "Alt";
                case Key.RightAlt: return "Alt Gr";
                case Key.Tab: return "Tabulador";
                case Key.Backspace: return "Borrar";
                case Key.Delete: return "Suprimir";
            }
            string s = Short(k);
            if (k >= Key.Numpad0 && k <= Key.Numpad9) return "Teclado numérico " + (k - Key.Numpad0);
            return s;
        }

        /// <summary>The label of an action for the device in use (a key, or a gamepad button).</summary>
        public static string Label(GameAction a)
        {
            if (InputPump.UsingPad) return PadNames[(int)a];
            return Short(Get(a));
        }

        /// <summary>Accept, back and move-the-cursor, as the screen should name them now.</summary>
        public static string AcceptLabel { get { return InputPump.UsingPad ? "A" : Short(Get(GameAction.Interact)); } }
        public static string BackLabel { get { return InputPump.UsingPad ? "B" : "Esc"; } }
        public static string NavLabel { get { return InputPump.UsingPad ? "Cruceta" : "Flechas"; } }

        // ------------------------------------------------------------------------------------------ gamepad

        public static bool PadPressed(GameAction a)
        {
            var g = Gamepad.current;
            if (g == null) return false;
            switch (a)
            {
                case GameAction.Light: return g.buttonWest.wasPressedThisFrame;
                case GameAction.Heavy: return g.buttonNorth.wasPressedThisFrame;
                case GameAction.Dodge: return g.buttonEast.wasPressedThisFrame;
                case GameAction.Sheath: return g.leftShoulder.wasPressedThisFrame;
                case GameAction.Interact: return g.buttonSouth.wasPressedThisFrame;
                case GameAction.Bag: return g.selectButton.wasPressedThisFrame;
                case GameAction.Body: return g.leftStickButton.wasPressedThisFrame;
                case GameAction.Equip: return g.rightTrigger.wasPressedThisFrame;
                case GameAction.Notebook: return g.rightStickButton.wasPressedThisFrame;
                case GameAction.Belt1: return g.dpad.up.wasPressedThisFrame;
                case GameAction.Belt2: return g.dpad.right.wasPressedThisFrame;
                case GameAction.Belt3: return g.dpad.down.wasPressedThisFrame;
                case GameAction.Belt4: return g.dpad.left.wasPressedThisFrame;
                case GameAction.PagePrev: return g.leftShoulder.wasPressedThisFrame;
                case GameAction.PageNext: return g.rightShoulder.wasPressedThisFrame;
            }
            return false;
        }

        public static bool PadHeld(GameAction a)
        {
            var g = Gamepad.current;
            if (g == null) return false;
            switch (a)
            {
                case GameAction.Run: return g.leftTrigger.ReadValue() > 0.4f;
                case GameAction.Guard: return g.rightShoulder.isPressed;
            }
            return false;
        }
    }
}
