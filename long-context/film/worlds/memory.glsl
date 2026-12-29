// MEMORY (Callback). A black mirror floor and a long avenue of floating slabs. Each slab holds a picture of an earlier
// world, drawn in light: the black sea with its light, the moon over the dunes, the red laser fans, the tunnel rings,
// the stepwell's lamps, the fold. A slab wakes when its theme comes back in the music.
// P0 forward speed, P1 slab glow, P2 camera height, P3 mirror sharpness
float slabD(vec3 p, out float id, out vec2 uv, out float face) {
    float side = p.x < 0.0 ? -1.0 : 1.0;
    vec3 q = p; q.x = abs(q.x) - 9.0;
    float k = floor(q.z / 14.0); q.z = mod(q.z, 14.0) - 7.0;
    id = mod(k * 2.0 + (side + 1.0) * 0.5, 6.0);
    float bob = sin(uTime * 0.5 + k * 1.7 + side) * 0.4;
    q.y -= 5.0 + bob;
    q.xz *= rot(side * 0.35);
    uv = vec2(q.z / 3.0, q.y / 4.5);
    face = q.x;
    return sdBox(q, vec3(0.25, 4.5, 3.0)) - 0.03;
}
float map(vec3 p) { float id, f; vec2 uv; return min(slabD(p, id, uv, f), p.y); }
vec3 picture(float id, vec2 uv) {     // uv in [-1,1]
    vec3 c = vec3(0.0);
    if (id < 0.5) {                       // the black sea and the light
        float hz = -0.1; float l = exp(-length((uv - vec2(0.0, hz + 0.05)) * vec2(1.0, 1.0)) * 18.0);
        c = vec3(1.0, 0.75, 0.45) * (l * 2.0 + exp(-abs(uv.x) * 30.0) * step(uv.y, hz) * (0.4 + 0.4 * sin(uv.y * 80.0)) * 0.6);
        c += vec3(0.3, 0.4, 0.6) * exp(-abs(uv.y - hz) * 60.0) * 0.3;
        c *= 0.6 + 1.6 * uCallOnly;
    } else if (id < 1.5) {                // the moon over the dunes
        float dune = uv.y + 0.4 - 0.15 * sin(uv.x * 4.0 + 1.0) - 0.08 * sin(uv.x * 9.0);
        c = vec3(1.0, 0.6, 0.35) * smoothstep(0.32, 0.3, length(uv - vec2(0.25, 0.3))) * 1.5;
        c += vec3(0.9, 0.5, 0.25) * exp(-abs(dune) * 40.0) * 0.8;
        c *= step(-0.0, dune) * 0.3 + 0.7;
        c *= 0.5 + 2.0 * max(uDrum, uStab);
    } else if (id < 2.5) {                // the red laser fans
        vec2 o = vec2(0.0, 0.95); vec2 d = uv - o; float a = atan(d.x, -d.y);
        float fan = exp(-abs(fract(a * 6.0 + uAcidPit[0] * 0.05) - 0.5) * 60.0) * step(-0.8, a) * step(a, 0.8);
        c = vec3(1.0, 0.05, 0.02) * fan * 2.0 * (0.2 + 2.5 * uAcid);
    } else if (id < 3.5) {                // the tunnel rings
        vec2 a = abs(uv * vec2(1.5, 1.0)); float oct = max(max(a.x, a.y), (a.x + a.y) * 0.7071);
        c = vec3(0.75, 0.88, 1.0) * exp(-abs(fract(log(oct + 0.05) * 3.0 - uTime * 0.8) - 0.5) * 30.0) * 0.8 * (0.4 + 1.5 * uKick);
    } else if (id < 4.5) {                // the stepwell's lamps
        float r = length(uv * vec2(1.4, 1.0)); float a = atan(uv.y, uv.x);
        float ring = exp(-abs(fract(r * 6.0) - 0.5) * 20.0) * exp(-pow(fract(a * 8.0 * floor(r * 6.0 + 1.0) / TAU) - 0.5, 2.0) * 200.0);
        c = vec3(1.0, 0.55, 0.2) * ring * 1.5 * (0.5 + 1.5 * uPerc) + vec3(1.0, 0.85, 0.6) * exp(-r * 12.0) * 2.0;
    } else {                              // the fold
        vec2 q = uv * 2.0; for (int i = 0; i < 4; i++) { q = abs(q) - 0.6; q *= rot(0.7 + uTime * 0.05); }
        c = (0.5 + 0.5 * cos(TAU * (length(q) * 0.5 + vec3(0.55, 0.15, 0.85)))) * exp(-abs(q.y) * 8.0) * 0.8 * (0.4 + 1.5 * uPsy);
    }
    return c;
}
vec3 scene(vec3 ro, vec3 rd, out float tHit, bool refl) {
    float t = 0.05; float id, face; vec2 uv; bool hit = false, floorHit = false;
    for (int i = 0; i < 120; i++) {
        vec3 p = ro + rd * t; float ds = slabD(p, id, uv, face); float d = ds;
        if (!refl && p.y < d) { d = p.y; }
        if (d < 0.002 * t) { hit = true; floorHit = !refl && p.y < ds; break; }
        t += d; if (t > 250.0) break;
    }
    tHit = hit ? t : 250.0;
    vec3 col = vec3(0.0);
    if (hit) {
        vec3 p = ro + rd * t;
        if (floorHit) return vec3(-1.0);                   // the floor: handled by the caller
        // slab: dark glass, the picture glows on its inner face, edges catch light
        float edge = smoothstep(0.85, 1.0, max(abs(uv.x), abs(uv.y)));
        col = picture(id, uv) * uP1 * 3.0 * (0.6 + 0.4 * uMusicS) + vec3(0.6, 0.7, 0.9) * edge * 0.12;
        col += vec3(0.008, 0.009, 0.012);
    }
    float fog = 1.0 - exp(-tHit * 0.018);
    return mix(col, vec3(0.006, 0.007, 0.01), fog);
}
vec3 render(vec2 frag) {
    float z = uLocal * uP0;
    vec3 ro = vec3(sin(uLocal * 0.05) * 1.5, uP2, z);
    vec3 ta = ro + vec3(sin(uLocal * 0.04) * 3.0, 1.0, 20.0);
    vec3 rd = camRay(frag, ro, ta, 0.0, 1.5);
    float t1; vec3 col = scene(ro, rd, t1, false);
    vec3 L = ro + vec3(0.0, 6.0, 160.0);
    float callL = 0.25 + 1.8 * uCallOnly;
    if (col.x < 0.0) {
        // black mirror floor
        vec3 p = ro + rd * t1;
        vec3 n = normalize(vec3((noise2(p.xz * 0.5) - 0.5) * (1.0 - uP3) * 0.08, 1.0, (noise2(p.xz * 0.5 + 9.0) - 0.5) * (1.0 - uP3) * 0.08));
        vec3 r = reflect(rd, n); float t2;
        vec3 rc = scene(p + n * 0.01, r, t2, true);
        float fr = 0.04 + 0.96 * pow(1.0 - sat(dot(n, -rd)), 5.0);
        // the light at the end of the avenue, mirrored: a long streak on the black floor
        vec3 rl = vec3(1.0, 0.85, 0.65) * callL * pointGlow(p, r, L, t2) * 0.05;
        col = (rc + rl) * mix(0.16, 1.0, fr);
        col = mix(col, vec3(0.006, 0.007, 0.01), 1.0 - exp(-t1 * 0.018));
    }
    // the call: a light at the end of the avenue
    col += vec3(1.0, 0.85, 0.65) * callL * pointGlow(ro, rd, L, t1) * 0.06;
    return col;
}
