"""Retake ear: finds phrases he said twice by comparing the SOUND of every stretch of speech, not the transcript.

Whisper often writes a retake only once (or in another script), so transcript-only checks miss retakes.
This tool splits the audio on pauses, turns each stretch into MFCCs and checks, with subsequence DTW, whether
a stretch is heard again inside one of the next stretches (within 25 s). A low cost = the same words again.

    python retake_ear.py <audio-or-video> [--json out.json] [--from 0] [--to 9999]

Tested 6 Dec 2026 on BM09 (Teams webcam, Hinglish): every retake an editor found scored <= 4.0;
unrelated pairs scored 4.3-5.5 (median 4.8). Threshold 4.05. Numpy only (runs in the studio and in the VM).
"""
import argparse, json, re, subprocess, sys
import numpy as np

SR, HOP, NFFT = 16000, 160, 400


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def islands(path, db=-35, min_sil=0.15, min_len=0.12):
    err = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", f"silencedetect=n={db}dB:d={min_sil}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", err)]
    en = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", err)]
    out, t = [], 0.0
    for a, b in zip(st, en):
        if a - t > min_len:
            out.append((round(t, 2), round(a, 2)))
        t = b
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                               capture_output=True, text=True).stdout.strip() or 0)
    if len(st) > len(en):
        pass                                   # ends in silence
    elif dur - t > min_len:
        out.append((round(t, 2), round(dur, 2)))
    return out


def _mel_fb(n_mels=40, fmin=60, fmax=7600):
    hz2mel = lambda f: 2595 * np.log10(1 + f / 700.0)
    mel2hz = lambda m: 700 * (10 ** (m / 2595.0) - 1)
    pts = mel2hz(np.linspace(hz2mel(fmin), hz2mel(fmax), n_mels + 2))
    bins = np.floor((NFFT + 1) * pts / SR).astype(int)
    fb = np.zeros((n_mels, NFFT // 2 + 1), np.float32)
    for m in range(1, n_mels + 1):
        a, b, c = bins[m - 1], bins[m], bins[m + 1]
        for k in range(a, b): fb[m - 1, k] = (k - a) / max(1, b - a)
        for k in range(b, c): fb[m - 1, k] = (c - k) / max(1, c - b)
    return fb


_FB = _mel_fb()
_DCT = np.cos(np.pi / 40 * (np.arange(40)[None, :] + 0.5) * np.arange(20)[:, None]).astype(np.float32)


def mfcc(y):
    if len(y) < NFFT: y = np.pad(y, (0, NFFT - len(y)))
    n = 1 + (len(y) - NFFT) // HOP
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(n)[:, None]
    spec = np.abs(np.fft.rfft(y[idx] * np.hanning(NFFT), axis=1)) ** 2
    m = _DCT @ np.log(_FB @ spec.T + 1e-10)          # 20 x frames
    m = m[1:]
    return (m - m.mean(1, keepdims=True)) / (m.std(1, keepdims=True) + 1e-6)


def subseq_dtw(q, r):
    """Best match of q (d x n) anywhere inside r (d x m). Returns (cost per query frame, end frame in r)."""
    C = np.sqrt(((q.T[:, None, :] - r.T[None, :, :]) ** 2).sum(-1))   # n x m
    n, m = C.shape
    D = np.full((n, m), np.inf, np.float32)
    D[0] = C[0]
    for i in range(1, n):
        prev = D[i - 1]
        best = np.minimum(prev, np.concatenate([[np.inf], prev[:-1]]))   # from (i-1, j) or (i-1, j-1)
        row = C[i] + best
        for j in range(1, m):                                            # from (i, j-1)
            if row[j - 1] + C[i, j] < row[j]: row[j] = row[j - 1] + C[i, j]
        D[i] = row
    j = int(D[-1].argmin())
    return float(D[-1, j] / n), j


def find(path, t0=0.0, t1=1e9, window=25.0, ahead=8, thresh=4.05):
    y = load(path)
    isl = [(a, b) for a, b in islands(path) if a >= t0 and b <= t1]
    F = [mfcc(y[int(a * SR):int(b * SR)]) for a, b in isl]
    hits = []
    for i, (a, b) in enumerate(isl):
        for j in range(i + 1, min(len(isl), i + ahead)):
            c, d = isl[j]
            if c - b > window: break
            if F[i].shape[1] < 15 or F[j].shape[1] < 15: continue
            q, r, qi, ri = (F[i], F[j], i, j) if F[i].shape[1] <= F[j].shape[1] else (F[j], F[i], j, i)
            cost, end = subseq_dtw(q, r)
            if cost <= thresh:
                hits.append({"cost": round(cost, 2), "first": list(isl[i]), "again": list(isl[j]),
                             "short": list(isl[qi]), "inside": list(isl[ri]), "match_end": round(isl[ri][0] + end * HOP / SR, 2)})
    return isl, sorted(hits, key=lambda h: h["cost"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("media"); ap.add_argument("--json"); ap.add_argument("--from", dest="t0", type=float, default=0)
    ap.add_argument("--to", dest="t1", type=float, default=1e9); ap.add_argument("--thresh", type=float, default=4.05)
    a = ap.parse_args()
    isl, hits = find(a.media, a.t0, a.t1, thresh=a.thresh)
    print(f"{len(isl)} stretches of speech")
    for i, (s, e) in enumerate(isl): print(f"  [{i}] {s:7.2f}-{e:7.2f}")
    print(f"\n{len(hits)} likely retakes / repeats (lower = surer):")
    for h in hits:
        print(f"  {h['cost']:.2f}  {h['first'][0]:.2f}-{h['first'][1]:.2f}  said again in  {h['again'][0]:.2f}-{h['again'][1]:.2f}")
    if a.json:
        json.dump({"islands": isl, "repeats": hits}, open(a.json, "w"), indent=1)
