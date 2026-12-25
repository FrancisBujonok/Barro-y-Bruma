using BrumaPx.Data;
using UnityEngine;

namespace BrumaPx.Characters
{
    /// <summary>
    /// Settings of the sprite hero. It lives in Assets/Resources/HeroSpriteConfig.asset so it is found without
    /// touching any scene. The hero is the Blender one, stacked from the layers in Resources/&lt;layerFolder&gt;.
    /// (2026-12-25: the switches back to the primitive hero and to the LPC layers were removed with them.)
    /// </summary>
    [CreateAssetMenu(menuName = "Barro y Bruma/Hero Sprite Config", fileName = "HeroSpriteConfig")]
    public sealed class HeroSpriteConfig : ScriptableObject
    {
        public const string ResourcePath = "HeroSpriteConfig";

        public CharacterLayerSet blenderLayers;
        public Material material;
        public Material shadowMaterial;

        [Header("Layered Blender hero")]
        public string layerFolder = HeroLayerStack.DefaultFolder;

        [Header("What he holds at the start")]
        public WeaponDef weapon;
        public WeaponDef shield;

        [Header("Test keys (editor and development builds): F9 next weapon, F10 shield on/off")]
        public bool testKeys = true;
        public WeaponDef[] testWeapons = new WeaponDef[0];
        public WeaponDef testShield;

        [Header("Animation speed")]
        public float lightAttackSpeed = 1.6f;
        public float heavyAttackSpeed = 0.9f;
        public float runSpeed = 1.5f;

        /// <summary>The layer set in use.</summary>
        public CharacterLayerSet Active { get { return blenderLayers; } }
    }
}
