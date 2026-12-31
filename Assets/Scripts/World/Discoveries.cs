using BrumaPx.Player;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// The places of the map the hero has found: every refuge and landmark of the map file (types "refugio" and
    /// "poi"). The first time he comes near one, its name shows and he learns a little (HeroGrowth.Place), so that
    /// whoever walks around the fights does not fall so far behind whoever wins them (claude/habilidades.md, "El
    /// nivel"). Each one is a flag of the chapter ("lugar.k8"), saved with the game.
    /// </summary>
    public static class Discoveries
    {
        public const string Prefix = "lugar.";
        /// <summary>How close he has to come, in metres.</summary>
        const float Near = 12f;

        /// <summary>Called by ChapterClock twice a second with the hero's position (outside only).</summary>
        public static void Tick(Vector3 hero)
        {
            var file = MapGrid.File;
            if (file == null || file.markers == null) return;
            foreach (var m in file.markers)
            {
                if (m == null || string.IsNullOrEmpty(m.label) || (m.type != "refugio" && m.type != "poi")) continue;
                float dx = m.x - hero.x, dz = m.z - hero.z;
                if (dx * dx + dz * dz > Near * Near) continue;
                string flag = Prefix + m.id;
                if (ChapterState.Has(flag)) continue;
                ChapterState.Set(flag);
                HeroGrowth.Gain(HeroGrowth.Place);
                MapWorld.Banner("Lugar nuevo: " + m.label + ".", 3.5f);
            }
        }
    }
}
