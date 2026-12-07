#!/usr/bin/env python3
"""Build the Astral Age pilot video: 60s vertical 1080x1920, 8 shots.

All visuals are generated procedurally here (numpy + PIL) — no borrowed
footage, art, music or characters. Audio is synthesized in build_audio.py.
Outputs: frames/shot frames, then ffmpeg assembles video.mp4.
"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
FPS = 12
DUR = 60.0
NFRAMES = int(FPS * DUR)          # 720
SHOTS = 8
SHOT_LEN = DUR / SHOTS            # 7.5 s
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frames")
os.makedirs(OUT, exist_ok=True)

FONT_BIG = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def font(sz, bold=False):
    return ImageFont.truetype(FONT_BIG if bold else FONT, sz)

# ---------------------------------------------------------------- helpers
def vgrad(w, h, top, mid, bot):
    """Vertical 3-stop gradient, returns float32 array h x w x 3."""
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top = np.array(top, np.float32); mid = np.array(mid, np.float32); bot = np.array(bot, np.float32)
    upper = top[None, None, :] * (1 - np.clip(t * 2, 0, 1)) + mid[None, None, :] * np.clip(t * 2, 0, 1)
    lower = mid[None, None, :] * (1 - np.clip(t * 2 - 1, 0, 1)) + bot[None, None, :] * np.clip(t * 2 - 1, 0, 1)
    img = np.where(t < 0.5, upper, lower)
    return np.repeat(img, w, axis=1).astype(np.float32)

def add_blob(img, cx, cy, r, color, strength=1.0):
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d2 = ((x - cx) ** 2 + (y - cy) ** 2) / (r * r)
    g = np.exp(-d2 * 2.2)[..., None] * strength
    img += g * np.array(color, np.float32)[None, None, :]

def add_stars(img, rng, n, ymax=None, bright=1.0):
    h, w = img.shape[:2]
    ymax = ymax or h
    xs = rng.integers(0, w, n); ys = rng.integers(0, ymax, n)
    s = rng.random(n) * bright
    for x, y, b in zip(xs, ys, s):
        v = 150 + 105 * b
        img[y, x] = np.clip(img[y, x] + v, 0, 255)
        if b > 0.85 and 0 < x < w - 1 and 0 < y < h - 1:
            img[y, x - 1] += 60; img[y, x + 1] += 60; img[y + 1, x] += 60

def nebula(seed, top, mid, bot, blobs):
    rng = np.random.default_rng(seed)
    img = vgrad(W, H, top, mid, bot)
    for (cx, cy, r, col, st) in blobs:
        add_blob(img, cx, cy, r, col, st)
    add_stars(img, rng, 420)
    # faint horizontal aurora bands
    for _ in range(5):
        y0 = rng.integers(100, H - 100)
        add_blob(img, W // 2, y0, rng.integers(500, 900),
                 (rng.integers(40, 120), rng.integers(30, 90), rng.integers(120, 200)), 0.12)
    return np.clip(img, 0, 255).astype(np.uint8)

def glow_spot(img_arr, cx, cy, r, color, strength=1.0):
    add_blob(img_arr, cx, cy, r, color, strength)

def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

# ------------------------------------------------------------- characters
def draw_traveller(d, x, y, s, rim=(120, 240, 255), cloak=(24, 16, 52), staff=True):
    """Hooded traveller silhouette. (x,y) = top of hood, s = total height px."""
    # cloak body
    d.polygon([(x - 0.13 * s, y + 0.30 * s), (x + 0.13 * s, y + 0.30 * s),
               (x + 0.30 * s, y + 1.00 * s), (x - 0.30 * s, y + 1.00 * s)],
              fill=cloak)
    # hood
    d.ellipse([x - 0.17 * s, y, x + 0.17 * s, y + 0.36 * s], fill=(16, 10, 38))
    # face shadow
    d.ellipse([x - 0.10 * s, y + 0.10 * s, x + 0.10 * s, y + 0.28 * s], fill=(4, 2, 12))
    # glowing eyes
    d.ellipse([x - 0.055 * s, y + 0.175 * s, x - 0.015 * s, y + 0.205 * s], fill=(150, 240, 255))
    d.ellipse([x + 0.015 * s, y + 0.175 * s, x + 0.055 * s, y + 0.205 * s], fill=(150, 240, 255))
    # rim light on right edge of cloak + hood
    d.line([(x + 0.13 * s, y + 0.32 * s), (x + 0.30 * s, y + 0.99 * s)], fill=rim, width=max(3, int(s * 0.012)))
    d.arc([x - 0.17 * s, y, x + 0.17 * s, y + 0.36 * s], start=-50, end=70, fill=rim, width=max(3, int(s * 0.012)))
    if staff:
        sx = x + 0.36 * s
        d.line([(sx, y + 0.05 * s), (sx, y + 1.05 * s)], fill=(70, 60, 110), width=max(4, int(s * 0.014)))
        d.ellipse([sx - 0.05 * s, y - 0.02 * s, sx + 0.05 * s, y + 0.08 * s], fill=(170, 240, 255))
        d.ellipse([sx - 0.09 * s, y - 0.06 * s, sx + 0.09 * s, y + 0.12 * s], outline=(120, 220, 255), width=3)

def draw_sigil(d, cx, cy, r, rot, color=(140, 230, 255), width=4):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=width)
    d.ellipse([cx - r * 0.72, cy - r * 0.72, cx + r * 0.72, cy + r * 0.72], outline=color, width=max(2, width - 1))
    for k in range(8):
        a = math.radians(rot + k * 45)
        x1, y1 = cx + math.cos(a) * r * 0.72, cy + math.sin(a) * r * 0.72
        x2, y2 = cx + math.cos(a) * r, cy + math.sin(a) * r
        d.line([(x1, y1), (x2, y2)], fill=color, width=max(2, width - 1))
        # small triangle at outer end
        tx, ty = cx + math.cos(a) * r * 1.12, cy + math.sin(a) * r * 1.12
        d.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=color)
    # inner star
    pts = []
    for k in range(10):
        rr = r * 0.45 if k % 2 == 0 else r * 0.18
        a = math.radians(rot * 1.5 + k * 36)
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.polygon(pts, outline=color)

def draw_crystal(d, cx, cy, w, h, c1, c2, glow=(150, 220, 255)):
    pts_top = [(cx, cy - h / 2), (cx + w / 2, cy - h * 0.1), (cx, cy + h * 0.15), (cx - w / 2, cy - h * 0.1)]
    pts_bot = [(cx - w / 2, cy - h * 0.1), (cx, cy + h * 0.15), (cx + w / 2, cy - h * 0.1), (cx, cy + h / 2)]
    d.polygon(pts_top, fill=c1)
    d.polygon(pts_bot, fill=c2)
    d.polygon([(cx, cy - h / 2), (cx + w / 2, cy - h * 0.1), (cx, cy + h * 0.15), (cx - w / 2, cy - h * 0.1)],
              outline=glow, width=2)

def chrome_poly(d, pts, base=(200, 210, 235), edge=(255, 255, 255)):
    d.polygon(pts, fill=base)
    d.line(pts + [pts[0]], fill=edge, width=3, joint="curve")

def text_center(d, y, s, fnt, fill, stroke=0, stroke_fill=(0, 0, 0)):
    bbox = d.textbbox((0, 0), s, font=fnt)
    w = bbox[2] - bbox[0]
    d.text(((W - w) / 2 - bbox[0], y), s, font=fnt, fill=fill,
           stroke_width=stroke, stroke_fill=stroke_fill)

# ------------------------------------------------------------------ shots
def shot1(t):
    """Opening: traveller on chrome cliff, nebula + ringed planet, title."""
    img = nebula(11, (8, 4, 40), (70, 20, 110), (20, 6, 50),
                 [(820, 420, 520, (200, 90, 160), 0.85), (200, 900, 600, (60, 120, 220), 0.6),
                  (540, 1500, 700, (150, 60, 140), 0.5)])
    arr = img.astype(np.float32)
    # ringed planet
    glow_spot(arr, 860, 540, 240, (255, 170, 220), 0.7)
    im = to_img(arr)
    d = ImageDraw.Draw(im, "RGBA")
    # planet disc + ring (kept clear of the subtitle at y=320)
    d.ellipse([710, 400, 1010, 700], fill=(235, 190, 220))
    d.ellipse([770, 460, 950, 640], fill=(250, 220, 240))
    for k, a in enumerate([0.35, 0.5, 0.65]):
        d.ellipse([680 - k * 30, 500 - 60, 1040 + k * 30, 560 + 60], outline=(255, 200, 230), width=5)
    # chrome cliff
    d.polygon([(0, 1560), (380, 1420), (760, 1500), (1080, 1400), (1080, 1920), (0, 1920)], fill=(38, 34, 70))
    d.polygon([(0, 1560), (380, 1420), (760, 1500), (1080, 1400), (1080, 1470), (760, 1570), (380, 1490), (0, 1630)],
              fill=(150, 160, 200))
    # traveller, slight bob
    bob = math.sin(t * math.pi * 2) * 6
    draw_traveller(d, 540, 980 + bob, 520)
    # title fades in after t>0.25
    a = max(0, min(1, (t - 0.25) / 0.35))
    if a > 0:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        text_center(od, 180, "ASTRAL AGE", font(120, True), (255, 240, 250, int(255 * a)), stroke=2, stroke_fill=(120, 40, 120, int(200 * a)))
        text_center(od, 320, "A NEW AGE OF STAR MAGIC", font(40), (180, 230, 255, int(255 * a)))
        im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    return im

def shot2(t):
    """Glowing bridge walk: traveller crosses a light bridge over clouds."""
    img = nebula(22, (10, 6, 60), (40, 30, 120), (90, 40, 110),
                 [(300, 400, 500, (120, 80, 220), 0.8), (900, 1200, 600, (220, 90, 140), 0.55)])
    arr = img.astype(np.float32)
    im = to_img(arr)
    d = ImageDraw.Draw(im, "RGBA")
    # cloud sea
    for cx, cy, r in [(200, 1650, 320), (600, 1750, 380), (950, 1620, 300)]:
        d.ellipse([cx - r, cy - r * 0.45, cx + r, cy + r * 0.45], fill=(120, 90, 170, 110))
    # bridge: perspective planks of light
    x0, x1 = 90, 990
    for k in range(9):
        f = k / 8
        y = 1080 + f * 620
        wdt = 60 + f * 260
        d.polygon([(540 - wdt, y), (540 + wdt, y), (540 + wdt + 40, y + 46), (540 - wdt - 40, y + 46)],
                  fill=(90, 200, 235, 200))
    d.line([(90, 1080), (540 - 320, 1700)], fill=(160, 235, 255), width=6)
    d.line([(990, 1080), (540 + 320, 1700)], fill=(160, 235, 255), width=6)
    # sigil under feet, traveller walks left->right
    tx = 300 + t * 480
    ty = 1180 + t * 380
    draw_sigil(d, tx, ty + 260, 150, t * 120, color=(140, 230, 255))
    draw_traveller(d, tx, ty - 260, 460)
    return im

def shot3(t):
    """Close-up: traveller raises hand, sigil forms, crystals float."""
    img = nebula(33, (20, 8, 70), (90, 30, 130), (30, 10, 60),
                 [(540, 500, 600, (230, 110, 180), 0.9), (150, 1400, 500, (70, 140, 230), 0.6)])
    arr = img.astype(np.float32)
    glow_spot(arr, 540, 700, 420, (255, 150, 210), 0.55)
    im = to_img(arr)
    d = ImageDraw.Draw(im, "RGBA")
    # big sigil above hand, grows + rotates
    r = 60 + t * 190
    draw_sigil(d, 700, 640, r, t * 180, color=(160, 235, 255), width=5)
    # floating crystals
    for k, (cx, cy, w, h) in enumerate([(180, 500, 90, 200), (900, 900, 110, 240), (240, 1150, 80, 170), (880, 1400, 95, 210)]):
        yy = cy + math.sin(t * 4 + k * 1.7) * 22
        draw_crystal(d, cx, yy, w, h, (170, 220, 255), (90, 60, 160))
    # traveller large, lower half
    draw_traveller(d, 420, 900, 900)
    # raised arm toward sigil
    d.line([(520, 1080), (660, 700)], fill=(24, 16, 52), width=34)
    d.ellipse([640, 660, 700, 720], fill=(24, 16, 52))
    return im

def shot4(t):
    """Chrome temple with glowing doorway; traveller approaches."""
    img = nebula(44, (6, 4, 44), (50, 22, 100), (16, 8, 44),
                 [(540, 300, 500, (180, 90, 200), 0.8), (100, 1500, 600, (60, 100, 200), 0.5)])
    arr = img.astype(np.float32)
    im = to_img(arr)
    d = ImageDraw.Draw(im, "RGBA")
    # temple: chrome pyramid + columns
    chrome_poly(d, [(240, 1250), (540, 620), (840, 1250)], base=(170, 180, 215), edge=(255, 255, 255))
    chrome_poly(d, [(430, 1250), (540, 900), (650, 1250)], base=(230, 220, 255), edge=(255, 255, 255))
    # glowing doorway
    d.polygon([(470, 1250), (540, 950), (610, 1250)], fill=(120, 240, 255))
    d.polygon([(500, 1250), (540, 1020), (580, 1250)], fill=(230, 255, 255))
    # columns
    for cx in (180, 900):
        d.rectangle([cx - 34, 900, cx + 34, 1560], fill=(150, 160, 205))
        d.rectangle([cx - 52, 860, cx + 52, 900], fill=(210, 215, 240))
    # floor
    d.polygon([(0, 1560), (1080, 1560), (1080, 1920), (0, 1920)], fill=(30, 26, 60))
    d.line([(0, 1560), (1080, 1560)], fill=(160, 230, 255), width=4)
    # light beams from doorway
    for ang in (-24, -12, 0, 12, 24):
        x2 = 540 + math.tan(math.radians(ang)) * 700
        d.line([(540, 1050), (x2, 1750)], fill=(140, 230, 255, 90), width=10)
    # traveller approaching, grows as it nears
    s = 240 + t * 160
    draw_traveller(d, 540, 1560 - s, s)
    return im

def shot5(t):
    """Portal tunnel: concentric chrome rings rush past, traveller flies through."""
    img = nebula(55, (4, 2, 30), (60, 16, 110), (10, 4, 30),
                 [(540, 960, 700, (200, 100, 220), 0.7)])
    arr = img.astype(np.float32)
    im = to_img(arr)
    d = ImageDraw.Draw(im, "RGBA")
    # rushing rings
    for k in range(7):
        f = ((t * 1.6 + k / 7) % 1.0)
        r = 60 + f * 900
        alpha = int(230 * (1 - f))
        col = (150 + int(80 * f), 200, 255, alpha)
        d.ellipse([540 - r, 960 - r * 1.6, 540 + r, 960 + r * 1.6], outline=col, width=max(3, int(4 + f * 14)))
    # centre glow
    d.ellipse([440, 760, 640, 1160], fill=(255, 240, 255))
    d.ellipse([480, 830, 600, 1090], fill=(255, 255, 255))
    # traveller small, centred, arms out (drawn as silhouette)
    s = 260 + math.sin(t * math.pi) * 40
    draw_traveller(d, 540, 960 - s * 0.5, s, staff=False)
    # speed streaks
    rng = random.Random(7)
    for _ in range(26):
        x = rng.randint(0, W); y = rng.randint(0, H)
        ln = rng.randint(40, 160)
        d.line([(x, y), (x, y + ln)], fill=(180, 220, 255, 120), width=3)
    return im

def shot6(t):
    """Floating crystal island; traveller meets the glowing star spirit."""
    img = nebula(66, (8, 6, 50), (70, 30, 120), (24, 10, 60),
                 [(800, 350, 480, (230, 140, 120), 0.7), (200, 1200, 550, (80, 160, 220), 0.6)])
    arr = img.astype(np.float32)
    glow_spot(arr, 700, 700, 380, (255, 210, 140), 0.6)
    im = to_img(arr)
    d = ImageDraw.Draw(im, "RGBA")
    # floating island
    d.polygon([(140, 1350), (940, 1350), (820, 1620), (540, 1780), (260, 1620)], fill=(46, 40, 86))
    d.polygon([(140, 1350), (940, 1350), (900, 1400), (180, 1400)], fill=(120, 200, 150))
    # crystals on island
    for cx, w, h in [(260, 90, 220), (830, 110, 260), (700, 70, 160)]:
        draw_crystal(d, cx, 1350 - h / 2, w, h, (170, 225, 255), (90, 60, 160))
    # star spirit: glowing orb with rays, bobbing
    oy = 660 + math.sin(t * 3) * 18
    for k in range(12):
        a = math.radians(k * 30 + t * 40)
        x2, y2 = 700 + math.cos(a) * 150, oy + math.sin(a) * 150
        d.line([(700, oy), (x2, y2)], fill=(255, 230, 160, 180), width=6)
    d.ellipse([640, oy - 60, 760, oy + 60], fill=(255, 240, 200))
    d.ellipse([665, oy - 35, 735, oy + 35], fill=(255, 255, 255))
    # traveller reaching toward the orb
    draw_traveller(d, 380, 1000, 380)
    d.line([(430, 1120), (620, 760)], fill=(24, 16, 52), width=26)
    return im

def shot7(t):
    """The merge: sigil burst, sky turns to dawn gold."""
    # dawn-shifted nebula
    img = nebula(77, (40, 16, 70), (140, 60, 120), (60, 20, 70),
                 [(540, 700, 700, (255, 170, 120), 0.9), (200, 1500, 600, (255, 120, 160), 0.55)])
    arr = img.astype(np.float32)
    glow_spot(arr, 540, 800, 600, (255, 200, 130), 0.8)
    im = to_img(arr)
    d = ImageDraw.Draw(im, "RGBA")
    # expanding sigil burst
    r = 120 + t * 620
    draw_sigil(d, 540, 800, r, t * 240, color=(255, 230, 170), width=6)
    d.ellipse([540 - r * 0.4, 800 - r * 0.4, 540 + r * 0.4, 800 + r * 0.4], outline=(255, 220, 160), width=5)
    # traveller arms raised, centre bottom
    draw_traveller(d, 540, 1150, 520, rim=(255, 220, 160))
    d.line([(470, 1300), (380, 1080)], fill=(24, 16, 52), width=26)
    d.line([(610, 1300), (700, 1080)], fill=(24, 16, 52), width=26)
    # rising light motes
    rng = random.Random(99)
    for _ in range(40):
        x = rng.randint(60, W - 60); y = rng.randint(200, 1700)
        yy = y - t * 260
        if yy > 100:
            d.ellipse([x - 4, yy - 4, x + 4, yy + 4], fill=(255, 230, 170, 200))
    return im

def shot8(t):
    """Final: traveller on the cliff again, holding the first star; end card."""
    img = nebula(88, (10, 6, 48), (80, 30, 120), (24, 8, 56),
                 [(820, 420, 520, (220, 120, 170), 0.85), (200, 900, 600, (80, 140, 230), 0.6)])
    arr = img.astype(np.float32)
    glow_spot(arr, 540, 900, 500, (255, 210, 150), 0.5)
    im = to_img(arr)
    d = ImageDraw.Draw(im, "RGBA")
    d.ellipse([710, 400, 1010, 700], fill=(235, 190, 220))
    d.ellipse([770, 460, 950, 640], fill=(250, 220, 240))
    for k in range(3):
        d.ellipse([680 - k * 30, 500 - 60, 1040 + k * 30, 560 + 60], outline=(255, 200, 230), width=5)
    d.polygon([(0, 1560), (380, 1420), (760, 1500), (1080, 1400), (1080, 1920), (0, 1920)], fill=(38, 34, 70))
    d.polygon([(0, 1560), (380, 1420), (760, 1500), (1080, 1400), (1080, 1470), (760, 1570), (380, 1490), (0, 1630)],
              fill=(150, 160, 200))
    # traveller holding the star up
    bob = math.sin(t * math.pi * 2) * 5
    draw_traveller(d, 540, 980 + bob, 520, rim=(255, 220, 160), staff=False)
    # glowing star above raised hand
    sx, sy = 700, 820 + bob
    for k in range(8):
        a = math.radians(k * 45 + t * 60)
        x2, y2 = sx + math.cos(a) * 90, sy + math.sin(a) * 90
        d.line([(sx, sy), (x2, y2)], fill=(255, 235, 170), width=6)
    d.ellipse([sx - 42, sy - 42, sx + 42, sy + 42], fill=(255, 245, 210))
    d.ellipse([sx - 24, sy - 24, sx + 24, sy + 24], fill=(255, 255, 255))
    d.line([(620, 1050), (690, 850)], fill=(24, 16, 52), width=26)
    # end card
    a = max(0, min(1, (t - 0.15) / 0.35))
    if a > 0:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        text_center(od, 180, "ASTRAL AGE", font(120, True), (255, 240, 250, int(255 * a)), stroke=2, stroke_fill=(120, 40, 120, int(200 * a)))
        text_center(od, 320, "EPISODE ONE  ·  THE FIRST STAR", font(38), (255, 225, 170, int(255 * a)))
        text_center(od, 1780, "A NEW SERIES  ·  COMING SOON", font(34), (200, 235, 255, int(255 * a)))
        im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    return im

SHOTS_FN = [shot1, shot2, shot3, shot4, shot5, shot6, shot7, shot8]

def main():
    for fi in range(NFRAMES):
        gt = fi / FPS
        si = min(SHOTS - 1, int(gt / SHOT_LEN))
        lt = (gt - si * SHOT_LEN) / SHOT_LEN
        im = SHOTS_FN[si](lt)
        im.save(os.path.join(OUT, f"f{fi:04d}.png"))
        if fi % 60 == 0:
            print(f"frame {fi}/{NFRAMES} (shot {si+1})", flush=True)
    print("DONE", NFRAMES, "frames")

if __name__ == "__main__":
    main()
