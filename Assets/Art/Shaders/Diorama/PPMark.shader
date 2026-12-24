Shader "BrumaPx/Diorama/PPMark"
{
    // Marks on the ground (GroundMarks): footprints, paw prints, splashes of blood or Bruma and the pool under a
    // body. All of them live in one dynamic mesh of flat quads just above the ground; the shape of each is drawn
    // here, per render pixel, so it stays crisp at any angle and size. They fade by thinning out on the world
    // pixel lattice, like the smoke, and take the time of day and the lamps like the ground.
    // Per vertex:  uv0 = (x, y in -1..1 across the quad, seed, unused)
    //              color = core colour, alpha = density (1 solid, 0 gone)
    //              uv1 = (edge colour rgb, kind)   kind: 0 boot, 1 paw, 2 splash, 3 pool, 4 ripple (a foot in a puddle)
    Properties
    {
        _Dummy ("Unused", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "Queue" = "Geometry+2" "RenderPipeline" = "UniversalPipeline" }

        Pass
        {
            Name "Mark"
            Cull Off
            ZWrite Off
            ZTest LEqual
            Offset -1, -1
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "PPCommon.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float _Dummy;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float4 uv0 : TEXCOORD0;
                float4 uv1 : TEXCOORD1;
                float4 color : COLOR;
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 uv0 : TEXCOORD1;
                float4 uv1 : TEXCOORD2;
                float4 color : TEXCOORD3;
            };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.uv0 = v.uv0;
                o.uv1 = v.uv1;
                o.color = v.color;
                return o;
            }

            // < 1 inside an ellipse
            float Ell(float2 p, float2 c, float2 r) { float2 d = (p - c) / r; return dot(d, d); }

            // 0 outside, 1 edge, 2 core
            int Boot(float2 p)
            {
                // a sole and a heel that fill the quad: at 20 px a unit a print is only 4 x 6 render pixels
                float sole = Ell(p, float2(0.04, 0.28), float2(0.86, 0.7));
                float heel = Ell(p, float2(0.0, -0.6), float2(0.74, 0.4));
                float m = min(sole, heel);
                return m > 1.0 ? 0 : (m > 0.62 ? 1 : 2);
            }

            int Paw(float2 p)
            {
                float m = Ell(p, float2(0.0, -0.3), float2(0.56, 0.44));
                m = min(m, Ell(p, float2(-0.6, 0.22), float2(0.26, 0.28)));
                m = min(m, Ell(p, float2(0.6, 0.22), float2(0.26, 0.28)));
                m = min(m, Ell(p, float2(-0.22, 0.62), float2(0.26, 0.28)));
                m = min(m, Ell(p, float2(0.22, 0.62), float2(0.26, 0.28)));
                return m > 1.0 ? 0 : (m > 0.5 ? 1 : 2);
            }

            // a burst thrown towards +y: a ragged blob, a spray of drops in a fan and a few loose specks
            int Splash(float2 p, float seed)
            {
                float2 q = p - float2(0.0, -0.25);
                float r = length(q / float2(0.52, 0.46)) + (PP_Noise(p * 3.1 + seed * 13.0) - 0.5) * 0.55;
                if (r < 0.62) return 2;
                if (r < 1.0) return 1;
                for (int k = 0; k < 5; k++)
                {
                    float a = (PP_Hash(float2(seed, k)) - 0.5) * 1.3;          // spread of the fan
                    float d = 0.5 + 0.12 * k + PP_Hash(float2(k, seed)) * 0.1;
                    float2 c = float2(sin(a), cos(a)) * d + float2(0.0, -0.1);
                    float s = 0.15 - 0.022 * k;
                    if (length(p - c) < s) return k < 2 ? 2 : 1;
                }
                if (PP_Hash(floor(p * 9.0) + seed * 7.0) > 0.975 && length(p) < 1.0) return 1;
                return 0;
            }

            int Pool(float2 p, float seed)
            {
                float r = length(p) + (PP_Noise(p * 2.4 + seed * 11.0) - 0.5) * 0.45;
                return r > 0.95 ? 0 : (r > 0.72 ? 1 : 2);
            }

            // a foot in a puddle: a thin ring of water (core) that the quad grows outwards, and drops thrown up inside it
            int Ripple(float2 p, float seed)
            {
                float r = length(p);
                if (r > 0.72 && r < 1.0) return PP_Hash(floor(p * 7.0) + seed) > 0.15 ? 2 : 0;
                for (int k = 0; k < 4; k++)
                {
                    float a = PP_Hash(float2(seed, k + 2.0)) * 6.2832;
                    float d = 0.3 + PP_Hash(float2(k + 7.0, seed)) * 0.3;
                    if (length(p - float2(cos(a), sin(a)) * d) < 0.11) return 1;
                }
                return 0;
            }

            float4 Frag(Varyings i) : SV_Target
            {
                float2 lat = PP_Lattice(i.positionWS);
                if (PP_IslandClip(i.positionWS, lat)) discard;
                if (PP_Bayer(lat) > i.color.a) discard;
                float2 p = i.uv0.xy;
                float seed = i.uv0.z;
                int kind = (int)round(i.uv1.w);
                int t = kind == 0 ? Boot(p) : (kind == 1 ? Paw(p) : (kind == 2 ? Splash(p, seed) : (kind == 3 ? Pool(p, seed) : Ripple(p, seed))));
                if (t == 0) discard;
                float3 col = t == 2 ? i.color.rgb : i.uv1.rgb;
                return float4(PP_Atmos(col, i.positionWS, lat), 1.0);
            }
            ENDHLSL
        }
    }
}
