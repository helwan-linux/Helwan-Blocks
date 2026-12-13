#!/usr/bin/env python3
"""Helwan Blocks 2.0 - the Helwan Linux falling-blocks game."""
import math
import os
import sys
import time

import pygame

import i18n
import ui
from audio import Audio
from engine import KINDS, MODES, Game
from fx import FX
from game_view import BX, BY, CELL, draw_board, draw_hud, fmt_time, cell_xy
from i18n import t
from storage import ACHIEVEMENTS, Store
from themes import GOLD, THEMES, THEME_ORDER, lerp

W, H = 1000, 720
VERSION = "2.0"
BASE = os.path.dirname(os.path.abspath(__file__))

HELD = {pygame.K_LEFT: "left", pygame.K_RIGHT: "right", pygame.K_DOWN: "soft"}
HOLD_KEYS = (pygame.K_c, pygame.K_LSHIFT, pygame.K_RSHIFT)
MENU = ["play", "scores", "profile", "howto", "settings", "quit"]
SETTINGS = ["music", "sfx", "theme", "ghost", "shake", "particles", "das", "arr", "lang", "fullscreen", "back"]


class App:
    def __init__(self):
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        self.store = Store()
        i18n.set_lang(self.store.s["lang"])
        ui.set_arabic(i18n.is_ar())
        flags = pygame.SCALED | pygame.RESIZABLE | (pygame.FULLSCREEN if self.store.s["fullscreen"] else 0)
        try:
            self.screen = pygame.display.set_mode((W, H), flags, vsync=1)
        except pygame.error:
            self.screen = pygame.display.set_mode((W, H), flags)
        pygame.display.set_caption("Helwan Blocks")
        self.layer = pygame.Surface((W, H), pygame.SRCALPHA)
        self.clock = pygame.time.Clock()
        self._load_logo()
        self.audio = Audio(BASE, self.store.s["music"], self.store.s["sfx"])
        self.audio.start_music()
        self.fx = FX()
        self.apply_theme()
        self.state, self.back_state = "menu", "menu"
        self.sel = {"menu": 0, "modes": 0, "settings": 0, "pause": 0, "scores": 0}
        self.start_level = 1
        self.hits = []
        self.game = None
        self.clock_t, self.toasts, self.paused = 0.0, [], False
        self.today = time.strftime("%Y-%m-%d")
        self.running = True
        self._last_move_sfx = 0

    # ---------------------------------------------------------------- setup
    def _load_logo(self):
        self.logo = self.logo_small = None
        try:
            img = pygame.image.load(os.path.join(BASE, "Images", "helwan_logo.png")).convert_alpha()
            big = pygame.transform.smoothscale(img, (300, 300))
            mask = pygame.Surface((300, 300), pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, 300, 300), border_radius=34)
            big.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            self.logo = big
            self.logo_small = pygame.transform.smoothscale(img, (64, 64))
            pygame.display.set_icon(self.logo_small)
        except (pygame.error, FileNotFoundError):
            pass

    def apply_theme(self):
        self.th = THEMES[self.store.s["theme"]]
        self.bg = ui.Background(self.th, (W, H))
        self.fx.enabled = self.store.s["particles"]
        self.fx.shake_on = self.store.s["shake"]

    def sfx(self, name):
        self.audio.play(name)

    # ---------------------------------------------------------- navigation
    def go(self, state):
        self.state = state
        self.hits = []

    def start_game(self, mode):
        s = self.store.s
        seed = int(time.strftime("%Y%m%d")) if mode == "daily" else None
        lvl = 1 if mode == "daily" else self.start_level
        self.today = time.strftime("%Y-%m-%d")
        self.game = Game(mode, lvl, seed, s["das"], s["arr"])
        self.fx.clear()
        self.fx.enabled, self.fx.shake_on = s["particles"], s["shake"]
        self.countdown, self.count_n = 3.2, 4
        self.paused, self.finished, self.rank, self.new_ach = False, False, None, []
        self.over_t = 0.0
        self.go("play")
        self.audio.duck(1.0)

    def quit_to_menu(self):
        if self.game and not self.finished and self.game.time > 5000:
            self.store.add_stats(self.game)
        self.game, self.paused = None, False
        self.audio.duck(1.0)
        self.go("menu")

    def finish_game(self):
        g = self.game
        self.finished = True
        res = g.result()
        valid = res["score"] > 0 and (g.mode != "sprint" or g.state == "done")
        self.rank = self.store.add_score(g.mode, res) if valid else None
        self.store.add_stats(g)
        self.check_achievements(final=True)
        self.sfx("win" if g.state == "done" else "gameover")
        self.fx.add_shake(8 if g.state == "over" else 0)
        self.audio.duck(0.6)

    # --------------------------------------------------------- achievements
    def unlock(self, aid):
        if self.store.unlock(aid):
            self.toasts.append([aid, 4.0])
            self.new_ach.append(aid)
            self.sfx("achieve")

    def check_achievements(self, final=False, spin=False):
        g, st = self.game, self.game.stats
        if g.lines >= 1: self.unlock("first_boot")
        if st["tetrises"]: self.unlock("tetris")
        if spin: self.unlock("spin_doctor")
        if st["pcs"]: self.unlock("clean_install")
        if st["max_combo"] >= 6: self.unlock("combo_master")
        if st["overdrives"]: self.unlock("overclocked")
        if g.start_level == 1 and g.level >= 10: self.unlock("marathoner")
        if st["max_b2b"] >= 3: self.unlock("b2b_chain")
        if g.mode == "survival" and g.time >= 120000: self.unlock("kernel_survivor")
        if self.store.d["stats"].get("lines", 0) + g.lines >= 100: self.unlock("centurion")
        if final:
            if g.mode == "sprint" and g.state == "done" and g.time <= 90000: self.unlock("speed_demon")
            if g.mode == "daily" and g.lines >= 20: self.unlock("daily_driver")

    # ----------------------------------------------------------- game events
    def process_events(self):
        g, fx = self.game, self.fx
        evs, g.events = g.events, []
        had_drop = any(n == "hard_drop" for n, _ in evs)
        for name, d in evs:
            if name == "move":
                now = pygame.time.get_ticks()
                if now - self._last_move_sfx > 45:
                    self._last_move_sfx = now
                    self.sfx("move")
            elif name == "rotate":
                self.sfx("rotate")
            elif name == "hold":
                self.sfx("hold")
            elif name == "lock":
                col = self.th["pieces"][KINDS.index(d["kind"])]
                for r, c in d["cells"]:
                    if r >= 2:
                        x, y = cell_xy(r, c)
                        fx.flash_rect((x, y, CELL, CELL), lerp(col, (255, 255, 255), 0.6), 0.22)
                if not had_drop:
                    self.sfx("lock")
            elif name == "hard_drop":
                col = self.th["pieces"][KINDS.index(d["kind"])]
                cs = d["cells"]
                for c in sorted({c for _, c in cs}):
                    top = min(r for r, cc in cs if cc == c)
                    x, y0 = cell_xy(max(top, 2), c)
                    _, y1 = cell_xy(top + d["dist"], c)
                    if d["dist"] > 0:
                        fx.beam(x + 4, y0, y1 + CELL, CELL - 8, col)
                lowest = max(r for r, _ in cs) + d["dist"]
                fx.add_shake(min(7, 1.5 + d["dist"] * 0.25))
                for c in sorted({c for _, c in cs}):
                    x, y = cell_xy(lowest, c)
                    fx.burst(x + CELL / 2, y + CELL, col, 3, 140, 0.4, 3, 300)
                self.sfx("hard_drop")
            elif name == "clear":
                self.on_clear(d)
            elif name == "tspin0":
                lbl = t("mini_tspin") if d["kind"] == "mini" else t("tspin")
                fx.popup(lbl, BX + 160, BY + 250, self.th["accent2"], 36)
                self.sfx("tspin")
                fx.add_shake(3)
            elif name == "levelup":
                fx.popup(f"{t('level')} {d['level']}", BX + 160, BY + 120, self.th["accent"], 34, 1.6)
                self.sfx("levelup")
            elif name == "od_on":
                fx.add_flash(0.55, GOLD)
                fx.add_shake(6)
                fx.ring(BX + 160, BY + 320, GOLD, 420, 0.8, 8)
                fx.popup(t("overdrive") + "!", BX + 160, BY + 200, GOLD, 40, 1.6)
                self.sfx("od_on")
            elif name == "od_off":
                self.sfx("od_off")
            elif name == "garbage":
                fx.add_shake(7)
                fx.add_flash(0.25, (255, 60, 60))
                self.sfx("garbage")
            elif name == "garbage_warn":
                self.sfx("warn")
        if g.state != "playing" and not self.finished:
            self.finish_game()

    def on_clear(self, d):
        fx, th, n = self.fx, self.th, d["lines"]
        for r, cells in d["rows"]:
            _, y = cell_xy(r, 0)
            if r >= 2:
                fx.flash_rect((BX, y, 10 * CELL, CELL), (255, 255, 255), 0.4)
                for c, v in enumerate(cells):
                    if v:
                        fx.burst(BX + c * CELL + CELL / 2, y + CELL / 2, th["pieces"][v - 1], 2 + n * 2, 220 + 60 * n, 0.9, 5)
        lines = {1: t("single"), 2: t("double"), 3: t("triple"), 4: t("tetris")}[n]
        title = lines
        col = th["text"] if n < 4 else GOLD
        if d["tspin"] != "none":
            title = (t("mini_tspin") if d["tspin"] == "mini" else t("tspin")) + " " + lines
            col = th["accent2"]
        cx, y = BX + 160, BY + 230
        fx.popup(title, cx, y, col, 40 if n >= 4 or d["tspin"] != "none" else 34, 1.5)
        y += 36
        if d["b2b"]:
            fx.popup(t("b2b"), cx, y, th["accent"], 24, 1.5)
            y += 28
        if d["combo"] > 0:
            fx.popup(f"{t('combo')} x{d['combo']}", cx, y, th["accent2"], 24, 1.5)
            y += 28
        if d["pc"]:
            fx.popup(t("perfect_clear"), cx, BY + 130, GOLD, 40, 2.0)
            fx.add_flash(0.6, GOLD)
            fx.ring(cx, BY + 320, GOLD, 460, 0.9, 8)
        fx.popup(f"+{d['pts']:,}", cx, y + 2, GOLD, 22, 1.4)
        fx.add_shake(1.5 + n * 1.5)
        if n == 4:
            fx.add_flash(0.3)
            fx.ring(cx, BY + 320, th["border"], 380, 0.7, 7)
        if d["pc"]:
            self.sfx("perfect")
        elif n == 4:
            self.sfx("tetris")
        elif d["tspin"] != "none":
            self.sfx("tspin")
        else:
            self.sfx("clear")
        if d["combo"] > 0:
            self.sfx(f"combo{min(7, d['combo'] - 1)}")
        self.check_achievements(spin=d["tspin"] == "full" and n >= 2)

    # ================================================================ input
    @property
    def cur(self):
        return "pause" if (self.state == "play" and self.paused) else self.state

    def handle(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_F11:
                self.toggle_fullscreen()
            elif e.key == pygame.K_m:
                self.audio.toggle_mute()
            else:
                getattr(self, "key_" + self.state)(e)
        elif e.type == pygame.KEYUP and self.state == "play" and self.game:
            if e.key in HELD:
                self.game.release(HELD[e.key])
        elif e.type == pygame.MOUSEMOTION:
            for rect, key, idx in self.hits:
                if rect.collidepoint(e.pos) and self.cur in self.sel and self.sel[self.cur] != idx:
                    self.sel[self.cur] = idx
                    self.sfx("tick")
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for rect, key, idx in self.hits:
                if rect.collidepoint(e.pos):
                    self.sel[self.cur] = idx
                    self.activate(key, idx)
                    break

    def toggle_fullscreen(self):
        pygame.display.toggle_fullscreen()
        self.store.s["fullscreen"] = not self.store.s["fullscreen"]
        self.store.save()

    def activate(self, key, idx):
        """Mouse activation of a clickable row."""
        st = self.cur
        if st == "menu":
            self.menu_action(MENU[idx])
        elif st == "modes":
            self.mode_action(idx)
        elif st == "settings":
            if SETTINGS[idx] == "back":
                self.settings_back_action()
            else:
                self.adjust(SETTINGS[idx], 1)
        elif st == "pause":
            self.pause_action(idx)
        elif st == "scores":
            self.sel["scores"] = idx

    def nav(self, e, n, key=None):
        key = key or self.state
        if e.key in (pygame.K_UP, pygame.K_w):
            self.sel[key] = (self.sel[key] - 1) % n
            self.sfx("tick")
        elif e.key in (pygame.K_DOWN, pygame.K_s):
            self.sel[key] = (self.sel[key] + 1) % n
            self.sfx("tick")

    ENTER = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)

    # ---- menu
    def key_menu(self, e):
        self.nav(e, len(MENU))
        if e.key in self.ENTER:
            self.menu_action(MENU[self.sel["menu"]])
        elif e.key == pygame.K_ESCAPE:
            self.running = False

    def menu_action(self, a):
        self.sfx("select")
        if a == "play":
            self.go("modes")
        elif a == "quit":
            self.running = False
        elif a == "settings":
            self.back_state = "menu"
            self.go("settings")
        else:
            self.go(a)

    # ---- modes
    def key_modes(self, e):
        n = len(MODES)
        if e.key in (pygame.K_LEFT, pygame.K_a):
            self.sel["modes"] = (self.sel["modes"] - 1) % n
            self.sfx("tick")
        elif e.key in (pygame.K_RIGHT, pygame.K_d):
            self.sel["modes"] = (self.sel["modes"] + 1) % n
            self.sfx("tick")
        elif e.key in (pygame.K_UP, pygame.K_w):
            self.start_level = min(15, self.start_level + 1)
            self.sfx("tick")
        elif e.key in (pygame.K_DOWN, pygame.K_s):
            self.start_level = max(1, self.start_level - 1)
            self.sfx("tick")
        elif e.key in self.ENTER:
            self.mode_action(self.sel["modes"])
        elif e.key == pygame.K_ESCAPE:
            self.go("menu")

    def mode_action(self, idx):
        self.sfx("select")
        if self.sel["modes"] == idx and idx is not None:
            self.start_game(MODES[idx])

    # ---- settings
    def key_settings(self, e):
        rows = self.settings_rows()
        self.nav(e, len(rows))
        key = rows[self.sel["settings"]]
        if e.key in (pygame.K_LEFT, pygame.K_a):
            self.adjust(key, -1)
        elif e.key in (pygame.K_RIGHT, pygame.K_d) or (e.key in self.ENTER and key != "back"):
            self.adjust(key, 1)
        elif e.key in self.ENTER and key == "back" or e.key == pygame.K_ESCAPE:
            self.settings_back_action()

    def settings_rows(self):
        return [r for r in SETTINGS if r != "lang" or i18n.AR_OK]

    def settings_back_action(self):
        self.store.save()
        if self.back_state == "pause":
            self.go("play")
            self.paused = True
        else:
            self.go("menu")

    def adjust(self, key, d):
        s = self.store.s
        self.sfx("tick")
        if key in ("music", "sfx"):
            s[key] = max(0, min(10, s[key] + d))
            self.audio.music_v, self.audio.sfx_v = s["music"] / 10, s["sfx"] / 10
            self.audio.apply()
        elif key == "theme":
            s["theme"] = THEME_ORDER[(THEME_ORDER.index(s["theme"]) + d) % len(THEME_ORDER)]
            self.apply_theme()
        elif key in ("ghost", "shake", "particles"):
            s[key] = not s[key]
            self.fx.enabled, self.fx.shake_on = s["particles"], s["shake"]
        elif key == "das":
            s["das"] = max(50, min(300, s["das"] + 10 * d))
        elif key == "arr":
            s["arr"] = max(0, min(80, s["arr"] + 5 * d))
        elif key == "lang":
            s["lang"] = "ar" if s["lang"] == "en" else "en"
            i18n.set_lang(s["lang"])
            ui.set_arabic(i18n.is_ar())
        elif key == "fullscreen":
            self.toggle_fullscreen()
        if self.game and key in ("das", "arr"):
            self.game.das_ms, self.game.arr_ms = s["das"], s["arr"]

    def setting_value(self, key):
        s = self.store.s
        if key in ("music", "sfx"):
            return "█" * s[key] + "░" * (10 - s[key])
        if key == "theme":
            return t("theme_" + s["theme"])
        if key in ("ghost", "shake", "particles", "fullscreen"):
            return t("on") if s[key] else t("off")
        if key == "das":
            return f"{s['das']} ms"
        if key == "arr":
            return f"{s['arr']} ms"
        if key == "lang":
            return "English" if s["lang"] == "en" else i18n.shape("العربية")
        return ""

    # ---- simple screens
    def key_scores(self, e):
        if e.key in (pygame.K_LEFT, pygame.K_a):
            self.sel["scores"] = (self.sel["scores"] - 1) % len(MODES)
            self.sfx("tick")
        elif e.key in (pygame.K_RIGHT, pygame.K_d):
            self.sel["scores"] = (self.sel["scores"] + 1) % len(MODES)
            self.sfx("tick")
        elif e.key in (pygame.K_ESCAPE, pygame.K_RETURN):
            self.go("menu")

    def key_profile(self, e):
        if e.key in (pygame.K_ESCAPE, pygame.K_RETURN):
            self.go("menu")

    key_howto = key_profile

    # ---- pause
    PAUSE = ["resume", "restart", "settings", "to_menu"]

    def pause_action(self, idx):
        a = self.PAUSE[idx]
        self.sfx("select")
        if a == "resume":
            self.resume()
        elif a == "restart":
            self.start_game(self.game.mode)
        elif a == "settings":
            self.back_state = "pause"
            self.go("settings")
        else:
            self.quit_to_menu()

    def resume(self):
        self.paused = False
        self.audio.duck(1.0)
        self.sync_keys()

    def sync_keys(self):
        g = self.game
        g.release_all()
        keys = pygame.key.get_pressed()
        for k, a in HELD.items():
            if keys[k]:
                g.press(a)

    # ---- play
    def key_play(self, e):
        g, k = self.game, e.key
        if self.paused:
            if k == pygame.K_ESCAPE or k == pygame.K_p:
                self.resume()
            else:
                n = len(self.PAUSE)
                self.nav(e, n, "pause")
                if k in self.ENTER:
                    self.pause_action(self.sel["pause"])
            return
        if self.finished:
            if self.over_t > 0.5:
                if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_r):
                    self.start_game(g.mode)
                elif k == pygame.K_ESCAPE:
                    self.quit_to_menu()
            return
        if k in (pygame.K_ESCAPE, pygame.K_p):
            self.paused = True
            self.sel["pause"] = 0
            self.audio.duck(0.3)
            return
        if self.countdown > 0:
            return
        if k in HELD:
            g.press(HELD[k])
        elif k in (pygame.K_UP, pygame.K_x):
            g.rotate(1)
        elif k == pygame.K_z:
            g.rotate(-1)
        elif k == pygame.K_a:
            g.rotate(2)
        elif k == pygame.K_SPACE:
            g.hard_drop()
        elif k in HOLD_KEYS:
            g.do_hold()
        elif k == pygame.K_v:
            g.overdrive()
        self.process_events()

    # ============================================================== update
    def update(self, dt):
        self.clock_t += dt
        self.bg.update(dt)
        self.fx.update(dt)
        for tst in self.toasts:
            tst[1] -= dt
        self.toasts = [x for x in self.toasts if x[1] > 0]
        if self.state == "play" and self.game:
            if self.finished:
                self.over_t += dt
            elif not self.paused:
                if self.countdown > 0:
                    self.countdown -= dt
                    n = max(0, math.ceil(self.countdown))
                    if n != self.count_n and n < 4:
                        self.count_n = n
                        self.sfx("beep" if n > 0 else "go")
                    if self.countdown <= 0:
                        self.sync_keys()
                else:
                    self.game.update(dt * 1000)
                    self.process_events()

    # =============================================================== draw
    def draw(self):
        s, th = self.screen, self.th
        tint = GOLD if (self.state == "play" and self.game and self.game.od_active) else None
        self.bg.draw(s, 1.0, tint)
        self.hits = []
        getattr(self, "draw_" + self.state)(s)
        self.layer.fill((0, 0, 0, 0))
        self.fx.draw(self.layer, (W, H))
        s.blit(self.layer, (0, 0))
        if self.fx.flash > 0.01:
            fl = pygame.Surface((W, H), pygame.SRCALPHA)
            fl.fill((*self.fx.flash_col, int(255 * self.fx.flash * 0.5)))
            s.blit(fl, (0, 0))
        self.draw_toasts(s)
        if self.audio.muted:
            ui.draw_text(s, t("muted"), 14, th["dim"], (W - 14, H - 14), "bottomright", shadow=False)
        pygame.display.flip()

    def draw_toasts(self, s):
        th = self.th
        for i, (aid, life) in enumerate(self.toasts[:3]):
            k = min(1.0, (4.0 - life) * 4, life * 3)
            r = pygame.Rect(0, 0, 420, 62)
            r.midtop = (W // 2, -70 + int(k * (84 + i * 72)))
            ui.panel(s, r, th, alpha=240, border_color=GOLD)
            ui.draw_text(s, "★", 28, GOLD, (r.x + 34, r.centery), shadow=False)
            ui.draw_text(s, t("ach_unlocked"), 13, th["dim"], (r.x + 64, r.y + 18), "midleft", shadow=False)
            ui.draw_text(s, t("ach_" + aid), 20, th["text"], (r.x + 64, r.y + 40), "midleft", shadow=False)

    # ---- helpers
    def title(self, s, key, y=64):
        ui.draw_text(s, t(key), 46, self.th["text"], (W // 2, y))
        pygame.draw.line(s, self.th["accent"], (W // 2 - 60, y + 36), (W // 2 + 60, y + 36), 3)

    def footer(self, s, key):
        ui.draw_text(s, t(key), 16, self.th["dim"], (W // 2, H - 28), shadow=False)

    def logo_title(self, s, x, y, size=84, anchor="midleft"):
        th = self.th
        a = ui.draw_text(s, "HELWAN", size, th["accent"], (x, y), anchor, mono=False)
        ui.draw_text(s, "BLOCKS", size, th["text"], (a.x, y + size * 0.92), "midleft")

    # ---- menu
    def draw_menu(self, s):
        th = self.th
        self.logo_title(s, 90, 130, 92)
        ui.draw_text(s, t("tagline"), 20, th["dim"], (94, 238), "midleft", shadow=False)
        y0 = 310
        for i, key in enumerate(MENU):
            r = pygame.Rect(80, y0 + i * 60, 400, 50)
            sel = self.sel["menu"] == i
            if sel:
                ui.panel(s, r, th, alpha=225, radius=12, border_color=th["accent"])
                pygame.draw.rect(s, th["accent"], (r.x, r.y + 8, 5, r.h - 16), border_radius=3)
                ui.draw_text(s, "▶", 18, th["accent"], (r.x + 26, r.centery), shadow=False)
            ui.draw_text(s, t("m_" + key), 26, th["text"] if sel else th["dim"], (r.x + (52 if sel else 40), r.centery), "midleft")
            self.hits.append((r, key, i))
        # logo card
        cx, cy = 740, 330 + math.sin(self.clock_t * 1.4) * 8
        ui.blit_glow(s, (cx, cy), 300, th["border"], 0.35 + 0.1 * math.sin(self.clock_t * 2))
        if self.logo:
            lr = self.logo.get_rect(center=(cx, cy))
            s.blit(self.logo, lr)
            pygame.draw.rect(s, th["border"], lr, 3, border_radius=34)
        best = self.store.best("marathon")
        if best:
            ui.draw_text(s, f"{t('best')}: {best['score']:,}", 22, th["accent2"], (cx, 548), shadow=False)
        ui.draw_text(s, f"v{VERSION}  •  Helwan Linux", 14, th["dim"], (W - 18, H - 16), "bottomright", shadow=False)
        ui.draw_text(s, t("hint_nav"), 14, th["dim"], (92, H - 26), "midleft", shadow=False)

    # ---- modes
    def draw_modes(self, s):
        th = self.th
        self.title(s, "m_play")
        cw, gap = 176, 14
        x0 = (W - (cw * len(MODES) + gap * (len(MODES) - 1))) // 2
        for i, m in enumerate(MODES):
            sel = self.sel["modes"] == i
            r = pygame.Rect(x0 + i * (cw + gap), 150 - (14 if sel else 0), cw, 360)
            col = th["pieces"][i]
            if sel:
                ui.blit_glow(s, r.center, 190, col, 0.28)
            ui.panel(s, r, th, alpha=235 if sel else 170, radius=16, border_color=col if sel else th["dim"])
            ui.draw_piece(s, "IJLOSTZ"[(i * 2 + 1) % 7], col, (r.centerx, r.y + 62), 26)
            ui.draw_text(s, t("mode_" + m), 21, th["text"] if sel else th["dim"], (r.centerx, r.y + 128))
            self._wrap(s, i18n.raw("desc_" + m), 14, th["dim"], r.x + 14, r.y + 160, r.w - 28)
            b = self.store.best(m)
            lab = ""
            if b:
                lab = fmt_time(b["time"]) if m == "sprint" else f"{b['score']:,}"
            ui.draw_text(s, t("best"), 13, th["dim"], (r.centerx, r.bottom - 52), shadow=False)
            ui.draw_text(s, lab or "—", 20, col, (r.centerx, r.bottom - 28), shadow=False, mono=True)
            self.hits.append((r, m, i))
        if MODES[self.sel["modes"]] != "daily":
            ui.draw_text(s, f"{t('start_level')}   ◀ {self.start_level} ▶", 24, th["text"], (W // 2, 570), shadow=False)
        else:
            ui.draw_text(s, f"{t('daily_seed')}: {time.strftime('%Y-%m-%d')}", 22, th["accent2"], (W // 2, 570), shadow=False)
        ui.draw_text(s, t("press_enter"), 20, th["accent"], (W // 2, 626))
        self.footer(s, "hint_modes")

    def _wrap(self, s, text, size, color, x, y, w, lh=None):
        """Word-wrap *raw* text; each line is shaped separately (needed for Arabic)."""
        lh = lh or size + 6
        line, f = "", ui.font(size, False)
        for wd in text.split(" "):
            test = (line + " " + wd).strip()
            if f.size(i18n.shape(test))[0] > w and line:
                ui.draw_text(s, i18n.shape(line), size, color, (x + w // 2, y), "midtop", False, shadow=False)
                y, line = y + lh, wd
            else:
                line = test
        if line:
            ui.draw_text(s, i18n.shape(line), size, color, (x + w // 2, y), "midtop", False, shadow=False)

    # ---- settings
    def draw_settings(self, s):
        th = self.th
        self.title(s, "m_settings")
        rows = self.settings_rows()
        y0 = 150
        for i, key in enumerate(rows):
            r = pygame.Rect(200, y0 + i * 46, 600, 40)
            sel = self.sel["settings"] == i
            if sel:
                ui.panel(s, r, th, alpha=230, radius=10, border_color=th["accent"])
            ui.draw_text(s, t("set_" + key), 21, th["text"] if sel else th["dim"], (r.x + 20, r.centery), "midleft", shadow=False)
            if key != "back":
                col = th["accent"] if sel else th["text"]
                val = self.setting_value(key)
                ui.draw_text(s, ("◀  " if sel else "") + val + ("  ▶" if sel else ""), 20, col, (r.right - 20, r.centery), "midright", shadow=False, mono=key in ("music", "sfx"))
            self.hits.append((r, key, i))
        # theme preview
        pr = pygame.Rect(200, y0 + len(rows) * 46 + 12, 600, 40)
        for i, c in enumerate(th["pieces"][:7]):
            s.blit(ui.tile(c, 34), (pr.centerx - 7 * 22 + i * 44, pr.y))
        self.footer(s, "hint_settings")

    # ---- scores
    def draw_scores(self, s):
        th = self.th
        self.title(s, "m_scores")
        m = MODES[self.sel["scores"]]
        for i, mm in enumerate(MODES):
            r = pygame.Rect(0, 0, 150, 38)
            r.center = (W // 2 + (i - 2) * 160, 160)
            sel = mm == m
            ui.panel(s, r, th, alpha=235 if sel else 110, radius=19, border_color=th["accent"] if sel else th["dim"])
            ui.draw_text(s, t("mode_" + mm), 15, th["accent"] if sel else th["dim"], r.center, shadow=False)
            self.hits.append((r, mm, i))
        rows = self.store.board(m)
        box = pygame.Rect(180, 200, 640, 440)
        ui.panel(s, box, th)
        if not rows:
            ui.draw_text(s, t("no_scores"), 22, th["dim"], box.center, shadow=False)
        heads = [("#", 40), (t("score") if m != "sprint" else t("time"), 150), (t("lines"), 300), (t("level"), 400), (t("date"), 590)]
        for h, x in heads:
            ui.draw_text(s, h, 14, th["dim"], (box.x + x, box.y + 24), "midleft", shadow=False)
        for i, r in enumerate(rows[:10]):
            y = box.y + 62 + i * 36
            col = GOLD if i == 0 else th["text"]
            val = fmt_time(r["time"]) if m == "sprint" else f"{r['score']:,}"
            for txt, x in ((str(i + 1), 40), (val, 150), (str(r["lines"]), 300), (str(r["level"]), 400), (r["date"], 590)):
                ui.draw_text(s, txt, 20, col, (box.x + x, y), "midleft", shadow=False, mono=True)
        self.footer(s, "hint_scores")

    # ---- profile
    def draw_profile(self, s):
        th = self.th
        self.title(s, "m_profile")
        st = self.store.d["stats"]
        left = pygame.Rect(50, 130, 330, 520)
        ui.panel(s, left, th)
        ui.draw_text(s, t("lifetime"), 20, th["accent"], (left.centerx, left.y + 30), shadow=False)
        items = [("games", st.get("games", 0)), ("lines", st.get("lines", 0)), ("pieces", st.get("pieces", 0)),
                 ("tetrises", st.get("tetrises", 0)), ("tspins", st.get("tspins", 0)), ("pcs", st.get("pcs", 0)),
                 ("best_combo", st.get("best_combo", 0)), ("best_score", f"{st.get('best_score', 0):,}"),
                 ("play_time", f"{st.get('play_ms', 0) // 3600000}h {st.get('play_ms', 0) // 60000 % 60}m")]
        for i, (k, v) in enumerate(items):
            y = left.y + 80 + i * 48
            ui.draw_text(s, t("st_" + k), 17, th["dim"], (left.x + 24, y), "midleft", shadow=False)
            ui.draw_text(s, str(v), 22, th["text"], (left.right - 24, y), "midright", shadow=False, mono=True)
        right = pygame.Rect(400, 130, 550, 520)
        ui.panel(s, right, th)
        got = self.store.d["achievements"]
        ui.draw_text(s, f"{t('achievements')}  {len(got)}/{len(ACHIEVEMENTS)}", 20, GOLD, (right.centerx, right.y + 30), shadow=False)
        for i, a in enumerate(ACHIEVEMENTS):
            y = right.y + 68 + i * 36
            on = a in got
            ui.draw_text(s, "★" if on else "☆", 20, GOLD if on else th["dim"], (right.x + 28, y), shadow=False)
            ui.draw_text(s, t("ach_" + a), 18, th["text"] if on else th["dim"], (right.x + 56, y - 8), "midleft", shadow=False)
            ui.draw_text(s, t("achd_" + a), 13, th["dim"], (right.x + 56, y + 11), "midleft", False, shadow=False)
            if on:
                ui.draw_text(s, got[a], 13, th["dim"], (right.right - 20, y), "midright", False, shadow=False, mono=True)
        self.footer(s, "hint_back")

    # ---- how to play
    def draw_howto(self, s):
        th = self.th
        self.title(s, "m_howto")
        left = pygame.Rect(50, 130, 430, 520)
        ui.panel(s, left, th)
        ui.draw_text(s, t("controls"), 20, th["accent"], (left.centerx, left.y + 28), shadow=False)
        keys = [("← →", "c_move"), ("↓", "c_soft"), ("↑ / X", "c_cw"), ("Z", "c_ccw"), ("A", "c_180"), ("SPACE", "c_hard"),
                ("C / SHIFT", "c_hold"), ("V", "c_od"), ("ESC / P", "c_pause"), ("M", "c_mute"), ("F11", "c_full")]
        for i, (k, d) in enumerate(keys):
            y = left.y + 70 + i * 40
            kr = pygame.Rect(left.x + 20, y - 15, 118, 30)
            ui.panel(s, kr, th, alpha=240, radius=8, border_color=th["accent"])
            ui.draw_text(s, k, 15, th["text"], kr.center, shadow=False, mono=True)
            ui.draw_text(s, t(d), 17, th["text"], (left.x + 154, y), "midleft", shadow=False)
        right = pygame.Rect(500, 130, 450, 520)
        ui.panel(s, right, th)
        ui.draw_text(s, t("tips"), 20, th["accent"], (right.centerx, right.y + 28), shadow=False)
        y = right.y + 62
        for key in ("tip_1", "tip_2", "tip_3", "tip_4", "tip_5"):
            self._wrap(s, i18n.raw(key), 16, th["text"], right.x + 22, y, right.w - 44)
            y += 94
        self.footer(s, "hint_back")

    # ---- play
    def draw_play(self, s):
        g, th = self.game, self.th
        ox, oy = self.fx.offset()
        draw_hud(s, self)
        draw_board(s, self, int(ox), int(oy))
        if self.countdown > 0 and not self.finished:
            n = math.ceil(self.countdown)
            frac = self.countdown - int(self.countdown)
            if n <= 3:
                ui.draw_text(s, str(n), 120, th["accent"], (BX + 160, BY + 300), scale=0.7 + 0.5 * (1 - frac))
        elif self.time_since_go() < 0.6 and not self.finished:
            ui.draw_text(s, t("go"), 80, GOLD, (BX + 160, BY + 300), alpha=255 * (1 - self.time_since_go() / 0.6))
        if self.paused:
            self.draw_pause(s)
        elif self.finished:
            self.draw_over(s)

    def time_since_go(self):
        return self.game.time / 1000 if self.game else 9

    def dim(self, s, a=170):
        d = pygame.Surface((W, H), pygame.SRCALPHA)
        d.fill((0, 0, 0, a))
        s.blit(d, (0, 0))

    def draw_pause(self, s):
        th = self.th
        self.dim(s)
        ui.draw_text(s, t("paused"), 54, th["text"], (W // 2, 190))
        for i, k in enumerate(self.PAUSE):
            r = pygame.Rect(W // 2 - 190, 270 + i * 62, 380, 50)
            sel = self.sel["pause"] == i
            ui.panel(s, r, th, alpha=240 if sel else 140, radius=12, border_color=th["accent"] if sel else th["dim"])
            ui.draw_text(s, t("p_" + k), 24, th["accent"] if sel else th["text"], r.center, shadow=False)
            self.hits.append((r, k, i))

    def draw_over(self, s):
        g, th = self.game, self.th
        k = min(1.0, self.over_t * 2.5)
        self.dim(s, int(190 * k))
        won = g.state == "done"
        title = t("complete") if g.end_reason == "sprint_complete" else (t("time_up") if won else t("game_over"))
        box = pygame.Rect(0, 0, 520, 520)
        box.center = (W // 2, H // 2 + int((1 - k) * 60))
        ui.panel(s, box, th, alpha=int(245 * k), border_color=GOLD if won else th["border"])
        if k < 1:
            return
        ui.draw_text(s, title, 46, GOLD if won else th["accent2"], (box.centerx, box.y + 52))
        if self.rank is not None:
            msg = t("new_record") if self.rank == 0 else f"{t('rank')} #{self.rank + 1}"
            ui.draw_text(s, msg, 24, GOLD, (box.centerx, box.y + 100), alpha=200 + 55 * math.sin(self.clock_t * 6), shadow=False)
        rows = [("score", f"{g.score:,}"), ("lines", str(g.lines)), ("level", str(g.level)),
                ("time", fmt_time(g.time)), ("pieces", str(g.stats["pieces"])), ("pps", f"{g.pps:.2f}"),
                ("best_combo", str(max(0, g.stats["max_combo"])))]
        for i, (key, val) in enumerate(rows):
            y = box.y + 150 + i * 36
            ui.draw_text(s, t(key) if key != "best_combo" else t("st_best_combo"), 18, th["dim"], (box.x + 60, y), "midleft", shadow=False)
            ui.draw_text(s, val, 22, th["text"], (box.right - 60, y), "midright", shadow=False, mono=True)
        if self.new_ach:
            ui.draw_text(s, "★ " + " • ".join(t("ach_" + a) for a in self.new_ach[:2]), 16, GOLD, (box.centerx, box.y + 418), shadow=False)
        ui.draw_text(s, t("over_hint"), 17, th["accent"], (box.centerx, box.bottom - 38), shadow=False)


def main():
    app = App()
    while app.running:
        dt = min(app.clock.tick(120) / 1000.0, 0.05)
        for e in pygame.event.get():
            app.handle(e)
        app.update(dt)
        app.draw()
    if app.game and not app.finished and app.game.time > 5000:
        app.store.add_stats(app.game)
    app.store.save()
    pygame.quit()


if __name__ == "__main__":
    main()
