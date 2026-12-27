"""柴柴, a second example: no wings, but ears, a curled tail, markings and a red scarf that becomes a cape when fit."""
COLORS = dict(base=(.72, .27, .055), frail=(.55, .33, .17), light=(.90, .78, .60), accent=(.87, .19, .012), iris=(.22, .075, .02),
              extra={"inner": (.80, .36, .28)})  # more materials, by name
NOSE = "button"
MUZZLE = [((0, -.80, -.29), (.27, .26, .16)), ((0, -.62, -.42), (.36, .32, .18))]


def HEAD_COLOR(x, z, front, k):
    """Light cheeks and muzzle, in one smooth edge. None keeps the base colour."""
    if not front:
        return None
    r = math.sqrt((x / (k.hw * .80)) ** 2 + ((z + k.hh * .62) / (k.hh * .62)) ** 2)
    return mix(COLORS["light"], k.base, smoothstep(.94, 1.02, r))


def head_parts(k):
    """Pointed ears. They hang when the pet is hungry or asleep."""
    H, low = [], k.mood == "hungry" or k.pose == "sleep"
    for s in (-1, 1):
        root = Vector((s * k.hw * .56, 0, k.hz + k.hh * .62))
        tip = root + (Vector((s * .52, -.06, .18)) if low else Vector((s * .20, -.04, .62)))
        mid = (root + tip) / 2 + Vector((s * .05, 0, .04))
        H += tube([root, mid, tip], [.30, .20, .035], "base", flat=.55)
        d = Vector((0, -.13, .02))
        H += tube([root + d, mid + d * .75, tip + d * .3 - (tip - root) * .16], [.17, .11, .02], "inner", flat=.4)
    return H


def body_parts(k):
    # tail: a curl that shows beside the body, on the viewer's left. It drops when hungry
    w = k.bw * .55 + (.30 if k.rnd else 0)
    q = .72 if k.kind == "frail" else 1
    if k.mood == "hungry":
        P = [(0, k.bd * .5, .50), (-w - .35, k.bd * .5 + .30, .34), (-w - .75, .45, .14), (-w - 1.05, .35, .10)]
        R = [.22, .20, .16, .06]
    else:
        P = [(0, k.bd * .5, .55), (-w - .42, k.bd * .5 + .25, .62), (-w - .80, .45, 1.02), (-w - .52, .35, 1.38), (-w - .22, .30, 1.12)]
        R = [.24, .27, .27, .22, .07]
    tube(P, [r * q for r in R], "base")
    ball(P[-1], .13 * q, "light")
    # scarf: a ring at the neck. The round body has no neck
    if k.rnd:
        return
    z, rx, ry = k.sz + .10, k.sx * .92, k.cd * 1.02
    tube([(math.sin(a) * rx, -math.cos(a) * ry, z - .05 * math.cos(a)) for a in [2 * math.pi * i / 12 for i in range(13)]], [.10] * 13, "red", n=60)
    if k.kind == "fit":  # the reward: a cape that spreads behind it
        out = 1.35 if k.mood in ("fired", "happy") else .95
        V, F, n, m = [], [], 24, 14
        for i in range(m + 1):
            v = i / m
            for j in range(n + 1):
                u = j / n * 2 - 1
                V.append((u * (k.sx * .8 + out * v), .42 + .35 * v + .05 * math.cos(u * 12) * v, z + .05 - (z - .30) * v + .22 * v * abs(u)))
        for i in range(m):
            for j in range(n):
                a = i * (n + 1) + j
                F.append((a, a + 1, a + n + 2, a + n + 1))
        obj("cape", V, F, "red")
