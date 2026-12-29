// MACHINE (Hard Reset). A field of black pillars under a black sky, data written on their tops in white, a red scan line
// sweeping the field. The kick lifts rows of pillars; in the gabber the world tears: inverted frames, shake, strobe.
// P0 data amount, P1 red amount, P2 tear (gabber) amount, P3 camera height, P4 speed, P5 pillar lift
float pill(vec3 p, out vec2 cid) {
    vec2 c = floor(p.xz / 3.0); cid = c;
    vec3 q = p; q.xz = mod(p.xz, 3.0) - 1.5;
    float r = hash12(c);
    float row = exp(-uKickT[0] * 4.0) * step(0.5, fract((c.y + floor(uKickN)) * 0.25)) ;
    float H = 0.6 + r * r * 5.0 + uP5 * (row * 2.0 + uLow * 1.2 * r);
    return sdBox(q - vec3(0.0, H * 0.5, 0.0), vec3(1.25, H * 0.5, 1.25));
}
float map(vec3 p) { vec2 c; return min(pill(p, c), p.y); }
vec3 nrm(vec3 p) { vec2 e = vec2(0.005, 0.0); return normalize(vec3(map(p + e.xyy) - map(p - e.xyy), map(p + e.yxy) - map(p - e.yxy), map(p + e.yyx) - map(p - e.yyx))); }
vec3 render(vec2 frag) {
    float shake = uP2 * uKick * 0.15;
    vec2 fr = frag + vec2(hash11(floor(uTime * 30.0)) - 0.5, hash11(floor(uTime * 30.0) + 3.0) - 0.5) * shake * uRes.y;
    float z = uLocal * uP4;
    vec3 ro = vec3(sin(uLocal * 0.07) * 4.0, uP3, z);
    vec3 ta = ro + vec3(sin(uLocal * 0.05) * 6.0, -uP3 * 0.9, 20.0);
    vec3 rd = camRay(fr, ro, ta, sin(uLocal * 0.1) * 0.05 + shake, 1.3);
    float t = 0.05; bool hit = false;
    for (int i = 0; i < 200; i++) { float d = map(ro + rd * t); if (d < 0.001 * t) { hit = true; break; } t += min(d * 0.7, 1.2); if (t > 200.0) break; }
    vec3 col = vec3(0.0);
    vec3 red = vec3(1.0, 0.04, 0.03);
    float scanZ = ro.z + mod(uTime * 22.0, 140.0) - 20.0;
    if (hit) {
        vec3 p = ro + rd * t; vec3 n = nrm(p); vec2 cid; pill(p, cid);
        col = vec3(0.006) + vec3(0.03) * pow(1.0 - sat(dot(n, -rd)), 4.0);
        if (n.y > 0.9 && p.y > 0.1) {
            // the data: barcodes and bits on every top, re-written on each hat
            vec2 uv = fract(p.xz / 3.0);
            float rowsel = floor(uv.y * 6.0);
            float bars = step(0.5, hash13(vec3(floor(uv.x * 24.0), rowsel, cid.x * 7.0 + cid.y * 13.0 + floor(uTime * uBpm / 60.0 * 2.0))));
            float on = step(0.62, hash12(cid + floor(uTime * uBpm / 60.0)));
            float inside = step(0.1, uv.x) * step(uv.x, 0.9) * step(0.1, uv.y) * step(uv.y, 0.9);
            col += vec3(0.9) * bars * on * inside * uP0 * (0.3 + 0.9 * uHat + 0.5 * uKick);
        }
        if (abs(n.x) > 0.9 || abs(n.z) > 0.9) {
            // thin white edge lines on the walls
            col += vec3(0.6) * exp(-abs(fract(p.y * 2.0) - 0.5) * 60.0) * 0.08 * uP0;
        }
        // red scan line sweeping the field
        float sc = exp(-abs(p.z - scanZ) * 1.5);
        col += red * sc * uP1 * 1.5;
        col = mix(col, vec3(0.0), 1.0 - exp(-t * 0.02));
    }
    // scan plane glow in the air
    float tz = (scanZ - ro.z) / rd.z;
    if (tz > 0.0 && (!hit || tz < t)) col += red * uP1 * 0.15 * exp(-abs((ro + rd * tz).y - 0.0) * 0.08);
    // a white horizon line
    col += vec3(0.8) * exp(-abs(rd.y + 0.02) * 400.0) * 0.4 * (1.0 - float(hit));
    // the call: a red-white point far ahead
    vec3 L = ro + vec3(0.0, 8.0, 160.0);
    col += mix(vec3(1.0), red, 0.4) * (0.1 + 2.0 * uCallOnly) * pointGlow(ro, rd, L, hit ? t : 200.0) * 0.6;
    // the tear: inverted frames and strobes in the gabber
    float strobe = uP2 * step(0.7, uKick) * step(0.6, hash11(floor(uTime * 15.0)));
    col = mix(col, max(vec3(0.5) - col * 3.0, 0.0), strobe);
    col += vec3(0.9) * uP2 * pow(uKick, 3.0) * 0.12;
    return max(col, 0.0);
}
