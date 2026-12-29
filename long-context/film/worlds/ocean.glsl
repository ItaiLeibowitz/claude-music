// OCEAN. The black sea where the first token appears, and where everything ends.
// P0 time of day (-1 night .. 0 dawn .. 1 day), P1 the light (the call) strength, P2 the second light (the answer),
// P3 swell height, P4 camera height, P5 rings / bioluminescence, P6 camera orbit angle offset, P7 attention beam between lights
vec3 LA, LB;
float SW;
vec3 SUN; float DAY;

float seaBase(vec2 p, int it) {
    float t = uTime * 0.8;
    float h = 0.0, a = 1.0, f = 0.075, sum = 0.0, ang = 0.6;
    for (int i = 0; i < 10; i++) {
        if (i >= it) break;
        vec2 d = vec2(cos(ang), sin(ang));
        float x = dot(d, p) * f + t * sqrt(f) * 2.2 + float(i) * 1.37;
        float w = exp(sin(x) - 1.0);
        p -= d * w * cos(x) * a * (0.32 / f) * 0.06;
        h += w * a; sum += a;
        a *= 0.58; f *= 1.78; ang += 2.39996;
    }
    return h / sum;
}
float rings(vec2 p) {
    float r = 0.0;
    vec2 ca = p - LA.xz, cb = p - LB.xz;
    float da = length(ca), db = length(cb);
    for (int k = 0; k < 8; k++) {
        float age = uCallT[k];
        if (age < 14.0) { float rr = 14.0 * age; float dr = da - rr; float w = 1.2 + age * 0.6;
            r += exp(-dr * dr / (w * w)) * cos(dr * 1.7) * exp(-age * 0.3) * 0.35; }
        float ag2 = uAnsT[k];
        if (uP2 > 0.01 && ag2 < 14.0) { float rr = 14.0 * ag2; float dr = db - rr; float w = 1.2 + ag2 * 0.6;
            r += exp(-dr * dr / (w * w)) * cos(dr * 1.7) * exp(-ag2 * 0.3) * 0.35 * uP2; }
    }
    return r;
}
float ringGlow(vec2 p) {     // bright front of each ring, for the bioluminescence
    float g = 0.0;
    float da = length(p - LA.xz), db = length(p - LB.xz);
    for (int k = 0; k < 8; k++) {
        float age = uCallT[k];
        if (age < 14.0) { float dr = da - 14.0 * age; g += exp(-dr * dr / (0.6 + age)) * exp(-age * 0.45); }
        float ag2 = uAnsT[k];
        if (uP2 > 0.01 && ag2 < 14.0) { float dr = db - 14.0 * ag2; g += exp(-dr * dr / (0.6 + ag2)) * exp(-ag2 * 0.45) * uP2; }
    }
    return g;
}
float seaH(vec2 p, int it) { return seaBase(p, it) * SW + rings(p) * uP5; }

vec3 skyCol(vec3 rd, bool refl) {
    float y = max(rd.y, 0.0);
    // night
    vec3 night = mix(vec3(0.010, 0.014, 0.024), vec3(0.0012, 0.0016, 0.004), pow(y, 0.35));
    night += tokenStars(rd, pow(uCtx, 0.42) * 1.04, uForget, 0.55, refl ? 0.5 : 2.2) * smoothstep(0.0, 0.05, rd.y) * (1.0 - DAY) * (1.0 - DAY);
    // day / dawn: a warm low sun, blue overhead, a layer of high cloud catching the light
    float mu = dot(rd, SUN); float el = SUN.y;
    float lowSun = 1.0 - sat(el * 2.2);
    vec3 zen = mix(vec3(0.04, 0.06, 0.2), vec3(0.03, 0.12, 0.38), sat(el * 2.5 + 0.2));
    vec3 horCool = mix(vec3(0.42, 0.42, 0.68), vec3(0.55, 0.72, 0.95), sat(el * 2.2));
    vec3 horWarm = mix(vec3(1.0, 0.5, 0.25), vec3(0.8, 0.82, 0.92), sat(el * 2.2));
    vec3 hor = mix(horCool, horWarm, pow(sat(mu * 0.5 + 0.5), 2.5));
    vec3 day = mix(hor, zen, pow(y, 0.33));
    day += vec3(1.0, 0.55, 0.25) * pow(sat(mu), 5.0) * 0.8 * lowSun;
    day += vec3(1.0, 0.85, 0.6) * pow(sat(mu), 80.0) * 1.2;
    day *= 0.3 + 1.1 * sat(el + 0.15);
    if (rd.y > 0.005) {
        vec2 cp = rd.xz / rd.y * 1.6 + vec2(uTime * 0.004, uTime * 0.002);
        float cov = fbm2(cp * 0.9, 5);
        float cl = smoothstep(0.5, 0.7, cov) * smoothstep(0.0, 0.08, rd.y);
        float thick = smoothstep(0.5, 0.9, cov);
        vec3 lit = mix(vec3(1.0, 0.45, 0.25), vec3(1.0, 0.95, 0.9), sat(el * 3.0));
        vec3 under = mix(vec3(0.3, 0.14, 0.24), vec3(0.5, 0.56, 0.68), sat(el * 3.0));
        vec3 cc = mix(lit * 1.3, under, thick * 0.7) * (0.4 + 1.2 * sat(el + 0.25));
        cc += vec3(1.0, 0.8, 0.5) * pow(sat(mu), 12.0) * (1.0 - thick) * 2.0;           // silver lining toward the sun
        day = mix(day, cc, cl * 0.9);
    }
    return mix(night, day, DAY);
}

float traceSea(vec3 ro, vec3 rd, out vec3 p) {
    float t = 0.0;
    if (rd.y >= -0.0005) { p = ro + rd * 2000.0; return -1.0; }
    float tm = 0.0, tx = 3000.0;
    float hx = ro.y + tx * rd.y - seaH((ro + rd * tx).xz, 4);
    if (hx > 0.0) { p = ro + rd * tx; return tx; }
    float hm = ro.y - seaH(ro.xz, 4);
    for (int i = 0; i < 9; i++) {
        float tmid = mix(tm, tx, hm / (hm - hx));
        p = ro + rd * tmid;
        float hmid = p.y - seaH(p.xz, 4);
        if (hmid < 0.0) { tx = tmid; hx = hmid; } else { tm = tmid; hm = hmid; }
    }
    return mix(tm, tx, hm / (hm - hx));
}
vec3 seaNormal(vec3 p, float d) {
    float e = max(0.015, d * 0.0012);
    int it = d < 120.0 ? 10 : (d < 400.0 ? 8 : 6);
    float h = seaH(p.xz, it);
    return normalize(vec3(h - seaH(p.xz + vec2(e, 0.0), it), e, h - seaH(p.xz + vec2(0.0, e), it)));
}

vec3 lightCol(float k) { return mix(vec3(1.0, 0.72, 0.42), vec3(1.0, 0.92, 0.8), k); }
// THE CONTEXT ON THE WATER: after the first light, every few calls another small light is born on the sea, in a golden
// spiral around the first one. Each keeps a thread to the first light; on every call a pulse runs home along the threads.
// At the end of the film they are forgotten again, oldest first.
#define NL 48
vec4 lantern(int i) {                     // xyz position, w = rank (the context fraction at which it is born)
    float k = float(i) + 1.0;
    float a = k * 2.39996 + 0.7, r = 34.0 + 330.0 * sqrt(k / float(NL));
    float rank = 0.008 + 0.165 * pow(k / float(NL), 1.25);
    return vec4(LA.x + cos(a) * r, 0.9 + 0.5 * hash11(k * 3.7), LA.z + sin(a) * r, rank);
}
float lanternI(int i, float rank, out float birth) {
    float fk = (float(i) + 1.0) / float(NL);
    float on = step(rank, uCtx) * step(uForget * 1.03, fk - 0.5 / float(NL));
    birth = exp(-max(uCtx - rank, 0.0) * 900.0) * on;
    return on * (1.0 - DAY * 0.85);
}

vec3 render(vec2 frag) {
    SW = uP3; DAY = smoothstep(-0.32, 0.08, uP0);
    float sunEl = uP0 * 0.6;            // -0.6 .. 0.6 rad
    float orbit = uP6 + uTime * 0.0035;
    LA = vec3(0.0, 7.0, 0.0);
    LB = vec3(-230.0, 7.0, 160.0);
    vec3 ro = vec3(sin(orbit) * 140.0, uP4, -cos(orbit) * 140.0);
    ro.y += seaBase(ro.xz, 4) * SW * 0.6;
    vec3 ta = vec3(LA.x * 0.6, 1.5 + uP4 * 0.35, LA.z);
    SUN = normalize(vec3(LA.x - ro.x, 0.0, LA.z - ro.z)); SUN = normalize(vec3(SUN.x * cos(sunEl), sin(sunEl), SUN.z * cos(sunEl)));
    vec3 rd = camRay(frag, ro, ta, 0.02 * sin(uTime * 0.13), 1.9);

    float IA = uP1 * (0.25 + 0.75 * uCallOnly + 0.55 * uKick * uEnergy) * (1.0 - DAY);
    float IB = uP2 * (0.25 + 0.75 * uAnswer) * (1.0 - DAY);
    vec3 CA = lightCol(0.2) * 9000.0, CB = vec3(0.65, 0.85, 1.0) * 9000.0;

    vec3 p; float t = traceSea(ro, rd, p);
    vec3 col;
    float fogT = t < 0.0 ? 3000.0 : t;
    if (t < 0.0) {
        col = skyCol(rd, false);
        // sun disc
        float mu = dot(rd, SUN); col += DAY * vec3(1.0, 0.8, 0.55) * 60.0 * smoothstep(0.99985, 0.99993, mu);
    } else {
        vec3 n = seaNormal(p, t);
        vec3 v = -rd; vec3 r = reflect(rd, n); r.y = abs(r.y);
        float fr = 0.02 + 0.98 * pow(1.0 - max(dot(n, v), 0.0), 5.0);
        vec3 refl = skyCol(r, true);
        // reflections of the lights: GGX highlight + their fog glow seen in the mirror
        for (int L = 0; L < 2; L++) {
            vec3 lp = L == 0 ? LA : LB; float I = L == 0 ? IA : IB; vec3 lc = L == 0 ? CA : CB;
            if (I < 1e-3) continue;
            vec3 l = lp - p; float dl = length(l); l /= dl;
            vec3 hv = normalize(l + v); float nh = max(dot(n, hv), 0.0);
            float a2 = 0.0016; float dd = nh * nh * (a2 - 1.0) + 1.0; float D = a2 / (PI * dd * dd);
            float b2 = 0.04; float db = nh * nh * (b2 - 1.0) + 1.0; D += 0.35 * b2 / (PI * db * db);
            col += vec3(0.0);
            refl += lc * I * D * 0.25 / (dl * dl) * 9.0;
            refl += lc * I * 0.000012 * pointGlow(p, r, lp, 400.0);
        }
        for (int i = 0; i < NL; i++) {
            vec4 Lq = lantern(i); float bi; float I = lanternI(i, Lq.w, bi) * smoothstep(18.0, 50.0, length(Lq.xz - ro.xz));
            if (I < 1e-3) continue;
            vec3 l = Lq.xyz - p; float dl = max(length(l), 12.0); l = normalize(l);
            vec3 hv = normalize(l + v); float nh = max(dot(n, hv), 0.0);
            float a2 = 0.0025; float dd = nh * nh * (a2 - 1.0) + 1.0; float D = a2 / (PI * dd * dd);
            vec3 lc = mix(vec3(1.0, 0.75, 0.5), vec3(0.65, 0.85, 1.0), step(0.6, hash11(float(i) * 7.3)));
            refl += lc * 700.0 * I * (0.6 + 0.6 * uCallOnly + 3.0 * bi) * D * 0.25 / (dl * dl) * 9.0;
        }
        float sunSpec = pow(max(dot(r, SUN), 0.0), 1400.0) * 60.0 + pow(max(dot(r, SUN), 0.0), 90.0) * 1.2 + pow(max(dot(r, SUN), 0.0), 12.0) * 0.12;
        sunSpec *= 1.0 + 0.4 * uCallOnly;
        refl += DAY * vec3(1.0, 0.8, 0.55) * sunSpec;
        // body of the water: deep colour, light through the crests (sss), glowing ring fronts
        float hgt = p.y / max(SW, 0.01);
        vec3 deep = mix(vec3(0.0005, 0.002, 0.003), vec3(0.004, 0.035, 0.06), DAY);
        vec3 body = deep;
        vec3 la = normalize(LA - p);
        float sss = pow(sat(dot(v, -la) * 0.5 + 0.5), 3.0) * sat(hgt) * 0.6;
        body += vec3(0.1, 0.45, 0.4) * sss * IA * 0.06 / (1.0 + length(LA - p) * 0.02);
        body += DAY * vec3(0.05, 0.25, 0.25) * pow(sat(dot(v, -SUN) * 0.5 + 0.5), 4.0) * sat(hgt) * 0.4;
        col = mix(body, refl, fr);
        float g = ringGlow(p.xz) * uP5;
        col += vec3(0.25, 0.75, 1.0) * g * (0.6 + 0.4 * sat(hgt)) * 0.9 * (1.0 - DAY * 0.8);
        // foam on high crests in daylight
        col += DAY * vec3(0.8) * smoothstep(0.75, 1.0, hgt) * 0.15;
    }
    // atmosphere: horizon mist, lit by the lights
    float fogAmt = 1.0 - exp(-fogT * mix(0.0016, 0.00035, DAY));
    vec3 fogc = mix(vec3(0.012, 0.016, 0.026), skyCol(normalize(vec3(rd.x, 0.02, rd.z)), false), 0.35 + 0.65 * DAY);
    col = mix(col, fogc, fogAmt * (t < 0.0 ? 0.0 : 1.0));
    float mist = exp(-abs(rd.y) * 60.0) * (1.0 - DAY) * 0.02; col += vec3(0.6, 0.7, 0.9) * mist;
    // the light warms the low mist along the horizon, widely
    { vec3 ld = normalize(LA - ro); float az = dot(normalize(rd.xz), normalize(ld.xz));
      float band = exp(-abs(rd.y - 0.01) * 38.0) * pow(sat(az), 24.0);
      col += lightCol(0.1) * IA * band * 0.35; }
    col += CA * IA * 0.000012 * pointGlow(ro, rd, LA, fogT);
    col += CB * IB * 0.000012 * pointGlow(ro, rd, LB, fogT);
    // the light's core and a horizontal anamorphic streak
    for (int L = 0; L < 2; L++) {
        vec3 lp = L == 0 ? LA : LB; float I = L == 0 ? IA : IB; vec3 lc = L == 0 ? CA : CB;
        if (I < 1e-3) continue;
        vec3 ld = normalize(lp - ro); float dl = length(lp - ro);
        if (t > 0.0 && t < dl) continue;
        vec3 f = normalize(ta - ro); vec3 rgt = normalize(cross(f, vec3(0, 1, 0))); vec3 up = cross(rgt, f);
        float dx = dot(rd - ld, rgt), dy = dot(rd - ld, up);
        float r2 = dx * dx + dy * dy;
        col += lc * I * 0.00004 * exp(-abs(dy) * 1400.0) * exp(-abs(dx) * 9.0);                  // anamorphic streak
        col += lc * I * 0.004 * exp(-r2 * 1.5e6);                                                 // core
        col += lc * I * 0.00012 * exp(-r2 * 2.0e4);                                               // inner halo
        float ang = atan(dy, dx); float sp = pow(abs(cos(ang * 3.0)), 60.0);                       // six-point diffraction star
        col += lc * I * 0.00004 * sp * exp(-sqrt(r2) * 60.0);
    }
    // attention: a thread of light between the two lights on every call and answer
    if (uP7 > 0.01) {
        float on = max(uCallOnly, uAnswer) * uP7;
        // distance from the view ray to the segment LA-LB
        vec3 ba = LB - LA; vec3 w0 = ro - LA;
        float a = dot(rd, rd), b = dot(rd, ba), c = dot(ba, ba), d = dot(rd, w0), e = dot(ba, w0);
        float den = a * c - b * b; float sN = (b * e - c * d) / den, tN = sat((a * e - b * d) / den);
        vec3 pc = ro + rd * max(sN, 0.0); vec3 qc = LA + ba * tN; float dd = length(pc - qc);
        if (t < 0.0 || sN < t) col += vec3(1.0, 0.85, 0.6) * on * 0.6 * exp(-dd * 2.5) / (1.0 + sN * 0.004);
    }
    // the small lights themselves, and their threads to the first light
    {
        vec3 f = normalize(ta - ro); vec3 rgt = normalize(cross(f, vec3(0, 1, 0))); vec3 up = cross(rgt, f);
        float thr = 0.0;   // threads tried and dropped: edge-on from the low camera they read as glitches
        float ph = 1.0 - sat(uCallT[0] * 0.7);                       // a pulse runs home after each call
        for (int i = 0; i < NL; i++) {
            vec4 Lq = lantern(i); float bi; float I = lanternI(i, Lq.w, bi) * smoothstep(18.0, 50.0, length(Lq.xz - ro.xz));
            if (I < 1e-3) continue;
            vec3 lc = mix(vec3(1.0, 0.75, 0.5), vec3(0.65, 0.85, 1.0), step(0.6, hash11(float(i) * 7.3)));
            vec3 ld = Lq.xyz - ro; float dl = length(ld); ld /= dl;
            float Ii = I * (0.7 + 0.8 * uCallOnly + 4.0 * bi) * 60.0 / max(dl, 40.0);
            if (t < 0.0 || t > dl) {
                float dx = dot(rd - ld, rgt), dy = dot(rd - ld, up); float r2 = dx * dx + dy * dy;
                col += lc * Ii * (0.05 * exp(-r2 * 1.2e6) + 0.002 * exp(-r2 * 3.0e4) + 0.00025 * exp(-abs(dy) * 2500.0) * exp(-abs(dx) * 40.0));
            }
            if (thr > 0.001) {
                vec3 A = Lq.xyz - vec3(0.0, 0.6, 0.0), ba = LA - vec3(0.0, 6.4, 0.0) - A + vec3(0.0, 0.0, 0.0); ba.y = 0.0;
                vec3 w0 = ro - A;
                float a = 1.0, b = dot(rd, ba), c = dot(ba, ba), d = dot(rd, w0), e = dot(ba, w0);
                float den = max(a * c - b * b, 1e-4); float sN = (b * e - c * d) / den, tN = sat((a * e - b * d) / den);
                vec3 pc = ro + rd * max(sN, 0.0); vec3 qc = A + ba * tN; float dd = length(pc - qc);
                float wdt = 0.06 + max(sN, 0.0) * 0.0012;                    // never thinner than about a pixel
                float line = exp(-dd / wdt) * 0.06 / wdt;
                float pulse = exp(-pow((tN - ph) * 9.0, 2.0)) * (1.0 - ph);
                if ((t < 0.0 || sN < t) && sN > 0.0) col += lc * line * thr * I * (0.04 + 0.8 * pulse) * 0.7 / (1.0 + sN * 0.01);
            }
        }
    }
    return col;
}
