"""Minimal SoundFont reader (.sf2 and MuseScore's .sf3) used to build assets/instruments.json.
Only what the sample extractor needs: presets -> zones (key/velocity range, sample, root key, tuning, loop)."""
import io, struct
import numpy as np
import soundfile as sf


def _walk(data, start, end, prefix, out):
    p = start
    while p + 8 <= end:
        cid = data[p:p + 4]; sz = struct.unpack('<I', data[p + 4:p + 8])[0]; body = p + 8
        if cid == b'LIST':
            _walk(data, body + 4, body + sz, data[body:body + 4].decode() + '/', out)
        else:
            out[prefix + cid.decode()] = (body, sz)
        p = body + sz + (sz & 1)


def _recs(data, ch, name, fmt):
    b, sz = ch[name]; n = struct.calcsize(fmt)
    return [struct.unpack(fmt, data[b + i * n:b + (i + 1) * n]) for i in range(sz // n)]


def _name(b):
    return b.split(b'\0')[0].decode('latin1')


class SoundFont:
    def __init__(self, path):
        self.data = open(path, 'rb').read()
        self.ch = {}
        _walk(self.data, 12, len(self.data), '', self.ch)
        r = lambda n, f: _recs(self.data, self.ch, 'pdta/' + n, f)
        self.phdr = r('phdr', '<20sHHHIII')
        self.pbag = r('pbag', '<HH')
        self.pgen = r('pgen', '<Hh')
        self.inst = r('inst', '<20sH')
        self.ibag = r('ibag', '<HH')
        self.igen = r('igen', '<Hh')
        self.shdr = r('shdr', '<20sIIIIIBbHH')
        self.smpl_b, self.smpl_sz = self.ch['sdta/smpl']
        self.pcm = None

    def _gens(self, gens, b0, b1, bags):
        """list of dicts (generator number -> value), one per zone; first may be the global zone"""
        zones = []
        for b in range(b0, b1):
            g0, g1 = bags[b][0], bags[b + 1][0]
            z = {}
            for oper, amt in gens[g0:g1]:
                if oper in (43, 44):  # ranges are packed as two bytes
                    z[oper] = (amt & 0xFF, (amt >> 8) & 0xFF)
                else:
                    z[oper] = amt
            zones.append(z)
        return zones

    def find_preset(self, bank, num):
        for i, p in enumerate(self.phdr[:-1]):
            if p[1] == num and p[2] == bank:
                return i
        return None

    def preset_name(self, bank, num):
        i = self.find_preset(bank, num)
        return _name(self.phdr[i][0]) if i is not None else None

    def zones(self, bank, num):
        i = self.find_preset(bank, num)
        if i is None:
            return []
        pz = self._gens(self.pgen, self.phdr[i][3], self.phdr[i + 1][3], self.pbag)
        out = []
        for z in pz:
            if 41 not in z:
                continue
            ii = z[41]
            iz = self._gens(self.igen, self.inst[ii][1], self.inst[ii + 1][1], self.ibag)
            glob = iz[0] if iz and 53 not in iz[0] else {}
            for q in iz:
                if 53 not in q:
                    continue
                m = dict(glob); m.update(q)
                sh = self.shdr[m[53]]
                kr = m.get(43, (0, 127)); vr = m.get(44, (0, 127))
                root = m.get(58, -1)
                if root < 0:
                    root = sh[6]
                tune = m.get(51, 0) * 100 + m.get(52, 0) + sh[7]
                out.append(dict(lo=kr[0], hi=kr[1], vlo=vr[0], vhi=vr[1], sample=m[53], name=_name(sh[0]),
                                root=root, cents=tune, loop=(m.get(54, 0) & 3) == 1, atten=m.get(48, 0),
                                scale=m.get(56, 100), pan=m.get(17, 0)))
        return out

    def read_sample(self, idx):
        """-> (mono float32 array, sample rate, loop start, loop end) with loop points in samples of the decoded audio"""
        s = self.shdr[idx]
        start, end, ls, le, rate, typ = s[1], s[2], s[3], s[4], s[5], s[9]
        if typ & 0x10:  # SF3: Ogg Vorbis, offsets are bytes, loop points are relative to the sample start
            raw = self.data[self.smpl_b + start:self.smpl_b + end]
            x, sr = sf.read(io.BytesIO(raw), dtype='float32', always_2d=True)
            return x.mean(axis=1), sr, ls, le
        if self.pcm is None:
            self.pcm = np.frombuffer(self.data, dtype='<i2', count=self.smpl_sz // 2, offset=self.smpl_b)
        x = self.pcm[start:end].astype(np.float32) / 32768
        return x, rate, ls - start, le - start
