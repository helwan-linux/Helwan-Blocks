"""Drawing toolkit: fonts, text, tiles, glow, panels and the animated background."""
import math
import random

import pygame

from engine import KINDS, SHAPES
from themes import lerp

_LATIN = "inter,dejavusans,notosans,cantarell,liberationsans,ubuntu,freesans,arial"
_MONO = "dejavusansmono,notosansmono,liberationmono,ubuntumono,couriernew"
_ARAB = "notosansarabic,notonaskharabic,dejavusans,amiri,tahoma,arial,freesans"
_ARABIC = False
_fonts, _texts, _tiles, _glows, _panels = {}, {}, {}, {}, {}


def set_arabic(flag):
    global _ARABIC
    _ARABIC = flag
    _fonts.clear()
    _texts.clear()


def font(size, bold=True, mono=False):
    key = (size, bold, mono, _ARABIC)
    if key not in _fonts:
        names = _MONO if mono else (_ARAB if _ARABIC else _LATIN)
        path = pygame.font.match_font(names, bold=bold)
        try:
            _fonts[key] = pygame.font.Font(path, size)
        except (pygame.error, FileNotFoundError, OSError):
            _fonts[key] = pygame.font.Font(None, int(size * 1.25))
    return _fonts[key]


def text_img(s, size, color, bold=True, mono=False):
    key = (s, size, color, bold, mono, _ARABIC)
    img = _texts.get(key)
    if img is None:
        if len(_texts) > 600:
            _texts.clear()
        img = _texts[key] = font(size, bold, mono).render(s, True, color)
    return img


def draw_text(surf, s, size, color, pos, anchor="center", bold=True, mono=False,
              shadow=True, alpha=255, scale=1.0):
    img = text_img(str(s), size, color, bold, mono)
    if scale != 1.0:
        img = pygame.transform.rotozoom(img, 0, scale)
    if alpha < 255:
        img = img.copy()
        img.set_alpha(max(0, int(alpha)))
    r = img.get_rect(**{anchor: pos})
    if shadow:
        sh = text_img(str(s), size, (0, 0, 0), bold, mono)
        if scale != 1.0:
            sh = pygame.transform.rotozoom(sh, 0, scale)
        sh = sh.copy()
        sh.set_alpha(int(alpha * 0.45))
        surf.blit(sh, r.move(2, 2))
    surf.blit(img, r)
    return r


def gradient(w, h, top, bottom):
    s = pygame.Surface((w, h))
    for y in range(h):
        pygame.draw.line(s, lerp(top, bottom, y / max(1, h - 1)), (0, y), (w, y))
    return s


def glow(radius, color, strength=0.5):
    key = (radius, color, strength)
    if key not in _glows:
        s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for i in range(radius, 0, -2):
            a = int(255 * strength * (1 - i / radius) ** 2)
            pygame.draw.circle(s, (*color, a), (radius, radius), i)
        _glows[key] = s
    return _glows[key]


def blit_glow(surf, pos, radius, color, strength=0.5):
    g = glow(int(radius), color, strength)
    surf.blit(g, g.get_rect(center=pos), special_flags=pygame.BLEND_RGBA_ADD)


def tile(color, s, alpha=255):
    """Glossy bevelled block."""
    key = (color, s, alpha)
    if key in _tiles:
        return _tiles[key]
    light = tuple(min(255, int(v * 1.3 + 45)) for v in color)
    dark = tuple(int(v * 0.5) for v in color)
    base = pygame.Surface((s, s), pygame.SRCALPHA)
    for y in range(s):
        pygame.draw.line(base, lerp(light, color, min(1.0, y / (s * 0.75))), (0, y), (s, y))
    pygame.draw.rect(base, dark, (0, 0, s, s), width=max(1, s // 14))
    inset = max(3, s // 6)
    inner = pygame.Rect(inset, inset, s - 2 * inset, s - 2 * inset)
    pygame.draw.rect(base, lerp(color, dark, 0.18), inner, border_radius=max(2, s // 10))
    pygame.draw.rect(base, lerp(color, light, 0.25), inner.inflate(-s // 4, -s // 4), border_radius=max(1, s // 12))
    pygame.draw.line(base, (255, 255, 255), (inset, 2), (s - inset, 2), 1)
    mask = pygame.Surface((s, s), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, s, s), border_radius=max(3, s // 6))
    base.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    if alpha < 255:
        base.set_alpha(alpha)
    _tiles[key] = base
    return base


def panel(surf, rect, th, alpha=205, radius=16, border=True, tint=None, border_color=None):
    rect = pygame.Rect(rect)
    key = (rect.w, rect.h, th["panel"], alpha, radius, border, tint, border_color or th["border"])
    img = _panels.get(key)
    if img is None:
        img = pygame.Surface(rect.size, pygame.SRCALPHA)
        col = tint or th["panel"]
        pygame.draw.rect(img, (*col, alpha), img.get_rect(), border_radius=radius)
        if border:
            pygame.draw.rect(img, (*(border_color or th["border"]), 150), img.get_rect(), 2, border_radius=radius)
        _panels[key] = img
    surf.blit(img, rect)


def bar(surf, rect, frac, fill, back=(0, 0, 0), radius=6):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, back, rect, border_radius=radius)
    w = int(rect.w * max(0.0, min(1.0, frac)))
    if w > 1:
        pygame.draw.rect(surf, fill, (rect.x, rect.y, w, rect.h), border_radius=radius)
        pygame.draw.rect(surf, lerp(fill, (255, 255, 255), 0.45), (rect.x + 2, rect.y + 2, max(0, w - 4), max(1, rect.h // 3)), border_radius=radius)


def draw_piece(surf, kind, color, center, size, alpha=255):
    """Draw a tetromino centred on `center` using its spawn orientation."""
    cells = SHAPES[kind][0]
    rs, cs = [c[0] for c in cells], [c[1] for c in cells]
    w, h = max(cs) - min(cs) + 1, max(rs) - min(rs) + 1
    x0 = center[0] - w * size / 2
    y0 = center[1] - h * size / 2
    t = tile(color, size, alpha)
    for r, c in cells:
        surf.blit(t, (x0 + (c - min(cs)) * size, y0 + (r - min(rs)) * size))


class Background:
    """Gradient + drifting motes + soft glows + faint falling tetrominoes."""

    def __init__(self, theme, size):
        self.th, self.size, self.t = theme, size, 0.0
        w, h = size
        self.grad = gradient(w, h, *theme["bg"])
        rnd = random.Random(7)
        self.motes = [[rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(8, 40), rnd.uniform(1, 3), rnd.uniform(0, 6.28)] for _ in range(70)]
        self.decor = []
        for _ in range(11):
            self.decor.append([rnd.uniform(0, w), rnd.uniform(-100, h), rnd.uniform(14, 40),
                               rnd.choice(KINDS), rnd.randrange(4), rnd.choice((22, 28, 36, 42)), rnd.uniform(-4, 4)])

    def update(self, dt):
        self.t += dt
        w, h = self.size
        for m in self.motes:
            m[1] -= m[2] * dt
            if m[1] < -5:
                m[0], m[1] = random.uniform(0, w), h + 5
        for d in self.decor:
            d[1] += d[2] * dt
            if d[1] > h + 140:
                d[0], d[1] = random.uniform(0, w), -140

    def draw(self, surf, intensity=1.0, tint=None):
        th = self.th
        surf.blit(self.grad, (0, 0))
        w, h = self.size
        for d in self.decor:
            col = th["pieces"][KINDS.index(d[3])]
            t = tile(col, int(d[5]), 34)
            for r, c in SHAPES[d[3]][d[4]]:
                surf.blit(t, (d[0] + c * d[5], d[1] + r * d[5]))
        blit_glow(surf, (w * 0.15 + math.sin(self.t * 0.3) * 60, h * 0.2), 340, th["border"], 0.22 * intensity)
        blit_glow(surf, (w * 0.85 + math.cos(self.t * 0.25) * 60, h * 0.85), 380, th["accent"], 0.18 * intensity)
        if tint:
            blit_glow(surf, (w // 2, h // 2), 520, tint, 0.28)
        for x, y, _, s, ph in self.motes:
            a = 90 + 80 * math.sin(self.t * 1.5 + ph)
            c = lerp(th["bg"][1], th["text"], a / 255)
            pygame.draw.circle(surf, c, (int(x), int(y)), int(s))
