using BrumaPx.Data;
using BrumaPx.Player;
using UnityEditor;
using UnityEngine;

namespace BrumaPx.UI.EditorTools
{
    /// <summary>
    /// BrumaPx > Cuaderno, only while playing in the editor: notes to try the bestiary with, since nothing in the game
    /// gives them yet. They go in the saved game like any other if the hero rests afterwards.
    /// </summary>
    public static class NotebookMenu
    {
        const string Root = "BrumaPx/Cuaderno/";

        static HeroProgress Hero { get { return Application.isPlaying ? Object.FindFirstObjectByType<HeroProgress>() : null; } }

        [MenuItem(Root + "Dar 3 notas por escribir", true), MenuItem(Root + "Escribir todas", true), MenuItem(Root + "Borrar todas", true)]
        static bool Playing() { return Hero != null; }

        [MenuItem(Root + "Dar 3 notas por escribir", false, 0)] static void Give() { Hero.AddPoints(3); }

        [MenuItem(Root + "Escribir todas", false, 1)]
        static void All()
        {
            var ids = new System.Collections.Generic.List<string>();
            foreach (var b in Resources.LoadAll<SkillBranchDef>("Ramas")) foreach (var n in b.Nodes) ids.Add(n.id);
            Hero.Restore(Hero.Points, ids.ToArray());
        }

        [MenuItem(Root + "Borrar todas", false, 2)] static void None() { Hero.Restore(0, null); }
    }
}
