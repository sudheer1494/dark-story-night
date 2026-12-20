"""Procedural dark-story art: settings + consistent silhouette characters (cairo).
Every scene renders two layers at canvas size (CW x CH):
  base  - the painted scene (RGB uint8)
  glow  - emissive bits (eyes, grins, lamps) added on top with a pulse
"""
import math, random
import numpy as np, cairocffi as cairo, cv2

CW, CH = 1210, 2150          # canvas (output is 1080x1920 crop with room to zoom)
GROUND = 0.80                # ground line as fraction of CH
GLOW_CTX = None              # cairo context of the current scene's glow layer (settings may draw lamps into it)
FG = {}                      # setting -> foreground painter drawn over the cast (dashboards, counters)

def set_canvas(landscape=False):
    """portrait 9:16 (Shorts) or landscape 16:9 (long-form)."""
    global CW, CH, GROUND
    CW, CH = (2150, 1210) if landscape else (1210, 2150)
    GROUND = 0.82 if landscape else 0.80

PALETTES = {
    "blue":  dict(sky_top=(0.02,0.03,0.07), sky_bot=(0.10,0.14,0.24), accent=(0.55,0.70,1.0), warm=(1.0,0.72,0.35), fog=(0.45,0.55,0.75)),
    "red":   dict(sky_top=(0.05,0.0,0.01),  sky_bot=(0.30,0.04,0.05), accent=(1.0,0.25,0.2),  warm=(1.0,0.55,0.3),  fog=(0.6,0.2,0.2)),
    "green": dict(sky_top=(0.0,0.03,0.02),  sky_bot=(0.08,0.18,0.14), accent=(0.5,1.0,0.7),   warm=(0.9,1.0,0.6),   fog=(0.4,0.6,0.5)),
    "violet":dict(sky_top=(0.03,0.0,0.06),  sky_bot=(0.18,0.08,0.28), accent=(0.8,0.6,1.0),   warm=(1.0,0.7,0.5),   fog=(0.55,0.45,0.7)),
}

def _surf():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, CW, CH)
    return s, cairo.Context(s)

def _to_np(s, alpha=False):
    s.flush()
    a = np.ndarray((CH, CW, 4), np.uint8, buffer=s.get_data()).copy()   # BGRA
    return a if alpha else a[:, :, :3]

# ---------------------------------------------------------------- environment
def sky(c, P, rng, moon=True, stars=True):
    g = cairo.LinearGradient(0, 0, 0, CH * GROUND)
    g.add_color_stop_rgb(0, *P["sky_top"]); g.add_color_stop_rgb(1, *P["sky_bot"])
    c.set_source(g); c.paint()
    if stars:
        for _ in range(140):
            c.set_source_rgba(1, 1, 1, rng.uniform(0.15, 0.7))
            c.arc(rng.uniform(0, CW), rng.uniform(0, CH * 0.55), rng.uniform(0.8, 2.4), 0, 6.3); c.fill()
    if moon:
        mx, my, r = CW * 0.72, CH * 0.20, 95
        rg = cairo.RadialGradient(mx, my, r * 0.8, mx, my, r * 4.5)
        rg.add_color_stop_rgba(0, *P["accent"], 0.35); rg.add_color_stop_rgba(1, *P["accent"], 0)
        c.set_source(rg); c.paint()
        c.set_source_rgb(0.93, 0.92, 0.85); c.arc(mx, my, r, 0, 6.3); c.fill()
        c.set_source_rgba(0.7, 0.7, 0.65, 0.35)
        for dx, dy, rr in [(-25, -20, 18), (30, 15, 24), (-5, 40, 12)]:
            c.arc(mx + dx, my + dy, rr, 0, 6.3); c.fill()

def ground(c, P, y=None):
    y = y or CH * GROUND
    c.set_source_rgb(0.01, 0.01, 0.015)
    c.move_to(0, y + 20)
    for i in range(0, CW + 60, 60):
        c.line_to(i, y + 10 * math.sin(i / 140))
    c.line_to(CW, CH); c.line_to(0, CH); c.close_path(); c.fill()

def tree(c, x, y, h, w, rng, depth=6):
    def br(x, y, ang, ln, wd, d):
        if d == 0 or ln < 6: return
        x2, y2 = x + math.cos(ang) * ln, y + math.sin(ang) * ln
        c.set_line_width(wd); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(x, y); c.line_to(x2, y2); c.stroke()
        for _ in range(2 if d > 2 else 3):
            br(x2, y2, ang + rng.uniform(-0.75, 0.75), ln * rng.uniform(0.6, 0.78), wd * 0.65, d - 1)
    br(x, y, -math.pi / 2 + rng.uniform(-0.08, 0.08), h * 0.38, w, depth)

def forest(c, P, rng, layers=3):
    for L in range(layers):
        k = (L + 1) / layers
        col = [v * (1 - k) * 0.9 + 0.01 for v in P["sky_bot"]]
        c.set_source_rgb(*col)
        for _ in range(9 + L * 2):
            tree(c, rng.uniform(-50, CW + 50), CH * (GROUND - 0.06 + 0.05 * k), CH * (0.35 + 0.25 * k) * rng.uniform(0.8, 1.2), 10 + 14 * k, rng)
    ground(c, P)

def house(c, P, rng, lit=(1, 0, 1), door_open=False):
    gy = CH * GROUND
    x0, x1, top = CW * 0.12, CW * 0.88, CH * 0.42
    c.set_source_rgb(0.015, 0.015, 0.02)
    c.rectangle(x0, top, x1 - x0, gy - top); c.fill()
    c.move_to(x0 - 40, top); c.line_to(CW / 2, top - 260); c.line_to(x1 + 40, top); c.close_path(); c.fill()
    c.rectangle(x1 - 170, top - 230, 60, 150); c.fill()          # chimney
    for i, (wx, wy) in enumerate([(x0 + 70, top + 80), (x1 - 250, top + 80), (CW / 2 - 70, top - 140)]):
        if i < len(lit) and lit[i]:
            g = cairo.RadialGradient(wx + 90, wy + 90, 10, wx + 90, wy + 90, 260)
            g.add_color_stop_rgba(0, *P["warm"], 0.35); g.add_color_stop_rgba(1, *P["warm"], 0)
            c.set_source(g); c.paint()
            c.set_source_rgb(*[v * 0.85 for v in P["warm"]])
        else:
            c.set_source_rgb(0.04, 0.05, 0.07)
        w = 140 if i < 2 else 140
        c.rectangle(wx, wy, w, 170); c.fill()
        c.set_source_rgb(0.015, 0.015, 0.02); c.set_line_width(10)
        c.move_to(wx + w / 2, wy); c.line_to(wx + w / 2, wy + 170); c.move_to(wx, wy + 85); c.line_to(wx + w, wy + 85); c.stroke()
    # door + porch light
    dx, dw, dh = CW / 2 - 85, 170, 330
    c.set_source_rgb(*([v * 0.6 for v in P["warm"]] if door_open else (0.05, 0.04, 0.04)))
    c.rectangle(dx, gy - dh, dw, dh); c.fill()
    g = cairo.RadialGradient(CW / 2, gy - dh - 40, 5, CW / 2, gy - dh - 40, 420)
    g.add_color_stop_rgba(0, *P["warm"], 0.45); g.add_color_stop_rgba(1, *P["warm"], 0)
    c.set_source(g); c.rectangle(0, gy - dh - 400, CW, 900); c.fill()
    # fence
    c.set_source_rgb(0.01, 0.01, 0.01)
    for fx in range(-20, CW, 55):
        if abs(fx - CW / 2) < 160: continue
        c.move_to(fx, gy + 90); c.line_to(fx + 15, gy - 30); c.line_to(fx + 30, gy + 90); c.close_path(); c.fill()
    c.rectangle(0, gy + 10, CW / 2 - 160, 14); c.rectangle(CW / 2 + 160, gy + 10, CW, 14); c.fill()
    ground(c, P)

def room(c, P, rng, door=True, bed=True):
    gy = CH * GROUND
    g = cairo.LinearGradient(0, 0, 0, gy); g.add_color_stop_rgb(0, 0.03, 0.03, 0.04); g.add_color_stop_rgb(1, *[v * 0.5 for v in P["sky_bot"]])
    c.set_source(g); c.paint()
    # window with moonlight
    wx, wy, ww, wh = CW * 0.58, CH * 0.22, 330, 440
    c.set_source_rgb(*P["sky_bot"]); c.rectangle(wx, wy, ww, wh); c.fill()
    c.set_source_rgb(0.9, 0.9, 0.85); c.arc(wx + ww * 0.65, wy + 120, 45, 0, 6.3); c.fill()
    c.set_source_rgb(0.02, 0.02, 0.03); c.set_line_width(14)
    c.rectangle(wx, wy, ww, wh); c.move_to(wx + ww / 2, wy); c.line_to(wx + ww / 2, wy + wh); c.move_to(wx, wy + wh / 2); c.line_to(wx + ww, wy + wh / 2); c.stroke()
    # light shaft
    c.move_to(wx, wy + wh); c.line_to(wx + ww, wy + wh); c.line_to(wx + ww - 120, gy + 200); c.line_to(wx - 420, gy + 200); c.close_path()
    c.set_source_rgba(*P["accent"], 0.10); c.fill()
    # floor
    c.set_source_rgb(0.02, 0.02, 0.025); c.rectangle(0, gy, CW, CH - gy); c.fill()
    if door:
        dx = CW * 0.08
        c.set_source_rgb(0.0, 0.0, 0.0); c.rectangle(dx, gy - 620, 290, 620); c.fill()
        c.set_source_rgb(0.05, 0.05, 0.06)
        c.move_to(dx + 90, gy - 620); c.line_to(dx + 290, gy - 650); c.line_to(dx + 290, gy + 30); c.line_to(dx + 90, gy); c.close_path(); c.fill()
    if bed:
        c.set_source_rgb(0.035, 0.035, 0.045)
        c.rectangle(CW * 0.42, gy - 150, CW * 0.55, 150); c.fill()
        c.rectangle(CW * 0.93, gy - 330, 40, 330); c.fill()
        c.set_source_rgb(0.08, 0.08, 0.1); c.rectangle(CW * 0.44, gy - 185, 200, 60); c.fill()

def hallway(c, P, rng, end_open=True, stairs=False, feet=False):
    vx, vy = CW / 2, CH * 0.47
    gy = CH * GROUND
    c.set_source_rgb(0.02, 0.02, 0.03); c.paint()
    # walls / floor / ceiling planes
    ew, eh = 150, 260
    ex0, ey0, ex1, ey1 = vx - ew / 2, vy - eh / 2, vx + ew / 2, vy + eh / 2
    for pts, col in [([(0, 0), (ex0, ey0), (ex0, ey1), (0, CH)], 0.05), ([(CW, 0), (ex1, ey0), (ex1, ey1), (CW, CH)], 0.045),
                     ([(0, CH), (ex0, ey1), (ex1, ey1), (CW, CH)], 0.035), ([(0, 0), (ex0, ey0), (ex1, ey0), (CW, 0)], 0.03)]:
        c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path()
        c.set_source_rgb(col, col, col * 1.2); c.fill()
    # end doorway
    c.set_source_rgb(*([v * 0.35 for v in P["accent"]] if end_open else (0, 0, 0)))
    c.rectangle(ex0 + 25, ey0 + 40, ew - 50, eh - 40); c.fill()
    if feet:   # light leaking under the end door, two shadows standing behind it
        c.set_source_rgb(*P["warm"]); c.rectangle(ex0 + 25, ey1 - 6, ew - 50, 6); c.fill()
        c.set_source_rgb(0, 0, 0); c.rectangle(ex0 + 45, ey1 - 6, 22, 6); c.rectangle(ex1 - 67, ey1 - 6, 22, 6); c.fill()
        g2 = cairo.LinearGradient(0, ey1, 0, ey1 + 120); g2.add_color_stop_rgba(0, *P["warm"], 0.35); g2.add_color_stop_rgba(1, *P["warm"], 0)
        c.set_source(g2); c.move_to(ex0 + 25, ey1); c.line_to(ex1 - 25, ey1); c.line_to(ex1 + 40, ey1 + 120); c.line_to(ex0 - 40, ey1 + 120); c.close_path(); c.fill()
    # side doors
    for k in [0.25, 0.55]:
        for side in [0, 1]:
            def lerp(a, b, t): return a + (b - a) * t
            xa = lerp(0 if side == 0 else CW, ex0 if side == 0 else ex1, k)
            xb = lerp(0 if side == 0 else CW, ex0 if side == 0 else ex1, k + 0.12)
            ya_t, ya_b = lerp(0, ey0, k) + (CH * 0.18) * (1 - k), lerp(CH, ey1, k)
            yb_t, yb_b = lerp(0, ey0, k + 0.12) + (CH * 0.18) * (1 - k - 0.12), lerp(CH, ey1, k + 0.12)
            c.move_to(xa, ya_t); c.line_to(xb, yb_t); c.line_to(xb, yb_b); c.line_to(xa, ya_b); c.close_path()
            c.set_source_rgb(0.012, 0.012, 0.015); c.fill()
    # ceiling lamp cone
    g = cairo.RadialGradient(vx, CH * 0.30, 5, vx, CH * 0.30, 700)
    g.add_color_stop_rgba(0, *P["warm"], 0.30); g.add_color_stop_rgba(1, *P["warm"], 0)
    c.set_source(g); c.paint()
    if stairs:
        c.set_source_rgb(0.03, 0.03, 0.035)
        for i in range(9):
            y = gy - i * 70; x = CW * 0.15 + i * 45
            c.rectangle(x, y - 70, CW * 0.7 - i * 90, 70); c.fill()
            c.set_source_rgb(0.11 - i * 0.008, 0.10 - i * 0.008, 0.13 - i * 0.008)
        c.set_source_rgb(0, 0, 0); c.rectangle(CW * 0.15 + 9 * 45, gy - 9 * 70 - 260, CW * 0.7 - 9 * 90, 260); c.fill()

def road(c, P, rng):
    sky(c, P, rng, moon=True)
    forest(c, P, rng, layers=2)
    gy, vx = CH * GROUND, CW / 2
    c.set_source_rgb(0.04, 0.04, 0.05)
    c.move_to(vx - 20, gy - 40); c.line_to(vx + 20, gy - 40); c.line_to(CW + 400, CH); c.line_to(-400, CH); c.close_path(); c.fill()
    c.set_source_rgb(0.6, 0.55, 0.3)
    for i in range(8):
        t0, t1 = (i / 8) ** 2, ((i + 0.5) / 8) ** 2
        y0, y1 = gy - 40 + (CH - gy + 40) * t0, gy - 40 + (CH - gy + 40) * t1
        c.move_to(vx - 2 - 10 * t0, y0); c.line_to(vx + 2 + 10 * t0, y0); c.line_to(vx + 2 + 10 * t1, y1); c.line_to(vx - 2 - 10 * t1, y1); c.close_path(); c.fill()
    # streetlight
    lx = CW * 0.18
    c.set_source_rgb(0.01, 0.01, 0.01); c.rectangle(lx, CH * 0.38, 16, gy - CH * 0.38 + 60); c.fill()
    c.rectangle(lx, CH * 0.38, 160, 14); c.fill()
    c.move_to(lx + 160, CH * 0.38 + 14); c.line_to(lx + 520, gy + 120); c.line_to(lx - 200, gy + 120); c.close_path()
    c.set_source_rgba(*P["warm"], 0.12); c.fill()

def _mini_store(c, x, y, w, h, P, chars, chardefs, rng, gray=True):
    """small CCTV view: counter + figures."""
    c.save(); c.rectangle(x, y, w, h); c.clip()
    c.set_source_rgb(0.25, 0.27, 0.25) if gray else c.set_source_rgb(0.1, 0.1, 0.12); c.paint()
    c.set_source_rgb(0.18, 0.19, 0.18); c.rectangle(x, y + h * 0.62, w, h); c.fill()
    for i in range(4):
        c.set_source_rgb(0.2, 0.21, 0.2); c.rectangle(x + w * 0.05 + i * w * 0.24, y + h * 0.15, w * 0.18, h * 0.4); c.fill()
    for ch in chars:
        d = chardefs[ch["id"]]
        person(c, x + w * ch.get("x", 0.5), y + h * 0.95, h * 0.75 * ch.get("s", 1.0) * d.get("height", 1.0), d, None, flip=ch.get("flip", False), col=(0.05, 0.05, 0.05))
    c.set_source_rgb(0.12, 0.12, 0.12); c.rectangle(x, y + h * 0.66, w, h * 0.12); c.fill()   # counter front
    for yy in range(int(y), int(y + h), 6):                                                    # scanlines
        c.set_source_rgba(0, 0, 0, 0.25); c.rectangle(x, yy, w, 2); c.fill()
    c.set_source_rgb(0.9, 0.1, 0.1); c.arc(x + 30, y + 30, 9, 0, 6.3); c.fill()
    c.select_font_face("Anton"); c.set_font_size(h * 0.07); c.set_source_rgb(0.9, 0.9, 0.9)
    c.move_to(x + 48, y + 40); c.show_text("CAM 2  03:17:44"); c.restore()

def store(c, P, rng, monitor=None, chardefs=None):
    gy = CH * GROUND
    c.set_source_rgb(0.05, 0.06, 0.06); c.paint()
    for i in range(3):                                         # fluorescent tubes
        c.set_source_rgb(0.75, 0.85, 0.8); c.rectangle(CW * 0.1 + i * CW * 0.3, CH * 0.12, CW * 0.2, 14); c.fill()
    g = cairo.LinearGradient(0, CH * 0.12, 0, gy); g.add_color_stop_rgba(0, 0.6, 0.8, 0.7, 0.18); g.add_color_stop_rgba(1, 0.6, 0.8, 0.7, 0)
    c.set_source(g); c.paint()
    for i in range(5):                                         # shelves
        sx = i * CW * 0.21 - 20
        c.set_source_rgb(0.03, 0.035, 0.035); c.rectangle(sx, CH * 0.33, CW * 0.17, gy - CH * 0.33); c.fill()
        for j in range(5):
            c.set_source_rgb(0.08 + 0.05 * rng.random(), 0.06, 0.05 + 0.05 * rng.random())
            c.rectangle(sx + 10, CH * 0.35 + j * 170, CW * 0.15, 110); c.fill()
    c.set_source_rgb(0.02, 0.02, 0.02); c.rectangle(0, gy - 40, CW, CH); c.fill()
    if monitor is not None:
        mx, my, mw, mh = CW * 0.60, CH * 0.50, 380, 290
        c.set_source_rgb(0.08, 0.08, 0.08); c.rectangle(mx - 25, my - 25, mw + 50, mh + 50); c.fill()
        _mini_store(c, mx, my, mw, mh, P, monitor, chardefs, rng)

def monitor_close(c, P, rng, monitor, chardefs):
    c.set_source_rgb(0.02, 0.02, 0.02); c.paint()
    x, y, w, h = CW * 0.08, CH * 0.28, CW * 0.84, CH * 0.42
    c.set_source_rgb(0.1, 0.1, 0.1); c.rectangle(x - 50, y - 50, w + 100, h + 100); c.fill()
    _mini_store(c, x, y, w, h, P, monitor or [], chardefs, rng)

def phone(c, P, rng, caller="UNKNOWN", time_txt="3:07", messages=None):
    c.set_source_rgb(0.01, 0.01, 0.015); c.paint()
    x, y, w, h = CW * 0.2, CH * 0.14, CW * 0.6, CH * 0.66
    g = cairo.RadialGradient(CW / 2, CH * 0.45, 50, CW / 2, CH * 0.45, 900)
    g.add_color_stop_rgba(0, *P["accent"], 0.25); g.add_color_stop_rgba(1, *P["accent"], 0); c.set_source(g); c.paint()
    def rr(x, y, w, h, r):
        c.new_sub_path(); c.arc(x + w - r, y + r, r, -1.57, 0); c.arc(x + w - r, y + h - r, r, 0, 1.57); c.arc(x + r, y + h - r, r, 1.57, 3.14); c.arc(x + r, y + r, r, 3.14, 4.71); c.close_path()
    c.set_source_rgb(0.08, 0.08, 0.09); rr(x - 18, y - 18, w + 36, h + 36, 80); c.fill()
    g = cairo.LinearGradient(0, y, 0, y + h); g.add_color_stop_rgb(0, 0.05, 0.07, 0.12); g.add_color_stop_rgb(1, 0.02, 0.02, 0.04)
    c.set_source(g); rr(x, y, w, h, 64); c.fill()
    c.select_font_face("Anton"); c.set_source_rgb(0.9, 0.9, 0.95)
    def ctext(t, yy, size, col=(0.9, 0.9, 0.95)):
        c.set_font_size(size); c.set_source_rgb(*col); e = c.text_extents(t); c.move_to(CW / 2 - e[2] / 2 - e[0], yy); c.show_text(t)
    ctext(time_txt, y + 180, 120)
    if messages:
        yy = y + 300
        for m in messages:
            c.set_font_size(42); e = c.text_extents(m)
            c.set_source_rgb(0.18, 0.2, 0.26); rr(x + 40, yy, min(w - 80, e[2] + 60), 90, 30); c.fill()
            c.set_source_rgb(0.95, 0.95, 0.95); c.move_to(x + 70, yy + 60); c.show_text(m); yy += 120
    else:
        ctext("INCOMING CALL", y + 380, 44, (0.6, 0.65, 0.75))
        ctext(caller, y + 470, 90)
        c.set_source_rgb(0.2, 0.22, 0.28); c.arc(CW / 2, y + 700, 120, 0, 6.3); c.fill()
        person_head(c, CW / 2, y + 700, 120)
        for bx, col in [(CW / 2 - 170, (0.85, 0.15, 0.15)), (CW / 2 + 170, (0.15, 0.75, 0.3))]:
            c.set_source_rgb(*col); c.arc(bx, y + h - 170, 70, 0, 6.3); c.fill()

def person_head(c, x, y, r):
    c.save(); c.arc(x, y, r, 0, 6.3); c.clip()
    c.set_source_rgb(0.35, 0.38, 0.45); c.arc(x, y - r * 0.15, r * 0.38, 0, 6.3); c.fill()
    c.arc(x, y + r * 0.85, r * 0.7, 0, 6.3); c.fill(); c.restore()

def note(c, P, rng, title="RULES", items=()):
    c.set_source_rgb(0.03, 0.025, 0.02); c.paint()
    g = cairo.RadialGradient(CW / 2, CH * 0.4, 50, CW / 2, CH * 0.4, 1000)
    g.add_color_stop_rgba(0, *P["warm"], 0.25); g.add_color_stop_rgba(1, *P["warm"], 0); c.set_source(g); c.paint()
    c.save(); c.translate(CW / 2, CH * 0.45); c.rotate(-0.04)
    w, h = CW * 0.78, CH * 0.6
    c.set_source_rgba(0, 0, 0, 0.5); c.rectangle(-w / 2 + 20, -h / 2 + 25, w, h); c.fill()
    c.set_source_rgb(0.86, 0.82, 0.70); c.rectangle(-w / 2, -h / 2, w, h); c.fill()
    c.set_source_rgba(0.4, 0.5, 0.8, 0.35); c.set_line_width(2)
    for i in range(16):
        yy = -h / 2 + 150 + i * 72; c.move_to(-w / 2, yy); c.line_to(w / 2, yy); c.stroke()
    c.select_font_face("Gelasio", cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
    c.set_source_rgb(0.1, 0.1, 0.15); c.set_font_size(70); c.move_to(-w / 2 + 50, -h / 2 + 120); c.show_text(title)
    c.set_font_size(42); yy = -h / 2 + 210
    for it in items:
        col = (0.6, 0.05, 0.05) if it.startswith("!") else (0.1, 0.1, 0.15)
        it = it.lstrip("!")
        c.set_source_rgb(*col)
        words, line = it.split(), ""
        for wd in words:
            if c.text_extents(line + " " + wd)[2] > w - 110:
                c.move_to(-w / 2 + 50, yy); c.show_text(line.strip()); yy += 72; line = ""
            line += " " + wd
        c.move_to(-w / 2 + 50, yy); c.show_text(line.strip()); yy += 90
    c.restore()

SETTINGS = dict(forest=forest, house=house, room=room, hallway=hallway, road=road, store=store,
                monitor=monitor_close, phone=phone, note=note)

# ---------------------------------------------------------------- characters
def person(c, x, gy, h, d, glow, flip=False, col=(0.0, 0.0, 0.0)):
    """Silhouette figure. d = character definition (kind, build, hair, dress, eyes, grin...)."""
    kind = d.get("kind", "adult")
    s = -1 if flip else 1
    build = d.get("build", 1.0)
    head_r = h * (0.085 if kind == "child" else 0.06 if kind != "entity" else 0.05)
    lean = h * 0.10 * s if kind == "old" else 0
    tilt = d.get("head_tilt", 0.35 if kind == "entity" else 0)
    top = gy - h
    hx, hy = x + lean, top + head_r
    sh_y = hy + head_r + h * 0.035
    hip_y = top + h * (0.55 if kind != "child" else 0.6)
    sw = h * 0.13 * build * (0.7 if kind == "entity" else 1)
    hw = h * 0.09 * build
    c.set_source_rgb(*col)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    # head
    c.save(); c.translate(hx, hy); c.rotate(tilt * s); c.scale(1, 1.15 if kind == "entity" else 1.08)
    c.arc(0, 0, head_r, 0, 6.3); c.restore(); c.fill()
    # hair
    hair = d.get("hair")
    if hair == "long":
        c.move_to(hx - head_r * 1.05, hy); c.curve_to(hx - head_r * 1.4, hy + head_r * 2, hx - sw * 0.9, sh_y + h * 0.1, hx - sw * 0.7, sh_y + h * 0.16)
        c.line_to(hx + sw * 0.7, sh_y + h * 0.16); c.curve_to(hx + sw * 0.9, sh_y + h * 0.1, hx + head_r * 1.4, hy + head_r * 2, hx + head_r * 1.05, hy); c.close_path(); c.fill()
    elif hair == "verylong":
        c.move_to(hx - head_r * 1.1, hy - head_r * 0.2)
        c.curve_to(hx - head_r * 1.6, hy + head_r * 3, hx - sw * 1.05, hip_y - h * 0.1, hx - sw * 0.8, hip_y + h * 0.02)
        c.line_to(hx + sw * 0.8, hip_y + h * 0.02)
        c.curve_to(hx + sw * 1.05, hip_y - h * 0.1, hx + head_r * 1.6, hy + head_r * 3, hx + head_r * 1.1, hy - head_r * 0.2); c.close_path(); c.fill()
    elif hair == "bun":
        c.arc(hx - s * head_r * 0.6, hy - head_r * 0.7, head_r * 0.55, 0, 6.3); c.fill()
    elif hair == "hat":
        c.rectangle(hx - head_r * 1.8, hy - head_r * 0.55, head_r * 3.6, head_r * 0.25); c.fill()
        c.rectangle(hx - head_r * 1.0, hy - head_r * 1.6, head_r * 2.0, head_r * 1.2); c.fill()
    # neck + torso
    c.set_line_width(head_r * 0.7); c.move_to(hx, hy + head_r * 0.6); c.line_to(x + lean * 0.7, sh_y + 5); c.stroke()
    c.move_to(x + lean * 0.7 - sw, sh_y); c.line_to(x + lean * 0.7 + sw, sh_y)
    if d.get("dress"):
        c.line_to(x + hw * 0.9, hip_y - h * 0.08); c.line_to(x + hw * 2.0, top + h * 0.82); c.line_to(x - hw * 2.0, top + h * 0.82); c.line_to(x - hw * 0.9, hip_y - h * 0.08)
    else:
        c.line_to(x + hw, hip_y); c.line_to(x - hw, hip_y)
    c.close_path(); c.fill()
    if d.get("lungi"):
        c.move_to(x - hw * 1.05, hip_y - h * 0.03); c.line_to(x + hw * 1.05, hip_y - h * 0.03)
        c.line_to(x + hw * 1.25, top + h * 0.9); c.line_to(x - hw * 1.25, top + h * 0.9); c.close_path(); c.fill()
    if d.get("towel"):                                   # cloth over one shoulder
        c.move_to(x + sw * 0.2, sh_y - 4); c.line_to(x + sw * 1.1, sh_y - 4); c.line_to(x + sw * 1.05, sh_y + h * 0.17); c.line_to(x + sw * 0.75, sh_y + h * 0.17); c.close_path(); c.fill()
    # legs
    lw = h * (0.055 if kind != "entity" else 0.03) * build
    c.set_line_width(lw)
    for side in [-1, 1]:
        c.move_to(x + side * hw * 0.55, hip_y - 5); c.line_to(x + side * hw * 0.75, gy - lw / 2); c.stroke()
    # arms
    alen = h * (0.62 if kind == "entity" else 0.36)
    aw = h * (0.022 if kind == "entity" else 0.042) * build
    c.set_line_width(aw)
    pose = d.get("pose", "down")
    for side in [-1, 1]:
        ax, ay = x + lean * 0.7 + side * sw * 0.92, sh_y + aw * 0.5
        if pose == "phone" and side == s:
            c.move_to(ax, ay); c.line_to(ax + side * h * 0.05, ay + h * 0.15); c.line_to(hx + side * head_r * 0.9, hy + head_r * 0.3); c.stroke()
        elif kind == "old" and side == s:
            c.move_to(ax, ay); c.line_to(ax + side * h * 0.12, ay + alen * 0.8); c.stroke()
            c.set_line_width(aw * 0.5); c.move_to(ax + side * h * 0.12, ay + alen * 0.8); c.line_to(ax + side * h * 0.16, gy); c.stroke(); c.set_line_width(aw)
        else:
            ex = ax + side * h * (0.07 if kind == "entity" else 0.03)
            c.move_to(ax, ay); c.curve_to(ex, ay + alen * 0.4, ex, ay + alen * 0.7, ax + side * h * 0.02, ay + alen); c.stroke()
            if kind == "entity":                                     # long fingers
                c.set_line_width(aw * 0.35)
                for f in (-1, 0, 1):
                    c.move_to(ax + side * h * 0.02, ay + alen); c.line_to(ax + side * h * (0.02 + 0.012 * f), ay + alen + h * 0.07); c.stroke()
                c.set_line_width(aw)
    # emissive face
    if glow is not None and (d.get("eyes") or d.get("grin")):
        gc = glow
        ecol = d.get("eye_color", (1, 0.9, 0.6))
        gc.save(); gc.translate(hx, hy); gc.rotate(tilt * s)
        if d.get("eyes"):
            gc.set_source_rgb(*ecol)
            for side in [-1, 1]:
                gc.save(); gc.translate(side * head_r * 0.38, -head_r * 0.1); gc.scale(1, 0.55 if kind != "entity" else 1)
                gc.arc(0, 0, head_r * (0.13 if kind != "entity" else 0.18), 0, 6.3); gc.restore(); gc.fill()
        if d.get("grin"):
            gc.set_source_rgb(0.95, 0.95, 0.9); gc.set_line_width(head_r * 0.09)
            gc.move_to(-head_r * 0.85, head_r * 0.2); gc.curve_to(-head_r * 0.4, head_r * 0.75, head_r * 0.4, head_r * 0.75, head_r * 0.85, head_r * 0.2); gc.stroke()
            for k in range(-5, 6):
                tx = k * head_r * 0.14; ty = head_r * (0.22 + 0.42 * (1 - (k / 6) ** 2))
                gc.move_to(tx, ty - head_r * 0.12); gc.line_to(tx, ty + head_r * 0.02); gc.stroke()
        gc.restore()

# ---------------------------------------------------------------- scene render
def render_scene(scene, story, seed=0):
    P = PALETTES[story.get("palette", "blue")]
    chardefs = story["characters"]
    rng = random.Random(seed)
    bs, bc = _surf(); gs, gc = _surf()
    st = scene.get("setting", "forest")
    args = dict(scene.get("args", {}))
    if st in ("store", "monitor"):
        args["monitor"] = scene.get("monitor"); args["chardefs"] = chardefs
    global GLOW_CTX
    GLOW_CTX = gc
    if st in ("forest", "house"): sky(bc, P, rng, moon=scene.get("moon", True))
    SETTINGS[st](bc, P, rng, **args)
    # characters: silhouette mask -> rim light + body (black, or a pale tint for ghosts)
    gy = CH * GROUND
    base = _to_np(bs)
    acc = np.array(P["accent"][::-1]) * 255
    for tinted in (False, True):
        ms, mc = _surf(); tint = None
        for ch in scene.get("chars", []):
            d = dict(chardefs[ch["id"]]); d.update(ch.get("override", {}))
            if bool(d.get("tint")) != tinted: continue
            tint = d.get("tint") or tint
            h = CH * 0.46 * ch.get("s", 1.0) * d.get("height", 1.0)
            person(mc, CW * ch.get("x", 0.5), gy + ch.get("dy", 0) * CH, h, d, gc, flip=ch.get("flip", False), col=(1, 1, 1))
        mask = _to_np(ms, alpha=True)[:, :, 3]
        if not mask.any(): continue
        rim = cv2.GaussianBlur(cv2.dilate(mask, np.ones((9, 9), np.uint8)) - mask, (0, 0), 3)
        m = mask[..., None] / 255.0
        if tinted:
            shade = np.linspace(1.0, 0.55, CH)[:, None, None]                    # lighter at the head
            body = np.array(tint[::-1]) * 255 * shade
            base = (base * (1 - m) + body * m).astype(np.uint8)
            base = cv2.add(base, cv2.GaussianBlur((m * body * 0.5).astype(np.uint8), (0, 0), 18))   # ghostly halo
        else:
            base = (base * (1 - m)).astype(np.uint8)
        base = cv2.add(base, (rim[..., None] / 255.0 * acc * 0.8).astype(np.uint8))
    if st in FG:                                                 # foreground in front of the cast
        fs, fc = _surf(); FG[st](fc, P, rng, **args)
        f = _to_np(fs, alpha=True); a = f[:, :, 3:4] / 255.0
        base = (base * (1 - a) + f[:, :, :3] * 1.0).astype(np.uint8)   # cairo data is premultiplied
    if st == "store" and scene.get("counter", True):            # foreground counter in front of the cast
        y0 = int(CH * GROUND - 330)
        base[y0:] = (base[y0:] * 0.15).astype(np.uint8) + np.array([14, 16, 15], np.uint8)
        base[y0:y0 + 16] = (60, 70, 66)
    glow = _to_np(gs)
    if glow.any():
        glow = cv2.add(glow, cv2.GaussianBlur(glow, (0, 0), 14)); glow = cv2.add(glow, cv2.GaussianBlur(glow, (0, 0), 40))
    # grade: red tint, vignette
    if "sepia" in scene.get("fx", []):
        g = cv2.cvtColor(base, cv2.COLOR_BGR2GRAY).astype(np.float32)
        base = np.clip(np.dstack([g * 0.62, g * 0.86, g * 1.12]) * 1.15 + 8, 0, 255).astype(np.uint8)
    if "red" in scene.get("fx", []):
        base = cv2.addWeighted(base, 0.75, np.full_like(base, (0, 0, 90)), 0.25, 0)
    yy, xx = np.mgrid[0:CH, 0:CW]
    vig = 1 - 0.75 * (((xx - CW / 2) / (CW * 0.75)) ** 2 + ((yy - CH * 0.45) / (CH * 0.62)) ** 2)
    base = (base * np.clip(vig, 0.15, 1)[..., None]).astype(np.uint8)
    return base, glow

def character_sheet(story, path):
    chars = list(story["characters"].items())
    bs, bc = _surf(); gs, gc = _surf()
    P = PALETTES[story.get("palette", "blue")]
    g = cairo.LinearGradient(0, 0, 0, CH); g.add_color_stop_rgb(0, *P["sky_top"]); g.add_color_stop_rgb(1, *P["sky_bot"]); bc.set_source(g); bc.paint()
    n = len(chars)
    ms, mc = _surf()
    for i, (cid, d) in enumerate(chars):
        x = CW * (i + 0.5) / n
        person(mc, x, CH * 0.75, CH * 0.33 * d.get("height", 1.0), d, gc, col=(1, 1, 1))
        bc.select_font_face("Anton"); bc.set_font_size(56); bc.set_source_rgb(0.9, 0.9, 0.9)
        e = bc.text_extents(d.get("name", cid).upper()); bc.move_to(x - e[2] / 2, CH * 0.82); bc.show_text(d.get("name", cid).upper())
        bc.set_font_size(30); bc.set_source_rgb(0.6, 0.6, 0.65)
        e = bc.text_extents(d.get("role", "")); bc.move_to(x - e[2] / 2, CH * 0.86); bc.show_text(d.get("role", ""))
    bc.select_font_face("Anton"); bc.set_font_size(80); bc.set_source_rgb(*P["accent"])
    t = "CAST: " + story["title"].upper(); e = bc.text_extents(t); bc.move_to(CW / 2 - e[2] / 2, CH * 0.12); bc.show_text(t)
    base = _to_np(bs); mask = _to_np(ms, alpha=True)[:, :, 3]
    rim = cv2.GaussianBlur(cv2.dilate(mask, np.ones((9, 9), np.uint8)) - mask, (0, 0), 3)
    base = (base * (1 - mask[..., None] / 255.0)).astype(np.uint8)
    base = cv2.add(base, (rim[..., None] / 255.0 * np.array(P["accent"][::-1]) * 255 * 0.8).astype(np.uint8))
    glow = _to_np(gs); glow = cv2.add(glow, cv2.GaussianBlur(glow, (0, 0), 14))
    cv2.imwrite(path, cv2.resize(cv2.add(base, glow), (1080, 1920)))
