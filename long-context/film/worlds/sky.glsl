// SKY (Breath). Night above a sea of clouds. An aurora breathes overhead; when the anthem is first sung it moves with
// every note. In the spin the camera tilts up and climbs, and the horizon starts to burn: the sun is coming.
// P0 aurora amount, P1 camera height above the cloud tops, P2 camera pitch (up), P3 sunrise glow at the horizon,
// P4 cloud coverage, P5 forward speed
float cloudD(vec3 p) {
    float h = p.y / 7.0;
    if (h < 0.0 || h > 1.0) return 0.0;
    vec3 q = p * 0.09 + vec3(uTime * 0.02, 0.0, uTime * 0.035);
    float n = fbm3(q, 5);
    float prof = smoothstep(0.0, 0.25, h) * smoothstep(1.0, 0.45, h);
    return sat((n - (1.0 - uP4) * 0.62 - h * 0.18) * 3.0) * prof;
}
vec3 auroraCol(vec3 ro, vec3 rd) {
    vec3 acc = vec3(0.0);
    if (rd.y < 0.02) return acc;
    float notes = uAnthem; float ph = uAnthemP;
    float jit = hash12(gl_FragCoord.xy + fract(uTime * 7.0) * 37.0);
    for (int i = 0; i < 28; i++) {
        float hgt = 40.0 + (float(i) + jit) * 1.6;
        float t = (hgt - ro.y) / rd.y; vec3 p = ro + rd * t;
        vec2 q = p.xz * 0.006;
        float w = fbm2(q * 1.3 + vec2(uTime * 0.01, 0.0), 3);
        float curt = exp(-abs(sin(q.x * 2.5 + w * 4.0 + sin(q.y * 1.5 + uTime * 0.05) * 1.2)) * 9.0);
        float ripple = max(0.0, 0.6 + 0.4 * sin(q.x * 30.0 - uTime * 2.0 + w * 10.0) + notes * 0.8 * sin(q.x * 12.0 + ph * 0.7));
        float fade = float(i) / 28.0;
        vec3 c = mix(vec3(0.15, 1.0, 0.45), vec3(0.55, 0.25, 1.0), smoothstep(0.2, 0.9, fade));
        acc += c * curt * ripple * (1.0 - fade) * exp(-t * 0.002);
    }
    return acc / 28.0 * uP0 * (0.6 + 1.6 * uAnthemH + 0.5 * uPad) * smoothstep(0.03, 0.2, rd.y);
}
vec3 render(vec2 frag) {
    float z = uLocal * uP5;
    vec3 ro = vec3(0.0, 7.0 + uP1, z);
    vec3 ta = ro + vec3(sin(uLocal * 0.02) * 10.0, -6.0 + uP2 * 30.0, 40.0);
    vec3 rd = camRay(frag, ro, ta, sin(uLocal * 0.03) * 0.03, 1.5);
    vec3 sunDir = normalize(vec3(0.1, -0.08 + uP3 * 0.06, 1.0));
    // sky
    vec3 col = mix(vec3(0.004, 0.006, 0.014), vec3(0.0006, 0.001, 0.003), pow(max(rd.y, 0.0), 0.4));
    col += tokenStars(rd, pow(uCtx, 0.42) * 1.04, uForget, 0.55, 1.6) * smoothstep(0.0, 0.1, rd.y) * (1.0 - uP3 * 0.8);
    vec3 aur = auroraCol(ro, rd);
    col += aur;
    // the coming sun: a burning band on the horizon
    float mu = dot(normalize(vec3(rd.x, max(rd.y, -0.02), rd.z)), sunDir);
    vec3 dawn = vec3(1.0, 0.45, 0.15) * exp(-abs(rd.y + 0.02) * 22.0) * pow(sat(mu * 0.5 + 0.5), 6.0) * 2.5
              + vec3(1.0, 0.75, 0.4) * pow(sat(mu), 60.0) * 3.0;
    col += dawn * uP3;
    vec3 sd2 = normalize(vec3(0.1, -0.03 + uP6 * 0.25, 1.0));
    float mus = dot(rd, sd2);
    col += vec3(1.0, 0.85, 0.6) * 40.0 * smoothstep(0.99955, 0.9997, mus) * uP3;
    vec3 sx = normalize(cross(sd2, vec3(0, 1, 0))), sy = cross(sx, sd2);
    float ang = atan(dot(rd, sy), dot(rd, sx));
    float rays = pow(noise2(vec2(ang * 14.0, uTime * 0.2)), 2.0) * 1.2 + 0.3;
    col += vec3(1.0, 0.7, 0.4) * rays * pow(sat(mus), 18.0) * uP3 * uP6 * 0.8 * (rd.y > -0.01 ? 1.0 : 0.3);
    // clouds below: march the slab
    if (rd.y < 0.0) {
        float t0 = (7.0 - ro.y) / rd.y, t1 = (0.0 - ro.y) / rd.y;
        t1 = min(t1, t0 + 220.0);
        float T = 1.0; vec3 L = vec3(0.0);
        float jit = hash12(frag + fract(uTime * 13.0) * 50.0);
        float steps = 40.0; float dt = (t1 - t0) / steps;
        for (int i = 0; i < 40; i++) {
            float t = t0 + (float(i) + jit) * dt;
            vec3 p = ro + rd * t;
            float d = cloudD(p);
            if (d > 0.01) {
                float above = cloudD(p + vec3(0.0, 1.2, 0.0)) + cloudD(p + vec3(0.0, 2.6, 0.0));
                float lit = exp(-above * 1.6);
                vec3 amb = vec3(0.006, 0.008, 0.014) + vec3(0.1, 0.55, 0.3) * uP0 * 0.03 * (0.6 + 1.6 * uAnthemH) * (p.y / 7.0);
                vec3 sunL = vec3(1.0, 0.5, 0.2) * uP3 * 0.6 * pow(sat(dot(rd, sunDir) * 0.5 + 0.5), 3.0);
                vec3 c = (amb + sunL) * lit * lit * (0.3 + 0.7 * (p.y / 7.0));
                float a = 1.0 - exp(-d * dt * 0.55);
                L += T * a * c; T *= 1.0 - a;
                if (T < 0.02) break;
            }
        }
        vec3 under = vec3(0.002, 0.003, 0.006);
        col = L + T * mix(under, col, 0.2);
        // haze toward the horizon
        float far = 1.0 - exp(-t0 * 0.004);
        col = mix(col, vec3(0.006, 0.009, 0.018) + dawn * uP3 * 0.4 + aur * 0.3, far * 0.7);
    }
    // the call: the light glowing from inside the clouds, far ahead
    vec3 Lc = vec3(ro.x + 20.0, 3.0, ro.z + 260.0);
    col += vec3(1.0, 0.85, 0.6) * (0.15 + 1.8 * uCallOnly) * pointGlow(ro, rd, Lc, 400.0) * 0.5 * (1.0 - uP3);
    return col;
}
