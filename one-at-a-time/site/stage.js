// stage.js: the light. One shader for clicks, one for the lines between them, a glow, a film curve.
// Every vertex is a click: where the wheel was pointing (xy), how deep in time (Z), when (t), colour, loudness, speed.
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), smooth = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
function Stage(cv) {
  const gl = cv.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance' }); if (!gl) return null;
  const fl = gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float');
  const prog = (v, f) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, '#version 300 es\nprecision highp float;\n' + s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); } gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) console.error(gl.getProgramInfoLog(p)); const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); } return { p, u }; };
  const HEAD = `layout(location=0) in vec2 xy; layout(location=1) in vec2 zt; layout(location=2) in vec4 c; layout(location=3) in vec2 hk;
uniform float S,T,Zn,F,As,Sq,Up,Fog,Px; uniform vec3 Cp; uniform mat3 Cm; uniform vec4 G; uniform int M; uniform vec4 Wh; out vec3 col;
float l2,hz,kind,own; void un(){ l2=hk.x/4096.-2.; hz=exp2(l2); kind=floor(hk.y/16384.); own=zt.y-mod(hk.y,16384.)/8192.; }
vec4 cam(out float d){ vec3 q=vec3(xy*S*Sq,zt.x-Zn)-Cp; vec3 v=vec3(dot(Cm[0],q),dot(Cm[1],q),dot(Cm[2],q)); d=v.z; return vec4(v.x*F/As,v.y*F+Up*d,d-.1,d); }
vec4 whole(){ vec2 p=xy*S; float r=max(length(p),1e-5),k=pow(r,.72)/r; return vec4((own/239.*1.8-.9)*Wh.w,.096+(p.y*Wh.x+p.x*Wh.y)*k*.356*Wh.w,0.,1.); } `;
  // G: edges gain, threads gain, how brightly old single clicks are remembered, overall
  const line = prog(HEAD + `void main(){ un(); float d,g,age=max(T-zt.y,0.),fast=clamp((l2-3.5)/3.,0.,1.),lv=c.a*5.;
 if(M==9){ gl_Position=whole(); g=lv*min(1.,3./pow(max(hz,1.),.95))*.0475*min(1.,As/1.78)*min(1.,Wh.z/1080./G.w); col=c.rgb*g*G.w; return; }
 gl_Position=cam(d);
 if(M==0) g=lv*(exp(-age/.16)*(1.-fast)*1.1+exp(-age/.07)*fast*42./max(hz,16.)+exp(-age/Fog)*fast*1.5/pow(max(hz,60.),.75))*G.x*min(1.,2.6/max(d,.1));
 else if(M==1) g=lv*clamp((l2-4.)/2.5,0.,1.)*(exp(-age/Fog)*.20+exp(-age/.25)*.30)*sqrt(4./max(hz/64.,4.))*G.y*min(1.,4.5/max(d,.1));
 else g=lv*min(1.,3./max(d,.1));
 col=c.rgb*g*G.w; }`, `in vec3 col; out vec4 o; void main(){ o=vec4(col,1.); }`);
  const dot = prog(HEAD + `void main(){ un(); float d,s,e,age=max(T-zt.y,0.),fast=clamp((l2-3.5)/3.,0.,1.),lv=c.a*5.,sn=.62*Px;
 if(M>7){ gl_Position=whole(); float w=mix(1.,.55,smoothstep(171.,174.,own)*(1.-smoothstep(206.,210.,own))),q=min(1.,Wh.z/1080./Px); e=M==8?lv*.075:lv*min(1.,18./pow(max(hz,1.),.72))*.47*w; e*=q*q*min(1.,As/1.78); s=M==9&&hz<30.?1.5*Px:sn; gl_PointSize=s*5.2; col=c.rgb*e*G.w; return; }
 gl_Position=cam(d); float fl;
 if(M==5){ s=.0052; float w=l2; fl=exp(-age/(kind<.5?.09:.16)); e=lv*(fl*(kind<.5?.9:2.2)+.16*exp(-age/1.6)); s=kind<.5?.0042:.010+.01*fl; }
 else if(M==6){ e=lv; s=hz*.001; }
 else { fl=exp(-age/(.11+.10*(1.-fast))); float tr=kind<.5?1.:0., so=(kind>.5&&kind<1.5)?1.:0., mid=tr*clamp((l2-2.6)/1.4,0.,1.)*(1.-clamp((l2-5.)/1.5,0.,1.));
  if(M==4){ s=.09; e=hz<30.?lv*fl*.20*pow(clamp(4.5/hz,0.,1.),1.4):0.; }
  else { e=fl*(2.6*(1.-fast)+fast*34./max(hz,16.))*(1.-.55*mid)+mid*.825*exp(-age/.45)+exp(-age/Fog)*((1.-fast)*.20*G.z+fast*16.5/max(hz,40.)); e*=lv*(1.+.8*so); s=(.0052+.012*fl*(1.-fast)+.0035*fl*fast+.0035*(G.z-1.)/6.*(1.-fast))*(1.+.5*so)*(1.+.25*tr); } }
 float px=s*F*Wh.z*.5/max(d,.05), k=min(1.,px/sn); px=min(max(px,sn),58.*Px); gl_PointSize=px*5.2; col=c.rgb*e*pow(k,1.35)*clamp((d-.1)/.35,0.,1.)*G.w; if(e<.0015) gl_Position=vec4(9.,9.,9.,1.); }`,
 `in vec3 col; out vec4 o; void main(){ vec2 p=(gl_PointCoord-.5)*5.2; o=vec4(col*max(0.,exp(-.5*dot(p,p))-.034)*1.035,1.); }`);
  const QV = `out vec2 uv; void main(){ vec2 p=vec2(gl_VertexID%2*4-1,gl_VertexID/2*4-1); uv=p*.5+.5; gl_Position=vec4(p,0.,1.); }`;
  const blur = prog(QV, `in vec2 uv; uniform sampler2D S; uniform vec2 D; out vec4 o; void main(){ vec3 s=texture(S,uv).rgb*.1964; float w[4]=float[4](.1748,.1231,.0686,.0302); for(int i=0;i<4;i++) s+=(texture(S,uv+D*float(i+1)*1.4).rgb+texture(S,uv-D*float(i+1)*1.4).rgb)*w[i]; o=vec4(s,1.); }`);
  const comp = prog(QV, `in vec2 uv; uniform sampler2D S,A,B,C; uniform vec4 E; out vec4 o; float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
 void main(){ vec3 c=texture(S,uv).rgb+texture(A,uv).rgb*.28*E.y+texture(B,uv).rgb*.32*E.y+texture(C,uv).rgb*.38*E.y; vec2 q=uv-.5; c*=E.x*(1.-E.z*dot(q,q)*1.6); float m=max(c.r,max(c.g,c.b)); if(m>.8) c+=(m-c)*((m-.8)/(m+2.4)); c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14); o=vec4(pow(clamp(c,0.,1.),vec3(.4545))+(h(gl_FragCoord.xy)-.5)/255.,1.); }`);
  // buffers: compact = the film (20 bytes a vertex), loose = things made on the fly (10 floats)
  const layout = compact => { for (let i = 0; i < 4; i++) gl.enableVertexAttribArray(i); if (compact) { gl.vertexAttribPointer(0, 2, gl.SHORT, false, 20, 0); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 20, 4); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, 20, 12); gl.vertexAttribPointer(3, 2, gl.UNSIGNED_SHORT, false, 20, 16); } else { gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 40, 0); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 40, 8); gl.vertexAttribPointer(2, 4, gl.FLOAT, false, 40, 16); gl.vertexAttribPointer(3, 2, gl.FLOAT, false, 40, 32); } };
  const still = data => { const vao = gl.createVertexArray(), vb = gl.createBuffer(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); layout(true); gl.bindVertexArray(null); return { vao, S: 1 / 7000, n: data.byteLength / 20 }; };
  const live = () => { const vao = gl.createVertexArray(), vb = gl.createBuffer(); let cap = 0; gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, vb); layout(false); gl.bindVertexArray(null); return { vao, S: 1, n: 0, set(a) { const d = a instanceof Float32Array ? a : new Float32Array(a); gl.bindBuffer(gl.ARRAY_BUFFER, vb); if (d.byteLength > cap) { cap = d.byteLength * 2; gl.bufferData(gl.ARRAY_BUFFER, cap, gl.DYNAMIC_DRAW); } if (d.length) gl.bufferSubData(gl.ARRAY_BUFFER, 0, d); this.n = d.length / 10; } }; };
  const ring = n => { const vao = gl.createVertexArray(), vb = gl.createBuffer(), data = new Float32Array(n * 10).fill(-999); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, data, gl.DYNAMIC_DRAW); layout(false); gl.bindVertexArray(null);
    return { vao, S: 1, n, w: 0, from: 0, put(a) { data.set(a, this.w * 10); this.w = (this.w + a.length / 10) % n; }, flush() { const f = this.from, w = this.w; if (f === w) return; gl.bindBuffer(gl.ARRAY_BUFFER, vb); if (w > f) gl.bufferSubData(gl.ARRAY_BUFFER, f * 40, data, f * 10, (w - f) * 10); else { gl.bufferSubData(gl.ARRAY_BUFFER, f * 40, data, f * 10, (n - f) * 10); if (w) gl.bufferSubData(gl.ARRAY_BUFFER, 0, data, 0, w * 10); } this.from = w; } }; };
  let W = 0, H = 0, tex = {}, ms = 0;
  const target = (w, h) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); fl ? gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null) : gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f, w, h }; };
  const me = { gl, still, live, ring, slow: 1, get W() { return W; }, get H() { return H; } };
  me.size = () => {
    const d = Math.min(devicePixelRatio || 1, 2) * me.slow, w = Math.max(2, Math.round(innerWidth * d)), h = Math.max(2, Math.round(innerHeight * d)); if (w === W && h === H) return; W = cv.width = w; H = cv.height = h;
    for (const k in tex) { gl.deleteTexture(tex[k].t); gl.deleteFramebuffer(tex[k].f); } tex = { s: target(w, h) }; for (const [k, q] of [['a', 4], ['b', 8], ['c', 20]]) for (const n of [k, k + 2]) tex[n] = target(Math.max(2, w / q | 0), Math.max(2, h / q | 0));
    if (ms) { gl.deleteRenderbuffer(ms.r); gl.deleteFramebuffer(ms.f); ms = 0; } const sm = fl ? gl.getInternalformatParameter(gl.RENDERBUFFER, gl.RGBA16F, gl.SAMPLES) : null;
    if (sm && sm.length && h < 1500) { const r = gl.createRenderbuffer(), f = gl.createFramebuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, Math.min(4, sm[0]), gl.RGBA16F, w, h); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, r); if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE) ms = { r, f }; }
  };
  // view: {t, Z, cam:{pos, m}, foc, up, sq, fog, G}
  me.begin = v => { me.v = v; gl.bindFramebuffer(gl.FRAMEBUFFER, ms ? ms.f : tex.s.f); gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    for (const q of [line, dot]) { const u = q.u, s = H / 1080; gl.useProgram(q.p); gl.uniform1f(u.T, v.t); gl.uniform1f(u.Zn, v.Z); gl.uniform1f(u.F, v.foc); gl.uniform1f(u.As, W / H); gl.uniform1f(u.Sq, v.sq ?? 1); gl.uniform1f(u.Up, v.up || 0); gl.uniform1f(u.Fog, v.fog); if (u.Px) gl.uniform1f(u.Px, Math.max(.8, s)); gl.uniform3fv(u.Cp, v.pos); gl.uniformMatrix3fv(u.Cm, false, v.m); gl.uniform4f(u.G, v.G[0], v.G[1], v.G[2], q === line ? Math.max(.75, s) : 1); gl.uniform4f(u.Wh, ...(v.turn ? [Math.cos(v.turn[0]), Math.sin(v.turn[0]), H, v.turn[1]] : [1, 0, H, 1])); } };
  me.draw = (kind, buf, M, from = 0, n = buf.n) => { if (n <= 0) return; const q = kind === 'line' ? line : dot; gl.useProgram(q.p); gl.uniform1f(q.u.S, buf.S); gl.uniform1i(q.u.M, M); gl.bindVertexArray(buf.vao); gl.drawArrays(kind === 'line' ? gl.LINES : gl.POINTS, from, n); };
  const bind = (u, i, t) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(u, i); };
  me.end = (expo = 1, glow = 1, vig = .55) => { gl.disable(gl.BLEND); gl.bindVertexArray(null); if (ms) { gl.bindFramebuffer(gl.READ_FRAMEBUFFER, ms.f); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, tex.s.f); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.COLOR_BUFFER_BIT, gl.NEAREST); }
    gl.useProgram(blur.p); let src = tex.s; for (const k of ['a', 'b', 'c']) { const A = tex[k], B = tex[k + 2]; gl.viewport(0, 0, A.w, A.h); gl.bindFramebuffer(gl.FRAMEBUFFER, B.f); bind(blur.u.S, 0, src.t); gl.uniform2f(blur.u.D, 1 / A.w, 0); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindFramebuffer(gl.FRAMEBUFFER, A.f); bind(blur.u.S, 0, B.t); gl.uniform2f(blur.u.D, 0, 1 / A.h); gl.drawArrays(gl.TRIANGLES, 0, 3); src = A; }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); gl.useProgram(comp.p); bind(comp.u.S, 0, tex.s.t); bind(comp.u.A, 1, tex.a.t); bind(comp.u.B, 2, tex.b.t); bind(comp.u.C, 3, tex.c.t); gl.uniform4f(comp.u.E, expo, glow, vig, 0); gl.drawArrays(gl.TRIANGLES, 0, 3); };
  return me;
}
// one octave of sound is one octave of colour: C amber, E violet, G blue. Too slow to be a note = white.
const hue = (() => { const memo = new Map(); return (l2, s) => { const key = Math.round(((l2 % 1) + 1) % 1 * 96) * 40 + Math.round(s * 32); let c = memo.get(key); if (c) return c; const h = (66 - 360 * (((l2 - 8) % 1 + 1) % 1)) * Math.PI / 180, L = .74, a = .17 * Math.cos(h), b = .17 * Math.sin(h), l = (L + .3963377774 * a + .2158037573 * b) ** 3, m = (L - .1055613458 * a - .0638541728 * b) ** 3, z = (L - .0894841775 * a - 1.291485548 * b) ** 3;
  c = [4.0767416621 * l - 3.3077115913 * m + .2309699292 * z, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * z, -.0041960863 * l - .7034186147 * m + 1.707614701 * z].map(x => Math.max(0, x)); const k = Math.max(...c); c = [1, .93, .84].map((w, i) => w + (c[i] / k - w) * s); memo.set(key, c); return c; }; })();
// where the camera is, as a position and three axes, from yaw, pitch, distance, look-along, roll
function lens(yaw, pit, dist, lz, roll, ox, oy) {
  const D = Math.PI / 180; yaw *= D; pit *= D; roll *= D; const tg = [ox, oy, lz], p = [tg[0] + dist * Math.sin(yaw) * Math.cos(pit), tg[1] + dist * Math.sin(pit), tg[2] + dist * Math.cos(yaw) * Math.cos(pit)], f = [0, 1, 2].map(i => (tg[i] - p[i]) / dist);
  let r = [-f[2], 0, f[0]]; const n = Math.hypot(...r); r = r.map(x => x / n); const u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]], c = Math.cos(roll), s = Math.sin(roll);
  const R = r.map((x, i) => x * c + u[i] * s), U = u.map((x, i) => x * c - r[i] * s); return { pos: p, m: new Float32Array([...R, ...U, ...f]) };
}
