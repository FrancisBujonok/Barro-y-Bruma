using UnityEditor;
using UnityEngine;

namespace BrumaPx.UI.Hud.EditorTools
{
    /// <summary>
    /// The pixel HUD reads its pictures pixel by pixel (icons, the body figures and their zone maps), so everything
    /// under Assets/Resources/Hud is imported readable, point filtered, without mipmaps or compression.
    /// </summary>
    sealed class HudTextureImport : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if (!assetPath.Replace('\\', '/').Contains("/Resources/Hud/")) return;
            var ti = (TextureImporter)assetImporter;
            ti.textureType = TextureImporterType.Default;
            ti.isReadable = true;
            ti.mipmapEnabled = false;
            ti.filterMode = FilterMode.Point;
            ti.wrapMode = TextureWrapMode.Clamp;
            ti.textureCompression = TextureImporterCompression.Uncompressed;
            ti.npotScale = TextureImporterNPOTScale.None;
            ti.alphaIsTransparency = false;
            ti.sRGBTexture = !assetPath.Contains("_zonas");
        }
    }
}
