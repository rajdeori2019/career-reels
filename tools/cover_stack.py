"""Thumbnail text stack, shared by the reel opening (career_styles2.CoverStack) and the cover image (studio variants).

Approved 6 Dec 2026 on BM09, built from the TPH thumbnail playbook + second brain:
  - High-Contrast Question Box is the best first frame on the account (L2), Split Comparison / Head To Head hooks score
    STRONG, Bold Text Badge + one red/yellow accent, <= 8 words per box, max 3 boxes + a small credential pill.
  - The text must open a loop (a question the video answers), never give the answer away.

cover = {
  "badge":  "RECRUITER · 13+ YEARS",                 # small credential pill (white)
  "top":    "FINAL ROUND KI LAST LINE",              # optional dark context line (cover image only)
  "vs":     ["“NAHI SIR”", "1 SAWAAL"],    # Head To Head row: left = wrong (red, X), right = right (green, tick)
  "quote":  "“SAB CLEAR HAI”",             # or a single mistake quote (yellow, red X) instead of "vs"
  "result": "WOH 1 SAWAAL KYA HAI?",                 # the open loop: question box (black, yellow text) ...
  "result_style": "question",                        # ... or "red" (white on red) for a stakes line
  "size": 1.3                                        # bigger boxes when there are fewer words
}
RULE (Prafulla, 6 Dec 2026): max 6-7 words on the whole thumbnail. Pill and context line are optional extras; leave
them out when they push past 7 words.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

YEL, RED, GREEN, INK, WHT, BLACK = (255, 214, 0, 255), (229, 57, 53, 255), (0, 170, 80, 255), (26, 26, 26, 255), \
    (255, 255, 255, 255), (17, 17, 17, 240)
_FONTS = Path(__file__).parent / "fonts"


def font(size, bold=True):
    for n in (["Poppins-ExtraBold.ttf", "Poppins-Bold.ttf"] if bold else ["Poppins-Bold.ttf", "Poppins-SemiBold.ttf"]):
        p = _FONTS / n
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def box(text, f, fg, bg, padx=34, pady=18, rot=0, border=None):
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1))); b = d0.textbbox((0, 0), text, font=f)
    w, h = b[2] - b[0] + 2 * padx, b[3] - b[1] + 2 * pady
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=20, fill=bg, outline=border, width=6 if border else 0)
    d.text((padx - b[0], pady - b[1]), text, font=f, fill=fg)
    return im.rotate(rot, expand=True, resample=Image.BICUBIC) if rot else im


def badge_icon(kind, r=50):
    im = Image.new("RGBA", (2 * r + 8, 2 * r + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = r + 4
    d.ellipse([4, 4, 2 * r + 4, 2 * r + 4], fill=RED if kind == "x" else GREEN, outline=WHT, width=7)
    k = r * 0.42
    if kind == "x":
        d.line([(c - k, c - k), (c + k, c + k)], fill=WHT, width=12); d.line([(c - k, c + k), (c + k, c - k)], fill=WHT, width=12)
    else:
        d.line([(c - k, c + 2), (c - 6, c + k - 4), (c + k + 2, c - k + 2)], fill=WHT, width=12, joint="curve")
    return im


def _with_icon(b, icon):
    out = Image.new("RGBA", (b.width + int(icon.width * 0.7), b.height + icon.height // 2), (0, 0, 0, 0))
    out.alpha_composite(b, (0, icon.height // 2 - 8)); out.alpha_composite(icon, (b.width - int(icon.width * 0.3), 0))
    return out


def fit_w(im, w):
    return im if im.width <= w else im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)


def stack(cover, width=1040, with_top=True, with_result=True, scale=1.0):
    """Upper part (pill, context line, vs-row or quote, and the result unless drawn separately) as one RGBA image."""
    s = scale * cover.get("size", 1.0); parts = []
    if cover.get("badge"):
        parts.append(box(cover["badge"], font(int(34 * s), False), INK, WHT, int(24 * s), int(10 * s)))
    if with_top and cover.get("top"):
        parts.append(box(cover["top"], font(int(58 * s)), WHT, BLACK))
    if cover.get("vs"):
        left, right = cover["vs"]
        fz = int(76 * s)
        lb = _with_icon(box(left, font(fz), WHT, RED, int(28 * s), int(16 * s), rot=-2), badge_icon("x", int(44 * s)))
        rb = _with_icon(box(right, font(fz), INK, YEL, int(28 * s), int(16 * s), rot=2), badge_icon("tick", int(44 * s)))
        vs = box("VS", font(int(44 * s)), INK, WHT, int(16 * s), int(10 * s))
        gap = int(14 * s); w = lb.width + vs.width + rb.width + 2 * gap; h = max(lb.height, rb.height, vs.height)
        row = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        row.alpha_composite(lb, (0, (h - lb.height) // 2)); row.alpha_composite(vs, (lb.width + gap, (h - vs.height) // 2 + 8))
        row.alpha_composite(rb, (lb.width + vs.width + 2 * gap, (h - rb.height) // 2))
        parts.append(fit_w(row, width))
    elif cover.get("bubble"):
        parts.append(fit_w(bubble_box(cover["bubble"], int(64 * s)), width))
    elif cover.get("quote"):
        q = box(cover["quote"], font(int(104 * s)), INK, YEL, int(40 * s), int(18 * s), rot=-2)
        parts.append(fit_w(_with_icon(q, badge_icon("x", int(54 * s))), width))
    if with_result and cover.get("result"):
        parts.append(fit_w(result_box(cover, s), width))
    if not parts:
        return None
    gap = int(22 * s); w = max(p.width for p in parts); h = sum(p.height for p in parts) + gap * (len(parts) - 1)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for p in parts:
        im.alpha_composite(p, ((w - p.width) // 2, y)); y += p.height + gap
    return im


def result_box(cover, s=1.0):
    if cover.get("result_style") == "red_big":
        return red_big(cover["result"], int(130 * s))
    if cover.get("result_style", "question") == "red":
        return box(cover["result"], font(int(92 * s)), WHT, RED, int(38 * s), int(14 * s))
    return box(cover["result"], font(int(80 * s)), YEL, (12, 12, 12, 245), int(36 * s), int(18 * s), border=YEL)


def cover_image(img, cover, out, face_scale=None, put_head=None):
    """Cover / thumbnail: real frame (no cut-out), stack above the head, everything inside the 3:4 grid crop."""
    if cover.get("bubble"):
        return bubble_cover(img, cover, out)
    import numpy as np
    W, H = 1080, 1920
    if face_scale is None:   # fewer words -> more room for the face
        face_scale = 0.85 if (cover.get("badge") or cover.get("top")) else 1.0
    c = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    st = stack(cover, 1040, scale=1.0)
    top_y = 270
    head_at = put_head or (top_y + (st.height if st else 0) + 40)
    fr = img.convert("RGBA").resize((W, int(W * img.height / img.width)))
    g = np.asarray(fr.convert("L"), np.float32)[:, 400:680].mean(1)
    head = next((y for y in range(250, int(fr.height * 0.7)) if g[y] > 30), 450)
    fr = fr.resize((int(fr.width * face_scale), int(fr.height * face_scale)), Image.LANCZOS)
    m = Image.new("L", fr.size, 255); md = ImageDraw.Draw(m)
    for i in range(60): md.rectangle([i, 0, fr.width - 1 - i, fr.height - 1], outline=int(255 * i / 60))
    fr.putalpha(m)
    c.alpha_composite(fr, ((W - fr.width) // 2, head_at - int(head * face_scale)))
    if st is not None:
        c.alpha_composite(st, ((W - st.width) // 2, top_y))
    c.convert("RGB").save(out, quality=92)
    return out


# ---- "bubble" style (approved on BM09, 6 Dec 2026: option C) -------------------------------------------------------
# cover = {"bubble": "\u201cNAHI SIR, SAB CLEAR.\u201d", "result": "OFFER GAYA", "result_style": "red_big", "face_t": 0.17}
# Candidate's line in a white speech bubble + the verdict huge on red. Surprised face, filling the frame.
from PIL import ImageFilter, ImageEnhance


def bubble_box(text, fs=64):
    f = font(fs); d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1))); b = d0.textbbox((0, 0), text, font=f)
    px, py = 44, 26; w, h = b[2] - b[0] + 2 * px, b[3] - b[1] + 2 * py
    im = Image.new("RGBA", (w + 20, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w, h], 34, fill=WHT); d.polygon([(90, h - 4), (160, h - 4), (70, h + 50)], fill=WHT)
    d.text((px - b[0], py - b[1]), text, font=f, fill=INK)
    return im


def red_big(text, fs=140, rot=-3):
    f = font(fs); d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1))); b = d0.textbbox((0, 0), text, font=f)
    px, py = 52, 22; w, h = b[2] - b[0] + 2 * px, b[3] - b[1] + 2 * py
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 26, fill=(229, 40, 40, 255)); d.text((px - b[0], py - b[1]), text, font=f, fill=WHT)
    return im.rotate(rot, expand=True, resample=Image.BICUBIC)


def soft_shadow(im, blur=18, op=150, off=(0, 10)):
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * op / 255))
    out = Image.new("RGBA", (im.width + 80, im.height + 80), (0, 0, 0, 0)); s2 = Image.new("RGBA", im.size, (0, 0, 0, 255))
    s2.putalpha(a); out.alpha_composite(s2, (40 + off[0], 40 + off[1])); out.alpha_composite(im, (40, 40)); return out


def bubble_cover(img, cover, out, face_scale=1.15, head_at=700):
    """Cover / thumbnail in the bubble style: face large (fills the lower 2/3, sharpened), dark top with a soft red
    glow, bubble + red verdict above the head, everything inside the 3:4 grid crop."""
    import numpy as np
    W, H = 1080, 1920
    face = img.convert("RGB").resize((W, int(W * img.height / img.width)))
    face = ImageEnhance.Contrast(face.filter(ImageFilter.UnsharpMask(2, 80, 3))).enhance(1.06)
    g = np.asarray(face.convert("L"), np.float32)[:, 400:680].mean(1)
    head = next((y for y in range(250, int(face.height * 0.7)) if g[y] > 30), 450)
    fr = face.resize((int(W * face_scale), int(face.height * face_scale)), Image.LANCZOS)
    c = Image.new("RGB", (W, H), (0, 0, 0)); c.paste(fr, ((W - fr.width) // 2, head_at - int(head * face_scale))); c = c.convert("RGBA")
    a = np.zeros((H, W), np.float32); a[:head_at - 80] = 1; a[head_at - 80:head_at + 80] = np.linspace(1, 0, 160)[:, None]
    top = Image.new("RGBA", (W, H), (6, 6, 8, 255)); top.putalpha(Image.fromarray((a * 255).astype(np.uint8))); c.alpha_composite(top)
    glow = Image.new("L", (W, H), 0); ImageDraw.Draw(glow).ellipse([140, 300, 940, 700], fill=70)
    gl = Image.new("RGBA", (W, H), (229, 40, 40, 255)); gl.putalpha(glow.filter(ImageFilter.GaussianBlur(120))); c.alpha_composite(gl)
    y = 250
    if cover.get("bubble"):
        b = soft_shadow(fit_w(bubble_box(cover["bubble"]), 1000)); c.alpha_composite(b, ((W - b.width) // 2 - 20, y)); y += b.height - 70
    if cover.get("result"):
        r = soft_shadow(fit_w(red_big(cover["result"]), 1020)); c.alpha_composite(r, ((W - r.width) // 2, y))
    c.convert("RGB").save(out, quality=93)
    return out
