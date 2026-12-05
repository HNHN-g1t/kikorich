"""Frame-accurate mix of the concept movie from blender/events_all.json and audio/master/.

python3 audio_mix.py            -> audio/mix/kikorich_mix_48k24.wav (+ missing-asset report)
python3 audio_mix.py --clicks   -> audio/mix/sync_check.wav (click on every event frame; for checking sync only)

Each one-shot is placed so its detected attack (onset) lands exactly on the contact frame.
Per-event: variant rotation, +-3% pitch, gain, constant-power pan. Forest and room reverbs are separate
synthetic IRs (FFT convolution). Beds loop with crossfades. Final safety limiter at -1 dBFS only.
"""
import os, sys, json, math, random, subprocess
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
FPS = 30
DUR = 60.0 + 2.5
N = int(DUR * SR)
EVENTS = json.load(open(os.path.join(ROOT, 'blender', 'events_all.json')))
MAN = json.load(open(os.path.join(ROOT, 'audio', 'sound_manifest.json')))
SPACE = {k: v.get('space', 'forest') for k, v in MAN.items() if not k.startswith('_')}
SPACE.update({'ROOM_TONE_EVENING': 'room'})
INDOOR_FROM = 1500 / FPS
# per-sound gain trims on top of each event's gain_db (mix balance decisions)
ID_GAIN_DB = {'LOG_SPLIT': 6.0,     # the PAKAAN is the star: +6 dB over everything else
              'WOOD_LAND': 6.0,     # the KARAN of split pieces hitting the ground, right after each PAKAAN
              'STOVE_FIRE': 4.0}    # keep the closing fire at its old level after the overall trim
MUTE = {'FOREST_AMBIENCE', 'EVENING_AMBIENCE', 'ROOM_TONE_EVENING'}   # no ambience beds (user decision)
# takes left out of rotation by the pleasantness pass (audio/pleasant_scores.json):
# gritty PAKAANs (roughness > 0.55), the two harshest branch cuts, the fizzier fire take
EXCLUDE = {'LOG_SPLIT_07', 'LOG_SPLIT_09', 'LOG_SPLIT_10', 'LOG_SPLIT_11', 'LOG_SPLIT_12',
           'BRANCH_CUT_06', 'BRANCH_CUT_07', 'BRANCH_LAND_02', 'STOVE_FIRE_02', 'WOOD_LAND_06'}
PITCH_SEMI = 0.0                    # no resampling-based pitch variation (variety comes from take rotation)
PEAK_TARGET_DB = -1.5               # whole mix is scaled so its peak sits here BEFORE the safety limiter


def load(path):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                       capture_output=True, check=True).stdout
    return np.frombuffer(b, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def write(path, x):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
                    '-c:a', 'pcm_s24le', path], input=np.clip(x, -1, 1).astype(np.float32).tobytes(), check=True)


def pitch(x, ratio):
    if abs(ratio - 1) < 1e-4:
        return x
    n = int(len(x) / ratio)
    t = np.arange(n) * ratio
    return np.stack([np.interp(t, np.arange(len(x)), x[:, c]) for c in range(2)], axis=1)


def pan(x, p):
    a = (p + 1) * math.pi / 4
    return x * np.array([math.cos(a), math.sin(a)]) * math.sqrt(2)


def ir(decay_s, pre_ms, density, seed, bright):
    rnd = np.random.default_rng(seed)
    n = int(decay_s * 1.5 * SR)
    t = np.arange(n) / SR
    noise = rnd.standard_normal((n, 2))
    e = np.exp(-6.9 * t / decay_s)
    h = noise * e[:, None] * density
    # darken the tail (one-pole lowpass, coefficient grows with time)
    out = np.zeros_like(h)
    y = np.zeros(2)
    for i in range(0, n, 64):
        a = min(0.95, bright + (1 - bright) * (i / n) * 0.9)
        seg = h[i:i + 64]
        for j in range(len(seg)):
            y = a * y + (1 - a) * seg[j]
            out[i + j] = y
    pre = int(pre_ms / 1000 * SR)
    return np.vstack([np.zeros((pre, 2)), out])


def convolve(x, h):
    L = len(x) + len(h) - 1
    nfft = 1 << (L - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nfft, axis=0) * np.fft.rfft(h, nfft, axis=0), nfft, axis=0)[:len(x)]
    return y


def limiter(x, ceil_db=-1.0):
    c = 10 ** (ceil_db / 20)
    pk = np.abs(x).max(axis=1)
    g = np.minimum(1.0, c / np.maximum(pk, 1e-9))
    # lookahead / release smoothing (5 ms attack, 120 ms release)
    w = int(0.005 * SR)
    g = np.minimum.accumulate(g[::-1])[::-1] if False else g
    gm = np.convolve(g, np.ones(w) / w, mode='same')
    gm = np.minimum(g, gm)
    rel = math.exp(-1 / (0.12 * SR))
    out = np.empty_like(gm)
    cur = 1.0
    for i in range(len(gm)):
        cur = gm[i] if gm[i] < cur else rel * cur + (1 - rel) * gm[i]
        out[i] = cur
    return x * out[:, None]


def main(clicks=False):
    idx_p = os.path.join(ROOT, 'audio', 'master', 'index.json')
    idx = json.load(open(idx_p)) if os.path.exists(idx_p) else {}
    idx = {k: [t for t in v if t['file'][:-4] not in EXCLUDE] or v for k, v in idx.items()}
    cache = {}
    dry = np.zeros((N, 2))
    send_f = np.zeros((N, 2))
    send_r = np.zeros((N, 2))
    missing = {}
    rnd = random.Random(2026)
    for e in EVENTS:
        sid = e['sound']
        if sid in MUTE:
            continue
        t = e['frame'] / FPS
        g = 10 ** ((e.get('gain_db', 0) + ID_GAIN_DB.get(sid, 0.0)) / 20)
        if clicks:
            n = int(0.02 * SR)
            c = np.sin(2 * math.pi * (1500 if sid in ('LOG_SPLIT', 'AXE_IMPACT') else 900) * np.arange(n) / SR)
            c *= np.exp(-np.arange(n) / (0.004 * SR)) * 0.5
            i0 = int(t * SR)
            dry[i0:i0 + n] += np.stack([c, c], 1) * g
            continue
        takes = idx.get(sid, [])
        if not takes:
            missing[sid] = missing.get(sid, 0) + 1
            continue
        tk = takes[e.get('var', 0) % len(takes)]
        if tk['file'] not in cache:
            cache[tk['file']] = load(os.path.join(ROOT, 'audio', 'master', tk['file']))
        x = cache[tk['file']]
        if tk.get('loop'):
            end_t = e.get('loop_to', e['frame'] + 300) / FPS
            need = int((end_t - t) * SR)
            reps = []
            xf = int(0.4 * SR)
            body = x
            while sum(len(r) for r in reps) < need + xf:
                reps.append(body)
            y = reps[0].copy()
            for r in reps[1:]:
                fade = np.linspace(0, 1, xf)[:, None]
                y[-xf:] = y[-xf:] * (1 - fade) + r[:xf] * fade
                y = np.vstack([y, r[xf:]])
            y = y[:need]
            k = int(1.0 * SR)
            y[:k] *= np.linspace(0, 1, k)[:, None]
            y[-k:] *= np.linspace(1, 0, k)[:, None]
            onset = 0.0
        else:
            y = pitch(x, 2 ** (rnd.uniform(-PITCH_SEMI, PITCH_SEMI) / 12))
            onset = tk['onset_s']
        y = pan(y, e.get('pan', 0.0)) * g
        i0 = int(round((t - onset) * SR))
        a, b = max(0, i0), min(N, i0 + len(y))
        if b <= a:
            continue
        seg = y[a - i0:b - i0]
        dry[a:b] += seg
        if SPACE.get(sid, 'forest') == 'room' or t >= INDOOR_FROM:
            send_r[a:b] += seg * 0.15
        else:
            send_f[a:b] += seg * 0.10
    if clicks:
        write(os.path.join(ROOT, 'audio', 'mix', 'sync_check.wav'), dry)
        print('sync_check.wav written,', len(EVENTS), 'events')
        return
    # ambience beds (forest 0-50 s, evening/room 50 s-end) with crossfade at the scene change
    for sid, t0, t1, gdb in (('FOREST_AMBIENCE', 0.0, 50.6, 0.0), ('EVENING_AMBIENCE', 49.6, DUR, -8.0)):
        if sid in MUTE:
            continue
        takes = idx.get(sid, [])
        if not takes:
            missing[sid] = missing.get(sid, 0) + 1
            continue
        x = load(os.path.join(ROOT, 'audio', 'master', takes[0]['file']))
        need = int((t1 - t0) * SR)
        y = np.vstack([x] * (need // len(x) + 2))[:need] * 10 ** (gdb / 20)
        k = int(0.8 * SR)
        y[:k] *= np.linspace(0, 1, k)[:, None]
        y[-k:] *= np.linspace(1, 0, k)[:, None]
        a = int(t0 * SR)
        dry[a:a + need] += y[:N - a]
    rf = ir(0.9, 12, 0.03, 1, 0.55)      # open forest: sparse, longer, darker
    rr = ir(0.45, 4, 0.05, 2, 0.35)      # small log room: dense, short
    mix = dry + convolve(send_f, rf) + convolve(send_r, rr)
    # ending: everything but the fire fades during the last 0.8 s of picture; fire tail fades after
    pk = np.abs(mix).max()
    print(f'pre-limit peak {20*math.log10(max(pk,1e-9)):.2f} dBFS')
    # scale the whole mix down (never up) so transients are not squashed by the limiter
    trim = min(1.0, 10 ** (PEAK_TARGET_DB / 20) / max(pk, 1e-9))
    mix *= trim
    print(f'mix trim {20*math.log10(trim):.2f} dB')
    mix = limiter(mix, -1.0)
    out = os.path.join(ROOT, 'audio', 'mix', 'kikorich_mix_48k24.wav')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    write(out, mix)
    print('mix written', out)
    if missing:
        print('MISSING assets (events skipped):', json.dumps(missing))


if __name__ == '__main__':
    main(clicks='--clicks' in sys.argv)
