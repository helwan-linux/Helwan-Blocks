"""Helwan Blocks - game engine (pure logic, no pygame, fully testable).

Implements the modern guideline rules: 7-bag, SRS rotation with wall kicks,
DAS/ARR, lock delay with move-reset, hold, T-Spin detection, back-to-back,
combos, perfect clears, plus Helwan's own twists: the OVERDRIVE meter and
the Kernel-Panic (rising garbage) survival mode.
"""
import random

COLS, ROWS, HIDDEN = 10, 22, 2
VISIBLE = ROWS - HIDDEN
KINDS = "IJLOSTZ"
GARBAGE = 8
LOCK_MS = 500
MAX_LOCK_RESETS = 15

MODES = ("marathon", "sprint", "ultra", "survival", "daily")
SPRINT_LINES = 40
ULTRA_MS = 120_000

_BASE = {
    "I": [(1, 0), (1, 1), (1, 2), (1, 3)],
    "J": [(0, 0), (1, 0), (1, 1), (1, 2)],
    "L": [(0, 2), (1, 0), (1, 1), (1, 2)],
    "O": [(0, 1), (0, 2), (1, 1), (1, 2)],
    "S": [(0, 1), (0, 2), (1, 0), (1, 1)],
    "T": [(0, 1), (1, 0), (1, 1), (1, 2)],
    "Z": [(0, 0), (0, 1), (1, 1), (1, 2)],
}


def _build_shapes():
    shapes = {}
    for k, base in _BASE.items():
        n = 4 if k in "IO" else 3
        states = [base]
        for _ in range(3):
            states.append([(c, n - 1 - r) for r, c in states[-1]])
        if k == "O":
            states = [base] * 4
        shapes[k] = [tuple(sorted(s)) for s in states]
    return shapes


SHAPES = _build_shapes()

# SRS kick data as (x, y-up) -> converted to (d_row, d_col)
_JLSTZ = {
    (0, 1): [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)],
    (1, 0): [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)],
    (1, 2): [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)],
    (2, 1): [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)],
    (2, 3): [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],
    (3, 2): [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],
    (3, 0): [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],
    (0, 3): [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],
}
_I = {
    (0, 1): [(0, 0), (-2, 0), (1, 0), (-2, -1), (1, 2)],
    (1, 0): [(0, 0), (2, 0), (-1, 0), (2, 1), (-1, -2)],
    (1, 2): [(0, 0), (-1, 0), (2, 0), (-1, 2), (2, -1)],
    (2, 1): [(0, 0), (1, 0), (-2, 0), (1, -2), (-2, 1)],
    (2, 3): [(0, 0), (2, 0), (-1, 0), (2, 1), (-1, -2)],
    (3, 2): [(0, 0), (-2, 0), (1, 0), (-2, -1), (1, 2)],
    (3, 0): [(0, 0), (1, 0), (-2, 0), (1, -2), (-2, 1)],
    (0, 3): [(0, 0), (-1, 0), (2, 0), (-1, 2), (2, -1)],
}


def _conv(t):
    return {k: [(-y, x) for x, y in v] for k, v in t.items()}


KICKS, KICKS_I = _conv(_JLSTZ), _conv(_I)
KICKS_180 = [(0, 0), (-1, 0), (0, 1), (0, -1), (1, 0)]


class Piece:
    __slots__ = ("kind", "rot", "r", "c")

    def __init__(self, kind):
        self.kind, self.rot, self.r, self.c = kind, 0, 1, 3

    def cells(self, rot=None, r=None, c=None):
        rot = self.rot if rot is None else rot
        r = self.r if r is None else r
        c = self.c if c is None else c
        return [(r + dr, c + dc) for dr, dc in SHAPES[self.kind][rot]]


class Board:
    def __init__(self):
        self.g = [[0] * COLS for _ in range(ROWS)]

    def free(self, cells):
        g = self.g
        for r, c in cells:
            if r < 0 or r >= ROWS or c < 0 or c >= COLS or g[r][c]:
                return False
        return True

    def solid(self, r, c):  # walls and floor count as solid (for T-spin corners)
        return r < 0 or r >= ROWS or c < 0 or c >= COLS or bool(self.g[r][c])

    def empty(self):
        return not any(any(row) for row in self.g)

    def height(self):
        for r in range(ROWS):
            if any(self.g[r]):
                return ROWS - r
        return 0


class Game:
    def __init__(self, mode="marathon", level=1, seed=None, das=140, arr=25):
        self.mode = mode
        self.rng = random.Random(seed)
        self.board = Board()
        self.bag, self.queue = [], []
        self.hold, self.can_hold = None, True
        self.score, self.lines, self.time = 0, 0, 0.0
        self.start_level = self.level = level
        self.combo, self.b2b = -1, False
        self.b2b_chain = 0
        self.state = "playing"          # playing | over | done
        self.end_reason = ""
        self.events = []
        self.das_ms, self.arr_ms = das, arr
        self.dirs, self.das, self.arr, self.soft = [], 0.0, 0.0, False
        self.meter, self.od_active = 0.0, False
        self.garb_t, self.garb_warned, self.hole = 0.0, False, None
        self.stats = dict(pieces=0, singles=0, doubles=0, triples=0, tetrises=0,
                          tspins=0, pcs=0, max_combo=0, max_b2b=0,
                          overdrives=0, holds=0, hard_drops=0)
        for _ in range(6):
            self.queue.append(self._draw())
        self.piece = None
        self._spawn()

    # ------------------------------------------------------------ helpers
    def _draw(self):
        if not self.bag:
            self.bag = list(KINDS)
            self.rng.shuffle(self.bag)
        return self.bag.pop()

    def emit(self, name, **kw):
        self.events.append((name, kw))

    def _valid(self, dr=0, dc=0, rot=None):
        p = self.piece
        return self.board.free(p.cells(rot, p.r + dr, p.c + dc))

    def grounded(self):
        return not self._valid(1, 0)

    def ghost_dist(self):
        d = 0
        while self._valid(d + 1, 0):
            d += 1
        return d

    def ghost_cells(self):
        p = self.piece
        return p.cells(r=p.r + self.ghost_dist())

    @property
    def next_kinds(self):
        return self.queue[:5]

    @property
    def pps(self):
        return self.stats["pieces"] / (self.time / 1000) if self.time > 1000 else 0.0

    @property
    def time_left(self):
        return max(0, ULTRA_MS - self.time) if self.mode == "ultra" else None

    @property
    def garbage_progress(self):
        return min(1.0, self.garb_t / self._garb_interval()) if self.mode == "survival" else 0.0

    def _garb_interval(self):
        return max(2600.0, 9500.0 - 380.0 * (self.level - 1))

    def release_all(self):
        self.dirs, self.soft, self.das, self.arr = [], False, 0.0, 0.0

    # ------------------------------------------------------------- spawning
    def _spawn(self, kind=None):
        if kind is None:
            kind = self.queue.pop(0)
            self.queue.append(self._draw())
        self.piece = Piece(kind)
        self.lock_t, self.lock_resets = 0.0, 0
        self.lowest = self.piece.r
        self.fall_acc = 0.0
        self.last_rot, self.kick_idx = False, 0
        if not self._valid():
            self._end("over", "block_out")

    def _end(self, state, reason):
        if self.state == "playing":
            self.state, self.end_reason = state, reason
            self.emit("end", state=state, reason=reason)

    # -------------------------------------------------------------- input
    def press(self, a):
        if self.state != "playing":
            return
        if a in ("left", "right"):
            if a in self.dirs:
                self.dirs.remove(a)
            self.dirs.append(a)
            self.das = self.arr = 0.0
            self.shift(-1 if a == "left" else 1)
        elif a == "soft":
            self.soft = True

    def release(self, a):
        if a in self.dirs:
            self.dirs.remove(a)
            self.arr = 0.0
        if a == "soft":
            self.soft = False

    def _touch(self, rotated):
        self.last_rot = rotated
        if self.grounded():
            if self.lock_resets < MAX_LOCK_RESETS:
                self.lock_t = 0.0
                self.lock_resets += 1
        else:
            self.lock_t = 0.0

    def shift(self, d):
        if self.state != "playing" or not self._valid(0, d):
            return False
        self.piece.c += d
        self._touch(False)
        self.emit("move")
        return True

    def rotate(self, d):
        if self.state != "playing":
            return False
        p = self.piece
        if p.kind == "O":
            return False
        new = (p.rot + d) % 4
        if d == 2:
            kicks = KICKS_180
        else:
            kicks = (KICKS_I if p.kind == "I" else KICKS)[(p.rot, new)]
        for i, (dr, dc) in enumerate(kicks):
            if self._valid(dr, dc, new):
                p.r += dr
                p.c += dc
                p.rot = new
                self.kick_idx = i
                self._touch(True)
                self.emit("rotate")
                return True
        return False

    def hard_drop(self):
        if self.state != "playing":
            return
        d = self.ghost_dist()
        old = self.piece.cells()
        if d:
            self.piece.r += d
            self.last_rot = False
        self._add(2 * d, raw=True)
        self.stats["hard_drops"] += 1
        self.emit("hard_drop", cells=old, dist=d, kind=self.piece.kind)
        self._lock()

    def do_hold(self):
        if self.state != "playing" or not self.can_hold:
            return False
        cur = self.piece.kind
        if self.hold is None:
            self.hold = cur
            self._spawn()
        else:
            k, self.hold = self.hold, cur
            self._spawn(k)
        self.can_hold = False
        self.stats["holds"] += 1
        self.emit("hold")
        return True

    def overdrive(self):
        if self.state == "playing" and self.meter >= 100 and not self.od_active:
            self.od_active = True
            self.stats["overdrives"] += 1
            self.emit("od_on")
            return True
        return False

    # ------------------------------------------------------------- update
    def gravity_ms(self):
        lv = min(self.level, 20)
        ms = (0.8 - (lv - 1) * 0.007) ** (lv - 1) * 1000.0
        if self.od_active:
            ms *= 2.4
        return max(ms, 0.4)

    def update(self, dt):
        if self.state != "playing":
            return
        self.time += dt
        # --- mode clocks
        if self.mode == "ultra" and self.time >= ULTRA_MS:
            self.time = ULTRA_MS
            return self._end("done", "time_up")
        if self.mode == "survival":
            self.garb_t += dt
            iv = self._garb_interval()
            if iv - self.garb_t < 1000 and not self.garb_warned:
                self.garb_warned = True
                self.emit("garbage_warn")
            if self.garb_t >= iv:
                self.garb_t, self.garb_warned = 0.0, False
                self._add_garbage()
                if self.state != "playing":
                    return
        # --- overdrive drain
        if self.od_active:
            self.meter -= dt * 0.0105
            if self.meter <= 0:
                self.meter, self.od_active = 0.0, False
                self.emit("od_off")
        # --- DAS / ARR
        if self.dirs:
            d = -1 if self.dirs[-1] == "left" else 1
            self.das += dt
            if self.das >= self.das_ms:
                if self.arr_ms <= 0:
                    while self.shift(d):
                        pass
                else:
                    self.arr += dt
                    while self.arr >= self.arr_ms:
                        self.arr -= self.arr_ms
                        if not self.shift(d):
                            self.arr = 0
                            break
        # --- gravity / soft drop
        g = self.gravity_ms()
        step = min(g, max(g / 20.0, 12.0)) if self.soft else g
        self.fall_acc += dt
        n = 0
        while self.fall_acc >= step and n < 30:
            n += 1
            if self._valid(1, 0):
                self.fall_acc -= step
                self.piece.r += 1
                self.last_rot = False
                if self.soft:
                    self._add(1, raw=True)
                if self.piece.r > self.lowest:
                    self.lowest, self.lock_resets = self.piece.r, 0
            else:
                self.fall_acc = 0.0
                break
        # --- lock delay
        if self.grounded():
            self.lock_t += dt
            if self.lock_t >= LOCK_MS:
                self._lock()
        else:
            self.lock_t = 0.0

    # -------------------------------------------------------------- locking
    def _add(self, pts, raw=False):
        if self.od_active and not raw:
            pts *= 2
        self.score += int(pts)

    def _tspin(self):
        p = self.piece
        if p.kind != "T" or not self.last_rot:
            return "none"
        b, r, c = self.board, p.r, p.c
        corners = {"a": (r, c), "b": (r, c + 2), "c": (r + 2, c), "d": (r + 2, c + 2)}
        filled = {k: b.solid(*v) for k, v in corners.items()}
        if sum(filled.values()) < 3:
            return "none"
        front = {0: "ab", 1: "bd", 2: "cd", 3: "ac"}[p.rot]
        if all(filled[k] for k in front) or self.kick_idx == 4:
            return "full"
        return "mini"

    def _lock(self):
        p = self.piece
        cells = p.cells()
        tspin = self._tspin()
        vid = KINDS.index(p.kind) + 1
        g = self.board.g
        for r, c in cells:
            g[r][c] = vid
        self.stats["pieces"] += 1
        self.emit("lock", cells=cells, kind=p.kind)
        topout = all(r < HIDDEN for r, _ in cells)

        rows = [r for r in range(ROWS) if all(g[r])]
        n = len(rows)
        if n:
            row_cells = [(r, list(g[r])) for r in rows]
            for r in reversed(rows):
                del g[r]
            for _ in rows:
                g.insert(0, [0] * COLS)
            self._score_clear(n, tspin, row_cells)
        else:
            self.combo = -1
            if tspin != "none":
                pts = (400 if tspin == "full" else 100) * self.level
                self._add(pts)
                if tspin == "full":
                    self.stats["tspins"] += 1
                self.emit("tspin0", kind=tspin, pts=pts)
        self.can_hold = True
        if self.state != "playing":
            return
        if topout and not n:
            return self._end("over", "lock_out")
        self._spawn()

    def _score_clear(self, n, tspin, row_cells):
        lv = self.level
        if tspin == "full":
            base = {1: 800, 2: 1200, 3: 1600}[n]
        elif tspin == "mini":
            base = {1: 200, 2: 400, 3: 400}[n]
        else:
            base = {1: 100, 2: 300, 3: 500, 4: 800}[n]
        difficult = n == 4 or tspin != "none"
        b2b_applied = difficult and self.b2b
        pts = base * lv * (1.5 if b2b_applied else 1.0)
        self.combo += 1
        if self.combo > 0:
            pts += 50 * self.combo * lv
        pc = self.board.empty()
        if pc:
            pts += {1: 800, 2: 1200, 3: 1800, 4: 3200 if b2b_applied else 2000}[n] * lv
            self.stats["pcs"] += 1
        self._add(pts)
        self.b2b = difficult
        self.b2b_chain = self.b2b_chain + 1 if b2b_applied else (1 if difficult else 0)
        s = self.stats
        s[("singles", "doubles", "triples", "tetrises")[n - 1]] += 1
        if tspin == "full":
            s["tspins"] += 1
        s["max_combo"] = max(s["max_combo"], self.combo)
        s["max_b2b"] = max(s["max_b2b"], self.b2b_chain)
        self.lines += n
        if not self.od_active:
            fill = {1: 10, 2: 22, 3: 36, 4: 55}[n] + (15 if tspin != "none" else 0) + (60 if pc else 0)
            self.meter = min(100.0, self.meter + fill)
        if self.mode == "survival":
            self.garb_t = max(0.0, self.garb_t - 700 * n)
        self.emit("clear", lines=n, tspin=tspin, b2b=b2b_applied, combo=self.combo,
                  pc=pc, pts=int(pts), rows=row_cells, od=self.od_active)
        new_level = self.start_level + self.lines // 10
        if new_level != self.level:
            self.level = new_level
            self.emit("levelup", level=new_level)
        if self.mode == "sprint" and self.lines >= SPRINT_LINES:
            self._end("done", "sprint_complete")

    # -------------------------------------------------------------- garbage
    def _add_garbage(self, n=1):
        g = self.board.g
        for _ in range(n):
            if any(g[0]):
                return self._end("over", "overflow")
            if self.hole is None or self.rng.random() < 0.3:
                self.hole = self.rng.randrange(COLS)
            row = [GARBAGE] * COLS
            row[self.hole] = 0
            del g[0]
            g.append(row)
            p = self.piece
            while not self._valid() and p.r > -2:
                p.r -= 1
            if not self._valid():
                return self._end("over", "overflow")
        self.emit("garbage")

    # ------------------------------------------------------------- results
    def result(self):
        return dict(mode=self.mode, score=self.score, lines=self.lines,
                    level=self.level, time=int(self.time), pieces=self.stats["pieces"],
                    state=self.state, reason=self.end_reason, **{
                        k: self.stats[k] for k in ("max_combo", "tspins", "pcs", "tetrises", "max_b2b")})
