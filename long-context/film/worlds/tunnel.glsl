// OVERDRIVE. Flight through an endless tunnel of white light. Rings of light flash as each kick passes, strips race
// along the walls, the tunnel banks into turns. Later the walls open into ribs and the void outside shows through.
// P0 speed (m/s), P1 openness of the walls (0 closed .. 1 ribs only), P2 strobe amount, P3 bend amount, P4 ring spacing (m),
// P5 colour (0 icy white .. 1 warm), P6 hard left turn amount
vec2 path(float z) { return vec2(sin(z * 0.011) * 22.0 * uP3 + sin(z * 0.023) * 9.0 * uP3 - uP6 * pow(max(z - 0.0, 0.0) * 0.0, 2.0), cos(z * 0.009) * 9.0 * uP3); }
float ZC;
float tunnelD(vec3 p, out float part) {
    vec2 q = p.xy - path(p.z);
    // octagon cross-section
    vec2 a = abs(q); float oct = max(max(a.x, a.y), (a.x + a.y) * 0.7071) - 6.0;
    float wall = -oct;
    float rz = mod(p.z, uP4) - uP4 * 0.5;
    float gapHalf = uP1 * (uP4 * 0.5 - 0.45);
    float d = max(abs(oct + 0.15) - 0.15, gapHalf - abs(rz));
    part = abs(rz) < 0.4 ? 1.0 : 0.0;
    return d;
}
vec3 render(vec2 frag) {
    ZC = uLocal * uP0 + 0.5 * uP0 * uLocal * uEnergy * 0.0;
    float z = ZC;
    vec3 ro = vec3(path(z), z); ro.y -= 1.5;
    vec3 ta = vec3(path(z + 18.0), z + 18.0); ta.y -= 1.2;
    float bank = (path(z + 30.0).x - path(z).x) * 0.02;
    vec3 rd = camRay(frag, ro, ta, bank + sin(uTime * 0.6) * 0.02, 1.15 + 0.25 * (1.0 - uEnergy));
    vec3 ice = mix(vec3(0.75, 0.88, 1.0), vec3(1.0, 0.75, 0.5), uP5);
    float t = 0.05, part = 0.0; bool hit = false;
    for (int i = 0; i < 120; i++) {
        vec3 p = ro + rd * t; float d = tunnelD(p, part);
        if (d < 0.002 * t) { hit = true; break; }
        t += d * 0.8; if (t > 400.0) break;
    }
    vec3 col = vec3(0.0);
    // glow accumulated from rings and strips without hitting them (fog-like scattering), analytic per ring plane
    float spacing = uP4;
    float k0 = floor(ro.z / spacing);
    for (int k = 1; k < 26; k++) {
        float zk = (k0 + float(k)) * spacing;
        float tt = (zk - ro.z) / rd.z; if (tt < 0.0 || (hit && tt > t + 0.5)) continue;
        vec3 p = ro + rd * tt; vec2 q = p.xy - path(zk);
        vec2 a = abs(q); float oct = max(max(a.x, a.y), (a.x + a.y) * 0.7071) - 5.6;
        // ring flash: the ring index counts kicks; ring flashes when the kick that "belongs" to it lands
        float ringKick = exp(-uKickT[0] * 5.0) * step(0.5, fract((k0 + float(k)) * 0.5)) + exp(-uKickT[1] * 5.0) * (1.0 - step(0.5, fract((k0 + float(k)) * 0.5)));
        float br = 0.25 + 2.5 * ringKick * uEnergy;
        col += ice * br * (exp(-abs(oct) * 9.0) * 1.1 + exp(-abs(oct) * 1.5) * 0.006) * exp(-tt * 0.012);
    }
    if (hit) {
        vec3 p = ro + rd * t;
        vec2 q = p.xy - path(p.z);
        float ang = atan(q.y, q.x);
        // strips: 8 longitudinal light lines, racing segments along them
        float s8 = abs(fract(ang / TAU * 8.0 + 0.5) - 0.5);
        float strip = exp(-s8 * 120.0);
        float race = smoothstep(0.7, 1.0, fract(p.z * 0.02 - uTime * 1.6 * (1.0 + uEnergy) + floor(ang / TAU * 8.0) * 0.37));
        vec3 base = vec3(0.004, 0.0045, 0.006);
        col += base + ice * strip * (0.15 + 3.0 * race * uEnergy + 1.5 * uHat * uEnergy);
        // glossy wall: reflection of the rings ahead as streaks
        col += ice * 0.012 * pow(sat(dot(normalize(vec3(-q, 0.0)), -rd)), 2.0);
        col *= exp(-t * 0.006);
    } else {
        // outside: the void, with the token stars streaming past
        col += tokenStars(rd, pow(uCtx, 0.42) * 1.04, uForget, 0.55, 1.5) * uP1;
    }
    // speed streaks: particles stretched along the travel direction
    for (int l = 0; l < 3; l++) {
        float r = 2.0 + float(l) * 1.4;
        // intersect the cylinder of radius r around the path (approximate with the camera axis)
        vec2 dxy = rd.xy; float a = dot(dxy, dxy); if (a < 1e-5) continue;
        float tt = r / sqrt(a); if (hit && tt > t) continue;
        vec3 p = ro + rd * tt; float ang = atan(p.y - ro.y, p.x - ro.x);
        vec2 g = vec2(ang / TAU * 60.0, p.z * 0.05);
        vec2 id = floor(g); vec2 f = fract(g);
        float on = step(0.88, hash12(id + float(l) * 7.0));
        col += ice * on * exp(-abs(f.x - 0.5) * 40.0) * smoothstep(0.0, 0.6, f.y) * smoothstep(1.0, 0.6, f.y) * 0.25 * uEnergy;
    }
    // strobe and the call: the light at the end of the tunnel
    col += ice * uP2 * uKick * step(0.7, uEnergy) * 0.06;
    vec3 far = vec3(path(z + 300.0), z + 300.0);
    col += vec3(1.0, 0.85, 0.65) * (0.2 + 2.0 * uCallOnly) * pointGlow(ro, rd, far, hit ? t : 400.0) * 3.0;
    return col;
}
