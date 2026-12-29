// ---- shared by every world. The renderer prepends the version line and one `uniform float` per control signal.
uniform vec2 uRes;
uniform float uLocal;        // seconds since this world's scene began
uniform float uSceneLen;     // the scene's length in seconds
uniform float uP0, uP1, uP2, uP3, uP4, uP5, uP6, uP7;   // world variant parameters (keyframed per scene)
uniform float uKickT[4];     // seconds since the last 4 kicks (newest first), large if none
uniform float uCallT[8];     // seconds since the last 8 call/answer notes
uniform float uCallPit[8];   // their pitches
uniform float uAnsT[8];      // seconds since the last 8 answer notes (response / answer themes)
uniform float uAcidT[4];     // seconds since the last 4 acid notes
uniform float uAcidPit[4];
uniform sampler2D uPrev;     // previous frame of this world (HDR), for feedback worlds
out vec4 fragColor;

#define PI 3.14159265359
#define TAU 6.28318530718
#define sat(x) clamp(x, 0.0, 1.0)
#define noise2 lc_noise2   // macOS GL has built-in vec2 noise2/vec3 noise3; avoid the clash
#define noise3 lc_noise3

float hash11(float p) { p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
vec2 hash22(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.xx + p3.yz) * p3.zy); }
vec3 hash33(vec3 p3) { p3 = fract(p3 * vec3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yxz + 33.33); return fract((p3.xxy + p3.yxx) * p3.zyx); }
float hash13(vec3 p3) { p3 = fract(p3 * 0.1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }

float noise2(vec2 p) {
    vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), u.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), u.x), u.y);
}
float noise3(vec3 p) {
    vec3 i = floor(p), f = fract(p); vec3 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash13(i), hash13(i + vec3(1, 0, 0)), u.x), mix(hash13(i + vec3(0, 1, 0)), hash13(i + vec3(1, 1, 0)), u.x), u.y),
               mix(mix(hash13(i + vec3(0, 0, 1)), hash13(i + vec3(1, 0, 1)), u.x), mix(hash13(i + vec3(0, 1, 1)), hash13(i + vec3(1, 1, 1)), u.x), u.y), u.z);
}
float fbm2(vec2 p, int oct) { float a = 0.5, s = 0.0; for (int i = 0; i < oct; i++) { s += a * noise2(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; } return s; }
float fbm3(vec3 p, int oct) { float a = 0.5, s = 0.0; for (int i = 0; i < oct; i++) { s += a * noise3(p); p = p * 2.03 + vec3(1.7, 9.2, 3.1); a *= 0.5; } return s; }

mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float smin(float a, float b, float k) { float h = sat(0.5 + 0.5 * (b - a) / k); return mix(b, a, h) - k * h * (1.0 - h); }
float smax(float a, float b, float k) { return -smin(-a, -b, k); }
float sdBox(vec3 p, vec3 b) { vec3 q = abs(p) - b; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }
float sdBox2(vec2 p, vec2 b) { vec2 q = abs(p) - b; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0); }
float sdCapsule(vec3 p, vec3 a, vec3 b, float r) { vec3 pa = p - a, ba = b - a; float h = sat(dot(pa, ba) / dot(ba, ba)); return length(pa - ba * h) - r; }
float sdTorus(vec3 p, vec2 t) { vec2 q = vec2(length(p.xz) - t.x, p.y); return length(q) - t.y; }
float sdCyl(vec3 p, float r, float h) { vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h); return min(max(d.x, d.y), 0.0) + length(max(d, 0.0)); }

// camera: returns ray direction for pixel, given position, target, roll, focal length
vec3 camRay(vec2 frag, vec3 ro, vec3 ta, float roll, float fl) {
    vec2 uv = (2.0 * frag - uRes) / uRes.y;
    vec3 f = normalize(ta - ro); vec3 up = vec3(sin(roll), cos(roll), 0.0);
    vec3 r = normalize(cross(f, up)); vec3 u = cross(r, f);
    return normalize(uv.x * r + uv.y * u + fl * f);
}

// in-scattered light from a point light seen through homogeneous fog along a ray (closed form of the airlight integral)
float pointGlow(vec3 ro, vec3 rd, vec3 lp, float tmax) {
    vec3 q = ro - lp; float b = dot(rd, q); float c = dot(q, q);
    float h = sqrt(max(c - b * b, 1e-6));
    return (atan((tmax + b) / h) - atan(b / h)) / h;
}

// stars as tokens: a sky of cells, each star has a rank in [0,1]; it is lit while forget < rank < ctx
vec3 tokenStars(vec3 rd, float ctx, float forget, float density, float bright) {
    vec3 col = vec3(0.0);
    float el = asin(clamp(rd.y, -1.0, 1.0)), az = atan(rd.z, rd.x);
    for (int layer = 0; layer < 2; layer++) {
        float sc = layer == 0 ? 90.0 : 190.0;
        vec2 g = vec2(az / PI * sc, el / PI * sc * 2.0);
        // squash cells near the zenith so stars keep their size
        vec2 id = floor(g); vec2 f = fract(g);
        vec2 o = hash22(id + float(layer) * 17.0);
        float rank = hash12(id * 1.37 + float(layer) * 3.1);
        float present = smoothstep(rank - 0.004, rank, ctx) * (1.0 - smoothstep(rank - 0.004, rank, forget));
        if (hash12(id + 91.7) > density) present = 0.0;
        float born = exp(-max(ctx - rank, 0.0) * 900.0);           // a new token flashes as it is written
        float d = length(f - 0.15 - 0.7 * o);
        float s = exp(-d * d * (layer == 0 ? 1400.0 : 2600.0)) * (layer == 0 ? 1.0 : 0.4);
        float tw = 0.75 + 0.25 * sin(uTime * (2.0 + 5.0 * o.x) + o.y * 40.0);
        vec3 tint = mix(vec3(0.85, 0.92, 1.1), vec3(1.1, 1.0, 0.88), hash12(id + 3.3));
        col += present * s * tint * bright * tw * (1.0 + 6.0 * born);
    }
    return col;
}
