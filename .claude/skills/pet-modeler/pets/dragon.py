"""小龍. A pet file needs COLORS, head_parts(k) and body_parts(k). See ../SKILL.md for what k holds."""
COLORS = dict(base=(.034, .296, .191), frail=(.085, .27, .215), light=(.84, .68, .45), accent=(.87, .19, .012), iris=(.80, .27, .008))
BELLY_LINES = True
FANGS = True


def head_parts(k):
    """Horns and crest. What this returns tilts with the head."""
    hz, hw, hd, hh = k.hz, k.hw, k.hd, k.hh
    H = []
    for s in (-1, 1):
        H += tube([(s * hw * .60, .05, hz + hh * .55), (s * hw * .84, .04, hz + hh * .82), (s * hw * .94, .02, hz + hh * 1.08), (s * hw * .84, 0, hz + hh * 1.33)], [.24, .22, .14, .025], "light")
    for i, a in enumerate((72, 108, 142, 172, 200)):
        r = math.radians(a); q = 1 - i * .1
        H.append(ball((0, -math.cos(r) * hd * 1.0, hz + math.sin(r) * hh * 1.02), (.175 * q, .33 * q, .30 * q), "accent", Matrix.Rotation(math.radians(90 - a), 3, "X")))
    return H


def body_parts(k):
    wings(k)
    tail(k)


def wings(k):
    kind, mood, pose, rnd, T = k.kind, k.mood, k.pose, k.rnd, k.T
    hz, hw, hd, hh, bw, bd, sx, sz = k.hz, k.hw, k.hd, k.hh, k.bw, k.bd, k.sx, k.sz
    rot = {"hungry": -52, "fired": 24, "stuffed": -14, "happy": 26, "waiting": 0}[mood]
    rot = {"sleep": -46, "stretch": 34, "eat": 6, "firedtap": 36, "happytap": 36, "waitingtap": 20, "hungrytap": -30, "stuffedtap": 8}.get(pose, rot)
    if kind == "frail": rot -= 26 if mood != "hungry" else 6
    w = T["wing"] * (1.22 if mood == "fired" else 1)
    bx, by, wz = (bw * .86 if rnd else sx * .62), (.35 if rnd else .30), sz + (.10 if not rnd else .22)
    for s in (-1, 1):
        def W(u, v):
            a = math.radians(rot)
            return Vector((s * (bx + (u * math.cos(a) - v * math.sin(a)) * w), by + .16 * u * w, wz + (u * math.sin(a) + v * math.cos(a)) * w))
        edge = [(0, 0), (.22, .30), (.50, .44), (.86, .24), (1.18, -.18), (.98, -.16), (.80, -.30), (.70, -.56), (.58, -.34), (.42, -.28), (.28, -.42), (.18, -.22)]
        L = spline([(*p, 0) for p in edge] + [(0, 0, 0)], 97)[:-1]
        c = (.50, .04)
        V = []
        for y in (-.018, .018):
            V += [W(p.x, p.y) + Vector((0, y, 0)) for p in L] + [W(*c) + Vector((0, y * 2.2, 0))]
        n = len(L); F = []
        for j in range(n):
            q = (j + 1) % n
            F += [(j, q, n), (n + 1 + q, n + 1 + j, 2 * n + 1), (j, n + 1 + j, n + 1 + q, q)]
        obj("wing", V, F, "accent")
        tube([W(-.1, -.06), W(.22, .30), W(.50, .44), W(.86, .24), W(1.18, -.18)], [.075 * w ** .5, .07 * w ** .5, .062, .05, .018], "base", n=36)
        tube([W(.50, .44), W(.64, .0), W(.70, -.56)], [.05, .036, .014], "base")
        tube([W(.30, .36), W(.30, .0), W(.28, -.42)], [.045, .034, .014], "base")


def tail(k):
    """To the viewer's left, with a flame at its tip."""
    kind, mood, rnd, bw, bd = k.kind, k.mood, k.rnd, k.bw, k.bd
    w = bw * .55
    if mood == "hungry":
        P = [(0, bd * .5, .42), (-w - .30, bd * .5 + .35, .24), (-w - .80, bd * .4 + .25, .12), (-w - 1.22, .30, .07)]
        R = [.34, .27, .16, .035]
    else:
        P = [(0, bd * .5, .46), (-w - .40, bd * .5 + .35, .30), (-w - .92, bd * .4 + .25, .34), (-w - 1.18, .32, .66), (-w - 1.20, .28, .92)]
        R = [.36, .30, .21, .12, .05]
    if rnd: P = [Vector(p) + Vector((-.32, 0, .10)) for p in P]
    if kind == "frail": R = [r * .72 for r in R]
    tube(P, R, "base")
    C = spline(P, 24); Q = [v.x for v in spline([(r, 0, 0) for r in R], 24)]
    for i in (9, 13, 17):
        ball(C[i] + Vector((0, 0, Q[i] * .85)), (.12 * Q[i] / .2, .07, .10 * Q[i] / .2), "accent", seg=24)
    tip = Vector(P[-1])
    if mood == "hungry":
        flame(tip + Vector((-.02, -.03, .06)), .13)
    else:
        flame(tip + Vector((0, -.02, .26)), {"fired": .72, "happy": .58}.get(mood, .52) * (.62 if kind == "frail" else 1))
