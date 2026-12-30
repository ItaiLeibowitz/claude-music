// ---- post: transition mix, bloom chain, final grade. Each block is compiled separately (the renderer splits on //== ).
//== vert
in vec2 in_pos; out vec2 vUV;
void main() { vUV = in_pos * 0.5 + 0.5; gl_Position = vec4(in_pos, 0.0, 1.0); }
//== mix
in vec2 vUV; out vec4 fragColor;
uniform sampler2D uA, uB; uniform float uMix, uMode, uTime;
float h12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float n2(vec2 p) { vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(h12(i), h12(i + vec2(1, 0)), u.x), mix(h12(i + vec2(0, 1)), h12(i + vec2(1, 1)), u.x), u.y); }
void main() {
    vec3 a = texture(uA, vUV).rgb, b = texture(uB, vUV).rgb; float m = uMix; vec3 c;
    if (uMode < 0.5) c = mix(a, b, smoothstep(0.0, 1.0, m));                                     // crossfade
    else if (uMode < 1.5) {                                                                        // through light
        float w = smoothstep(0.0, 1.0, m); c = mix(a, b, w) + vec3(1.0, 0.93, 0.85) * 6.0 * pow(sin(3.14159265 * m), 3.0); }
    else if (uMode < 2.5) {                                                                        // dissolve, glowing edge
        vec2 p = vUV * vec2(16.0, 9.0); float nn = 0.5 * n2(p) + 0.25 * n2(p * 2.1) + 0.125 * n2(p * 4.3) + 0.0625 * n2(p * 8.7);
        float th = m * 1.25 - 0.12; float e = smoothstep(th - 0.03, th, nn) - smoothstep(th, th + 0.03, nn);
        c = mix(b, a, smoothstep(th - 0.01, th + 0.01, nn)) + vec3(1.0, 0.8, 0.55) * e * 8.0; }
    else if (uMode < 3.5) {                                                                        // iris from the centre
        float r = length((vUV - 0.5) * vec2(16.0 / 9.0, 1.0)); float th = m * 1.1;
        c = mix(b, a, smoothstep(th - 0.02, th + 0.02, r)) + vec3(1.0, 0.9, 0.8) * 5.0 * exp(-abs(r - th) * 60.0) * sin(3.14159265 * m); }
    else { c = m < 0.5 ? a : b; c += vec3(1.0) * 20.0 * exp(-abs(m - 0.5) * 30.0); }              // hard cut with a flash
    fragColor = vec4(c, 1.0);
}
//== down
in vec2 vUV; out vec4 fragColor;
uniform sampler2D uSrc; uniform vec2 uTexel; uniform float uFirst, uThresh;
vec3 s(vec2 o) { return texture(uSrc, vUV + o * uTexel).rgb; }
vec3 karis(vec3 c) { return c / (1.0 + max(max(c.r, c.g), c.b) * 0.25); }
void main() {
    vec3 a = s(vec2(-2, 2)), b = s(vec2(0, 2)), c = s(vec2(2, 2)), d = s(vec2(-2, 0)), e = s(vec2(0, 0)), f = s(vec2(2, 0)),
         g = s(vec2(-2, -2)), h = s(vec2(0, -2)), i = s(vec2(2, -2)), j = s(vec2(-1, 1)), k = s(vec2(1, 1)), l = s(vec2(-1, -1)), m = s(vec2(1, -1));
    vec3 o;
    if (uFirst > 0.5) {
        o = karis((j + k + l + m) * 0.25) * 0.5 + karis((a + b + d + e) * 0.25) * 0.125 + karis((b + c + e + f) * 0.25) * 0.125
          + karis((d + e + g + h) * 0.25) * 0.125 + karis((e + f + h + i) * 0.25) * 0.125;
        float br = max(max(o.r, o.g), o.b); o *= max(br - uThresh, 0.0) / max(br, 1e-4);
    } else o = e * 0.125 + (a + c + g + i) * 0.03125 + (b + d + f + h) * 0.0625 + (j + k + l + m) * 0.125;
    fragColor = vec4(o, 1.0);
}
//== up
in vec2 vUV; out vec4 fragColor;
uniform sampler2D uSrc, uCur; uniform vec2 uTexel; uniform float uRadius;
void main() {
    vec2 r = uTexel * uRadius;
    vec3 t = texture(uSrc, vUV + vec2(-r.x, r.y)).rgb + 2.0 * texture(uSrc, vUV + vec2(0, r.y)).rgb + texture(uSrc, vUV + vec2(r.x, r.y)).rgb
           + 2.0 * texture(uSrc, vUV + vec2(-r.x, 0)).rgb + 4.0 * texture(uSrc, vUV).rgb + 2.0 * texture(uSrc, vUV + vec2(r.x, 0)).rgb
           + texture(uSrc, vUV + vec2(-r.x, -r.y)).rgb + 2.0 * texture(uSrc, vUV + vec2(0, -r.y)).rgb + texture(uSrc, vUV + vec2(r.x, -r.y)).rgb;
    fragColor = vec4(texture(uCur, vUV).rgb + t / 16.0, 1.0);
}
//== final
in vec2 vUV; out vec4 fragColor;
uniform sampler2D uHdr, uBloom, uText;
uniform vec2 uRes; uniform float uTime, uExposure, uBloomAmt, uCA, uGrain, uVignette, uLetterbox, uSat, uContrast, uFade, uFlash, uTextA;
uniform vec3 uTint, uLift;
float h12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
// ACES fitted (Stephen Hill)
vec3 aces(vec3 v) {
    const mat3 i = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777);
    const mat3 o = mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602);
    v = i * v; vec3 a = v * (v + 0.0245786) - 0.000090537; vec3 b = v * (0.983729 * v + 0.4329510) + 0.238081; return o * (a / b);
}
void main() {
    vec2 uv = vUV; vec2 cc = uv - 0.5;
    // chromatic aberration grows towards the edges
    vec2 ca = cc * dot(cc, cc) * 4.0 * uCA / uRes.x;
    vec3 hdr = vec3(texture(uHdr, uv - ca).r, texture(uHdr, uv).g, texture(uHdr, uv + ca).b);
    vec3 bl = vec3(texture(uBloom, uv - ca * 2.0).r, texture(uBloom, uv).g, texture(uBloom, uv + ca * 2.0).b);
    vec3 c = mix(hdr, bl, uBloomAmt) + bl * uBloomAmt * 0.5;
    c *= uExposure * uTint;
    c += uFlash;
    c = aces(max(c, 0.0));
    float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = mix(vec3(l), c, uSat);
    c = (c - 0.5) * uContrast + 0.5 + uLift * (1.0 - c);
    c *= mix(1.0, smoothstep(1.25, 0.2, length(cc * vec2(1.25, 1.0)) ), uVignette);
    c = pow(clamp(c, 0.0, 1.0), vec3(1.0 / 2.2));
    float g = h12(uv * uRes + fract(uTime * 7.13) * 917.0) - 0.5; c += g * uGrain * (0.6 + 0.4 * (1.0 - l));
    c *= (1.0 - uFade);
    float lb = uLetterbox * 0.128; if (uv.y < lb || uv.y > 1.0 - lb) c = vec3(0.0);
    vec4 tx = texture(uText, uv); c = c * (1.0 - tx.a * uTextA) + tx.rgb * uTextA;
    c += (h12(uv * uRes + 0.37) - 0.5) / 255.0;
    fragColor = vec4(c, 1.0);
}
