using System;
using UnityEngine;

namespace BrumaPx.Data
{
    /// <summary>What the hero is good at (1 to 5 at the start; 3 is the plain hero, with nothing changed).</summary>
    public enum HeroStat { Fuerza, Vigor, Agilidad, Percepcion, Saber, Labia }

    public static class HeroStatInfo
    {
        public const int Count = 6;
        /// <summary>The value that changes nothing.</summary>
        public const int Average = 3;

        static readonly string[] Names = { "Fuerza", "Vigor", "Agilidad", "Percepción", "Saber", "Labia" };

        public static string Label(HeroStat stat) { return Names[(int)stat]; }
    }

    /// <summary>The skill each background brings. What each one does is in HeroOrigin and where it is asked for.</summary>
    public enum BackgroundSkill
    {
        Ninguna,
        /// <summary>Gravedigger: bodies do not dirty him, and he can dig up graves.</summary>
        OficioDeMuertos,
        /// <summary>Thief: opens padlocks and shackles without the key and without noise.</summary>
        Ganzua,
        /// <summary>Herbalist: sees herbs from afar and makes salves out of them at a refuge.</summary>
        ManoVerde,
        /// <summary>Barber surgeon: bandages without washing first, and his bandages heal more.</summary>
        PulsoFirme,
        /// <summary>Deserter: a wider parry and a cheaper guard.</summary>
        Instruccion,
        /// <summary>Penitent: zones with Bruma take half as much from him.</summary>
        Mortificacion,
        /// <summary>Pedlar: better prices, and he can sell to any merchant.</summary>
        OjoDeFeria,
        /// <summary>Hunter: sees the tracks of the enemies, and they notice him from closer.</summary>
        Rastro
    }

    /// <summary>Some of one item, for what a background starts with.</summary>
    [Serializable]
    public sealed class BackgroundItem
    {
        public ItemDef item;
        [Min(1)] public int count = 1;
    }

    /// <summary>
    /// Who the hero was before the coach (claude/trasfondos.md): six stats, what he carries and wears, his weapon
    /// and one skill. A start, not a class: everything else is open to everyone. Kept as a file so the balance is
    /// tuned in the inspector. HeroOrigin holds the one of the game being played.
    /// </summary>
    [CreateAssetMenu(menuName = "Barro y Bruma/Trasfondo", fileName = "NewBackground")]
    public sealed class BackgroundDef : ScriptableObject
    {
        [Header("Identity")]
        [SerializeField] string _id = "trasfondo";
        [SerializeField] string _displayName = "Trasfondo";
        [Tooltip("Place in the list of the new game page.")]
        [SerializeField] int _order;
        [Tooltip("Why he was in the coach to Cenizal. For the new game page.")]
        [SerializeField, TextArea(2, 4)] string _arrival = string.Empty;

        [Header("Stats (1 to 5, 3 changes nothing; every background adds up to 18)")]
        [SerializeField, Range(1, 5)] int _fuerza = 3;
        [SerializeField, Range(1, 5)] int _vigor = 3;
        [SerializeField, Range(1, 5)] int _agilidad = 3;
        [SerializeField, Range(1, 5)] int _percepcion = 3;
        [SerializeField, Range(1, 5)] int _saber = 3;
        [SerializeField, Range(1, 5)] int _labia = 3;

        [Header("Skill")]
        [SerializeField] BackgroundSkill _skill = BackgroundSkill.Ninguna;
        [SerializeField] string _skillName = string.Empty;
        [SerializeField, TextArea(2, 4)] string _skillText = string.Empty;

        [Header("What he starts with")]
        [SerializeField] WeaponDef _weapon;
        [SerializeField] WeaponDef _shield;
        [Tooltip("Pieces he owns and wears from the start.")]
        [SerializeField] ArmorDef[] _clothes = new ArmorDef[0];
        [SerializeField] BackgroundItem[] _items = new BackgroundItem[0];
        [SerializeField, Min(0)] int _coins;
        [SerializeField, Min(1)] int _bagCapacity = 12;
        [Tooltip("Zone of the body that already has Bruma (id of the BodyProfileDef), or empty.")]
        [SerializeField] string _brumaZone = string.Empty;
        [SerializeField, Range(0f, 100f)] float _brumaLevel;

        public string Id { get { return string.IsNullOrEmpty(_id) ? name : _id; } }
        public string DisplayName { get { return _displayName; } }
        public int Order { get { return _order; } }
        public string Arrival { get { return _arrival; } }
        public BackgroundSkill Skill { get { return _skill; } }
        public string SkillName { get { return _skillName; } }
        public string SkillText { get { return _skillText; } }
        public WeaponDef Weapon { get { return _weapon; } }
        public WeaponDef Shield { get { return _shield; } }
        public ArmorDef[] Clothes { get { return _clothes; } }
        public BackgroundItem[] Items { get { return _items; } }
        public int Coins { get { return _coins; } }
        public int BagCapacity { get { return Mathf.Max(1, _bagCapacity); } }
        public string BrumaZone { get { return _brumaZone; } }
        public float BrumaLevel { get { return _brumaLevel; } }

        public int Stat(HeroStat stat)
        {
            switch (stat)
            {
                case HeroStat.Fuerza: return _fuerza;
                case HeroStat.Vigor: return _vigor;
                case HeroStat.Agilidad: return _agilidad;
                case HeroStat.Percepcion: return _percepcion;
                case HeroStat.Saber: return _saber;
                case HeroStat.Labia: return _labia;
                default: return HeroStatInfo.Average;
            }
        }
    }
}
