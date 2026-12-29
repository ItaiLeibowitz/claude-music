// DESERT (Hands, Ritual). Dunes at the blue hour, a ring of standing stones, a huge low moon that is the light.
// In Ritual night falls, fire rises from the stones on every ritual hit, embers drift up.
// P0 dusk (1) .. night (0), P1 fire amount, P2 camera mode (0 approach, 1 orbit the ring), P3 moon size, P4 glyph glow,
// P5 sand-wind amount, P6 camera height, P7 camera distance from the ring
#define NST 12
float duneH(vec2 p) {
    vec2 q = p * 0.012;
    float w = fbm2(q * 0.7, 3);
    float d1 = 1.0 - abs(sin((q.x * 0.8 + q.y * 0.35) * 3.0 + w * 4.0));
    float d2 = 1.0 - abs(sin((q.x * 0.3 - q.y * 0.9) * 5.0 + w * 3.0));
    float h = pow(d1, 1.6) * 16.0 + pow(d2, 2.0) * 5.0 + fbm2(q * 4.0, 3) * 3.0;
    float ring = length(p);
    h *= smoothstep(40.0, 160.0, ring) * 0.85 + 0.15;           // the ring stands on a flat pan
    return h - 2.0;
}
vec2 stoneMap(vec3 p) {
    float d = 1e3, id = -1.0;
    float a = atan(p.z, p.x); float sector = TAU / float(NST);
    float k = floor(a / sector + 0.5); float aa = k * sector;
    vec3 q = p; q.xz = rot(-aa) * q.xz; q.x -= 42.0;
    float r = hash11(k + 3.0);
    float hgt = 9.0 + r * 7.0;
    vec3 s = q; s.y -= hgt * 0.5 - 1.0; s.xz *= rot(r * 0.6 - 0.3);
    float b = sdBox(s, vec3(1.6 + r * 0.5, hgt * 0.5, 0.9 + r * 0.3)) - 0.25;
    b += fbm3(p * 0.6, 3) * 0.35;
    if (b < d) { d = b; id = k; }
    // the altar stone in the middle
    float al = sdBox(p - vec3(0.0, 0.6, 0.0), vec3(3.0, 1.2, 1.6)) - 0.3 + fbm3(p * 0.8, 2) * 0.2;
    if (al < d) { d = al; id = 99.0; }
    // far monoliths scattered across the dunes
    vec2 cell = floor(p.xz / 160.0); vec2 o = (hash22(cell) - 0.5) * 100.0;
    if (hash12(cell + 5.0) > 0.6 && length(cell) > 0.5) {
        vec3 m = p; m.xz = mod(p.xz, 160.0) - 80.0 - o; float hh = 20.0 + hash12(cell) * 25.0;
        m.y -= hh * 0.5 + duneH(p.xz - m.xz) - 3.0;
        float mb = sdBox(m, vec3(2.2, hh * 0.5, 2.2)) - 0.3;
        if (mb < d) { d = mb; id = 200.0; }
    }
    return vec2(d, id);
}
vec2 map(vec3 p) {
    float t = (p.y - duneH(p.xz)) * 0.55;
    vec2 s = stoneMap(p);
    return t < s.x ? vec2(t, -1.0) : s;
}
vec3 nrm(vec3 p, float e) { vec2 h = vec2(e, 0.0);
    return normalize(vec3(map(p + h.xyy).x - map(p - h.xyy).x, map(p + h.yxy).x - map(p - h.yxy).x, map(p + h.yyx).x - map(p - h.yyx).x)); }
float shadow(vec3 ro, vec3 rd) {
    float res = 1.0, t = 0.3;
    for (int i = 0; i < 40; i++) { float h = map(ro + rd * t).x; res = min(res, 10.0 * h / t); t += clamp(h, 0.3, 8.0); if (res < 0.01 || t > 200.0) break; }
    return sat(res);
}
vec3 MOON; float NIGHT;
vec3 sky(vec3 rd) {
    float y = max(rd.y, 0.0);
    vec3 dusk = mix(vec3(0.9, 0.38, 0.16), vec3(0.08, 0.12, 0.32), pow(y, 0.35));
    dusk = mix(dusk, vec3(0.012, 0.02, 0.06), smoothstep(0.1, 0.7, y));
    vec3 night = mix(vec3(0.03, 0.035, 0.06), vec3(0.002, 0.003, 0.008), pow(y, 0.4));
    vec3 c = mix(night, dusk, uP0);
    c += tokenStars(rd, pow(uCtx, 0.42) * 1.04, uForget, 0.55, 1.6) * smoothstep(0.0, 0.08, rd.y) * (1.0 - 0.7 * uP0);
    // the moon: the light, huge and low
    float mu = dot(rd, MOON); float rad = 0.055 * uP3;
    float disc = smoothstep(cos(rad), cos(rad * 0.97), mu);
    float tex = 0.75 + 0.25 * fbm2(vec2(atan(rd.x - MOON.x, rd.y - MOON.y), acos(mu)) * vec2(3.0, 80.0), 4);
    vec3 mc = mix(vec3(1.0, 0.62, 0.35), vec3(1.0, 0.9, 0.78), 1.0 - uP0 * 0.6);
    float pulse = 1.0 + 0.6 * uCallOnly;
    c += mc * disc * tex * 7.0 * pulse;
    c += mc * pow(sat(mu), 400.0) * 0.6 * pulse + mc * pow(sat(mu), 30.0) * 0.12 * pulse;
    return c;
}
vec3 render(vec2 frag) {
    NIGHT = 1.0 - uP0;
    float a = uLocal * 0.022 + 0.6;
    vec3 ro, ta;
    float dist = uP7;
    if (uP2 < 0.5) {   // approach across the dunes
        ro = vec3(sin(0.3) * dist, 0.0, -dist + uLocal * 1.6); ro.y = duneH(ro.xz) + uP6;
        ta = vec3(0.0, 6.0, 0.0);
    } else {           // orbit the ring
        ro = vec3(sin(a) * dist, uP6, -cos(a) * dist); ta = vec3(0.0, 5.0 + uP6 * 0.15, 0.0);
    }
    vec3 rd = camRay(frag, ro, ta, 0.0, 1.7);
    vec3 fwd = normalize(ta - ro);
    MOON = normalize(vec3(fwd.x, 0.0, fwd.z) + vec3(0.0, 0.11, 0.0) + vec3(0.25, 0.0, 0.0) * cross(vec3(0, 1, 0), vec3(fwd.x, 0, fwd.z)));
    MOON = normalize(vec3(0.15, 0.09, 1.0));
    vec3 col;
    float t = 0.2; vec2 h = vec2(0.0); bool hit = false;
    for (int i = 0; i < 180; i++) {
        vec3 p = ro + rd * t; h = map(p);
        if (abs(h.x) < 0.002 * t) { hit = true; break; }
        t += h.x; if (t > 900.0) break;
    }
    vec3 fireCol = vec3(1.0, 0.45, 0.12);
    float fire = uP1 * (0.35 + 0.65 * max(uDrum, uPerc * 0.7));
    if (hit) {
        vec3 p = ro + rd * t; vec3 n = nrm(p, 0.01 + t * 0.001);
        vec3 alb = h.y < 0.0 ? vec3(0.62, 0.44, 0.3) : vec3(0.36, 0.33, 0.31);
        if (h.y < 0.0) alb *= 0.9 + 0.1 * sin(dot(p.xz, vec2(1.3, 2.1)) * 7.0 + fbm2(p.xz * 0.3, 2) * 6.0) * exp(-t * 0.02);   // wind ripples
        vec3 lm = MOON; float sh = shadow(p + n * 0.05, lm);
        float dif = sat(dot(n, lm));
        vec3 moonC = mix(vec3(0.5, 0.6, 0.9) * 0.5, vec3(1.0, 0.7, 0.45) * 1.6, uP0);
        col = alb * moonC * dif * sh;
        col += alb * mix(vec3(0.02, 0.025, 0.05), vec3(0.18, 0.12, 0.14), uP0) * (0.5 + 0.5 * n.y);   // sky fill
        // rim of the dunes against the moon
        col += alb * moonC * pow(sat(1.0 + dot(rd, n)), 3.0) * 0.2 * sat(dot(-rd, lm) * -1.0 + 0.3);
        // glyphs carved into the standing stones glow with the hand drums and the call
        if (h.y >= 0.0 && h.y < 50.0) {
            float g = step(0.85, fract(p.y * 1.3 + hash11(h.y) * 7.0)) * step(0.5, fract(atan(p.z, p.x) * 40.0 + p.y * 0.2));
            col += vec3(1.0, 0.5, 0.2) * g * uP4 * (0.15 + 2.5 * max(uPerc, uCallOnly)) ;
        }
        // firelight from the ring
        for (int k = 0; k < NST; k++) {
            float aa = float(k) * TAU / float(NST);
            vec3 fp = vec3(cos(aa), 0.0, sin(aa)) * 36.0 + vec3(0.0, 3.0, 0.0);
            vec3 l = fp - p; float dl = length(l);
            col += alb * fireCol * fire * 60.0 * sat(dot(n, l / dl)) / (dl * dl + 4.0);
        }
        float fog = 1.0 - exp(-t * 0.0028);
        col = mix(col, sky(normalize(vec3(rd.x, 0.03, rd.z))) * 0.8, fog);
    } else col = sky(rd);
    // fire pillars inside the ring: emissive columns seen through, flickering
    if (fire > 0.01) {
        for (int k = 0; k < NST; k++) {
            float aa = float(k) * TAU / float(NST);
            vec3 fp = vec3(cos(aa), 0.0, sin(aa)) * 36.0;
            // closest approach of the ray to a vertical line at fp
            vec2 d2 = ro.xz - fp.xz; vec2 r2 = rd.xz; float tt = -dot(d2, r2) / max(dot(r2, r2), 1e-5);
            if (tt < 0.0 || (hit && tt > t)) continue;
            vec3 q = ro + rd * tt; float dd = length(q.xz - fp.xz);
            float hh = q.y; float top = 6.0 + 22.0 * fire * (0.6 + 0.4 * noise2(vec2(float(k), uTime * 3.0)));
            float body = exp(-dd * dd * 0.9) * smoothstep(top, 0.0, hh) * step(0.0, hh);
            float flick = 0.6 + 0.4 * noise2(vec2(hh * 0.4 - uTime * 6.0, float(k) * 3.0));
            vec3 fc = mix(vec3(1.0, 0.75, 0.4), vec3(1.0, 0.25, 0.05), sat(hh / top * 1.4));
            col += fc * body * flick * fire * 4.0 + vec3(1.0, 0.85, 0.6) * exp(-dd * dd * 6.0) * smoothstep(top * 0.5, 0.0, hh) * fire * 3.0;
        }
        // embers
        for (int k = 0; k < 6; k++) {
            float s = 8.0 + float(k) * 9.0;
            vec3 p = ro + rd * s; if (hit && s > t) break;
            vec3 q = p + vec3(0.0, -uTime * 2.5, 0.0); q.x += sin(q.y * 0.3 + uTime) * 1.5;
            vec3 id = floor(q / 3.0); vec3 f = fract(q / 3.0) - 0.5 - (hash33(id) - 0.5) * 0.7;
            float g = exp(-dot(f, f) * 1500.0) * step(0.7, hash13(id + 4.0)) * smoothstep(70.0, 20.0, length(p.xz));
            col += vec3(1.0, 0.5, 0.15) * g * fire * 6.0;
        }
    }
    // sand blowing off the crests
    float sw = uP5 * fbm3(vec3(rd.x * 8.0 - uTime * 0.6, rd.y * 40.0, rd.z * 8.0), 4) * exp(-max(rd.y, 0.0) * 30.0);
    col += vec3(0.6, 0.42, 0.3) * sw * 0.08 * (0.3 + uP0);
    return col;
}
