using UnityEditor;
using UnityEngine;

namespace BarroYBruma.Editor
{
    /// <summary>
    /// Applies pixel-perfect import settings to every texture under <c>Assets/Art/</c>:
    /// single sprite, point filtering, no compression, no mipmaps, 32 pixels per unit.
    /// Art is authored in <c>tools/art/barro_y_bruma.px.js</c> (pxl) at 32 px per tile.
    /// </summary>
    public sealed class PixelArtImportPostprocessor : AssetPostprocessor
    {
        /// <summary>Folder whose textures receive pixel-art settings.</summary>
        public const string ArtRoot = "Assets/Art/";

        /// <summary>Source resolution of one world unit (one floor tile) in pixels.</summary>
        public const float PixelsPerUnit = 32f;

        /// <summary>Dialogue portraits: read pixel by pixel by the HUD, so readable and untouched.</summary>
        public const string PortraitRoot = "Assets/Resources/Retratos/";

        private void OnPreprocessTexture()
        {
            if (assetPath.StartsWith(PortraitRoot))
            {
                var ti = (TextureImporter)assetImporter;
                ti.textureType = TextureImporterType.Default;
                ti.isReadable = true;
                ti.filterMode = FilterMode.Point;
                ti.textureCompression = TextureImporterCompression.Uncompressed;
                ti.mipmapEnabled = false;
                ti.alphaIsTransparency = true;
                ti.npotScale = TextureImporterNPOTScale.None;
                ti.wrapMode = TextureWrapMode.Clamp;
                return;
            }
            if (!assetPath.StartsWith(ArtRoot)) return;

            var importer = (TextureImporter)assetImporter;
            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;
            importer.spritePixelsPerUnit = PixelsPerUnit;
            importer.filterMode = FilterMode.Point;
            importer.textureCompression = TextureImporterCompression.Uncompressed;
            importer.mipmapEnabled = false;
            importer.alphaIsTransparency = true;
            importer.wrapMode = TextureWrapMode.Clamp;
        }
    }
}
