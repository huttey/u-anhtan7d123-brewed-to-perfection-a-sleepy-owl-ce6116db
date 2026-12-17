#!/usr/bin/env python3
"""Sleepy owl barista, crooked latte heart. Stdlib hand rasterizer, 2x SS."""
import math, os, struct, sys, zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))

INK   = C("#3a2417")
CREAM = C("#fff3dc")
PAPER = C("#f7e3bd")

def put(x, y, col):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i:i+3] = bytes(col)

def blend(x, y, col, a):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i]   = int(buf[i]   * (1-a) + col[0]*a)
        buf[i+1] = int(buf[i+1] * (1-a) + col[1]*a)
        buf[i+2] = int(buf[i+2] * (1-a) + col[2]*a)

def bbox(x0, y0, x1, y1):
    return (max(0, int(x0*SS)), max(0, int(y0*SS)),
            min(SW-1, int(x1*SS)+1), min(SH-1, int(y1*SS)+1))

def rect(x0, y0, x1, y1, col, a=1.0):
    X0, Y0, X1, Y1 = bbox(x0, y0, x1, y1)
    for y in range(Y0, Y1+1):
        for x in range(X0, X1+1):
            blend(x, y, col, a) if a < 1 else put(x, y, col)

def ellipse(cx, cy, rx, ry, col, rot=0.0, a=1.0):
    r = max(rx, ry)
    X0, Y0, X1, Y1 = bbox(cx-r, cy-r, cx+r, cy+r)
    ca, sa = math.cos(rot), math.sin(rot)
    for y in range(Y0, Y1+1):
        py = y/SS - cy
        for x in range(X0, X1+1):
            px = x/SS - cx
            u = (px*ca + py*sa)/rx; v = (-px*sa + py*ca)/ry
            if u*u + v*v <= 1.0:
                blend(x, y, col, a) if a < 1 else put(x, y, col)

def ring(cx, cy, rx, ry, wdt, col, rot=0.0, a0=0.0, a1=6.2832):
    # stroked ellipse arc, sampled as capsules
    pts = []
    n = 90
    ca, sa = math.cos(rot), math.sin(rot)
    for i in range(n+1):
        t = a0 + (a1-a0)*i/n
        ex, ey = rx*math.cos(t), ry*math.sin(t)
        pts.append((cx + ex*ca - ey*sa, cy + ex*sa + ey*ca))
    polyline(pts, wdt, col)

def polygon(pts, col, a=1.0):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    X0, Y0, X1, Y1 = bbox(min(xs), min(ys), max(xs), max(ys))
    n = len(pts)
    for y in range(Y0, Y1+1):
        py = y/SS
        for x in range(X0, X1+1):
            px = x/SS; inside = False
            j = n-1
            for i in range(n):
                xi, yi = pts[i]; xj, yj = pts[j]
                if (yi > py) != (yj > py) and px < (xj-xi)*(py-yi)/(yj-yi)+xi:
                    inside = not inside
                j = i
            if inside:
                blend(x, y, col, a) if a < 1 else put(x, y, col)

def outline(pts, wdt, col=INK):
    polyline(pts + [pts[0]], wdt, col)

def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx-ax, by-ay
    L = dx*dx + dy*dy
    t = 0 if L == 0 else max(0.0, min(1.0, ((px-ax)*dx+(py-ay)*dy)/L))
    ex, ey = px-(ax+t*dx), py-(ay+t*dy)
    return math.hypot(ex, ey)

def polyline(pts, wdt, col, a=1.0):
    r = wdt/2
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        X0, Y0, X1, Y1 = bbox(min(ax,bx)-r-2, min(ay,by)-r-2, max(ax,bx)+r+2, max(ay,by)+r+2)
        for y in range(Y0, Y1+1):
            py = y/SS
            for x in range(X0, X1+1):
                if seg_dist(x/SS, py, ax, ay, bx, by) <= r:
                    blend(x, y, col, a) if a < 1 else put(x, y, col)

def curve(p0, p1, p2, wdt, col, a=1.0):
    pts = []
    for i in range(41):
        t = i/40
        pts.append(((1-t)**2*p0[0]+2*(1-t)*t*p1[0]+t*t*p2[0],
                    (1-t)**2*p0[1]+2*(1-t)*t*p1[1]+t*t*p2[1]))
    polyline(pts, wdt, col, a)

def rrect(x0, y0, x1, y1, r, col):
    rect(x0+r, y0, x1-r, y1, col); rect(x0, y0+r, x1, y1-r, col)
    for cx, cy in ((x0+r,y0+r),(x1-r,y0+r),(x0+r,y1-r),(x1-r,y1-r)):
        ellipse(cx, cy, r, r, col)

def heart_pts(cx, cy, s, tilt, squash=1.0):
    """Crooked heart: huge left lobe, tiny right lobe, dip shoved right,
    point kicked left. Hand-placed outline, Catmull-Rom smoothed."""
    ctrl = [(0.20,-0.34),(0.46,-0.66),(0.66,-0.48),(0.64,-0.12),
            (0.38,0.30),(-0.30,1.02),(-0.72,0.38),(-1.02,-0.18),
            (-0.88,-0.72),(-0.42,-0.98),(-0.02,-0.78)]
    pts=[]; n=len(ctrl)
    for i in range(n):
        p0,p1,p2,p3=ctrl[i-1],ctrl[i],ctrl[(i+1)%n],ctrl[(i+2)%n]
        for k in range(14):
            t=k/14; t2,t3=t*t,t*t*t
            x=0.5*((2*p1[0])+(-p0[0]+p2[0])*t+(2*p0[0]-5*p1[0]+4*p2[0]-p3[0])*t2+(-p0[0]+3*p1[0]-3*p2[0]+p3[0])*t3)
            y=0.5*((2*p1[1])+(-p0[1]+p2[1])*t+(2*p0[1]-5*p1[1]+4*p2[1]-p3[1])*t2+(-p0[1]+3*p1[1]-3*p2[1]+p3[1])*t3)
            X,Y=x*s,y*s*squash
            ca,sa=math.cos(tilt),math.sin(tilt)
            pts.append((cx+X*ca-Y*sa, cy+X*sa+Y*ca))
    return pts

# ---------------------------------------------------------------- scene
def draw():
    # warm gradient wall
    top, bot = C("#f9e7c4"), C("#eebd8a")
    for y in range(SH):
        t = y/SH
        col = tuple(int(top[i]*(1-t)+bot[i]*t) for i in range(3))
        row = bytes(col) * SW
        buf[y*SW*3:(y+1)*SW*3] = row

    # window arch, left, morning light
    rrect(52, 70, 300, 520, 90, C("#bfe0e8"))
    rrect(52, 70, 300, 520, 90, C("#dff2f2")) if False else None
    ellipse(176, 190, 120, 120, C("#dff2f2"))
    rect(52, 190, 300, 520, C("#cfeaf0"))
    ellipse(120, 150, 46, 46, C("#ffe9a3"))            # sun
    polygon([(60,520),(60,448),(170,398),(292,462),(292,520)], C("#a9cfae"))
    polygon([(60,520),(60,482),(140,446),(230,492),(292,520)], C("#8fbf96"))
    rect(168, 70, 184, 520, C("#8a5a33"))
    rect(52, 285, 300, 301, C("#8a5a33"))
    outline([(52,120),(52,520),(300,520),(300,120)], 12, C("#8a5a33"))
    ring(176, 122, 124, 52, 12, C("#8a5a33"), a0=3.14, a1=6.28)
    # light spill
    polygon([(300,180),(640,420),(640,760),(300,520)], C("#fff0c0"), a=0.20)

    # menu board right (no text: clean glyphs only rule -> shapes)
    rrect(742, 84, 972, 300, 18, C("#4c5b52"))
    outline([(742,84),(972,84),(972,300),(742,300)], 10, C("#8a5a33"))
    ellipse(800, 150, 30, 22, CREAM)                   # chalk mug doodle
    ring(838, 150, 14, 14, 6, CREAM)
    for i, w in enumerate((120, 90, 135, 75)):
        rect(790, 205+i*22, 790+w, 213+i*22, C("#e8e2cc"))
    curve((760,128),(800,105),(845,128), 6, C("#f4c95d"))

    # shelf with jars, right-mid
    rect(700, 392, 980, 408, C("#8a5a33"))
    for x, col, h in ((725,C("#c96f4a"),62),(790,C("#7fa6a0"),78),(862,C("#e0a458"),56),(925,C("#a85846"),70)):
        rrect(x, 392-h, x+44, 392, 10, col)
        rect(x+6, 392-h-12, x+38, 392-h, C("#6b4226"))

    # hanging lamps
    for x in (430, 650):
        polyline([(x,0),(x,86)], 7, INK)
        polygon([(x-58,150),(x+58,150),(x+26,86),(x-26,86)], C("#c65b3f"))
        outline([(x-58,150),(x+58,150),(x+26,86),(x-26,86)], 7)
        ellipse(x, 158, 34, 14, C("#ffd97a"))
        ellipse(x, 210, 90, 55, C("#ffe9a3"), a=0.22)

    # counter
    rect(0, 838, 1024, 1024, C("#9a6538"))
    rect(0, 838, 1024, 868, C("#b57e47"))
    polyline([(0,838),(1024,838)], 9, INK)
    for x in range(60, 1024, 150):
        polyline([(x,900),(x+70,900)], 5, C("#7d5027"))
    ellipse(430, 905, 300, 42, C("#000000"), a=0.14)   # soft shadow
    ellipse(775, 918, 215, 36, C("#000000"), a=0.16)

    # ---------------------------------------------------------- owl
    # tail / feet
    ellipse(300, 862, 62, 24, C("#e08a3c")); ellipse(478, 862, 62, 24, C("#e08a3c"))
    outline([(245,862),(355,862)], 6)
    # body
    ellipse(392, 612, 218, 258, C("#8a5a3b"))
    ring(392, 612, 218, 258, 11, INK)
    # ruffled body feather tufts (spikes around silhouette)
    for ang, ln in ((200,44),(225,52),(255,40),(290,48),(320,42),(345,50)):
        a = math.radians(ang)
        bx, by = 392+205*math.cos(a), 612+245*math.sin(a)
        tx, ty = 392+(205+ln)*math.cos(a+0.12), 612+(245+ln)*math.sin(a+0.12)
        polygon([(bx-22,by),(bx+22,by),(tx,ty)], C("#7a4c2f"))
    # belly
    ellipse(392, 668, 150, 178, C("#f3ddba"))
    for yy in (600, 655, 710, 762):
        for xx in (330, 392, 454):
            ring(xx, yy, 24, 15, 5, C("#d9b98a"), a0=0.15, a1=3.0)

    # apron (dusty teal, obvious) over belly
    apron = [(292,548),(492,548),(528,838),(256,838)]
    polygon(apron, C("#3f7d78")); outline(apron, 10)
    polyline([(318,548),(340,452)], 20, C("#3f7d78"))   # straps
    polyline([(466,548),(444,452)], 20, C("#3f7d78"))
    polyline([(318,548),(340,452)], 5, INK)
    polyline([(466,548),(444,452)], 5, INK)
    rect(256, 560, 528, 592, C("#356b66"))               # waist band
    pocket = [(340,700),(444,700),(432,792),(352,792)]
    polygon(pocket, C("#4c918a")); outline(pocket, 7, C("#2c5551"))
    polyline([(340,726),(444,726)], 5, C("#f4c95d"))     # stitch
    ellipse(392, 640, 30, 22, CREAM)                     # pocket heart badge
    polygon(heart_pts(392, 640, 17, -0.12, 0.95), C("#c65b3f"))

    # left wing resting, right wing reaching to pitcher (drawn later)
    ellipse(196, 640, 62, 150, C("#7a4c2f"), rot=0.35)
    ring(196, 640, 62, 150, 9, INK, rot=0.35)
    for i in range(3):
        curve((172+i*26,560),(160+i*26,660),(185+i*24,745), 6, C("#5f3a22"))

    # head: huge round
    # droopy ear tufts first
    polygon([(238,300),(196,168),(318,224)], C("#7a4c2f")); outline([(238,300),(196,168),(318,224)], 9)
    polygon([(546,300),(632,238),(478,214)], C("#7a4c2f")); outline([(546,300),(632,238),(478,214)], 9)  # flopped tuft
    ellipse(392, 368, 238, 205, C("#96643f"))
    ring(392, 368, 238, 205, 11, INK)
    # ruffled head feathers sticking out
    for ang in (150, 185, 215, 330, 355, 25):
        a = math.radians(ang)
        bx, by = 392+228*math.cos(a), 368+196*math.sin(a)
        tx, ty = 392+272*math.cos(a+0.18), 368+238*math.sin(a+0.18)
        polygon([(bx-26,by-14),(bx+26,by+14),(tx,ty)], C("#7a4c2f"))
    # face disc
    ellipse(392, 392, 188, 158, C("#f7e6c6"))
    ring(392, 392, 188, 158, 7, C("#c99a63"))
    # brow tufts
    curve((262,300),(320,268),(372,296), 13, C("#7a4c2f"))
    curve((424,292),(478,272),(524,306), 13, C("#7a4c2f"))

    # LEFT eye (viewer left): wide, earnest, looking at mug (right-down)
    ellipse(312, 384, 56, 62, C("#ffffff")); ring(312, 384, 56, 62, 8, INK)
    ellipse(330, 402, 27, 30, C("#2b1a10"))
    ellipse(340, 390, 10, 10, C("#ffffff"))
    ellipse(322, 416, 5, 5, C("#ffffff"))
    # RIGHT eye: HALF-SHUT, heavy droopy lid
    ellipse(472, 384, 56, 62, C("#ffffff")); ring(472, 384, 56, 62, 8, INK)
    ellipse(486, 414, 24, 22, C("#2b1a10"))              # pupil peeking low
    ellipse(494, 406, 8, 8, C("#ffffff"))
    # lid covers top ~65%
    lid = [(416,384),(418,340),(448,320),(496,320),(526,344),(528,398),
           (500,420),(448,422),(424,408)]
    polygon(lid, C("#96643f"))
    curve((420,402),(472,430),(526,400), 11, INK)        # heavy lash line
    for x in (448, 478, 506):                            # lashes drooping
        polyline([(x,418),(x-4,438)], 6, INK)
    curve((424,352),(472,330),(522,354), 6, C("#7a4c2f"))  # lid crease

    # beak: small earnest diamond, slightly open proud
    polygon([(392,438),(424,462),(392,496),(360,462)], C("#e08a3c"))
    outline([(392,438),(424,462),(392,496),(360,462)], 7)
    curve((366,464),(392,476),(418,464), 6, C("#a85a1e"))
    # blush
    ellipse(262, 462, 34, 19, C("#f2a18a"), a=0.75)
    ellipse(524, 462, 34, 19, C("#f2a18a"), a=0.75)
    # Zzz drifting from droopy side
    for (zx, zy, s, col) in ((578,268,30,C("#5b7a9e")),(618,214,42,C("#5b7a9e")),(664,150,50,C("#47688c"))):
        polyline([(zx,zy),(zx+s,zy),(zx,zy+s),(zx+s,zy+s)], max(7,s//5), col)

    # right wing reaching out holding pitcher
    ellipse(552, 596, 108, 50, C("#7a4c2f"), rot=-0.38)
    ring(552, 596, 108, 50, 9, INK, rot=-0.38)
    for i in range(3):
        curve((492,572+i*24),(566,548+i*26),(626,532+i*22), 6, C("#5f3a22"))

    # ---------------------------------------------------------- pitcher
    # steel jug tilted toward mug, spout at right-bottom
    jug = [(606,452),(712,420),(742,548),(648,592),(606,540)]
    polygon(jug, C("#c9d2d8")); outline(jug, 10)
    polygon([(606,452),(712,420),(722,472),(618,500)], C("#e8eef2"))  # shine band
    ellipse(659, 438, 56, 20, C("#ffffff"), rot=-0.28)   # milk surface
    ring(659, 438, 56, 20, 7, INK, rot=-0.28)
    ring(600, 505, 34, 52, 13, C("#9fb0ba"))             # handle
    polygon([(712,420),(772,452),(742,500)], C("#c9d2d8"))  # spout
    outline([(712,420),(772,452),(742,500)], 8)
    curve((640,500),(680,540),(700,575), 7, C("#93a7b3"))
    # wing tip gripping handle
    ellipse(606, 540, 36, 28, C("#7a4c2f"), rot=-0.4)
    ring(606, 540, 36, 28, 8, INK, rot=-0.4)

    # milk stream: thick white arc pitcher -> mug
    curve((768,456),(806,552),(796,646), 20, INK)
    curve((768,456),(806,552),(796,646), 13, C("#ffffff"))
    ellipse(796, 652, 30, 11, C("#ffffff"))

    # ---------------------------------------------------------- mug (BIG, foreground right)
    # handle behind body right
    ring(936, 792, 62, 84, 30, C("#c65b3f"))
    ring(936, 792, 62, 84, 30, C("#c65b3f"))
    # saucer
    ellipse(778, 934, 196, 34, C("#f3ddba")); ring(778, 934, 196, 34, 8, INK)
    # body: tapered ceramic
    mug = [(606,672),(950,672),(918,918),(638,918)]
    polygon(mug, C("#d96a4a")); outline(mug, 11)
    polygon([(606,672),(690,672),(672,918),(638,918)], C("#e8845f"))  # light side
    polygon([(630,856),(926,856),(920,886),(636,886)], C("#b84f33"))  # tapered base band
    polygon([(606,672),(950,672),(918,918),(638,918)], C("#000000"), a=0.0)
    # little cream dots on mug
    for x, y in ((700,790),(778,822),(856,790)):
        ellipse(x, y, 15, 15, CREAM)
    # rim + coffee surface ellipse
    ellipse(778, 672, 172, 74, C("#f7e6c6")); ring(778, 672, 172, 74, 10, INK)
    ellipse(778, 672, 152, 62, C("#5a341e"))
    ellipse(778, 672, 152, 62, C("#6f4426"), a=0.55)
    # CROOKED HEART: huge, lopsided, tilted, unmissable
    hp = heart_pts(762, 670, 104, -0.16, squash=0.52)
    polygon(hp, C("#ffffff"))
    outline(hp, 6, C("#e8d9bd"))
    # stray foam blob + drip escaping (gag accent)
    ellipse(902, 690, 20, 9, C("#ffffff"))
    curve((640,690),(632,740),(640,778), 10, C("#ffffff"))
    # steam curls
    for x in (880,):
        curve((x,600),(x-26,548),(x+8,500), 9, C("#ffffff"), a=0.85)
        curve((x+8,500),(x+34,462),(x+4,428), 8, C("#ffffff"), a=0.6)

    # coffee beans on counter
    for x, y, r in ((120,912,-0.5),(168,934,0.4),(540,928,0.2)):
        ellipse(x, y, 26, 17, C("#5a341e"), rot=r)
        curve((x-18,y),(x,y+6),(x+18,y), 5, C("#3a2110"))
    # small croissant left
    ellipse(150, 884, 84, 20, C("#f3ddba")); ring(150, 884, 84, 20, 6, INK)
    ellipse(150, 856, 62, 28, C("#e0a458")); ring(150, 856, 62, 28, 7, INK)
    for x in (120, 150, 180):
        curve((x,834),(x-6,856),(x,878), 6, C("#b57e47"))

def encode(path):
    # box downsample 2x
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in (0, 1):
                base = ((2*y+dy)*SW + 2*x)*3
                r += buf[base] + buf[base+3]
                g += buf[base+1] + buf[base+4]
                b += buf[base+2] + buf[base+5]
            raw += bytes((r//4, g//4, b//4))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("ENTRY_OUT", "/output/entry.png")
    draw()
    encode(out)
