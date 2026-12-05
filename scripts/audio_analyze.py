"""Objective analysis of raw SFX takes: level, transient, decay, spectrum, stereo, event count."""
import sys, os, glob, json, subprocess, math
import numpy as np
SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load(p):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).reshape(-1, 2).astype(np.float64)

def db(x): return 20 * math.log10(max(x, 1e-12))

def env_db(x, ms=5):
    w = int(SR * ms / 1000); m = (x ** 2).mean(1)
    e = np.sqrt(np.convolve(m, np.ones(w) / w, 'same'))
    return 20 * np.log10(np.maximum(e, 1e-9))

def analyze(p):
    x = load(p); mono = x.mean(1)
    pk = np.abs(x).max(); rms = math.sqrt((x ** 2).mean())
    e = env_db(x, 5); emax = e.max(); ip = int(e.argmax())
    floor = np.percentile(e, 5)
    # onset: first crossing of -30 dB re max ; attack 10%->90% of envelope (linear amplitude)
    lin = 10 ** (e / 20); lm = lin.max()
    i10 = int(np.argmax(lin > 0.1 * lm)); i90 = int(np.argmax(lin > 0.9 * lm))
    on = int(np.argmax(e > emax - 30))
    # decay: time from peak until envelope falls 20 / 40 dB
    after = e[ip:]
    d20 = np.argmax(after < emax - 20) / SR if (after < emax - 20).any() else float('nan')
    d40 = np.argmax(after < emax - 40) / SR if (after < emax - 40).any() else float('nan')
    # transient count (peaks of 20 ms envelope rising > 9 dB within 30 ms)
    e20 = env_db(x, 20); hop = int(0.01 * SR); s = e20[::hop]
    rises = [i for i in range(3, len(s)) if s[i] - s[i - 3] > 9 and s[i] > emax - 25]
    ev = []
    for r in rises:
        if not ev or r - ev[-1] > 8: ev.append(r)
    # spectrum (whole file, power-weighted)
    n = 1 << 15
    seg = mono[max(0, ip - n // 8): max(0, ip - n // 8) + n]
    if len(seg) < n: seg = np.pad(seg, (0, n - len(seg)))
    S = np.abs(np.fft.rfft(seg * np.hanning(n))) ** 2; f = np.fft.rfftfreq(n, 1 / SR)
    tot = S.sum()
    bands = {'sub<80': (0, 80), 'low80-250': (80, 250), 'lowmid250-1k': (250, 1000), 'mid1-4k': (1000, 4000), 'high4-10k': (4000, 10000), 'air>10k': (10000, 24000)}
    bp = {k: round(10 * math.log10(max(S[(f >= a) & (f < b)].sum() / tot, 1e-12)), 1) for k, (a, b) in bands.items()}
    cent = float((S * f).sum() / tot)
    # bandwidth limit of the codec: highest freq with energy > -80 dB re max bin
    sm = np.convolve(S, np.ones(64) / 64, 'same'); top = f[np.where(10 * np.log10(sm / sm.max() + 1e-20) > -70)[0].max()]
    corr = float(np.corrcoef(x[:, 0], x[:, 1])[0, 1])
    lead_sil = on / SR
    return dict(file=os.path.basename(p), dur=round(len(x) / SR, 2), peak_dbfs=round(db(pk), 1), rms_dbfs=round(db(rms), 1),
                crest_db=round(db(pk) - db(rms), 1), lead_silence_ms=round(lead_sil * 1000), attack_ms=round((i90 - i10) / SR * 1000, 1),
                peak_at_ms=round(ip / SR * 1000), decay20_ms=round(d20 * 1000) if d20 == d20 else None,
                decay40_ms=round(d40 * 1000) if d40 == d40 else None, noise_floor_db_re_peak=round(floor - emax, 1),
                transients=len(ev), transient_times_s=[round(r * 0.01, 2) for r in ev][:12], centroid_hz=round(cent),
                bands_db=bp, bandwidth_hz=int(top), stereo_corr=round(corr, 2))

if __name__ == '__main__':
    res = [analyze(p) for p in sorted(glob.glob(os.path.join(ROOT, 'audio', 'raw', '*.mp3')))]
    json.dump(res, open(os.path.join(ROOT, 'audio', 'analysis_phase1.json'), 'w'), indent=1, ensure_ascii=False)
    for r in res:
        print(json.dumps(r, ensure_ascii=False))
