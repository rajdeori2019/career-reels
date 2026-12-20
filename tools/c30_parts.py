"""30-Day clip edits -> every reel (8 Dec 2026, Prafulla: edit all 90 reels with the approved BM09 Energy Cut recipe).

The 90 reels of a cycle are hook + MEAT + CTA combos of only ~28 recorded clips. Each clip is edited ONCE
(a "part" sheet: the editor's decisions for that clip, times in the clip's own seconds), and every reel is
assembled from its 3 parts:

  python c30_parts.py reel BM06_BH03_BC01 <framed_dir> <out_dir> [--win-root "D:/Prafulla Goal/tri-reel-studio"]
      -> <out_dir>/src_c30.mp4 (3 framed clips joined, no re-encode), <out_dir>/cutsheet.json, <out_dir>/spec.json

Part sheet (specs/parts/<ID>.json), same keys as an energy_cut cut sheet, times local to the clip:
  {"id": "BM09", "kind": "meat", "lines": [...], "header": [...], "glitch_lines": [..], "stamp": {...},
   "typing_box": {...}, "build_card": {...}, "shake_line": 7, "punch_lines": [7, 11],     # meat parts
   "cover": {...}, "music_file": "...", "music_start": 41.1}                               # meat parts (thumbnail)
  hook parts: {"id": "BH01", "kind": "hook", "lines": [...]}
  CTA parts:  {"id": "BC01", "kind": "cta", "lines": [...], "comment_keyword": {"line": 1, "keyword": "JAWAB"}}
Line numbers inside a part are local (0 = the part's first line).
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = HERE.parent / "specs" / "parts"
GATE1 = ("8 Dec 2026: all 90 reels with the approved BM09 Energy Cut recipe (6 Dec): no background change, only the "
         "approved style sheet, an angle about every 3 s, graphics/SFX/VFX, every retake cut")


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True, check=True).stdout.strip())


def _shift_line(ln, off):
    ln = json.loads(json.dumps(ln))
    ln["islands"] = [[round(a + off, 3), round(b + off, 3)] for a, b in ln["islands"]]
    for k in ("label_to", "sticker_to"):
        if k in ln: ln[k] = round(ln[k] + off, 3)
    if "broll_at" in ln: ln["broll_at"] = [round(x + off, 3) for x in ln["broll_at"]]
    return ln


def cutsheet(hook, meat, cta, offs, source, handle="@iamprafz", account="iamprafz"):
    """Join 3 part sheets (offs = start of each clip in the joined source)."""
    lines, n = [], []
    for p, off in zip((hook, meat, cta), offs):
        n.append(len(lines))
        lines += [_shift_line(ln, off) for ln in p["lines"]]
    hm, mo = n[1], offs[1]
    cs = {"reel": f"{meat['id']}_{hook['id']}_{cta['id']}_{account}", "source": source, "speed": meat.get("speed", 1.2),
          "handle": handle, "lines": lines, "gate1": GATE1,
          "music_file": meat.get("music_file", ""), "music_start": meat.get("music_start", 0)}
    if meat.get("cover"): cs["cover"] = meat["cover"]
    if meat.get("header"):
        cs["header"] = [dict(h, from_line=h["from_line"] + hm, to_line=h["to_line"] + hm) for h in meat["header"]]
    for k in ("glitch_lines", "punch_lines"):
        if meat.get(k): cs[k] = [i + hm for i in meat[k]]
    if meat.get("splits"):
        cs["splits"] = [dict(x, **{"from": round(x["from"] + mo, 3), "to": round(x["to"] + mo, 3)}) for x in meat["splits"]]
    if meat.get("shake_line") is not None: cs["shake_line"] = meat["shake_line"] + hm
    if meat.get("stamp"): cs["stamp"] = dict(meat["stamp"], at=round(meat["stamp"]["at"] + mo, 3))
    if meat.get("typing_box"): cs["typing_box"] = dict(meat["typing_box"], line=meat["typing_box"]["line"] + hm)
    if meat.get("phone_alert"): cs["phone_alert"] = dict(meat["phone_alert"], line=meat["phone_alert"]["line"] + hm)
    if meat.get("tick_list"):
        tl = json.loads(json.dumps(meat["tick_list"])); tl["line"] += hm
        if "to_line" in tl: tl["to_line"] += hm
        tl["items"] = [[t, (x + mo if x >= 30 else x)] for t, x in tl["items"]]
        cs["tick_list"] = tl
    if meat.get("build_card"):
        bc = json.loads(json.dumps(meat["build_card"]))
        bc["line"] += hm
        if "to" in bc: bc["to"] = round(bc["to"] + mo, 3)
        bc["chips"] = [[t, x if x < 30 else round(x + mo, 3)] for t, x in bc.get("chips", [])]   # < 30 = seconds after line start
        if bc.get("badge") and bc["badge"][1] >= 30: bc["badge"] = [bc["badge"][0], round(bc["badge"][1] + mo, 3)]
        cs["build_card"] = bc
    if meat.get("myth"):
        my = dict(meat["myth"], line=meat["myth"]["line"] + hm)
        if "to" in my: my["to"] = round(my["to"] + mo, 3)
        cs["myth"] = my
    if cta.get("comment_keyword"):
        cs["comment_keyword"] = dict(cta["comment_keyword"], line=cta["comment_keyword"]["line"] + n[2])
    return cs


def cmd_reel(combo, framed, out, win_root=None, account="iamprafz"):
    m, h, c = combo.split("_")[:3]
    parts = {k: json.loads((PARTS / f"{k}.json").read_text(encoding="utf-8")) for k in (h, m, c)}
    framed, out = Path(framed), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    clips = [framed / f"{k}.mp4" for k in (h, m, c)]
    d = [dur(x) for x in clips]
    offs = [0.0, d[0], d[0] + d[1]]
    lst = out / "concat.txt"
    lst.write_text("".join(f"file '{x.resolve().as_posix()}'\n" for x in clips), encoding="utf-8")
    src = out / "src_c30.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(src)], check=True)
    source = src.as_posix()
    if win_root:      # the studio renders on Windows: give it the Windows path of the same file
        rel = src.resolve().as_posix().split("/tri-reel-studio/", 1)[-1]
        source = f"{win_root.rstrip('/')}/{rel}"
    cs = cutsheet(parts[h], parts[m], parts[c], offs, source, account=account)
    (out / "cutsheet.json").write_text(json.dumps(cs, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.path.insert(0, str(HERE))
    import energy_cut
    spec = energy_cut.build(cs)
    if "framed3" in str(framed):                    # raw recording: his face is in y 780-1920, nothing may sit there
        spec.setdefault("face_box", [780, 1920])
        spec["save"]["y"] = 560
        for e in spec["elements"]:
            if e["type"] == "tick_list": e["y"] = 470
    (out / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{combo}: {len(spec['segments'])} segments, {spec['segments'][-1][1]:.1f}s source, "
          f"~{sum(b - a for a, b in spec['segments']) / spec['speed']:.1f}s reel -> {out / 'spec.json'}")
    return spec


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 4 and a[0] == "reel":
        wr = a[a.index("--win-root") + 1] if "--win-root" in a else None
        cmd_reel(a[1], a[2], a[3], wr)
    else:
        print(__doc__)
