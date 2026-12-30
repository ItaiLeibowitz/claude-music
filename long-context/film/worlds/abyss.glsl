// ABYSS (Undertow). Under the black sea: the light seen from below through the surface, shafts of it falling,
// a seabed of sand ripples and dark rock arches, and the undertow: rivers of bioluminescent plankton.
// P0 depth of the camera (m), P1 light strength, P2 current speed, P3 plankton amount, P4 forward speed, P5 caustic strength
float caust(vec2 p, float t) {
    vec2 q = p * 0.35; float c = 0.0;
    for (int i = 0; i < 3; i++) {
        q += vec2(sin(q.y * 1.3 + t * 0.7), cos(q.x * 1.1 - t * 0.6)) * 0.55;
        c += abs(sin(q.x + q.y * 0.7) * cos(q.y - q.x * 0.4));
        q = mat2(1.5, 1.1, -1.1, 1.5) * q; t *= 1.3;
    }
    return pow(max(1.0 - c / 3.0 * 1.6, 0.0), 6.0) * 3.0;
}
float bedH(vec2 p) {
    float h = -38.0 + fbm2(p * 0.012, 5) * 22.0;
    h += sin(p.x * 0.55 + sin(p.y * 0.08) * 3.0) * 0.18 * smoothstep(-30.0, -36.0, h); // sand ripples in the hollows
    return h;
}
float rocks(vec3 p) {
    // arches and spires: repeated in a loose grid, each cell different
    vec2 cell = floor(p.xz / 70.0); vec3 q = p; q.xz = mod(p.xz, 70.0) - 35.0;
    float r = hash12(cell);
    q.xz += (hash22(cell) - 0.5) * 30.0;
    float d = 1e3;
    if (r > 0.45) {   // an arch: a torus half sunk in the sand
        vec3 a = q; a.xz *= rot(r * 6.0); a.y += 38.0 - 6.0;
        d = sdTorus(a.xyz * vec3(1.0, 1.0, 1.0), vec2(14.0 + r * 8.0, 2.6 + r));
        d = sdTorus(vec3(a.x, a.z, a.y), vec2(14.0 + r * 8.0, 2.6 + r * 1.5));
    } else {          // a spire
        vec3 a = q; a.y += 38.0;
        d = sdCapsule(a, vec3(0.0), vec3(0.0, 20.0 + r * 40.0, 0.0), 3.0 + r * 3.0);
    }
    d += fbm3(p * 0.15, 3) * 2.5;
    return d;
}
float map(vec3 p) { return min(p.y - bedH(p.xz), rocks(p)); }
vec3 nrm(vec3 p) { vec2 e = vec2(0.05, 0.0); return normalize(vec3(map(p + e.xyy) - map(p - e.xyy), map(p + e.yxy) - map(p - e.yxy), map(p + e.yyx) - map(p - e.yyx))); }

vec3 render(vec2 frag) {
    float z = uLocal * uP4;
    vec3 ro = vec3(sin(uLocal * 0.031) * 25.0, -uP0, z);
    ro.y += sin(uLocal * 0.2) * 0.8;
    vec3 ta = ro + vec3(sin(uLocal * 0.05) * 12.0, 13.0 + 4.0 * sin(uLocal * 0.023), 40.0);
    vec3 rd = camRay(frag, ro, ta, 0.05 * sin(uLocal * 0.11), 1.6);
    vec3 L = vec3(ro.x + 10.0, 0.0, ro.z + 70.0);              // the light, floating on the surface ahead
    float IL = uP1 * (0.45 + 0.55 * uCallOnly + 0.35 * uKick * uEnergy);
    vec3 waterDeep = vec3(0.0, 0.008, 0.016), waterLit = vec3(0.02, 0.16, 0.2);
    vec3 col = vec3(0.0);
    // march the solid world
    float t = 0.0; bool hit = false;
    float tmax = 260.0;
    for (int i = 0; i < 140; i++) {
        vec3 p = ro + rd * t; float d = map(p);
        if (d < 0.02 * t * 0.02 + 0.01) { hit = true; break; }
        t += d * 0.75; if (t > tmax) break;
        if (p.y > 0.0) break;
    }
    float tw = t;
    if (hit) {
        vec3 p = ro + rd * t; vec3 n = nrm(p);
        float depth = -p.y;
        vec3 albedo = mix(vec3(0.35, 0.33, 0.28), vec3(0.18, 0.2, 0.22), smoothstep(0.6, 0.9, n.y) < 0.5 ? 1.0 : 0.0);
        albedo = vec3(0.32, 0.3, 0.26) * (0.7 + 0.3 * noise2(p.xz * 0.7));
        float c = caust(p.xz + vec2(0.0, uTime * 0.6), uTime * 0.8) * uP5 * (0.6 + 1.4 * uKickS * uEnergy);
        float sky = sat(n.y * 0.5 + 0.5);
        vec3 lightIn = waterLit * 2.5 * exp(-depth * 0.04) * (sky * 0.5 + c * sky);
        vec3 lp = L - p; float dl = length(lp);
        lightIn += vec3(1.0, 0.8, 0.55) * IL * 200.0 * sat(dot(n, lp / dl)) / (dl * dl) * exp(-dl * 0.02);
        col = albedo * lightIn;
        // glowing plankton dust settled on the rocks
        col += vec3(0.1, 0.7, 0.9) * smoothstep(0.62, 0.8, noise3(p * 0.35)) * 0.08 * uP3 * (0.3 + uRoll);
    } else if (rd.y > 0.0) {
        // the surface from below: Snell's window, total internal reflection outside it
        float tS = (0.0 - ro.y) / rd.y; tw = tS;
        vec3 ps = ro + rd * tS;
        vec2 wv = vec2(noise2(ps.xz * 0.08 + uTime * 0.2), noise2(ps.xz * 0.08 - uTime * 0.17)) - 0.5;
        vec3 n = normalize(vec3(wv.x * 0.25, -1.0, wv.y * 0.25));
        float cosI = dot(-rd, -n);
        float window = smoothstep(0.62, 0.7, rd.y + wv.x * 0.04);
        vec3 above = vec3(0.012, 0.025, 0.04);
        vec3 ld = normalize(L - ps + vec3(0.0, 12.0, 0.0));
        vec3 rr = refract(rd, n, 1.33);
        above += vec3(1.0, 0.8, 0.55) * IL * 2.5 * pow(sat(dot(normalize(L + vec3(0, 6, 0) - ro), rd)), 900.0);
        col = mix(waterDeep * 0.5, above * 4.0, window);
        col += vec3(1.0, 0.85, 0.6) * IL * 0.6 * pow(sat(dot(normalize(L - ro), rd)), 200.0);
    }
    // water: absorption + in-scattering
    float fog = 1.0 - exp(-tw * 0.022);
    vec3 inscat = mix(waterDeep, waterLit * 0.35, sat(rd.y * 0.6 + 0.4)) * (0.6 + 0.4 * exp(ro.y * 0.03));
    col = mix(col, inscat, fog);
    // light shafts: march the view ray through the shadow pattern of the moving surface
    float shaft = 0.0; float steps = 26.0; float tsm = min(tw, 120.0);
    float jit = hash12(frag + fract(uTime) * 91.0);
    for (int i = 0; i < 26; i++) {
        float s = (float(i) + jit) / steps * tsm;
        vec3 p = ro + rd * s;
        vec2 sp = L.xz + (p.xz - L.xz) * (90.0 / (90.0 - p.y));                         // project along the (slanted) light direction
        float c = caust(sp * 0.25 + vec2(0.0, uTime * 0.15), uTime * 0.4);
        shaft += c * exp(p.y * 0.05) * exp(-s * 0.02);
    }
    col += vec3(0.3, 0.6, 0.62) * shaft / steps * tsm * 0.03 * uP5 * (0.7 + 0.6 * uKickS * uEnergy);
    // the light's glow through the water
    col += vec3(1.0, 0.8, 0.55) * IL * 0.6 * pointGlow(ro, rd, L, tw) * exp(-length(L - ro) * 0.01);
    // undertow: rivers of plankton, cells of glowing points streaming with the current
    float flow = uTime * uP2;
    for (int layer = 0; layer < 3; layer++) {
        float sc = 6.0 + float(layer) * 5.0;
        for (int k = 0; k < 10; k++) {
            float s = sc * (float(k) + 0.5) * 0.9 + sc * 0.3 * float(layer);
            if (s > tw) break;
            vec3 p = ro + rd * s;
            vec3 q = p + vec3(flow * (1.0 + float(layer) * 0.3), sin(p.z * 0.05 + uTime * 0.3) * 2.0, 0.0);
            vec3 id = floor(q / 2.2); vec3 f = fract(q / 2.2) - 0.5;
            vec3 o = (hash33(id + float(layer) * 7.0) - 0.5) * 0.7;
            vec3 dv = f - o; dv.x *= 0.25 / (0.25 + uP2 * 0.08 * (1.0 + 3.0 * uRoll));   // streaks along the current
            float g = exp(-dot(dv, dv) * 900.0) * smoothstep(3.0, 9.0, s);
            float band = smoothstep(0.3, 0.9, noise3(vec3(p.x * 0.01 + flow * 0.01, p.y * 0.08, p.z * 0.03)));   // rivers
            col += vec3(0.2, 0.85, 1.0) * g * band * uP3 * (0.4 + 2.5 * uRoll) * 4.0 * exp(-s * 0.03);
        }
    }
    return col;
}
