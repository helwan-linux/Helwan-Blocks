"""In-game rendering: board, HUD, previews, overdrive meter."""
import math

import pygame

import ui
from engine import COLS, HIDDEN, KINDS, ROWS, SPRINT_LINES, VISIBLE
from i18n import t
from themes import GOLD, lerp

CELL = 32
BX, BY = 340, 40
BW, BH = COLS * CELL, VISIBLE * CELL


def cell_xy(r, c):
    return BX + c * CELL, BY + (r - HIDDEN) * CELL


def fmt_time(ms):
    ms = int(ms)
    return f"{ms // 60000}:{ms // 1000 % 60:02d}.{ms % 1000 // 10:02d}"


def draw_board(surf, app, ox=0, oy=0):
    g, th, tm = app.game, app.th, app.clock_t
    od = g.od_active
    frame = pygame.Rect(BX - 10 + ox, BY - 10 + oy, BW + 20, BH + 20)
    danger = g.board.height() >= VISIBLE - 4
    bcol = GOLD if od else (lerp(th["border"], (255, 60, 60), 0.5 + 0.5 * math.sin(tm * 9)) if danger else th["border"])
    ui.blit_glow(surf, frame.center, 420 if od else 360, bcol, 0.30 if od else 0.16)
    ui.panel(surf, frame, th, alpha=225, radius=10, tint=lerp(th["panel"], (0, 0, 0), 0.45), border_color=bcol)

    # grid lines
    grid = lerp(th["panel"], th["text"], 0.09)
    for c in range(1, COLS):
        pygame.draw.line(surf, grid, (BX + c * CELL + ox, BY + oy), (BX + c * CELL + ox, BY + BH + oy))
    for r in range(1, VISIBLE):
        pygame.draw.line(surf, grid, (BX + ox, BY + r * CELL + oy), (BX + BW + ox, BY + r * CELL + oy))

    # settled blocks
    pcs = th["pieces"]
    for r in range(HIDDEN, ROWS):
        row = g.board.g[r]
        for c in range(COLS):
            v = row[c]
            if v:
                x, y = cell_xy(r, c)
                surf.blit(ui.tile(pcs[v - 1], CELL), (x + ox, y + oy))

    if g.state == "playing":
        p = g.piece
        col = pcs[KINDS.index(p.kind)]
        if app.store.s["ghost"]:
            for r, c in g.ghost_cells():
                if r >= HIDDEN:
                    x, y = cell_xy(r, c)
                    surf.blit(ui.tile(col, CELL, 55), (x + ox, y + oy))
                    pygame.draw.rect(surf, col, (x + 2 + ox, y + 2 + oy, CELL - 4, CELL - 4), 2, border_radius=5)
        # lock-delay shimmer
        shim = min(1.0, g.lock_t / 500) if g.grounded() else 0.0
        for r, c in p.cells():
            if r >= HIDDEN:
                x, y = cell_xy(r, c)
                surf.blit(ui.tile(col, CELL), (x + ox, y + oy))
                if shim > 0:
                    s = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
                    s.fill((255, 255, 255, int(120 * shim)))
                    surf.blit(s, (x + ox, y + oy))


def _label(surf, th, s, pos, anchor="midleft"):
    ui.draw_text(surf, s, 15, th["dim"], pos, anchor, shadow=False)


def draw_hud(surf, app):
    g, th = app.game, app.th
    pcs = th["pieces"]

    # ---------------------------------------------------------------- hold
    hold = pygame.Rect(50, 40, 250, 150)
    ui.panel(surf, hold, th)
    ui.draw_text(surf, t("hold"), 17, th["dim"], (hold.centerx, hold.y + 22), shadow=False)
    if g.hold:
        ui.draw_piece(surf, g.hold, pcs[KINDS.index(g.hold)], (hold.centerx, hold.y + 92), 30, 255 if g.can_hold else 80)

    # --------------------------------------------------------------- stats
    box = pygame.Rect(50, 210, 250, 470)
    ui.panel(surf, box, th)
    ui.draw_text(surf, t("mode_" + g.mode), 19, th["accent"], (box.centerx, box.y + 26), shadow=False)
    if g.mode == "daily":
        ui.draw_text(surf, app.today, 13, th["dim"], (box.centerx, box.y + 46), shadow=False, mono=True)
    y = box.y + 84
    ui.draw_text(surf, t("score"), 15, th["dim"], (box.x + 24, y - 28), "midleft", shadow=False)
    ui.draw_text(surf, f"{g.score:,}", 38, th["text"], (box.x + 24, y + 6), "midleft", mono=True)
    y += 66
    rows = [("level", str(g.level)), ("lines", str(g.lines) + (f" / {SPRINT_LINES}" if g.mode == "sprint" else ""))]
    if g.mode == "ultra":
        rows.append(("time_left", fmt_time(g.time_left)))
    else:
        rows.append(("time", fmt_time(g.time)))
    rows.append(("pps", f"{g.pps:.2f}"))
    for key, val in rows:
        _label(surf, th, t(key), (box.x + 24, y))
        ui.draw_text(surf, val, 24, th["text"], (box.right - 24, y), "midright", mono=True)
        pygame.draw.line(surf, lerp(th["panel"], th["text"], 0.12), (box.x + 20, y + 22), (box.right - 20, y + 22))
        y += 48
    if g.mode == "survival":
        _label(surf, th, t("rising_in"), (box.x + 24, y + 4))
        f = g.garbage_progress
        ui.bar(surf, (box.x + 24, y + 22, box.w - 48, 14), f, lerp(th["accent2"], (255, 60, 60), f), (10, 10, 10))
        y += 54
    elif g.mode == "sprint":
        _label(surf, th, t("goal"), (box.x + 24, y + 4))
        ui.bar(surf, (box.x + 24, y + 22, box.w - 48, 14), g.lines / SPRINT_LINES, th["accent"], (10, 10, 10))
        y += 54
    elif g.mode == "ultra":
        _label(surf, th, t("time_left"), (box.x + 24, y + 4))
        ui.bar(surf, (box.x + 24, y + 22, box.w - 48, 14), g.time_left / 120000, th["accent2"], (10, 10, 10))
        y += 54

    # ---------------------------------------------------------------- next
    nxt = pygame.Rect(700, 40, 250, 400)
    ui.panel(surf, nxt, th)
    ui.draw_text(surf, t("next"), 17, th["dim"], (nxt.centerx, nxt.y + 22), shadow=False)
    ks = g.next_kinds
    if ks:
        ui.draw_piece(surf, ks[0], pcs[KINDS.index(ks[0])], (nxt.centerx, nxt.y + 95), 32)
    for i, k in enumerate(ks[1:5]):
        ui.draw_piece(surf, k, pcs[KINDS.index(k)], (nxt.centerx, nxt.y + 190 + i * 52), 21, 215)

    # ----------------------------------------------------------- overdrive
    od = pygame.Rect(700, 458, 250, 116)
    ready = g.meter >= 100 and not g.od_active
    pulse = 0.5 + 0.5 * math.sin(app.clock_t * 8)
    ui.panel(surf, od, th, border_color=GOLD if (ready or g.od_active) else None)
    if ready or g.od_active:
        ui.blit_glow(surf, od.center, 190, GOLD, 0.16 + 0.12 * pulse)
    ui.draw_text(surf, t("overdrive"), 17, GOLD if (ready or g.od_active) else th["dim"], (od.centerx, od.y + 22), shadow=False)
    col = GOLD if g.od_active else lerp(th["accent"], GOLD, g.meter / 100)
    ui.bar(surf, (od.x + 22, od.y + 44, od.w - 44, 20), g.meter / 100, col, (10, 10, 10), 10)
    if g.od_active:
        msg, mc = f"x2  •  {g.meter / 10.5:.1f}s", GOLD
    elif ready:
        msg, mc = t("od_ready"), lerp(GOLD, (255, 255, 255), pulse)
    else:
        msg, mc = f"{int(g.meter)}%", th["dim"]
    ui.draw_text(surf, msg, 18, mc, (od.centerx, od.y + 88), shadow=False)

    # -------------------------------------------------------- combo / b2b
    cb = pygame.Rect(700, 592, 250, 88)
    ui.panel(surf, cb, th)
    c_on, b_on = g.combo > 0, g.b2b
    ui.draw_text(surf, f"{t('combo')} x{g.combo}" if c_on else t("combo"), 20,
                 th["accent2"] if c_on else th["dim"], (cb.centerx, cb.y + 28), shadow=False)
    ui.draw_text(surf, f"{t('b2b')} x{max(1, g.b2b_chain)}" if b_on else t("b2b"), 20,
                 th["accent"] if b_on else th["dim"], (cb.centerx, cb.y + 60), shadow=False)
