#language slang 2026
// Plasma beam cursor trail shader for Kitty — clean straight energy beam synced with Matugen palette.

import kitty_custom_shader_types;

static const float4 CORE_COLOR = float4(0.9200, 0.9400, 1.0000, 1.0);
static const float4 TRAIL_COLOR = float4(0.2000, 0.3500, 1.0000, 1.0);
static const float4 GLOW_COLOR = float4(0.1000, 0.2000, 0.9000, 1.0);
static const float DURATION = 0.24;

static float
sdBox(float2 p, float2 center, float2 hext) {
    float2 d = abs(p - center) - hext;
    return length(max(d, float2(0.0))) + min(max(d.x, d.y), 0.0);
}

static float
sdSegment(float2 p, float2 a, float2 b) {
    float2 pa = p - a;
    float2 ba = b - a;
    float h = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-6), 0.0, 1.0);
    return length(pa - ba * h);
}

public float4
fragment_main(float4 color, KittyTextures t, KittyCustomShaderData d) {
    if (d.cursor_trail_color.a <= 0.0 || d.cursor_trail_age < 0.0) return color;

    float age = clamp(d.cursor_trail_age / DURATION, 0.0, 1.0);
    if (age >= 1.0) return color;

    float2 pixelDims = max(float2(d.viewport_size_pixels) * t.viewport.zw, float2(1.0));
    float2 px = t.pos * pixelDims;

    float2 curMin = float2(d.cursor_trail_edge.x, d.cursor_trail_edge.w) * pixelDims;
    float2 curMax = float2(d.cursor_trail_edge.y, d.cursor_trail_edge.z) * pixelDims;
    float2 curSize = max(curMax - curMin, float2(1.0));
    float2 curCenter = (curMin + curMax) * 0.5;

    float2 prevCenter = float2(
        (d.cursor_trail_prev_edge.x + d.cursor_trail_prev_edge.y) * 0.5,
        (d.cursor_trail_prev_edge.z + d.cursor_trail_prev_edge.w) * 0.5
    ) * pixelDims;

    if (length(curCenter - prevCenter) < 1.0) return color;

    float beamBase = clamp(min(curSize.x * 0.55, curSize.y * 0.28), 2.5, 9.0);
    float glowExtent = beamBase * 5.0;

    float2 bboxMin = min(curMin, prevCenter) - glowExtent;
    float2 bboxMax = max(curMax, prevCenter) + glowExtent;
    if (any(px < bboxMin) || any(px > bboxMax)) return color;

    // Beam stays full length and pinches down cleanly into a glowing filament.
    float lifeFade = pow(1.0 - age, 1.45);
    float pinch = lerp(1.0, 0.14, age * age);
    float outerRadius = max(beamBase * pinch, 1.1);
    float coreRadius = max(outerRadius * 0.45, 0.6);

    float distToBeam = sdSegment(px, prevCenter, curCenter);
    float sdfCursor = sdBox(px, curCenter, curSize * 0.5);

    // 1. Soft atmospheric plasma bloom along the straight beam and cursor collar.
    float beamGlow = exp(-distToBeam / max(beamBase * 1.45, 1.5)) * lifeFade;
    float collarGlow = exp(-max(sdfCursor, 0.0) / max(beamBase * 1.6, 1.5)) * lifeFade;
    float glowAmt = saturate(max(beamGlow * 0.72, collarGlow * 0.55));

    // 2. Saturated outer plasma tube with clean anti-aliased edge.
    float outerMask = (1.0 - smoothstep(outerRadius - 1.0, outerRadius + 1.2, distToBeam)) * lifeFade;

    // 3. Hot bright inner lightsaber core.
    float coreMask = (1.0 - smoothstep(coreRadius - 0.8, coreRadius + 0.9, distToBeam)) * pow(1.0 - age, 1.15);

    float3 rgb = color.rgb;
    rgb = saturate(rgb + GLOW_COLOR.rgb * glowAmt * 0.82);
    rgb = lerp(rgb, TRAIL_COLOR.rgb, saturate(outerMask * 0.92));
    rgb = lerp(rgb, CORE_COLOR.rgb, saturate(coreMask * 0.96));

    // Keep the actual cursor rectangle crisp and legible on top.
    float3 finalRgb = lerp(rgb, color.rgb, step(sdfCursor, 0.0));
    return float4(finalRgb, color.a);
}
