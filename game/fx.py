"""Juice: particles, floating text, shake, flashes, trails and shockwaves."""
import math
import random

import pygame

import ui


class FX:
    def __init__(self):
        self.parts, self.pops, self.rings, self.beams, self.flashes = [], [], [], [], []
        self.shake = 0.0
        self.flash = 0.0
        self.flash_col = (255, 255, 255)
        self.enabled = True
        self.shake_on = True

    def clear(self):
        self.__init__()

    def burst(self, x, y, color, n=10, speed=260, life=0.7, size=4, grav=620):
        if not self.enabled:
            return
        for _ in range(min(n, 400 - len(self.parts))):
            a, v = random.uniform(0, math.tau), random.uniform(0.2, 1.0) * speed
            self.parts.append([x, y, math.cos(a) * v, math.sin(a) * v - speed * 0.25,
                               random.uniform(0.5, 1.0) * life, life, random.uniform(0.6, 1.0) * size, color, grav])

    def popup(self, text, x, y, color, size=40, life=1.4, vy=-34):
        self.pops.append([text, x, y, color, size, life, life, vy])

    def ring(self, x, y, color, maxr=240, life=0.55, width=5):
        self.rings.append([x, y, color, maxr, life, life, width])

    def beam(self, x, y0, y1, w, color, life=0.22):
        self.beams.append([x, y0, y1, w, color, life, life])

    def flash_rect(self, rect, color=(255, 255, 255), life=0.3):
        self.flashes.append([pygame.Rect(rect), color, life, life])

    def add_shake(self, a):
        if self.shake_on:
            self.shake = min(14.0, max(self.shake, a))

    def add_flash(self, a, color=(255, 255, 255)):
        self.flash, self.flash_col = max(self.flash, a), color

    def offset(self):
        if self.shake < 0.3:
            return 0, 0
        return random.uniform(-self.shake, self.shake), random.uniform(-self.shake, self.shake)

    def update(self, dt):
        for p in self.parts:
            p[4] -= dt
            p[2] *= 1 - 0.8 * dt
            p[3] += p[8] * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
        self.parts = [p for p in self.parts if p[4] > 0]
        for p in self.pops:
            p[5] -= dt
            p[2] += p[7] * dt
        self.pops = [p for p in self.pops if p[5] > 0]
        for e in self.rings:
            e[4] -= dt
        for e in self.beams:
            e[5] -= dt
        self.rings = [e for e in self.rings if e[4] > 0]
        self.beams = [e for e in self.beams if e[5] > 0]
        for f in self.flashes:
            f[2] -= dt
        self.flashes = [f for f in self.flashes if f[2] > 0]
        self.shake *= max(0.0, 1 - 9 * dt)
        self.flash = max(0.0, self.flash - dt * 2.2)

    def draw(self, layer, size):
        """Draw onto a cleared SRCALPHA layer."""
        for x, y0, y1, w, col, life, mx in self.beams:
            k = life / mx
            for i in range(0, int(y1 - y0), 4):
                a = int(150 * k * (i / max(1, y1 - y0)))
                pygame.draw.rect(layer, (*col, a), (x, y0 + i, w, 4))
        for f in self.flashes:
            r, col, life, mx = f
            s = pygame.Surface(r.size, pygame.SRCALPHA)
            s.fill((*col, int(230 * life / mx)))
            layer.blit(s, r)
        for x, y, col, maxr, life, mx, wd in self.rings:
            k = 1 - life / mx
            pygame.draw.circle(layer, (*col, int(200 * (1 - k))), (int(x), int(y)), int(maxr * (1 - (1 - k) ** 3)) + 2, max(1, int(wd * (1 - k))))
        for x, y, vx, vy, life, mx, sz, col, _ in self.parts:
            k = life / mx
            s = max(1, int(sz * (0.4 + k)))
            pygame.draw.rect(layer, (*col, int(255 * min(1, k * 1.6))), (int(x), int(y), s, s), border_radius=1)
        for text, x, y, col, size_, life, mx, _ in self.pops:
            age = mx - life
            sc = 1.0 + max(0.0, 0.35 - age * 2.5)
            a = 255 * min(1.0, life / 0.45)
            ui.draw_text(layer, text, size_, col, (x, y), alpha=a, scale=sc)
