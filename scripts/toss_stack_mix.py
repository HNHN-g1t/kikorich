"""8 s "toss & stack" clip: the dwarf throws split firewood over his shoulder without looking, 18 pieces,
accelerating, landing in a cross-stack behind him (3 layers x 6 pieces, all parallel: top view IIIIII).

python3 scripts/toss_stack_mix.py
  -> audio/mix/toss_stack_8s.wav / .m4a      (the soundtrack)
  -> blender/events_toss_stack.json          (frame-exact pickup / throw / landing per piece, for the animation)

Timing: throw interval shrinks geometrically 0.55 s -> ~0.21 s, flight 0.40 s, last landing at 7.0 s.
Sound per layer: 1 = TOSS_KARAN_GROUND (dry clack on the base rails), 2 = TOSS_KARAN_ONWOOD ("kararan"),
3 = TOSS_KARAKARAN_TOP ("kara-karan"); TOSS_STACK_SETTLE closes. Pickup + a short "hyu" swish only on the first 3 throws; after that only the wood.
"""
import os, sys, json, math, random, subprocess
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_mix import load, pan, ir, convolve, SR  # noqa: E402
from asmr_pakan_karan import resample  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MST = os.path.join(ROOT, 'audio', 'master')
FPS = 30
DUR = 8.0
N_PIECES, PER_ROW = 18, 6
T0, T_LAST_LAND, FLIGHT, IV0 = 0.55, 7.0, 0.40, 0.55
# all landings use the rounded, rolling 'koron-koron' takes (user: most pleasant); the layer only shifts pitch
LAYER_SND = {1: 'TOSS_KARAKARAN_TOP', 2: 'TOSS_KARAKARAN_TOP', 3: 'TOSS_KARAKARAN_TOP'}
LAYER_CENTS = {1: -160, 2: -60, 3: 40}        # base rows ring a little deeper, the top a little brighter
LAYER_DB = {1: -1.5, 2: 0.0, 3: 0.5}          # the stack sounds fuller as it grows
EXCLUDE = {'TOSS_KARAKARAN_TOP_03',           # gritty (roughness 0.50)
           'TOSS_KARAKARAN_TOP_12',           # 2-5 kHz too strong (harsh +1.6 dB)
           'TOSS_WHOOSH_02', 'TOSS_WHOOSH_03'}  # low and breathy: read as panting, not a swish
SWISH_FIRST = 0                               # only the first throws get the hyu-tt swish (+ pickup); then wood only


def schedule():
    span = (T_LAST_LAND - FLIGHT) - T0
    lo, hi = 0.5, 1.0
    for _ in range(80):                       # ratio so that the 17 intervals add up to span
        r = (lo + hi) / 2
        s = IV0 * (1 - r ** (N_PIECES - 1)) / (1 - r)
        lo, hi = (r, hi) if s < span else (lo, r)
    ev, t, iv = [], T0, IV0
    for i in range(N_PIECES):
        row, slot = i // PER_ROW + 1, i % PER_ROW
        ev.append(dict(piece=i + 1, layer=row, slot=slot, throw_s=round(t, 4), land_s=round(t + FLIGHT, 4),
                       pickup_s=round(t - min(0.22, iv * 0.55 if i else 0.22), 4),
                       throw_f=round(t * FPS), land_f=round((t + FLIGHT) * FPS)))
        t += iv
        iv *= r
    return ev, r


# "quiet space" effect presets: (global pitch cents, reverb decay s, pre-delay ms, brightness (lower = brighter),
#  wet send, send high-pass Hz). 'dry' = the previous plain version.
FX = {'dry': (0, 0.9, 12, 0.55, 0.10, 0),
      'A':   (200, 2.2, 28, 0.22, 0.28, 450),    # a hushed hall: slightly higher knocks ringing out
      'B':   (350, 3.0, 40, 0.15, 0.45, 600)}    # stronger: bell-like wood, long airy tail


def hipass(x, hz):
    if not hz:
        return x
    n = len(x); X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(n, 1 / SR)
    X *= (1 / np.sqrt(1 + (hz / np.maximum(f, 1)) ** 4))[:, None]
    return np.fft.irfft(X, n, axis=0)


def main(preset='dry'):
    PITCH, DECAY, PRE, BRIGHT, WET, SEND_HP = FX[preset]
    ev, ratio = schedule()
    idx = json.load(open(os.path.join(MST, 'index.json')))
    takes = {k: [t for t in v if t['file'][:-4] not in EXCLUDE] for k, v in idx.items() if k.startswith('TOSS_')}
    cache = {}
    rnd = random.Random(8)
    N = int((DUR + 0.6) * SR)
    dry = np.zeros((N, 2))
    last, bags = {}, {}

    def put(sid, t, gain_db, p, cents=0.0, hp=0.0):
        pool = takes[sid]
        bag = bags.setdefault(sid, [])            # shuffle-bag: every take is used before any repeats
        if not bag:
            bag.extend(rnd.sample(pool, len(pool)))
            if len(bag) > 1 and bag[-1]['file'] == last.get(sid):
                bag[0], bag[-1] = bag[-1], bag[0]
        tk = bag.pop()
        last[sid] = tk['file']
        if tk['file'] not in cache:
            cache[tk['file']] = load(os.path.join(MST, tk['file']))
        ratio_ = 2 ** (cents / 1200)
        y = resample(cache[tk['file']], ratio_)
        if hp:                                   # zero-phase high-pass: removes the breathy low body of the swish
            n = len(y); Y = np.fft.rfft(y, axis=0); f = np.fft.rfftfreq(n, 1 / SR)
            Y *= (1 / np.sqrt(1 + (hp / np.maximum(f, 1)) ** 4))[:, None]
            y = np.fft.irfft(Y, n, axis=0)
        y = pan(y, p) * 10 ** (gain_db / 20)
        i0 = int(round((t - tk['onset_s'] / ratio_) * SR))
        a, b = max(0, i0), min(N, i0 + len(y))
        dry[a:b] += y[a - i0:b - i0]
        return tk['file'][:-4]

    for e in ev:
        p_land = -0.45 + 0.18 * e['slot']                 # the 6 slots spread left -> right behind him
        if e['piece'] <= SWISH_FIRST:
            e['pickup_take'] = put('TOSS_PICKUP', e['pickup_s'], -15 + rnd.uniform(-1.5, 1.0), 0.1)
            e['whoosh_take'] = put('TOSS_WHOOSH', e['throw_s'], -12 + rnd.uniform(-1.0, 1.0), 0.15,
                                   cents=150 + 60 * e['piece'], hp=900)
        e['land_take'] = put(LAYER_SND[e['layer']], e['land_s'], LAYER_DB[e['layer']] + rnd.uniform(-1.2, 0.8),
                             p_land, rnd.uniform(-30, 30) + LAYER_CENTS[e['layer']] + PITCH)   # stack rings a touch higher as it grows
    settle_t = ev[-1]['land_s'] + 0.28
    put('TOSS_STACK_SETTLE', settle_t, -4.0, 0.05)
    wet = convolve(hipass(dry, SEND_HP) * WET, ir(DECAY, PRE, 0.03, 1, BRIGHT))
    mix = dry + wet
    mix *= 10 ** (-1.5 / 20) / np.abs(mix).max()
    mix = mix[:int(DUR * SR)]
    k = int(0.6 * SR)
    mix[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
    out = os.path.join(ROOT, 'audio', 'mix', 'toss_stack_8s' + ('' if preset == 'dry' else '_fx' + preset))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
                    '-c:a', 'pcm_s24le', out + '.wav'], input=mix.astype(np.float32).tobytes(), check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out + '.wav', '-c:a', 'aac', '-b:a', '256k', out + '.m4a'], check=True)
    meta = dict(fps=FPS, duration_s=DUR, pieces=N_PIECES, per_layer=PER_ROW, flight_s=FLIGHT, interval_ratio=round(ratio, 5),
                settle_s=round(settle_t, 3), settle_f=round(settle_t * FPS),
                note='layer 1..3 bottom->top, slot 0..5 left->right seen from the camera; all pieces parallel (top view IIIIII)',
                events=ev)
    json.dump(meta, open(os.path.join(ROOT, 'blender', 'events_toss_stack.json'), 'w'), indent=1)
    for e in ev:
        print(f"{e['piece']:2d} L{e['layer']} s{e['slot']} throw {e['throw_s']:.2f}s(f{e['throw_f']}) land {e['land_s']:.2f}s(f{e['land_f']}) {e['land_take']}")
    print('ratio', round(ratio, 4), '->', out + '.m4a')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'dry')   # no reverb effect (user: unnatural)
