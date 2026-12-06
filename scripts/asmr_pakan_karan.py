"""ASMR loop: only the axe SPLIT ("PAKAAN") and the split pieces landing ("KARAN"), one cycle every 2.3 s.

python3 scripts/asmr_pakan_karan.py [cycles=13] -> audio/mix/asmr_pakan_karan.wav / .m4a

Variation per cycle (so it never sounds machine-repeated):
  - split take rotation (smooth takes only, never the same twice in a row)
  - 1 or 2 landing KARANs (both halves), 0.32-0.55 s after the split, second one softer
  - +-1.5 % band-limited pitch (FFT resampling, no interpolation grit), +-1.5 dB, small pan drift
  - +-45 ms timing humanisation around the 2.3 s grid
"""
import os, sys, json, math, random, subprocess
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_mix import load, pan, ir, convolve, SR  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MST = os.path.join(ROOT, 'audio', 'master')
PERIOD = 2.3
SPLITS = ['LOG_SPLIT_03', 'LOG_SPLIT_08', 'LOG_SPLIT_02', 'LOG_SPLIT_13', 'LOG_SPLIT_05', 'LOG_SPLIT_04', 'LOG_SPLIT_06']
LANDS = ['WOOD_LAND_02', 'WOOD_LAND_05', 'WOOD_LAND_03', 'WOOD_LAND_01', 'WOOD_LAND_04']


def resample(x, ratio):
    """band-limited pitch change: ratio > 1 -> higher/shorter"""
    if abs(ratio - 1) < 1e-4:
        return x
    n = len(x)
    m = int(round(n / ratio))
    X = np.fft.rfft(x, axis=0)
    k = m // 2 + 1
    Y = np.zeros((k, 2), complex)
    c = min(k, len(X))
    Y[:c] = X[:c]
    return np.fft.irfft(Y, m, axis=0) * (m / n)


def pick(pool, last, rnd):
    while True:
        p = rnd.choice(pool)
        if p != last:
            return p


def main(cycles=13):
    idx = json.load(open(os.path.join(MST, 'index.json')))
    onset = {t['file'][:-4]: t['onset_s'] for v in idx.values() for t in v}
    cache = {k: load(os.path.join(MST, k + '.wav')) for k in SPLITS + LANDS}
    rnd = random.Random(23)
    lead = 0.8
    N = int((lead + cycles * PERIOD + 2.5) * SR)
    dry = np.zeros((N, 2))
    log = []

    def put(name, t, gain_db, p, ratio):
        y = resample(cache[name], ratio)
        y = pan(y, p) * 10 ** (gain_db / 20)
        i0 = int(round((t - onset[name] / ratio) * SR))
        dry[i0:i0 + len(y)] += y[:N - i0]

    ls, ll = None, None
    for i in range(cycles):
        t = lead + i * PERIOD + rnd.uniform(-0.045, 0.045)
        s = pick(SPLITS, ls, rnd); ls = s
        put(s, t, rnd.uniform(-1.5, 1.5), rnd.uniform(-0.12, 0.12), 2 ** (rnd.uniform(-0.25, 0.25) / 12))
        # pieces fly apart: first landing
        n_land = 2 if rnd.random() < 0.6 else 1
        t1 = t + rnd.uniform(0.32, 0.48)
        p1 = rnd.choice([-1, 1]) * rnd.uniform(0.25, 0.5)
        l = pick(LANDS, ll, rnd); ll = l
        put(l, t1, rnd.uniform(-3.5, -1.5), p1, 2 ** (rnd.uniform(-0.3, 0.3) / 12))
        ev = [f'{t:6.2f}s PAKAAN {s[-2:]}', f'+{t1 - t:.2f} KARAN {l[-2:]}']
        if n_land == 2:
            t2 = t1 + rnd.uniform(0.09, 0.22)
            l2 = pick(LANDS, ll, rnd); ll = l2
            put(l2, t2, rnd.uniform(-8, -5), -p1 * rnd.uniform(0.6, 1.0), 2 ** (rnd.uniform(-0.3, 0.3) / 12))
            ev.append(f'+{t2 - t:.2f} karan {l2[-2:]}')
        log.append('  '.join(ev))
    wet = convolve(dry * 0.10, ir(0.9, 12, 0.03, 1, 0.55))
    mix = dry + wet
    mix *= 10 ** (-1.5 / 20) / np.abs(mix).max()
    k = int(1.5 * SR)
    mix[-k:] *= np.linspace(1, 0, k)[:, None]
    out = os.path.join(ROOT, 'audio', 'mix', 'asmr_pakan_karan')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
                    '-c:a', 'pcm_s24le', out + '.wav'], input=mix.astype(np.float32).tobytes(), check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out + '.wav', '-c:a', 'aac', '-b:a', '256k', out + '.m4a'], check=True)
    print('\n'.join(log))
    print(f'{len(mix) / SR:.1f} s ->', out + '.m4a')


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 13)
