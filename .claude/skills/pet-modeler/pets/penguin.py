"""胖胖, a penguin that loves to eat: white face mask, orange beak and feet, a feather tuft, a yellow bib. Fit: a crown and a cape."""
COLORS = dict(base=(.030, .075, .195), frail=(.095, .135, .200), light=(.87, .85, .79), accent=(.92, .27, .012), iris=(.16, .055, .018),
              feet=(.92, .27, .012), toes=(.92, .27, .012), lid=(.55, .62, .72),
              extra={"gold": (.90, .50, .04), "bib": (.93, .60, .08)})
HANDS = "mitten"
MUZZLE = []  # a flat face: the beak is made in head_parts


def HEAD_COLOR(x, z, front, k):
    """A white mask: one lobe round each eye, joined over the cheeks."""
    if not front:
        return None
    eye = math.sqrt(((abs(x) - k.hw * .40) / (k.hw * .45)) ** 2 + ((z - .06) / (k.hh * .66)) ** 2)
    low = math.sqrt((x / (k.hw * .82)) ** 2 + ((z + k.hh * .42) / (k.hh * .50)) ** 2)
    h = max(0, 1 - abs(eye - low) / .25)
    return mix(COLORS["light"], k.base, smoothstep(.97, 1.03, min(eye, low) - h * h * .06))


def head_parts(k):
    H, low = [], k.mood == "hungry" or k.pose == "sleep"
    # beak: short, wide, a little downwards. The engine's mouth opens just under it
    z = k.hz - .20
    y = skin_y(k, 0, z)
    H.append(ball((0, y - .06, z), (.24, .27, .115), "accent", Matrix.Rotation(math.radians(10), 3, "X")))
    top = k.hz + k.hh * .93
    if k.kind == "fit":
        H += crown(k, top)
        return H
    # tuft: stands up when happy, falls to the side when hungry or asleep
    for dx, up, r in ((-.26, .34, .10), (.02, .50, .12), (.28, .36, .10)):
        a = Vector((dx * .3, -.02, top - .03))
        if low:
            a.x -= .10
            q = .5 + (dx + .26)  # hangs over the pet's right side, away from the engine's "z"
            P = [a, a + Vector((-.55 * q, -.10, .20)), a + Vector((-.98 * q, -.16, .02 - .10 * q))]
        else:
            P = [a, a + Vector((dx * .45, 0, up * .6)), a + Vector((dx * 1.25, -.02, up))]
        H += tube(P, [r, r * .85, .02], "base")
    return H


def crown(k, top):
    n, r, V, F = 80, .42, [], []
    z = top - .13
    for rr, rise in ((r, 0), (r * 1.14, 1), (r * 1.06, 1), (r * .92, 0)):
        for j in range(n):
            a = 2 * math.pi * j / n
            spike = 1 - (1 - abs((j / n * 5) % 1 - .5) * 2) ** 1.8
            V.append((math.sin(a) * rr, -math.cos(a) * rr, z + rise * (.24 + .20 * spike)))
    for i in range(3):
        for j in range(n):
            F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
    H = [obj("crown", V, F, "gold")]
    for i in range(5):
        a = 2 * math.pi * i / 5
        H.append(ball((math.sin(a) * r * 1.12, -math.cos(a) * r * 1.12, z + .43), .080, "red", seg=20))
    return H


def body_parts(k):
    tube([(0, k.bd * .6, .50), (0, k.bd + .15, .34), (0, k.bd + .42, .26)], [.24, .17, .04], "base", flat=.6)
    if not k.rnd:
        neck(k)
    if k.kind != "fit":
        bib(k)


def neck(k):
    """A bib for the eater. When fit: a red cape."""
    m = "red" if k.kind == "fit" else "bib"
    z, rx, ry = k.sz + .10, k.sx * .92, k.cd * 1.02
    tube([(math.sin(a) * rx, -math.cos(a) * ry, z - .05 * math.cos(a)) for a in [2 * math.pi * i / 12 for i in range(13)]], [.10] * 13, m, n=60)
    if k.kind == "fit":
        out = 1.35 if k.mood in ("fired", "happy") else .95
        V, F, n, h = [], [], 24, 14
        for i in range(h + 1):
            v = i / h
            for j in range(n + 1):
                u = j / n * 2 - 1
                V.append((u * (k.sx * .8 + out * v), .42 + .35 * v + .05 * math.cos(u * 12) * v, z + .05 - (z - .30) * v + .22 * v * abs(u)))
        for i in range(h):
            for j in range(n):
                a = i * (n + 1) + j
                F.append((a, a + 1, a + n + 2, a + n + 1))
        obj("cape", V, F, "red")


def bib(k):
    """A napkin with a fish on it, laid on the chest."""
    w, L = (.66, .62) if k.rnd else (k.sx * .72, .30 + k.sx * .32)
    zt = k.hz - k.hh * .98 + .02 if k.rnd else k.sz + .06
    V, F, n, m = [], [], 28, 18
    for i in range(m + 1):
        v = i / m
        for j in range(n + 1):
            x = (j / n * 2 - 1) * w * math.sqrt(max(0, 1 - v ** 3))
            z = zt - v * L
            V.append((x, skin_y(k, x, z) - .055, z))
    for i in range(m):
        for j in range(n):
            a = i * (n + 1) + j
            F.append((a, a + 1, a + n + 2, a + n + 1))
    obj("bib", V, F, "bib")
    if k.rnd:  # no neck: the band runs all round the body, low in front
        P = []
        for i in range(25):
            a = 2 * math.pi * i / 24
            z = zt + .12 * (1 - math.cos(a))
            q = [(w * c, d * c) for w, d, c in ((w, d, math.sqrt(max(0, 1 - ((z - c) / h) ** 2)))
                 for w, d, h, c in ((k.bw, k.bd, k.bh, k.bz), (k.cw, k.cd, k.ch, k.cz)))]
            P.append((math.sin(a) * (max(x for x, _ in q) + .02), -math.cos(a) * (max(y for _, y in q) + .02), z))
        tube(P, [.065] * 25, "bib", n=90)
    q, zf = w * .30, zt - L * .48
    fish = lambda x, z: Vector((x, skin_y(k, x, z) - .075, z))
    ball(fish(-q * .25, zf), (q, .03, q * .62), "accent", seg=24)
    tube([fish(q * .5, zf), fish(q * 1.05, zf), fish(q * 1.5, zf)], [q * .12, q * .35, q * .62], "accent", flat=.12)
    ball(fish(-q * .75, zf + q * .14) + Vector((0, -.03, 0)), q * .13, "white", seg=16)
