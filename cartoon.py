#!/usr/bin/env python3
"""islami.ai çizgi film motoru: sahne listesinden (content.json 'sahneler') 9:16 animasyonlu MP4.
Tamamen kodla çizilir (cairo), ücretsiz. Kullanım: python cartoon.py <id> [--no-tts]"""
import asyncio, json, math, random, re, subprocess, sys
from pathlib import Path
import cairocffi as cairo

W, H, FPS = 1080, 1920, 30
ROOT = Path(__file__).parent
OUT = ROOT / "out"
VOICE = "tr-TR-AhmetNeural"
GROUND = 1260      # karakter taban çizgisi
CAP_Y = 1520       # altyazı

def C(h, a=1.0):
    h = h.lstrip("#")
    if len(h) == 8: a = int(h[6:8], 16) / 255
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

def ease(x):
    x = max(0, min(1, x)); return 1 - (1 - x) ** 3

def back(x):
    x = max(0, min(1, x)); c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------------------------------------------------------------- yardımcılar
def fill(g, col): g.set_source_rgba(*C(col) if isinstance(col, str) else col)

def circle(g, x, y, r, col=None, line=None, lw=6):
    g.new_path(); g.arc(x, y, r, 0, 2 * math.pi)
    if col: fill(g, col); g.fill_preserve() if line else g.fill()
    if line: fill(g, line); g.set_line_width(lw); g.stroke()

def ellipse(g, x, y, rx, ry, col=None, line=None, lw=6):
    g.save(); g.translate(x, y); g.scale(rx, ry); g.new_path(); g.arc(0, 0, 1, 0, 2 * math.pi); g.restore()
    if col: fill(g, col); g.fill_preserve() if line else g.fill()
    if line: fill(g, line); g.set_line_width(lw); g.stroke()

def rrect(g, x, y, w, h, r, col=None, line=None, lw=6):
    r = min(r, w / 2, h / 2); g.new_path()
    g.arc(x + w - r, y + r, r, -math.pi / 2, 0); g.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    g.arc(x + r, y + h - r, r, math.pi / 2, math.pi); g.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); g.close_path()
    if col: fill(g, col); g.fill_preserve() if line else g.fill()
    if line: fill(g, line); g.set_line_width(lw); g.stroke()

def poly(g, pts, col=None, line=None, lw=6):
    g.new_path(); g.move_to(*pts[0])
    for p in pts[1:]: g.line_to(*p)
    g.close_path()
    if col: fill(g, col); g.fill_preserve() if line else g.fill()
    if line: g.set_line_join(cairo.LINE_JOIN_ROUND); fill(g, line); g.set_line_width(lw); g.stroke()

def limb(g, x0, y0, x1, y1, col, w=24):
    g.set_line_cap(cairo.LINE_CAP_ROUND)
    for c, ww in (("#1c1c1c", w + 10), (col, w)):
        fill(g, c); g.set_line_width(ww); g.new_path(); g.move_to(x0, y0); g.line_to(x1, y1); g.stroke()

def vgrad(g, y0, y1, c0, c1, x=0, w=W):
    p = cairo.LinearGradient(0, y0, 0, y1); p.add_color_stop_rgba(0, *C(c0)); p.add_color_stop_rgba(1, *C(c1))
    g.set_source(p); g.rectangle(x, y0, w, y1 - y0); g.fill()

# ---------------------------------------------------------------- arka planlar
SKY = {"day": ("#6ec6ff", "#eaf8ff"), "dusk": ("#ff8f5a", "#ffe0a8"), "night": ("#0d1736", "#37467a"),
       "ic": ("#f3e3c7", "#f3e3c7")}

def sky(g, time, t):
    a, b = SKY.get(time, SKY["day"]); vgrad(g, 0, GROUND, a, b)
    if time == "night":
        rnd = random.Random(5)
        for i in range(60):
            circle(g, rnd.random() * W, rnd.random() * 700, rnd.choice([2, 3, 4]), (1, 1, 0.9, 0.5 + 0.5 * math.sin(t * 2 + i)))
        circle(g, 860, 230, 78, "#fff7d1"); circle(g, 890, 210, 70, "#1a2550")
    else:
        sx, sy = (860, 240) if time == "day" else (220, 700)
        for k in range(3): circle(g, sx, sy, 130 - k * 28, (1, 0.95, 0.6, 0.18))
        circle(g, sx, sy, 76, "#fff1a8" if time == "day" else "#ffd27a")
        for i, (cx, cy, s) in enumerate([(200, 220, 1.0), (620, 150, 0.8), (930, 420, 0.7)]):
            x = (cx + t * 12 * (i + 1)) % (W + 400) - 200
            for dx, dy, r in [(0, 0, 60), (60, -20, 75), (130, 0, 60), (65, 20, 55)]:
                circle(g, x + dx * s, cy + dy * s, r * s, (1, 1, 1, 0.92))

def hills(g, col1, col2):
    g.new_path(); g.move_to(0, GROUND - 120)
    for x in range(0, W + 40, 40): g.line_to(x, GROUND - 190 - 60 * math.sin(x / 190))
    g.line_to(W, GROUND); g.line_to(0, GROUND); g.close_path(); fill(g, col1); g.fill()
    g.new_path(); g.move_to(0, GROUND - 60)
    for x in range(0, W + 40, 40): g.line_to(x, GROUND - 100 - 45 * math.sin(x / 130 + 2))
    g.line_to(W, GROUND); g.line_to(0, GROUND); g.close_path(); fill(g, col2); g.fill()

def house(g, x, y, w, h, wall, roof, door="#7a4a2a", snow=False):
    rrect(g, x, y - h, w, h, 6, wall, "#1c1c1c", 5)
    poly(g, [(x - 18, y - h), (x + w / 2, y - h - h * 0.55), (x + w + 18, y - h)], roof, "#1c1c1c", 5)
    if snow: poly(g, [(x - 18, y - h), (x + w / 2, y - h - h * 0.55), (x + w + 18, y - h), (x + w / 2, y - h - 8)], "#ffffff")
    rrect(g, x + w * 0.4, y - h * 0.55, w * 0.2, h * 0.55, 4, door, "#1c1c1c", 4)
    rrect(g, x + w * 0.1, y - h * 0.75, w * 0.2, h * 0.25, 3, "#ffe9a8", "#1c1c1c", 4)

def tree(g, x, y, s=1.0, col="#3f9e4d", snow=False):
    rrect(g, x - 16 * s, y - 150 * s, 32 * s, 150 * s, 6, "#7a4a2a", "#1c1c1c", 5)
    for dx, dy, r in [(0, -210, 90), (-60, -165, 68), (60, -165, 68)]:
        circle(g, x + dx * s, y + dy * s, r * s, "#ffffff" if snow else col, "#1c1c1c", 5)

def ground(g, col, y0=GROUND - 6, band=None):
    g.rectangle(0, y0, W, H - y0); fill(g, col); g.fill()
    if band:
        g.rectangle(0, y0, W, 90); fill(g, band); g.fill()
    p = cairo.LinearGradient(0, y0, 0, H); p.add_color_stop_rgba(0, 0, 0, 0, 0); p.add_color_stop_rgba(1, 0, 0, 0, 0.32)
    g.set_source(p); g.rectangle(0, y0, W, H - y0); g.fill()

def bg_koy(g, time, t, snow=False):
    sky(g, time, t)
    hills(g, "#cfe8f5" if snow else "#7cc576", "#ffffff" if snow else "#5fb35f")
    ground(g, "#f2f6fb" if snow else "#6dbb5a", band="#dfe9f2" if snow else "#c9a56b")
    house(g, 70, GROUND - 40, 220, 170, "#f4e4c1", "#c0583a", snow=snow)
    house(g, 760, GROUND - 40, 250, 190, "#e8d5b0", "#9a4a2f", snow=snow)
    tree(g, 520, GROUND - 40, 1.0, snow=snow); tree(g, 340, GROUND - 40, 0.7, snow=snow)

def bg_sehir(g, time, t):
    sky(g, time, t); ground(g, "#6b6f78", band="#a9acb4")
    cols = ["#d9a066", "#c67b5c", "#e0c28a", "#b5826b", "#cfa97a"]
    for i in range(5):
        x = i * 220 - 20; h = 360 + (i * 97) % 160
        rrect(g, x, GROUND - 40 - h, 205, h, 5, cols[i], "#1c1c1c", 5)
        for r in range(int(h // 90)):
            for c in range(2):
                rrect(g, x + 28 + c * 90, GROUND - 40 - h + 30 + r * 90, 60, 55, 4, "#ffe9a8" if time != "night" or (r + c + i) % 2 else "#33406b", "#1c1c1c", 3)
    for x in range(0, W, 180): rrect(g, x + 40, GROUND + 140, 100, 12, 4, "#f5f5f5")

def bg_ic(g, time, t, tint=("#f3e3c7", "#c9a06a"), deco="window"):
    wall, floor = tint
    g.rectangle(0, 0, W, GROUND - 6); fill(g, wall); g.fill()
    g.rectangle(0, GROUND - 330, W, 330); fill(g, "#00000014"); g.fill()
    g.rectangle(0, GROUND - 6, W, H - GROUND + 6); fill(g, floor); g.fill()
    for x in range(-200, W + 200, 180):
        g.new_path(); g.move_to(x, GROUND - 6); g.line_to(x - 120, H); fill(g, "#00000022"); g.set_line_width(3); g.stroke()
    if deco == "window":
        rrect(g, 380, 260, 320, 380, 10, SKY["night"][1] if time == "night" else "#bfe6ff", "#1c1c1c", 8)
        g.move_to(540, 260); g.line_to(540, 640); g.move_to(380, 450); g.line_to(700, 450); fill(g, "#1c1c1c"); g.set_line_width(8); g.stroke()
        poly(g, [(340, 250), (410, 250), (400, 650), (340, 650)], "#d96b6b", "#1c1c1c", 5)
        poly(g, [(740, 250), (670, 250), (680, 650), (740, 650)], "#d96b6b", "#1c1c1c", 5)
    ellipse(g, 540, GROUND + 190, 420, 70, "#c0504d", "#1c1c1c", 6)
    rrect(g, 70, 340, 170, 220, 8, "#e8c27a", "#1c1c1c", 6); rrect(g, 90, 360, 130, 180, 4, "#7fbf9a")
    rrect(g, 830, 560, 190, 40, 8, "#7a4a2a", "#1c1c1c", 6)

def bg_dukkan(g, time, t):
    bg_ic(g, time, t, ("#e9d2a3", "#b98b5a"), deco=None)
    for r in range(3):
        rrect(g, 60, 280 + r * 210, 960, 24, 6, "#7a4a2a", "#1c1c1c", 5)
        for i in range(8):
            rrect(g, 90 + i * 118, 190 + r * 210, 90, 90, 8, ["#e85d4a", "#f5c542", "#58b36b", "#4a90d9"][(i + r) % 4], "#1c1c1c", 4)
    rrect(g, 0, GROUND - 40, W, 70, 6, "#8c5a35", "#1c1c1c", 6)

def bg_sinif(g, time, t):
    bg_ic(g, time, t, ("#dfe9d8", "#c2a572"), deco=None)
    rrect(g, 150, 230, 780, 380, 12, "#2f5d48", "#7a4a2a", 14)
    g.move_to(230, 340); g.curve_to(320, 280, 420, 400, 520, 330); fill(g, "#ffffffcc"); g.set_line_width(7); g.stroke()
    g.move_to(230, 450); g.line_to(640, 450); g.stroke()

def bg_hastane(g, time, t):
    bg_ic(g, time, t, ("#e6f3f2", "#bcd6d3"), deco=None)
    rrect(g, 440, 250, 200, 200, 20, "#ffffff", "#1c1c1c", 6)
    rrect(g, 520, 280, 40, 140, 6, "#e0463e"); rrect(g, 470, 330, 140, 40, 6, "#e0463e")
    rrect(g, 700, GROUND - 190, 330, 170, 14, "#ffffff", "#1c1c1c", 6)

def bg_cami(g, time, t):
    sky(g, "dusk" if time == "day" else time, t)
    ground(g, "#d9c9a0", band="#cbb88a")
    wall, dome = "#f5ecd5", "#5aa4a8"
    for x in (130, 950):
        rrect(g, x - 40, 330, 80, GROUND - 330, 6, wall, "#1c1c1c", 5)
        poly(g, [(x - 52, 330), (x, 210), (x + 52, 330)], dome, "#1c1c1c", 5); circle(g, x, 195, 14, "#f5c542")
        rrect(g, x - 55, 560, 110, 18, 4, "#d8c8a0", "#1c1c1c", 4)
    rrect(g, 230, 700, 620, GROUND - 700, 6, wall, "#1c1c1c", 5)
    g.new_path(); g.arc(540, 700, 250, math.pi, 0); g.close_path(); fill(g, dome); g.fill_preserve(); fill(g, "#1c1c1c"); g.set_line_width(5); g.stroke()
    circle(g, 540, 428, 16, "#f5c542"); g.move_to(540, 430); g.line_to(540, 400); fill(g, "#f5c542"); g.set_line_width(6); g.stroke()
    for x in (300, 460, 620):
        g.new_path(); g.rectangle(x, 860, 90, GROUND - 860); g.new_path(); g.arc(x + 45, 900, 45, math.pi, 0); g.line_to(x + 90, GROUND - 6); g.line_to(x, GROUND - 6); g.close_path()
        fill(g, "#ffe9a8" if time != "day" else "#a9d7d9"); g.fill_preserve(); fill(g, "#1c1c1c"); g.set_line_width(5); g.stroke()

def bg_tarla(g, time, t):
    sky(g, time, t); hills(g, "#a8d08d", "#8bc34a"); ground(g, "#c8a64b", band="#b38f3a")
    for r in range(6):
        y = GROUND + 30 + r * 90
        for x in range(-20, W + 40, 38):
            sw = 6 * math.sin(t * 2 + x / 60 + r)
            g.move_to(x + r * 11, y); g.line_to(x + r * 11 + sw, y - 70 - r * 6); fill(g, "#e3b93a" if r % 2 else "#d29c2f"); g.set_line_width(10); g.stroke()
    tree(g, 160, GROUND - 20, 0.9)

def bg_col(g, time, t):
    sky(g, time, t); ground(g, "#e8c77f", band="#dcb765")
    for i, (x, r) in enumerate([(200, 380), (760, 460)]):
        g.new_path(); g.arc(x, GROUND, r, math.pi, 0); g.close_path(); fill(g, "#efd391" if i == 0 else "#e0bb6c"); g.fill()
    x0 = 900; g.move_to(x0, GROUND); g.curve_to(x0 + 30, GROUND - 120, x0 - 20, GROUND - 240, x0 + 10, GROUND - 330); fill(g, "#7a4a2a"); g.set_line_width(24); g.stroke()
    for a in (-0.9, -0.3, 0.3, 0.9): limb(g, x0 + 10, GROUND - 330, x0 + 10 + math.sin(a) * 150, GROUND - 330 + 40 - math.cos(a) * 60, "#3f9e4d", 22)

def bg_bahce(g, time, t):
    sky(g, time, t); hills(g, "#9fd99a", "#7cc576"); ground(g, "#6dbb5a", band="#8b5a2b")
    for x in range(0, W, 120):
        rrect(g, x + 20, GROUND - 160, 60, 160, 8, "#f4ead2", "#1c1c1c", 4)
    for i, x in enumerate((130, 330, 720, 930)):
        g.move_to(x, GROUND + 60); g.line_to(x, GROUND - 40); fill(g, "#3f9e4d"); g.set_line_width(8); g.stroke()
        for k in range(5): circle(g, x + math.cos(k * 1.26) * 26, GROUND - 40 + math.sin(k * 1.26) * 26, 15, ["#f27ea9", "#f5c542", "#e85d4a", "#9b7be0"][i % 4], "#1c1c1c", 3)
        circle(g, x, GROUND - 40, 12, "#f5c542", "#1c1c1c", 3)
    tree(g, 540, GROUND - 20, 0.8)

BGS = {"koy": bg_koy, "sehir": bg_sehir, "ic": bg_ic, "dukkan": bg_dukkan, "sinif": bg_sinif, "hastane": bg_hastane,
       "cami": bg_cami, "tarla": bg_tarla, "col": bg_col, "bahce": bg_bahce,
       "kar": lambda g, tm, t: bg_koy(g, tm, t, snow=True)}

# ---------------------------------------------------------------- karakterler
LOOKS = {
    "baba":  dict(skin="#f1c6a0", shirt="#4a79b8", pants="#3d3d4d", mustache="#3a2a20", hat="takke", hatcol="#ffffff"),
    "adam":  dict(skin="#f1c6a0", shirt="#c0623a", pants="#3d3d4d", mustache="#3a2a20"),
    "genc":  dict(skin="#e9b98f", shirt="#4aa36c", pants="#2f3b57", hair="#2b1d14"),
    "dede":  dict(skin="#efc19a", shirt="#7a8a5a", pants="#4a4a4a", beard="#f2f2f2", hat="takke", hatcol="#ffffff", scale=0.97, stoop=1),
    "nine":  dict(skin="#efc19a", dress="#8d5fa8", scarf="#f0eadc", scale=0.95, stoop=1),
    "anne":  dict(skin="#f1c6a0", dress="#d46a8c", scarf="#f4c2d0"),
    "kadin": dict(skin="#e9b98f", dress="#2f8f8a", scarf="#e8e0cf"),
    "cocuk": dict(skin="#f1c6a0", shirt="#e8a23a", pants="#3d5a99", hair="#3a2a20", scale=0.72),
    "kiz":   dict(skin="#f1c6a0", dress="#e86b8a", hair="#3a2a20", braids=1, scale=0.72),
    "doktor": dict(skin="#f1c6a0", shirt="#ffffff", pants="#3d5a99", coat="#ffffff", hair="#3a2a20"),
    "hemsire": dict(skin="#f1c6a0", dress="#ffffff", scarf="#ffffff", scale=0.97),
    "bakkal": dict(skin="#e9b98f", shirt="#e8e0cf", pants="#4a4a4a", apron="#c9573a", mustache="#2b2b2b", hat="kasket", hatcol="#7a7a7a"),
    "firinci": dict(skin="#f1c6a0", shirt="#ffffff", pants="#4a4a4a", apron="#ffffff", hat="firinci", hatcol="#ffffff"),
    "berber": dict(skin="#e9b98f", shirt="#ffffff", pants="#2b2b2b", apron="#3a6ea5", mustache="#2b2b2b", hair="#2b2b2b"),
    "ciftci": dict(skin="#e0aa80", shirt="#b86b3a", pants="#5a4a3a", hat="hasir", hatcol="#e3c36b", mustache="#3a2a20"),
    "tuccar": dict(skin="#d9a070", shirt="#f5f0e0", pants="#f5f0e0", hat="sarik", hatcol="#f5f0e0", beard="#2b2b2b"),
    "hoca":  dict(skin="#efc19a", shirt="#e8e0cf", pants="#e8e0cf", beard="#e8e8e8", hat="takke", hatcol="#ffffff"),
    "ogretmen": dict(skin="#f1c6a0", shirt="#6d4a8f", pants="#3d3d4d", glasses=1, hair="#3a2a20"),
    "ogrenci": dict(skin="#f1c6a0", shirt="#d9534f", pants="#3d5a99", hair="#2b1d14", scale=0.8),
    "muhtar": dict(skin="#e9b98f", shirt="#8a6a4a", pants="#3d3d4d", mustache="#6a6a6a", hat="kasket", hatcol="#4a4a4a", scale=1.0),
    "isci":  dict(skin="#e0aa80", shirt="#e8a23a", pants="#3d5a99", hat="baret", hatcol="#f5c542"),
    "patron": dict(skin="#f1c6a0", shirt="#ffffff", pants="#222222", tie="#a02c2c", hair="#3a3a3a", glasses=1),
    "kedi":  dict(animal="kedi"), "kopek": dict(animal="kopek"),
}

def draw_animal(g, kind, x, y, face, t, flip=1):
    s = 1.0; body = "#d9a05b" if kind == "kopek" else "#8a8a8a"
    g.save(); g.translate(x, y); g.scale(flip, 1)
    ellipse(g, 0, -90, 120, 64, body, "#1c1c1c", 6)
    for lx in (-80, -30, 40, 90): rrect(g, lx - 14, -60, 28, 62, 10, body, "#1c1c1c", 5)
    wag = 18 * math.sin(t * 9)
    limb(g, -110, -110, -170, -190 + wag, body, 18)
    circle(g, 120, -150, 62, body, "#1c1c1c", 6)
    if kind == "kedi": poly(g, [(80, -190), (95, -250), (125, -200)], body, "#1c1c1c", 5); poly(g, [(120, -200), (150, -250), (165, -185)], body, "#1c1c1c", 5)
    else: ellipse(g, 80, -135, 22, 46, "#8b5a2b", "#1c1c1c", 5); ellipse(g, 160, -170, 22, 40, "#8b5a2b", "#1c1c1c", 5)
    circle(g, 108, -160, 9, "#1c1c1c"); circle(g, 144, -160, 9, "#1c1c1c"); circle(g, 160, -140, 9, "#1c1c1c")
    g.restore()

def draw_char(g, spec, x, feet, face="n", pose="i", prop=None, t=0.0, flip=1, k=0.0):
    """k: görünürlük/giriş (0..1). x: merkez, feet: taban."""
    look = LOOKS[spec]
    if look.get("animal"):
        draw_animal(g, look["animal"], x, feet, face, t, flip); return
    sc = look.get("scale", 1.0) * 1.2
    g.save(); g.translate(x, feet); g.scale(sc * flip, sc)
    skin, pants = look["skin"], look.get("pants", "#444")
    bob = 4 * math.sin(t * 3.2 + x) if pose != "w" else 8 * abs(math.sin(t * 7))
    ph = t * 7
    # gölge
    ellipse(g, 0, 4, 120, 22, (0, 0, 0, 0.18))
    # bacaklar
    hip = -150 - bob * 0.3
    if look.get("dress"):
        pass
    for side in (-1, 1):
        sw = math.sin(ph + (0 if side < 0 else math.pi)) * 38 if pose == "w" else 0
        limb(g, side * 28, hip, side * 36 + sw, -22, pants if not look.get("dress") else skin, 24)
        ellipse(g, side * 36 + sw + 10, -12, 32, 15, "#3a2a20", "#1c1c1c", 4)
    # gövde
    ty = hip - 190 + bob * 0.4
    stoop = look.get("stoop", 0) * 14
    if look.get("dress"):
        poly(g, [(-64 - stoop / 2, ty), (64 - stoop / 2, ty), (118, hip + 20), (-118, hip + 20)], look["dress"], "#1c1c1c", 6)
    else:
        rrect(g, -62 - stoop / 2, ty, 124, 200, 34, look.get("shirt", "#888"), "#1c1c1c", 6)
        if look.get("coat"): rrect(g, -62, ty, 124, 200, 34, look["coat"], "#1c1c1c", 6); g.move_to(0, ty + 8); g.line_to(0, ty + 196); fill(g, "#1c1c1c"); g.set_line_width(4); g.stroke()
        if look.get("apron"): rrect(g, -50, ty + 50, 100, 150, 16, look["apron"], "#1c1c1c", 5)
        if look.get("tie"): poly(g, [(0, ty + 8), (-14, ty + 40), (0, ty + 130), (14, ty + 40)], look["tie"], "#1c1c1c", 4)
    # kollar
    shy = ty + 34
    def arm(side, ang_up, ang_fwd):
        ex = side * (62 + 70 * math.sin(ang_up)); ey = shy + 100 * math.cos(ang_up) * (1 if ang_up < 1.6 else -0.6)
        return ex, ey
    prop_hand = None
    if pose == "u" or pose == "c":
        wv = 14 * math.sin(t * 9) if pose == "c" else 0
        for s in (-1, 1): limb(g, s * 58, shy, s * 130, shy - 150 + wv * s, look.get("shirt", look.get("dress", "#888")) if not look.get("dress") else skin, 22); circle(g, s * 134, shy - 160 + wv * s, 18, skin, "#1c1c1c", 4)
    elif pose == "p":
        limb(g, -58, shy, -80, shy + 120, look.get("shirt", skin), 22); circle(g, -82, shy + 132, 17, skin, "#1c1c1c", 4)
        limb(g, 58, shy, 190, shy + 20, look.get("shirt", skin), 22); circle(g, 196, shy + 20, 18, skin, "#1c1c1c", 4)
    elif pose == "h":
        for s in (-1, 1): limb(g, s * 58, shy, s * 40 + 0, shy + 110, look.get("shirt", skin), 22)
        prop_hand = (0, shy + 120)
        for s in (-1, 1): circle(g, s * 30, shy + 118, 17, skin, "#1c1c1c", 4)
    elif pose == "s":
        for s in (-1, 1): limb(g, s * 58, shy, s * 150, shy + 70, look.get("shirt", skin), 22); circle(g, s * 156, shy + 76, 17, skin, "#1c1c1c", 4)
    elif pose == "f":
        limb(g, -58, shy, -80, shy + 120, look.get("shirt", skin), 22)
        limb(g, 58, shy, 40, shy - 120, look.get("shirt", skin), 22); circle(g, 36, shy - 130, 18, skin, "#1c1c1c", 4)
    else:
        sw = math.sin(ph) * 26 if pose == "w" else 5 * math.sin(t * 3)
        for s in (-1, 1):
            e = sw * s; limb(g, s * 58, shy, s * 78 + e * 0.3, shy + 125 + e * 0.2, look.get("shirt", skin) if not look.get("dress") else skin, 22)
            circle(g, s * 80 + e * 0.3, shy + 138 + e * 0.2, 17, skin, "#1c1c1c", 4)
        prop_hand = (84, shy + 140)
    # kafa
    hy = ty - 118 + bob * 0.6 + (0 if not stoop else 10); hx = -stoop / 2
    HR = 126
    if look.get("scarf") and not look.get("hat"):
        circle(g, hx, hy, HR + 20, look["scarf"], "#1c1c1c", 6)
    circle(g, hx - HR + 4, hy + 6, 24, skin, "#1c1c1c", 5); circle(g, hx + HR - 4, hy + 6, 24, skin, "#1c1c1c", 5)
    circle(g, hx, hy, HR, skin, "#1c1c1c", 6)
    if look.get("scarf"):
        g.new_path(); g.arc(hx, hy, HR + 18, math.pi * 0.95, math.pi * 2.05); g.arc_negative(hx, hy - 20, HR - 20, math.pi * 2.0, math.pi * 1.0); g.close_path()
        fill(g, look["scarf"]); g.fill_preserve(); fill(g, "#1c1c1c"); g.set_line_width(6); g.stroke()
        rrect(g, hx - HR - 14, hy + 20, 40, 110, 20, look["scarf"], "#1c1c1c", 5); rrect(g, hx + HR - 26, hy + 20, 40, 110, 20, look["scarf"], "#1c1c1c", 5)
    if look.get("hair") and not look.get("hat") and not look.get("scarf"):
        g.new_path(); g.arc(hx, hy - 6, HR + 4, math.pi * 1.02, math.pi * 1.98); g.close_path(); fill(g, look["hair"]); g.fill()
        if look.get("braids"): limb(g, hx - 110, hy + 20, hx - 126, hy + 130, look["hair"], 26); limb(g, hx + 110, hy + 20, hx + 126, hy + 130, look["hair"], 26)
    # yüz
    ey = hy - 8
    blink = (t % 3.4) < 0.12
    for s in (-1, 1):
        ex = hx + s * 46
        if blink or face in ("l",):
            g.move_to(ex - 20, ey); g.curve_to(ex - 8, ey - 14, ex + 8, ey - 14, ex + 20, ey); fill(g, "#1c1c1c"); g.set_line_width(6); g.stroke()
        else:
            r = 24 if face == "k" else 20
            ellipse(g, ex, ey, r, r + 4, "#ffffff", "#1c1c1c", 4)
            lookx = 4 * math.sin(t * 0.8) + (6 if face == "t" else 0)
            circle(g, ex + lookx, ey + (-4 if face == "t" else 2), 9 if face != "k" else 6, "#1c1c1c")
            circle(g, ex + lookx + 3, ey - 3, 3, "#ffffff")
        by = ey - 46
        if face == "a": limb(g, ex - 18 * s * -1 - 18, by + (10 if s < 0 else -6) * 0, ex + 20, by + 12 * s * -1 * 0, "#1c1c1c", 6);
        elif face in ("s", "w"): g.move_to(ex - 20 * s, by + 14); g.line_to(ex + 20 * s, by - 2); fill(g, "#1c1c1c"); g.set_line_width(7); g.stroke()
        elif face == "k": g.move_to(ex - 18, by - 8); g.line_to(ex + 18, by - 8); fill(g, "#1c1c1c"); g.set_line_width(6); g.stroke()
        else: g.move_to(ex - 18, by + 2); g.curve_to(ex - 6, by - 8, ex + 6, by - 8, ex + 18, by + 2); fill(g, "#1c1c1c"); g.set_line_width(6); g.stroke()
    if face in ("h", "c", "l"):
        ellipse(g, hx - 80, ey + 40, 20, 12, (1, 0.45, 0.45, 0.45)); ellipse(g, hx + 80, ey + 40, 20, 12, (1, 0.45, 0.45, 0.45))
    circle(g, hx, ey + 26, 10, skin, "#1c1c1c", 4)
    my = ey + 62
    if face in ("h", "c"):
        g.new_path(); g.arc(hx, my - 22, 36, 0.15, math.pi - 0.15); fill(g, "#1c1c1c"); g.set_line_width(6); g.stroke()
    elif face == "l":
        g.new_path(); g.arc(hx, my - 18, 40, 0, math.pi); g.close_path(); fill(g, "#7a1f1f"); g.fill_preserve(); fill(g, "#1c1c1c"); g.set_line_width(5); g.stroke()
    elif face in ("s", "w"):
        g.new_path(); g.arc(hx, my + 24, 30, math.pi * 1.15, math.pi * 1.85); fill(g, "#1c1c1c"); g.set_line_width(6); g.stroke()
    elif face == "k":
        ellipse(g, hx, my, 18, 26, "#7a1f1f", "#1c1c1c", 5)
    elif face == "a":
        g.move_to(hx - 28, my + 10); g.line_to(hx + 28, my + 2); fill(g, "#1c1c1c"); g.set_line_width(7); g.stroke()
    elif face == "t":
        g.move_to(hx - 18, my + 6); g.curve_to(hx - 4, my - 2, hx + 10, my + 12, hx + 24, my); fill(g, "#1c1c1c"); g.set_line_width(6); g.stroke()
    else:
        g.move_to(hx - 24, my); g.line_to(hx + 24, my); fill(g, "#1c1c1c"); g.set_line_width(6); g.stroke()
    if face == "w": ellipse(g, hx + 100, hy - 50, 12, 20, "#8fd3ff", "#1c1c1c", 3)
    if look.get("mustache"):
        g.new_path(); g.move_to(hx, my - 24); g.curve_to(hx - 30, my - 40, hx - 60, my - 20, hx - 56, my - 4); g.curve_to(hx - 30, my - 14, hx - 10, my - 10, hx, my - 14); g.close_path()
        fill(g, look["mustache"]); g.fill()
        g.new_path(); g.move_to(hx, my - 24); g.curve_to(hx + 30, my - 40, hx + 60, my - 20, hx + 56, my - 4); g.curve_to(hx + 30, my - 14, hx + 10, my - 10, hx, my - 14); g.close_path(); g.fill()
    if look.get("beard"):
        g.new_path(); g.move_to(hx - 100, my - 40); g.curve_to(hx - 90, my + 120, hx + 90, my + 120, hx + 100, my - 40); g.curve_to(hx + 40, my - 10, hx - 40, my - 10, hx - 100, my - 40); g.close_path()
        fill(g, look["beard"]); g.fill_preserve(); fill(g, "#1c1c1c"); g.set_line_width(5); g.stroke()
        g.move_to(hx - 22, my - 2); g.curve_to(hx - 8, my - 10, hx + 8, my - 10, hx + 22, my - 2); fill(g, "#1c1c1c"); g.set_line_width(5); g.stroke() if face in ("n",) else None
    if look.get("glasses"):
        for s in (-1, 1): circle(g, hx + s * 46, ey, 32, None, "#1c1c1c", 5)
        g.move_to(hx - 14, ey); g.line_to(hx + 14, ey); fill(g, "#1c1c1c"); g.set_line_width(5); g.stroke()
    # şapkalar
    h = look.get("hat"); hc = look.get("hatcol", "#fff")
    if h == "takke":
        g.new_path(); g.arc(hx, hy - 30, HR - 12, math.pi * 1.06, math.pi * 1.94); g.close_path(); fill(g, hc); g.fill_preserve(); fill(g, "#1c1c1c"); g.set_line_width(5); g.stroke()
        for i in range(-3, 4): g.move_to(hx + i * 28, hy - 148 + abs(i) * 6); g.line_to(hx + i * 22, hy - 62); fill(g, "#00000022"); g.set_line_width(3); g.stroke()
    elif h == "kasket":
        g.new_path(); g.arc(hx, hy - 26, HR - 2, math.pi * 1.04, math.pi * 1.96); g.close_path(); fill(g, hc); g.fill_preserve(); fill(g, "#1c1c1c"); g.set_line_width(5); g.stroke()
        rrect(g, hx - 4, hy - 56, 150, 22, 10, hc, "#1c1c1c", 5)
    elif h == "hasir":
        ellipse(g, hx, hy - 78, 190, 34, hc, "#1c1c1c", 5); g.new_path(); g.arc(hx, hy - 82, 96, math.pi, 0); g.close_path(); fill(g, hc); g.fill_preserve(); fill(g, "#1c1c1c"); g.set_line_width(5); g.stroke()
    elif h == "firinci":
        rrect(g, hx - 100, hy - 190, 200, 130, 44, hc, "#1c1c1c", 5)
    elif h == "sarik":
        ellipse(g, hx, hy - 96, 142, 72, hc, "#1c1c1c", 6)
        for i in range(3): g.move_to(hx - 110 + i * 10, hy - 90 + i * 22); g.curve_to(hx - 30, hy - 120 + i * 20, hx + 40, hy - 70 + i * 20, hx + 110 - i * 10, hy - 96 + i * 24); fill(g, "#00000030"); g.set_line_width(4); g.stroke()
    elif h == "baret":
        g.new_path(); g.arc(hx, hy - 40, HR, math.pi * 1.03, math.pi * 1.97); g.close_path(); fill(g, hc); g.fill_preserve(); fill(g, "#1c1c1c"); g.set_line_width(5); g.stroke()
        rrect(g, hx - 140, hy - 62, 280, 20, 10, hc, "#1c1c1c", 5)
    # nesne
    if prop and prop_hand is not None or (prop and pose in ("u", "c", "p")):
        px, py = prop_hand if prop_hand else (0, shy + 100)
        draw_prop(g, prop, px, py, t)
    g.restore()

def draw_prop(g, kind, x, y, t):
    L = "#1c1c1c"
    if kind == "ekmek":
        ellipse(g, x, y - 10, 62, 34, "#d9a05b", L, 5); g.move_to(x - 26, y - 22); g.line_to(x - 12, y - 4); g.move_to(x, y - 26); g.line_to(x + 14, y - 6); g.move_to(x + 26, y - 20); g.line_to(x + 36, y); fill(g, "#b57a35"); g.set_line_width(4); g.stroke()
    elif kind == "para":
        for i in range(3): rrect(g, x - 52 + i * 8, y - 40 - i * 6, 104, 54, 6, "#5fae6b", L, 4); circle(g, x - 44 + i * 8 + 52, y - 13 - i * 6, 14, "#a7e0ae", L, 3)
    elif kind == "cuzdan":
        rrect(g, x - 44, y - 40, 88, 62, 10, "#7a4a2a", L, 5); rrect(g, x + 12, y - 22, 32, 24, 6, "#a8743f", L, 4)
    elif kind == "kitap":
        rrect(g, x - 48, y - 50, 96, 70, 6, "#2f7d6b", L, 5); rrect(g, x - 40, y - 42, 80, 54, 3, "#f4ead2")
    elif kind == "bardak":
        poly(g, [(x - 26, y - 58), (x + 26, y - 58), (x + 20, y + 6), (x - 20, y + 6)], "#cfeeff", L, 5); poly(g, [(x - 23, y - 30), (x + 23, y - 30), (x + 19, y + 3), (x - 19, y + 3)], "#6cc4f0")
    elif kind == "corba":
        g.new_path(); g.arc(x, y - 30, 60, 0, math.pi); g.close_path(); fill(g, "#e8e0cf"); g.fill_preserve(); fill(g, L); g.set_line_width(5); g.stroke(); ellipse(g, x, y - 30, 60, 14, "#e8a23a", L, 4)
        for i in range(3): g.move_to(x - 20 + i * 20, y - 60); g.curve_to(x - 30 + i * 20, y - 90, x - 10 + i * 20, y - 100, x - 20 + i * 20, y - 130 - 8 * math.sin(t * 4 + i)); fill(g, (1, 1, 1, 0.8)); g.set_line_width(6); g.stroke()
    elif kind == "tohum" or kind == "fidan":
        g.move_to(x, y + 6); g.line_to(x, y - 50); fill(g, "#3f9e4d"); g.set_line_width(8); g.stroke()
        ellipse(g, x - 22, y - 56, 24, 12, "#58b36b", L, 3); ellipse(g, x + 22, y - 66, 24, 12, "#58b36b", L, 3)
        ellipse(g, x, y + 10, 36, 14, "#8b5a2b", L, 4)
    elif kind == "saat":
        circle(g, x, y - 30, 42, "#fff6d8", L, 6); g.move_to(x, y - 30); g.line_to(x, y - 58); g.move_to(x, y - 30); g.line_to(x + 22, y - 22); fill(g, L); g.set_line_width(5); g.stroke()
    elif kind == "mektup":
        rrect(g, x - 52, y - 44, 104, 66, 6, "#fff", L, 5); g.move_to(x - 52, y - 44); g.line_to(x, y - 8); g.line_to(x + 52, y - 44); fill(g, L); g.set_line_width(4); g.stroke()
    elif kind == "cicek":
        g.move_to(x, y + 10); g.line_to(x, y - 60); fill(g, "#3f9e4d"); g.set_line_width(7); g.stroke()
        for k in range(6): circle(g, x + math.cos(k * 1.047) * 24, y - 66 + math.sin(k * 1.047) * 24, 15, "#f27ea9", L, 3)
        circle(g, x, y - 66, 13, "#f5c542", L, 3)
    elif kind == "kedi":
        draw_animal(g, "kedi", x, y + 70, "n", t)
    elif kind == "seccade":
        rrect(g, x - 56, y - 36, 112, 56, 6, "#8c2f39", L, 5); rrect(g, x - 40, y - 28, 80, 40, 4, "#c9a24a")
    elif kind == "kus":
        ellipse(g, x, y - 20, 36, 26, "#e8a23a", L, 4); circle(g, x + 28, y - 36, 16, "#e8a23a", L, 4); poly(g, [(x + 42, y - 38), (x + 58, y - 32), (x + 42, y - 28)], "#f08a24", L, 3)
    elif kind == "supurge":
        limb(g, x, y + 50, x + 20, y - 150, "#7a4a2a", 10); poly(g, [(x - 40, y + 40), (x + 40, y + 40), (x + 30, y + 80), (x - 30, y + 80)], "#d9b45a", L, 4)

# ---------------------------------------------------------------- efektler
def draw_fx(g, kind, t, ts):
    if kind == "kalp":
        for i in range(5):
            p = (ts * 0.5 + i / 5) % 1; x = 280 + i * 130 + 30 * math.sin(p * 6 + i); y = 520 - p * 360
            g.save(); g.translate(x, y); g.scale(1 + 0.3 * math.sin(p * 9), 1 + 0.3 * math.sin(p * 9))
            g.move_to(0, 12); g.curve_to(-30, -14, -12, -34, 0, -16); g.curve_to(12, -34, 30, -14, 0, 12); fill(g, (0.95, 0.25, 0.4, 1 - p * 0.9)); g.fill(); g.restore()
    elif kind == "yildiz":
        for i in range(8):
            a = ts * 2 + i * 0.8; x = 540 + math.cos(a) * (180 + i * 14); y = 380 + math.sin(a * 1.2) * 90
            s = 18 + 6 * math.sin(ts * 6 + i)
            poly(g, [(x, y - s), (x + s * 0.3, y - s * 0.3), (x + s, y), (x + s * 0.3, y + s * 0.3), (x, y + s), (x - s * 0.3, y + s * 0.3), (x - s, y), (x - s * 0.3, y - s * 0.3)], (1, 0.88, 0.3, 0.95))
    elif kind == "soru":
        for i, x in enumerate((420, 560, 700)):
            fx = f"?"; g.select_font_face("DejaVu Sans", 0, 1); g.set_font_size(90 + 10 * math.sin(ts * 4 + i)); fill(g, (0.15, 0.15, 0.15, 1)); g.move_to(x, 330 - 18 * abs(math.sin(ts * 3 + i))); g.show_text(fx)
    elif kind == "unlem":
        g.select_font_face("DejaVu Sans", 0, 1); g.set_font_size(170); fill(g, "#e0463e"); g.move_to(500, 360 - 10 * abs(math.sin(ts * 8))); g.show_text("!")
    elif kind == "fikir":
        circle(g, 560, 330 - 8 * math.sin(ts * 4), 54, "#ffe27a", "#1c1c1c", 6); rrect(g, 540, 380 - 8 * math.sin(ts * 4), 40, 34, 8, "#aaa", "#1c1c1c", 5)
        for a in range(8): g.move_to(560 + math.cos(a * 0.785) * 74, 330 + math.sin(a * 0.785) * 74); g.line_to(560 + math.cos(a * 0.785) * 100, 330 + math.sin(a * 0.785) * 100); fill(g, "#ffcc33"); g.set_line_width(7); g.stroke()
    elif kind == "kar":
        rnd = random.Random(3)
        for i in range(70):
            x = (rnd.random() * W + 20 * math.sin(ts + i)) % W; y = (rnd.random() * H + ts * (90 + 60 * rnd.random())) % H
            circle(g, x, y, rnd.choice([4, 6, 8]), (1, 1, 1, 0.9))
    elif kind == "yagmur":
        rnd = random.Random(4)
        for i in range(90):
            x = rnd.random() * W; y = (rnd.random() * H + ts * 900) % H
            g.move_to(x, y); g.line_to(x - 12, y + 40); fill(g, (0.7, 0.85, 1, 0.7)); g.set_line_width(4); g.stroke()
    elif kind == "isik":
        for i in range(7):
            a = -1.2 + i * 0.4
            g.new_path(); g.move_to(540, -40); g.line_to(540 + math.sin(a) * 1500 - 90, 1500); g.line_to(540 + math.sin(a) * 1500 + 90, 1500); g.close_path()
            fill(g, (1, 0.95, 0.6, 0.12 + 0.06 * math.sin(ts * 2 + i))); g.fill()
    elif kind == "para":
        for i in range(6):
            p = (ts * 0.6 + i / 6) % 1; circle(g, 300 + i * 100, 300 + p * 500, 26, "#f5c542", "#1c1c1c", 4)
    elif kind == "dua":
        for i in range(6):
            p = (ts * 0.35 + i / 6) % 1; circle(g, 350 + i * 80 + 20 * math.sin(p * 6), 560 - p * 420, 9, (1, 1, 0.8, 1 - p))
    elif kind == "gozyasi":
        for s in (-1, 1):
            p = (ts * 1.4) % 1; ellipse(g, 540 + s * 58, 480 + p * 90, 9, 14, (0.5, 0.8, 1, 1 - p))

# ---------------------------------------------------------------- altyazı
def caption(g, text, a):
    if not text: return
    g.select_font_face("DejaVu Sans", 0, 1)
    size = 92
    while True:
        g.set_font_size(size); ext = g.text_extents(text)
        if ext[2] < 940 or size < 50: break
        size -= 4
    pop = 1 + 0.12 * (1 - ease(a))
    g.save(); g.translate(W / 2, CAP_Y); g.scale(pop, pop)
    g.move_to(-ext[2] / 2 - ext[0], 0); g.text_path(text)
    fill(g, "#1c1c1c"); g.set_line_width(20); g.set_line_join(cairo.LINE_JOIN_ROUND); g.stroke_preserve()
    fill(g, "#ffffff"); g.fill(); g.restore()

# ---------------------------------------------------------------- sahne
def parse_scene(sc):
    return sc

def render_scene(g, sc, ts, dur):
    """ts: sahne içi zaman, dur: sahne süresi"""
    time = sc.get("zaman", "day"); bg = sc.get("bg", "koy")
    g.save()
    z = 1.0 + 0.05 * (ts / max(dur, 0.1)) * (1 if sc.get("zoom", "in") == "in" else -1)
    pan = sc.get("pan", 0) * (ts / max(dur, 0.1) - 0.5) * 60
    g.translate(W / 2 + pan, 900); g.scale(z, z); g.translate(-W / 2, -900)
    BGS[bg](g, time, ts)
    chars = sc.get("karakterler", [])
    n = len(chars)
    slots = {1: [0.5], 2: [0.30, 0.72], 3: [0.2, 0.5, 0.8], 4: [0.15, 0.38, 0.62, 0.85]}.get(n, [0.5])
    order = sorted(range(n), key=lambda i: LOOKS[chars[i]["k"]].get("animal") is None)
    for i in range(n):
        c = chars[i]
        cx = (c.get("x", slots[i])) * W
        enter = ease((ts - 0.04 * i) / 0.55)
        edge = -260 if cx < W / 2 else W + 260
        x = cx + (edge - cx) * (1 - enter) if c.get("gir", 1) else cx
        pose = c.get("poz", "i"); face = c.get("y", "n")
        if enter < 0.95 and c.get("gir", 1) and pose == "i": pose = "w"
        flip = c.get("yon", 1 if cx < W / 2 else -1) if n > 1 else c.get("yon", 1)
        g.save()
        feet = GROUND + c.get("z", 0)
        draw_char(g, c["k"], x, feet, face, pose, c.get("nesne"), ts, flip)
        g.restore()
    for fxk in sc.get("fx", []):
        draw_fx(g, fxk, ts, ts)
    g.restore()
    if time == "night" and bg not in ("ic",):
        pass

def split_words(text, maxc=17):
    words = text.split(); chunks, cur = [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > maxc: chunks.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
        if cur.endswith((".", "?", "!", ":")) and len(cur) > 6: chunks.append(cur); cur = ""
    if cur: chunks.append(cur)
    return chunks

# ---------------------------------------------------------------- üretim
async def tts(text, path):
    import edge_tts
    await edge_tts.Communicate(text, VOICE, rate="-8%").save(str(path))

def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return float(r.stdout.strip())

def load(item_id):
    for it in json.loads((ROOT / "content.json").read_text(encoding="utf-8")):
        if it["id"] == item_id: return it
    sys.exit(f"içerik yok: {item_id}")

def build(item, no_tts=False, only_frames=None):
    OUT.mkdir(exist_ok=True)
    tmp = OUT / f"_{item['id']}"; tmp.mkdir(exist_ok=True)
    scenes = item["sahneler"]; durs = []; auds = []
    for i, sc in enumerate(scenes):
        a = tmp / f"s{i}.mp3"
        if no_tts:
            d = 0.07 * len(sc["metin"]) + 0.2
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{d:.2f}", str(a)], check=True)
        else:
            if not a.exists(): asyncio.run(tts(sc["metin"], a))
        auds.append(a); durs.append(duration(a))
    PAD = 0.35
    sdur = [d + PAD + (0.4 if i == 0 else 0) for i, d in enumerate(durs)]
    total = sum(sdur) + 0.5
    # ses
    voice = tmp / "voice.wav"
    inputs, fc = [], []
    for i, a in enumerate(auds):
        inputs += ["-i", str(a)]
        lead = 0.4 if i == 0 else 0
        fc.append(f"[{i}:a]adelay={int(lead*1000)}|{int(lead*1000)},apad=pad_dur={PAD}[a{i}]")
    fc.append("".join(f"[a{i}]" for i in range(len(auds))) + f"concat=n={len(auds)}:v=0:a=1,apad=pad_dur=0.5[o]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[o]", "-ar", "44100", str(voice)], check=True)
    # kareler
    video = tmp / "v.mp4"
    nf = int(total * FPS)
    starts = [sum(sdur[:i]) for i in range(len(sdur))]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); g = cairo.Context(surf)
    if only_frames is None:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", str(video)], stdin=subprocess.PIPE)
    frames = range(nf) if only_frames is None else only_frames
    for n in frames:
        t = n / FPS
        si = max(i for i, s in enumerate(starts) if s <= t) if t >= 0 else 0
        sc = scenes[si]; ts = t - starts[si]
        g.set_source_rgb(1, 1, 1); g.paint()
        render_scene(g, sc, ts, sdur[si])
        # altyazı (sese oranla)
        lead = 0.4 if si == 0 else 0
        sp = max(0.01, durs[si]); u = (ts - lead) / sp
        if 0 <= u <= 1:
            chunks = split_words(sc["metin"]); wts = [len(c) + 2 for c in chunks]; acc = 0; tot = sum(wts)
            for c, w in zip(chunks, wts):
                if u < (acc + w) / tot:
                    caption(g, c, ((u * tot - acc) * sp / tot * 0 + (u - acc / tot) * sp) * 5); break
                acc += w
        # geçiş
        if ts < 0.22 and si > 0:
            g.set_source_rgba(1, 0.96, 0.85, 0.85 * (1 - ts / 0.22)); g.paint()
        if si == len(scenes) - 1 and t > total - 0.45:
            g.set_source_rgba(0, 0, 0, (t - (total - 0.45)) / 0.45); g.paint()
        g.select_font_face("DejaVu Sans", 0, 1); g.set_font_size(34); fill(g, (1, 1, 1, 0.75)); g.move_to(W / 2 - 110, 1745); g.show_text("@islamii.ai")
        if si == 0 and ts < 3.0 and item.get("tur") == "hikaye":
            g.set_font_size(36); fill(g, (1, 1, 1, 0.85 * min(1, (3.0 - ts))));
            g.move_to(W / 2 - 150, 1810); g.show_text("kurgusal hikâye")
        surf.flush()
        if only_frames is None: ff.stdin.write(bytes(surf.get_data()))
        else: surf.write_to_png(str(tmp / f"f{n}.png"))
    if only_frames is not None: return tmp
    ff.stdin.close(); ff.wait()
    # birleştir
    musics = sorted((ROOT / "assets/music").glob("*.mp3"))
    final = OUT / f"{item['id']}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(voice)]
    if musics:
        cmd += ["-stream_loop", "-1", "-i", str(random.choice(musics)),
                "-filter_complex", "[2:a]volume=0.12[m];[1:a][m]amix=inputs=2:duration=first:dropout_transition=0[a]", "-map", "0:v", "-map", "[a]"]
    else:
        cmd += ["-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "copy", "-c:a", "aac", "-shortest", str(final)]
    subprocess.run(cmd, check=True)
    (OUT / f"{item['id']}.txt").write_text(f"{item['metin']}\n\n#islami #hikaye #ibret #dua", encoding="utf-8")
    for f in tmp.glob("*"): f.unlink()
    tmp.rmdir()
    print("hazır:", final, f"{total:.1f}s")

if __name__ == "__main__":
    it = load(sys.argv[1])
    if "--frames" in sys.argv:
        idx = sys.argv.index("--frames"); fr = [int(x) for x in sys.argv[idx + 1].split(",")]
        print(build(it, True, fr))
    else:
        build(it, "--no-tts" in sys.argv)
