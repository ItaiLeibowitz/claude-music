// ORBIT (Anthem). The planet from above its atmosphere. The sun rises over the limb, light runs across the clouds,
// the night side's cities blink with the call.
// P0 sun angle relative to the limb (-1 behind .. 1 high), P1 camera distance (planet radii), P2 orbit angle, P3 look
// toward the limb (0) or down (1), P4 city lights, P5 exposure of the sun
#define R 1.0
#define RA 1.028
vec2 sph(vec3 ro, vec3 rd, float r) { float b = dot(ro, rd), c = dot(ro, ro) - r * r, h = b * b - c; if (h < 0.0) return vec2(-1.0); h = sqrt(h); return vec2(-b - h, -b + h); }
vec3 render(vec2 frag) {
    float a = uP2 + uLocal * 0.004;
    vec3 ro = vec3(0.0, 0.0, -uP1); ro.yz *= rot(-0.25); ro.xz *= rot(a);
    vec3 up = normalize(ro);
    vec3 fwd = normalize(cross(up, vec3(0.0, 0.0, 1.0)) + vec3(0.0001));
    fwd = normalize(cross(vec3(0.3, 1.0, 0.0), up));
    float dip = acos(R / uP1);                                   // angle of the limb below the horizontal
    vec3 f = normalize(fwd * cos(dip * mix(0.62, 1.6, uP3)) - up * sin(dip * mix(0.62, 1.6, uP3)));
    vec3 rgt = normalize(cross(f, up)); vec3 u = cross(rgt, f);
    vec2 uv = (2.0 * frag - uRes) / uRes.y;
    vec3 rd = normalize(uv.x * rgt + uv.y * u + 1.4 * f);
    // the sun sits just beyond the limb ahead and rises as P0 grows
    float del = 0.05 + 0.35 * uP0 + 0.75 * smoothstep(0.3, 1.0, uP0);   // past ~0.6 the day reaches the ground below us
    vec3 sun = normalize(fwd * cos(dip - del) - up * sin(dip - del) + rgt * 0.12);
    { float sa = uP6 * PI * 0.85; vec3 s2 = sun; sun = normalize(s2 * cos(sa) + cross(up, s2) * sin(sa) + up * dot(up, s2) * (1.0 - cos(sa))); }
    vec3 col = tokenStars(rd, pow(uCtx, 0.42) * 1.04, uForget, 0.55, 1.4) * (1.0 - sat(uP0 + 0.3));
    vec2 hp = sph(ro, rd, R), ha = sph(ro, rd, RA);
    float sunVis = 1.0;
    if (hp.x > 0.0) {
        vec3 p = ro + rd * hp.x; vec3 n = normalize(p);
        vec3 q = n; q.xz *= rot(uTime * 0.003);
        float lf = fbm3(q * 2.2, 6);
        float land = smoothstep(0.56, 0.585, lf);
        vec3 w = q * 4.5 + vec3(fbm3(q * 2.0 + uTime * 0.002, 4) * 1.6);
        float cf = fbm3(w, 6) + 0.12 * (fbm3(q * 38.0, 3) - 0.5);
        float cl = smoothstep(0.5, 0.68, cf);
        vec3 ocean = mix(vec3(0.004, 0.018, 0.05), vec3(0.01, 0.05, 0.09), smoothstep(0.5, 0.56, lf));   // shallows near coasts
        vec3 alb = mix(ocean, mix(vec3(0.05, 0.08, 0.03), vec3(0.26, 0.21, 0.13), smoothstep(0.35, 0.7, fbm3(q * 9.0, 4))), land);
        alb = mix(alb, vec3(0.85), cl);
        float ndl = dot(n, sun);
        float day = smoothstep(-0.08, 0.15, ndl);
        col = alb * day * sat(ndl + 0.1) * 2.2;
        // ocean glint
        vec3 h = normalize(sun - rd); col += (1.0 - land) * (1.0 - cl) * pow(sat(dot(n, h)), 900.0) * 1.5 * day;
        // night: city lights on land, blinking with the call
        float night = 1.0 - smoothstep(-0.15, 0.05, ndl);
        vec2 cg = vec2(atan(q.z, q.x), asin(q.y)) * 420.0; vec2 cid = floor(cg);
        float city = step(0.86, hash12(cid)) * land * (1.0 - cl * 0.8) * exp(-length(fract(cg) - 0.5) * 9.0) * step(0.45, fbm3(q * 20.0, 3));
        col += vec3(1.0, 0.65, 0.3) * city * night * uP4 * (0.8 + 2.0 * uCallOnly * step(0.5, hash12(cid + 3.0)) + 0.8 * uAnthem);
        // the warm haze of the cities, and lightning moving through the night clouds with the kick
        col += vec3(1.0, 0.55, 0.25) * land * (1.0 - cl) * smoothstep(0.5, 0.75, fbm3(q * 14.0, 3)) * night * uP4 * 0.035;
        vec3 lid = floor(q * 7.0);
        float bolt = step(0.9, hash13(lid + vec3(uKickN * 0.37, 0.0, 0.0))) * exp(-length(fract(q * 7.0) - 0.5) * 6.0);
        col += vec3(0.55, 0.65, 1.0) * cl * bolt * uKick * uEnergy * night * 1.5;
        // atmosphere along the path
        float path = hp.x - max(ha.x, 0.0);
        vec3 sky = mix(vec3(0.2, 0.45, 1.0), vec3(1.0, 0.45, 0.15), 1.0 - smoothstep(-0.05, 0.35, ndl));
        col = mix(col, sky * smoothstep(-0.2, 0.3, ndl) * 1.2, sat(path * 5.0) * 0.55);
        sunVis = 0.0;
    } else if (ha.x > 0.0 || ha.y > 0.0) {
        // the limb glow: closest approach height decides brightness, sun angle decides colour
        float b = -dot(ro, rd); vec3 pc = ro + rd * b; float hgt = (length(pc) - R) / (RA - R);
        vec3 nc = normalize(pc); float ndl = dot(nc, sun);
        float dens = exp(-max(hgt, 0.0) * 3.5) * (1.0 - smoothstep(0.9, 1.0, hgt));
        vec3 sky = mix(vec3(0.15, 0.4, 1.0), vec3(1.0, 0.4, 0.1), 1.0 - smoothstep(-0.1, 0.4, ndl));
        float fwdS = pow(sat(dot(rd, sun)), 8.0);
        col += sky * dens * (smoothstep(-0.25, 0.25, ndl) * 1.6 + fwdS * 4.0);
    }
    // the sun and its glare
    float mu = dot(rd, sun);
    col += vec3(1.0, 0.9, 0.75) * sunVis * (smoothstep(0.99985, 0.9999, mu) * 60.0 + pow(sat(mu), 2000.0) * 8.0) * uP5;
    col += vec3(1.0, 0.75, 0.45) * (pow(sat(mu), 40.0) * 0.6 + pow(sat(mu), 6.0) * 0.12) * uP5 * (0.4 + 0.6 * sunVis);
    vec3 sx = normalize(cross(sun, up)), sy = cross(sx, sun);
    float ang = atan(dot(rd, sy), dot(rd, sx));
    col += vec3(1.0, 0.85, 0.6) * pow(abs(cos(ang * 3.0)), 300.0) * pow(sat(mu), 60.0) * 0.8 * uP5 * sunVis;
    return col;
}
