"""Builds assets/instruments.json from MuseScore_General.sf3 (MIT license, see assets/INSTRUMENTS-LICENSE.txt).

  python3 tools/make_instruments.py path/to/MuseScore_General.sf3

Needs: numpy scipy soundfile imageio-ffmpeg. The soundfont itself (36 MB) is not stored in the repo.

Output: {name: {t: 's'|'d'|'k', s: [...]}}
  's' sustained instruments: samples {m: sounding pitch, d: mp3 base64, a, b: loop start/end in seconds}
       The audio is attack + two identical copies of one crossfaded loop period, so the loop is seamless
       whatever the MP3 decoder does with its encoder delay.
  'd' decaying instruments (plucked, e-piano, bass): {m, d}, no loop, natural decay with a fade-out
  'k' drum kit: {k: MIDI key, d}
"""
import base64, json, os, subprocess, sys, tempfile
from fractions import Fraction
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
import imageio_ffmpeg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sf2lib import SoundFont

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
OUT_SR = 32000
KBPS = 40

# name: (bank, preset, type, min distance between roots in semitones)
INSTRUMENTS = {
    'epiano':  (0, 4, 'd', 5),
    'organ':   (0, 19, 's', 5),
    'guitar':  (0, 24, 'd', 4),
    'bass':    (0, 33, 'd', 4),
    'violin':  (0, 40, 's', 5),
    'cello':   (0, 42, 's', 5),
    'strings': (0, 49, 's', 5),
    'choir':   (0, 52, 's', 5),
    'trumpet': (0, 56, 's', 6),
    'horn':    (0, 60, 's', 6),
    'flute':   (0, 73, 's', 5),
}
DRUM_KEYS = [36, 37, 38, 39, 41, 42, 43, 44, 45, 46, 47, 48, 49, 51, 53, 54, 56, 57, 59]
TARGET_RMS_DB = -22.0


def pick_zones(zones, gap):
    """one zone per root key, loops preferred, then spread out so that roots are >= gap semitones apart"""
    by = {}
    for z in zones:
        if not (z['vlo'] <= 100 <= z['vhi']):
            continue
        if z['name'].endswith('R') and not z['name'].endswith('LR'):  # keep the left channel of stereo pairs
            alt = [q for q in zones if q['root'] == z['root'] and q['name'].endswith('L')]
            if alt:
                continue
        if 'ttack' in z['name']:
            continue
        k = z['root']
        if k not in by or (z['loop'] and not by[k]['loop']):
            by[k] = z
    keep, last = [], -99
    for k in sorted(by):
        if k - last >= gap:
            keep.append(by[k]); last = k
    return keep


def measured_pitch(x, sr, nominal):
    """pitch of the sustained part from its first harmonics (same idea as tools/tune.py); falls back to nominal"""
    a, b = int(0.15 * sr), int(min(len(x), 0.9 * sr))
    if b - a < sr * 0.15:
        return nominal
    seg = x[a:b] * np.hanning(b - a)
    N = 1 << 19
    S = np.abs(np.fft.rfft(seg, N)); fr = np.fft.rfftfreq(N, 1 / sr)
    nom = 440 * 2 ** ((nominal - 69) / 12)
    ests, ws = [], []
    for n in (1, 2, 3, 4):
        lo, hi = n * nom * 2 ** (-0.6 / 12), n * nom * 2 ** (0.6 / 12)
        if hi > sr / 2 * 0.9:
            continue
        m = (fr >= lo) & (fr <= hi)
        if not m.any():
            continue
        i = np.argmax(S[m]); ests.append(fr[m][i] / n); ws.append(S[m][i])
    if not ests:
        return nominal
    ws = np.array(ws); ests = np.array(ests); keep = ws >= 0.15 * ws.max()
    f0 = np.average(ests[keep], weights=ws[keep])
    m = 69 + 12 * np.log2(f0 / 440)
    return float(m) if abs(m - nominal) < 0.6 else nominal


def render_sustain(x, sr, ls, le, f0):
    F_max = int(0.05 * sr)
    a0 = max(min(ls, int(0.45 * sr)), F_max)
    avail = le - a0
    if avail < 0.12 * sr:
        return None
    P = sr / f0
    n = int(min(avail, 0.8 * sr) // P)
    while n >= 1 and int(round(n * P)) > avail:
        n -= 1
    if n < 1:
        return None
    L = int(round(n * P))
    seg = x[a0:a0 + L].copy()
    F = min(F_max, a0, L // 3)
    w = np.linspace(0, 1, F, dtype=np.float32)
    seg[-F:] = seg[-F:] * (1 - w) + x[a0 - F:a0] * w
    buf = np.concatenate([x[:a0], seg, seg])
    ls_s = (a0 + int(0.06 * sr)) / sr
    return buf, ls_s, ls_s + L / sr


def render_decay(x, sr, dur=2.4, fade=0.5):
    n = min(len(x), int(dur * sr)); y = x[:n].copy()
    f = min(n, int(fade * sr))
    y[-f:] *= np.linspace(1, 0, f, dtype=np.float32) ** 1.5
    return y


def normalise(y, sr, mode):
    if mode == 'drum':
        r = np.sqrt(np.mean(y[:int(0.15 * sr)] ** 2)) + 1e-9
        g = 10 ** (-17 / 20) / r
    else:
        a, b = int(0.1 * sr), int(0.7 * sr)
        r = np.sqrt(np.mean(y[a:b] ** 2)) + 1e-9 if len(y) > b else np.sqrt(np.mean(y ** 2)) + 1e-9
        g = 10 ** (TARGET_RMS_DB / 20) / r
    y = y * g
    pk = np.max(np.abs(y))
    if pk > 0.9:
        y *= 0.9 / pk
    return y


def to_mp3_b64(y, sr):
    target = sr if sr in (22050, 24000) else OUT_SR  # LAME only takes standard rates
    if target != sr:
        fr = Fraction(target, sr).limit_denominator(2000)
        y = resample_poly(y, fr.numerator, fr.denominator).astype(np.float32)
        sr = target
    with tempfile.TemporaryDirectory() as d:
        wp, mp = os.path.join(d, 'a.wav'), os.path.join(d, 'a.mp3')
        sf.write(wp, y, sr, subtype='PCM_16')
        subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-i', wp, '-ac', '1', '-ar', str(sr), '-b:a', f'{KBPS}k', mp], check=True)
        return base64.b64encode(open(mp, 'rb').read()).decode()


def build(path, only=None):
    font = SoundFont(path)
    out = {}
    for name, (bank, num, typ, gap) in INSTRUMENTS.items():
        if only and name not in only:
            continue
        zs = pick_zones(font.zones(bank, num), gap)
        samples = []
        for z in zs:
            x, sr, ls, le = font.read_sample(z['sample'])
            nominal = z['root'] - z['cents'] / 100.0
            m = measured_pitch(x, sr, nominal)
            if typ == 's':
                r = render_sustain(x, sr, ls, le, 440 * 2 ** ((m - 69) / 12))
                if r is None:
                    y, a, b = render_decay(x, sr, 1.6, 0.4), None, None
                else:
                    y, a, b = r
            else:
                y, a, b = render_decay(x, sr), None, None
            y = normalise(y, sr, 'inst')
            e = {'m': round(m, 3), 'd': to_mp3_b64(y, sr)}
            if a is not None:
                e['a'] = round(a, 4); e['b'] = round(b, 4)
            samples.append(e)
        out[name] = {'t': typ, 's': samples}
        print(f'{name:8s} {len(samples):2d} samples  {sum(len(s["d"]) for s in samples) // 1024:4d} KB  roots', [round(s['m']) for s in samples])
    if not only or 'drums' in only:
        zs = font.zones(128, 0); kit = []
        for k in DRUM_KEYS:
            c = [z for z in zs if z['lo'] <= k <= z['hi'] and z['vlo'] <= 100 <= z['vhi']]
            if not c:
                continue
            z = c[0]
            x, sr, _, _ = font.read_sample(z['sample'])
            long = k in (46, 49, 51, 53, 57, 59)
            y = render_decay(x, sr, 1.8 if long else 0.9, 0.4 if long else 0.15)
            y = normalise(y, sr, 'drum')
            kit.append({'k': k, 'd': to_mp3_b64(y, sr)})
        out['drums'] = {'t': 'k', 's': kit}
        print('drums', len(kit), 'hits', sum(len(s['d']) for s in kit) // 1024, 'KB')
    return out


if __name__ == '__main__':
    src = sys.argv[1]
    only = set(sys.argv[2:]) or None
    dst = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'instruments.json')
    data = build(src, only)
    if only and os.path.exists(dst):
        old = json.load(open(dst)); old.update(data); data = old
    json.dump(data, open(dst, 'w'), separators=(',', ':'))
    print('total KB', os.path.getsize(dst) // 1024)
