"""Persistent settings, leaderboards, lifetime stats and achievements."""
import json
import os
import time

DEFAULTS = dict(music=7, sfx=8, theme="helwan", ghost=True, shake=True,
                particles=True, das=140, arr=25, lang="en", fullscreen=False)

ACHIEVEMENTS = ["first_boot", "tetris", "spin_doctor", "clean_install", "combo_master",
                "speed_demon", "overclocked", "marathoner", "b2b_chain",
                "kernel_survivor", "daily_driver", "centurion"]


def data_dir():
    base = os.environ.get("HELWAN_BLOCKS_HOME") or os.path.join(
        os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "helwan-blocks")
    os.makedirs(base, exist_ok=True)
    return base


class Store:
    def __init__(self):
        try:
            self.path = os.path.join(data_dir(), "save.json")
        except OSError:
            self.path = None
        self.d = dict(settings=dict(DEFAULTS), scores={}, stats={}, achievements={})
        self._load()
        self._migrate_legacy()

    # ----------------------------------------------------------------- io
    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                d = json.load(f)
            for k in self.d:
                if isinstance(d.get(k), dict):
                    self.d[k].update(d[k])
        except (OSError, ValueError, TypeError):
            pass

    def save(self):
        if not self.path:
            return
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.d, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        except OSError:
            pass

    def _migrate_legacy(self):
        """Import scores of the old version (~/.helwan_highscores.json)."""
        old = os.path.expanduser("~/.helwan_highscores.json")
        if self.d["scores"] or not os.path.exists(old):
            return
        try:
            with open(old) as f:
                vals = [int(v) for v in json.load(f)]
            self.d["scores"]["marathon"] = [dict(score=v, lines=0, level=1, time=0, date="") for v in vals[:10]]
            self.save()
        except (OSError, ValueError, TypeError):
            pass

    # ----------------------------------------------------------- settings
    @property
    def s(self):
        return self.d["settings"]

    # ------------------------------------------------------------- scores
    @staticmethod
    def _key(entry, mode):
        return entry["time"] if mode == "sprint" else -entry["score"]

    def board(self, mode):
        rows = self.d["scores"].get(mode, [])
        if mode == "daily":
            today = time.strftime("%Y-%m-%d")
            rows = [r for r in rows if r.get("date") == today]
        return rows

    def best(self, mode):
        b = self.board(mode)
        return b[0] if b else None

    def add_score(self, mode, res):
        entry = dict(score=res["score"], lines=res["lines"], level=res["level"],
                     time=res["time"], date=time.strftime("%Y-%m-%d"))
        rows = self.d["scores"].setdefault(mode, [])
        if mode == "daily":
            others = [r for r in rows if r.get("date") != entry["date"]]
            today = [r for r in rows if r.get("date") == entry["date"]]
            today.append(entry)
            today.sort(key=lambda e: self._key(e, mode))
            self.d["scores"][mode] = others[-20:] + today[:10]
            rank = today.index(entry) if entry in today[:10] else None
        else:
            rows.append(entry)
            rows.sort(key=lambda e: self._key(e, mode))
            del rows[10:]
            rank = rows.index(entry) if entry in rows else None
        self.save()
        return rank

    # -------------------------------------------------------------- stats
    def add_stats(self, g):
        st = self.d["stats"]
        st["games"] = st.get("games", 0) + 1
        st["lines"] = st.get("lines", 0) + g.lines
        st["pieces"] = st.get("pieces", 0) + g.stats["pieces"]
        st["play_ms"] = st.get("play_ms", 0) + int(g.time)
        st["tetrises"] = st.get("tetrises", 0) + g.stats["tetrises"]
        st["tspins"] = st.get("tspins", 0) + g.stats["tspins"]
        st["pcs"] = st.get("pcs", 0) + g.stats["pcs"]
        st["best_combo"] = max(st.get("best_combo", 0), g.stats["max_combo"])
        st["best_score"] = max(st.get("best_score", 0), g.score)
        self.save()

    # ------------------------------------------------------- achievements
    def unlock(self, aid):
        if aid in self.d["achievements"]:
            return False
        self.d["achievements"][aid] = time.strftime("%Y-%m-%d")
        self.save()
        return True
