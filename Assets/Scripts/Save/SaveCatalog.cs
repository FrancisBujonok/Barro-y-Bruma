using BrumaPx.Data;
using UnityEngine;

namespace BrumaPx.Save
{
    /// <summary>
    /// Every item, piece of clothing, weapon and background of the game, so a saved game can find them again by Id.
    /// Lives in Resources/Save/SaveCatalog. The editor fills it on its own every time Play starts
    /// (and from BrumaPx > Partida > Actualizar catálogo).
    /// </summary>
    public sealed class SaveCatalog : ScriptableObject
    {
        public ItemDef[] items = new ItemDef[0];
        public ArmorDef[] armors = new ArmorDef[0];
        public WeaponDef[] weapons = new WeaponDef[0];
        public BackgroundDef[] backgrounds = new BackgroundDef[0];

        static SaveCatalog _cached;

        public static SaveCatalog Instance
        {
            get
            {
                if (_cached == null) _cached = Resources.Load<SaveCatalog>("Save/SaveCatalog");
                return _cached;
            }
        }

        public ItemDef Item(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            for (int i = 0; i < items.Length; i++) if (items[i] != null && items[i].Id == id) return items[i];
            return null;
        }

        public ArmorDef Armor(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            for (int i = 0; i < armors.Length; i++) if (armors[i] != null && armors[i].Id == id) return armors[i];
            return null;
        }

        public WeaponDef Weapon(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            for (int i = 0; i < weapons.Length; i++) if (weapons[i] != null && weapons[i].Id == id) return weapons[i];
            return null;
        }

        public BackgroundDef Background(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            for (int i = 0; i < backgrounds.Length; i++) if (backgrounds[i] != null && backgrounds[i].Id == id) return backgrounds[i];
            return null;
        }
    }
}
