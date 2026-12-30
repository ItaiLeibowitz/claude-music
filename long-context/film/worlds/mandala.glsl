// MANDALA (Tihai). A circular stepwell temple at night: terraces descend to a pool where the light floats. Every terrace
// carries a ring of shrines; each ring turns one shrine per tihai stroke, in its own direction, so the temple re-forms
// itself in threes and lands on the sam. Lamps along the terraces flicker with the tabla.
// P0 camera height, P1 camera radius, P2 lamp amount, P3 rotation amount, P4 gold (warmth), P5 camera spin speed
#define NT 11.0
#define R0 7.0
#define DR 5.0
#define HS 2.4
float ringAngle(float j) {
    float n = 8.0 + j * 4.0; float dir = mod(j, 2.0) < 0.5 ? 1.0 : -1.0;
    float steps = uTihaiN - uTihai * 0.999 + (uDrumN - uDrum) * 0.25 * step(0.5, mod(j, 3.0));
    return dir * TAU / n * steps * uP3;
}
vec2 well(vec3 p) {     // distance, material (0 stone, 1 shrine, 2 water)
    float r = length(p.xz); float a = atan(p.z, p.x);
    float k = floor((r - R0) / DR);
    float d = 1e3;
    for (int o = -1; o <= 1; o++) {
        float j = clamp(k + float(o), 0.0, NT - 1.0);
        float Rj = R0 + j * DR, Yj = j * HS;
        d = min(d, max(Rj - r, p.y - Yj));
    }
    d = max(d, p.y - NT * HS);               // flat top beyond the last ring
    d = max(d, -p.y - 30.0);
    float m = 0.0;
    // shrines on the terraces near p
    for (int o = 0; o <= 1; o++) {
        float j = clamp(k + float(o), 0.0, NT - 1.0);
        float Rj = R0 + j * DR + DR * 0.5, Yj = j * HS;
        float n = 8.0 + j * 4.0;
        float aa = a - ringAngle(j); float sec = TAU / n; float id = floor(aa / sec + 0.5); aa -= id * sec;
        vec3 q = vec3(cos(aa) * r - Rj, p.y - Yj, sin(aa) * r);
        float sz = 0.7 + j * 0.04;
        float base = sdBox(q - vec3(0.0, sz, 0.0), vec3(sz * 0.8, sz, sz * 0.8));
        float arch = sdBox(q - vec3(0.0, sz * 0.7, 0.0), vec3(sz * 1.2, sz * 0.55, sz * 0.4));
        arch = max(arch, -0.0); base = max(base, -min(arch, length(q.xy - vec2(0.0, sz * 1.25)) - sz * 0.42 + 0.0 * q.z));
        float dome = length(q - vec3(0.0, sz * 2.0, 0.0)) - sz * 0.75;
        dome = smin(dome, sdCapsule(q, vec3(0.0, sz * 2.0, 0.0), vec3(0.0, sz * 3.3, 0.0), 0.06), 0.1);
        float sh = min(base, dome);
        if (sh < d) { d = sh; m = 1.0; }
    }
    float water = p.y + 3.0; if (r < R0 && water < d) { d = water; m = 2.0; }
    return vec2(d, m);
}
vec3 nrm(vec3 p) { vec2 e = vec2(0.01, 0.0); return normalize(vec3(well(p + e.xyy).x - well(p - e.xyy).x, well(p + e.yxy).x - well(p - e.yxy).x, well(p + e.yyx).x - well(p - e.yyx).x)); }
vec2 march(vec3 ro, vec3 rd, out float t) {
    t = 0.1; vec2 h = vec2(0.0);
    for (int i = 0; i < 170; i++) { h = well(ro + rd * t); if (abs(h.x) < 0.001 * t) return h; t += h.x * 0.8; if (t > 400.0) break; }
    return vec2(-1.0);
}
vec3 skyN(vec3 rd) {
    vec3 c = mix(vec3(0.03, 0.03, 0.08), vec3(0.004, 0.005, 0.02), pow(max(rd.y, 0.0), 0.5));
    return c + tokenStars(rd, pow(uCtx, 0.42) * 1.04, uForget, 0.55, 1.6) * smoothstep(0.0, 0.1, rd.y);
}
vec3 lampLight(vec3 p, vec3 n) {
    // lamps sit at the front edge of every terrace: approximate their sum as a glowing ring per terrace
    vec3 c = vec3(0.0);
    float r = length(p.xz);
    for (int j = 0; j < 11; j++) {
        float Rj = R0 + float(j) * DR + 0.6, Yj = float(j) * HS + 0.3;
        vec2 q = vec2(r - Rj, p.y - Yj); float d2 = dot(q, q);
        vec3 dirL = normalize(vec3(-(p.xz / max(r, 1e-3)).x * q.x, -q.y, -(p.xz / max(r, 1e-3)).y * q.x));
        float flick = 0.8 + 0.2 * sin(uTime * 7.0 + float(j) * 3.1) + 0.6 * uPerc;
        c += vec3(1.0, 0.5, 0.18) * flick * 0.6 / (1.0 + d2 * 2.5) * (0.3 + 0.7 * sat(dot(n, dirL) + 0.2));
    }
    return c * uP2;
}
vec3 render(vec2 frag) {
    float a = uLocal * uP5 + 0.4;
    vec3 ro = vec3(sin(a) * uP1, uP0, -cos(a) * uP1);
    vec3 ta = vec3(0.0, 2.0, 0.0);
    vec3 rd = camRay(frag, ro, ta, 0.0, 1.6);
    vec3 L = vec3(0.0, 3.0 + 0.5 * sin(uTime), 0.0);
    float IL = 0.6 + 2.5 * uCallOnly + 1.5 * uTihai;
    float t; vec2 h = march(ro, rd, t);
    vec3 col;
    vec3 gold = mix(vec3(0.55, 0.45, 0.38), vec3(0.85, 0.55, 0.3), uP4);
    if (h.x < -0.5) col = skyN(rd);
    else {
        vec3 p = ro + rd * t; vec3 n = nrm(p);
        if (h.y > 1.5) {            // the pool mirrors the temple and the sky
            vec3 r = reflect(rd, normalize(n + vec3(sin(p.x * 3.0 + uTime) * 0.01, 0.0, cos(p.z * 3.0 - uTime) * 0.01)));
            float t2; vec2 h2 = march(p + vec3(0.0, 0.02, 0.0), r, t2);
            vec3 rc = skyN(r);
            if (h2.x > -0.5) { vec3 p2 = p + r * t2; vec3 n2 = nrm(p2); rc = gold * (lampLight(p2, n2) * 0.6 + vec3(0.02, 0.02, 0.05)); }
            rc += vec3(1.0, 0.85, 0.6) * IL * 0.8 * pointGlow(p, r, L, 100.0);
            col = rc * 0.75 + vec3(0.0, 0.01, 0.02);
        } else {
            vec3 alb = gold * (0.75 + 0.25 * noise2(p.xz * 2.0 + p.y));
            // zigzag stairs carved in the terrace walls
            float zz = abs(fract((atan(p.z, p.x) * length(p.xz) * 0.5 + p.y * 1.0)) - 0.5);
            if (abs(n.y) < 0.3) alb *= 0.75 + 0.25 * step(0.25, zz);
            vec3 lc = lampLight(p, n);
            vec3 l = L - p; float dl = length(l);
            lc += vec3(1.0, 0.85, 0.6) * IL * 30.0 * sat(dot(n, l / dl)) / (dl * dl + 1.0);
            lc += vec3(0.025, 0.03, 0.08) * (0.5 + 0.5 * n.y);                     // indigo night sky
            col = alb * lc;
            if (h.y > 0.5) col += vec3(1.0, 0.6, 0.25) * 0.06 * uTihai;           // shrines flare on the stroke
            // the lamps themselves: small flames along each terrace edge
            float r = length(p.xz); float kk = floor((r - R0 - 0.6) / DR + 0.5);
            float Rj = R0 + kk * DR + 0.6, Yj = kk * HS + 0.3;
            float nl = 24.0 + kk * 10.0; float aa = atan(p.z, p.x) * nl / TAU;
            float lamp = exp(-((r - Rj) * (r - Rj) + (p.y - Yj) * (p.y - Yj)) * 30.0) * exp(-pow(fract(aa) - 0.5, 2.0) * 300.0);
            col += vec3(1.0, 0.6, 0.25) * lamp * 6.0 * uP2 * (0.8 + 0.4 * sin(uTime * 9.0 + floor(aa) * 1.7));
        }
        col = mix(col, vec3(0.01, 0.012, 0.03), 1.0 - exp(-t * 0.004));
    }
    col += vec3(1.0, 0.85, 0.6) * IL * pointGlow(ro, rd, L, h.x < -0.5 ? 400.0 : t) * 1.2;
    // lamp flames as tiny bright points along every terrace edge
    return col;
}
