// PHASE. Two worlds of crystal face each other, one hanging upside down above the other. The upper one drifts out of
// phase (turning, sliding), the two melodies drift apart; at the lock they meet tip to tip and flash.
// P0 phase angle of the upper world, P1 phase slide, P2 crystal glow, P3 gap between worlds, P4 forward speed, P5 lock flash
float crystal(vec3 p, out float id) {
    // hex-ish grid of crystal spires
    vec2 g = p.xz / 6.0; vec2 c = floor(g); vec2 f = fract(g) - 0.5;
    float d = 1e3; id = 0.0;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
        vec2 cc = c + vec2(i, j);
        float r = hash12(cc);
        vec2 o = (hash22(cc + 2.0) - 0.5) * 0.6;
        vec3 q = p - vec3((cc.x + 0.5 + o.x) * 6.0, 0.0, (cc.y + 0.5 + o.y) * 6.0);
        float H = 3.0 + r * r * 15.0;
        q.xz *= rot(r * 6.0);
        // hexagonal prism with a pointed tip
        vec3 a = abs(q); float hex = max(a.x * 0.866 + a.z * 0.5, a.z) - (0.5 + r * 1.1);
        float body = max(hex, q.y - H);
        float tip = max(hex + (q.y - H) * 0.7, -q.y + H - 0.01);
        float cr = max(hex + max(q.y - H, 0.0) * 0.45, q.y - H - 4.0);
        if (cr < d) { d = cr; id = r; }
    }
    return max(d, -p.y - 1.0);
}
float GAP;
vec3 upperP(vec3 p) {             // the upper world: mirrored, turned and slid by the phase
    vec3 q = vec3(p.x, 2.0 * GAP - p.y, p.z);
    q.xz = rot(uP0) * q.xz; q.x += uP1 * 6.0;
    return q;
}
vec3 map(vec3 p) {               // distance, id, which world (0 lower, 1 upper)
    float i1, i2;
    float a = crystal(p, i1);
    float b = crystal(upperP(p), i2);
    return a < b ? vec3(a, i1, 0.0) : vec3(b, i2, 1.0);
}
vec3 nrm(vec3 p) { vec2 e = vec2(0.01, 0.0); return normalize(vec3(map(p + e.xyy).x - map(p - e.xyy).x, map(p + e.yxy).x - map(p - e.yxy).x, map(p + e.yyx).x - map(p - e.yyx).x)); }
vec3 render(vec2 frag) {
    GAP = uP3;
    float z = uLocal * uP4;
    vec3 ro = vec3(sin(uLocal * 0.04) * 8.0, GAP + sin(uLocal * 0.07) * GAP * 0.25, z);
    vec3 ta = ro + vec3(sin(uLocal * 0.03) * 6.0, 0.0, 30.0);
    vec3 rd = camRay(frag, ro, ta, sin(uLocal * 0.05) * 0.08 + uP0 * 0.15, 1.35);
    float t = 0.1; vec3 h = vec3(0.0); bool hit = false; float glow = 0.0;
    for (int i = 0; i < 160; i++) {
        vec3 p = ro + rd * t; h = map(p);
        glow += exp(-h.x * 2.5) * 0.003;
        if (h.x < 0.002 * t) { hit = true; break; }
        t += h.x * 0.85; if (t > 300.0) break;
    }
    vec3 ice = vec3(0.55, 0.85, 1.0), vio = vec3(0.65, 0.45, 1.0);
    vec3 col = vec3(0.004, 0.006, 0.014);
    // the seam where the two worlds meet: a line of light at the horizon
    float seam = exp(-abs(rd.y) * 120.0) * 0.6 + exp(-abs(rd.y) * 12.0) * 0.05;
    col += mix(ice, vio, 0.5) * seam * (0.5 + 1.5 * uP5);
    if (hit) {
        vec3 p = ro + rd * t; vec3 n = nrm(p);
        vec3 tint = h.z < 0.5 ? ice : vio;
        float fr = pow(1.0 - sat(dot(n, -rd)), 4.0);
        // inner glow rising to the tips, pulsing with the phase melody
        float y = h.z < 0.5 ? p.y : 2.0 * GAP - p.y;
        float inner = smoothstep(0.0, 26.0, y) * (0.3 + 1.6 * uPhase + 0.8 * uMel) * uP2;
        col = tint * (0.01 + inner * 0.35 + fr * 0.6);
        // facet lines
        col += tint * pow(abs(sin(dot(p, vec3(1.3, 0.2, 0.9)) * 1.1)), 200.0) * 0.25 * uP2;
        col += tint * exp(-abs(y - 0.0) * 0.0) * smoothstep(0.6, 1.0, y / 22.0) * (0.2 + 1.5 * uPhase) * uP2 * 0.5;
        col = mix(col, vec3(0.004, 0.006, 0.014), 1.0 - exp(-t * 0.012));
    }
    col += mix(ice, vio, 0.5) * glow * 0.12 * (0.4 + uKick * uEnergy);
    // the lock: a flash along the seam and through everything
    col += vec3(0.9, 0.95, 1.0) * uP5 * 0.25;
    // the call: a star exactly on the seam
    vec3 L = ro + vec3(0.0, GAP - ro.y, 200.0);
    col += vec3(1.0, 0.9, 0.8) * (0.2 + 2.0 * uCallOnly) * pointGlow(ro, rd, L, hit ? t : 300.0) * 1.0;
    return col;
}
