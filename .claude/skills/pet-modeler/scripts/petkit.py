"""Pet engine: 5 body types x 14 poses of any chibi pet. The pet itself (colours, ears, tail, wings) is a small file.

Run:  Blender -b -P petkit.py -- --pet pets/shiba.py --only normal:hungry,round:happy --size 300 --samples 16 --out DIR
Without --only it renders all 70 images: <pet>_<body>_<pose>.png
"""
import argparse, math, os, sys
from types import SimpleNamespace
import bpy, bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

BODIES = ["frail", "fit", "normal", "chubby", "round"]
MOODS = ["hungry", "fired", "stuffed", "happy", "waiting"]
# more poses, each built on one of the moods: <mood>tap is the answer to a tap on the pet
POSES = {"hungrytap": "hungry", "firedtap": "fired", "stuffedtap": "stuffed", "happytap": "happy", "waitingtap": "waiting",
         "eat": "happy", "sleep": "stuffed", "stretch": "happy", "meal": "waiting"}

ap = argparse.ArgumentParser()
ap.add_argument("--pet", required=True, help="the pet file, see pets/dragon.py")
ap.add_argument("--only", default="")
ap.add_argument("--size", type=int, default=600)
ap.add_argument("--samples", type=int, default=64)
ap.add_argument("--out", default="renders")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

YAW = math.radians(-14)  # the camera stands a little to the pet's right

# belly / chest: (width, depth, height, centre z). hz: head centre. sh: shoulder (x, z). lx: leg x
TYPES = {
    "frail":  dict(belly=(.40, .34, .52, .86), chest=(.35, .30, .42, 1.30), hz=2.22, head=(.94, .84, .80), sh=(.33, 1.42), arm=.115, leg=.17, lx=.27, wing=.80, cheek=0),
    "fit":    dict(belly=(.47, .41, .54, .88), chest=(.64, .47, .47, 1.36), hz=2.42, head=(.96, .86, .82), sh=(.60, 1.52), arm=.200, leg=.27, lx=.38, wing=1.45, cheek=0),
    "normal": dict(belly=(.60, .52, .62, .86), chest=(.47, .42, .42, 1.36), hz=2.34, head=(1.0, .90, .85), sh=(.46, 1.45), arm=.175, leg=.27, lx=.36, wing=1.0, cheek=.0),
    "chubby": dict(belly=(.95, .86, .82, .98), chest=(.70, .62, .50, 1.52), hz=2.50, head=(1.06, .95, .86), sh=(.74, 1.58), arm=.215, leg=.33, lx=.50, wing=.78, cheek=.26),
    "round":  dict(belly=(1.42, 1.28, 1.26, 1.42), chest=(1.26, 1.14, .98, 1.86), hz=2.42, head=(1.14, 1.06, .86), sh=(1.12, 1.78), arm=.23, leg=.33, lx=.62, wing=.62, cheek=.32),
}
MATS = {}


# ---------- materials ----------
def mat(name, color, rough=.42, emit=0.0, vcol=False, alpha=1.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    c = (*color, 1)
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if vcol:
        a = nt.nodes.new("ShaderNodeVertexColor")
        a.layer_name = "Col"
        nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    if emit:
        b.inputs["Emission Strength"].default_value = emit
        b.inputs["Emission Color"].default_value = c
        if vcol:
            nt.links.new(a.outputs["Color"], b.inputs["Emission Color"])
            b.inputs["Base Color"].default_value = (0, 0, 0, 1)
            for l in list(b.inputs["Base Color"].links):
                nt.links.remove(l)
            b.inputs["Specular IOR Level"].default_value = 0
    MATS[name] = m
    return m



def materials(kind):
    MATS.clear()
    c = PET["COLORS"]
    t = c.get("frail", c["base"]) if kind == "frail" else c["base"]
    mat("base", t); mat("skin", t, vcol=True); mat("light", c["light"], .38)
    mat("feet", c.get("feet", t)); mat("toes", c.get("toes", c["light"]), .38); mat("lid", c.get("lid", t))
    mat("accent", c["accent"], .4); mat("brown", (.045, .022, .016), .45)
    mat("white", (.93, .93, .93), .25); mat("iris", c["iris"], .2)
    mat("pupil", (.035, .012, .006), .15); mat("shine", (1, 1, 1), .2, .9)
    mat("mouth", (.12, .012, .012), .6); mat("tongue", (.80, .13, .12), .4)
    mat("blush", (.75, .13, .11), .5); mat("red", (.62, .012, .025), .5)
    mat("plate", (.86, .83, .78), .22); mat("sauce", (.75, .2, .02), .3)
    mat("cloud", (.95, .95, .97), .8, .25); mat("meat", (.50, .15, .018), .38)
    mat("tear", (.35, .75, .92), .08, .15); mat("flame", (1, .4, 0), .5, 1.0, vcol=True)
    for name, colour in c.get("extra", {}).items(): mat(name, colour)
    mat("bowl", (.10, .22, .55), .25); mat("steel", (.7, .7, .74), .25)


# ---------- mesh helpers ----------
def obj(name, verts, faces, m, cols=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if m:
        me.materials.append(MATS[m])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if cols:
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        for i, c in enumerate(cols):
            a.data[i].color = (*c, 1)
    return o


def ball(loc, s, m, rot=None, seg=40):
    s = (s, s, s) if isinstance(s, (int, float)) else s
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1)
    M = Matrix.Translation(loc) @ (rot.to_4x4() if rot else Matrix()) @ Matrix.Diagonal((*s, 1))
    bm.transform(M)
    me = bpy.data.meshes.new("ball")
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("ball", me)
    bpy.context.scene.collection.objects.link(o)
    if m:
        me.materials.append(MATS[m])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return o


def spline(pts, n=36):
    """Catmull-Rom through pts (any dimension)."""
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out, k = [], len(P) - 3
    for i in range(n):
        f = i / (n - 1) * k
        s = min(int(f), k - 1); t = f - s
        a, b, c, d = P[s:s + 4]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def tube(pts, radii, m, n=40, seg=20, flat=1.0):
    C = spline(pts, n)
    R = [max(.004, v.x) for v in spline([(r, 0, 0) for r in radii], n)]
    V, F, up = [], [], Vector((0, 1, .01)).normalized()
    for i, p in enumerate(C):
        d = (C[min(i + 1, n - 1)] - C[max(i - 1, 0)]).normalized()
        side = d.cross(up).normalized(); up = side.cross(d).normalized()
        for j in range(seg):
            a = 2 * math.pi * j / seg
            V.append(p + side * math.cos(a) * R[i] + up * math.sin(a) * R[i] * flat)
    for i in range(n - 1):
        for j in range(seg):
            k = (j + 1) % seg
            F.append((i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j))
    o = obj("tube", V, F, m)
    if flat == 1.0:
        return [o, ball(C[0], R[0], m, seg=20), ball(C[-1], R[-1], m, seg=20)]
    return [o]


def fuse(parts, voxel=.022, smooth=8):
    """Union of the parts as one smooth mesh."""
    V, F = [], []
    for o in parts:
        k = len(V)
        V += [v.co.copy() for v in o.data.vertices]
        F += [tuple(i + k for i in p.vertices) for p in o.data.polygons]
        bpy.data.objects.remove(o)
    o = obj("fuse", V, F, None)
    r = o.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel
    s = o.modifiers.new("s", "SMOOTH"); s.factor = .5; s.iterations = smooth
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    o = bpy.data.objects.new("skin", me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.clear(); me.materials.append(MATS["skin"])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return o


def smoothstep(a, b, x):
    t = max(0, min(1, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def paint_belly(o, w, zc, h, top, base):
    """Light belly on the front of a skin mesh, with grooves if the pet has BELLY_LINES."""
    light = PET["COLORS"]["light"]
    me = o.data
    a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    N = [v.normal.copy() for v in me.vertices]
    for v, n in zip(me.vertices, N):
        x, y, z = v.co
        r = math.sqrt((x / w) ** 2 + ((z - zc) / h) ** 2)
        k = (1 - smoothstep(.975, 1.0, r)) * (1 if y < 0 else 0) * (1 - smoothstep(top - .02, top, z))
        c = mix(base, light, k)
        if k > .5 and PET.get("BELLY_LINES"):
            q = (z + .10 * (x / w) ** 2 * -1 - zc) / (h * .36)
            d = abs(q - round(q)) * h * .36
            g = 1 - smoothstep(0, .028, d)
            c = mix(c, tuple(q * .55 for q in light), g * .55)
            v.co -= n * .016 * g
        a.data[v.index].color = (*c, 1)


def plain(o, base):
    a = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", [c for _ in o.data.vertices for c in (*base, 1)])


def paint_head(o, k):
    """The pet's own markings: HEAD_COLOR(x, z, front, k) gives a colour or None. x and z count from the head's centre."""
    if "HEAD_COLOR" not in PET:
        return
    a = o.data.color_attributes["Col"]
    for v in o.data.vertices:
        x, y, z = v.co
        if not k.rnd or z > k.hz - k.hh * .8:
            c = PET["HEAD_COLOR"](x, z - k.hz, y < 0, k)
            if c: a.data[v.index].color = (*c, 1)


# ---------- face, laid on the head by ray casts ----------
class Face:
    def __init__(self, o, cz, front):
        self.bvh = BVHTree.FromPolygons([v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
        self.cz, self.front, self.objs = cz, front, []

    def at(self, x, z, off=0.0):
        p, n, _, _ = self.bvh.ray_cast(Vector((x, -6, self.cz + z)), Vector((0, 1, 0)))
        if p is None:
            p, n, _, _ = self.bvh.find_nearest(Vector((x, -self.front, self.cz + z)))
        if n.y > 0:
            n = -n
        return p + n * off

    def patch(self, outline, c, m, off=.008, dome=0.0, rings=10, n=64):
        """A filled star-shaped outline around c, on the surface."""
        L = [Vector((p[0], p[1], 0)) for p in outline]
        L = spline(L + [L[0]], n + 1)[:-1]
        V, F = [self.at(*c, off + dome)], []
        for i in range(1, rings + 1):
            r = i / rings
            for p in L:
                V.append(self.at(c[0] + p.x * r, c[1] + p.y * r, (off + dome * math.sqrt(max(0, 1 - r * r))) if i < rings else -.01))
        for j in range(n):
            k = (j + 1) % n
            F.append((0, 1 + j, 1 + k))
            for i in range(rings - 1):
                F.append((1 + i * n + j, 1 + (i + 1) * n + j, 1 + (i + 1) * n + k, 1 + i * n + k))
        o = obj("patch", V, F, m); self.objs.append(o)
        return o

    def oval(self, c, w, h, m, off=.008, dome=0.0, cut=None):
        """cut: keep only what is above ('up') or below ('down') the centre line."""
        L = []
        for i in range(24):
            a = 2 * math.pi * i / 24
            x, y = math.cos(a) * w, math.sin(a) * h
            if cut == "down" and y > 0: y *= .10
            if cut == "up" and y < 0: y *= .08
            L.append((x, y))
        return self.patch(L, c, m, off, dome)

    def line(self, pts, radii, m, off=.02):
        P = [self.at(p.x, p.y, off) for p in spline([(*p, 0) for p in pts], 14)]
        self.objs += tube(P, radii, m, n=30, seg=14)


def eyes(f, mood, kind, pose=""):
    ex, ez, w, h = .43, -.02, .25, .30
    if kind == "round":
        ex, w, h = .47, .24, .27
    for s in (-1, 1):
        c = (s * ex, ez)
        if pose == "sleep":
            f.line([(s * (ex - .23), ez + .04), (s * (ex - .12), ez - .08), (s * ex, ez - .12), (s * (ex + .12), ez - .08), (s * (ex + .23), ez + .04)], [.022, .04, .045, .04, .022], "brown")
            continue
        if pose in ("stuffedtap", "stretch"):  # squeezed shut: > <
            f.line([(s * (ex + .20), ez + .17), (s * (ex + .02), ez + .06), (s * (ex - .17), ez)], [.024, .042, .042], "brown")
            f.line([(s * (ex + .20), ez - .15), (s * (ex + .02), ez - .05), (s * (ex - .17), ez)], [.024, .042, .042], "brown")
            if pose == "stretch":
                f.oval((s * (ex + .20), ez - .27), .055, .08, "tear", .02, .05)
            continue
        if mood == "happy" and not (pose == "happytap" and s > 0):  # a tap makes it wink
            f.line([(s * (ex - .23), ez - .06), (s * (ex - .12), ez + .10), (s * ex, ez + .15), (s * (ex + .12), ez + .10), (s * (ex + .23), ez - .06)], [.022, .04, .045, .04, .022], "brown")
            f.line([(s * (ex - .20), ez + .33), (s * (ex + .02), ez + .43), (s * (ex + .22), ez + .36)], [.028, .05, .025], "brown")
            continue
        f.oval(c, w, h, "white", .004, .035)
        look = {"hungry": (.02, -.11), "fired": (-s * .05, 0), "stuffed": (.02, -.05), "waiting": (0, .03), "happy": (0, .02)}[mood]
        if pose == "hungrytap":
            look = (0, .07)
        i = (c[0] + look[0], c[1] + look[1])
        f.oval(i, .165, .195, "iris", .045, .012)
        f.oval((i[0], i[1] + .035), .125, .15, "pupil", .060, .01)
        if mood == "fired":
            f.patch([(p[0] * .17, p[1] * .19) for p in FLAME], (i[0], i[1] - .03), "iris", .074, .012).data.materials[0] = MATS["shine_fire"]
        f.oval((i[0] + .055, i[1] + .10), .05, .058, "shine", .080, .012)
        if mood == "stuffed":
            f.oval((c[0], c[1] + .03), w * 1.10, h * 1.12, "lid", .072, .035, cut="up")
            f.line([(c[0] - w * 1.1, ez + .02), (c[0], ez + .035), (c[0] + w * 1.1, ez + .02)], [.018, .028, .018], "brown", .10)
        else:
            f.line([(c[0] + w * 1.02 * math.cos(a), ez + h * 1.02 * math.sin(a)) for a in [math.radians(d) for d in (12, 50, 90, 130, 168)]], [.012, .028, .032, .028, .012], "brown", .02)
        b = {  # brows: inner to outer
            "hungry":  [(.20, .50), (.33, .42), (.60, .36)],
            "fired":   [(.17, .27), (.36, .40), (.64, .46)],
            "stuffed": [(.24, .43), (.43, .50), (.64, .42)],
            "waiting": [(.24, .42), (.43, .52), (.63, .46)] if s < 0 else [(.24, .48), (.43, .60), (.63, .54)],
            "happy":   [(.22, .46), (.43, .57), (.64, .49)],
        }[mood]
        f.line([(s * x, ez + z) for x, z in b], [.030, .055, .026], "brown", .025)
        if mood == "hungry" and not pose:
            f.oval((s * (ex + .10), ez - .30), .10, .055, "tear", .02, .05)
            f.oval((s * (ex + .16), ez - .43), .045, .07, "tear", .01, .045)


def mouth(f, mood, kind, pose=""):
    z = -.40
    mood = {"waitingtap": "happy", "sleep": "waiting"}.get(pose, mood)
    big = 1.25 if kind == "round" else 1.0
    if PET.get("NOSE") == "button":
        f.oval((0, -.19), .115, .080, "brown", .01, .06)
    else:
        for s in (-1, 1):
            f.oval((s * .085, -.215), .030, .024, "mouth", .004)
    if pose in ("stretch", "stuffedtap"):  # a yawn, a burp
        q = 1.0 if pose == "stretch" else .85
        f.oval((0, z - .04), .20 * q, .23 * q, "mouth", .006)
        f.oval((0, z - .15 * q), .13 * q, .085 * q, "tongue", .012, .02)
        fx, fz = .13, z + .13
    elif mood in ("happy", "fired"):
        if pose == "firedtap":
            big *= 1.22
        f.oval((0, z), .30 * big, .30 * big, "mouth", .006, 0, cut="down")
        f.oval((0, z - .19 * big), .17 * big, .09 * big, "tongue", .012, .02)
        fx, fz = .22 * big, z - .02
    elif mood == "hungry":
        f.patch([(-.25, -.10), (-.17, .03), (0, .07), (.17, .03), (.25, -.10), (.12, -.07), (0, -.055), (-.12, -.07)], (0, z), "mouth", .006)
        fx, fz = .17, z + .01
    elif mood == "stuffed":
        f.oval((0, z - .03), .14, .11, "mouth", .006)
        f.oval((0, z - .09), .085, .045, "tongue", .012, .02)
        fx, fz = .17, z + .02
    else:
        f.line([(-.27, z + .06), (-.14, z - .02), (0, z - .03), (.14, z - .02), (.27, z + .06)], [.012, .018, .018, .018, .012], "mouth", .002)
        fx, fz = .20, z + .02
    for s in (-1, 1) if PET.get("FANGS") else ():
        p = f.at(s * fx, fz, .012)
        f.objs += tube([p, p + Vector((0, -.012, -.07)), p + Vector((0, -.006, -.135))], [.045, .035, .006], "light", n=12, seg=12)
    if pose == "hungrytap":  # drool
        f.oval((.20, z - .16), .045, .11, "tear", .02, .04)
    if mood == "stuffed" or pose in ("sleep", "eat", "happytap", "hungrytap"):
        for s in (-1, 1):
            f.oval((s * .68, -.27), .20, .13, "blush", .006, .02)


# ---------- flames ----------
FLAME = [(0, -.5), (.28, -.44), (.45, -.18), (.44, .16), (.30, .06), (.24, .38), (.04, .82), (-.06, .46), (-.20, .20), (-.34, .34), (-.46, -.06), (-.32, -.42)]
HEART = [(0, -.5), (.26, -.22), (.48, .08), (.40, .36), (.18, .40), (0, .22), (-.18, .40), (-.40, .36), (-.48, .08), (-.26, -.22)]


def flame(loc, size, outline=FLAME, depth=.22, hot=(0, -.12), n=120, rings=16, big=False):
    L = spline([(*p, 0) for p in outline] + [(*outline[0], 0)], n + 1)[:-1]
    V, F, C = [], [], []
    Y, O, R = (1, .72, .06), (1, .27, .012), (.95, .085, .010)
    rz = Matrix.Rotation(YAW, 3, "Z")
    for side in (-1, 1):
        k = len(V)
        for i in range(rings + 1):
            r = i / rings
            for p in L:
                q = Vector((hot[0] + (p.x - hot[0]) * r, side * depth * math.sqrt(max(0, 1 - r * r)) , hot[1] + (p.y - hot[1]) * r))
                V.append(Vector(loc) + rz @ (q * size))
                C.append(mix(Y, O, smoothstep(.30, .72, r)) if r < .72 else mix(O, R, smoothstep(.72, 1, r)))
        for i in range(rings):
            for j in range(n):
                m = (j + 1) % n
                F.append((k + i * n + j, k + (i + 1) * n + j, k + (i + 1) * n + m, k + i * n + m))
    return obj("flame", V, F, "flame", C)


def blaze(k):
    """The fire behind the head and shoulders. It stays high and narrow, so that wings, waist and belly keep their outline."""
    for x, z, size, y in ((0, 3.05, 1.75, 1.5), (-.62, 2.75, 1.40, 1.3), (.64, 2.75, 1.40, 1.35)):
        o = [(-p[0], p[1]) for p in FLAME] if x > 0 else FLAME
        flame((x * k + y * .25, y, z), size * k, o, depth=.03)
    for x, z, q in ((-1.75, 3.05, .30), (1.80, 3.15, .32), (-1.25, 3.75, .24), (1.30, 3.85, .24)):
        flame((x * k + .4, 1.2, z), q, depth=.1)


# ---------- props ----------
def plate(loc, r=.46, dirty=False):
    prof = [(0, .02), (.62, .02), (.80, .07), (1.0, .13), (1.03, .155), (.99, .165), (.78, .10), (.6, .055), (0, .05)]
    lathe(loc, [(x * r, z) for x, z in prof], "plate")
    if dirty:
        for a, d in ((.4, .3), (2.2, .4), (4.1, .25)):
            ball((loc[0] + math.cos(a) * r * d, loc[1] + math.sin(a) * r * d, loc[2] + .06), (.09, .07, .02), "sauce", seg=16)


def lathe(loc, prof, m, seg=64):
    V = [(loc[0] + r * math.cos(2 * math.pi * j / seg), loc[1] + r * math.sin(2 * math.pi * j / seg), loc[2] + z) for r, z in prof for j in range(seg)]
    F = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(len(prof) - 1) for j in range(seg)]
    return obj("lathe", V, F, m)


def bubble(c, k=1.0):
    c = Vector(c)
    for x, z, r in ((0, 0, .36), (-.34, -.02, .27), (.34, 0, .27), (-.18, .22, .27), (.18, .23, .27), (-.18, -.20, .25), (.18, -.20, .25)):
        ball(c + Vector((x, 0, z)) * k, (r * k, .16 * k, r * k), "cloud")
    drumstick(c + Vector((0, -.30 * k, 0)), k)


def drumstick(d, k=1.0):
    ball(d + Vector((.12, 0, .06)) * k, (.23 * k, .15 * k, .19 * k), "meat", Matrix.Rotation(math.radians(-32), 3, "Y"))
    tube([d + Vector((-.02, 0, -.03)) * k, d + Vector((-.16, 0, -.13)) * k, d + Vector((-.27, 0, -.20)) * k], [.10 * k, .05 * k, .042 * k], "light")
    for x, z in ((-.31, -.17), (-.27, -.26)):
        ball(d + Vector((x, 0, z)) * k, .062 * k, "light", seg=20)


def letters(body, loc, size=.95, m="accent", tilt=12):
    cu = bpy.data.curves.new("q", "FONT"); cu.body = body; cu.size = size; cu.extrude = .07; cu.bevel_depth = .045 * size; cu.bevel_resolution = 4
    o = bpy.data.objects.new("q", cu); bpy.context.scene.collection.objects.link(o)
    cu.materials.append(MATS[m])
    o.location = loc; o.rotation_euler = (math.radians(90), math.radians(tilt), YAW)


# ---------- the pet ----------
def limb(o, i, r0, r1, mid, m="base"):
    return tube([o, mid, i], [r0, (r0 + r1) / 2 * 1.02, r1], m, n=26)


# muzzle: ((x, y as a share of the head's depth, z from the head's centre), (width, depth, height)). The mouth sits at z -.40
MUZZLE = [((0, -.84, -.27), (.33, .30, .185)), ((0, -.62, -.44), (.40, .34, .20))]


def skin_y(k, x, z):
    """The y of the front of belly, chest and (for round) head at (x, z), to lay a bib, a badge or a beak on it."""
    parts = [(k.bw, k.bd, k.bh, k.bz, .06 if k.sit else 0), (k.cw, k.cd, k.ch, k.cz, 0)] + ([(k.hw, k.hd, k.hh, k.hz, 0)] if k.rnd or z > k.hz - k.hh else [])
    return -max(d * math.sqrt(max(0, 1 - (x / w) ** 2 - ((z - c) / h) ** 2)) + o for w, d, h, c, o in parts)


def build(kind, name):
    mood, pose = POSES.get(name, name), name if name in POSES else ""
    T = TYPES[kind]
    materials(kind)
    MATS["shine_fire"] = mat("shine_fire", (1, .55, .03), .4, .9)
    base = tuple(MATS["base"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)[:3]
    rnd = kind == "round"
    sit = mood == "stuffed"
    bw, bd, bh, bz = T["belly"]; cw, cd, ch, cz = T["chest"]
    hz, (hw, hd, hh) = T["hz"], T["head"]
    sx, sz = T["sh"]; lx = T["lx"]
    drop = 0
    if mood == "hungry":
        bw, bd = bw * .90, bd * .80
        if not rnd: hz -= .10
    if sit:
        g = {"frail": 1.95, "fit": 1.72, "normal": 1.66, "chubby": 1.28, "round": 1.08}[kind]
        if pose == "sleep":  # sits, but is not stuffed
            g = 1 + (g - 1) * .25
        bw, bd, bh = bw * g, bd * g, bh * (1.08 if not rnd else 1.0)
        drop = -.26 if not rnd else -.12
        bz, cz, hz, sz = bz + drop, cz + drop + .04, hz + drop + .10, sz + drop
        sx = max(sx, bw * .72)
    if mood == "fired" and not rnd:
        lx *= 1.45
        hz -= .04

    # torso and head
    torso = [ball((0, -.06 if sit else 0, bz), (bw, bd, bh), None, seg=64), ball((0, 0, cz), (cw, cd, ch), None, seg=64)]
    if mood == "hungry" and not rnd:  # pinched waist
        torso[0].data.transform(Matrix.Translation((0, .05, 0)))
    head = [ball((0, 0, hz), (hw, hd, hh), None, seg=64)]
    for (x, y, z), size in PET.get("MUZZLE", MUZZLE):
        head.append(ball((x, y * hd, hz + z), size, None, seg=48))
    ck = T["cheek"] + (.20 if pose == "eat" else .12 if sit else 0)
    if ck:
        for s in (-1, 1):
            head.append(ball((s * hw * .60, -hd * .52, hz - .32), (ck + .12, ck + .10, ck + .02), None, seg=40))
    top = hz - hh * (.98 if rnd else .7)
    if rnd:
        skin = fuse(torso + head, .026, 14)
        paint_belly(skin, bw * .74, bz - .12, bh * .92, top, base)
        h = skin
    else:
        body = fuse(torso)
        paint_belly(body, bw * .70 if not sit else bw * .80, bz + .10, bh * 1.12, 9, base)
        h = fuse(head); plain(h, base)
    f = Face(h, hz, hd)
    eyes(f, mood, kind, pose); mouth(f, mood, kind, pose)
    H = f.objs + ([] if rnd else [h])
    k = SimpleNamespace(kind=kind, mood=mood, pose=pose, rnd=rnd, sit=sit, hz=hz, hw=hw, hd=hd, hh=hh, bw=bw, bd=bd, bh=bh, bz=bz, cw=cw, cd=cd, cz=cz, ch=ch, sx=sx, sz=sz, T=T, base=base)
    paint_head(h, k)
    H += PET["head_parts"](k)

    if mood == "fired":
        z0, z1 = .50, .70
        V, F, n = [], [], 96
        for z, e in ((z0, 1.0), (z0, 1.05), ((z0 + z1) / 2, 1.075), (z1, 1.07), (z1, 1.0)):
            q = math.sqrt(1 - z * z) if z < 1 else 0
            for j in range(n):
                a = 2 * math.pi * j / n
                V.append((math.cos(a) * hw * q * e, math.sin(a) * hd * q * e, hz + z * hh))
        for i in range(4):
            for j in range(n):
                F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
        H.append(obj("band", V, F, "red"))
        knot = Vector((-hw * .86, .05, hz + .6 * hh))
        H.append(ball(knot, (.11, .12, .13), "red"))
        for dz, w in ((.10, .12), (-.20, -.02)):
            P = spline([knot, knot + Vector((-.28, .05, dz * .3 + .06)), knot + Vector((-.55, .05, dz - .02)), knot + Vector((-.86, .05, dz + .14 + w))], 24)
            V, F = [], []
            for i, p in enumerate(P):
                r = .055 + .075 * i / 23
                for y, z in ((-.02, -r), (-.02, r), (.02, r), (.02, -r)):
                    V.append(p + Vector((0, y, z)))
            for i in range(23):
                for j in range(4):
                    F.append((i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j))
            F += [(0, 1, 2, 3), (92, 93, 94, 95)]
            H.append(obj("ribbon", V, F, "red"))

    # head tilt about the neck
    tilt = {"hungry": (12, 0), "fired": (-4, 4), "stuffed": (-7, -4), "happy": (-4, 5), "waiting": (2, -13)}[mood]
    tilt = {"sleep": (13, 9), "eat": (3, 0), "stretch": (-13, 0), "hungrytap": (-7, 9), "stuffedtap": (-13, 0), "happytap": (-4, -9), "waitingtap": (-3, 8), "firedtap": (-9, 0)}.get(pose, tilt)
    if not rnd:
        p = Vector((0, 0, hz - hh * .8))
        M = Matrix.Translation(p) @ Matrix.Rotation(math.radians(tilt[1]), 4, "Y") @ Matrix.Rotation(math.radians(tilt[0]), 4, "X") @ Matrix.Translation(-p)
        for o in H:
            o.data.transform(M)

    # legs
    lr = T["leg"]
    for s in (-1, 1):
        if sit:
            hip, ft = Vector((s * bw * .62, -.25, .30)), Vector((s * (bw * .74 + .16), -bd * .72 - .42, .36))
            an = ft + Vector((0, .22, 0)) if "feet" in PET["COLORS"] else ft  # keep the leg out of a foot of another colour
            limb(hip, an, lr * 1.15, lr * .95, (hip + an) / 2)
            ball(ft + Vector((0, -.08, .04)), (.30, .17, .35), "feet")
            ball(ft + Vector((0, -.225, -.06)), (.16, .04, .17), "toes")
            for x in (-.17, 0, .17):
                ball(ft + Vector((x, -.20, .235 - abs(x) * .45)), (.075, .055, .085), "toes", seg=24)
            continue
        lift = mood == "happy" and s == (-1 if pose == "happytap" else 1) and pose not in ("eat", "stretch")
        fo = Vector((s * lx, -.14 - (.14 if rnd else 0), .15))
        if lift:
            fo += Vector((s * .26, -.22 - (.30 if rnd else 0), .34))
        hip = Vector((s * lx * .82, 0, .62))
        an = fo + Vector((0, .12, .06))
        limb(hip, an, lr * 1.08, lr * .92, (hip + an) / 2 + Vector((s * .04, -.03, 0)))
        ball(fo, (lr * 1.02, lr * 1.35, .165), "feet")
        for x in (-.62, 0, .62):
            ball(fo + Vector((x * lr, -lr * (1.22 - abs(x) * .35), -.035)), (.082, .085, .10), "toes", seg=24)

    # arms
    ar = T["arm"]
    front = -(bd * (1.0 if not rnd else .98))
    bite = Vector((0, min(-hd * .84 - .42, front - .10), hz - .52))
    for s in (-1, 1):
        S = Vector((s * sx, -.02, sz))
        if mood == "hungry":
            Hn = Vector((s * bw * .46, front - .10, bz + .10)); E = Vector((s * (max(sx, bw) + .22), -.20, (sz + bz) / 2))
        elif mood == "fired":
            if s > 0:
                Hn = Vector((sx + .72, -.22, sz + .74)); E = Vector((sx + .46, -.12, sz + .16))
            else:
                Hn = Vector((-sx - .30, -.62, sz + .06)); E = Vector((-sx - .42, -.22, sz - .34))
        elif sit:
            Hn = Vector((s * bw * .92, front * .62, bz + bh * .10)); E = Vector((s * (max(sx, bw * .9) + .16), -.18, sz - .22))
        elif mood == "happy":
            Hn = Vector((s * (sx + .50), -.34, sz + .46)); E = Vector((s * (sx + .36), -.16, sz - .02))
        else:  # waiting: bowl in one hand, spoon in the other
            Hn = Vector((s * (sx + (.10 if s < 0 else .34)), front - .26, sz - (.36 if s < 0 else -.02))); E = Vector((s * (max(sx, bw * .9) + .24), -.28, sz - .40))
        up = Vector((s * (max(hw, sx) + .34), -.20, hz + (.42 if pose != "waitingtap" else .30)))
        if pose in ("stretch", "happytap", "firedtap") or (pose == "waitingtap" and s > 0):  # arms up
            Hn = up; E = Vector((s * (max(hw, sx) + .30), -.14, (sz + hz) / 2 - .16))
        elif pose == "eat":
            Hn = Vector((s * .40, bite.y + .10, bite.z - .16)); E = Vector((s * (max(sx, bw * .9) + .30), -.42, sz - .30))
        elif pose == "hungrytap":  # holds out the empty plate
            Hn = Vector((s * .50, front - .52, bz + (.34 if not rnd else -.12))); E = Vector((s * (max(sx, bw) + .20), -.40, bz + .30))
        limb(S, Hn, ar * 1.12, ar * .95, E)
        fist = ar * 1.30
        if PET.get("HANDS") == "mitten":  # no fingers: flippers, paws, hooves
            ball(Hn, (fist * .95, fist * .80, fist * 1.25), "base")
        else:
            ball(Hn, fist, "base")
        d = Vector((0, -.8, .25 if mood in ("fired", "happy") else -.3)).normalized()
        for x in (-.55, 0, .55) if PET.get("HANDS") != "mitten" else ():
            ball(Hn + d * fist * .72 + Vector((x * fist, 0, 0)), fist * .40, "base", seg=20)
        if mood == "waiting" and s < 0:
            c = Hn + Vector((.24, -.22, .02))
            lathe(c, [(0, -.16), (.13, -.16), (.25, -.06), (.31, .10), (.32, .14), (.29, .14), (.23, -.02), (.12, -.10), (0, -.11)], "bowl")
        if mood == "waiting" and s > 0 and pose != "waitingtap":
            tube([Hn + Vector((0, -.16, -.12)), Hn + Vector((.02, -.18, .18)), Hn + Vector((.05, -.18, .42))], [.028, .026, .026], "steel")
            ball(Hn + Vector((.07, -.18, .54)), (.095, .04, .14), "steel")

    PET["body_parts"](k)

    # scene props
    wide = max(bw, 0)
    if mood == "hungry" and not pose:
        plate((lx + .50, -1.15, 0), .50)
    if pose == "hungrytap":
        plate((0, front - .62, bz + (.36 if not rnd else -.10)), .56)
    if (mood == "hungry" and not pose) or pose == "meal":
        bx, bz2 = (.98, hz + 1.42)
        bubble((bx, -.1, bz2), 1.05)
        ball((bx - .30, -.2, bz2 - .50), .085, "cloud", seg=24); ball((bx - .42, -.2, bz2 - .66), .05, "cloud", seg=20)
    if mood == "stuffed" and pose != "sleep":
        px = wide + .62
        for i in range(5): plate((-px, -.75, i * .115), .40, i == 4)
        for i in range(8): plate((px + .06, -.62, i * .115), .40, i == 7)
        m = Vector((.62 + hw * .55, -hd * 1.05, hz - .30))
        q = 1.0
        if pose:  # the big burp
            m, q = Vector((.72 + hw * .62, -hd * 1.05, hz - .06)), 1.75
            flame(m + Vector((.62, -.25, .62)), .42, depth=.1)
        tube([m + Vector((-.62, -.12, -.12)), m + Vector((-.3, -.14, -.08)), m], [.012, .03 * q, .07 * q], "cloud")
        for x, z, r in ((.10, .06, .15), (.27, .13, .17), (.24, -.03, .12), (.13, .22, .12)):
            ball(m + Vector((x, 0, z)) * 1 + Vector((x, 0, z)) * (q - 1), r * q, "cloud", seg=28)
    if pose == "sleep":
        e = max(hw, bw) * .72
        for i, q in enumerate((.42, .60, .82)):
            letters("z", (e + i * .40, -.2, hz + hh * .72 + i * .44), q, "accent", 8)
    if pose == "eat":
        drumstick(bite, 1.55)
        for x, z in ((-.62, -.10), (.66, -.02), (.52, -.42), (-.50, -.46)):
            ball(bite + Vector((x, -.05, z)), .045, "meat", seg=16)
    if mood == "fired":
        blaze((1.0 if not rnd else 1.16) * (1.12 if pose else 1))
    if mood == "happy" and pose not in ("eat", "stretch"):
        e = max(hw, bw) + (.42 if not pose else .72)
        for x, z, q in ((-e - .06, hz + .92, .42), (e + .10, hz + .98, .46), (-e - .30, hz + .28, .28), (e + .36, hz + .36, .30)):
            flame((x, -.1, z), q * (1.35 if pose else 1), HEART, depth=.16, hot=(0, .02))
        if pose:
            flame((0, -.1, hz + hh + .85), .72, HEART, depth=.16, hot=(0, .02))
    if mood == "waiting" and pose != "meal":
        letters("?" if not pose else "!", (1.12 if not rnd else 1.25, -.2, hz + (.82 if not pose else 1.02)) if not pose else (-1.45 if not rnd else -1.6, -.2, hz + .72), .95, "accent", 12 if not pose else -12)


def scene_setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = A.samples
    sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        pr.compute_device_type = "METAL"; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = "GPU"
    except Exception as e:
        print("CPU render:", e)
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = int(A.size * 1.6)
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    bg.inputs[0].default_value = (.92, .95, 1, 1); bg.inputs[1].default_value = .55
    for loc, e, size, col in (((-4, -6, 7), 420, 4, (1, .97, .92)), ((5, -5, 3), 130, 5, (.9, .95, 1)), ((2, 5, 6), 330, 3, (1, 1, 1))):
        l = bpy.data.lights.new("a", "AREA"); l.energy = e; l.size = size; l.color = col
        o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, 0, 1.6)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return sc


def camera(sc, kind, mood):
    scale, z = 6.6, 2.0  # wide: crop() trims it
    c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.ortho_scale = scale
    o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); sc.camera = o
    t = Vector((-.02, 0, z)); d = Vector((math.sin(YAW) * 12, -math.cos(YAW) * 12, 1.9))
    o.location = t + d; o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def crop(path, size, pad=.02):
    """Trim to the drawing, make it square, scale to size."""
    import numpy as np
    im = bpy.data.images.load(path)
    w, h = im.size
    px = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    ys, xs = np.where(px[..., 3] > .02)
    if min(xs.min(), ys.min()) == 0 or xs.max() == w - 1 or ys.max() == h - 1:
        print("WARNING: touches the frame", path)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    side = int(max(x1 - x0, y1 - y0) * (1 + 2 * pad))
    out = np.zeros((side, side, 4), dtype=np.float32)
    ox, oy = (side - (x1 - x0)) // 2, int(side * pad)  # centred, standing on the lower edge
    out[oy:oy + y1 - y0, ox:ox + x1 - x0] = px[y0:y1, x0:x1]
    n = bpy.data.images.new("out", side, side, alpha=True)
    n.pixels.foreach_set(out.ravel()); n.scale(size, size)
    n.filepath_raw = path; n.file_format = "PNG"; n.save()


# the pet file sees all the helpers above by name, with no import
PET = dict(globals())
with open(A.pet, encoding="utf-8") as fh:
    exec(compile(fh.read(), A.pet, "exec"), PET)
NAME = os.path.splitext(os.path.basename(A.pet))[0]

todo = [tuple(x.split(":")) for x in A.only.split(",") if x] or [(b, m) for b in BODIES for m in MOODS + list(POSES)]
os.makedirs(A.out, exist_ok=True)
for kind, mood in todo:
    sc = scene_setup(); build(kind, mood); camera(sc, kind, mood)
    sc.render.filepath = os.path.abspath(os.path.join(A.out, f"{NAME}_{kind}_{mood}.png"))
    bpy.ops.render.render(write_still=True)
    crop(sc.render.filepath, A.size)
    print("DONE", kind, mood)
