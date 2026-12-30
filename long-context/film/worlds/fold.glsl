// FOLD. Space folds itself. Starts as a lattice corridor (box folds only), and as P1 rises each fold also rotates, and the
// corridor becomes a kaleidoscopic fractal; colour floods in with the psytrance.
// P0 forward speed, P1 fold twist (0..1), P2 colour amount, P3 glow, P4 scale of the fractal, P5 kick breathing
vec3 TRAP;
float de(vec3 p) {
    float tunnel = 0.55 * uP4 - length(p.xy);
    float PER = 3.6 * uP4; p = mod(p + 0.5 * PER, PER) - 0.5 * PER;
    float tw = uP1;
    float a1 = tw * (0.6 + 0.25 * sin(uTime * 0.11)), a2 = tw * (0.9 + 0.3 * sin(uTime * 0.07 + 1.0));
    float sc = 2.0 + 0.08 * uP5 * uKickS * uEnergy;
    vec3 off = vec3(1.4, 1.1, 1.6) * uP4;
    float s = 1.0; TRAP = vec3(1e3);
    for (int i = 0; i < 5; i++) {
        p = abs(p);
        if (p.x < p.y) p.xy = p.yx;
        if (p.x < p.z) p.xz = p.zx;
        p.xy *= rot(a1); p.yz *= rot(a2);
        p = p * sc - off * (sc - 1.0);
        s *= sc;
        TRAP = min(TRAP, abs(p));
    }
    return max(sdBox(p, vec3(1.0)) / s, tunnel);
}
vec3 nrm(vec3 p, float e) { vec2 h = vec2(e, 0.0); return normalize(vec3(de(p + h.xyy) - de(p - h.xyy), de(p + h.yxy) - de(p - h.yxy), de(p + h.yyx) - de(p - h.yyx))); }
vec3 pal(float t) { return 0.5 + 0.5 * cos(TAU * (vec3(1.0, 0.9, 0.8) * t + vec3(0.55, 0.15, 0.85))); }
vec3 render(vec2 frag) {
    float z = uLocal * uP0;
    vec3 ro = vec3(0.0, 0.0, z);
    vec3 ta = ro + vec3(sin(uLocal * 0.1) * 0.6, cos(uLocal * 0.13) * 0.4, 4.0);
    vec3 rd = camRay(frag, ro, ta, uLocal * 0.05 * uP1, 1.3);
    float t = 0.02, glow = 0.0; bool hit = false; int steps = 0;
    for (int i = 0; i < 140; i++) {
        vec3 p = ro + rd * t; float d = de(p);
        glow += exp(-d * 30.0) * 0.012;
        if (d < 0.0008 * t) { hit = true; steps = i; break; }
        t += min(d * 0.9, 0.4); if (t > 60.0) break; steps = i;
    }
    bool conv = hit;
    if (!hit && t < 60.0) hit = true;
    vec3 col = vec3(0.0);
    vec3 trap = TRAP;
    vec3 tint = mix(vec3(0.5, 0.56, 0.65), pal(trap.x * 0.6 + trap.z * 0.3 + uTime * 0.03), uP2);
    if (hit) {
        vec3 p = ro + rd * t; vec3 n = nrm(p, 0.0005 * t + 0.0002);
        float ao = conv ? 1.0 - float(steps) / 140.0 : 0.5;
        vec3 l = normalize(vec3(0.4, 0.7, -0.3));
        float dif = sat(dot(n, l)) * 0.7 + 0.3;
        float rim = pow(1.0 - sat(dot(n, -rd)), 3.0);
        vec3 h = normalize(l - rd);
        float spec = pow(sat(dot(n, h)), 40.0);
        col = tint * dif * ao * ao * 0.07 + tint * rim * 0.2 + vec3(0.9, 0.95, 1.0) * spec * ao * 0.25;
        // veins of light in the folds, pulsing with the kick
        float vein = exp(-min(trap.y, trap.z) * 22.0) * exp(-t * 0.1);
        col += mix(vec3(0.6, 0.8, 1.0), pal(trap.x + uTime * 0.05), uP2) * vein * (0.15 + 0.6 * uP2) * (0.4 + 2.0 * uKickS * uEnergy);
        vec3 fogc = mix(vec3(0.004, 0.006, 0.012), pal(uTime * 0.02 + 0.3) * 0.02, uP2);
        col = mix(col, fogc, 1.0 - exp(-t * (0.16 + 0.12 * uP2)));
    }
    col += tint * glow * uP3 * (0.4 + 1.6 * uKick * uEnergy) * 0.15;
    // the call: a white light deep inside the fold
    vec3 L = ro + vec3(0.0, 0.0, 30.0);
    col += vec3(1.0, 0.9, 0.75) * (0.15 + 1.5 * uCallOnly) * pointGlow(ro, rd, L, hit ? t : 60.0) * 0.6;
    return col;
}
