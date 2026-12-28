using BrumaPx.Player;
using UnityEditor;

namespace BrumaPx.Save.EditorTools
{
    /// <summary>
    /// BrumaPx > Trasfondo: which background is marked when the page of "Nueva partida" opens in the editor, and the
    /// one the hero gets when Play starts straight in the chapter scene, without that page. It is remembered per
    /// computer and changes nothing in a build or in a saved game.
    /// </summary>
    public static class OriginMenu
    {
        const string Root = "BrumaPx/Trasfondo/";

        static void Pick(string id) { EditorPrefs.SetString(HeroOrigin.EditorKey, id); }

        static bool Mark(string item, string id)
        {
            UnityEditor.Menu.SetChecked(Root + item, EditorPrefs.GetString(HeroOrigin.EditorKey, string.Empty) == id);
            return true;
        }

        const string None = "Ninguno (héroe de prueba)";
        [MenuItem(Root + None, false, 0)] static void P0() { Pick(string.Empty); }
        [MenuItem(Root + None, true)] static bool V0() { return Mark(None, string.Empty); }

        [MenuItem(Root + "Sepulturero", false, 20)] static void P1() { Pick("sepulturero"); }
        [MenuItem(Root + "Sepulturero", true)] static bool V1() { return Mark("Sepulturero", "sepulturero"); }

        [MenuItem(Root + "Ratero", false, 21)] static void P2() { Pick("ratero"); }
        [MenuItem(Root + "Ratero", true)] static bool V2() { return Mark("Ratero", "ratero"); }

        [MenuItem(Root + "Herborista", false, 22)] static void P3() { Pick("herborista"); }
        [MenuItem(Root + "Herborista", true)] static bool V3() { return Mark("Herborista", "herborista"); }

        [MenuItem(Root + "Barbero cirujano", false, 23)] static void P4() { Pick("barbero"); }
        [MenuItem(Root + "Barbero cirujano", true)] static bool V4() { return Mark("Barbero cirujano", "barbero"); }

        [MenuItem(Root + "Desertor", false, 24)] static void P5() { Pick("desertor"); }
        [MenuItem(Root + "Desertor", true)] static bool V5() { return Mark("Desertor", "desertor"); }

        [MenuItem(Root + "Penitente", false, 25)] static void P6() { Pick("penitente"); }
        [MenuItem(Root + "Penitente", true)] static bool V6() { return Mark("Penitente", "penitente"); }

        [MenuItem(Root + "Buhonero", false, 26)] static void P7() { Pick("buhonero"); }
        [MenuItem(Root + "Buhonero", true)] static bool V7() { return Mark("Buhonero", "buhonero"); }

        [MenuItem(Root + "Cazador", false, 27)] static void P8() { Pick("cazador"); }
        [MenuItem(Root + "Cazador", true)] static bool V8() { return Mark("Cazador", "cazador"); }
    }
}
