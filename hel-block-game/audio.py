"""Audio: original ogg assets + procedurally synthesised SFX (no extra files)."""
import array
import math
import os
import random

import pygame

RATE = 44100


def _seg(f0, f1, dur, wave="sine", vol=0.4, decay=3.0):
    n = max(1, int(RATE * dur))
    out, ph = [], 0.0
    for i in range(n):
        t = i / n
        ph += 2 * math.pi * (f0 + (f1 - f0) * t) / RATE
        if wave == "sine":
            s = math.sin(ph)
        elif wave == "square":
            s = 1.0 if math.sin(ph) > 0 else -1.0
        elif wave == "tri":
            s = 2 / math.pi * math.asin(math.sin(ph))
        elif wave == "saw":
            s = ((ph / (2 * math.pi)) % 1) * 2 - 1
        else:
            s = random.uniform(-1, 1)
        out.append(s * vol * min(1.0, i / (RATE * 0.004)) * math.exp(-decay * t))
    return out


def _mix(*tracks):
    n = max(len(t) for t in tracks)
    return [sum(t[i] for t in tracks if i < len(t)) for i in range(n)]


def _seq(*segs):
    out = []
    for s in segs:
        out += _seg(*s)
    return out


def _arp(freqs, dur, wave="tri", vol=0.3, last=0.3):
    segs = [(f, f, dur, wave, vol, 5) for f in freqs[:-1]]
    segs.append((freqs[-1], freqs[-1], last, wave, vol, 3))
    return _seq(*segs)


SFX_DEFS = {
    "move": lambda: _seg(620, 480, 0.03, "square", 0.10, 30),
    "lock": lambda: _mix(_seg(170, 80, 0.10, "tri", 0.55, 7), _seg(0, 0, 0.04, "noise", 0.12, 25)),
    "hard_drop": lambda: _mix(_seg(240, 45, 0.16, "tri", 0.75, 5), _seg(0, 0, 0.07, "noise", 0.28, 18)),
    "hold": lambda: _seq((420, 760, 0.06, "sine", 0.3, 3), (760, 560, 0.07, "sine", 0.25, 5)),
    "tetris": lambda: _arp([523, 659, 784, 1047, 1319], 0.065, "tri", 0.32, 0.32),
    "tspin": lambda: _mix(_seg(300, 900, 0.18, "saw", 0.16, 2.5), _seq((0, 0, 0.1, "sine", 0, 0), (880, 880, 0.2, "tri", 0.3, 4))),
    "levelup": lambda: _arp([523, 659, 784], 0.08, "square", 0.16, 0.25),
    "gameover": lambda: _mix(_seg(420, 70, 0.9, "saw", 0.28, 2.2), _seg(210, 35, 0.9, "tri", 0.4, 2)),
    "win": lambda: _arp([523, 659, 784, 1047, 784, 1047, 1319], 0.09, "tri", 0.3, 0.5),
    "od_on": lambda: _mix(_seg(180, 1400, 0.55, "saw", 0.2, 1.5), _seg(90, 700, 0.55, "tri", 0.3, 1.5)),
    "od_off": lambda: _seg(900, 140, 0.4, "saw", 0.2, 3),
    "beep": lambda: _seg(660, 660, 0.09, "square", 0.2, 4),
    "go": lambda: _seg(990, 990, 0.3, "square", 0.22, 3),
    "tick": lambda: _seg(1000, 900, 0.03, "sine", 0.18, 30),
    "select": lambda: _seq((600, 900, 0.05, "sine", 0.28, 4), (900, 1300, 0.07, "sine", 0.28, 4)),
    "achieve": lambda: _arp([1047, 1319, 1568, 2093], 0.09, "sine", 0.3, 0.5),
    "garbage": lambda: _mix(_seg(70, 50, 0.28, "saw", 0.4, 3), _seg(0, 0, 0.2, "noise", 0.18, 8)),
    "warn": lambda: _seg(300, 300, 0.12, "square", 0.12, 3),
    "perfect": lambda: _arp([523, 659, 784, 1047, 1319, 1568, 2093], 0.07, "sine", 0.32, 0.6),
}
COMBO_NOTES = [523, 587, 659, 784, 880, 1047, 1175, 1319]


class Audio:
    def __init__(self, base, music, sfx):
        self.ok, self.muted = False, False
        self.music_v, self.sfx_v = music / 10, sfx / 10
        self.s = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(RATE, -16, 2, 512)
            self.ok = True
        except pygame.error:
            return
        try:
            self.s["rotate"] = pygame.mixer.Sound(os.path.join(base, "Sounds", "rotate.ogg"))
            self.s["clear"] = pygame.mixer.Sound(os.path.join(base, "Sounds", "clear.ogg"))
        except (pygame.error, FileNotFoundError):
            pass
        for name, fn in SFX_DEFS.items():
            self.s[name] = self._make(fn())
        for i, f in enumerate(COMBO_NOTES):
            self.s[f"combo{i}"] = self._make(_mix(_seg(f, f, 0.14, "sine", 0.3, 4), _seg(f * 2, f * 2, 0.1, "sine", 0.1, 6)))
        self.music_path = os.path.join(base, "Sounds", "music.ogg")
        self.apply()

    def _make(self, samples):
        freq, _fmt, ch = pygame.mixer.get_init()
        buf = array.array("h")
        for v in samples:
            x = int(max(-1.0, min(1.0, v)) * 32000)
            buf.extend([x] * ch)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def apply(self):
        if not self.ok:
            return
        for snd in self.s.values():
            snd.set_volume(self.sfx_v)
        self.duck(1.0)

    def duck(self, f):
        if self.ok:
            pygame.mixer.music.set_volume(0 if self.muted else self.music_v * 0.55 * f)

    def start_music(self):
        if not self.ok:
            return
        try:
            pygame.mixer.music.load(self.music_path)
            pygame.mixer.music.play(-1)
            self.duck(1.0)
        except pygame.error:
            pass

    def play(self, name):
        if self.ok and not self.muted and name in self.s:
            self.s[name].play()

    def toggle_mute(self):
        self.muted = not self.muted
        self.duck(1.0)
