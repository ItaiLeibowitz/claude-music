# LONG CONTEXT, the film. Renders the 90-minute picture from GLSL worlds driven by the set's own notes.
# usage:
#   python render.py still 120.5,300,...  [--w 960 --h 540]          PNG stills to out/stills/
#   python render.py video T0 T1 out.mp4  [--w 1920 --h 1080 --enc x264|vt]   video segment (no audio)
#   python render.py bench T0 [--n 30]                                timing
import os, sys, json, math, time, subprocess, platform, numpy as np, moderngl
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import story
FPS = 30
U = dict(np.load(f'{HERE}/out/u.npz'))
ON = dict(np.load(f'{HERE}/out/onsets.npz'))
NF = len(U['uTime'])
SCALAR = sorted(k for k in U if not k.startswith('on_'))

def arg(name, default):
    if name in sys.argv:
        v = sys.argv[sys.argv.index(name) + 1]; return type(default)(v)
    return default
W, H = arg('--w', 1920), arg('--h', 1080)
RS = arg('--rs', 1.0)                           # render scale of the worlds (post runs at output size)
RW, RH = int(W * RS), int(H * RS)
WEB = False

def make_ctx():
    if platform.system() == 'Linux':
        return moderngl.create_standalone_context(backend='egl', require=330)
    return moderngl.create_standalone_context(require=330)
ctx = make_ctx()
VERSION = '#version 330 core\n'
COMMON = open(f'{HERE}/glsl/common.glsl').read()
DECL = ''.join(f'uniform float {k};\n' for k in SCALAR)
POST = {}
for blk in open(f'{HERE}/glsl/post.glsl').read().split('//== ')[1:]:
    name, src = blk.split('\n', 1); POST[name.strip()] = src
VERT = VERSION + POST['vert']
def prog(frag): return ctx.program(vertex_shader=VERT, fragment_shader=VERSION + frag)
quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes())
def vao(p): return ctx.vertex_array(p, [(quad, '2f', 'in_pos')])

WORLD_CACHE = {}
def world(name):
    if name not in WORLD_CACHE:
        src = open(f'{HERE}/worlds/{name}.glsl').read()
        frag = DECL + COMMON + '\n#line 1\n' + src + '\nvoid main() { vec3 c = render(gl_FragCoord.xy); fragColor = vec4(max(c, 0.0), 1.0); }\n'
        try:
            p = prog(frag)
        except moderngl.Error as e:
            print(str(e)[:3000]); raise
        WORLD_CACHE[name] = (p, vao(p))
    return WORLD_CACHE[name]

P_MIX, P_DOWN, P_UP, P_FINAL = (prog(POST[k]) for k in ('mix', 'down', 'up', 'final'))
V_MIX, V_DOWN, V_UP, V_FINAL = (vao(p) for p in (P_MIX, P_DOWN, P_UP, P_FINAL))

def hdr_tex(w, h):
    t = ctx.texture((w, h), 4, dtype='f2'); t.filter = (moderngl.LINEAR, moderngl.LINEAR); t.repeat_x = t.repeat_y = False
    return t, ctx.framebuffer([t])
SCN = [hdr_tex(RW, RH), hdr_tex(RW, RH)]
MIXT = hdr_tex(RW, RH)
PREV = {}
EXTRA = max(0, int(round(math.log2(max(RH, 1080) / 1080.0))))   # 4K: one more level, so the bloom matches the 1080p look
NLEV = 6 + EXTRA
DOWN, UPL = [], []
w, h = RW, RH
for i in range(NLEV):
    w, h = max(1, w // 2), max(1, h // 2); DOWN.append(hdr_tex(w, h)); UPL.append(hdr_tex(w, h))
OUT = ctx.texture((W, H), 3); OUTF = ctx.framebuffer([OUT])
TEXT = ctx.texture((W, H), 4); TEXT.filter = (moderngl.LINEAR, moderngl.LINEAR)
TEXT.write(np.zeros((H, W, 4), np.uint8).tobytes()); TEXT_KEY = [None]
DUMMY = ctx.texture((4, 4), 4, dtype='f2')

def setu(p, name, val):
    if name in p:
        try: p[name].value = val
        except Exception:
            u = p[name]; n = getattr(u, 'array_length', 1)
            p[name].write(np.asarray(val, 'f4')[:n].tobytes())

def since(arr, t, n, big=1e3):
    j = np.searchsorted(arr, t, side='right')
    out = np.full(n, big, np.float32)
    for k in range(n):
        if j - 1 - k >= 0: out[k] = t - arr[j - 1 - k]
    return out, j
def recent_pitch(arr, parr, t, n):
    j = np.searchsorted(arr, t, side='right'); out = np.zeros(n, np.float32)
    for k in range(n):
        if j - 1 - k >= 0: out[k] = parr[j - 1 - k]
    return out

def render_world(sc, i, slot, scissor=None, clear=True):
    t = i / FPS
    if sc['world'] == 'panels': return render_panels(sc, i, slot)
    p, va = world(sc['world'])
    fb = SCN[slot][1]; fb.use(); fb.viewport = (0, 0, RW, RH)
    fb.scissor = scissor
    for k in SCALAR: setu(p, k, float(U[k][min(i, NF - 1)]))
    setu(p, 'uRes', (float(RW), float(RH)))
    setu(p, 'uLocal', t - sc['t0']); setu(p, 'uSceneLen', sc['t1'] - sc['t0'])
    P = story.params(sc, t)
    for k in range(8): setu(p, f'uP{k}', float(P.get(f'P{k}', 0.0)))
    setu(p, 'uKickT', since(ON['on_kick'], t, 4)[0])
    setu(p, 'uCallT', since(ON['on_call'], t, 8)[0]); setu(p, 'uCallPit', recent_pitch(ON['on_call'], ON['on_call_p'], t, 8))
    setu(p, 'uAnsT', since(ON['on_ans'], t, 8)[0])
    setu(p, 'uAcidT', since(ON['on_acid'], t, 4)[0]); setu(p, 'uAcidPit', recent_pitch(ON['on_acid'], ON['on_acid_p'], t, 4))
    pv = PREV.get(sc['name'])
    (pv or DUMMY).use(location=0); setu(p, 'uPrev', 0)
    va.render(moderngl.TRIANGLE_STRIP)
    fb.scissor = None
    return P

def render_panels(sc, i, slot):
    # several worlds at once, each seen through its own window of the frame
    t = i / FPS
    fb = SCN[slot][1]; fb.use(); fb.scissor = None; fb.clear(0.0, 0.0, 0.0, 1.0)
    P = story.params(sc, t)
    rects = story.panel_rects(sc, t, RW, RH)
    for (x, y, w, h), sub in rects:
        if w < 2 or h < 2: continue
        render_world(sub, i, slot, scissor=(x, y, w, h))
    return P

def bloom(src):
    for lv in range(NLEV):
        tex, fb = DOWN[lv]; fb.use()
        s = src if lv == 0 else DOWN[lv - 1][0]
        s.use(location=0); P_DOWN['uSrc'] = 0
        P_DOWN['uTexel'] = (1.0 / s.width, 1.0 / s.height); P_DOWN['uFirst'] = 1.0 if lv == 0 else 0.0; P_DOWN['uThresh'] = 0.6
        V_DOWN.render(moderngl.TRIANGLE_STRIP)
    cur = DOWN[NLEV - 1][0]
    for lv in range(NLEV - 2, EXTRA - 1, -1):
        tex, fb = UPL[lv]; fb.use()
        cur.use(location=0); DOWN[lv][0].use(location=1); P_UP['uSrc'] = 0; P_UP['uCur'] = 1
        P_UP['uTexel'] = (1.0 / cur.width, 1.0 / cur.height); P_UP['uRadius'] = 1.0
        V_UP.render(moderngl.TRIANGLE_STRIP); cur = tex
    return cur

POSTDEF = dict(exp=1.0, bloom=0.08, ca=2.5, grain=0.035, vig=0.55, lb=0.0, sat=1.0, con=1.0, tint=(1.0, 1.0, 1.0), lift=(0.0, 0.0, 0.0), fade=0.0, flash=0.0)
def post_params(P):
    q = dict(POSTDEF); q.update({k: v for k, v in P.items() if k in POSTDEF}); return q
def lerp_post(a, b, m):
    out = {}
    for k in a:
        if isinstance(a[k], tuple): out[k] = tuple(x + (y - x) * m for x, y in zip(a[k], b[k]))
        else: out[k] = a[k] + (b[k] - a[k]) * m
    return out

def frame(i):
    t = i / FPS
    st = story.state(t)                     # dict(a=scene, b=scene or None, mix, mode)
    Pa = render_world(st['a'], i, 0)
    src = SCN[0][0]; q = post_params(Pa)
    if st.get('b') is not None:
        Pb = render_world(st['b'], i, 1)
        MIXT[1].use(); SCN[0][0].use(location=0); SCN[1][0].use(location=1)
        P_MIX['uA'] = 0; P_MIX['uB'] = 1; P_MIX['uMix'] = float(st['mix']); P_MIX['uMode'] = float(st['mode'])
        setu(P_MIX, 'uTime', t)
        V_MIX.render(moderngl.TRIANGLE_STRIP); src = MIXT[0]
        q = lerp_post(q, post_params(Pb), float(np.clip(st['mix'], 0, 1)))
    bl = bloom(src)
    # text overlay
    tx = story.text(t)
    key = tx[0] if tx else None
    if key != TEXT_KEY[0]:
        TEXT.write(story.text_image(key, W, H) if key else np.zeros((H, W, 4), np.uint8).tobytes()); TEXT_KEY[0] = key
    OUTF.use(); OUTF.viewport = (0, 0, W, H)
    src.use(location=0); bl.use(location=1); TEXT.use(location=2)
    P_FINAL['uHdr'] = 0; P_FINAL['uBloom'] = 1; P_FINAL['uText'] = 2
    setu(P_FINAL, 'uRes', (float(W), float(H))); setu(P_FINAL, 'uTime', t)
    setu(P_FINAL, 'uExposure', q['exp']); setu(P_FINAL, 'uBloomAmt', q['bloom']); setu(P_FINAL, 'uCA', q['ca'] * H / 1080.0)
    setu(P_FINAL, 'uGrain', q['grain']); setu(P_FINAL, 'uVignette', q['vig']); setu(P_FINAL, 'uLetterbox', q['lb'])
    setu(P_FINAL, 'uSat', q['sat']); setu(P_FINAL, 'uContrast', q['con']); setu(P_FINAL, 'uFade', q['fade'])
    setu(P_FINAL, 'uFlash', q['flash']); setu(P_FINAL, 'uTint', q['tint']); setu(P_FINAL, 'uLift', q['lift'])
    setu(P_FINAL, 'uTextA', float(tx[1]) if tx else 0.0)
    V_FINAL.render(moderngl.TRIANGLE_STRIP)
    return OUT.read(alignment=1)

def stills(times):
    os.makedirs(f'{HERE}/out/stills', exist_ok=True)
    from PIL import Image
    for t in times:
        i = int(round(t * FPS)); t0 = time.time()
        b = frame(i); ctx.finish()
        img = Image.frombytes('RGB', (W, H), b).transpose(Image.FLIP_TOP_BOTTOM)
        m, s = divmod(t, 60)
        fn = f'{HERE}/out/stills/{int(m):02d}m{s:04.1f}s.png'; img.save(fn)
        print(f'{fn}  {time.time() - t0:.2f}s', flush=True)

def video(t0, t1, out):
    enc = arg('--enc', 'x264')
    if enc == 'vt': venc = ['-c:v', 'h264_videotoolbox', '-b:v', arg('--br', '16M'), '-profile:v', 'high']
    elif enc == 'hevc': venc = ['-c:v', 'hevc_videotoolbox', '-b:v', arg('--br', '20M'), '-profile:v', 'main', '-tag:v', 'hvc1']
    else: venc = ['-c:v', 'libx264', '-preset', arg('--preset', 'faster'), '-crf', str(arg('--crf', 20)), '-pix_fmt', 'yuv420p']
    ff = subprocess.Popen([arg('--ffmpeg', 'ffmpeg'), '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', 'vflip'] + venc + [out], stdin=subprocess.PIPE)
    i0, i1 = int(round(t0 * FPS)), min(NF, int(round(t1 * FPS)))
    tt = time.time()
    for i in range(i0, i1):
        ff.stdin.write(frame(i))
        if (i - i0) % 150 == 0:
            el = time.time() - tt; print(f'{i - i0}/{i1 - i0} frames  {el / max(1, i - i0) * 1000:.0f} ms/frame', flush=True)
    ff.stdin.close(); ff.wait()
    print('done', out, f'{(time.time() - tt) / max(1, i1 - i0) * 1000:.0f} ms/frame')

def segments(seg_dir, seg_len=60.0):
    # the whole film as numbered segments (resumable: finished segments are skipped)
    os.makedirs(seg_dir, exist_ok=True)
    total = NF / FPS; n = int(math.ceil(total / seg_len))
    only = arg('--only', '')
    for k in range(n):
        if only and str(k) not in only.split(','): continue
        out = os.path.join(seg_dir, f'seg{k:03d}.mp4')
        if os.path.exists(out) and os.path.getsize(out) > 1000: continue
        tmp = out + '.part.mp4'
        video(k * seg_len, min(total, (k + 1) * seg_len), tmp)
        os.replace(tmp, out)
        print(f'segment {k + 1}/{n} done', flush=True)

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'segments': segments(sys.argv[2], arg('--seg', 60.0))
    if mode == 'still': stills([float(x) for x in sys.argv[2].split(',')])
    elif mode == 'video': video(float(sys.argv[2]), float(sys.argv[3]), sys.argv[4])
    elif mode == 'bench':
        t0 = float(sys.argv[2]); n = arg('--n', 30); i0 = int(t0 * FPS)
        frame(i0); ctx.finish(); a = time.time()
        for i in range(i0, i0 + n): frame(i)
        ctx.finish(); print(f'{(time.time() - a) / n * 1000:.1f} ms/frame at {W}x{H} rs {RS}')
