"""career_styles3.py — styles added 20 Dec 2026 (approved in the Interview Ready Sprint Meta ads).
Effects (spec "effects", frame level):  M4 vcam · G2 mood · L5 side · L6 two_screens · L7 slide_head · H8 frame_pop · R5 broll_behind
Elements (spec "elements"):            side_list (L5) · slide (L7) · mock_email (L6)
side / two_screens / slide_head / frame_pop / broll_behind need person mattes over their window (run `matte`); vcam and mood do not.
Numpy + PIL only. Loaded by career_reel.styles2() through install()."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MATTE_FX = ("side", "two_screens", "slide_head", "frame_pop", "broll_behind")
CODES = {"M4": "vcam", "G2": "mood", "L5": "side", "L6": "two_screens", "L7": "slide_head", "H8": "frame_pop", "R5": "broll_behind"}
_N = {}

def install(S2):
    for k in ("font", "place", "shadow", "text_block", "rounded", "clamp", "ease_out", "back_out", "fit", "W", "H_", "FPS", "YELLOW", "INK", "WHITE"):
        _N[k] = getattr(S2, k)
    globals().update(_N)
    S2.EFFECTS.update({"vcam": fx_vcam, "mood": fx_mood, "side": fx_side, "two_screens": fx_two, "slide_head": fx_slide, "frame_pop": fx_frame, "broll_behind": fx_broll})
    S2.ELEMENTS.update({"side_list": SideList, "slide": Slide, "mock_email": MockEmail})

# ---------- helpers
def _on(s, t, tail=0.0): return s["from"] <= t <= s["to"] + tail

def _aff(im, sc, tx, ty, size=None, resample=Image.BILINEAR):       # out = sc * in + (tx, ty)
    return im.transform(size or (W, H_), Image.AFFINE, (1 / sc, 0, -tx / sc, 0, 1 / sc, -ty / sc), resample)

def _face(s, ctx, m):
    """(centre x, chin y) of the speaker, measured once per window from the matte. Override with "face": [cx, chin]."""
    if "face" in s: return s["face"]
    key = ("face", s["type"], s["from"])
    if key not in ctx.cache:
        a = np.asarray(m) > 128; rows = np.where(a.sum(1) > 40)[0]; v = (W / 2, H_ * 0.58)
        if len(rows):
            top = int(rows[0]); xs = np.where(a[min(H_ - 1, top + int(0.12 * H_))])[0]
            if len(xs) > 20: v = ((xs[0] + xs[-1]) / 2.0, min(H_ * 0.72, top + 1.5 * (xs[-1] - xs[0])))
        ctx.cache[key] = v
    return ctx.cache[key]

def _bg(arr, ctx, dark=0.5):
    """Background plate: the reel's bg_replace image when set (navy studio), else the frame itself, blurred and darkened."""
    b = getattr(ctx, "bgspec", None)
    if b and b.get("mode") == "image":
        key = ("bg3", b["image"])
        if key not in ctx.cache:
            im = Image.open(b["image"]).convert("RGB"); sc = max(W / im.width, H_ / im.height)
            im = im.resize((int(im.width * sc + 1), int(im.height * sc + 1)), Image.LANCZOS); l, t0 = (im.width - W) // 2, (im.height - H_) // 2
            ctx.cache[key] = np.asarray(im.crop((l, t0, l + W, t0 + H_)), np.float32)
        return ctx.cache[key]
    sm = Image.fromarray(arr).resize((W // 8, H_ // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6)).resize((W, H_), Image.BILINEAR)
    return np.asarray(sm, np.float32) * dark + 10

def _ring(al, width=17):                                            # white cut-out outline from an alpha array (0..1)
    a8 = Image.fromarray((al * 255).astype(np.uint8)); return np.clip(np.asarray(a8.filter(ImageFilter.MaxFilter(width)), np.float32) / 255 - al, 0, 1)

def _person(arr, m, bg, sc, tx, ty, fade_bottom=True, side_fade=0, mask=None, ring=None):
    fg = np.asarray(_aff(Image.fromarray(arr), sc, tx, ty), np.float32); al = np.asarray(_aff(m, sc, tx, ty), np.float32) / 255
    if fade_bottom:
        yb = min(H_, int(ty + sc * H_)); y0 = max(0, yb - 300); r = np.ones(H_, np.float32)
        if yb > y0: r[y0:yb] = np.linspace(1, 0, yb - y0)
        r[yb:] = 0; al = al * r[:, None]
    if side_fade:
        xs = np.arange(W, dtype=np.float32); al = al * np.clip(np.minimum(xs - tx, tx + sc * W - xs) / side_fade, 0, 1)[None, :]
    if mask is not None: al = al * mask
    out = fg * al[..., None] + bg * (1 - al[..., None])
    if ring is not None:
        rg = _ring(al) * ring; out = out * (1 - rg[..., None]) + 255 * rg[..., None]
    return out

# ---------- effects
def fx_vcam(arr, t, s, ctx):
    """M4 virtual camera B: a closer, off-centre shot with a slight 3D tilt. Whole frame, no matte needed. {zoom 1.15, tilt 11, shift 60}"""
    if not _on(s, t): return arr
    z = s.get("zoom", 1.15) + 0.02 * clamp((t - s["from"]) / max(0.1, s["to"] - s["from"])); px, py = W * 0.57, H_ * 0.36
    A = np.array([[z, 0, (1 - z) * W / 2 + s.get("shift", 60)], [0, z, (1 - z) * H_ * 0.45], [0, 0, 1]], np.float64); a = math.radians(s.get("tilt", 11))
    K = np.array([[1, 0, -px], [0, 1, -py], [0, 0, 1]], np.float64); R = np.array([[math.cos(a), 0, 0], [0, 1, 0], [-math.sin(a) / 2400, 0, 1]])
    Mi = np.linalg.inv(np.linalg.inv(K) @ R @ K @ A); Mi = Mi / Mi[2, 2]
    return np.asarray(Image.fromarray(arr).transform((W, H_), Image.PERSPECTIVE, tuple(Mi.flatten()[:8]), Image.BILINEAR))

_MOODS = {"cool": dict(con=1.2, br=-0.03, warm=-0.05, sat=0.72, vig=0.5), "warm": dict(con=1.1, br=0.07, warm=0.06, sat=1.22, vig=0.0)}
def fx_mood(arr, t, s, ctx):
    """G2 mood grade: "cool" (problem: cooler, darker, vignette) or "warm" (fix: warm, bright). {mood, from, to}"""
    if not _on(s, t, 0.15): return arr
    k = min(clamp((t - s["from"]) / 0.15), 1 - clamp((t - s["to"]) / 0.15)); p = _MOODS[s.get("mood", "cool")]; key = ("mood", s.get("mood", "cool"))
    if key not in ctx.cache:
        x = np.arange(256) / 255.0; y = np.clip((x - 0.5) * p["con"] + 0.5 + p["br"], 0, 1)
        lut = np.stack([np.clip(y * (1 + p["warm"]), 0, 1), y, np.clip(y * (1 - p["warm"]), 0, 1)], 1).astype(np.float32) * 255
        yy, xx = np.mgrid[0:H_, 0:W]; vg = (1 - p["vig"] * np.clip((np.hypot((xx - W / 2) / (W / 2), (yy - H_ * 0.42) / (H_ / 2)) - 0.5) / 0.6, 0, 1) ** 1.5).astype(np.float32)[..., None]
        ctx.cache[key] = (lut, vg)
    lut, vg = ctx.cache[key]; g = np.stack([lut[arr[..., c], c] for c in range(3)], -1); gray = g.mean(2, keepdims=True)
    g = (gray + (g - gray) * p["sat"]) * vg
    return (arr * (1 - k) + g * k).clip(0, 255).astype(np.uint8)

def fx_side(arr, t, s, ctx):
    """L5 side layout: the speaker moves to the left (or right) so a `side_list` can stack beside them. {side, scale 0.82, x 0.305}"""
    m = getattr(ctx, "matte", None)
    if not _on(s, t) or m is None: return arr
    cx, chin = _face(s, ctx, m); sc = s.get("scale", 0.82); x = s.get("x", 0.305); x = 1 - x if s.get("side") == "right" else x
    out = _person(arr, m, _bg(arr, ctx), sc, W * x - sc * cx, chin + s.get("drop", 60) - sc * chin, side_fade=110); ctx.bg_done = True
    return out.clip(0, 255).astype(np.uint8)

def fx_two(arr, t, s, ctx):
    """L6 two screens: the speaker in the top panel, a `mock_email` (or any card) below. {top 0.03, bottom 0.45, scale 0.8}"""
    m = getattr(ctx, "matte", None)
    if not _on(s, t) or m is None: return arr
    cx, chin = _face(s, ctx, m); sc = s.get("scale", 0.80); p0, p1 = int(H_ * s.get("top", 0.03)), int(H_ * s.get("bottom", 0.45))
    out = _person(arr, m, _bg(arr, ctx), sc, W / 2 - sc * cx, p1 - int(0.03 * H_) - sc * chin, fade_bottom=False)
    out[:p0] = (12, 16, 28); out[p1:] = (12, 16, 28); ctx.bg_done = True
    return out.clip(0, 255).astype(np.uint8)

def fx_slide(arr, t, s, ctx):
    """L7 presentation: a full-screen slide (text from a `slide` element) with the speaker in a circle. {x 0.775, y 0.566, d 310}"""
    m = getattr(ctx, "matte", None)
    if not _on(s, t) or m is None: return arr
    cx, chin = _face(s, ctx, m); D = int(s.get("d", 310)); sc = D / 940.0; x0, y0 = int(W * s.get("x", 0.775) - D / 2), int(H_ * s.get("y", 0.566) - D / 2)
    tx, ty = D / 2 - sc * cx, D * 0.81 - sc * chin
    fg = np.asarray(_aff(Image.fromarray(arr), sc, tx, ty, (D, D)), np.float32); al = (np.asarray(_aff(m, sc, tx, ty, (D, D)), np.float32) / 255)[..., None]
    tile = Image.fromarray((fg * al + np.array([40, 70, 130], np.float32) * (1 - al)).astype(np.uint8))
    c = Image.fromarray(_bg(arr, ctx, 0.3).clip(0, 255).astype(np.uint8)); cm = Image.new("L", (D, D), 0); ImageDraw.Draw(cm).ellipse([0, 0, D - 1, D - 1], fill=255)
    ImageDraw.Draw(c).ellipse([x0 - 8, y0 - 8, x0 + D + 8, y0 + D + 8], fill=YELLOW[:3]); c.paste(tile, (x0, y0), cm); ctx.bg_done = True
    return np.asarray(c)

def fx_frame(arr, t, s, ctx):
    """H8 pop-out of a frame: the speaker sits in a framed card on stripes and the head breaks out above it. {card [x0,y0,x1,y1] 0-1, scale 0.92}"""
    m = getattr(ctx, "matte", None)
    if not _on(s, t) or m is None: return arr
    x0, y0, x1, y1 = [int(v * d) for v, d in zip(s.get("card", [0.102, 0.232, 0.898, 0.70]), (W, H_, W, H_))]; key = ("frame", x0, y0, x1, y1)
    if key not in ctx.cache:
        f = Image.new("RGBA", (W, H_), (245, 239, 226, 255)); d = ImageDraw.Draw(f)
        for xs in range(0, W, 120): d.rectangle([xs, 0, xs + 60, H_], fill=(214, 64, 52, 255))
        f.alpha_composite(shadow(rounded((x1 - x0 + 32, y1 - y0 + 32), 60, (255, 255, 255, 255)), 24, 150)[0], (x0 - 16 - 72, y0 - 16 - 72)); f.alpha_composite(rounded((x1 - x0, y1 - y0), 48, (22, 54, 44, 255)), (x0, y0))
        ins = np.zeros((H_, W), np.float32); ins[y0:y1, x0:x1] = 1; head = np.zeros((H_, W), np.float32); head[:y0 + int(0.35 * (y1 - y0))] = 1
        ctx.cache[key] = (np.asarray(f.convert("RGB"), np.float32), ins, head)
    bg, ins, head = ctx.cache[key]; cx, chin = _face(s, ctx, m); sc = s.get("scale", 0.92)
    out = _person(arr, m, bg, sc, W / 2 - sc * cx, y0 + 0.52 * (y1 - y0) - sc * chin, fade_bottom=False, mask=np.maximum(ins, head), ring=head * (1 - ins)); ctx.bg_done = True
    return out.clip(0, 255).astype(np.uint8)

def fx_broll(arr, t, s, ctx):
    """R5 B-roll behind you: the clip plays behind the cut-out speaker with a white outline. {clip, clip_start 0, loop seconds, dim 0.62}"""
    m = getattr(ctx, "matte", None)
    if not _on(s, t) or m is None: return arr
    tt = t - s["from"] + s.get("clip_start", 0.0); L = s.get("loop")
    if L: tt = L - abs((tt % (2 * L)) - L)                          # ping-pong so a short clip never jumps
    fr = ctx.clip_frame(s["clip"], tt, W, H_)
    bg = np.asarray(Image.fromarray(np.asarray(fr)[..., :3].astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), np.float32) * s.get("dim", 0.62)
    out = _person(arr, m, bg, 1.0, 0, 0, fade_bottom=False, ring=1.0); ctx.bg_done = True
    return out.clip(0, 255).astype(np.uint8)

# ---------- elements
class SideList:
    """L5 steps stacked beside the speaker. {items:[{text, at}], from, to, x 790, y 640, size 54, max_w 400}"""
    def __init__(s, sp):
        s.s = sp; n = len(sp["items"])
        s.ims = [shadow(fit(text_block([i["text"]], font(sp.get("size", 54)), INK, bg=YELLOW if k == n - 1 else (255, 255, 255, 245), pad=(26, 14), radius=18), sp.get("max_w", 400)), 14, 120)[0] for k, i in enumerate(sp["items"])]
    def draw(s, c, t):
        sp = s.s
        if not (sp["from"] <= t <= sp["to"] + 0.2): return
        out = 1 - clamp((t - sp["to"]) / 0.2); y0 = sp.get("y", 640) - (len(s.ims) - 1) * 70
        for k, (im, it) in enumerate(zip(s.ims, sp["items"])):
            if t >= it["at"]: place(c, im, sp.get("x", 790), y0 + k * 140, scale=0.7 + 0.3 * back_out((t - it["at"]) / 0.3), alpha=clamp((t - it["at"]) / 0.1) * out)

class Slide:
    """L7 slide text: small line, big two-tone title, ticks that pop in. {small, big, items:[{text, at}], from, to, y 300}"""
    def __init__(s, sp):
        s.s = sp; im = Image.new("RGBA", (W, H_), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = sp.get("y", 300)
        d.text((90, y), sp.get("small", ""), font=font(46, "semi"), fill=(200, 210, 230, 255)); w_ = sp["big"].split()
        l1 = " ".join(w_[:-1]) if len(w_) > 2 else sp["big"]; l2 = w_[-1] if len(w_) > 2 else ""; sz = 104
        while d.textlength(l1, font=font(sz)) > 900: sz -= 4
        d.text((90, y + 60), l1, font=font(sz), fill=YELLOW); d.text((90, y + 60 + int(sz * 1.08)), l2, font=font(sz), fill=WHITE); s.base = im; s.y0 = y + 300
    def draw(s, c, t):
        sp = s.s
        if not (sp["from"] <= t <= sp["to"] + 0.15): return
        al = clamp((t - sp["from"]) / 0.15) * (1 - clamp((t - sp["to"]) / 0.15)); b = s.base
        if al < 0.999: b = b.copy(); b.putalpha(b.split()[3].point(lambda v: int(v * al)))
        c.alpha_composite(b); d = ImageDraw.Draw(c)
        for k, it in enumerate(sp.get("items", [])):
            if t < it["at"]: continue
            y = s.y0 + k * 96; r = int(31 * back_out((t - it["at"]) / 0.3))
            d.ellipse([125 - r, y + 35 - r, 125 + r, y + 35 + r], fill=(34, 170, 90, 255)); d.line([(110, y + 36), (121, y + 47), (142, y + 24)], fill=WHITE, width=7); d.text((185, y + 2), it["text"], font=font(52), fill=WHITE)

class MockEmail:
    """L6 generic, unbranded email card. {sender, subject, lines [..], footer, from, to, y 1062}"""
    def __init__(s, sp):
        s.s = sp; m = rounded((950, 372), 28, (255, 255, 255, 252)); d = ImageDraw.Draw(m); d.rounded_rectangle([0, 0, 949, 70], 28, fill=(238, 241, 246, 255)); d.rectangle([0, 40, 949, 70], fill=(238, 241, 246, 255))
        for i, col in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]): d.ellipse([24 + i * 34, 24, 46 + i * 34, 46], fill=col)
        d.text((150, 18), sp.get("bar", "Inbox"), font=font(28, "semi"), fill=(90, 96, 110, 255)); d.ellipse([28, 96, 92, 160], fill=(47, 111, 237, 255)); d.text((48, 104), sp["sender"][:1], font=font(38), fill=WHITE)
        d.text((112, 94), sp["sender"], font=font(34), fill=INK); d.text((112, 136), sp.get("subject", ""), font=font(28, "semi"), fill=(110, 116, 128, 255)); d.rounded_rectangle([24, 196, 926, 250], 10, fill=(255, 226, 140, 255))
        for i, ln in enumerate(sp.get("lines", [])[:2]): d.text((36, 202 + i * 60), ln, font=font(34, "semi"), fill=INK)
        d.text((36, 322), sp.get("footer", ""), font=font(26, "semi"), fill=(130, 134, 142, 255)); s.img = shadow(m, 20, 140)[0]
    def draw(s, c, t):
        sp = s.s
        if sp["from"] <= t <= sp["to"] + 0.2: place(c, s.img, W / 2, sp.get("y", 1062) + 40 * (1 - ease_out((t - sp["from"]) / 0.35)), alpha=clamp((t - sp["from"]) / 0.12) * (1 - clamp((t - sp["to"]) / 0.2)))
