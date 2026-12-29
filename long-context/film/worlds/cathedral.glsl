// CATHEDRAL (Rave Signal). A gothic nave made of night and fog. From the altar, lasers: fans, sweeps and, at the rave,
// a tunnel of beams around us. In the piano break they slow and turn warm; in the hard trance they strobe.
// P0 laser amount, P1 tunnel mode (0 fans .. 1 tunnel of beams), P2 warmth (0 green-white .. 1 gold), P3 strobe,
// P4 camera speed, P5 fog density
float nave(vec3 p) {
    vec3 q = p; q.z = mod(q.z, 9.0) - 4.5;
    // columns
    vec3 c = q; c.x = abs(c.x) - 11.0;
    float col = sdCyl(c - vec3(0.0, 14.0, 0.0), 0.9, 14.0);
    // pointed arch between columns (two circles intersected, extruded thin)
    vec2 a = vec2(abs(q.x), q.y - 20.0);
    float arch = max(length(a - vec2(-6.0, 0.0)) - 17.0, -q.y + 18.0);
    float archRing = max(abs(arch + 0.6) - 0.6, abs(q.z) - 0.5);
    archRing = max(archRing, abs(q.x) - 11.0);
    // side walls with tall windows
    float wall = 16.0 - abs(p.x);
    float win = max(abs(q.z) - 1.4, abs(p.y - 18.0) - 9.0);
    wall = max(-wall, -win);
    wall = max(abs(p.x) - 17.0, 16.0 - abs(p.x)); wall = max(wall, -win);
    return min(min(col, archRing), min(wall, p.y));
}
vec3 nrm(vec3 p) { vec2 e = vec2(0.01, 0.0); return normalize(vec3(nave(p + e.xyy) - nave(p - e.xyy), nave(p + e.yxy) - nave(p - e.yxy), nave(p + e.yyx) - nave(p - e.yyx))); }
vec3 rr(vec3 ro, vec3 rd, vec3 e, vec3 b) {
    vec3 w = ro - e; float a = dot(rd, rd), bb = dot(rd, b), c = dot(b, b), d = dot(rd, w), ee = dot(b, w);
    float den = max(a * c - bb * bb, 1e-5); float t = max((bb * ee - c * d) / den, 0.0), s = max((a * ee - bb * d) / den, 0.0);
    return vec3(length(ro + rd * t - e - b * s), t, s);
}
vec3 render(vec2 frag) {
    float z = uLocal * uP4;
    vec3 ro = vec3(0.0, 4.0 + sin(uLocal * 0.1) * 0.5, z);
    vec3 ta = ro + vec3(sin(uLocal * 0.04) * 2.0, 3.0, 20.0);
    vec3 rd = camRay(frag, ro, ta, 0.0, 1.3);
    float t = 0.05; bool hit = false;
    for (int i = 0; i < 140; i++) { float d = nave(ro + rd * t); if (d < 0.002 * t) { hit = true; break; } t += d * 0.9; if (t > 220.0) break; }
    float tm = hit ? t : 220.0;
    vec3 lc = mix(vec3(0.3, 1.0, 0.45), vec3(1.0, 0.7, 0.35), uP2);
    lc = mix(lc, vec3(0.85, 0.9, 1.0), 0.35 * uP3);
    vec3 col = vec3(0.0);
    vec3 E = vec3(0.0, 6.0, ro.z + 70.0);               // the altar: where the lasers come from
    float amt = uP0 * (0.35 + 1.3 * max(uRave, uStab) + 0.6 * uKick * uEnergy);
    float strobe = 1.0 - uP3 * (1.0 - step(0.5, fract(uBeat * 2.0)));
    vec3 lit = vec3(0.0);
    for (int k = 0; k < 24; k++) {
        float fk = float(k);
        vec3 b;
        float sweep = uTime * (0.4 + 0.3 * sin(fk)) * (1.0 - 0.6 * uP2) + uBar * 0.5;
        if (uP1 < 0.5) {   // fans from the altar sweeping toward us
            float ang = (fk / 23.0 - 0.5) * 1.6 + sin(sweep) * 0.35;
            float el = 0.12 * sin(sweep * 0.7 + fk * 0.3) + 0.05;
            b = normalize(vec3(sin(ang), el, -cos(ang)));
        } else {           // tunnel: beams on a cone around the camera's path
            float ang = fk / 24.0 * TAU + uTime * 0.6;
            b = normalize(vec3(cos(ang) * 0.11, sin(ang) * 0.11 + 0.02, -1.0));
        }
        vec3 r = rr(ro, rd, E, b);
        if (r.y > tm) continue;
        float g = exp(-r.x * 14.0) + exp(-r.x * 1.4) * 0.05;
        col += lc * g * amt * 0.5 * strobe * (0.7 + 0.3 * hash11(fk));
    }
    if (hit) {
        vec3 p = ro + rd * t; vec3 n = nrm(p);
        // stone, lit only by laser haze and the altar glow
        vec3 l = E - p; float dl = length(l);
        vec3 c = vec3(0.12, 0.11, 0.1) * lc * amt * 6.0 * sat(dot(n, l / dl)) / (1.0 + dl * dl * 0.002) * 0.05;
        c += vec3(0.004, 0.0045, 0.006) + lc * amt * 0.006 * (0.5 + 0.5 * n.y);
        // windows: faint moonlight beyond
        col += mix(c, vec3(0.0), 1.0 - exp(-t * uP5));
    }
    // fog lit by the altar and the beams
    col += lc * amt * pointGlow(ro, rd, E, tm) * 0.08;
    col += vec3(1.0, 0.92, 0.8) * (0.2 + 2.0 * uCallOnly) * pointGlow(ro, rd, E + vec3(0.0, 2.0, 0.0), tm) * 0.25;
    return col;
}
