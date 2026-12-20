"""Indian highway / folklore settings for long-form stories (The Banyan Road).
Registered into art.SETTINGS / art.FG on import. All coordinates are relative to the canvas,
so they work in 16:9 and 9:16."""
import math
import cairocffi as cairo
import art
from art import sky, ground

def W(): return art.CW
def H(): return art.CH
def GY(): return art.CH * art.GROUND

def _glow_dot(x, y, r, col, a=1.0):
    g = art.GLOW_CTX
    if g is None: return
    g.set_source_rgba(*col, a); g.arc(x, y, r, 0, 6.3); g.fill()

def _text(c, t, x, y, size, col, font="Anton", center=True):
    c.select_font_face(font); c.set_font_size(size); c.set_source_rgb(*col)
    e = c.text_extents(t); c.move_to(x - (e[2] / 2 + e[0] if center else 0), y); c.show_text(t)

# --------------------------------------------------------------- the banyan tree
def _banyan_tree(c, P, rng, tx, scale=1.0, threads=True):
    gy = GY(); h = H() * 0.62 * scale
    dark = (0.008, 0.01, 0.012)
    c.set_source_rgb(*dark)
    # canopy
    for _ in range(70):
        cx = tx + rng.uniform(-0.38, 0.38) * W() * scale
        cy = gy - h + rng.uniform(-0.05, 0.22) * H() * scale
        c.arc(cx, cy, rng.uniform(0.05, 0.11) * H() * scale, 0, 6.3); c.fill()
    # trunk (several fused stems)
    for k in (-1, 0, 1):
        bw = W() * 0.05 * scale
        c.move_to(tx + k * bw * 0.9 - bw, gy + 10); c.curve_to(tx + k * bw * 0.5 - bw * 0.4, gy - h * 0.4, tx + k * bw * 0.4, gy - h * 0.6, tx + k * bw * 1.6, gy - h * 0.82)
        c.line_to(tx + k * bw * 1.6 + bw * 0.5, gy - h * 0.8); c.curve_to(tx + k * bw * 0.6 + bw * 0.4, gy - h * 0.5, tx + k * bw * 0.8 + bw * 0.5, gy - h * 0.3, tx + k * bw * 0.9 + bw, gy + 10)
        c.close_path(); c.fill()
    # hanging aerial roots
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for _ in range(int(90 * scale)):
        rx = tx + rng.uniform(-0.36, 0.36) * W() * scale
        ry = gy - h + rng.uniform(0.12, 0.26) * H() * scale
        ln = rng.uniform(0.1, 0.55) * h
        c.set_line_width(rng.uniform(1.5, 5) * scale)
        c.move_to(rx, ry); c.curve_to(rx + rng.uniform(-12, 12), ry + ln * 0.4, rx + rng.uniform(-18, 18), ry + ln * 0.7, rx + rng.uniform(-10, 10), ry + ln); c.stroke()
    if threads:                                               # red sacred threads around the trunk
        for i in range(4):
            y = gy - h * (0.18 + i * 0.035)
            c.set_source_rgb(0.55, 0.04, 0.05); c.set_line_width(5 * scale)
            c.move_to(tx - W() * 0.085 * scale, y); c.curve_to(tx - W() * 0.03 * scale, y + 14, tx + W() * 0.03 * scale, y + 14, tx + W() * 0.09 * scale, y); c.stroke()

def _hwy(c, P, curve=True):
    gy = GY()
    c.set_source_rgb(0.035, 0.035, 0.042)
    c.move_to(-10, H()); c.line_to(W() * 0.38, gy - 6); c.line_to(W() * 0.5, gy - 6); c.line_to(W() + 10, H()); c.close_path(); c.fill()
    c.set_source_rgb(0.55, 0.5, 0.28)
    for i in range(7):
        t0, t1 = (i / 7) ** 2, ((i + 0.45) / 7) ** 2
        x0, x1 = W() * 0.44 + (W() * 0.1) * t0 * 0.3, W() * 0.44 + (W() * 0.1) * t1 * 0.3
        y0, y1 = gy - 6 + (H() - gy) * t0, gy - 6 + (H() - gy) * t1
        c.move_to(x0 - 2 - 8 * t0, y0); c.line_to(x0 + 2 + 8 * t0, y0); c.line_to(x1 + 2 + 8 * t1, y1); c.line_to(x1 - 2 - 8 * t1, y1); c.close_path(); c.fill()

def _truck(c, P, x, y, s=1.0, lights=True, facing=1):
    """side-view Indian lorry silhouette; x = centre, y = road line."""
    L, Hh = W() * 0.26 * s, H() * 0.24 * s
    orange = (0.32, 0.12, 0.02)
    cab_w = L * 0.28
    bx = x - L / 2
    c.set_source_rgb(*orange)
    c.rectangle(bx, y - Hh, L - cab_w, Hh * 0.82); c.fill()                     # cargo body
    cx0 = bx + L - cab_w if facing > 0 else bx - cab_w + 0
    if facing < 0: cx0 = bx - cab_w * 0.0; c.rectangle(bx - cab_w, y - Hh * 0.78, cab_w, Hh * 0.6); c.fill()
    else: c.rectangle(cx0, y - Hh * 0.78, cab_w, Hh * 0.6); c.fill()
    c.set_source_rgb(0.12, 0.05, 0.01)
    for i in range(1, 6):
        c.rectangle(bx + i * (L - cab_w) / 6, y - Hh, 4 * s, Hh * 0.82); c.fill()
    _text(c, "HORN OK PLEASE", bx + (L - cab_w) / 2, y - Hh * 0.38, 26 * s, (0.75, 0.6, 0.2))
    c.set_source_rgb(0.01, 0.01, 0.01)
    for wx in (bx + L * 0.12, bx + L * 0.45, bx + L * (0.88 if facing > 0 else 0.0)):
        c.arc(wx, y - Hh * 0.06, Hh * 0.13, 0, 6.3); c.fill()
    c.set_source_rgb(0.25, 0.3, 0.35)                                              # cab window
    wx = cx0 + cab_w * 0.25 if facing > 0 else bx - cab_w * 0.8
    c.rectangle(wx, y - Hh * 0.72, cab_w * 0.55, Hh * 0.22); c.fill()
    if lights:
        hx = (cx0 + cab_w) if facing > 0 else bx - cab_w
        g = cairo.LinearGradient(hx, 0, hx + facing * W() * 0.45, 0)
        g.add_color_stop_rgba(0, *P["warm"], 0.55); g.add_color_stop_rgba(1, *P["warm"], 0)
        c.set_source(g); c.move_to(hx, y - Hh * 0.3); c.line_to(hx + facing * W() * 0.5, y - Hh * 0.9); c.line_to(hx + facing * W() * 0.5, y + Hh * 0.5); c.close_path(); c.fill()
        _glow_dot(hx, y - Hh * 0.3, 10 * s, P["warm"])

def banyan(c, P, rng, truck=False, threads=True, tree_x=0.62, police=False):
    sky(c, P, rng, moon=not police)
    ground(c, P); _hwy(c, P)
    _banyan_tree(c, P, rng, W() * tree_x, 1.0, threads)
    if truck:
        _truck(c, P, W() * 0.42, GY() + H() * 0.06, 0.8, lights=True)
    if police:
        for i, col in enumerate([(1, 0.1, 0.1), (0.1, 0.3, 1)]):
            g = cairo.RadialGradient(W() * (0.12 + i * 0.05), GY(), 5, W() * (0.12 + i * 0.05), GY(), W() * 0.3)
            g.add_color_stop_rgba(0, *col, 0.35); g.add_color_stop_rgba(1, *col, 0); c.set_source(g); c.paint()

def truck_road(c, P, rng, tree=False):
    sky(c, P, rng, moon=True)
    art.forest(c, P, rng, layers=2) if not tree else ground(c, P)
    if tree: _banyan_tree(c, P, rng, W() * 0.82, 0.7)
    c.set_source_rgb(0.035, 0.035, 0.042); c.rectangle(0, GY() + H() * 0.02, W(), H() * 0.08); c.fill()
    _truck(c, P, W() * 0.38, GY() + H() * 0.08, 1.0)

# --------------------------------------------------------------- truck cab interior
def cab(c, P, rng, tree=False, woman_far=False, fogwall=False, water=False, temple=False, **_):
    gy_w = H() * 0.62                                                              # windshield bottom
    sky(c, P, rng, moon=False, stars=not fogwall)
    c.set_source_rgb(0.02, 0.02, 0.025); c.rectangle(0, H() * 0.42, W(), H()); c.fill()
    c.set_source_rgb(0.05, 0.05, 0.06)                                             # road ahead
    c.move_to(W() * 0.47, H() * 0.42); c.line_to(W() * 0.53, H() * 0.42); c.line_to(W() * 0.95, gy_w); c.line_to(W() * 0.05, gy_w); c.close_path(); c.fill()
    g = cairo.LinearGradient(0, gy_w, 0, H() * 0.42)                               # headlight wash
    g.add_color_stop_rgba(0, *P["warm"], 0.35); g.add_color_stop_rgba(1, *P["warm"], 0.02)
    c.set_source(g); c.move_to(W() * 0.44, H() * 0.42); c.line_to(W() * 0.56, H() * 0.42); c.line_to(W() * 0.85, gy_w); c.line_to(W() * 0.15, gy_w); c.close_path(); c.fill()
    if tree:
        _banyan_tree(c, P, rng, W() * 0.58, 0.32)
    if woman_far:
        c.set_source_rgb(0.78, 0.8, 0.82)
        x, y = W() * 0.53, H() * 0.47
        c.arc(x, y - 30, 9, 0, 6.3); c.fill(); c.rectangle(x - 9, y - 22, 18, 48); c.fill()
        c.set_line_width(5); c.move_to(x + 8, y - 18); c.line_to(x + 22, y - 40); c.stroke()     # waving arm
        g = cairo.RadialGradient(x, y, 2, x, y, 70); g.add_color_stop_rgba(0, 0.8, 0.85, 0.9, 0.35); g.add_color_stop_rgba(1, 0.8, 0.85, 0.9, 0); c.set_source(g); c.paint()
    if temple:
        _temple(c, P, W() * 0.5, H() * 0.47, 0.35, lamp=True)
    if fogwall:
        g = cairo.LinearGradient(0, H() * 0.3, 0, gy_w); g.add_color_stop_rgba(0, *P["fog"], 0.15); g.add_color_stop_rgba(1, *P["fog"], 0.55); c.set_source(g); c.rectangle(0, 0, W(), gy_w); c.fill()
    if water:
        c.set_source_rgba(0.15, 0.12, 0.08, 0.85); c.rectangle(0, H() * 0.55, W(), H()); c.fill()

def cab_fg(c, P, rng, mirror=None, water=False, **_):
    # frame / pillars / roof with marigold garland
    c.set_source_rgb(0.015, 0.015, 0.018)
    c.rectangle(0, 0, W(), H() * 0.06); c.fill()
    c.move_to(0, 0); c.line_to(W() * 0.06, 0); c.line_to(W() * 0.02, H() * 0.65); c.line_to(0, H() * 0.65); c.fill()
    c.move_to(W(), 0); c.line_to(W() * 0.94, 0); c.line_to(W() * 0.98, H() * 0.65); c.line_to(W(), H() * 0.65); c.fill()
    for i in range(40):
        x = W() * (0.07 + i * 0.022); y = H() * 0.065 + 18 * math.sin(i / 39 * math.pi)
        c.set_source_rgb(0.55, 0.28, 0.02) if i % 2 else c.set_source_rgb(0.5, 0.18, 0.02); c.arc(x, y, 9, 0, 6.3); c.fill()
    # dashboard
    c.set_source_rgb(0.03, 0.028, 0.03)
    c.move_to(0, H() * 0.66); c.curve_to(W() * 0.3, H() * 0.6, W() * 0.7, H() * 0.6, W(), H() * 0.66); c.line_to(W(), H()); c.line_to(0, H()); c.close_path(); c.fill()
    for i, col in enumerate([(0.2, 0.9, 0.4), (0.9, 0.6, 0.1), (0.2, 0.9, 0.4)]):
        x = W() * (0.22 + i * 0.05); y = H() * 0.72
        c.set_source_rgb(0.06, 0.06, 0.07); c.arc(x, y, 34, 0, 6.3); c.fill()
        _glow_dot(x, y, 4, col, 0.9); c.set_source_rgb(*col); c.set_line_width(2); c.arc(x, y, 26, 3.6, 5.6); c.stroke()
    # steering wheel
    c.set_source_rgb(0.01, 0.01, 0.01); c.set_line_width(26)
    c.save(); c.translate(W() * 0.3, H() * 0.86); c.scale(1, 0.45); c.arc(0, 0, W() * 0.11, 0, 6.3); c.restore(); c.stroke()
    c.set_line_width(18); c.move_to(W() * 0.3, H() * 0.86); c.line_to(W() * 0.3, H()); c.stroke()
    # lemon-chilli charm hanging from the mirror
    mx, my, mw, mh = W() * 0.43, H() * 0.075, W() * 0.14, H() * 0.075
    c.set_source_rgb(0.02, 0.02, 0.02); c.rectangle(mx - 10, my - 10, mw + 20, mh + 20); c.fill()
    c.set_line_width(2); c.set_source_rgb(0.3, 0.3, 0.3); c.move_to(mx + mw / 2, my + mh + 10); c.line_to(mx + mw / 2, my + mh + 90); c.stroke()
    c.set_source_rgb(0.6, 0.6, 0.1); c.arc(mx + mw / 2, my + mh + 100, 13, 0, 6.3); c.fill()
    c.set_source_rgb(0.1, 0.35, 0.05)
    for k in (-1, 1): c.move_to(mx + mw / 2 + k * 6, my + mh + 112); c.line_to(mx + mw / 2 + k * 12, my + mh + 150); c.set_line_width(5); c.stroke()
    # mirror content
    c.set_source_rgb(0.07, 0.08, 0.1); c.rectangle(mx, my, mw, mh); c.fill()
    if mirror:
        c.save(); c.rectangle(mx, my, mw, mh); c.clip()
        fx, fy = mx + mw * 0.5, my + mh * 0.62
        c.set_source_rgb(0.7, 0.72, 0.75); c.arc(fx, fy, mh * 0.26, 0, 6.3); c.fill()                   # pale face
        c.set_source_rgb(0.0, 0.0, 0.0)
        c.move_to(fx - mh * 0.45, fy - mh * 0.35); c.curve_to(fx - mh * 0.6, fy + mh * 0.6, fx - mh * 0.2, fy + mh, fx - mh * 0.12, fy + mh)
        c.line_to(fx - mh * 0.12, fy - mh * 0.1); c.close_path(); c.fill()                           # hair framing
        c.move_to(fx + mh * 0.45, fy - mh * 0.35); c.curve_to(fx + mh * 0.6, fy + mh * 0.6, fx + mh * 0.2, fy + mh, fx + mh * 0.12, fy + mh)
        c.line_to(fx + mh * 0.12, fy - mh * 0.1); c.close_path(); c.fill()
        c.arc(fx, fy - mh * 0.3, mh * 0.3, 3.14, 6.28); c.fill()
        c.restore()
        for k in (-1, 1): _glow_dot(fx + k * mh * 0.1, fy - mh * 0.02, 4, (0.85, 0.95, 1.0))
        if mirror == "smile":
            g = art.GLOW_CTX; g.set_source_rgb(0.95, 0.95, 0.95); g.set_line_width(3)
            g.move_to(fx - mh * 0.14, fy + mh * 0.1); g.curve_to(fx - mh * 0.05, fy + mh * 0.2, fx + mh * 0.05, fy + mh * 0.2, fx + mh * 0.14, fy + mh * 0.1); g.stroke()
    c.set_source_rgba(1, 1, 1, 0.06); c.move_to(mx, my); c.line_to(mx + mw * 0.35, my); c.line_to(mx, my + mh * 0.8); c.fill()
    if water:
        c.set_source_rgba(0.12, 0.1, 0.07, 0.7); c.rectangle(0, H() * 0.8, W(), H()); c.fill()

# --------------------------------------------------------------- dhaba
def dhaba(c, P, rng):
    sky(c, P, rng, moon=True)
    ground(c, P)
    gy = GY()
    # parked trucks far left
    _truck(c, P, W() * 0.12, gy + 6, 0.55, lights=False)
    # shack
    sx, sw, sh = W() * 0.42, W() * 0.42, H() * 0.36
    c.set_source_rgb(0.05, 0.035, 0.025); c.rectangle(sx, gy - sh, sw, sh); c.fill()
    c.set_source_rgb(0.08, 0.07, 0.07); c.move_to(sx - 40, gy - sh); c.line_to(sx + sw + 60, gy - sh - 30); c.line_to(sx + sw + 60, gy - sh + 20); c.line_to(sx - 40, gy - sh + 40); c.close_path(); c.fill()
    g = cairo.RadialGradient(sx + sw * 0.5, gy - sh * 0.4, 10, sx + sw * 0.5, gy - sh * 0.4, sw * 0.8)
    g.add_color_stop_rgba(0, *P["warm"], 0.45); g.add_color_stop_rgba(1, *P["warm"], 0); c.set_source(g); c.paint()
    c.set_source_rgb(*[v * 0.7 for v in P["warm"]]); c.rectangle(sx + sw * 0.25, gy - sh * 0.75, sw * 0.5, sh * 0.5); c.fill()
    _text(c, "DHABA", sx + sw * 0.5, gy - sh - 60, 70, (0.9, 0.75, 0.3))
    # stove + kettle
    c.set_source_rgb(0.02, 0.02, 0.02); c.rectangle(sx + sw * 0.75, gy - 120, 120, 120); c.fill()
    _glow_dot(sx + sw * 0.75 + 60, gy - 125, 16, (1, 0.45, 0.1))
    c.arc(sx + sw * 0.75 + 60, gy - 165, 34, 0, 6.3); c.fill()
    # string lights
    cols = [(1, 0.2, 0.2), (0.2, 1, 0.3), (0.3, 0.5, 1), (1, 0.8, 0.2)]
    for row in range(2):
        y0 = gy - sh - 10 + row * 50
        c.set_source_rgb(0.02, 0.02, 0.02); c.set_line_width(2)
        c.move_to(W() * 0.05, y0 - 120); c.curve_to(W() * 0.3, y0 + 40, W() * 0.6, y0 + 40, W() * 0.97, y0 - 120); c.stroke()
        for i in range(34):
            t = i / 33; x = W() * (0.05 + 0.92 * t)
            y = (1 - t) ** 3 * (y0 - 120) + 3 * (1 - t) ** 2 * t * (y0 + 40) + 3 * (1 - t) * t ** 2 * (y0 + 40) + t ** 3 * (y0 - 120)
            col = cols[(i + row) % 4]; c.set_source_rgb(*col); c.arc(x, y + 6, 5, 0, 6.3); c.fill(); _glow_dot(x, y + 6, 5, col, 0.8)
    # charpai cots
    for k, x in enumerate([W() * 0.2, W() * 0.66]):
        c.set_source_rgb(0.12, 0.08, 0.04); c.rectangle(x, gy - 70, W() * 0.16, 18); c.fill()
        for lx in (x + 10, x + W() * 0.16 - 20): c.rectangle(lx, gy - 52, 12, 52); c.fill()

# --------------------------------------------------------------- flashbacks (use fx "sepia")
def flood(c, P, rng):
    sky(c, P, rng, moon=False, stars=False)
    ground(c, P); _hwy(c, P)
    _banyan_tree(c, P, rng, W() * 0.8, 0.75)
    gy = GY()
    for i in range(14):                                                             # floodwater
        y = gy + 20 + i * (H() - gy) / 14
        c.set_source_rgba(0.35, 0.3, 0.22, 0.55); c.set_line_width(6)
        c.move_to(0, y)
        for x in range(0, int(W()) + 40, 40): c.line_to(x, y + 8 * math.sin(x / 70 + i))
        c.stroke()
    c.set_source_rgba(0.8, 0.8, 0.85, 0.25); c.set_line_width(2)
    for _ in range(500):                                                            # rain
        x, y = rng.uniform(0, W()), rng.uniform(0, H()); c.move_to(x, y); c.line_to(x - 8, y + 40); c.stroke()

def wedding(c, P, rng):
    sky(c, P, rng, moon=False, stars=True)
    ground(c, P)
    gy = GY(); x0, x1 = W() * 0.3, W() * 0.7; top = gy - H() * 0.5
    c.set_source_rgb(0.03, 0.02, 0.02)
    for x in (x0, x1): c.rectangle(x - 10, top, 20, gy - top); c.fill()
    c.move_to(x0 - 80, top); c.line_to((x0 + x1) / 2, top - H() * 0.16); c.line_to(x1 + 80, top); c.close_path(); c.fill()
    for j in range(5):                                                              # marigold strings
        for i in range(30):
            t = i / 29; x = x0 + (x1 - x0) * t; y = top + 30 + j * 22 + 40 * math.sin(t * math.pi)
            c.set_source_rgb(0.85, 0.5, 0.05); c.arc(x, y, 7, 0, 6.3); c.fill()
    for i in range(7):                                                              # diyas
        x = W() * (0.2 + i * 0.1); _glow_dot(x, gy - 8, 7, (1, 0.6, 0.15))
        c.set_source_rgb(0.3, 0.15, 0.05); c.arc(x, gy, 14, 0, 3.14); c.fill()

def _temple(c, P, x, y, s=1.0, lamp=True):
    c.set_source_rgb(0.01, 0.01, 0.012)
    bw = W() * 0.16 * s
    c.rectangle(x - bw / 2, y - H() * 0.12 * s, bw, H() * 0.12 * s); c.fill()
    for i in range(5):                                                              # stepped tower
        w = bw * (0.8 - i * 0.13); hh = H() * 0.045 * s
        c.rectangle(x - w / 2, y - H() * 0.12 * s - (i + 1) * hh, w, hh + 1); c.fill()
    c.move_to(x - bw * 0.1, y - H() * 0.12 * s - 5 * H() * 0.045 * s); c.line_to(x, y - H() * 0.12 * s - 5.8 * H() * 0.045 * s); c.line_to(x + bw * 0.1, y - H() * 0.12 * s - 5 * H() * 0.045 * s); c.fill()
    if lamp:
        g = cairo.RadialGradient(x, y - H() * 0.05 * s, 3, x, y - H() * 0.05 * s, W() * 0.15 * s)
        g.add_color_stop_rgba(0, *P["warm"], 0.5); g.add_color_stop_rgba(1, *P["warm"], 0); c.set_source(g); c.paint()
        _glow_dot(x, y - H() * 0.05 * s, 8 * s, (1, 0.7, 0.2))

def river_temple(c, P, rng, lamp=True, truck=False):
    sky(c, P, rng, moon=True)
    gy = GY() - H() * 0.12
    c.set_source_rgb(0.012, 0.014, 0.02); c.rectangle(0, gy, W(), H()); c.fill()          # far bank
    _temple(c, P, W() * 0.7, gy, 0.9, lamp)
    wy = gy + H() * 0.06
    c.set_source_rgb(0.02, 0.03, 0.05); c.rectangle(0, wy, W(), H()); c.fill()          # river
    for i in range(30):
        y = wy + 10 + i * 9; c.set_source_rgba(*P["accent"], 0.08 + 0.004 * i); c.set_line_width(2)
        x = rng.uniform(0, W()); c.move_to(x, y); c.line_to(x + rng.uniform(60, 260), y); c.stroke()
    if lamp:
        c.set_source_rgba(*P["warm"], 0.25); c.rectangle(W() * 0.69, wy, 30, H() * 0.25); c.fill()   # lamp reflection
    # stone bridge
    c.set_source_rgb(0.04, 0.04, 0.045)
    by = wy + H() * 0.03
    c.move_to(0, by); c.curve_to(W() * 0.25, by - H() * 0.05, W() * 0.45, by - H() * 0.05, W() * 0.62, by); c.line_to(W() * 0.62, by + 30); c.curve_to(W() * 0.45, by - H() * 0.02, W() * 0.25, by - H() * 0.02, 0, by + 30); c.close_path(); c.fill()
    if truck: _truck(c, P, W() * 0.3, by - H() * 0.035, 0.45, lights=True)
    ground(c, P, GY() + H() * 0.1)

# --------------------------------------------------------------- close-up of backward feet
def feet(c, P, rng):
    """side view, low on the cab floor: seated knees point RIGHT, so feet pointing LEFT are backwards."""
    c.set_source_rgb(0.03, 0.028, 0.03); c.paint()
    c.set_source_rgb(0.06, 0.055, 0.06); c.rectangle(0, H() * 0.78, W(), H()); c.fill()         # floor mat
    c.set_source_rgb(0.02, 0.02, 0.025); c.rectangle(0, H() * 0.1, W() * 0.3, H() * 0.32); c.fill()   # seat edge
    c.set_source_rgb(0.85, 0.85, 0.88); _text(c, "", 0, 0, 10, (1, 1, 1))
    pale = (0.66, 0.70, 0.75)
    for k, off in enumerate((0, 46)):
        c.set_source_rgb(*[v * (0.85 if k else 1) for v in pale])
        x0, y0 = W() * 0.22, H() * 0.30 + off * 0.3                      # hip at the seat
        kx, ky = W() * 0.55 + off, H() * 0.33 + off * 0.3                # knee, forward (right)
        ax, ay = W() * 0.53 + off, H() * 0.74                            # ankle below the knee
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(H() * 0.09)
        c.move_to(x0, y0); c.line_to(kx, ky); c.stroke()                 # thigh
        c.set_line_width(H() * 0.065); c.move_to(kx, ky); c.line_to(ax, ay); c.stroke()   # shin
        # foot pointing BACKWARDS (left, under the seat): heel sticks out to the right
        c.move_to(ax + H() * 0.06, ay - H() * 0.03)                        # heel, in front
        c.curve_to(ax + H() * 0.08, ay + H() * 0.05, ax + H() * 0.02, ay + H() * 0.06, ax - H() * 0.05, ay + H() * 0.055)
        c.line_to(ax - W() * 0.11, ay + H() * 0.06)                       # toes, behind
        c.curve_to(ax - W() * 0.125, ay + H() * 0.05, ax - W() * 0.12, ay + H() * 0.02, ax - W() * 0.1, ay + H() * 0.01)
        c.curve_to(ax - W() * 0.05, ay - H() * 0.005, ax - H() * 0.02, ay - H() * 0.04, ax - H() * 0.03, ay - H() * 0.06)
        c.close_path(); c.fill()
        for t in range(5):
            c.arc(ax - W() * 0.112 + t * 3, ay + H() * 0.045 - t * 6, 8, 0, 6.3); c.fill()
        c.set_source_rgb(0.9, 0.9, 0.95); c.set_line_width(5)            # silver anklet
        c.save(); c.translate(ax, ay - H() * 0.035); c.scale(1, 0.35); c.arc(0, 0, H() * 0.038, 0, 6.3); c.restore(); c.stroke()
        for b in range(6): _glow_dot(ax - H() * 0.035 + b * H() * 0.014, ay - H() * 0.025, 3, (0.9, 0.95, 1.0))
    # forward arrow-ish cue: a normal (dark) driver's shoe on the pedal at right, toes forward
    c.set_source_rgb(0.08, 0.08, 0.09); c.rectangle(W() * 0.83, H() * 0.6, 26, H() * 0.2); c.fill()
    c.set_source_rgb(0.01, 0.01, 0.01)
    c.move_to(W() * 0.74, H() * 0.74); c.line_to(W() * 0.84, H() * 0.72); c.curve_to(W() * 0.87, H() * 0.73, W() * 0.87, H() * 0.78, W() * 0.84, H() * 0.79); c.line_to(W() * 0.73, H() * 0.8); c.close_path(); c.fill()
    c.set_line_width(H() * 0.06); c.move_to(W() * 0.75, H() * 0.75); c.line_to(W() * 0.77, H() * 0.35); c.stroke()
    c.set_source_rgba(0.5, 0.6, 0.7, 0.22)                                # puddle of dripping water
    c.save(); c.translate(W() * 0.5, H() * 0.86); c.scale(1, 0.15); c.arc(0, 0, W() * 0.2, 0, 6.3); c.restore(); c.fill()

# --------------------------------------------------------------- title / chapter / end cards
def title_card(c, P, rng, title="", subtitle="", kicker=""):
    c.set_source_rgb(0.0, 0.0, 0.0); c.paint()
    g = cairo.RadialGradient(W() / 2, H() * 0.5, 10, W() / 2, H() * 0.5, W() * 0.6)
    g.add_color_stop_rgba(0, *P["accent"], 0.18); g.add_color_stop_rgba(1, *P["accent"], 0); c.set_source(g); c.paint()
    if kicker: _text(c, kicker.upper(), W() / 2, H() * 0.38, H() * 0.045, (0.7, 0.7, 0.72))
    _text(c, title.upper(), W() / 2, H() * 0.55, H() * (0.15 if len(title) < 16 else 0.1), (0.92, 0.9, 0.86))
    if subtitle: _text(c, subtitle, W() / 2, H() * 0.66, H() * 0.04, P["accent"])

def end_card(c, P, rng, line="New story every night", cta="SUBSCRIBE"):
    title_card(c, P, rng, title="The Dark Story Night", subtitle=line)
    bw, bh = W() * 0.22, H() * 0.09; x, y = W() / 2 - bw / 2, H() * 0.74
    c.set_source_rgb(0.8, 0.05, 0.05); c.rectangle(x, y, bw, bh); c.fill()
    _text(c, cta, W() / 2, y + bh * 0.72, bh * 0.6, (1, 1, 1))

art.SETTINGS.update(banyan=banyan, truck_road=truck_road, cab=cab, dhaba=dhaba, flood=flood, wedding=wedding,
                    river_temple=river_temple, feet=feet, title_card=title_card, end_card=end_card)
art.FG.update(cab=cab_fg)
