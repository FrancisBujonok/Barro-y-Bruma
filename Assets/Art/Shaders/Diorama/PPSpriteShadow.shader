Shader "BrumaPx/Diorama/PPSpriteShadow"
{
    // Second material of a DioramaSprite: the same frame laid on the ground along the light direction and
    // multiplied over what is there, like PPShadow does with meshes (same stencil, so shadows never darken twice).
    // A sprite has no thickness, so its width is laid across the light instead of across the screen: the shadow
    // keeps the shape of the figure whatever the hour.
    // At night, inside the pool of a lamp or a fire, the shadow turns away from that light (the strongest one
    // where the feet stand): it falls on the far side, short right under the light and longer at the edge of the
    // pool, and blends back into the moon shadow as the pool fades. The moon shadow is almost white (night tint
    // E4E7F2), so inside a pool the shadow takes its own darker, cool tint: where the figure stands between the
    // flame and the ground, that ground only has the night light.
    Properties
    {
        _MainTex ("Composed sheet", 2D) = "black" {}
        _Width ("Shadow width (1 = as wide as the sprite)", Range(0.3, 1.5)) = 0.8
        _Fade ("Density (1 whole, 0 gone)", Range(0, 1)) = 1
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry+2" "RenderPipeline" = "UniversalPipeline" }

        Pass
        {
            Name "CastShadow"
            Cull Off
            ZWrite Off
            ZTest LEqual
            Blend DstColor Zero
            Stencil
            {
                Ref 2
                ReadMask 3
                WriteMask 1
                Comp Equal
                Pass IncrSat
            }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "PPCommon.hlsl"

            TEXTURE2D(_MainTex);
            float4 _Grid;
            float4 _Feet;
            float4 _Frame;
            float _Width;
            float _Fade;

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 cellPx : TEXCOORD0;
                float lamp : TEXCOORD1;
            };

            // Lamps live in _PP_LightPos/_PP_LightCol only while they are lit (their colour already carries the
            // night factor and the flicker). The pick goes by how deep the feet are in each pool, so a flicker never
            // swaps the lamp; the brightness only decides how much of the lamp shadow wins over the moon one.
            float2 LampAlong(float3 feet, float2 sun, out float weight)
            {
                int n = (int)_PP_LightCount.x;
                float best = 0.0;
                float2 lamp = sun;
                for (int k = 0; k < 8; k++)
                {
                    if (k >= n) break;
                    float4 P = _PP_LightPos[k];
                    float2 d = feet.xz - P.xz;
                    float depth = saturate(1.0 - length(d) / max(P.w, 0.01));
                    float lum = dot(_PP_LightCol[k].rgb, float3(0.333, 0.333, 0.333));
                    float w = depth * saturate(lum * 3.0);
                    if (w > best)
                    {
                        best = w;
                        lamp = d / max(P.y - feet.y, 0.8);          // a light h high throws a point 1 high d/h away
                    }
                }
                float len = length(lamp);
                lamp *= min(len, 2.2) / max(len, 1e-4);
                weight = smoothstep(0.0, 0.3, best);
                return lerp(sun, lamp, weight);
            }

            Varyings Vert(Attributes v)
            {
                Varyings o;
                float3 R = _PP_CamRight.xyz;
                float3 U = _PP_CamUp.xyz;
                float ppu = max(_PP_PPU.x, 1.0);

                float3 feet = TransformObjectToWorld(float3(0.0, 0.0, 0.0));
                float fx = dot(feet, R) * ppu;
                float fy = dot(feet, U) * ppu;
                feet += R * ((round(fx) - fx) / ppu) + U * ((round(fy) - fy) / ppu);

                float2 px = v.uv * float2(_Grid.z, _Grid.w > 0.0 ? _Grid.w : _Grid.z);
                // A row of the sprite is a height: the camera looks down, so heights are squashed by its tilt.
                // No clamp here: the quad has only four corners, and a clamp per corner would bend the
                // interpolation and lift the feet off the ground. Rows under the feet are discarded below.
                float h = (px.y - _Feet.y) / (ppu * max(U.y, 0.2));
                float3 L = normalize(_PP_LightDir.xyz);
                float2 sun = -L.xz / max(L.y, 0.05);                    // where a point one unit high falls
                float lampW;
                float2 along = LampAlong(feet, sun, lampW);
                float2 dir = normalize(along + sun * 0.04 + float2(1e-4, 0.0));
                float2 across = float2(dir.y, -dir.x);                  // the ground axis the width lies on
                if (dot(across, R.xz) < 0.0) across = -across;
                float2 g = feet.xz + across * ((px.x - _Feet.x) / ppu * _Width) + along * h;
                float3 s = float3(g.x, PP_GROUND_Y + 0.02, g.y);
                o.positionCS = TransformWorldToHClip(s);
                o.cellPx = px;
                o.lamp = lampW;
                return o;
            }

            float4 Frag(Varyings i) : SV_Target
            {
                int2 cell = int2((int)_Grid.z, _Grid.w > 0.0 ? (int)_Grid.w : (int)_Grid.z);
                int2 p = clamp((int2)floor(i.cellPx), int2(0, 0), cell - 1);
                if (i.cellPx.y < _Feet.y - 1.0) discard;
                int2 org = int2((int)_Frame.x * cell.x, ((int)_Grid.y - 1 - (int)_Frame.y) * cell.y);
                if (LOAD_TEXTURE2D(_MainTex, org + p).a < 0.5) discard;
                if (_Fade < 0.999 && PP_Bayer(floor(i.positionCS.xy)) > _Fade) discard;
                float3 lampTint = float3(0.36, 0.37, 0.47);             // linear, multiplied over the lit ground
                return float4(lerp(_PP_ShadowTint.rgb, lampTint, i.lamp), 1.0);
            }
            ENDHLSL
        }
    }
}
