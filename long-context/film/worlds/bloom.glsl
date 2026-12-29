// BLOOM (Full On). A bioluminescent forest at night: giant fungi whose gills shed coloured light onto the moss below;
// pulses of light climb the stalks with the rolling psy bass; spores drift; the colours breathe with the riff.
// P0 forward speed, P1 pulse amount, P2 hue shift, P3 spore amount, P4 camera height, P5 fog
float hue2;
float GANG, GRAD, DTRUE;     // angle and normalised radius on the cap that was nearest
vec3 hsv(float h, float s, float v) { vec3 k = abs(fract(h + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0) - 1.0; return v * mix(vec3(1.0), sat(k), s); }
// one mushroom per 14 m cell: returns stalk base (xz), cap centre height, cap radius, hash
void cellShroom(vec2 cell, out vec2 base, out float H, out float R, out float r, out float lean) {
    r = hash12(cell); base = cell * 18.0 + 9.0 + (hash22(cell + 3.0) - 0.5) * 3.6;
    H = 8.0 + r * 16.0; R = 3.6 + r * 3.6; lean = sin(H * 0.12 + r * 6.0) * 1.6;
}
vec4 fungi(vec3 p) {     // distance, cell hash, height along stalk, part (0 stalk, 1 cap top, 3 gills, 2 ground)
    vec2 cell = floor(p.xz / 18.0);
    vec2 base; float H, R, r, lean; cellShroom(cell, base, H, R, r, lean);
    vec3 q = p; q.xz -= base;
    // curved stalk, thinner at the top, slightly flared at the foot
    vec3 s = q; s.x -= sin(s.y * 0.12 + r * 6.0) * 1.6 * (s.y / H);
    float rad = 0.42 + 0.3 * r - s.y * 0.012 + 0.5 * exp(-max(s.y, 0.0) * 1.2);
    float stalk = sdCapsule(s, vec3(0.0), vec3(0.0, H, 0.0), rad);
    // cap: a dome with a wavy rim and a concave underside
    vec3 c = s - vec3(0.0, H, 0.0);
    float ang = atan(c.z, c.x), lr = length(c.xz);
    float ry = R * (0.32 + 0.12 * r);
    float Rw = R * (1.0 + 0.04 * sin(ang * 7.0 + r * 20.0) + 0.025 * sin(ang * 13.0));
    float dome = (length(c * vec3(1.0, R / ry, 1.0)) - Rw) * ry / R;
    float yu = -0.15 * ry + 0.55 * ry * (lr / R) * (lr / R);
    float cap = max(dome, (yu - c.y) * 0.6);
    // never step past the cell wall (the neighbour's mushroom lives there)
    vec2 w = 9.0 - abs(mod(p.xz, 18.0) - 9.0);
    float ground = p.y + 0.3 * fbm2(p.xz * 0.2, 3);
    float d = min(stalk, cap); float part = stalk < cap ? 0.0 : (c.y < yu + 0.08 ? 3.0 : 1.0);
    GANG = ang; GRAD = lr / R;
    if (ground < d) { d = ground; part = 2.0; }
    DTRUE = d;
    d = min(d, min(w.x, w.y) + 0.3);
    return vec4(d, r, s.y / H, part);
}
float map(vec3 p) { return fungi(p).x; }
vec3 nrm(vec3 p) { vec2 e = vec2(0.01, 0.0); return normalize(vec3(map(p + e.xyy) - map(p - e.xyy), map(p + e.yxy) - map(p - e.yxy), map(p + e.yyx) - map(p - e.yyx))); }
// coloured light that the gills of nearby mushrooms throw onto a point
vec3 gillLight(vec3 p, float bright) {
    vec3 acc = vec3(0.0);
    vec2 c0 = floor(p.xz / 18.0);
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
        vec2 cell = c0 + vec2(i, j);
        vec2 base; float H, R, r, lean; cellShroom(cell, base, H, R, r, lean);
        vec3 src = vec3(base.x + lean, H - 0.4, base.y);
        vec3 dv = src - p; float dd = dot(dv, dv);
        float down = sat(dv.y / sqrt(dd));                          // gills face down
        vec3 col = hsv(hue2 + r * 0.25, 0.75, 1.0);
        acc += col * down * down * R * R / (dd + 4.0) * bright;
    }
    return acc;
}
vec3 render(vec2 frag) {
    hue2 = uP2 + uTime * 0.004;
    float z = uLocal * uP0;
    vec3 ro = vec3(18.0 + sin(uLocal * 0.07) * 2.5, uP4 + sin(uLocal * 0.11) * 1.0, z);
    vec3 ta = ro + vec3(sin(uLocal * 0.05) * 6.0, 2.5 + 2.0 * sin(uLocal * 0.04), 20.0);
    vec3 rd = camRay(frag, ro, ta, 0.04 * sin(uLocal * 0.09), 1.4);
    float t = 0.1; vec4 h = vec4(0.0); bool hit = false; float acc = 0.0;
    for (int i = 0; i < 200; i++) {
        vec3 p = ro + rd * t; h = fungi(p);
        acc += exp(-DTRUE * 1.5) * 0.008 * smoothstep(-2.0, 6.0, p.y - 6.0) * min(h.x, 1.0);   // haze glows only up among the caps
        if (DTRUE < 0.0015 * t) { hit = true; break; }
        t += h.x * 0.7; if (t > 220.0) break;
    }
    float gang = GANG, grad = GRAD;
    vec3 fogc = hsv(hue2 + 0.72, 0.6, 0.012);
    // night sky above the canopy: deep, a coloured glow low down, the stars of the set
    vec3 col = mix(fogc * 1.6, vec3(0.002, 0.003, 0.008), smoothstep(0.0, 0.5, rd.y));
    col += tokenStars(rd, pow(uCtx, 0.42) * 1.04, uForget, 0.55, 1.2) * smoothstep(0.05, 0.25, rd.y);
    float beat = 0.6 + 1.5 * uPsy * uP1 + 0.8 * uKick * uEnergy;
    if (hit) {
        vec3 p = ro + rd * t; vec3 n = nrm(p);
        vec3 base = hsv(hue2 + h.y * 0.25, 0.75, 1.0);
        vec3 c = vec3(0.0);
        float aa = exp(-t * 0.035);                                  // fine detail fades with distance (no shimmer)
        if (h.w < 0.5) {         // stalk: pale fibrous skin, lit from the gills above, rings of light travel up
            float fib = 0.75 + 0.25 * mix(0.5, noise2(vec2(atan(n.z, n.x) * 6.0, p.y * 0.3)), aa);
            float ring = exp(-abs(fract(h.z * 3.0 - uTime * 0.9 - h.y) - 0.5) * 18.0);
            c = vec3(0.015, 0.014, 0.016) * fib + gillLight(p, 0.25) * (0.3 + 0.7 * sat(n.y + 0.5)) * fib;
            c += base * ring * (0.3 + 2.5 * uBass * uP1) * 0.5;
        } else if (h.w < 1.5) {  // cap top: dark velvet, translucent at the rim, dotted with glowing scales
            float rim = smoothstep(0.7, 1.0, grad);
            float sss = pow(sat(dot(rd, n) * 0.5 + 0.5), 3.0);
            float fres = pow(1.0 - sat(dot(n, -rd)), 4.0);
            vec2 sp = vec2(gang * 8.0, grad * 7.0);
            float dots = smoothstep(0.28, 0.12, length(fract(sp) - 0.5)) * step(0.55, hash12(floor(sp) + h.y * 50.0)) * aa;
            c = base * (0.006 + 0.05 * sss + 0.15 * rim + 0.35 * fres) * beat;
            c += mix(base, vec3(1.0), 0.5) * dots * 0.25 * (0.5 + uHat);
        } else if (h.w < 2.5) {  // ground: dark moss lit by pools of gill light, tiny glowing dots
            float m = fbm2(p.xz * 0.8, 3);
            c = vec3(0.004, 0.006, 0.005) * (0.6 + m) + gillLight(p, 0.6) * (0.35 + 0.65 * m) * beat * 0.7;
            float dots = smoothstep(0.86, 0.9, noise2(p.xz * 4.0)) * aa * (0.4 + 0.6 * sin(uTime * 2.0 + p.x));
            c += hsv(hue2 + 0.4, 0.8, 1.0) * dots * 0.12 * (0.5 + uHat);
        } else {                 // gills: the light source, radial lines of colour
            float g = 0.5 + 0.5 * sin(gang * 90.0);
            g = mix(0.5, g, aa);
            float edge = 1.0 - 0.6 * smoothstep(0.6, 1.0, grad);
            c = base * (0.25 + 0.75 * g) * edge * 0.8 * beat;
            c += vec3(1.0, 0.9, 0.8) * smoothstep(0.25, 0.0, grad) * 0.3;   // the bright heart around the stalk
        }
        col = mix(c, fogc, 1.0 - exp(-t * uP5 * (0.6 + 0.8 * exp(-max(p.y, 0.0) * 0.15))));
    }
    col += hsv(hue2 + 0.6, 0.6, 1.0) * acc * 0.12 * (0.5 + uKickS * uEnergy);
    // spores
    for (int k = 0; k < 8; k++) {
        float s = 1.5 + float(k) * 3.5; if (hit && s > t) break;
        vec3 p = ro + rd * s + vec3(0.0, uTime * 0.4, 0.0);
        p.x += sin(p.y * 0.5 + uTime * 0.3) * 0.5;
        vec3 id = floor(p / 1.6); vec3 f = fract(p / 1.6) - 0.5 - (hash33(id) - 0.5) * 0.7;
        float g = exp(-dot(f, f) * 400.0) * step(0.75, hash13(id + 1.0));
        col += hsv(hue2 + hash13(id) * 0.3, 0.6, 1.0) * g * uP3 * (0.6 + 1.5 * uHat) * exp(-s * 0.04);
    }
    // the call: a white seed of light far ahead
    vec3 L = ro + vec3(0.0, 6.0, 90.0);
    col += vec3(1.0, 0.95, 0.85) * (0.1 + 1.6 * uCallOnly) * pointGlow(ro, rd, L, hit ? t : 220.0) * 2.0;
    return col;
}
