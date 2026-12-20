"""30-Day "Energy Cut" (approved by Prafulla on BM09, 6 Dec 2026): webcam / landscape clips, real room, no
background change, a new camera angle at least every 2.8 s, stock cutaways, a graphic on almost every line, SFX.

Two steps:
  python energy_cut.py frame  <src.mp4 (assembled 1080x1920, landscape strip at the bottom)> <out.mp4>
      -> moves you into the upper half (face where approved reels have it), dark wall above, jacket fades to
         black below, so words and captions sit on your chest, never on your face. No cut-out, no new background.
  python energy_cut.py spec   <cutsheet.json> <spec.json>
      -> engine spec from a cut sheet (the editor's decisions). Then: spec_lint, cut, storyboard, render.

Cut sheet (times in SOURCE seconds; islands = stretches of speech to KEEP, picked with retake_ear.py + transcript):
{
 "reel": "BM09_BH01_BC01_iamprafz", "source": ".../src_real.mp4", "speed": 1.2, "handle": "@iamprafz",
 "cover": {"bubble": "\u201cNAHI SIR, SAB CLEAR.\u201d", "result": "OFFER GAYA",  # thumbnail (approved look): opening 2.6 s
           "result_style": "red_big", "face_t": 0.17},                                  # + cover; MAX 7 WORDS; face_t = cover frame
 # Cover text rule: build it from a TPH hook that scores OK/STRONG (check_hook_history), never give the answer away.
 "music_file": ".../Music/x.mp3", "music_start": 41.1,
 "lines": [ {"islands": [[27.77, 28.04], [28.46, 29.66]], "text": "Aap kuch aur bolte ho, ...",
             "kw": {"small": "...", "big": "HR SUNTA HAI", "dt": 2.2, "dur": 1.6, "color": "yellow", "plate": false},  # or a list
             "label": "HR", "broll": "path/clip.mp4", "broll_at": [52.28, 53.58], "sticker": "cross"} , ...],
 "header": [{"num": "#1", "text": "Galti", "from_line": 5, "to_line": 7}, ...],
 "glitch_lines": [5, 8],                                    # X4 at the start of these lines (section turns)
 "stamp": {"text": "Yahin gaya offer", "at": 73.6, "dur": 0.6},      # P5
 "typing_box": {"line": 10, "text": "...", "label": "Aap"},          # P6
 "build_card": {"line": 11, "title": "...", "chips": [["Interest dikhta hai", 0.6], ["...", 171.6]], "badge": ["Sahi", 172.6]},
 "comment_keyword": {"line": 13, "keyword": "JAWAB"},                 # E2, E1 Save & Share follows the last line
 "shake_line": 7, "punch_lines": [7, 11]                              # one shake, max two punch-ins (style guide)
}
"""
import json, os, subprocess, sys
from pathlib import Path

ENERGY_LOOK = {"brightness": 0.045, "contrast": 1.12, "saturation": 1.15, "vibrance": 0.2, "gamma": 1.05,
               "warm": 0.03, "vignette": 0.2}
FRAMES = [[1.0, 1.03], [1.11, 1.13], [1.05, 1.07]]      # wide / close / medium, never the same twice in a row
MAX_SHOT = 2.8                                          # a new angle at least every 2.8 s
PRE, POST, MERGE = 0.06, 0.10, 0.30                     # handles around kept speech; gaps < 0.3 s stay natural


def cmd_frame(src, out, strip_h=1050, top=300):
    """Landscape strip (bottom of the assembled canvas) -> moved up, dark top, jacket fading to black."""
    import numpy as np
    from PIL import Image
    a = np.zeros((1920, 1080), np.float32)
    a[:top] = 1; a[top:top + 160] = np.linspace(1, 0, 160)[:, None] ** 1.5
    a[top + 780:top + 1080] = np.linspace(0, 1, 300)[:, None] ** 1.2; a[top + 1080:] = 1
    rgba = np.zeros((1920, 1080, 4), np.uint8); rgba[..., 3] = (a * 255).astype(np.uint8)
    fade = Path(out).with_suffix(".fade.png"); Image.fromarray(rgba, "RGBA").save(fade)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-i", str(fade), "-filter_complex",
                    f"[0:v]crop=1080:{strip_h}:0:{1920 - strip_h},scale=1080:1080,pad=1080:1920:0:{top}:black[v];"
                    "[v][1:v]overlay=0:0,format=yuv420p", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "17",
                    "-c:a", "copy", str(out)], check=True)
    print(f"wrote {out}")


def _first_kw(ln):
    k = ln.get("kw") or {}
    return k[0] if isinstance(k, list) and k else (k if isinstance(k, dict) else {})


def build(cs):
    speed = cs.get("speed", 1.2)
    lines = cs["lines"]
    segs = []
    for ln in lines:
        for a, b in ln["islands"]:
            a, b = round(a - PRE, 2), round(b + POST, 2)
            if segs and a - segs[-1][1] <= MERGE and a > segs[-1][0]:
                segs[-1][1] = b
            else:
                segs.append([a, b])
    segs.append([segs[-1][1], round(segs[-1][1] + 1.3, 2)])          # hold for the Save & Share pill

    def out(t):
        acc = 0.0
        for a, b in segs:
            if t < a: return acc / speed
            if t <= b: return (acc + t - a) / speed
            acc += b - a
        return acc / speed

    def src_at(o):
        acc = 0.0
        for a, b in segs:
            if acc + (b - a) >= o * speed: return a + o * speed - acc
            acc += b - a
        return segs[-1][1]

    dur = out(1e9)
    L = {i: (ln["islands"][0][0], ln["islands"][-1][1]) for i, ln in enumerate(lines)}
    starts = sorted({round(out(a), 3) for a, _ in segs})
    shots = []
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else dur
        n = max(1, -(-(e - s) // MAX_SHOT))
        shots += [s + k * (e - s) / n for k in range(int(n))]
    zoom = [[round(t, 3), *FRAMES[i % 3]] for i, t in enumerate(shots)]

    els, sfx, broll, stickers = [], [["whoosh", L[0][0]]], [], []
    cov = cs.get("cover")
    cov_to = round(src_at(2.6), 2) if cov else None
    if isinstance(cov, dict):        # approved thumbnail opening: credential pill + quote with red X above the head, result on the chest
        els.append({"type": "cover_stack", **{k: cov[k] for k in ("badge", "vs", "quote", "bubble", "result", "result_style", "size") if k in cov},
                    "from": L[0][0] - PRE - 0.1, "to": round(src_at(2.6), 2), "y": 110, "result_y": 1330})
    elif cov:
        els.append({"type": "cover_card", "text": cov, "from": L[0][0] - PRE - 0.1, "to": round(src_at(2.6), 2), "y": 205})
    for i, ln in enumerate(lines):
        a, b = L[i]
        for k in ([ln["kw"]] if isinstance(ln.get("kw"), dict) else ln.get("kw") or []):
            at = a + k.get("dt", 0)
            if cov_to and at < cov_to + 0.05:           # never on top of the opening thumbnail's result box
                if cov_to + 0.05 + 0.6 > b + 0.6:
                    continue
                at = cov_to + 0.05
            els.append({"type": "keyword", "small": k.get("small", ""), "big": k["big"], "at": at, "dur": k.get("dur", 1.5),
                        "y": 1330, "size": k.get("size", 110), "color": k.get("color", "yellow"), **({"plate": True} if k.get("plate") else {})})
            sfx.append(["pop", at])
        if ln.get("number"):         # P3: a real number from the script rolls up on the chest
            nu = ln["number"]; at = max(a + nu.get("dt", 0), (cov_to or 0) + 0.05)
            els.append({"type": "number", "value": nu["value"], "start": nu.get("start", 0), "prefix": nu.get("prefix", ""),
                        "suffix": nu.get("suffix", ""), "from": at, "to": at + nu.get("dur", 1.8), "roll": nu.get("roll", 0.8),
                        "y": nu.get("y", 1330), "size": nu.get("size", 130)}); sfx.append(["pop", at])
        if ln.get("rising"):         # H3: headline rises in letter by letter, underline sweeps under the key word
            rh = ln["rising"]; at = max(a + rh.get("dt", 0), (cov_to or 0) + 0.05)
            els.append({"type": "rising_headline", "text": rh["text"], "key": rh.get("key", ""), "from": at,
                        "to": at + rh.get("dur", 1.8), "y": rh.get("y", 1330), "size": rh.get("size", 92)}); sfx.append(["whoosh", at])
        if ln.get("label"):
            els.append({"type": "skit_label", "text": ln["label"], "from": a, "to": ln.get("label_to", b), "y": 1250})
        if ln.get("broll"):
            s0, s1 = ln.get("broll_at", [a - 0.06, b + 0.1])
            broll.append({"start": s0, "end": s1, "clip": ln["broll"]}); sfx.append(["swish", s0])
        if ln.get("sticker"):
            stickers.append({"kind": ln["sticker"], "from": a, "to": ln.get("sticker_to", b), "x": 930, "y": 1080})
    for h in cs.get("header", []):
        els.append({"type": "header", "y": 110, "items": [{"num": x["num"], "text": x["text"], "from": L[x["from_line"]][0],
                                                            "to": L[x["to_line"]][1]} for x in cs["header"]]})
        break
    if cs.get("stamp"):
        st = cs["stamp"]
        els.append({"type": "stamp", "text": st["text"], "from": st["at"], "to": st["at"] + st.get("dur", 0.6), "y": 700,
                    "size": 84, "plate": True}); sfx.append(["whoosh", st["at"]])
    if cs.get("phone_alert"):                      # B7 notification slides down above his head
        pa = cs["phone_alert"]; a, b = L[pa["line"]]; at = a + pa.get("dt", 0)
        els.append({"type": "phone_alert", "app": pa.get("app", "Mail"), "title": pa["title"], "body": pa.get("body", ""),
                    "from": at, "to": at + pa.get("dur", 2.4), "y": 300}); sfx.append(["chime", at])
    if cs.get("tick_list"):                        # B5 items tick off as he says them (below his chin)
        tl = cs["tick_list"]; a = L[tl["line"]][0]; b = L[tl.get("to_line", tl["line"])][1]
        els.append({"type": "tick_list", "from": a, "to": b + tl.get("hold", 0.8), "side": "center", "w": tl.get("w", 560), "y": tl.get("y", 1610), "row": 54, "font": 36,
                    "items": [{"text": t, "at": (a + x if x < 30 else x)} for t, x in tl["items"]]}); sfx.append(["pop", a])
    if cs.get("typing_box"):
        tb = cs["typing_box"]; a, b = L[tb["line"]]
        els.append({"type": "typing_box", "label": tb.get("label", "Aap"), "text": tb["text"], "size": 38, "w": 1040,
                    "from": a, "to": b + 0.6, "type_dur": tb.get("type_dur", 3.0), "y": 270}); sfx.append(["chime", a])
    if cs.get("build_card"):
        bc = cs["build_card"]; a, b = L[bc["line"]]
        el = {"type": "build_card", "title": bc["title"], "icon": bc.get("icon", "?"), "from": a, "to": bc.get("to", b), "y": 200,
              "chips": [{"text": t, "at": (a + x if x < 30 else x)} for t, x in bc.get("chips", [])]}
        if bc.get("badge"): el["badge"] = {"text": bc["badge"][0], "at": bc["badge"][1]}
        els.append(el); sfx.append(["chime", a])
    if cs.get("myth"):                 # H4: wrong belief struck through in red, the truth replaces it (chest, like keywords)
        my = cs["myth"]; a, b = L[my["line"]]
        st = a + my.get("strike_dt", 0.8)
        els.append({"type": "myth", "myth": my["myth"], "truth": my["truth"], "from": a, "to": my.get("to", b + 0.5),
                    "strike_at": st, "truth_at": a + my.get("truth_dt", my.get("strike_dt", 0.8) + 0.5), "y": my.get("y", 1330),
                    "size": my.get("size", 64)}); sfx += [["swish", st]]
    if cs.get("comment_keyword"):
        ck = cs["comment_keyword"]; a = L[ck["line"]][0] + 0.2
        els.append({"type": "comment_keyword", "keyword": ck["keyword"], "from": a, "y": 1300}); sfx.append(["chime", a])
    last = L[len(lines) - 1][1]
    sfx.append(["chime", last + 0.15])
    effects = [{"type": "glitch", "at": L[i][0] - 0.05, "dur": 0.33} for i in cs.get("glitch_lines", [])]
    sfx += [["swish", L[i][0]] for i in cs.get("glitch_lines", [])]
    # 8 Dec 2026: recruiter screen on top, him below (L2) while he talks about the dashboard
    for sp_ in cs.get("splits", []):
        effects.append({"type": "split", "from": sp_["from"], "to": sp_["to"], "clip": sp_["clip"], "top": sp_.get("top", 0.46),
                        "face_y": sp_.get("face_y", 0.6), "person_zoom": sp_.get("person_zoom", 0.92)})
        sfx.append(["swish", sp_["from"]])
    codes = ["C5", "L1", "M1", "P6", "B9", "B10", "B11", "E1", "E2", "M3", "S1", "S2", "G1", "A1", "X4", "P5", "R1"]
    codes += sorted({{"cross": "K6", "check": "K5", "question": "K2", "briefcase": "K7", "share": "K8", "link": "K3",
                      "chat": "K1", "doc": "K4"}[s["kind"]] for s in stickers})
    if any(ln.get("label") for ln in lines): codes.append("H2")
    if cs.get("myth"): codes.append("H4")
    if cs.get("phone_alert"): codes.append("B7")
    if cs.get("tick_list"): codes.append("B5")
    if any(ln.get("number") for ln in lines): codes.append("P3")
    if any(ln.get("rising") for ln in lines): codes.append("H3")
    have = {e["type"] for e in els}
    drop = {"P6": "typing_box", "B11": "build_card", "P5": "stamp", "E2": "comment_keyword", "B10": "header"}
    codes = [c for c in codes if c not in drop or drop[c] in have]
    if not effects: codes = [c for c in codes if c != "X4"]
    if cs.get("splits"): codes.append("L2")
    return face_safe({
        "speed": speed, "time_base": "source", "bg_change": False, "look": ENERGY_LOOK,
        "caption_style": {"style": "minimal", "y": 1480, "size": 52, "max_words": 4},
        "lufs": -14, "sfx_db": -22, "zoom_levels": [[1.0, 1.02], [1.02, 1.04]], "zoom": zoom, "zoom_origin": [0.5, 0.4],
        "energy": {"cut_flash": 0.12, "punch": 0.07},
        "reel": cs["reel"], "source": cs["source"], "segments": segs,
        "cover_text": cov if isinstance(cov, str) else " ".join([" VS ".join(cov.get("vs", [])), cov.get("quote", ""), cov.get("bubble", ""), cov.get("result", "")]).split() and " ".join(" ".join([" VS ".join(cov.get("vs", [])), cov.get("quote", ""), cov.get("bubble", ""), cov.get("result", "")]).split()),
        **({"cover": cov} if isinstance(cov, dict) else {}),
        "captions": [{"from": round(ln["islands"][0][0] - PRE, 2), "to": round(ln["islands"][-1][1] + POST, 2), "text": ln["text"]}
                     for ln in lines],
        "elements": els, "effects": effects, "stickers": stickers, "broll": broll, "bigwords": [],
        "save": {"at": last + 0.15, "text": "Save & Share", "share_icon": True, "handle": cs.get("handle", "@iamprafz"), "y": 1580},
        "punches": [L[i][0] + _first_kw(lines[i]).get("dt", 0) for i in cs.get("punch_lines", [])][:2],
        "shakes": [L[cs["shake_line"]][0] + 0.05] if cs.get("shake_line") is not None else [],
        "sfx": sorted(sfx, key=lambda x: x[1]),
        "music": True, "music_file": cs.get("music_file", ""), "music_start": cs.get("music_start", 0),
        "style_codes": codes,
        "approvals": {"gate1": cs.get("gate1", ""), "gate2": cs.get("gate2", "")},
    })


# 8 Dec 2026, his rules: he is cut out of the room (no zoom, picture as recorded at y=720..1920) on a background
# that rotates stripes -> green -> blue at every new point; NOTHING may cover his face or hair, so every text and
# sticker sits in the background above his head (his hair top is never above y~780, also at the 1.13 angle).
TOP_BIG = {"keyword", "number", "rising_headline", "stamp"}   # captions hide while these show
BG_CYCLE = ["stripes", "ink", "navy"]
def face_safe_cutout(spec):
    for e in spec["elements"]:
        t = e["type"]
        if t in TOP_BIG: e["y"] = 340
        elif t in ("myth", "comment_keyword"): e["y"] = 650
        elif t == "skit_label": e["y"] = 640
        elif t == "cover_stack": e["y"], e["result_y"] = 100, 330
        elif t == "build_card": e["y"] = 300
        elif t == "typing_box": e["y"] = 300
        elif t == "header": e["y"] = 110
    for st in spec["stickers"]:
        st["x"], st["y"], st["size"] = 960, 640, 130
    spec["caption_style"]["y"] = 540
    spec["save"]["y"] = 560                                  # Save & Share above his head too
    # background swaps: at the start, at every section header, then at least every ~9 s
    end = spec["save"]["at"] + 3
    cuts = [0.0] + [it["from"] for e in spec["elements"] if e["type"] == "header" for it in e["items"]] + [spec["save"]["at"]]
    cuts = sorted(set(round(c, 2) for c in cuts if 0 <= c < end))
    full = []
    for a, b in zip(cuts, cuts[1:] + [end]):
        n = max(1, int((b - a) // (9 * spec.get("speed", 1))))
        full += [a + (b - a) * k / n for k in range(n)]
    for i, a in enumerate(full):
        b = full[i + 1] if i + 1 < len(full) else end + 5
        spec["elements"].insert(0, {"type": "pop_bg", "pattern": BG_CYCLE[i % 3], "from": round(a, 2), "to": round(b + 0.15, 2),
                                    "outline": True, "doodles": False})
    spec["cutout"] = True
    return spec



# 8 Dec 2026, his rule: no text on his face. The face fills about y 400-1420 (1.13 zoom included).
# Big text goes below the chin and takes the caption spot (captions hide), small pills sit under the captions,
# labels and stickers go above the head.
BELOW_BIG = {"keyword", "number", "rising_headline", "stamp"}   # captions hide while these show
BELOW_SMALL = {"myth"}
ABOVE = {"skit_label": 255}
def face_safe_room(spec):
    # top-zone items that would sit on the small skit label: the label ends when they start
    tops = [(e["from"], e.get("to", 1e9)) for e in spec["elements"] if e["type"] in ("typing_box", "build_card", "phone_alert", "comment_keyword")]
    for e in spec["elements"]:
        if e["type"] == "skit_label":
            for a, b in tops:
                if e["from"] < a < e["to"]: e["to"] = round(a - 0.05, 2)
                elif a <= e["from"] < b: e["from"] = round(b + 0.05, 2)       # label waits until the item is gone
    spec["elements"] = [e for e in spec["elements"] if e["type"] != "skit_label" or e["to"] - e["from"] > 0.5]
    for e in spec["elements"]:
        if e["type"] == "comment_keyword": e["y"] = 260; continue
        t = e["type"]
        # 8 Dec 2026 23:40, his rule again: "text is coming in my face". The chin sits at ~y 1640 (1750 at the 1.13
        # angle), so the chest band is too close: every word now goes on the dark wall ABOVE his hair (hair top ~y 790).
        if t in BELOW_BIG: e["y"] = 560
        elif t in BELOW_SMALL: e["y"] = 600
        elif t in ABOVE: e["y"] = ABOVE[t]
        elif t == "cover_stack": e["result_y"] = 560
        elif t == "build_card": e["y"] = max(e.get("y", 200), 270)
    for st in spec["stickers"]:
        st["x"], st["y"], st["size"] = 960, 255, 150
    spec["caption_style"]["y"] = 690                  # captions above his head too, never on the mouth
    spec["face_box"] = [790, 1760]                   # hair top .. chin at the 1.13 angle (framed3), for spec_lint
    return spec



def face_safe(spec):
    """8 Dec 2026 22:29, his pick for the render: real room ("room", default). "cutout" = stripes/green/blue look."""
    return face_safe_cutout(spec) if os.environ.get("C30_LOOK", "room") == "cutout" else face_safe_room(spec)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "frame":
        cmd_frame(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 4 and sys.argv[1] == "spec":
        spec = build(json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")))
        Path(sys.argv[3]).write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"wrote {sys.argv[3]}: {len(spec['segments'])} segments, {len(spec['zoom'])} angles")
    else:
        print(__doc__)
