#language slang 2026
// Comet cursor trail shader for Kitty — tapered glowing comet synced with wallpaper palette.

import kitty_custom_shader_types;

static const float4 CORE_COLOR = float4(0.9200, 0.8600, 1.0000, 1.0);
static const float4 TRAIL_COLOR = float4(0.4300, 0.1800, 1.0000, 1.0);
static const float4 GLOW_COLOR = float4(0.3200, 0.0600, 0.9000, 1.0);
static const float DURATION = 0.35;

static float
ease_out_cubic(float x) {
    float y = 1.0 - x;
    return 1.0 - y * y * y;
}

static float
sdBox(float2 p, float2 center, float2 hext) {
    float2 d = abs(p - center) - hext;
    return length(max(d, float2(0.0))) + min(max(d.x, d.y), 0.0);
}

public float4
fragment_main(float4 color, KittyTextures t, KittyCustomShaderData d) {
    if (d.cursor_trail_color.a <= 0.0 || d.cursor_trail_age < 0.0) return color;

    float age = clamp(d.cursor_trail_age / DURATION, 0.0, 1.0);
    if (age >= 1.0) return color;

    float2 pixelDims = max(float2(d.viewport_size_pixels) * t.viewport.zw, float2(1.0));
    float2 px = t.pos * pixelDims;

    // Current cursor rect in pixels (.x=left .y=right .z=top .w=bottom, y-up).
    float2 curMin = float2(d.cursor_trail_edge.x, d.cursor_trail_edge.w) * pixelDims;
    float2 curMax = float2(d.cursor_trail_edge.y, d.cursor_trail_edge.z) * pixelDims;
    float2 curSize = max(curMax - curMin, float2(1.0));
    float2 curCenter = (curMin + curMax) * 0.5;

    float2 prevCenter = float2(
        (d.cursor_trail_prev_edge.x + d.cursor_trail_prev_edge.y) * 0.5,
        (d.cursor_trail_prev_edge.z + d.cursor_trail_prev_edge.w) * 0.5
    ) * pixelDims;

    float headRadius = max(curSize.x * 0.58, curSize.y * 0.30);
    float glowExtent = headRadius * 4.5;

    // Tail tip smoothly catches up from previous position toward current cursor.
    float2 tailTip = lerp(prevCenter, curCenter, ease_out_cubic(age));

    // Fast bounding-box rejection so pixels away from the comet cost ~nothing.
    float2 bboxMin = min(curMin, tailTip) - glowExtent;
    float2 bboxMax = max(curMax, tailTip) + glowExtent;
    if (any(px < bboxMin) || any(px > bboxMax)) return color;

    float lifeFade = pow(1.0 - age, 1.45);
    float sdfCursor = sdBox(px, curCenter, curSize * 0.5);

    // Tapered comet spine from curCenter (h=0) to tailTip (h=1).
    float2 seg = tailTip - curCenter;
    float segLenSq = dot(seg, seg);
    float h = segLenSq > 1e-3 ? clamp(dot(px - curCenter, seg) / segLenSq, 0.0, 1.0) : 0.0;
    float2 closest = curCenter + seg * h;
    float distToSpine = length(px - closest);

    // Cone/comet radius tapers smoothly from headRadius down to a sharp tip.
    float radius = headRadius * pow(1.0 - h, 1.35);
    float dBody = distToSpine - radius;
    float tailFade = pow(1.0 - h, 0.85);

    // 1. Soft neon bloom / aura around the comet tail and cursor head.
    float tailGlow = exp(-max(dBody, 0.0) / max(headRadius * 1.35, 1.0)) * tailFade;
    float headGlow = exp(-max(sdfCursor, 0.0) / max(headRadius * 1.45, 1.0));
    float glowStrength = saturate(max(tailGlow * 0.72, headGlow * 0.62)) * lifeFade;

    // 2. Vivid saturated comet body inside the tapered cone.
    float bodyMask = (1.0 - smoothstep(-1.5, 2.0, dBody)) * tailFade * lifeFade;

    // 3. Hot luminous inner core along the front of the comet spine.
    float coreRadius = radius * 0.42;
    float coreMask = (1.0 - smoothstep(-1.0, 1.5, distToSpine - coreRadius)) * pow(1.0 - h, 1.7) * lifeFade;

    float3 rgb = color.rgb;
    // Additive neon glow so it illuminates surrounding area without looking washed out.
    rgb = saturate(rgb + GLOW_COLOR.rgb * glowStrength * 0.85);
    // Blend vivid comet body and bright inner core.
    rgb = lerp(rgb, TRAIL_COLOR.rgb, saturate(bodyMask * 0.92));
    rgb = lerp(rgb, CORE_COLOR.rgb, saturate(coreMask * 0.75));

    // Keep the actual cursor rectangle crisp and legible on top.
    float3 finalRgb = lerp(rgb, color.rgb, step(sdfCursor, 0.0));
    return float4(finalRgb, color.a);
}
