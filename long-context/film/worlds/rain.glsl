// ACID RAIN. A canyon of brutalist towers in heavy rain. Red lasers sweep the street on every acid note (the 303's pitch
// sets their angle), the wet ground mirrors everything, white strobes on the claps in the drop.
// P0 laser amount, P1 rain amount, P2 strobe amount, P3 camera speed, P4 window lights, P5 camera height, P6 fog density
float towers(vec3 p, out float id) {
    float side = p.x < 0.0 ? -1.0 : 1.0;
    vec3 q = p; q.x = abs(q.x);
    float k = floor(q.z / 34.0); q.z = mod(q.z, 34.0) - 17.0;
    float r = hash12(vec2(k, side));
    float w = 8.0 + r * 10.0, hh = 60.0 + r * 140.0;
    vec3 c = vec3(16.0 + w + r * 6.0, hh * 0.5, 0.0);
    float d = sdBox(q - c, vec3(w, hh * 0.5, 14.0 + r * 2.0));
    // vertical fins
    float fins = abs(fract(q.z * 0.25) - 0.5) - 0.12;
    d = max(d, -max(sdBox(q - c + vec3(w - 0.4, 0.0, 0.0), vec3(1.2, hh * 0.5 - 6.0, 12.0)), fins));
    // a stepped crown
    d = min(d, sdBox(q - vec3(c.x + 2.0, hh + 4.0, 0.0), vec3(w * 0.6, 4.0, 9.0)));
    id = k * 2.0 + (side + 1.0) * 0.5;
    return d;
}
vec2 map(vec3 p) { float id; float t = towers(p, id); float g = p.y; return t < g ? vec2(t, id) : vec2(g, -1.0); }
vec3 nrm(vec3 p) { vec2 e = vec2(0.02, 0.0); return normalize(vec3(map(p + e.xyy).x - map(p - e.xyy).x, map(p + e.yxy).x - map(p - e.yxy).x, map(p + e.yyx).x - map(p - e.yyx).x)); }
vec2 march(vec3 ro, vec3 rd, float tmax, int n) {
    float t = 0.05; vec2 h = vec2(0.0);
    for (int i = 0; i < 160; i++) { if (i >= n) break; h = map(ro + rd * t); if (h.x < 0.002 * t) return vec2(t, h.y); t += h.x * 0.9; if (t > tmax) break; }
    return vec2(-1.0, 0.0);
}
// distance between the view ray and a beam (ray from e along b), returns (distance, t along view, s along beam)
vec3 rayRay(vec3 ro, vec3 rd, vec3 e, vec3 b) {
    vec3 w = ro - e; float a = dot(rd, rd), bb = dot(rd, b), c = dot(b, b), d = dot(rd, w), ee = dot(b, w);
    float den = max(a * c - bb * bb, 1e-5);
    float t = (bb * ee - c * d) / den, s = (a * ee - bb * d) / den;
    t = max(t, 0.0); s = max(s, 0.0);
    return vec3(length(ro + rd * t - e - b * s), t, s);
}
vec3 lasers(vec3 ro, vec3 rd, float tmax, float zc) {
    vec3 col = vec3(0.0);
    float amt = uP0 * (0.25 + 1.6 * uAcid) ;
    if (amt < 0.01) return col;
    float pit = uAcidPit[0];
    for (int k = 0; k < 6; k++) {
        float side = (k % 2 == 0) ? -1.0 : 1.0;
        float zk = (floor(zc / 70.0) + float(k / 2)) * 70.0 + 35.0;
        vec3 e = vec3(side * 15.0, 46.0 + float(k) * 3.0, zk);
        float sweep = (pit - 46.0) * 0.06 + sin(uTime * 0.5 + float(k) * 1.7) * 0.4;
        for (int j = 0; j < 5; j++) {
            float ang = sweep + (float(j) - 2.0) * 0.16;
            vec3 b = normalize(vec3(-side * cos(ang) * 0.8, -0.5 + 0.25 * sin(sweep * 0.7 + float(k)), sin(ang) * 1.2 - 0.6));
            vec3 r = rayRay(ro, rd, e, b);
            if (r.y > tmax) continue;
            float g = exp(-r.x * 9.0) * 1.0 + exp(-r.x * 1.0) * 0.08 + exp(-r.x * 0.2) * 0.012;
            col += vec3(1.0, 0.04, 0.02) * g * amt * exp(-r.y * 0.006);
        }
    }
    return col;
}
vec3 hazeCol(vec3 rd, float t) {
    float far = 1.0 - exp(-t * 0.004);
    // cold blue haze, with the warm glow of the city low at the end of the street
    vec3 c = mix(vec3(0.006, 0.009, 0.013), vec3(0.05, 0.085, 0.12), far * far);
    c += vec3(0.2, 0.09, 0.04) * far * far * exp(-max(rd.y, 0.0) * 9.0) * exp(-abs(rd.x) * 3.0);
    c *= 0.5 + 0.5 * exp(-max(rd.y, 0.0) * 3.0);
    return c + vec3(0.25, 0.03, 0.02) * uP0 * uAcid * 0.15 * far;
}
vec3 shade(vec3 ro, vec3 rd, vec2 h, float zc, bool second) {
    vec3 p = ro + rd * h.x; vec3 n = nrm(p);
    vec3 fogc = vec3(0.025, 0.03, 0.035);
    vec3 col = vec3(0.03, 0.034, 0.04) * (0.3 + 0.7 * sat(n.y + 0.3)) * (0.5 + 0.5 * exp(-p.y * 0.01));
    // concrete, lit from the sky glow above the canyon and the lasers
    col *= 0.6 + 0.4 * noise2(p.yz * 0.3);
    col += vec3(0.5, 0.03, 0.02) * uP0 * uAcid * 0.04 * sat(n.y * 0.5 + 0.5);
    if (h.y >= 0.0) {
        // windows: a grid, some lit, warm or cold
        vec2 g = vec2(p.z * 0.9, p.y * 0.45); if (abs(n.x) < 0.5) g.x = p.x * 0.9;
        vec2 id = floor(g); vec2 f = fract(g);
        float floorLit = step(0.45, noise2(vec2(id.y * 0.37, floor(id.x / 6.0) + h.y * 3.0)));   // whole floors on or off
        float on = step(0.6, hash12(id + h.y * 13.0)) * floorLit;
        float frame = smoothstep(0.08, 0.14, f.x) * smoothstep(0.92, 0.86, f.x) * smoothstep(0.15, 0.25, f.y) * smoothstep(0.85, 0.75, f.y);
        float aa = exp(-h.x * 0.012);                                // far away, windows melt into an average glow
        float lit = mix(0.22 * 0.4 * 0.55, on * frame, aa);
        vec3 wc = mix(vec3(1.0, 0.62, 0.32), vec3(0.55, 0.75, 1.0), step(0.75, hash12(id + 7.0)));
        col += wc * lit * uP4 * 0.22 * (0.8 + 0.2 * sin(uTime * 0.5 + hash12(id) * 30.0));
    }
    float fog = 1.0 - exp(-h.x * uP6 * (1.0 + p.y * 0.012));
    return mix(col, hazeCol(rd, h.x), fog);
}
vec3 render(vec2 frag) {
    float zc = uLocal * uP3;
    vec3 ro = vec3(sin(uLocal * 0.05) * 3.0, uP5 + sin(uLocal * 0.13) * 1.0, zc);
    vec3 ta = ro + vec3(sin(uLocal * 0.03) * 4.0, 8.0, 40.0);
    vec3 rd = camRay(frag, ro, ta, 0.03 * sin(uLocal * 0.07), 1.5);
    vec3 fogc = vec3(0.025, 0.03, 0.035);
    vec2 h = march(ro, rd, 700.0, 150);
    vec3 col; float tmax = h.x < 0.0 ? 700.0 : h.x;
    if (h.x < 0.0) col = hazeCol(rd, 700.0) * (0.5 + 0.5 * exp(-max(rd.y, 0.0) * 4.0));
    else if (h.y < 0.0) {
        // wet ground: puddles mirror the canyon, rings from the rain
        vec3 p = ro + rd * h.x;
        float wet = smoothstep(0.35, 0.6, fbm2(p.xz * 0.08, 3));
        vec2 rp = p.xz * 2.0; vec2 cid = floor(rp); vec2 cf = fract(rp) - 0.5;
        float ph = fract(uTime * 1.3 + hash12(cid) * 7.0);
        float ring = sin(length(cf - (hash22(cid) - 0.5) * 0.4) * 40.0 - ph * 20.0) * (1.0 - ph) * 0.02 * uP1 * exp(-h.x * 0.05);
        vec3 n = normalize(vec3(ring + (noise2(p.xz * 0.8) - 0.5) * 0.05 * (1.0 - wet), 1.0, ring * 0.7));
        vec3 r = reflect(rd, n);
        vec2 h2 = march(p + n * 0.05, r, 400.0, 80);
        vec3 rc = h2.x < 0.0 ? hazeCol(r, 400.0) : shade(p, r, h2, zc, true);
        rc += lasers(p, r, h2.x < 0.0 ? 400.0 : h2.x, zc);
        float fr = mix(0.25, 0.9, wet);
        col = mix(vec3(0.02) * (0.6 + 0.4 * noise2(p.xz)), rc, fr);
        col = mix(col, hazeCol(rd, h.x), 1.0 - exp(-h.x * uP6));
    } else col = shade(ro, rd, h, zc, false);
    col += lasers(ro, rd, tmax, zc);
    // haze lit by the strobes and a distant red beacon: the call, at the end of the street
    float strobe = uP2 * uClap * step(0.6, uEnergy);
    col += vec3(0.9, 0.95, 1.0) * strobe * (0.25 + 0.5 * (1.0 - exp(-tmax * 0.01)));
    vec3 bp = vec3(0.0, 120.0, zc + 600.0);
    col += vec3(1.0, 0.15, 0.08) * (0.3 + 1.5 * uCallOnly) * 0.25 * pointGlow(ro, rd, bp, tmax) * 6.0;
    // rain: three layers of streaks in screen space, falling
    vec2 uv = frag / uRes.y;
    for (int l = 0; l < 3; l++) {
        float sc = 18.0 + float(l) * 22.0; float sp = 2.2 - float(l) * 0.5;
        vec2 q = vec2(uv.x * sc + uv.y * sc * 0.08, uv.y * sc * 0.08 + uTime * sp * 3.0);
        vec2 id = floor(q); vec2 f = fract(q);
        float x0 = hash12(id + float(l) * 9.0);
        float streak = smoothstep(0.035, 0.0, abs(f.x - x0)) * smoothstep(0.0, 0.3, f.y) * smoothstep(1.0, 0.6, f.y) * step(0.55, hash12(id + 3.1));
        col += vec3(0.6, 0.65, 0.7) * streak * uP1 * (0.02 + 0.15 * uP0 * uAcid) / (1.0 + float(l));
    }
    return col;
}
