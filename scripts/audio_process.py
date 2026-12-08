"""Raw ElevenLabs takes -> edit masters (48 kHz / 24-bit WAV) + onset index.

audio/raw/<ID>_<NN>.mp3  ->  audio/master/<ID>_<NN>.wav, audio/master/index.json
- per-category EQ via ffmpeg (gentle: slightly nicer than reality, no loudness war)
- leading silence trimmed with 10 ms pre-roll, onset (attack) detected for frame sync
- one-shots peak-normalised to -3 dBFS, beds RMS-normalised, short tail fade
The original quality is preserved as far as possible: decoding happens once, processing in float.
"""
import os, sys, json, glob, subprocess
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'audio', 'raw')
MST = os.path.join(ROOT, 'audio', 'master')
SR = 48000
MAN = json.load(open(os.path.join(ROOT, 'audio', 'sound_manifest.json')))

# gentle per-category EQ (ffmpeg filter chains)
EQ = {
    'LOG_SPLIT': 'highpass=f=45,equalizer=f=140:t=q:w=1.0:g=1.5,equalizer=f=3800:t=q:w=1.2:g=2.0,equalizer=f=9000:t=h:w=2000:g=1.0',
    'AXE_IMPACT': 'highpass=f=55,equalizer=f=90:t=q:w=1.0:g=-2.0,equalizer=f=250:t=q:w=1.0:g=1.0,equalizer=f=2500:t=q:w=1.0:g=2.5',
    'TREE_CRACK': 'highpass=f=50,equalizer=f=2000:t=q:w=1.0:g=1.0',
    'MATCH_STRIKE': 'highpass=f=150,equalizer=f=4000:t=q:w=1.0:g=1.5',
    'WHISKEY_POUR': 'highpass=f=90,equalizer=f=1500:t=q:w=1.0:g=1.0',
    'STOVE_FIRE': 'highpass=f=50,equalizer=f=8000:t=h:w=2000:g=-1.5',
    'FOREST_AMBIENCE': 'highpass=f=60',
    'EVENING_AMBIENCE': 'highpass=f=60',
    'ROOM_TONE_EVENING': 'highpass=f=40',
    'WOOD_PLACE': 'highpass=f=50,equalizer=f=1500:t=q:w=1.0:g=2.0',
    'BRANCH_LAND': 'highpass=f=150,equalizer=f=4000:t=q:w=1.0:g=1.5',
    'LOG_DROP': 'highpass=f=40',
    'LOG_THUD': 'highpass=f=50,equalizer=f=800:t=q:w=1.0:g=1.0',
    'WOOD_CRACK_SMALL': 'highpass=f=100',
    'HORSE_CART': 'highpass=f=60',
    'STOVE_DOOR_OPEN': 'highpass=f=80',
    'STOVE_DOOR_CLOSE': 'highpass=f=60',
    'STOVE_LOAD': 'highpass=f=60',
    'FIRE_CATCH': 'highpass=f=50',
    'CHAIR_LEATHER': 'highpass=f=70',
    'BRANCH_CUT': 'highpass=f=120,equalizer=f=5000:t=q:w=1.2:g=2.0',
    'SAW_PUSH': 'highpass=f=80,equalizer=f=2500:t=q:w=1.0:g=1.0',
    'SAW_PULL': 'highpass=f=80,equalizer=f=1800:t=q:w=1.0:g=1.0',
    'TREE_FALL': 'highpass=f=28,equalizer=f=70:t=q:w=1.0:g=2.0',
    'WOOD_LAND': 'highpass=f=70',
    'WOOD_STACK': 'highpass=f=70,equalizer=f=250:t=q:w=1.0:g=1.0',
}
# long one-shots whose event frame is where the sound STARTS (not its loudest hit)
START_ALIGNED = {'HORSE_CART', 'WHISKEY_POUR'}
BEDS = {k for k, v in MAN.items() if not k.startswith('_') and (v.get('space') == 'bed' or v.get('loop'))}


# ---- ASMR tone matching -------------------------------------------------------------------
# Every take is measured in octave bands and gently EQ'd (zero-phase, smooth, bounded) toward a
# "pleasant" target: body in the low mids, no piercing 2-5 kHz, smooth rolled-off highs.
OCT = np.array([63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000], float)
TARGET = {   # dB per octave band, relative (only the shape matters)
    'wood':  [-14, -6, -2, 0, 0, -3, -8, -14, -24],   # PAKAAN, landings, stacking, axe: warm hollow wood
    'crisp': [-22, -14, -8, -4, -1, -2, -5, -11, -22], # branch cut, twigs, small crack, match: crisp not shrill
    'saw':   [-20, -12, -5, -1, 0, -2, -7, -13, -24],
    'fire':  [-12, -5, -1, 0, -1, -5, -10, -17, -28],  # cozy crackle, no fizz
}
TONE = {
    'LOG_SPLIT': 'wood', 'AXE_IMPACT': 'wood', 'WOOD_LAND': 'wood', 'WOOD_STACK': 'wood', 'WOOD_PLACE': 'wood',
    'LOG_DROP': 'wood', 'LOG_THUD': 'wood', 'STOVE_LOAD': 'wood', 'TREE_FALL': 'wood',
    'BRANCH_CUT': 'crisp', 'BRANCH_LAND': 'crisp', 'WOOD_CRACK_SMALL': 'crisp', 'MATCH_STRIKE': 'crisp',
    'TREE_CRACK': 'crisp', 'TOSS_KARAN_GROUND': 'wood', 'TOSS_KARAN_ONWOOD': 'wood', 'TOSS_KARAKARAN_TOP': 'wood',
    'TOSS_STACK_SETTLE': 'wood', 'TOSS_PICKUP': 'wood', 'SAW_PUSH': 'saw', 'SAW_PULL': 'saw', 'STOVE_FIRE': 'fire', 'FIRE_CATCH': 'fire',
}


def octave_levels(x):
    m = x.mean(1)
    P = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    lv = []
    for c in OCT:
        b = (f >= c / 2 ** 0.5) & (f < c * 2 ** 0.5)
        lv.append(10 * np.log10(P[b].sum() + 1e-20))
    return np.array(lv)


def tone_match(x, kind, strength=0.75, lo=-9.0, hi=4.0):
    t = np.array(TARGET[kind], float)
    m = octave_levels(x)
    ref = slice(2, 7)                        # align on 250 Hz - 4 kHz so overall level is untouched
    corr = (t - t[ref].mean()) - (m - m[ref].mean())
    corr = np.clip(corr * strength, lo, hi)
    n = len(x)
    N = 1 << (n + SR // 10).bit_length()      # padding avoids wrap-around
    f = np.fft.rfftfreq(N, 1 / SR)
    lf = np.log2(np.maximum(f, 20))
    g_db = np.interp(lf, np.log2(OCT), corr)  # smooth curve between octave points (flat beyond ends)
    g = 10 ** (g_db / 20)
    X = np.fft.rfft(x, N, axis=0)
    return np.fft.irfft(X * g[:, None], N, axis=0)[:n]


def decode(path, filt=None):
    cmd = ['ffmpeg', '-v', 'error', '-i', path]
    if filt:
        cmd += ['-af', filt + ',lowpass=f=15000']
    else:
        cmd += ['-af', 'lowpass=f=15000']
    cmd += ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    b = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(b, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def write_wav24(path, x):
    x = np.clip(x, -1, 1).astype(np.float32)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
                    '-c:a', 'pcm_s24le', path], input=x.tobytes(), check=True)


def db(x):
    return 20 * np.log10(max(x, 1e-12))


def env(x, win=96):
    m = np.abs(x).max(axis=1)
    k = np.ones(win) / win
    return np.convolve(m, k, mode='same')


def process(path):
    base = os.path.splitext(os.path.basename(path))[0]
    sid = base.rsplit('_', 1)[0]
    x = decode(path, EQ.get(sid))
    if sid in TONE:
        x = tone_match(x, TONE[sid])
    info = {'file': base + '.wav', 'id': sid, 'src': os.path.basename(path)}
    if sid in BEDS:
        rms = np.sqrt((x ** 2).mean())
        # bed level: -24 dBFS RMS. Crackly beds (crest > 21 dB, e.g. fire) go to -3 - min(crest, 27) dBFS RMS
        # and only the pops above that are soft-limited to a -3 dBFS ceiling, so the bed stays audible.
        crest = db(np.abs(x).max()) - db(rms)
        tgt = -24 if crest <= 21 else -3 - min(crest, 27)
        x *= 10 ** (tgt / 20) / max(rms, 1e-9)
        c, k = 10 ** (-3 / 20), 0.5
        a = np.abs(x) / c
        over = a > k
        a[over] = k + (1 - k) * np.tanh((a[over] - k) / (1 - k))
        x = np.sign(x) * a * c
        n = int(0.5 * SR)
        x[:n] *= np.linspace(0, 1, n)[:, None]
        x[-n:] *= np.linspace(1, 0, n)[:, None]
        info.update(onset_s=0.0, loop=True)
    else:
        e = env(x)
        pk = e.max()
        thr = pk * 10 ** (-40 / 20)                             # silence threshold: -40 dB re peak
        start = max(0, int(np.argmax(e > thr)) - int(0.010 * SR))
        x = x[start:]
        e = e[start:]
        # attack = first point reaching -12 dB re peak (the perceived hit)
        onset = int(np.argmax(e > pk * 10 ** (-12 / 20))) if sid not in START_ALIGNED else int(0.010 * SR)
        # trailing silence
        above = np.where(e > pk * 10 ** (-50 / 20))[0]
        end = min(len(x), above[-1] + int(0.05 * SR)) if len(above) else len(x)
        x = x[:end]
        nf = min(int(0.03 * SR), len(x) // 4)
        x[-nf:] *= np.linspace(1, 0, nf)[:, None] ** 2
        ni = int(0.002 * SR)
        x[:ni] *= np.linspace(0, 1, ni)[:, None]
        x *= 10 ** (-3 / 20) / max(np.abs(x).max(), 1e-9)      # peak -3 dBFS, dynamics untouched
        info.update(onset_s=round(onset / SR, 4), dur_s=round(len(x) / SR, 3), loop=False)
    write_wav24(os.path.join(MST, info['file']), x)
    return info


if __name__ == '__main__':
    os.makedirs(MST, exist_ok=True)
    idx = {}
    for p in sorted(glob.glob(os.path.join(RAW, '*.mp3')) + glob.glob(os.path.join(RAW, '*.wav'))):
        i = process(p)
        idx.setdefault(i['id'], []).append(i)
        print(f"{i['file']:28s} onset {i['onset_s']*1000:6.1f} ms  dur {i.get('dur_s', '-')}")
    json.dump(idx, open(os.path.join(MST, 'index.json'), 'w'), indent=1)
    print('assets:', sum(len(v) for v in idx.values()), 'ids:', len(idx))
