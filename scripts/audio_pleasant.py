"""Objective 'pleasantness' metrics for SFX takes (ASMR: warm, crisp but not piercing, clean tails).

python3 scripts/audio_pleasant.py [dir]   (default audio/master) -> table + audio/pleasant_scores.json
harsh_db : energy 2-5 kHz minus energy 200 Hz-2 kHz (ear's most sensitive, 'piercing' region)
warm_db  : energy 150-600 Hz minus energy 2-8 kHz (body vs. hiss)
sharp    : Zwicker-like sharpness proxy (loudness-weighted centroid, kHz) - high = shrill
rough    : 40-120 Hz envelope fluctuation (grit / buzz) relative to envelope mean
tail_db  : level of the last 15% vs peak (dirty / cut-off tails)
"""
import os, sys, glob, json, subprocess
import numpy as np
SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(p):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                       capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).astype(float)


def band(P, f, lo, hi):
    m = (f >= lo) & (f < hi)
    return 10 * np.log10(P[m].sum() + 1e-20)


def metrics(x):
    # analyse only the active part (within 30 dB of the loudest 20 ms)
    w = 960
    n = len(x) // w
    fr = x[:n * w].reshape(n, w)
    e = np.sqrt((fr ** 2).mean(1)) + 1e-12
    act = fr[e > e.max() * 10 ** (-30 / 20)].ravel()
    win = np.hanning(4096)
    if len(act) < 4096 + 1024:
        act = np.pad(act, (0, 4096 + 1024 - len(act)))
    segs = [act[i:i + 4096] * win for i in range(0, max(1, len(act) - 4096), 1024)] or [np.pad(act, (0, 4096 - len(act))) * win]
    P = np.mean([np.abs(np.fft.rfft(s)) ** 2 for s in segs], 0)
    f = np.fft.rfftfreq(4096, 1 / SR)
    harsh = band(P, f, 2000, 5000) - band(P, f, 200, 2000)
    warm = band(P, f, 150, 600) - band(P, f, 2000, 8000)
    # sharpness proxy: centroid on a bark-ish loudness weighting with extra weight above 3 kHz
    g = np.where(f > 3000, 1 + (f - 3000) / 4000, 1.0)
    L = P ** 0.23
    sharp = float((f * g * L).sum() / (L.sum() + 1e-20) / 1000)
    # roughness: modulation 40-120 Hz of the amplitude envelope
    env = np.abs(act)
    k = 48
    env = np.convolve(env, np.ones(k) / k, 'same')[::k]           # 1 kHz envelope
    E = np.abs(np.fft.rfft(env - env.mean())) ** 2
    fe = np.fft.rfftfreq(len(env), 1 / 1000)
    rough = float(np.sqrt(E[(fe > 40) & (fe < 120)].sum()) / (np.sqrt(E[(fe > 0.5)].sum()) + 1e-12))
    tail = x[int(len(x) * 0.85):]
    tail_db = 20 * np.log10(np.sqrt((tail ** 2).mean()) + 1e-12) - 20 * np.log10(np.abs(x).max() + 1e-12)
    return dict(harsh_db=round(harsh, 1), warm_db=round(warm, 1), sharp=round(sharp, 2), rough=round(rough, 3),
                tail_db=round(tail_db, 1))


if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'audio', 'master')
    res = {}
    for p in sorted(glob.glob(os.path.join(d, '*.wav')) + glob.glob(os.path.join(d, '*.mp3'))):
        res[os.path.splitext(os.path.basename(p))[0]] = metrics(load(p))
    json.dump(res, open(os.path.join(ROOT, 'audio', 'pleasant_scores.json'), 'w'), indent=1)
    for k, v in res.items():
        print(f"{k:22s} harsh {v['harsh_db']:6.1f}  warm {v['warm_db']:6.1f}  sharp {v['sharp']:5.2f}  rough {v['rough']:.3f}  tail {v['tail_db']:6.1f}")
